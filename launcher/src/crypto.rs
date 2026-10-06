use anyhow::{Result, bail, ensure};
use base64::{Engine, engine::general_purpose::STANDARD};
use ed25519_dalek::{Signature, VerifyingKey};
use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::{collections::BTreeMap, io::Read};

pub const DOMAIN: &[u8] = b"Riff Racers update manifest v1\0";
pub fn digest(bytes: &[u8]) -> String {
    hex::encode(Sha256::digest(bytes))
}
pub fn file_hash(path: &std::path::Path) -> Result<String> {
    let mut input = std::fs::File::open(path)?;
    let mut hash = Sha256::new();
    let mut buf = [0; 65536];
    loop {
        let n = input.read(&mut buf)?;
        if n == 0 {
            break;
        }
        hash.update(&buf[..n]);
    }
    Ok(hex::encode(hash.finalize()))
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Envelope {
    schema_version: u32,
    signatures: Vec<Signed>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Signed {
    key_id: String,
    algorithm: String,
    manifest_sha256: String,
    signature: String,
}
pub fn verify(body: &[u8], sidecar: &[u8], keys: &BTreeMap<String, String>) -> Result<()> {
    ensure!(
        body.len() <= 262144 && sidecar.len() <= 16384,
        "Update metadata exceeds size limit"
    );
    let envelope: Envelope = serde_json::from_value(crate::json::parse(sidecar)?)?;
    ensure!(
        envelope.schema_version == 1 && envelope.signatures.len() <= 8,
        "Unsupported signature schema"
    );
    let hash = digest(body);
    let message = [DOMAIN, body].concat();
    for signed in envelope.signatures {
        if signed.algorithm != "ed25519" || signed.manifest_sha256 != hash {
            continue;
        }
        if let Some(key) = keys.get(&signed.key_id) {
            let raw: [u8; 32] = hex::decode(key)?
                .try_into()
                .map_err(|_| anyhow::anyhow!("Invalid trusted key"))?;
            let signature = Signature::from_slice(&STANDARD.decode(signed.signature)?)?;
            if VerifyingKey::from_bytes(&raw)?
                .verify_strict(&message, &signature)
                .is_ok()
            {
                return Ok(());
            }
        }
    }
    bail!(
        "The update manifest failed signature verification. Your current installation was not changed."
    )
}
