use super::*;
static RUNNING: AtomicBool = AtomicBool::new(false);
pub fn running() -> bool {
    RUNNING.load(Ordering::Relaxed)
}
pub fn check(
    shared: Shared,
    weak: slint::Weak<Launcher>,
    candidate: Arc<Mutex<Option<Manifest>>>,
    auto_play: bool,
) {
    std::thread::spawn(move || {
        let result = (|| -> Result<(Manifest, bool, bool, String)> {
            let mut updater = shared.updater.lock().unwrap();
            let m = updater.check()?;
            let current = updater.install.read()?;
            Ok((
                m.clone(),
                compare(&m.version, &current.current.version)?.is_gt(),
                compare(&m.version, &current.current.version)?.is_lt(),
                current.current.version,
            ))
        })();
        match result {
            Ok((m, newer, older, installed)) => {
                *candidate.lock().unwrap() = Some(m.clone());
                let w = weak.clone();
                let s = shared.clone();
                let _ = slint::invoke_from_event_loop(move || {
                    if let Some(ui) = w.upgrade() {
                        ui.set_busy(false);
                        ui.set_update_ready(newer || older);
                        ui.set_notes(
                            [
                                m.mandatory_reason.clone().unwrap_or_default(),
                                m.notes.join("\n"),
                            ]
                            .into_iter()
                            .filter(|s| !s.is_empty())
                            .collect::<Vec<_>>()
                            .join("\n")
                            .into(),
                        );
                        ui.set_status(if newer { format!("Update available: v{} · {:.1} MB{}", m.version, m.artifact().unwrap().size as f64 / 1e6, if m.mandatory { " · Important update" } else { "" }) } else if older { format!("v{} is older than installed v{installed}. Confirm this downgrade; older builds may open saves read-only.", m.version) } else { "Up to date".into() }.into());
                        if auto_play && !newer && !older && !running() {
                            play(s, ui.as_weak());
                        }
                    }
                });
            }
            Err(e) => message(&weak, format!("Could not check for updates. {e}")),
        }
    });
}
pub fn play(shared: Shared, weak: slint::Weak<Launcher>) {
    if RUNNING.swap(true, Ordering::Relaxed) {
        return;
    }
    if let Some(ui) = weak.upgrade() {
        let _ = ui.hide();
    }
    std::thread::spawn(move || {
        let install = riff_racers_launcher::install::Installation {
            root: shared.root.clone(),
        };
        let show = weak.clone();
        let mut opened = false;
        let result = riff_racers_launcher::process::launch(&install, || {
            opened = true;
            let w = show.clone();
            let _ = slint::invoke_from_event_loop(move || {
                if let Some(ui) = w.upgrade() {
                    ui.set_status("Close the game, then select Check / Retry.".into());
                    let _ = ui.show();
                    ui.invoke_check();
                }
            });
        });
        RUNNING.store(false, Ordering::Relaxed);
        if let Err(e) = result {
            let _ = slint::invoke_from_event_loop(move || {
                if let Some(ui) = weak.upgrade() {
                    ui.set_status(e.to_string().into());
                    ui.set_busy(false);
                    let _ = ui.show();
                }
            });
        } else if !opened {
            let _ = slint::quit_event_loop();
        }
    });
}

pub fn update(
    s: Shared,
    w: slint::Weak<Launcher>,
    stop: Arc<AtomicBool>,
    m: Manifest,
    consent: bool,
) {
    std::thread::spawn(move || {
        let updater = s.updater.lock().unwrap();
        let auto = updater.settings.auto_launch;
        let result = updater.update(&m, consent, |event| {
            let weak = w.clone();
            let _ = slint::invoke_from_event_loop(move || {
                if let Some(ui) = weak.upgrade() {
                    match event {
                        Event::Message(text) => ui.set_status(text.into()),
                        Event::Progress {
                            filename,
                            downloaded,
                            total,
                        } => {
                            ui.set_progress(downloaded as f32 / total as f32);
                            ui.set_progress_text(
                                format!(
                                    "{filename}\n{downloaded} / {total} bytes · {}%",
                                    downloaded * 100 / total
                                )
                                .into(),
                            );
                        }
                    }
                }
            });
            !stop.load(Ordering::Relaxed)
        });
        drop(updater);
        match result {
            Ok(()) => {
                let weak = w.clone();
                let version = m.version.clone();
                let _ = slint::invoke_from_event_loop(move || {
                    if let Some(ui) = weak.upgrade() {
                        ui.set_recoverable(true);
                        ui.set_update_ready(false);
                        ui.set_version(
                            format!(
                                "Game v{version} · {} · Launcher {}",
                                m.channel,
                                riff_racers_launcher::LAUNCHER_VERSION
                            )
                            .into(),
                        );
                    }
                });
                message(&w, "Update installed. Ready to play.".into());
                if auto {
                    let s = s.clone();
                    let w = w.clone();
                    let _ = slint::invoke_from_event_loop(move || play(s, w));
                }
            }
            Err(e) => message(&w, e.to_string()),
        }
    });
}
