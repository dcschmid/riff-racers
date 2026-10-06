# Launcher dependencies

Slint 1.18.1 runtime uses the Slint Royalty-free License (desktop application).
The accessible About launcher panel contains the required AboutSlint widget.
Slint compiler/build tools use their respective upstream licenses. Full locked
dependency license files accompany portable packages in launcher-licenses/.
Rustls, ureq, Ed25519-dalek, SHA2, ZIP, serde, semver, fs4 and platform crates are
listed at exact versions in Cargo.lock. No browser runtime is bundled.

Upstream license: https://github.com/slint-ui/slint/blob/v1.18.1/LICENSES/LicenseRef-Slint-Royalty-free-2.0.md
