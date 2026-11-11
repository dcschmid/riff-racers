# SUPERSEDED - do not cite

Results of the first Level-1 pass (2026-11-10). Replaced by `../level1-1280x800/` (second pass, 2026-11-11). Why these numbers are not usable:

* `sample_scope: "startup"`, `racing_valid: false`, `seconds: 12.0` - the harness measured 12 s of the startup phase, not the 90 s of
  racing load the report described.
* `runner_exit: 1` in every JSON - the harness itself rejected the runs because the render size was 1920x1080 (KDE desktop scale 1.5)
  while 1280x720 had been requested.
* RSS was never sampled: the runner looked for `comm == "dmengine"`, but the engine renames its main thread to `Main`
  (the "PID namespace" explanation in the first report was wrong).
* The "baseline" was `afc5510` plus a dirty working tree, not reproducible from a commit.

Kept for history only.
