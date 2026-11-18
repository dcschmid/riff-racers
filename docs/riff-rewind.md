# Riff Rewind

## Architecture and ownership

Discovery used `docs/architecture.md`, `docs/qwen-rules.md`, the native bootstrap,
manager, racecraft, contact/rivalry, landing/routes, pit manager/service visuals,
weather renderer, audio banks/music routing, results commit, championship podium,
and the persistent shell/input router. Engine APIs were checked through the
project's pinned Defold MCP reference (1.14.0): model animation cursor/rate and
sys.save. No game.project, dependency, track geometry or source asset changes.
Existing licensed music, SFX and fonts are reused. The isolated Rewind commit
uses the checked-in result music bed through a dedicated Rewind route; the
independently prepared `rewind_music` soundtrack remains a separate change.

`main/runtime.lua` owns one recorder and detector per session. They observe the
existing session bus and stable checkpoint progress. No AI steering, race timing,
checkpoint, grudge, tyre or reward rule depends on Rewind. A pause stops sampling.
A restart replaces the session and bus; unload releases all unsaved buffers.

`core/rewind/config.lua` centralizes thresholds, scores, memory accounting, labels,
sample rate and editorial limits. `detect.lua` consumes significant contacts,
perfect landing strips, long ramp flights, route success/failure, rivalry resolutions and pit release.
`strategy.lua` keeps normal stops provisional, promotes stable position gains and
undercuts only after later-stopping opponents rejoin behind the driver, and retains
the captured service rather than trying to reconstruct it after the merge.
Stable progress crossings detect passes, multiple passes and last-lap lead changes;
pit and recovery windows invalidate pass history. Long nearby duels require an
actual existing grudge. Fast, sustained controlled slip qualifies a drift; sustained
uncontrolled slip followed by stable forward control qualifies a save. Close passes require real relative motion and no recent
contact. One continuous drift or unchanged long duel is never repeated. Photo finish
uses actual `finish_time` differences strictly below 0.050 seconds; close finishes
use a separate 0.4-second threshold. A quiet race can have no qualifying clips.
No finish label is generated merely because a racer finished.

## Recording and editing

The scalar-array snapshot layout is in `snapshot.lua`: all twelve transforms,
velocity, steering, brake, grounded/drift/boost/Remix, tyre compound, pit service
state, actual driver animation clip/cursor, music clock/section, and scalar weather
and atmosphere channels, puddle fills and per-kart local road wetness/snow. All twelve racers are retained to avoid missing visible
participants. There are no textures, meshes, render frames or duplicated assets.
The 20-Hz ring holds about three seconds, independent of race length. Events copy
only references to this bounded history and gather up to four more seconds.
At most six candidates exist. Overlapping events share one bounded clip, stronger
labels take precedence, cooldowns suppress repeat detection. Stronger overlapping events recenter the bounded pre/post window. Lower scores are
removed first on pressure. The configured accounting reserves 8 KiB per snapshot,
including conservative table overhead. `bytes` is an accounting estimate, not an
allocator measurement. Heap and CPU measurements must be reported separately.

Final selection limits each event type to two clips and source duration to 36 s.
It builds toward stronger moments and closes with a verified finish when available.
Slow motion and a 1.15-second intro extend actual playback duration. Fewer clips
are preferred to low-value padding. The buffer and all pending clips are released
when the result's highlight decision is resolved.

## Playback and cameras

`playback.lua` builds a separate mutable visual facade, including its own event bus,
weather, clock, kart and race tables. It never replaces `core/session.current`.
`core/session.presentation` is consumed only by the renderer. The original race
stays paused. `main/rewind.lua` disables all kart collision components, bypasses
fixed gameplay, and presents interpolated transforms on the existing objects.
Translation and steering interpolate; yaw takes the shortest arc. Recoveries snap
rather than drawing a kart through geometry. Invalid/missing samples safely end a
clip. Driver model clips seek their captured normalized cursor; absent clips use
the existing visual fallback. Pit crew/wheel choreography reads captured service
progress through the existing pit renderer. No physics resimulation is performed.

`director.lua` chooses one deliberate shot per clip: chase, trackside, low angle,
side tracking, jump, finish or pit. Cameras ease at a bounded response, raycast the
existing wall group, keep above the road and fall back from blocked close shots.
Short black fades cover editorial cuts. Slow motion eases to 0.5 near selected
real event peaks; it changes only the replay clock and cosmetic animation delta.
The original results, championship commit and scoring are never replayed.

`audio.lua` stops original race voices and remixes the existing engine/drift sounds
from recorded state beneath the existing licensed music bed. It keeps sample pitch and
the musical clock steady in slow motion, lowers vehicle gain, and uses existing
impact/landing/route/pit accents at the recorded event peak. No speech or new audio
assets, encoder, background recording or upload path is added.

## Race flow and controls

