# Riff Racers SFX behavior

This first pass creates 61 processed CC0 assets from seven source families:
Kenney Impact Sounds and UI Audio; domasx2 engine material; BMacZero Mechanical
Sounds; qubodup Karting; mglennsound crowd; and kyles industrial steam. Original
project tonal/noise accents are CC0. Exact inputs, ZIP members, edits and output
paths are listed in recipes.json and AUDIO_ASSETS.md.

## Kart sound

Engine low and high loops run continuously for the player. Speed is normalized
by the selected tuning maximum times handling speed multiplier; it smooths over
.12 seconds. Throttle smooths by profile response. A broad .28–.93 speed blend
uses equal-power gains, smooth pitch and a modest boost lift. Airtime slightly
reduces engine weight. This is an arcade model with no drivetrain simulation.
The high loop retains a speed-dependent coasting floor; releasing throttle at
speed does not make the kart nearly silent. Full-throttle level stays bounded.

Five profile IDs match the configured roster: Riff Runner is balanced, Ironclad
lower/heavier, Static Spark sharper and more responsive, Groove Machine warmer
and slower to respond, Road Howler higher revving. Profiles set base/top pitch,
low balance, response, exhaust floor and boost pitch. They initially share engine
samples; there is no separately sampled exhaust or electric motor system.
Opponents use one cheaper loop each; the closest four inside 34 m acquire voices,
existing voices remain eligible to 42 m, and quadratic attenuation keeps them
below the player. Twelve-entry fields do not require twelve detailed engines.

Drift events start the scrape/friction/tonal identity and three rising charge cues.
The loop gains a little pitch/weight with charge. The drift edge supplies release;
the gameplay drift_boost event supplies its concise reward. Boost state edges
combine pads, drift and Amplify into one start/loop/end sequence, preventing
stacked boost loops. Amplify also has its own restrained activation/expiry cue.

Road, offroad and metal have quiet rolling/contact loops, fading over .15 seconds
with speed-dependent pitch and level. The existing gameplay surface remains
road/offroad. Audio-only metal is selected on the active authored Solo bridge;
no drift eligibility or handling rules change.

Jump emits a short cue; airtime above .4 seconds introduces restrained wind.
Landing telemetry captures downward speed before ground snap. Airtime below .08
seconds plus impact below 2 m/s is silent; medium begins at 4 m/s and heavy at
7 m/s. Gain also increases with the selected class.

## Contact feedback

Barrier contact and kart contact carry explicit identity/kind and pre-response
impact speed. Kart pairs use relative closing speed; original scoring severity
is preserved. Light/medium/heavy thresholds are 2/5/10 m/s, with three processed
metal impact variants per class and lower gain for lighter contacts.

Contact must separate for .12 seconds before another impact is eligible; impact
cooldown is .25 seconds. The registry also caps variants to two voices per class.
Sustained meaningful barrier tangential speed above 4 m/s starts a scrape loop;
its heartbeat expires after .12 seconds. Contact never changes physics.

## Race, gameplay and UI

Observed countdown numbers each cue once, followed by GO. Valid lap transitions
cue new/final lap, and player finish cues once. Important Groove crossings (paid
Amplify cost and full meter) cue once and rearm after spending. Solo entry/success
are quiet; shortcut discovery cues only once per profile/session, without writing
progression early. Existing results commits remain authoritative. Personal-best,
challenge and unlock cues schedule once after a new committed result; PB compares
against an existing earlier record. No voice narration is added.

UI navigation follows changed focus/selector/settings actions. Meaningful commands
cue confirm/back, transitions have a quiet accent, and reusable disabled,
challenge, unlock and personal-best IDs are available. GUI construction does not
play navigation sounds. Music-inspired tonal accents share intervals with race
and drift cues. Navigation has one voice and a short cooldown; UI has two voices.

## Iron Chorus

Global distant crowd and low industrial hum remain quiet. Existing art-zone
IDs control .75-second fades: Furnace Run brings steam/machinery, Main Stage and
Mosh bring closer crowd, Amp Tunnel brings enclosed rumble, Maintenance adds
mechanics, and Final Riff raises crowd. Unneeded layers fade away and stop.
Landmark prefix rules place machinery at furnaces and speaker structures; at
most two nearby emitters use quadratic distance attenuation and listener-yaw
stereo pan. No occlusion/reverb graph is built. Deterministic zone accents occur
every 6–12 seconds, one at a time, with three steam variations and a metal clank.

## Processed delivery

