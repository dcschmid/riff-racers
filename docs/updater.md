# Application updater

`launcher/src/` is a UI-independent library. Config, signature verification, schema,
transport, archive extraction, inventory validation, installation state and game
supervision are separate modules. `ui.rs` consumes commands/progress from worker
threads; network/download/extraction work does not run on the UI event loop.

Portable layout:

```text
RiffRacers/
  RiffRacersLauncher[.exe]
  app/versions/<package-sha256>/  # complete immutable application files
  launcher-data/
    install.json                # current, previous, pending startup, save watermark
    settings.json               # channel, checks, authenticated version watermarks
    game.lock
    staging/<random>/
    transaction.json            # only during pointer commit/recovery
  launcher-licenses/
```

The initial ZIP includes an installation receipt. Each update fetches and verifies
the exact manifest bytes before interpreting them. Semantic precedence handles
numeric components and prereleases, ignoring build metadata. Equal versions are
not reinstalled; older authenticated feed versions are rejected after a newer
version has been seen on that channel. Channel changes do not install anything.
An explicit downgrade requires consent and warns about save compatibility.

Download is create-new into a private staging directory. Signed size is enforced
while streaming; SHA-256 must match before extraction. Free-space estimate includes
compressed plus expanded package and max(64 MiB, 5%) reserve. Failed or cancelled
downloads remove their temporary directory. Full packages allow skipping releases.
There are no deltas or resume support in this foundation.

Extraction permits only regular entries under `RiffRacers/`, with bounded sizes and
counts. The signed inventory digest binds a full file list and each file hash.
Validation checks resources, fixed executable names, ELF/PE magic, version/save/channel
metadata, distribution and Linux executable permissions. Remote metadata never supplies
an executable command or path to launch. Staging stays on the installation filesystem.

A verified directory moves into `app/versions`. The durable transaction journal records
the old pointer; a flushed JSON pointer replaces it atomically. Linux uses rename +
directory fsync; Windows uses MoveFileExW replacement with WRITE_THROUGH. Restart
recovery validates the active application and restores the journal state if needed.
One previous application is retained. Older versions are removed only with the game
lock and process-path guards clear. Windows never replaces running executables.

The supervisor holds an OS lock for the game lifetime and checks live executable paths
before update activation or cleanup. A crashed supervisor does not make a still-running
game safe to update. First boot stays pending until an unpredictable session-token
readiness marker matches the version/schema, after profile load, initial UI/scene and
graphics readiness. Ten seconds of startup survival or clean exit after readiness
proves startup. An abnormal early exit or missing readiness leaves manual recovery.
Slow games are never killed by a production readiness timeout.

Recovery offers Retry Play or Restore previous application. Restoration needs consent
and is proven again at startup. It never restores, deletes or migrates player saves.
The game remains responsible for SAVE_VERSION migrations and future-schema read-only
protection. The launcher records a conservative schema watermark, not player save data.

Persistent player data remains in Defold's `sys.get_save_file("riff_racers",...)` user
storage, separate from application and launcher directories. Optional worlds/music
content belongs to a future Defold Live Update/content manifest system; this updater
only manages complete application packages. Deltas, chunked assets and content-addressed
downloads can be evaluated later using measured package sizes.