The finalized result is committed once through the unchanged complete.commit path.
Before the race proxy is traded for the existing podium, `rewind_flow.lua` presents
the result/place/time and WATCH RACE HIGHLIGHTS. The offer lists the highlights the
recorder kept (label from `config.lua`, the racer or racers, the lap, the seconds, and
an estimate of the whole watch: title card + recorded seconds + the slow-motion
extra) and says that Skip discards them for good and that nothing is saved unless
the player chooses it. Watch starts the edit; Skip discards it immediately.
During playback a lower bar offers NEXT HIGHLIGHT (Enter / A / click), PAUSE
(Space / Start / click) and END HIGHLIGHTS (Esc / B / click); Left/Right move the
focus along the bar, the pointer focuses and clicks, a click beside the buttons does
nothing. NEXT is the presentation cursor `playback.advance` (the call the player
itself makes at the end of every clip); on the last highlight it ends the edit like
the natural end. Ending the edit leads to SAVE THESE HIGHLIGHTS, where Discard is
the default and the question names how many of the eight slots are taken. Save is
explicit. The offer, the playback's Confirm and the save question swallow a key
that is still being hammered from the finish (the first 0.5 s and a chain of presses
less than 0.4 s apart); clicks are never swallowed. Both paths continue to the
existing results/podium/championship screens. Empty selections bypass Rewind
altogether. The existing native shell navigation supports keyboard, mouse and gamepad.
Controller Start and the keyboard's Space pause playback; focus loss and reconnect use
the existing pause stack. A dedicated replay pause screen offers Resume, Settings,
End Highlights and Controls. Returning from it resumes the replay without unpausing
the completed race. The library lays its rows out as a grid (a set and its DELETE
side by side, up/down keep the column) and DELETE needs a second press
(CONFIRM DELETE; Esc, moving on or four seconds disarm it).

## Explicit storage

`storage.lua` writes only on Save Highlights. It keeps eight local version-1 JSON
files, at most 6 MiB each, under `sys.get_save_file("riff-racers", ...)`:
`rewind-v1-1.json` through `rewind-v1-8.json`. It never replaces occupied slots.
Writes stage to a `.tmp` file then rename; failed writes remove staging. Development
profile overrides get their own prefix so QA does not touch the player's library.
Saved sets include track/world, seed, difficulty, roster, date, format version, game version, geometry fingerprint and
selected clips. An Adler-32 envelope detects accidental payload corruption. Native sys.save is deliberately avoided for these files because
the 1.14.0 reference limits it to 512 KiB. No MP4 exporter is claimed or provided.

Track Select exposes SAVED HIGHLIGHTS. Loading uses the ordinary race proxy and
reconstructs the recorded roster from seed/difficulty/humans, then verifies identities
before playback. It never starts or commits another race. The library can delete
saved sets, including incompatible/damaged slots. Unknown formats, oversize files, damaged data, unavailable tracks and
incompatible rosters are rejected safely. Unsaved highlight data never reaches disk. HTML5 saving is explicitly unavailable
until a tested persistent virtual-filesystem path exists; desktop storage is the
implemented path.

## Validation commands and evidence

UI package 14 (offer list, playback controls, entry guard, library grid): `tests/rewind_ui.lua`
(through `test_rewind.py`), the Rewind block of `tests/ui_text_fit.lua` and the native
`tools/validation/rewind_access_probe.py` (`./tools/defold rewind-access-smoke`): real
one-lap races of the full field. `racing.rewind_fixture` (development only, with
`racing.menu_probe=1`) can label real recorded moments or, with `none`, keep the recorder
closed for a race without highlights. See
[docs/engineering/ui-ux-sprint-2/07-menu-improvements.md](engineering/ui-ux-sprint-2/07-menu-improvements.md) Part J.

Pure contracts: `RIFF_QA_LUA='luajit -joff' python -m unittest discover -s tests -p test_rewind.py`.
The six contract tests also cover all 25 track/difficulty lifecycle formats;
these are synthetic lifecycle cases, not 25 full races. `tests/rewind_matrix.lua`
runs ten complete analytic races (all five tracks, 3 and 11 laps), while
`tests/rewind_perf.lua` saturates the production recorder schema for 20 minutes.
Full repository checks: `./tools/validate`, `./tools/defold build`,
`./tools/defold smoke`, `./tools/defold input-smoke`.

`tools/validation/rewind_probe.py` drives the ordinary shell and the existing expert
lap pilot with the full twelve-racer field. It does not inject highlight events,
positions, finishing times or results. `RIFF_TRACK` selects any demo track;
`RIFF_LAPS=3|11` selects a short/long run. Set ALSOFT_DRIVERS=null and use Xvfb.
Native evidence and screenshots go to `build/evidence/rewind/<track>-<laps>/`.
The startup-only `racing.rewind_probe=1` flag enables the full field and read-only
before/after assertions of transforms/weather, laps, results, score and grudges.
It also logs CPU time of playback presentation. These measurements include the
host renderer and do not establish Steam Deck hardware acceptance.

See [the implementation report](riff-rewind-verification.md) for measured results and remaining limitations.

## Character reactions

When [character reactions](character-reactions.md) are on, `recorder.finish` adds a descriptive `reaction` tag (`"event:gesture"`, e.g. `collision_received:shake`) to each selected clip: what the highlighted driver's head and face did inside the clip window. It changes neither what is recorded, selected, saved nor the storage format; replays seek the captured clip and cursor, which already includes the `react_*` clips.
