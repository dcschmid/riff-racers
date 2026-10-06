use crate::{
    archive::{Inventory, safe_path},
    crypto,
    manifest::Artifact,
};
use anyhow::{Result, ensure};
use std::{collections::BTreeSet, path::Path};
pub fn validate(root: &Path, artifact: &Artifact) -> Result<Inventory> {
    let inventory_path = root.join("package-files.json");
    ensure!(
        std::fs::metadata(&inventory_path)?.len() <= 4 * 1024 * 1024,
        "Package inventory too large"
    );
    ensure!(
        Some(crypto::file_hash(&inventory_path)?) == artifact.inventory_sha256,
        "Package inventory checksum mismatch"
    );
    let inventory: Inventory = crate::storage::read_json(&inventory_path)?;
    ensure!(
        inventory.schema_version == 1
            && inventory.files.len() as u64 + 1 == artifact.file_count.unwrap_or(0),
        "Invalid package inventory"
    );
    let mut seen = BTreeSet::new();
    for entry in &inventory.files {
        safe_path(&format!("RiffRacers/{}", entry.path))?;
        ensure!(
            seen.insert(entry.path.to_lowercase()),
            "Duplicate inventory path"
        );
        let path = root.join(&entry.path);
        let info = std::fs::symlink_metadata(&path)?;
        ensure!(
            info.is_file()
                && !info.is_symlink()
                && info.len() == entry.size
                && crypto::file_hash(&path)? == entry.sha256,
            "Package file validation failed: {}",
            entry.path
        );
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            std::fs::set_permissions(
                &path,
                std::fs::Permissions::from_mode(if entry.executable { 0o755 } else { 0o644 }),
            )?;
        }
    }
    for name in [
        "game.projectc",
        "game.arci",
        "game.arcd",
        "game.dmanifest",
        "build-info.txt",
    ] {
        ensure!(
            root.join(name).is_file(),
            "Required game file missing: {name}"
        );
    }
    let info = std::fs::read_to_string(root.join("build-info.txt"))?;
    ensure!(
        info.lines().any(|l| l == "DISTRIBUTION=standalone"),
        "Package distribution mismatch"
    );
    let executable = if cfg!(windows) {
        "RiffRacers.exe"
    } else {
        "riff-racers"
    };
    ensure!(
        inventory
            .files
            .iter()
            .any(|e| e.path == executable && (cfg!(windows) || e.executable)),
        "Expected game executable missing or not executable"
    );
    if cfg!(windows) {
        ensure!(
            std::fs::read(root.join(executable))?.starts_with(b"MZ"),
            "Invalid Windows executable"
        );
    } else {
        let engines: Vec<_> = inventory
            .files
            .iter()
            .filter(|e| e.path.ends_with(".x86_64") && !e.path.contains('/'))
            .collect();
        ensure!(engines.len() == 2, "Expected Linux engines missing");
        for engine in engines {
            ensure!(
                engine.executable
                    && std::fs::read(root.join(&engine.path))?.starts_with(b"\x7fELF"),
                "Invalid Linux executable"
            );
        }
    }
    Ok(inventory)
}
