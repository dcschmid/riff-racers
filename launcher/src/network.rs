use crate::config::validate_url;
use anyhow::{Result, ensure};
use std::{
    io::{Read, Write},
    time::{Duration, Instant},
};

fn request(url: &str, seconds: u64) -> Result<ureq::Response> {
    let agent = ureq::AgentBuilder::new()
        .redirects(0)
        .timeout_connect(Duration::from_secs(5))
        .timeout_read(Duration::from_secs(30))
        .timeout(Duration::from_secs(seconds))
        .build();
    let mut target = validate_url(url)?;
    for _ in 0..=3 {
        let response = agent.get(target.as_str()).call().map_err(|e| match e {
            ureq::Error::Status(code, _) => anyhow::anyhow!("Update server returned HTTP {code}"),
            _ => anyhow::anyhow!("Could not connect to the update server"),
        })?;
        if (300..400).contains(&response.status()) {
            target = target.join(
                response
                    .header("Location")
                    .ok_or_else(|| anyhow::anyhow!("Invalid redirect"))?,
            )?;
            validate_url(target.as_str())?;
        } else {
            return Ok(response);
        }
    }
    anyhow::bail!("Too many update redirects")
}
fn get(url: &str, seconds: u64) -> Result<ureq::Response> {
    let url = url.to_owned();
    let (tx, rx) = std::sync::mpsc::sync_channel(1);
    std::thread::spawn(move || {
        let _ = tx.send(request(&url, seconds));
    });
    rx.recv_timeout(Duration::from_secs(5))
        .map_err(|_| anyhow::anyhow!("Update connection timed out"))?
}
pub fn metadata(url: &str, limit: usize) -> Result<Vec<u8>> {
    let mut bytes = Vec::new();
    get(url, 10)?
        .into_reader()
        .take(limit as u64 + 1)
        .read_to_end(&mut bytes)?;
    ensure!(bytes.len() <= limit, "Update metadata exceeds size limit");
    Ok(bytes)
}
pub fn download(
    url: &str,
    path: &std::path::Path,
    size: u64,
    mut progress: impl FnMut(u64) -> bool,
) -> Result<()> {
    let mut input = get(url, 1800)?.into_reader();
    let mut output = std::fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(path)?;
    let started = Instant::now();
    let mut total = 0;
    let mut buf = [0; 65536];
    loop {
        ensure!(
            started.elapsed() < Duration::from_secs(1800),
            "Download timed out"
        );
        ensure!(progress(total), "Download cancelled");
        let n = input.read(&mut buf)?;
        if n == 0 {
            break;
        }
        total += n as u64;
        ensure!(total <= size, "Download exceeds signed package size");
        crate::storage::fault("download")?;
        output.write_all(&buf[..n])?;
    }
    ensure!(
        total == size,
        "Download was interrupted or has the wrong size"
    );
    output.sync_all()?;
    progress(total);
    Ok(())
}
