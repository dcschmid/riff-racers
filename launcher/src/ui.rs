use anyhow::Result;
use riff_racers_launcher::{
    manifest::{Manifest, compare},
    updater::{Event, Updater},
};
use slint::ComponentHandle;
use std::sync::{
    Arc, Mutex,
    atomic::{AtomicBool, Ordering},
};
slint::include_modules!();
#[derive(Clone)]
struct Shared {
    updater: Arc<Mutex<Updater>>,
    root: std::path::PathBuf,
}
fn message(ui: &slint::Weak<Launcher>, text: String) {
    riff_racers_launcher::storage::log(&format!("launcher notice: {text}"));
    let weak = ui.clone();
    let _ = slint::invoke_from_event_loop(move || {
        if let Some(ui) = weak.upgrade() {
            ui.set_status(text.into());
            ui.set_busy(false);
        }
    });
}
mod worker;
use worker::{check, play};
pub fn run(updater: Updater) -> Result<()> {
    let ui = Launcher::new()?;
    ui.set_launcher_version(riff_racers_launcher::LAUNCHER_VERSION.into());
    let state = updater.install.read()?;
    ui.set_version(
        format!(
            "Game v{} · {} · Launcher {}",
            state.current.version,
            state.current.channel,
            riff_racers_launcher::LAUNCHER_VERSION
        )
        .into(),
    );
    ui.set_recoverable(state.previous.is_some());
    ui.set_auto_check(updater.settings.auto_check);
    ui.set_auto_launch(updater.settings.auto_launch);
    ui.set_beta(updater.settings.channel == "beta");
    if state.pending {
        ui.set_status(
            "New game startup is unproven. Retry Play or restore the previous application.".into(),
        );
    }
    let startup = updater.settings.auto_check && !state.pending;
    let shared = Shared {
        root: updater.install.root.clone(),
        updater: Arc::new(Mutex::new(updater)),
    };
    let candidate = Arc::new(Mutex::new(None));
    let cancel = Arc::new(AtomicBool::new(false));
    {
        let s = shared.clone();
        let w = ui.as_weak();
        let c = cancel.clone();
        ui.on_play(move || {
            c.store(true, Ordering::Relaxed);
            play(s.clone(), w.clone());
        });
    }
    {
        let s = shared.clone();
        let w = ui.as_weak();
        let c = candidate.clone();
        ui.on_check(move || {
            if let Some(ui) = w.upgrade() {
                ui.set_busy(true);
                *c.lock().unwrap() = None;
                ui.set_update_ready(false);
                ui.set_progress_text("".into());
                ui.set_status("Checking for updates…".into());
            }
            check(s.clone(), w.clone(), c.clone(), false);
        });
    }
    {
        let s = shared.clone();
        let w = ui.as_weak();
        let c = candidate.clone();
        let stop = cancel.clone();
        ui.on_update(move || {
            let Some(m) = c.lock().unwrap().clone() else {
                return;
            };
            let consent = w.upgrade().is_some_and(|ui| ui.get_consent());
            stop.store(false, Ordering::Relaxed);
            if let Some(ui) = w.upgrade() {
                ui.set_busy(true);
            }
            let s = s.clone();
            let w = w.clone();
            let stop = stop.clone();
            worker::update(s, w, stop, m, consent);
        });
    }
    {
        let s = shared.clone();
        let w = ui.as_weak();
        let c = candidate.clone();
        ui.on_restore(move || {
            let consent = w.upgrade().is_some_and(|ui| ui.get_consent());
            let s = s.clone();
            let w = w.clone();
            let c = c.clone();
            std::thread::spawn(move || {
                if let Ok(u) = s.updater.lock() {
                    message(
                        &w,
                        match u.install.rollback(consent).and_then(|()| u.install.read()) {
                            Ok(state) => {
                                *c.lock().unwrap() = None;
                                let weak = w.clone();
                                let _ = slint::invoke_from_event_loop(move || {
                                    if let Some(ui) = weak.upgrade() {
                                        ui.set_update_ready(false);
                                        ui.set_consent(false);
                                        ui.set_version(
                                            format!(
                                                "Game v{} · {} · Launcher {}",
                                                state.current.version,
                                                state.current.channel,
                                                riff_racers_launcher::LAUNCHER_VERSION
                                            )
                                            .into(),
                                        );
                                    }
                                });
                                "Previous application restored; saves unchanged.".into()
                            }
                            Err(e) => e.to_string(),
                        },
                    );
                }
            });
        });
    }
    {
        let s = shared.clone();
        let w = ui.as_weak();
        let c = candidate.clone();
        ui.on_settings(move || {
            if let (Some(ui), Ok(mut u)) = (w.upgrade(), s.updater.try_lock()) {
                let channel = if ui.get_beta() { "beta" } else { "stable" };
                if let Err(e) = u.channel(channel, ui.get_consent()) {
                    ui.set_beta(u.settings.channel == "beta");
                    ui.set_status(e.to_string().into());
                }
                *c.lock().unwrap() = None;
                ui.set_update_ready(false);
                u.settings.auto_check = ui.get_auto_check();
                u.settings.auto_launch = ui.get_auto_launch();
                let _ = u.save_settings();
            }
        });
    }
    ui.show()?;
    ui.window().on_close_requested(|| {
        if !worker::running() {
            let _ = slint::quit_event_loop();
        }
        slint::CloseRequestResponse::HideWindow
    });
    if startup {
        ui.set_busy(true);
        ui.set_status("Checking for updates…".into());
        check(shared, ui.as_weak(), candidate, true);
    }
    slint::run_event_loop_until_quit()?;
    Ok(())
}
