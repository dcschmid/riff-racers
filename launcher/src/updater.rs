use crate::{
    config::Config,
    install::Installation,
    manifest::{Manifest, compare},
    storage,
};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::{collections::BTreeMap, path::PathBuf};

#[derive(Clone, Deserialize, Serialize)]
pub struct Settings {
    pub channel: String,
    pub auto_check: bool,
    pub auto_launch: bool,
    pub highest: BTreeMap<String, String>,
}
impl Default for Settings {
    fn default() -> Self {
        Self {
            channel: "stable".into(),
            auto_check: true,
            auto_launch: true,
            highest: BTreeMap::new(),
        }
    }
}
pub struct Updater {
    pub install: Installation,
    pub config: Config,
    pub settings: Settings,
}
#[derive(Clone)]
pub enum Event {
    Message(String),
    Progress {
        filename: String,
        downloaded: u64,
        total: u64,
    },
}
impl Updater {
    pub fn new(root: PathBuf, config: Config) -> Result<Self> {
        config.validate()?;
        let install = Installation::new(root)?;
        install.recover()?;
        let path = install.root.join("launcher-data/settings.json");
        let settings = if path.exists() {
            storage::read_json(&path)?
        } else {
            Settings::default()
        };
        ensure!(
            matches!(settings.channel.as_str(), "stable" | "beta"),
            "Unsupported configured update channel"
        );
        storage::log(&format!(
            "launcher={} platform={} game={} channel={}",
            crate::LAUNCHER_VERSION,
            crate::manifest::platform(),
            install.read()?.current.version,
            settings.channel
        ));
        Ok(Self {
            install,
            config,
            settings,
        })
    }
    pub fn save_settings(&self) -> Result<()> {
        storage::atomic_json(
            &self.install.root.join("launcher-data/settings.json"),
            &self.settings,
        )
    }
    pub fn channel(&mut self, channel: &str, consent: bool) -> Result<()> {
        ensure!(
            matches!(channel, "stable" | "beta"),
            "Unsupported update channel"
        );
        ensure!(
            consent || self.settings.channel == channel,
            "Confirm channel change. Beta may upgrade saves; older Stable builds may open them read-only."
        );
        self.settings.channel = channel.into();
        self.save_settings()
    }
    pub fn check(&mut self) -> Result<Manifest> {
        let url = self.config.endpoint(&self.settings.channel)?;
        let body = crate::network::metadata(&url, 262144)?;
        let signatures = crate::network::metadata(&(url + ".sig"), 16384)?;
        crate::crypto::verify(&body, &signatures, &self.config.keys)?;
        let manifest = Manifest::parse(&body, &self.settings.channel)?;
        if let Some(highest) = self.settings.highest.get(&self.settings.channel) {
            ensure!(
                !compare(&manifest.version, highest)?.is_lt(),
                "The update server returned an older authenticated release. Current game remains available."
            );
        }
        self.settings
            .highest
            .insert(self.settings.channel.clone(), manifest.version.clone());
        self.save_settings()?;
        storage::log(&format!(
            "authenticated update check version={} channel={}",
            manifest.version, manifest.channel
        ));
        Ok(manifest)
    }
    pub fn update(
        &self,
        manifest: &Manifest,
        downgrade_consent: bool,
        mut event: impl FnMut(Event) -> bool,
    ) -> Result<()> {
        ensure!(
            manifest.channel == self.settings.channel,
            "Update channel changed. Check again before installing."
        );
        let _lock = self.install.lock()?;
        let current = self.install.read()?;
        ensure!(
            !current.pending,
            "Prove the current game can start, or restore the previous application, before installing another update"
        );
        let order = compare(&manifest.version, &current.current.version)?;
        ensure!(
            manifest.save_version >= current.save_watermark || downgrade_consent,
            "This build uses save schema {}, below the previously started schema {}. Saves may open read-only. Confirm before installation.",
            manifest.save_version,
            current.save_watermark
        );
        ensure!(
            !order.is_lt() || downgrade_consent,
            "Confirm downgrade before installation. Player saves remain unchanged and may require a newer game."
        );
        ensure!(
            !order.is_eq(),
            "This version is already installed; no replacement is allowed for the same version"
        );
        let artifact = manifest.artifact()?;
        let required = artifact.size
            + artifact.unpacked_size.unwrap()
            + (64 * 1024 * 1024).max((artifact.size + artifact.unpacked_size.unwrap()) / 20);
        storage::fault("space")?;
        ensure!(
            fs4::available_space(&self.install.root)? >= required,
            "Not enough free disk space. Free at least {required} bytes and retry. Current game is unchanged."
        );
        let stage = self
            .install
            .root
            .join("launcher-data/staging")
            .join(storage::random_id()?);
        storage::private_dir(&stage)?;
        let result = (|| -> Result<()> {
            event(Event::Message("Downloading update…".into()));
            let package = stage.join("package.zip.partial");
            crate::network::download(
                artifact.url.as_deref().unwrap(),
                &package,
                artifact.size,
                |downloaded| {
                    event(Event::Progress {
                        filename: artifact.filename.clone(),
                        downloaded,
                        total: artifact.size,
                    })
                },
            )?;
            event(Event::Message("Verifying package…".into()));
            ensure!(
                crate::crypto::file_hash(&package)? == artifact.sha256,
                "The downloaded update failed integrity verification. Your current installation was not changed."
            );
            storage::log("downloaded package SHA-256 verified");
            event(Event::Message("Validating staged installation…".into()));
            let extracted = stage.join("game");
            crate::archive::extract(&package, &extracted, artifact)?;
            storage::log("staged archive and inventory validated");
            // Release download lock only after validation; activation acquires its own game lock.
            drop(_lock);
            event(Event::Message("Installing update…".into()));
            self.install
                .activate(&extracted, manifest, &current.current.artifact.sha256)
        })();
        let _ = std::fs::remove_dir_all(stage);
        if result.is_ok() {
            storage::log("update installation completed");
        } else {
            storage::log("update failed; current pointer preserved or recovery journal available");
        }
        result
    }
}
