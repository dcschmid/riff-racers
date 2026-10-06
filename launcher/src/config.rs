use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use url::Url;

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Config {
    pub offline: bool,
    pub base_url: String,
    pub keys: BTreeMap<String, String>,
}
impl Config {
    pub fn embedded() -> Result<Self> {
        let config: Self = serde_json::from_str(env!("RR_EMBEDDED_CONFIG"))?;
        config.validate()?;
        Ok(config)
    }
    pub fn validate(&self) -> Result<()> {
        if !self.offline {
            validate_url(&self.base_url)?;
            ensure!(
                !self.keys.is_empty(),
                "No trusted update signing keys configured"
            );
        }
        for (id, key) in &self.keys {
            ensure!(!id.is_empty() && id.len() <= 64, "Invalid signing key ID");
            ensure!(hex::decode(key)?.len() == 32, "Invalid public key");
        }
        Ok(())
    }
    pub fn endpoint(&self, channel: &str) -> Result<String> {
        ensure!(
            matches!(channel, "stable" | "beta"),
            "Unsupported update channel"
        );
        ensure!(
            !self.offline,
            "Automatic updates are not configured in this launcher. You can play offline."
        );
        Ok(format!(
            "{}/{channel}/latest.json",
            self.base_url.trim_end_matches('/')
        ))
    }
}
pub fn validate_url(value: &str) -> Result<Url> {
    let url = Url::parse(value)?;
    ensure!(
        url.username().is_empty() && url.password().is_none() && url.fragment().is_none(),
        "Update URL contains credentials or a fragment"
    );
    let local = cfg!(feature = "local-test")
        && url.scheme() == "http"
        && matches!(url.host_str(), Some("127.0.0.1" | "[::1]"));
    ensure!(
        url.scheme() == "https" || local,
        "Update URLs must use HTTPS"
    );
    Ok(url)
}
