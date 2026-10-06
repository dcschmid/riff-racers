use crate::{
    manifest::{Artifact, Manifest},
    storage,
};
use anyhow::{Result, ensure};
use fs4::FileExt;
use serde::{Deserialize, Serialize};
use std::{
    fs::File,
    path::{Path, PathBuf},
};

#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct Receipt {
    pub version: String,
    pub save_version: u32,
    pub channel: String,
    pub artifact: Artifact,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct State {
    pub schema_version: u32,
    pub current: Receipt,
    pub previous: Option<Receipt>,
    pub pending: bool,
    pub save_watermark: u32,
}
pub struct Installation {
    pub root: PathBuf,
}
impl Installation {
    pub fn new(root: PathBuf) -> Result<Self> {
        storage::private_dir(&root.join("launcher-data"))?;
        storage::private_dir(&root.join("launcher-data/staging"))?;
        storage::private_dir(&root.join("app/versions"))?;
        Ok(Self { root })
    }
    pub fn state_path(&self) -> PathBuf {
        self.root.join("launcher-data/install.json")
    }
    pub fn read(&self) -> Result<State> {
        let s: State = storage::read_json(&self.state_path())?;
        ensure!(s.schema_version == 1, "Unsupported installation metadata");
        self.path(&s.current)?;
        Ok(s)
    }
    pub fn path(&self, receipt: &Receipt) -> Result<PathBuf> {
        ensure!(
            crate::manifest::valid_hash(&receipt.artifact.sha256),
            "Invalid installed package identity"
        );
        let path = self
            .root
            .join("app/versions")
            .join(&receipt.artifact.sha256);
        ensure!(!path.is_symlink(), "Installed game directory is a symlink");
        Ok(path)
    }
    pub fn lock(&self) -> Result<File> {
        let f = std::fs::OpenOptions::new()
            .create(true)
            .truncate(false)
            .read(true)
            .write(true)
            .open(self.root.join("launcher-data/game.lock"))?;
        f.try_lock_exclusive().map_err(|_| {
            anyhow::anyhow!("The game or another launcher is running. Close it before updating.")
        })?;
        crate::process::ensure_not_running(&self.root.join("app/versions"))?;
        Ok(f)
    }
    pub fn recover(&self) -> Result<()> {
        let journal = self.root.join("launcher-data/transaction.json");
        if journal.exists() {
            let _lock = self.lock()?;
            let old: State = storage::read_json(&journal)?;
            let current = self.read();
            if !current
                .as_ref()
                .is_ok_and(|s| self.validate(&s.current).is_ok())
            {
                self.validate(&old.current)?;
                storage::atomic_json(&self.state_path(), &old)?;
            }
            std::fs::remove_file(journal)?;
            storage::sync_dir(&self.root.join("launcher-data"))?;
        }
        Ok(())
    }
    pub fn validate(&self, r: &Receipt) -> Result<()> {
        crate::archive::validate(&self.path(r)?, &r.artifact)?;
        let info = std::fs::read_to_string(self.path(r)?.join("build-info.txt"))?;
        for expected in [
            format!("GAME_VERSION={}", r.version),
            format!("SAVE_VERSION={}", r.save_version),
            format!("BUILD_CHANNEL={}", r.channel),
        ] {
            ensure!(
                info.lines().any(|l| l == expected),
                "Installed version metadata mismatch"
            );
        }
        Ok(())
    }
    pub fn activate(
        &self,
        extracted: &Path,
        manifest: &Manifest,
        expected_current: &str,
    ) -> Result<()> {
        let _lock = self.lock()?;
        let old = self.read()?;
        ensure!(
            old.current.artifact.sha256 == expected_current,
            "The installation changed while downloading. Check for updates again."
        );
        let receipt = Receipt {
            version: manifest.version.clone(),
            save_version: manifest.save_version,
            channel: manifest.channel.clone(),
            artifact: manifest.artifact()?.clone(),
        };
        let final_path = self.path(&receipt)?;
        if !final_path.exists() {
            std::fs::rename(extracted, &final_path)?;
        }
        storage::sync_dir(final_path.parent().unwrap())?;
        self.validate(&receipt)?;
        let journal = self.root.join("launcher-data/transaction.json");
        storage::atomic_json(&journal, &old)?;
        let new = State {
            schema_version: 1,
            current: receipt,
            previous: Some(old.current),
            pending: true,
            save_watermark: old.save_watermark,
        };
        storage::atomic_json(&self.state_path(), &new)?;
        std::fs::remove_file(journal)?;
        storage::sync_dir(&self.root.join("launcher-data"))?;
        self.cleanup(&new)?;
        storage::log("install activated; first startup pending");
        Ok(())
    }
    pub fn rollback(&self, consent: bool) -> Result<()> {
        ensure!(
            consent,
            "Confirm application rollback; player saves will remain unchanged"
        );
        let _lock = self.lock()?;
        let old = self.read()?;
        let previous = old
            .previous
            .clone()
            .ok_or_else(|| anyhow::anyhow!("No previous version available"))?;
        self.validate(&previous)?;
        let new = State {
            current: previous,
            previous: Some(old.current.clone()),
            pending: true,
            ..old.clone()
        };
        let journal = self.root.join("launcher-data/transaction.json");
        storage::atomic_json(&journal, &old)?;
        storage::atomic_json(&self.state_path(), &new)?;
        std::fs::remove_file(journal)?;
        storage::log("previous application restored; saves untouched");
        Ok(())
    }
    fn cleanup(&self, state: &State) -> Result<()> {
        for item in std::fs::read_dir(self.root.join("app/versions"))? {
            let item = item?;
            let name = item.file_name().to_string_lossy().into_owned();
            if crate::manifest::valid_hash(&name)
                && name != state.current.artifact.sha256
                && state
                    .previous
                    .as_ref()
                    .is_none_or(|p| p.artifact.sha256 != name)
                && !item.path().is_symlink()
            {
                std::fs::remove_dir_all(item.path())?;
            }
        }
        Ok(())
    }
}