All paths below are relative to `assets/audio/processed`. Unqualified files are
PCM16 WAV; the five long ambience beds use OGG Vorbis. The manifest records every
file's recipe/DSP hashes, duration and output checksum; source hashes reside in
the canonical license registry.

| Directory | Files | Outputs |
| --- | ---: | --- |
| kart/engine | 3 | engine_low, engine_high, engine_opponent |
| kart/drift | 10 | drift_start, drift_loop, drift_charge_1/2/3, drift_release, drift_boost, surface_road/metal/offroad |
| kart/boost | 3 | boost_start, boost_loop, boost_end |
| kart/collision | 10 | collision_light_1/2/3, collision_medium_1/2/3, collision_heavy_1/2/3, scrape |
| kart/landing | 5 | jump, airtime, landing_light/medium/heavy |
| race | 5 | countdown, go, new_lap, final_lap, finish |
| gameplay | 7 | groove_ready, groove_full, amplify_start/end, solo_entry/success, shortcut_discovery |
| ui | 8 | navigate, confirm, back, disabled, screen_transition, personal_best, challenge_complete, reward_unlock |
| worlds/iron_chorus | 10 | crowd_distant.ogg, crowd_stage.ogg, industrial_hum.ogg, furnace_steam.ogg, tunnel_rumble.ogg, machinery.wav, metal_clank.wav, steam_1/2/3.wav |

The delivery has 53 registry IDs, 61 runtime files, 3,418,848 encoded bytes
(3.26 MiB) and an estimated 7,736,898 bytes of decoded PCM16 samples (7.38 MiB).
The decoded estimate is not an isolated native allocation measurement.

## Evidence and practical limits

`./tools/validate` passed all gameplay, progression, audio and shell contracts:
111 Lua files and 44 Python tests, including corrupt-source/non-CC0/path/profile
rejection, reproducible OGG encoding, native parameter semantics, stale handles,
concurrency, cooldowns, landing thresholds, smoothing and coasting response.
`./tools/defold build`, `smoke`, `polish-smoke`, `input-smoke` and `menu-smoke`
passed. Actual keyboard driving covered charged drift boost, pause/recovery and
restart; Bullet probes covered jumps/landings, Solo traversal and paid Amplify.
The bounded Semgrep configuration reported zero findings across 336 files.

Native OpenAL playback was captured from an isolated PipeWire/Pulse monitor.
The final SFX-only run completed three laps with five racers, 14 jumps/landings
and 91 boosts; its recording peaks at −14.49 dBFS, with −31.90 dBFS RMS and zero
clipped samples. Managed voices peaked at 16. Recordings include wall-clock loading
and pauses; RMS is an overall recording measurement, not active-race loudness.

| Native run | Peak dBFS | RMS dBFS | Clipped samples | Peak game RSS |
| --- | ---: | ---: | ---: | ---: |
| Three laps, music disabled | −14.49 | −31.90 | 0 | 363.8 MiB |
| Three laps, opt-in temporary riff | −9.86 | −27.51 | 0 | 362.1 MiB |
| Twelve-racer fixture, music disabled | −14.30 | −31.45 | 0 | 369.3 MiB |

Evidence is in `build/audio-evidence`: `race-music0.wav/.json/.log/.png`,
the corresponding `race-music1` masking capture, twelve-racer fixture captures,
and `asset-budget.json`. Build evidence is local and reproducible with the commands
in audio.md. The fixture deliberately injects cue events and cycles all five
player profiles; it complements the actual physics probes. It verifies twelve
racers, at most four opponent engines, bounded voices, pause and bank cleanup.
Whole-game RSS includes graphics, physics and the engine. Adapter timings measure
Lua wall time rather than isolated audio CPU use; host scheduling causes outliers.
These measurements do not establish a target-device frame-rate guarantee.
The final SFX-only three-lap run recorded a .110 ms mean adapter update, a .50 ms
p95 upper histogram bound and a 5.058 ms worst wall-time sample.
The final twelve-racer fixture peaked at 15 managed voices, with a .145 ms mean,
.50 ms p95 upper bound and 1.519 ms worst adapter wall-time sample. All five kart
profiles, pause and complete race-bank cleanup passed without native audio errors.

Subjective critical listening remains a human acceptance step. This agent can
record and analyze engine output but cannot hear it in this execution environment.
Source previews are lossy; crowd beds are mono to keep this pass compact. Current
world audio uses simple distance/pan and zones, without native spatial occlusion,
reverb or HRTF. Thresholds and profile defaults need device/headphone playtesting.
The original temporary music loop is only a masking check, not a Mureka track.
The music comparison verifies native playback and electrical headroom; instrument
separation, comfort and perceptual masking still require human listening.
