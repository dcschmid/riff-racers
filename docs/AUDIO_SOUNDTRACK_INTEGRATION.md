# Local soundtrack and Ogg integration — 2026-11-08

> The five race songs and the ambience beds named here were replaced on 2026-12-23 after the owner's listening choice
> (SOUND-01): see [music.md](music.md) and [audio.md](audio.md). The global cues (menu, garage, results, podium) are still these.

The real Defold 1.14.0 project now uses locally generated ACE-Step 1.5 music and
SA3 place atmosphere through its existing persistent audio coordinator. The
soundtrack is **provisional**, not musically approved. No human listening, vocal
leakage inspection, melody/similarity approval or phrase-seam audition is claimed.
The reference folder on this workstation is literally ` audio-handoff` (leading
space); its master prompt and all six reference files were inspected.

## Delivered production

- 5 short genre tests, 10 full-length race candidates (two per track), 7 UI cues,
  and 5 SA3 atmosphere takes: 27 archived generator outputs with prompt/seed sidecars.
- 5 selected native race loops, 7 prepared UI cues (6 currently used, Rewind reserved),
  5 place beds, and 72 additional Vorbis derivatives of the existing runtime WAVs.
- All native `.sound` resources reference Ogg. Original sampled sources, the
  previous 82 processed audio files and 7 Mureka Ogg files remain byte-identical.
  No model, generator binary or source/master WAV is in the runtime dependency graph.
- Existing native banks, asynchronous cancellation, complementary fades, voice
  budgets, persisted volume settings, track previews, gameplay cues, tyre/pit sounds,
  weather and region presentation are retained. No second audio manager exists.

The requested **Into the Cathedral** maps to existing `cathedral_of_ash`, and
**Thunderforge** to existing `machine_reign`. These are audio assignments; no
track title, geometry, AI, physics, hazards, difficulty or gameplay music clock was
changed. The reference design bible describes a separate redesign project.

## Inventory and provenance

The machine-readable inventory is [prepared.json](audio-production/prepared.json)
plus [catalog.json](audio-production/catalog.json), [takes.json](audio-production/takes.json)
and [decoded-qa.json](audio-production/decoded-qa.json). They record exact captions,
seeds, all A/B candidates, source/edit/raw hashes, durations, static gains, export
paths, measurements and provisional status. Runtime hashes are authoritative in
`assets/audio/processed/music/manifest.json`, `assets/audio/processed/manifest.json`
and `assets/audio/processed/vorbis-manifest.json`.

Raw takes, rejected alternatives, sidecars, generation logs and mastered 48 kHz
stereo WAVs live outside the game repository:
`~/dev/github/game-audio-forge/output/riff-racers-v2/` and GAF `output/music/`,
`output/sfx/`. The profile's `listen.html` is the local A/B player. The prepared
immutable 44.1 kHz stereo source edits are under `assets/audio/source/gaf/`; large
music edits are git-ignored. They are derivative inputs, not runtime dependencies.
No existing source was edited or replaced. Use [LISTENING.md](audio-production/LISTENING.md)
for the complete per-take listening checklist.

Music uses ACE-Step 1.5 SFT Q8 and 0.6B LM Q8 through the installed GAF wrapper,
which sets `lyrics="[Instrumental]"`. Captions are at most 512 characters. SFX use
SA3 Small SFX Q8; no Dasheng or cloud inference was used. Model/runtime license
texts and model cards are under [licenses](audio-production/licenses/GENERATED_OUTPUTS.md).
Project outputs have the narrowly validated `LicenseRef-Project-Generated`
provenance exception; external sampled SFX remain subject to the existing CC0 rule.
The Community model license has commercial registration/revenue prerequisites;
workshop registration is not verified by this delivery. No model weights are shipped.

## Actual screen and event mapping

