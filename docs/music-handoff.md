> Current runtime update (2026-11-08): see [AUDIO_SOUNDTRACK_INTEGRATION.md](AUDIO_SOUNDTRACK_INTEGRATION.md). The original Mureka/AceMusic sources and historical evidence below are preserved; current World 01 playback uses provisional local ACE-Step derivatives.

# Metal World 1 soundtrack integration handoff

Technical implementation and native playback evidence are separate from musical
acceptance. The seven originals are integrated; arrangement inspection, authored
phrase loops, representative previews, prepared final-lap excerpts and listening
approval are still pending the agreed owner review. Do not mark this soundtrack
musically approved from numerical measurements or automated races.

## Source masters found

Seven original project WAVs, PCM16 stereo 44.1 kHz, 217.5 MiB:

| Title | Actual source beneath `assets/audio/source/mureka/` | Seconds |
| --- | --- | ---: |
| Forged on the Starting Line | `metal_world_menu/forged_on_the_starting_line.wav` | 188.790 |
| Iron Chorus | `iron_chorus/iron_chorus.wav` | 173.270 |
| Razorline Riot | `razorline_riot/razorline_riot.wav` | 199.470 |
| Cathedral of Ash | `cathedral_of_ash/cathedral_of_ash.wav` | 228.310 |
| Machine Reign | `machine_reign/machine_reign.wav` | 172.470 |
| Frostfire Run | `frostfire_run/frostfire_run.wav` | 154.310 |
| After the Last Riff | `results/after_the_last_riff.wav` | 176.470 |

Source SHA256s are pinned in `assets/licenses/registry.json` and
`game/content/audio/music.json`; conversion verifies them before and after.
Masters are never written, normalized, regenerated or replaced. The narrowly
scoped `LicenseRef-Project-Original` rule does not relax external SFX licensing.

## Tracks processed / runtime formats

All seven complete compositions have non-destructive runtime derivatives under
`assets/audio/processed/music/metal/<id>/continuous.ogg`. Stereo 44.1 kHz Vorbis,
`libvorbis -q:a 6`, approximately 29.97 MiB total. Metadata is removed. No MP3
runtime dependency, mono conversion, EQ, limiter or playback-speed change.
Actual average bitrates span approximately 186–204 kbit/s across the seven files.
The manifest records each recipe, source/output hash, duration, size and true peak.

## Menu loop / track previews

Forged on the Starting Line supplies Metal world and track selection. Idempotent
menu requests and a paused menu voice preserve its position across previews.
Highlight previews wait 0.5 seconds, coalesce rapid navigation, crossfade and
play one selected track for 20 seconds. Old banks unload after fades. These previews
currently use the opening; a representative 15–30-second region still needs review.
The menu currently repeats the whole composition; an unobtrusive phrase loop is
pending and must not be called approved.

## Race music config / final lap implementation

`game/content/audio/music.json` is the authority for source masters, cues, banks,
track mappings and world menu/results identity. The generic shell-owned native
manager lives in `game/core/audio/music.lua`; generated resources contain filenames.
Each race starts its own complete composition during entry/countdown, with no GO
restart. Before the continuous cue ends, the player crossfades to its required main
loop. Native voice loss recovers to that cue. Pausing freezes voices and cue clocks.
Context changes retain the outgoing voice until the incoming bank is ready, then
crossfade. Music cue clocks follow real elapsed time even under capped/scaled engine
timesteps; non-looping music is not cut by the SFX simulation expiry timer.

Final Lap currently keeps the phrase and smoothly adds 1 dB. The first human's
final lap triggers once in co-op; results wait for both humans. Prepared final-lap
sections can use cue-local transition markers, otherwise a safe crossfade. Optional
missing files are omitted from native resources and resolve to the main cue.
The requested prepared higher-energy regions are **not authored yet**.

Groove High adds up to 0.5 dB; Amplify adds up to 1 dB, with responses taking the
larger gain rather than stacking. Existing Solo entry/success SFX carry short-route
emphasis; the current song continues. No new music or real-time stems are added.

## Results / stingers / loop points

After the Last Riff supplies results music for every position, fading
in over 1.5 seconds. Optional reviewed victory/record/unlock stingers overlay the
continuing result bed, gently duck it and retain their complete tails. No stinger
excerpt is currently supplied; existing result UI sounds continue to work.

Current fallback loop points are `[0, master duration]` for each full composition,
as listed above. Their quiet outros and returning intros remain audible features;
they prevent permanent EOF silence but do not satisfy reviewed musical loop quality.
The edit tool supports a post-boundary sustain handle and a complementary cosine
crossfade that preserves phrase duration. Author phrase points only after listening
and audition at least three decoded Ogg loop repetitions.

## Loudness / mix changes

Static derivative gains target approximately −16 LUFS per complete composition:
Iron −7.2 dB, Razor −6.9, Cathedral −5.8, Machine −7.4, Frostfire −6.0, menu −6.8,
results −6.7. Decoded true peaks range approximately −6.8 to −5.3 dBTP, below the
−2 dBTP ceiling. Subgenre dynamics, stereo image and original timbre are retained.
Race cue gain starts at 0.8; menu/results/previews at 0.65. Important countdown/GO/
final-lap cues receive light ducking, up to 3 dB. Minor SFX do not pump the music.
Master/Music/SFX/Ambience/UI retain the existing saved native group settings.
Engine, drift, boost, collision and cue intelligibility require actual listening.

