use crate::manifest::Artifact;
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::{
    collections::BTreeSet,
    fs::File,
    io::{Read, Write},
    path::Path,
};

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Inventory {
    pub schema_version: u32,
    pub files: Vec<Entry>,
}
#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Entry {
    pub path: String,
    pub size: u64,
    pub sha256: String,
    pub executable: bool,
}
pub fn safe_path(name: &str) -> Result<&str> {
    ensure!(
        name.len() <= 4096 && !name.contains(['<', '>', '"', '|', '?', '*']),
        "Invalid archive filename"
    );
    ensure!(
        !name.contains(['\\', ':', '\0']) && !name.starts_with('/'),
        "Unsafe archive path"
    );
    let relative = name
        .strip_prefix("RiffRacers/")
        .ok_or_else(|| anyhow::anyhow!("Unexpected archive root"))?;
    ensure!(!relative.is_empty(), "Empty archive path");
    for part in relative.split('/') {
        ensure!(
            !part.is_empty() && part != "." && part != ".." && !part.ends_with([' ', '.']),
            "Unsafe archive path"
        );
        ensure!(
            part.len() <= 240 && !part.chars().any(|c| c.is_control()),
            "Invalid archive filename"
        );
        let stem = part
            .split('.')
            .next()
            .unwrap_or_default()
            .to_ascii_uppercase();
        ensure!(
            !matches!(stem.as_str(), "CON" | "PRN" | "AUX" | "NUL")
                && !matches!(
                    stem.as_str(),
                    "COM¹" | "COM²" | "COM³" | "LPT¹" | "LPT²" | "LPT³"
                )
                && !(stem.len() == 4
                    && (stem.starts_with("COM") || stem.starts_with("LPT"))
                    && matches!(stem.as_bytes()[3], b'1'..=b'9')),
            "Reserved archive filename"
        );
    }
    Ok(relative)
}
pub fn extract(package: &Path, destination: &Path, artifact: &Artifact) -> Result<()> {
    ensure!(
        !destination.exists(),
        "Staging extraction directory already exists"
    );
    crate::storage::private_dir(destination)?;
    let mut zip = zip::ZipArchive::new(File::open(package)?)?;
    ensure!(
        zip.len() as u64 == artifact.file_count.unwrap_or(0),
        "Archive file count differs from signed metadata"
    );
    let mut seen = BTreeSet::new();
    let mut total = 0;
    for i in 0..zip.len() {
        let mut entry = zip.by_index(i)?;
        let relative = safe_path(entry.name())?.to_owned();
        ensure!(
            seen.insert(relative.to_lowercase()),
            "Duplicate archive path"
        );
        let kind = entry.unix_mode().unwrap_or(0o100644) & 0o170000;
        ensure!(
            !entry.is_dir() && matches!(kind, 0 | 0o100000),
            "Archive contains a link or special entry"
        );
        total += entry.size();
        ensure!(
            total <= artifact.unpacked_size.unwrap_or(0),
            "Archive exceeds signed extraction size"
        );
        let path = destination.join(&relative);
        std::fs::create_dir_all(path.parent().unwrap())?;
        let mut output = std::fs::OpenOptions::new()
            .create_new(true)
            .write(true)
            .open(path)?;
        let size = entry.size();
        let mut bytes = 0;
        let mut buf = [0; 65536];
        loop {
            let n = entry.read(&mut buf)?;
            if n == 0 {
                break;
            }
            bytes += n as u64;
            ensure!(bytes <= size, "Archive entry exceeds declared size");
            crate::storage::fault("extract")?;
            output.write_all(&buf[..n])?;
        }
        ensure!(bytes == size, "Truncated archive entry");
        output.sync_all()?;
    }
    ensure!(
        total == artifact.unpacked_size.unwrap_or(0),
        "Archive extraction size mismatch"
    );
    validate(destination, artifact)?;
    Ok(())
}
pub use crate::inventory::validate;
