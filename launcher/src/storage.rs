use anyhow::{Result, ensure};
use serde::{Serialize, de::DeserializeOwned};
use std::{
    fs::OpenOptions,
    io::Write,
    path::{Path, PathBuf},
};

pub fn private_dir(path: &Path) -> Result<()> {
    ensure!(
        !path.is_symlink(),
        "Installation directory must not be a symlink"
    );
    std::fs::create_dir_all(path)?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        std::fs::set_permissions(path, std::fs::Permissions::from_mode(0o700))?;
    }
    Ok(())
}
pub fn random_id() -> Result<String> {
    let mut bytes = [0u8; 24];
    getrandom::getrandom(&mut bytes).map_err(|e| anyhow::anyhow!("Random source: {e}"))?;
    Ok(hex::encode(bytes))
}
pub fn read_json<T: DeserializeOwned>(path: &Path) -> Result<T> {
    ensure!(
        std::fs::metadata(path)?.len() <= 4 * 1024 * 1024,
        "Local metadata too large"
    );
    Ok(serde_json::from_slice(&std::fs::read(path)?)?)
}
pub fn sync_dir(path: &Path) -> Result<()> {
    #[cfg(unix)]
    std::fs::File::open(path)?.sync_all()?;
    #[cfg(windows)]
    let _ = path;
    Ok(())
}
pub fn atomic_json(path: &Path, value: &impl Serialize) -> Result<()> {
    let parent = path
        .parent()
        .ok_or_else(|| anyhow::anyhow!("Missing parent"))?;
    let temp = parent.join(format!(".{}.tmp", random_id()?));
    let result = (|| -> Result<()> {
        let mut file = OpenOptions::new()
            .create_new(true)
            .write(true)
            .open(&temp)?;
        file.write_all(&serde_json::to_vec_pretty(value)?)?;
        file.sync_all()?;
        fault(if path.ends_with("transaction.json") {
            "journal"
        } else if path.ends_with("install.json") {
            "pointer"
        } else {
            "settings"
        })?;
        replace(&temp, path)?;
        sync_dir(parent)
    })();
    let _ = std::fs::remove_file(temp);
    result
}
pub fn fault(phase: &str) -> Result<()> {
    #[cfg(feature = "local-test")]
    if phase == "download" && std::env::var("RR_TEST_FAILURE").is_ok_and(|s| s == "permission") {
        return Err(std::io::Error::from(std::io::ErrorKind::PermissionDenied).into());
    }
    #[cfg(feature = "local-test")]
    if std::env::var("RR_TEST_FAILURE").is_ok_and(|s| s == phase) {
        return Err(std::io::Error::from_raw_os_error(if cfg!(windows) { 112 } else { 28 }).into());
    }
    let _ = phase;
    Ok(())
}
#[cfg(not(windows))]
fn replace(from: &Path, to: &Path) -> Result<()> {
    Ok(std::fs::rename(from, to)?)
}
#[cfg(windows)]
fn replace(from: &Path, to: &Path) -> Result<()> {
    use std::os::windows::ffi::OsStrExt;
    use windows_sys::Win32::Storage::FileSystem::{
        MOVEFILE_REPLACE_EXISTING, MOVEFILE_WRITE_THROUGH, MoveFileExW,
    };
    let a: Vec<u16> = from.as_os_str().encode_wide().chain(Some(0)).collect();
    let b: Vec<u16> = to.as_os_str().encode_wide().chain(Some(0)).collect();
    ensure!(
        unsafe {
            MoveFileExW(
                a.as_ptr(),
                b.as_ptr(),
                MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH,
            )
        } != 0,
        "Cannot atomically replace installation state: {}",
        std::io::Error::last_os_error()
    );
    Ok(())
}
pub fn user_state() -> Result<PathBuf> {
    let root = if cfg!(windows) {
        std::env::var_os("LOCALAPPDATA").map(PathBuf::from)
    } else {
        std::env::var_os("XDG_STATE_HOME")
            .map(PathBuf::from)
            .or_else(|| std::env::var_os("HOME").map(|p| PathBuf::from(p).join(".local/state")))
    };
    let path = root
        .ok_or_else(|| anyhow::anyhow!("User state directory unavailable"))?
        .join("riff-racers-launcher");
    private_dir(&path)?;
    Ok(path)
}
pub fn log(message: &str) {
    if let Ok(dir) = user_state() {
        let path = dir.join("launcher.log");
        if std::fs::metadata(&path).is_ok_and(|m| m.len() > 1024 * 1024) {
            let _ = std::fs::rename(&path, dir.join("launcher.log.1"));
        }
        if let Ok(mut f) = OpenOptions::new().create(true).append(true).open(path) {
            let now = std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap_or_default()
                .as_secs();
            let _ = writeln!(f, "{now} {message}");
        }
    }
}