## Memory / performance / native evidence

Only needed dynamic collection-factory banks are resident. Selection permits three
music voices including its paused menu; typical race/results residency is two banks.
The shared voice budget is 33, with the previous SFX/ambience/UI limits preserved.
Results preload on Final Lap. Stale async requests cannot instantiate unwanted
tracks. Objects stop their voices before deletion; factory resources unload later.

Native Linux captures use an isolated PipeWire monitor, actual Bullet checkpoint
races and separate engine/archive snapshots. No null audio device or accelerated
music is used for those recordings. Bots drive; external controller input is ignored
only by opted-in capture fixtures. The matrix tests every track at normal/expert
three laps and novice six laps, exercising paid Amplify, drifting and Solo Routes.
`build/audio-evidence/music-matrix.json` records per-race metrics/events;
`music-races.html` links full recordings with timestamps. Software Xvfb results
are not physical-GPU or human listening claims. Update timings measure coordinator
work, not every native decode/load callback or the entire renderer.

Verified on 2026-10-04: 15 complete race cases (all five tracks at normal/expert
three laps and novice six laps), approximately 66 minutes of retained recordings,
zero clipped samples. Each case confirms Final Lap and at least eight seconds of
actual results presentation. The final native selection fixture additionally
checks menu position, rapid navigation, saved Music/Master groups, menu-to-race
crossfade, same-track restart and pause/resume.

The final Frostfire clock regression runs 543.53 seconds, with 12 paid Amplify
starts/ends and six successful High Road routes. Its main cue begins 2.17 seconds
before the continuous master reaches native EOF. Earlier captures retain their
archive hashes and are labelled as simulation-clock evidence; the final menu and
Frostfire captures use wall-clock events and archive
`25c4c54e012079e2afd3ec50ec12d8777ec2b8d3b7ed15ecbcf00c45b0a86715`.

Across the retained race captures, whole-process peak RSS spans 377–473 MiB;
this includes the game and software renderer, not just music. Mean measured music
update times span 0.0104–0.0692 ms, with a largest sampled update of 10.7341 ms.
The final menu fixture measures 0.0653 ms mean / 1.8160 ms maximum. These elapsed
measurements include native calls and scheduling; they are not isolated CPU or
physical-GPU benchmarks. Runtime archive size is approximately 64.99 MiB, without
the original WAV masters.

Final check logs and exit codes are under `build/audio-evidence/final-*.log` and
`final-checks.json`. Use `./tools/defold <probe> --output build/<qa-directory>` for
isolated archives and engine files while other native captures are running.
Validation (88 Python tests plus Lua contracts), Defold build, smoke, input-smoke,
polish-smoke and both final native audio fixtures pass. Immutable SHA256s and the
summary are recorded in `build/audio-evidence/music-verification.json`.

## Acceptance status

| Criteria | Evidence / remaining work |
| --- | --- |
| 1, 3, 5, 11, 14–18 | Immutable masters, distinct assigned songs, runtime start, native volume groups, Vorbis, data registry, optional fallback, preserved SFX and generic future-world architecture are implemented and tested. |
| 2, 4, 9, 10 | Menu, delayed previews, finish fades and results playback work; their musical quality still needs listening. |
| 6 | Continuous EOF recovers to a looping main cue. Full-master fallback retains quiet outros; authored loops must remove those waits where appropriate. |
| 7 | Phrase-loop editing support exists; reviewed musical loop points are pending. |
| 8 | Final Lap has a continuous +1 dB response; prepared high-energy section transitions are pending. |
| 12, 13 | Original timbres and dynamics are preserved, with static loudness matching and existing SFX. Perceived balance, cue intelligibility and musical identity need the agreed listening review. |

The whole acceptance list is not complete until that review and the resulting
content edits have passed full-race audition.

## Documentation / known limitations

[music.md](music.md) documents immutable sources, Mureka workflow, conversion,
configuration, loop editing, previews, final lap, results, mix, development controls,
Defold documentation and adding future genre worlds. Core code has no Metal branch.
FMOD is not introduced.

The local master-review worksheet is `build/music-review/index.html`. Inspection
fields remain unset rather than inventing intro/riff/break/solo/energy/outro times.
Reviewed musical boundaries and full in-game listening/mix approval are the remaining
acceptance work. Physical-GPU, other-platform and human comfort testing also remain
outside the automated Linux evidence. Runtime fallbacks are functional provisional
content, not a finished musical edit.

## Safe Qwen tasks

- Enter supplied reviewed timestamps and metadata; preserve master hashes.
- Apply established gain changes, regenerate derivatives/resources and run checks.
- Run prescribed captures and update evidence/documentation.
- Add future world mappings through the established content registry.

## Codex / Claude tasks

- Native collection ownership, asynchronous cancellation and load/unload changes.
- Voice allocation, crossfade scheduling, pause/retry/co-op synchronization.
- New DSP algorithms, adaptive section scheduling or platform/backend diagnosis.
- Musical editing and mix decisions informed by the agreed listening review.