| Existing screen/state | Music | Atmosphere and effects |
|---|---|---|
| Boot / INTRO | Existing short pulse; no new boot wait | No industrial bed |
| TITLE / MAIN_MENU | `menu_main` (global main menu) | Existing UI group |
| TRACK_SELECT | Menu position preserved; selected track preview after 0.5 s dwell, 20 s maximum | No race atmosphere; rapid navigation coalesces |
| DIFFICULTY | Main menu loop | Existing UI cues; selection does not restart music |
| COOP_LOBBY / COOP_SELECT | Main menu / garage loop | Existing controller/UI cues |
| CHAMPIONSHIP_SETUP setup/world/confirm | Championship loop | Existing UI cues |
| CHAMPIONSHIP_SETUP driver | Garage loop; no change per driver click | Existing driver selection cue |
| CHAMPIONSHIP_STANDINGS | Championship loop | Existing points cues |
| CHAMPIONSHIP_CEREMONY | Champion one-shot for the actual series champion; podium cue otherwise; then results loop | Existing trophy/fanfare effects retained |
| CAREER / trophy details | Main menu loop | Existing career/UI effects |
| SETTINGS / ASSISTS / CREDITS | Inherit current UI music | Existing UI group |
| Confirm dialogs | Keep current song | Existing confirm/back/disabled cues |
| RACE_LOADING | Outgoing song retained until race bank is ready | No extra load delay |
| RACE_INTRO / engine rev | Track loop, named 3 dB intro duck | Existing place/weather bed and rev presentation |
| Countdown / green | Same voice; timed duck and existing countdown/GO effects | No duplicate GO; no beat-sync claim |
| RACE / ordinary laps | Selected track loops natively from first play | Existing engines, drift, collisions, regions and warnings |
| Final lap | Same phrase and voice; existing final-lap SFX; optional smooth +1 dB energy response | No unrelated remix or tempo change |
| Human pit service | Same song, named duck held until both human services end | Existing wrench/mount cues; AI services cannot hold the music duck |
| PAUSE / RECONNECT / HELP from pause | Native voices and cue clock frozen; resume retains position | Race and ambience banks paused; UI remains usable |
| RACE_FINISH | Existing finish effect; controlled transition to results | Finish duck; co-op waits for both humans |
| RESULTS waiting/classification | Results loop | Existing result and record/unlock effects |
| Finalized Solo/Championship podium | Podium one-shot once per presentation, then results loop | Existing 3D ceremony/UI cues; no new progression logic |
| Abort / retry / unload | Existing cancellation and bank retirement; new session resets ducks | Race/ambience voices explicitly released |
| Riff Rewind | `global_riff_rewind` prepared only | No replay feature or temporary highlight producer currently exists |
| Garage / standalone tutorial / outro | No standalone screens exist | No phantom screens or replay buffers added |

Groups remain `master`, `music`, `sfx`, `ambience`, `ui`. No spoken announcer is
present. Existing saved faders and a saved zero gain supply persistent volume/mute;
the debug-only music mute shortcut is not a new saved preference. Ducking changes
per-voice gain, never the saved group gain. Named intro/pit reasons and transient
warning/countdown/finish ducks can overlap. The menu-music preference applies to
menus/previews, while results, podium and champion cues retain their own Music gain; dynamic-music preference controls the existing energy response.

| Actual place/weather | Audio response |
|---|---|
| Iron arena | New distant arena/steel bed replaces generic global industrial hum; existing crowd/forge zones remain |
| Razorline container yard | New container wind/mechanics bed; existing positional and hazard accents remain |
| Cathedral | New arch/room-air bed; existing bell, chain and regional reverb textures remain |
| Mountain forge (`machine_reign`) | New mountain/forge bed; existing wind, furnace and machinery regions remain |
| Frostfire | New ice/thermal bed; existing icy/volcanic region layers remain |
| Clear / cloud / clear cold | Subtle place beds, existing baseline wind; no permanent rain/alarm |
| Light/heavy rain | Existing crossfading rain beds, shelter attenuation, wet tyres, puddle splashes |
| Snow/heavy snow | Existing snow swish, cold wind and snow amount response |
| Fog / mist | Existing atmospheric wind and quiet place texture; no artificial danger signal |
| Thunder/lightning | No discrete weather thunder event exists in this runtime; none fabricated. Existing electrical hazard cues retain their authored timing |

