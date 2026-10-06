#![cfg_attr(windows, windows_subsystem = "windows")]
use anyhow::{Result, ensure};
use riff_racers_launcher::{config::Config, updater::Updater};
#[cfg(feature = "ui")]
mod ui;
fn main() {
    if let Err(error) = run() {
        riff_racers_launcher::storage::log(&format!("launcher error: {error:#}"));
        eprintln!("{error:#}");
        std::process::exit(1);
    }
}
fn run() -> Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let mut config = Config::embedded()?;
    let value = |flag: &str| {
        args.iter()
            .position(|a| a == flag)
            .and_then(|i| args.get(i + 1))
            .cloned()
    };
    if let Some(path) = value("--config") {
        ensure!(
            cfg!(feature = "local-test"),
            "Runtime endpoint overrides require a local-test build"
        );
        config = riff_racers_launcher::storage::read_json(std::path::Path::new(&path))?;
    }
    let root = value("--root")
        .map(std::path::PathBuf::from)
        .unwrap_or(std::env::current_exe()?.parent().unwrap().to_path_buf());
    let mut updater = Updater::new(root, config)?;
    if let Some(channel) = value("--channel") {
        updater.channel(&channel, args.contains(&"--confirm-channel".into()))?;
    }
    if args.contains(&"--status".into()) {
        println!(
            "{}",
            serde_json::to_string_pretty(&updater.install.read()?)?
        );
        return Ok(());
    }
    if args.contains(&"--restore".into()) {
        return updater
            .install
            .rollback(args.contains(&"--confirm-restore".into()));
    }
    if args.contains(&"--launch".into()) {
        return riff_racers_launcher::process::launch(&updater.install, || {});
    }
    if args.contains(&"--check".into()) || args.contains(&"--update".into()) {
        let m = updater.check()?;
        println!("{} {}", m.version, m.channel);
        if args.contains(&"--update".into()) {
            updater.update(&m, args.contains(&"--confirm-downgrade".into()), |event| {
                if let riff_racers_launcher::updater::Event::Message(s) = event {
                    println!("{s}");
                }
                true
            })?;
        }
        return Ok(());
    }
    #[cfg(feature = "ui")]
    return ui::run(updater);
    #[cfg(not(feature = "ui"))]
    anyhow::bail!("This build requires a command such as --check, --update or --launch")
}
