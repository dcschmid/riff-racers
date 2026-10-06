use base64::{Engine, engine::general_purpose::STANDARD};
use ed25519_dalek::{Signer, SigningKey};
use riff_racers_launcher::{archive::safe_path, config, crypto, json, manifest::compare};
use std::collections::BTreeMap;

#[test]
fn semantic_precedence() {
    assert!(compare("0.10.0", "0.9.0").unwrap().is_gt());
    assert!(compare("0.5.0-beta.10", "0.5.0-beta.2").unwrap().is_gt());
    assert!(compare("0.5.0-beta", "0.5.0").unwrap().is_lt());
    assert!(compare("1.0.0+a", "1.0.0+b").unwrap().is_eq());
    for invalid in ["01.0.0", "0.1", "1.0.0-01", "dev"] {
        assert!(compare(invalid, "1.0.0").is_err());
    }
}
#[test]
fn rejects_unsafe_paths() {
    for name in [
        "RiffRacers/../evil",
        "/evil",
        "C:/evil",
        "RiffRacers/C:/evil",
        "RiffRacers/a\\b",
        "RiffRacers//evil",
        "RiffRacers/CON.txt",
        "RiffRacers/com1",
        "RiffRacers/COM¹.txt",
        "RiffRacers/LPT²",
        "RiffRacers/a.",
        "RiffRacers/./a",
        "Other/game",
    ] {
        assert!(safe_path(name).is_err(), "{name}");
    }
    assert_eq!(
        safe_path("RiffRacers/lib/libfoo.so").unwrap(),
        "lib/libfoo.so"
    );
}

#[test]
fn manifest_contract_rejects_incompatible_metadata() {
    use riff_racers_launcher::manifest::{Manifest, platform};
    let mut value = serde_json::json!({
        "schema_version":1,"game":"Riff Racers","version":"0.10.0-beta.1",
        "save_version":4,"channel":"beta","mandatory":false,"notes":["Plain notes"],
        "platforms":{platform():{"filename":"RiffRacers-Demo-v0.10.0-beta.1.zip",
        "sha256":"a".repeat(64),"size":100,"url":"https://example.invalid/package.zip",
        "unpacked_size":1000,"file_count":10,"inventory_sha256":"b".repeat(64),
        "distribution":"standalone"}}
    });
    let parse =
        |v: &serde_json::Value, channel| Manifest::parse(&serde_json::to_vec(v).unwrap(), channel);
    assert!(parse(&value, "beta").is_ok());
    assert!(parse(&value, "stable").is_err());
    assert!(parse(&value, "dev").is_err());
    value["schema_version"] = 2.into();
    assert!(parse(&value, "beta").is_err());
    value["schema_version"] = 1.into();
    value["mandatory"] = true.into();
    assert!(parse(&value, "beta").is_err());
    value["mandatory_reason"] = "Critical fix".into();
    assert!(parse(&value, "beta").is_ok());
    for distribution in ["steam", "itch", "web"] {
        value["platforms"][platform()]["distribution"] = distribution.into();
        assert!(parse(&value, "beta").is_err());
    }
}
#[test]
fn duplicates_and_transport_fail_closed() {
    assert!(json::parse(br#"{"a":{"b":1,"b":2}}"#).is_err());
    for url in [
        "http://example.invalid",
        "https://user:secret@example.invalid",
        "file:///etc/passwd",
        "https://example.invalid/#fragment",
    ] {
        assert!(config::validate_url(url).is_err());
    }
    assert!(config::validate_url("https://example.invalid/releases").is_ok());
}
#[test]
fn signatures_bind_exact_bytes_and_trusted_key() {
    let mut seed = [0u8; 32];
    getrandom::getrandom(&mut seed).unwrap();
    let key = SigningKey::from_bytes(&seed);
    let body = br#"{"schema_version":1}"#;
    let message = [crypto::DOMAIN, body].concat();
    let signature = key.sign(&message);
    let sidecar = serde_json::to_vec(&serde_json::json!({"schema_version":1,"signatures":[{"key_id":"test","algorithm":"ed25519","manifest_sha256":crypto::digest(body),"signature":STANDARD.encode(signature.to_bytes())}]})).unwrap();
    let keys = BTreeMap::from([("test".into(), hex::encode(key.verifying_key().as_bytes()))]);
    assert!(crypto::verify(body, &sidecar, &keys).is_ok());
    assert!(crypto::verify(b"tampered", &sidecar, &keys).is_err());
    assert!(crypto::verify(body, &sidecar, &BTreeMap::new()).is_err());
    seed[0] ^= 1;
    let wrong = SigningKey::from_bytes(&seed);
    assert!(
        crypto::verify(
            body,
            &sidecar,
            &BTreeMap::from([("test".into(), hex::encode(wrong.verifying_key().as_bytes()))])
        )
        .is_err()
    );
}
