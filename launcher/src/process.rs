use crate::{install::Installation, storage};
use anyhow::{Result, ensure};
use std::{
    path::Path,
    process::{Command, Stdio},
    time::{Duration, Instant},
};

#[cfg(target_os = "linux")]
pub fn ensure_not_running(versions: &Path) -> Result<()> {
    let root = versions.canonicalize()?;
    for process in std::fs::read_dir("/proc")? {
        let process = process?;
        if !process
            .file_name()
            .to_string_lossy()
            .bytes()
            .all(|b| b.is_ascii_digit())
        {
            continue;
        }
        if let Ok(executable) = std::fs::read_link(process.path().join("exe")) {
            ensure!(
                !executable.starts_with(&root),
                "A game executable is still running. Close it before updating."
            );
        }
    }
    Ok(())
}
#[cfg(windows)]
pub fn ensure_not_running(versions: &Path) -> Result<()> {
    use windows_sys::Win32::{
        Foundation::{CloseHandle, INVALID_HANDLE_VALUE},
        System::{
            Diagnostics::ToolHelp::{
                CreateToolhelp32Snapshot, PROCESSENTRY32W, Process32FirstW, Process32NextW,
                TH32CS_SNAPPROCESS,
            },
            Threading::{
                OpenProcess, PROCESS_QUERY_LIMITED_INFORMATION, QueryFullProcessImageNameW,
            },
        },
    };
    let root = versions
        .canonicalize()?
        .to_string_lossy()
        .trim_start_matches("\\\\?\\")
        .to_lowercase()
        + "\\";
    unsafe {
        let snapshot = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
        ensure!(
            snapshot != INVALID_HANDLE_VALUE,
            "Cannot inspect running games"
        );
        let mut entry: PROCESSENTRY32W = std::mem::zeroed();
        entry.dwSize = std::mem::size_of_val(&entry) as u32;
        let mut valid = Process32FirstW(snapshot, &mut entry);
        let mut running = false;
        while valid != 0 {
            let handle = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, entry.th32ProcessID);
            if !handle.is_null() {
                let mut buf = vec![0u16; 32768];
                let mut length = buf.len() as u32;
                if QueryFullProcessImageNameW(handle, 0, buf.as_mut_ptr(), &mut length) != 0 {
                    running |= String::from_utf16_lossy(&buf[..length as usize])
                        .to_lowercase()
                        .starts_with(&root);
                }
                CloseHandle(handle);
            }
            valid = Process32NextW(snapshot, &mut entry);
        }
        CloseHandle(snapshot);
        ensure!(
            !running,
            "A game executable is still running. Close it before updating."
        );
    }
    Ok(())
}
pub fn launch(install: &Installation, mut requested_check: impl FnMut()) -> Result<()> {
    let _lock = install.lock()?;
    let mut state = install.read()?;
    install.validate(&state.current)?;
    let game = install.path(&state.current)?;
    let session = storage::user_state()?.join(format!("session-{}", storage::random_id()?));
    storage::private_dir(&session)?;
    let token = storage::random_id()?;
    let mut command = Command::new(game.join(if cfg!(windows) {
        "RiffRacers.exe"
    } else {
        "riff-racers"
    }));
    #[cfg(unix)]
    {
        use std::os::unix::process::CommandExt;
        command.process_group(0);
    }
    command
        .current_dir(&game)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .arg(format!(
            "--config=launcher.session_dir={}",
            session.display()
        ))
        .arg(format!("--config=launcher.session_token={token}"))
        .arg(format!(
            "--config=launcher.version={}",
            crate::LAUNCHER_VERSION
        ));
    let mut child = command.spawn()?;
    let start = Instant::now();
    let mut ready = false;
    let mut healthy = false;
    #[cfg(all(unix, feature = "local-test"))]
    let mut test_stop = false;
    #[cfg(not(all(unix, feature = "local-test")))]
    let test_stop = false;
    storage::log(&format!(
        "game started version={} channel={}",
        state.current.version, state.current.channel
    ));
    let result = loop {
        if !ready
            && std::fs::read_to_string(session.join("ready")).is_ok_and(|s| {
                s.trim()
                    == format!(
                        "{token} {} {}",
                        state.current.version, state.current.save_version
                    )
            })
        {
            ready = true;
        }
        if ready && !healthy && start.elapsed() >= Duration::from_secs(10) {
            state.pending = false;
            state.save_watermark = state.save_watermark.max(state.current.save_version);
            storage::atomic_json(&install.state_path(), &state)?;
            healthy = true;
            storage::log("game startup proven healthy");
        }
        if std::fs::read_to_string(session.join("check")).is_ok_and(|s| s.trim() == token) {
            let _ = std::fs::remove_file(session.join("check"));
            requested_check();
        }
        #[cfg(all(unix, feature = "local-test"))]
        if std::env::var("RR_TEST_GAME_SECONDS")
            .ok()
            .and_then(|s| s.parse::<u64>().ok())
            .is_some_and(|s| start.elapsed().as_secs() >= s)
        {
            test_stop = true;
            unsafe {
                libc::kill(-(child.id() as i32), libc::SIGTERM);
            }
        }
        if let Some(status) = child.try_wait()? {
            if status.success() && ready {
                state.pending = false;
                state.save_watermark = state.save_watermark.max(state.current.save_version);
                storage::atomic_json(&install.state_path(), &state)?;
                break Ok(());
            }
            if state.pending {
                break Err(anyhow::anyhow!(
                    "The new game has not completed startup. Retry Play or restore the previous application. Saves remain unchanged."
                ));
            }
            if !status.success() && !test_stop {
                break Err(anyhow::anyhow!(
                    "The game exited unexpectedly. Retry Play or restore the previous application. Saves remain unchanged."
                ));
            }
            break Ok(());
        }
        std::thread::sleep(Duration::from_millis(200));
    };
    let _ = std::fs::remove_dir_all(session);
    result
}