The audio layer only reads existing track zones and weather. It never changes weather.

## Editing, loops and export

Race raw candidates are about 209–240 seconds. Selected loops are approximately
147–200 seconds. The preparation tool proposes recurrent phrase boundaries on a
measured onset grid in multiples of four estimated bars, compares spectral/energy
continuity, and uses a 20 ms post-boundary sustain handle. This is an **automatic
phrase proposal**, not proof of correct harmony, bar phase or drum continuity.
There is no song fade-out at every race repetition. Native race cues loop from
first play and do not restart per lap or on GO. The older non-looping master/EOF
fallback remains tested for compatibility. Last-lap cover variants are deliberately
omitted; the existing song and final-lap cue retain continuity.

UI loops use the same provisional method. Podium/champion retain complete one-shot
arrangements with entry/tail fades and a soft results-bed return. Atmosphere uses
stationary 16-second mono runtime beds with complementary overlaps, plus the
existing region/position system. The new music is stereo Vorbis quality 6 at
44.1 kHz, matching the established native pipeline; mastered 48 kHz stereo WAVs
remain in the external archive. Static attenuation targets roughly -18 LUFS with
conservative headroom, without a runtime limiter or playback-speed alteration.

The raw ACE generator default clips about 0.001% of its largest samples by design.
That source characteristic is recorded; attenuating/exporting does not undo it.
Decoded runtime exports have zero clipped samples. Check distortion, cymbal fatigue,
vocal leakage and all five subgenre targets by ear before musical approval.

## Streaming and the pinned Bob archive

The current user-approved final setting is `sound.stream_enabled=0`: parallel
intro work explicitly restored that value after the earlier startup failure. It is
preserved. The 4 MiB cache / 256 KiB preload / 256 KiB chunk settings remain ready
but inactive in that final configuration. Separate frozen captures with streaming
**enabled** verified the following compatibility fixes. All non-music runtime files are under
that preload size (largest measured: 142,028 bytes), so short/rapidly repeated
SFX are read in full; long music streams when that option is enabled. With the
current option off, only the active dynamic music banks load their compressed files. Decoder/output buffers and models are
additional memory, not included in the cache figure.

Two real problems were found and repaired during native testing:

1. The pinned Bob WAV/Ogg builders add their UNCOMPRESSED archive flag inside
   `build()`. Cached outputs can skip that method, while streamed archive reads
   cannot decompress chunks. `tools/defold_audio.py`, called by the existing build
   wrapper, refreshes only compiled `.wavc`/`.oggc` files in the selected build
   output before Bob runs. Source files, other compiled resources, engine pin and
   overall archive compression are preserved. A targeted test protects this boundary.
2. Short streamed multi-voice effects produced a native duplicate-chunk error with
   16 KiB preloads. The tested 256 KiB preload fully loads those short Oggs, leaving
   streaming for long music in the enabled snapshot. The five subsequent place/weather fixtures passed.

The final dependency graph contains zero `.wavc` paths. All previous WAVs are
preserved as export inputs; `vorbis.py` records 72 additional Ogg derivatives,
without filtering, pitch alteration or changes to the authored SFX recipes.
The music coordinator still limits music to three voices (two fade voices plus a
suspended menu), total managed voices to 33, ambience to 8 and gameplay SFX to 20.
Only needed music banks are loaded. No inference runs in the game.

