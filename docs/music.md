> Current runtime update (2026-11-08): see [AUDIO_SOUNDTRACK_INTEGRATION.md](AUDIO_SOUNDTRACK_INTEGRATION.md). The original Mureka/AceMusic sources and historical evidence below are preserved; current World 01 playback uses provisional local ACE-Step derivatives.

# Music

## The race songs since 2026-12-23 (SOUND-01)

The owner chose one new song per track on a listening page (20 local ACE-Step takes, two offered per track, against the
song of the game and the owner's earlier piece). Everything about them is in
[race-songs.json](engineering/sound-01/race-songs.json): take, seed, prompt, measured beat, cut.

| Track | Take, seed | Beats per minute | Loop | Final lap |
|---|---|---:|---:|---:|
| Iron Chorus | 2, 61002 | 148 | 96 bars, 155.7 s | 54 bars, 87.6 s |
| Razorline Riot | 2, 61102 | 180, resampled to 176 | 120 bars, 163.6 s | 64 bars, 87.3 s |
| Cathedral Circuit | 4, 61204 | 148 (track data 74) | 92 bars, 149.2 s | 54 bars, 87.6 s |
| Thunderforge | 4, 61304 | 120 | 64 bars, 128.0 s | 44 bars, 88.0 s |
| Frostfire Run | 1, 61401 | 140 | 88 bars, 150.9 s | 51 bars, 87.4 s |

`tools/audio_pipeline/race_songs.py build` cuts them from the raw takes of game-audio-forge: a whole number of bars,
the last 60 ms faded into the music that led up to the start, no other processing than one static gain. The **final-lap
piece is the strongest part of the same song**. Loop and piece begin on the same beat of the bar, so the switch, the way
back and the leave point lie on bar lines known from the cut (`final_lap_plan.py`, `known_bars`). The pieces of S4-08
and S4-29 belonged to the songs before (other tempo, other key) and are out of the game.

```sh
P=.cache/ui-qa/bin/python
$P tools/audio_pipeline/race_songs.py build && $P tools/audio music-process
$P tools/audio_pipeline/final_lap_plan.py plan --write && $P tools/audio_pipeline/final_lap_plan.py simulate
$P tools/audio generate && $P tools/audio check
```

The rest of this page describes the player and the earlier songs.

## The original compositions

Metal World 1 uses the seven original instrumental compositions supplied by the
project owner. The production player uses native Defold 1.14.0 audio. Original
WAV masters remain unchanged under `assets/audio/source/mureka/`; every master
has a SHA256 entry in `assets/licenses/registry.json`. These recordings are
`LicenseRef-Project-Original`, not CC0. External SFX keep their existing CC0 rules.

**The masters are not in Git** (`/assets/audio/source/mureka/` is in `.gitignore`: seven WAVs, about 218 MB). A fresh clone has
none, and `./tools/validate` still passes: an absent master is skipped, because the processed OGGs and
`assets/audio/processed/music/manifest.json` are what ships and are verified against their own hashes. A master that is present
must still match its registered SHA256 (a changed one is reported as `SOURCE ASSET MODIFIED`). Re-encoding the processed music
needs the masters; keep them locally and back them up outside the repository.

## Current musical review status

All seven masters have numerical inspection and complete stereo Vorbis conversions.
**Musical editing and listening acceptance are pending the agreed owner review.**
`build/music-review/index.html` plays the unprocessed masters, shows seconds and
saves arrangement notes locally. `build/music-review/analysis.json` contains
read-only loudness and per-second RMS analysis. Numerical loudness peaks are not
labels for riffs, solos or musical energy. No one has approved loop seams or the
in-game mix merely because a waveform or test passes.

During integration tests, race cues preserve the complete composition and its
natural intro. Main/menu/results fallback resources currently repeat the complete
composition. Previews temporarily play its opening for 20 seconds. Final Lap
currently retains the phrase and smoothly adds 1 dB. These are provisional fallback
behaviors, **not the requested reviewed phrase loops, representative previews or
prepared high-energy excerpts**. Those replacements are authored after listening;
the processor rejects excerpt edits while `review_status` is not `reviewed`.
Some supplied endings fade to very low levels. Repeating those complete files
prevents permanent end-of-song silence but does not remove their quiet outros;
the full-file fallback is not accepted as an unobtrusive musical loop.

## Master measurements and static conversion

All masters: PCM16, stereo, 44.1 kHz. Approximate full-master measurements:

| ID / title | Genre | Seconds | LUFS | True peak dBTP | Derivative gain dB |
| --- | --- | ---: | ---: | ---: | ---: |
| iron_chorus / Iron Chorus | Heavy Metal / Hard Rock | 173.270 | −8.8 | +0.6 | −7.2 |
| razorline_riot / Razorline Riot | Thrash Metal | 199.470 | −9.1 | +0.7 | −6.9 |
| cathedral_of_ash / Cathedral of Ash | Doom Metal | 228.310 | −10.2 | +0.7 | −5.8 |
| machine_reign / Machine Reign | Industrial Metal | 172.470 | −8.6 | +0.7 | −7.4 |
| frostfire_run / Frostfire Run | Viking / Folk Metal | 154.310 | −10.0 | +0.3 | −6.0 |
| menu / Forged on the Starting Line | Metal World Menu | 188.790 | −9.2 | +0.4 | −6.8 |
| results / After the Last Riff | Metal World Results | 176.470 | −9.3 | +0.4 | −6.7 |

Derivatives aim near −16 LUFS using static attenuation per composition, with the
same gain across its sections. There is no default EQ, saturation, peak
normalization, limiter, mono conversion or speed change. Vorbis: `libvorbis -q:a 6`,
stereo 44.1 kHz, metadata removed, bitexact flags. Decoded files are checked with
4× oversampling against −2 dBTP. `manifest.json` records actual peaks, duration,
source/processor/recipe/output hashes, gains, regions, overlaps and encoding.
The complete seven conversions total approximately 29.97 MiB versus 217.5 MiB of
WAV masters. No MP3 runtime dependency exists.

```
./tools/audio music-inspect
# Complete listening and author regions in game/content/audio/music.json.
./tools/audio music-process
./tools/audio generate
./tools/assets data
./tools/audio check
./tools/validate
./tools/defold build
```

The processor writes only `.ogg` outputs beneath `assets/audio/processed/music/`
and verifies masters before and after conversion. It never acquires or replaces
project masters. The SFX processor and its independent 16 MiB budget are retained.

## Configuration and musical edits

`game/content/audio/music.json` is the editable authority; generated `music.lua`,
sound definitions and music-bank collections must not be edited by hand.

- `masters`: title, world, track, subgenre, actual source path/hash/duration,
  arrangement timestamps, review status and composition gain.
- `cues`: master ID, source `region: [start,end]` in seconds, `overlap`, `fade`,
  native `loop`, bank and runtime asset path. Aliases share already encoded bytes.
- `tracks`: continuous, main, optional final-lap/preview cue IDs, preview duration
  and cue-local transition markers.
- `worlds`: menu/results cue IDs and optional `victory_sting`, `new_record_sting`,
  `reward_unlock_sting` IDs.
- Content track entries supply `music_id`; world entries supply `soundtrack`.
  Existing Mureka hook metadata remains compatible and assigned. Gameplay BPM
  and the world visual/hazard clock remain unchanged.

Before authoring edits, listen to each entire master and identify its intro, main
riff, secondary section, instrumental break, solo or absence, strongest suitable
energy section, outro and phrase boundaries. Record those timestamps in
`masters[id].inspection`, then set `review_status` to `reviewed` only after that
inspection. Do not choose uniform lengths or treat RMS peaks as an arrangement.

For a reviewed main loop, author phrase-aligned start/end and a short post-end
sustain handle. The seam continues that tail across the first overlap with a
complementary cosine fade into the loop beginning. Output length remains exactly
the selected phrase length; overlap does not shorten the musical period. There
must be enough master after `end` for the handle. Listen to at least three decoded
Ogg repetitions for rhythm, guitar sustain, cymbals and ambience. Full-file native
looping is used because `.sound` does not provide source-region loop markers.

Use the full continuous composition for ordinary races when its arrangement works.
Prepare a shorter main loop for unexpectedly long races. Select a representative
15–30-second preview and the strongest appropriate looping final-lap section.
Convert source markers to cue-local time after editing; do not assume source and
playback timestamps remain identical. Solo excerpts and results stingers are
optional and require listening; omit them if the music does not support them.

## Playback, previews and loading

`game/core/audio/music.lua` exposes `play_menu_music(world_id)`,
`play_track_preview(track_id)`, `start_race_music(track_id)`, `enter_final_lap()`,
`finish_race()`, `play_results_music(world_id)` and `stop_music()`.
Gameplay calls the existing audio hooks; filenames belong only to content.

The persistent shell owns music. Dynamic collection factories asynchronously load
only needed native sound banks, create objects after load, stop voices before
object deletion, and unload factory resources after deletion has drained. There
is one outstanding load and one latest queued request. Request identities reject
stale work on navigation/retry/unload. No second scene proxy is introduced.

Three managed music voices allow two audible transition voices plus a paused menu
voice. The global managed budget is 33; SFX 20, ambience 8, UI 2 and the native
capacity 48 remain unchanged. Typical race residency is its bank plus the results
bank, preloaded during Final Lap. Selection can retain menu plus two preview banks
during a fade. Old banks are released; all five songs are not permanently resident.
Global streaming is not enabled without further platform profiling.

Menu calls are idempotent. Highlight previews wait 0.5 seconds; rapid requests
coalesce. Preview fades suspend the menu voice and resume its existing playback
position afterward. Scene exit cancels the preview. Menu/world/race changes keep
the current voice until the incoming bank is ready, then crossfade and release it.
Race music starts while the
race scene enters; GO confirms playback without restarting. Pause freezes native
voices and cue-local clocks. Retry creates a new music request.
Music clocks use real elapsed time, matching native audio when the engine timestep
is capped or scaled. Pausing freezes cue time without accumulating paused time.
Native completion, rather than the SFX simulation timer, ends non-looping music.

At an authored final-lap boundary within two seconds, play the prepared section;
otherwise use a short crossfade. Optional final-lap absence preserves current music
with a small gain response. Before a continuous cue ends, transition to the main
loop. Missing optional cues resolve to main; unavailable destinations retain the
current cue. Required assets/references fail content validation.
An unexpectedly ended or released native music voice is recovered through the
mode's required cue; a race recovers to its looping main cue.

Co-op triggers Final Lap once, on the first human's final lap. Results begin only
after both humans finish, and continue across race-proxy pause and result pages.
Victory/record/unlock stingers are queued, optional, and never turn lower places
into death/failure music. Existing result SFX and reward commit guards remain.

## Mix and development checks

Native Master and Music groups use saved settings. Launch controlled music voices
at unity, then retain registry base gain in native property updates: Defold 1.13.2
property updates replace active launch parameters. Cue gains currently start at
1.0 for races (0.8 until SOUND-01) and 0.65 for menus/results/previews; these require in-context review.
Groove High adds up to 0.5 dB; Amplify adds up to 1 dB. Responses use the larger
gain rather than stacking. Solo Route retains existing short SFX emphasis.
Only important race cues request light ducking, up to 3 dB; small SFX do not pump
the music. Final Lap never changes playback speed.

Development controls require a debug engine and `racing.music_debug=1`:
F2 next section, F3 restart the current music context, F4 final lap, F5 preview, F6 music mute.
F1's existing panel shows cue/time/resident banks. F7/F8/F9 probes are preserved.
Release UI exposes none of these controls.

```
./tools/defold run --music-debug 1
./tools/defold audio-smoke --mode fixture --test-music 2
./tools/defold audio-smoke --mode music --track iron_chorus --pace normal --probe-timeout 420
```

`--test-music 0` captures SFX-only; `1` exclusively selects the old temporary riff;
`2` captures the supplied production soundtrack. Production defaults use saved
Music volume. Native Linux captures route only their own stream to an isolated
PipeWire sink; fixtures must run sequentially. Audio/screenshot/log/metrics live in
`build/audio-evidence/`. Music-mode races include three actual checkpoint laps,
finish coast and results, with expert/normal/novice AI control profiles. They are
native gameplay evidence, not human comfort or listening acceptance.

Run `python3 tools/validation/music_matrix.py` for all five normal/expert three-lap
races plus six-lap novice races. It writes incremental metrics and a listening page
at `build/audio-evidence/music-races.html`. These fixtures ignore external physical
and virtual controller input; production controls remain active. They drive actual
Solo Routes and request paid Amplify through normal controls, without injected
finish events, shortened playback or fake Groove rewards.
The matrix copies the built archive and engine into an isolated runtime directory,
so another build cannot rewrite its resources during a capture. `--resume` accepts
only successful captures with the same archive hash. New music event timestamps
use wall time; the review page labels earlier simulation-clock captures explicitly.
Lap durations remain gameplay simulation measurements.

For acceptance, review all five complete normal race recordings plus loop/transition
repetitions. Check intro/countdown, main continuity, solo success/failure, Amplify,
Final Lap, finish/results, engine/drift/boost/collision/cue intelligibility and saved
volume settings. Extend races beyond each master and repeat main/final loops to
verify slow-player coverage. Compare actual resident banks, RSS and update costs;
software-rendered Xvfb measurements are not physical-GPU performance claims.

## Add another soundtrack

Register project-owned masters and immutable hashes first; use the narrowly scoped
project-original provenance rule only for actual supplied project music. Other
external assets retain normal legal review. Add masters/cues/track and world
references, complete musical inspection, author reviewed edits and run the commands
above. Core player code contains no Metal-specific decisions. Punk, synthwave,
funk and other worlds supply their own menu/results identity through the same data.
FMOD is not part of this implementation; reconsider middleware only if future
real-time stems or advanced adaptive arrangements justify it.

Safe Qwen tasks: reviewed timestamps/metadata, established gain tuning,
regeneration, prescribed captures and documentation. Codex/Claude tasks: voice
allocation, load/unload ownership, transition scheduling, synchronization and
native backend diagnosis. Listening approval belongs to the agreed reviewer.

## Defold documentation used

- [Sound manual](https://defold.com/manuals/sound/): supported Vorbis files,
  native looping, group gains and stopping audio before deleting its object.
- [Sound API](https://defold.com/ref/stable/sound/): native play, pause and group
  control; saved category settings remain the authoritative volume control.
- [Collection factories](https://defold.com/manuals/collection-factory/): dynamic
  asynchronous resource loading and explicit unloading.

The original manual cross-check used the 1.13.2 engine and native probes; the
1.14.0 menu/race audio regression evidence is in [verification.md](verification.md#defold-1140-compatibility-pass-2026-10-13).
Shell-owned object properties are updated from shell context; hooks originating
in a race proxy enqueue those operations. Optional reviewed result stingers overlay
the ongoing result bed, apply a gentle bed duck and preserve their complete tails.
