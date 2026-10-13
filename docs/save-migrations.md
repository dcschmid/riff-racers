# Persistent saves and migrations

`game/core/progression/profile.lua` remains the canonical combined progression
and settings API. `preferences` aliases it. Data includes Fans, challenges,
unlocks/equipment, solo/co-op records, campaign trophies, difficulty, assists,
volumes, deadzone and intro state. The application version does not change its path.

The existing path is `sys.get_save_file("riff_racers", "preferences")`:
on this pinned Linux engine, `$XDG_DATA_HOME/riff_racers/preferences` (default
`~/.local/share/riff_racers/preferences`), and normally
`%APPDATA%\riff_racers\preferences` on Windows. Defold chooses the exact platform
location. The existing `racing.preferences` suffix supports isolated QA profiles.
HTML5 uses the engine's virtual filesystem persisted in IndexedDB for the hosting
origin. Changing origin/browser profile or clearing browser storage changes/removes
that save; deploy in place on a stable origin. Private mode/storage quota can deny
persistence. Never copy save paths into the application archive or updater install.

Schema **4** is authored separately in `game/core/version.lua`. All newly written
profiles have `version`. Unversioned historical preferences are treated as v1.
`migrations.lua` implements only the historical sequential 1→2→3→4 additions:
progression, cooperative records, campaign. It copies input before applying steps;
the existing sanitizer preserves valid settings/records and defaults missing or
unknown settings safely.

Load/migration policy:

1. Load primary; unreadable primary can use `.backup` for a read-only session.
2. Reject future/invalid versions and missing migration steps; keep the original.
3. Before an older schema is changed, save a checked `.migration-backup`.
4. Run each sequential step and verify its output version.
5. Sanitize the migrated result; commit only after all steps succeed.
6. Backup/write/migration failure logs `SAVE PROTECTED`, retains the primary and
   disables session writes. In-memory defaults allow play without destroying data.

There are two bounded backup slots: `.backup` (last successful normal save) and
`.migration-backup` (original from the latest schema-changing migration, containing
its old version). They are not timestamped or multiplied indefinitely. Disk full
or recovery-copy failure is logged; successful primary writes remain valid.
Protected sessions require deliberate manual recovery: close the game, copy all
save/backup files somewhere safe, inspect the error/version, and restore a verified
compatible backup. Never automatically delete an incompatible/corrupt primary.

Pinned Defold desktop `sys.save` uses a temporary file followed by rename. Its
HTML5 implementation writes directly, so `storage.lua` writes `.staging`, verifies
deserialization/version, then renames within the virtual filesystem. Failure
before rename leaves the primary untouched. Browser IndexedDB sync is asynchronous;
this does **not** promise desktop power-loss atomicity. Wait after saving before
closing, and test reload on the actual browser/origin.

Additive profile fields do not need a version. The Garage added `seen_rewards` and per-difficulty `best_position` without a bump: both are defaulted in `sanitize` (a save without `seen_rewards` counts the rewards it already owns as seen; a missing `best_position` only leaves requirement progress at "raced, placement unknown"), and an older build simply ignores them. Bump the version when old data must be rewritten, not when a field is added.

The expanded [Settings system](settings.md) adds `preferences.version = 1` and
category groups without changing progression schema 4. The original five mixer
keys stay at the root, preserving valid values including zero and values between
the new 5% slider steps. Missing new keys receive defaults; valid `false` values
remain false. Malformed groups, nonfinite values and invalid binding sources are
sanitized. The old read-only `deadzone` field remains stored for compatibility;
the new configurable radial steering gate defaults to the former actual native
20% gate. Settings reset changes these preferences and assists only; Fans,
records, trophies, unlocks, loadouts, difficulty and intro history survive. It
does not invoke a progression migration or create a new save path.

The Backstage Garage also adds `garage_loadouts[kart_id]` without a bump. If absent,
the existing equipped paint/trail/rim/boost IDs become the selected known kart's
loadout (otherwise the starter kart). Sanitization copies nested string IDs and
retains unknown slots for later content. Switching saves the outgoing cosmetics
and restores the incoming kart's known slots; driver/title/badge remain global.
Stored unlocks and equipped IDs are retained. Startup reward sync only adds rewards
already proven by Fans, records, challenges or campaign milestones. Existing
seen rewards stay seen; newly granted catalog additions may show NEW. See [garage.md](garage.md).

Record layout revisions (`layout`, `legacy_times` inside a record) are such additive fields: see progression.md, "Record layout revision". They are sanitized with the record, survive a save round trip, and an older build simply ignores them (and would show the old times again).

When adding v5: bump only `SAVE_VERSION`, add `steps[4]` returning version 5, retain
all existing steps, and add populated old-save, failure and downgrade tests.
Run `./tools/validate`; inspect saves before/after a real restart. No imaginary
future migrations are supplied.

Application replacement leaves user data alone. A future downgrade must not write
a newer save. An updater rollback cannot restore old save data automatically after
new progression; preserve the pre-migration backup and ask the user explicitly.

Evidence basis: [Defold file access](https://defold.com/manuals/file-access/),
[sys.save/load](https://defold.com/ref/stable/sys-lua/#sys.save),
[original 1.13.2 sys implementation](https://github.com/defold/defold/blob/20692b3a510a29dde4df99401f0881bfcec1d9fb/engine/script/src/script_sys.cpp).
