# Save-file fixtures (ALPHA-15)

**Synthetic.** No player data, no real times or names. The numbers come from `game/app/save_fixtures.lua` (round on purpose: 1500 fans, a best time of 93.5 s).

The files are **real Defold save files** (the binary table format `sys.save` writes), made by the real engine on 2026-11-30: the five old-schema files are the `preferences.migration-backup` the game writes before it upgrades a profile, `schema5-…` is the profile the game wrote after upgrading `schema4`, `schema99-newer` and `schema-invalid-version` are profiles the game refused to touch, `damaged.preferences` is plain garbage.

Use: copy one file to `~/.local/share/riff_racers/preferences` (Linux) or `%APPDATA%\riff_racers\preferences` (Windows) of a throwaway profile (set `HOME` or `APPDATA` to an empty folder first) and start the game. `tools/release/save_scenarios.py` does exactly that. SHA-256 of every file: `SHA256SUMS`.