Primary references checked against 1.14.0 source:
[Defold streaming](https://defold.com/manuals/sound-streaming/),
[CopyBuilders](https://github.com/defold/defold/blob/1.14.0/com.dynamo.cr/com.dynamo.cr.bob/src/com/dynamo/bob/pipeline/CopyBuilders.java),
[OggBuilder](https://github.com/defold/defold/blob/1.14.0/com.dynamo.cr/com.dynamo.cr.bob/src/com/dynamo/bob/pipeline/OggBuilder.java),
[streamed resource reads](https://github.com/defold/defold/blob/1.14.0/engine/resource/src/resource.cpp).

## Reproduce and replace

```sh
./tools/soundtrack/produce scan
./tools/soundtrack/produce generate --dry-run
./tools/soundtrack/produce generate          # serial GPU; successful hashes resume
./tools/soundtrack/produce prepare           # immutable source edits + 48k archive
./tools/soundtrack/produce integrate         # existing catalogs, Oggs and banks
./tools/soundtrack/produce validate
# Or: ./tools/soundtrack/produce all
./tools/defold build
./tools/defold smoke
./tools/defold input-smoke
```

The audio wrapper uses the repository-documented `luajit -joff` validation lane
when available (or respects an explicit `RIFF_QA_LUA`); the ordinary project
validator keeps its portable default. All assertions remain enabled, with JIT off
for allocation checks. `--only <cue substring>` bounds generation. No successful take is overwritten.
Generation failures are logged per job; other generation jobs continue, and old
runtime audio remains intact until a complete integration is available. A rerun of
prepare/integrate verified **89 Ogg files were not rewritten**, recorded in
[idempotency.json](audio-production/idempotency.json). To replace a take, keep its
old raw/archive source, add a fresh source/version, update catalog/provenance and
regenerate through these steps; do not edit immutable registered source bytes.

## Validation and remaining review

Detailed results and evidence are consolidated in `build/audio-production/` and
[verification.json](audio-production/verification.json). The inventory table and
final test matrix below are generated from actual measurements at completion.

For a human-approved replacement, the existing `game/content/audio/music.json`
is still the runtime authority: register a **new** immutable generated WAV source
and SHA256 under `assets/audio/source/gaf/`, retain the prior registry entry/source,
point the existing cue IDs at the new master and reviewed region, then run:

```sh
.cache/ui-qa/bin/python tools/audio music-process
.cache/ui-qa/bin/python tools/audio ogg-process
./tools/assets data
.cache/ui-qa/bin/python tools/audio check
./tools/defold build
```

Do not overwrite the existing prepared source or delete its registration. The
production profile's automatic selection is a provisional technical choice, not
a substitute for entering a human-approved take/region into the runtime catalog.
Also audition the 72 Ogg derivatives against their retained PCM inputs for short
UI attacks, engine/tyre loop seams and pit-tool transients.

## Delivered Ogg inventory

All 17 new exports below passed decoded technical checks; musical approval is pending. Seeds, complete prompts, source hashes and route details are in [catalog.json](audio-production/catalog.json) and [prepared.json](audio-production/prepared.json). LUFS values describe the decoded assets, not the complete game mix.

| Cue | Seconds | LUFS | True peak dBTP | KiB |
|---|---:|---:|---:|---:|
| `w01_01_iron_chorus` | 146.72 | -18.02 | -4.14 | 3007.7 |
| `w01_02_razorline_riot` | 192.14 | -19.03 | -4.19 | 4230.4 |
| `w01_03_into_the_cathedral` | 199.58 | -18.07 | -5.24 | 4133.7 |
| `w01_04_thunderforge` | 176.00 | -18.03 | -5.89 | 3816.7 |
| `w01_05_frostfire_run` | 145.82 | -19.13 | -4.02 | 3512.2 |
| `global_main_menu` | 36.92 | -18.05 | -4.60 | 850.9 |
| `global_garage` | 43.20 | -18.02 | -4.99 | 870.6 |
| `global_championship` | 41.74 | -18.23 | -3.97 | 887.8 |
| `global_results` | 37.18 | -18.05 | -4.65 | 813.0 |
| `global_podium` | 69.84 | -18.04 | -7.26 | 1731.3 |
| `global_champion` | 124.80 | -18.05 | -6.42 | 2533.6 |
| `global_riff_rewind` | 44.30 | -19.53 | -3.71 | 954.3 |
| `ambient_arena` | 16.00 | -29.77 | -13.79 | 125.8 |
| `ambient_scrapyard` | 16.00 | -29.88 | -9.58 | 138.7 |
| `ambient_cathedral` | 16.00 | -29.80 | -14.60 | 133.6 |
| `ambient_forge` | 16.00 | -30.63 | -15.34 | 122.7 |
| `ambient_frostfire` | 16.00 | -31.44 | -9.80 | 129.4 |

The new music and ambience occupy 28,664,108 bytes. The 72 additional existing-sound Ogg derivatives occupy 855,813 bytes and retain their original WAV inputs. All native sound resources reference Ogg. No model weights or raw generation archives enter the playable archive.

The full-field endurance extension is explicitly opt-in (`racing.music_probe=1` and `racing.music_full_grid=1`). It uses the normal difficulty roster and leaves opponent AI active. Ordinary lap fixtures retain their original parked-opponent behavior; ordinary gameplay never enables either test option.

## Recorded test scope

| Check | Observed result / evidence |
|---|---|
| Audio registry, sources, licenses and Ogg outputs | `AUDIO CHECK PASS`, `build/audio-production-audio-final-check.log` |
| Final ordinary build | `./tools/defold build` completed; `build/audio-production-final-build.log` |
| Native gameplay smoke | PASS on NVIDIA Vulkan; `build/audio-production-smoke-native.log` |
| Native input smoke | PASS: start, acceleration, drift/boost, pause/freeze and restart; `build/audio-production-input-native.log` |
| Championship UI | PASS, keyboard at 1280×720; `build/audio-production-championship-ui.log` |
| Settings | PASS: Master and Music/SFX/Ambience/UI faders persist across restart and reset; `build/audio-production-settings-final.log` |
| Final soundtrack director | 31 route passes: six active UI cues and five tracks × five difficulty lifecycles; `build/audio-production-director-final-native.log` |
| Real pit service | PASS: one actual service, same music voice, duck gain 0.5664 and restored 0.8000; `build/audio-production-pit-native.log` |
| Weather/place fixtures | Five native 12-driver fixtures, with decoded playback capture and no clipping; `build/audio-production/native-fixtures.json` plus Iron fixture |
| Isolated eleven-lap endurance | PASS, six music wraps, final-lap response, results and podium; `build/audio-production/endurance-final/frostfire_run/` |
| Security scan | Three repository Semgrep rules, 45 files, zero findings; `build/audio-production-security-final.json` |
| Preservation and repeatability | 39 protected files unchanged, 82 previous processed sounds and seven Mureka exports unchanged, three legacy WAVs unchanged; 89 Ogg exports unchanged on repeat preparation/integration |

The director matrix exercises routing and voice/bank lifecycles, **not 25 complete races**. Weather fixtures run about 36 simulated seconds with injected audio events; older capture metadata's default `laps=3` is not a completed-lap claim. The isolated eleven-lap pilot parks opponents and does not prove twelve active racers. A separate full-field run is recorded below when complete.

Final director, pit, UI/settings and smoke checks use the native sound API but a muted output; they establish runtime behavior rather than recorded audible quality. Playback capture runs use an isolated PipeWire monitor and retain WAV recordings. Streaming-enabled captures describe their frozen build; the final shared project keeps streaming disabled.

No subjective hearing assessment, Steam Deck execution or Steam Deck frame-time measurement was performed. Whole-process RSS includes rendering, physics, geometry and other systems and is not an isolated audio memory budget. The new music uses dynamic banks and the existing voice limits; the configured four-MiB streaming cache is inactive in the final configuration.

All five race selections, the seven UI takes (including prepared-only Rewind), five place beds and 72 converted existing sounds still require human comparison. Review vocal leakage, subgenre/riff identity, cymbal fatigue, phrase/downbeat continuity and SFX masking using [LISTENING.md](audio-production/LISTENING.md). Technical seam checks do not certify musical phrasing. Rewind has no existing gameplay producer and is prepared without inventing a replay mechanic.

## Full-field endurance result

The separate native Frostfire Run / Legendary Set test passed with **twelve active racers and eleven real player laps**. Unlike the isolated lap fixture, opponent AI was not parked or marked finished. The finish screenshot shows `1st / 12`, `11 / 11`. Actual lap telemetry reports an average 92.07 seconds over flying laps, eleven credited jump landings, no recoveries and no hazard hits. This is one full-field long race, not a full-field endurance run on every track/difficulty.

The recorded mix lasts **1042.112 seconds**, peaks at **−7.779 dBFS**, has RMS **−24.111 dBFS** and **zero clipped samples**. Six native music wraps, final-lap response and the results cue were observed. At completion there was one music voice and at most two loaded music banks. Mean/max music coordinator update time was 0.0395/5.3029 ms; this is not a whole-game frame benchmark. Peak whole-process RSS was 807,276 KiB.

Evidence: `build/audio-production/full-grid/frostfire_run/music-expert-11laps-music2.{json,log,wav,png}`, with the finish screenshot ending `-results.png`. Frozen playable archive SHA256: `44059fcd77a27dcef4fddb67d28f5279ee63c23f69b80dd817cdea1a10adb9e2`. Source is the final streaming-disabled configuration. The generic earlier isolated eleven-lap recording and the separate podium/director checks remain distinct evidence.

## Earlier failed or superseded checks

The first native streaming attempts failed on compressed cached audio resources and later on short multi-voice chunk reads; the two corrections and their isolated successful captures are described above. The first eleven-lap attempt hit the old 840-second test timeout after nine laps. Only the opt-in music pilot's timeout was extended, and both replacement eleven-lap runs passed. An initial settings probe used stale fixed row indices after the existing pit binding / Race Intro setting additions; it now derives those rows from the live settings schema, and the final persistence/reset probe passed.

A slow reference-interpreter validation rerun was deliberately stopped after more than 30 minutes, not accepted as a pass. The earlier complete default validation passed with 279 Python tests. The final rerun uses the repository-documented engine-compatible `RIFF_QA_LUA='luajit -joff' ./tools/validate` lane, preserving assertions and disabling JIT for allocation checks. Final status is recorded in verification.json. Test-fixture log strings named `FAILED`/`BLOCKED` inside Python QA-report tests are expected fixture content; the unittest runner's final result is authoritative.

## Local delivery and transfer

This is an uncommitted local delivery. Runtime Oggs, manifests, small SA3 source edits and code are present in the working tree. The twelve large generated music edit WAVs are excluded by the explicit `assets/audio/source/gaf/w01_*.wav` / `global_*.wav` rules in `.gitignore`; they exist locally, and the separate 48-kHz masters/raw candidates remain in the recorded GAF output archive. A transfer to another machine must include that audio archive or the registered source edits as well as the reviewable working-tree changes. Re-run preparation from the preserved raw takes before source-check validation on a fresh machine. No commit, push, model redistribution or remote publication was performed.

## Final completion status

**PASS:** `RIFF_QA_LUA='luajit -joff' ./tools/validate` completed the full project validation (424 Lua files, tracks, licenses, source hashes and gameplay) and **282 Python tests** in 207.535 seconds for the Python phase. Complete log: `build/audio-production-validate-engine.log`. The ordinary final build, native gameplay/input smoke, UI/settings checks, audio checks, Semgrep and full-field eleven-lap capture also passed as detailed above. No runtime source was edited after the final default archive was built.

Start the playable local project with `./tools/defold run`. The final build is `build/default/game.projectc` with the wrapper-managed Linux engine. Technical work is complete; **all generated takes and converted sounds still need the human listening review described above**. Streaming remains disabled under the latest shared-project user approval. No Steam Deck or subjective musical approval is claimed.
