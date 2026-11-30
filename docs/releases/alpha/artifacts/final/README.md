# Final build 0.1.0-alpha.1 — evidence

Built 2026-11-30 from `main` at `1db484effe47ae739737a267a20660cf085b8dba` with `./scripts/build-release.sh 0.1.0-alpha.1 beta linux|windows --distribution itch` (no `--rc`: the version is exactly `0.1.0-alpha.1`). Linux 12 min 38 s (includes the full validation gate), Windows 1 min 12 s (`build-times.txt`).

| File | What |
|---|---|
| `rc-manifest.json` | per-file SHA-256 of both bundles and both ZIPs, status `frozen` (`tools/release/rc_manifest.py verify` PASS) |
| `license-audit.json`, `audio-runtime-asset-list.csv` | `tools/release/license_audit.py` on both final bundles with the **regenerated** audio rights list (132 sounds, 122 CLEAR, 10 REVIEW, 0 unknown origin) |
| `audio-license-audit-regenerated.json` | the Sprint 4 audit report regenerated on today's inventory (the committed Sprint 4 file keeps its historical state) |
| `release-smoke-menus.png`, `release-smoke-race.png` | the real Linux **release** engine with a fresh profile: title (version line), main menu, Settings → Gameplay (UPDATE CHECK visible), race grid, GO, driving, pause |

ZIP SHA-256: Linux `6f9d623feddf53a769fd4aa6dfe7b29d273da89e1dfb9887673c2c422e9ec7a3` (148 103 498 B), Windows `ab3994030c34096750b69f4fbda6d5a5699e15a070ae48a0f168935cce03ade8` (141 769 881 B).
