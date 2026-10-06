use anyhow::{Result, ensure};
use semver::Version;
use serde::{Deserialize, Serialize};
use std::{cmp::Ordering, collections::BTreeMap};

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Artifact {
    pub filename: String,
    pub sha256: String,
    pub size: u64,
    pub url: Option<String>,
    pub unpacked_size: Option<u64>,
    pub file_count: Option<u64>,
    pub inventory_sha256: Option<String>,
    pub distribution: Option<String>,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct Manifest {
    pub schema_version: u32,
    pub game: String,
    pub version: String,
    pub save_version: u32,
    pub channel: String,
    pub mandatory: bool,
    pub mandatory_reason: Option<String>,
    pub notes: Vec<String>,
    pub platforms: BTreeMap<String, Artifact>,
}
pub fn platform() -> &'static str {
    if cfg!(windows) {
        "windows-x86_64"
    } else {
        "linux-x86_64"
    }
}
pub fn valid_hash(s: &str) -> bool {
    s.len() == 64
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}
pub fn compare(a: &str, b: &str) -> Result<Ordering> {
    Ok(Version::parse(a)?.cmp_precedence(&Version::parse(b)?))
}
impl Manifest {
    pub fn parse(bytes: &[u8], channel: &str) -> Result<Self> {
        // Parse only after authenticity verification. Schema checks precede interpretation.
        let value = crate::json::parse(bytes)?;
        ensure!(
            value.get("schema_version").and_then(|v| v.as_u64()) == Some(1),
            "This launcher does not support the update manifest schema"
        );
        let m: Self = serde_json::from_value(value)?;
        ensure!(
            m.game == "Riff Racers" && m.channel == channel && matches!(channel, "stable" | "beta"),
            "Manifest product or channel mismatch"
        );
        ensure!(m.version.len() <= 128, "Version label exceeds limit");
        Version::parse(&m.version)?;
        ensure!(m.save_version > 0, "Invalid save schema version");
        ensure!(
            m.notes.len() <= 100 && m.notes.iter().all(|s| s.len() <= 2048),
            "Release notes exceed limit"
        );
        ensure!(
            !m.mandatory
                || m.mandatory_reason
                    .as_ref()
                    .is_some_and(|s| !s.trim().is_empty()),
            "Mandatory update lacks a reason"
        );
        ensure!(
            m.mandatory_reason.as_ref().is_none_or(|s| s.len() <= 2048),
            "Mandatory reason exceeds limit"
        );
        let a = m.artifact()?;
        ensure!(
            a.distribution.as_deref() == Some("standalone"),
            "This package is not a standalone application update"
        );
        ensure!(
            valid_hash(&a.sha256) && a.size > 0 && a.size <= 2 * 1024 * 1024 * 1024,
            "Invalid package size or checksum"
        );
        ensure!(
            a.filename.len() <= 240
                && a.filename.starts_with("RiffRacers-Demo-v")
                && a.filename.ends_with(".zip")
                && !a.filename.contains(['/', '\\', ':']),
            "Invalid package filename"
        );
        ensure!(
            a.unpacked_size
                .is_some_and(|n| n > 0 && n <= 8 * 1024 * 1024 * 1024)
                && a.file_count.is_some_and(|n| n > 0 && n <= 20000),
            "Package extraction limits missing or invalid"
        );
        ensure!(
            a.inventory_sha256.as_deref().is_some_and(valid_hash),
            "Package inventory checksum missing"
        );
        crate::config::validate_url(
            a.url
                .as_deref()
                .ok_or_else(|| anyhow::anyhow!("Package URL missing"))?,
        )?;
        Ok(m)
    }
    pub fn artifact(&self) -> Result<&Artifact> {
        self.platforms
            .get(platform())
            .ok_or_else(|| anyhow::anyhow!("No update for this platform"))
    }
}
