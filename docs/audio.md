# Native audio and CC0 pipeline

Riffcharged Racing uses the sound components of Defold 1.14.2. Supplied original soundtrack
playback now uses saved Music settings; see [music.md](music.md) for the current
musical review status. The prototype riff remains exclusively opt-in with
`./tools/defold run --boot race --test-music 1`.
The visual beat clock remains active independently of audible music.
The opt-in original riff uses component gain .85; the isolated masking probe sets
Music to .8 without changing saved user preferences.

## Ownership and API

`game/core/audio/service.lua` owns category levels and the small public API:

```lua
local audio = require "game.core.audio.service"
audio.play_sfx("boost_start", {gain=.8})
audio.play_ui("confirm")
audio.play_world("steam_vent", {gain=.5, pan=-.2})
local h = audio.start_loop("engine_low", owner)
audio.set_loop_gain(h, .5)
audio.set_loop_pitch(h, 1.2)
audio.stop_loop(h)
audio.set_category_volume("ambience", .6)
```

Gain options are relative to registry gain. Loop handles are opaque; never cache
native component URLs in gameplay. Owners must be stable per system/entrant.
Repeated starts with the same sound/owner reuse the handle. Detached or evicted
handles cannot control a later voice, and old completion callbacks cannot remove
new playback. Defold play IDs stop individual voices explicitly; deleting a GO
alone does not stop sound.

`voices.lua` allocates unique components. Defold component gain, pan and speed
apply to every sound on that component. Each controlled voice therefore has its
own component. Loop play speed is 1; component speed applies the desired pitch
once. Loop launch gain is also 1; the adapter sets component gain to registry
variation times dynamic gain. In the pinned engine, property changes replace the
active voice's launch parameter, so the adapter explicitly retains registry gain.
Each generated component's resource gain/speed is 1. `sound.use_linear_gain=1`
makes authored gains literal. This behavior was checked against the
[original 1.13.2 engine source](https://github.com/defold/defold/blob/1.13.2/engine/gamesys/src/gamesys/components/comp_sound.cpp#L257).

The persistent app owns the UI bank and advances service time. The race proxy
owns the race and current Iron Chorus bank. `audio/session.lua` binds the session
bus, engine, feedback and ambience. Bootstrap detaches old banks before restart
and finalization; pause freezes both race banks, while UI remains responsive.
The persistent shell additionally owns generic soundtrack transitions and dynamic
music banks. Proxy hooks enqueue music work for the shell update: `go.set` cannot
control shell objects from the race collection. No FMOD or native extension is added.

## Categories and budgets

Master uses Defold's native master group exactly once. Independent SFX, Ambience,
UI and Music groups have saved 0..1 levels. Existing version-2 saves gain UI and
ambience defaults of 1 without resetting any settings/progression. Forward-version
read-only protection stays in place.

Settings previews reuse this architecture (no second volume system). Every slider step stores the value, applies it
(`preferences.apply` -> `service.set_category_volume`) and saves; then `game.app.pause_flow` plays an existing sound at the
new gain: the navigate click for Master and UI, the `#cue` component (group `sfx`) for SFX after `service.apply_group('sfx')`
pushes the stored level to the mixer group (a no-op when the engine does not know the group, in which case no preview plays),
and the `#pulse` component (group `music`) for Music while a race is paused (menu music is already audible elsewhere).
Ambience has no menu sound, so its row says "Heard during races" and a change only answers with the navigate click. Master scaling every group through Defold's master group is
documented above, not verified by a unit test (`tests/audio.lua` stubs the mixer).

Tyre sounds (`game/core/audio/tyres.lua`, from the cosmetic tyre state of `core/racers/tyres.lua`, see `docs/tyre-smoke-and-brakes.md`): `tyre_skid` (the squeal of locked wheels, loop,
priority 64, four voices: the human kart or karts and the two nearest opponents within 34 m), `tyre_lockup` (a chirp when a wheel locks, one-shot, priority 58) and `disc_sizzle`
(glowing brake discs, loop, priority 48, human karts only). All three are original synthesized sounds (`tools/audio_pipeline/skid.py`, CC0-1.0, no recorded source);
the debug line (`racing.audio_debug=1`) prints `tyre_loops`.

Managed limits are 33 global, 20 SFX, 8 ambience, 2 UI and 3 music voices (two
audible fade voices and one suspended menu voice).
Native capacity is 48 playing instances and 192 components per collection; these
are different limits. Per-ID limits and cooldowns also apply. A higher-priority
request can evict a lower-priority voice in the saturated category (or globally).
Equal/higher-priority voices stay protected. Engine priority is 100, race cues
95, UI 90, boost 80, surface 70, drift/gameplay 65, impacts 60, opponents 30 and
ambience 10–15. UI navigation cannot stack, player engines cannot duplicate,
and at most four inexpensive nearby opponent loops play regardless of grid size.

## Authoring

Edit `game/content/audio/sounds.json`, `engines.json`, `surfaces.json` and
`worlds/iron_chorus.json`. Run `./tools/assets data` to generate Lua registries,
.sound banks, collections and credits. Generated files are not authoring inputs.
Registry entries include asset/variants, category, bank, gain, gain_min/max,
pitch_min/max, cooldown (seconds), loop, positional, max_voices and priority.
`asset` is the first variant; `variants` overrides it when present. Runtime paths
appear only in registry/config assets. Each variant has independent voice slots;
the allocator still enforces the sound's combined max_voices limit.

Add a recipe, a verified source entry and a registry entry, process it, generate
content, then validate. Add engine profiles by configuration and reference their
ID from the kart's audio_profile. New worlds supply an audio profile and bank
through the established collection generator; only the active world loads.

Engine profiles: `engines.json` holds one profile, `standard`, which all twelve karts name in their
`audio_profile` (`tests/audio.lua` checks that every kart names an existing profile). Until 2026-11-10 it
was called `riff_runner` and four more profiles (`ironclad`, `static_spark`, `groove_machine`,
`road_howler`) belonged to the generic karts that were removed with the placeholder clean-up; their
pitch and response values are in the git history. Giving the true low-poly karts their own engine
voices is a sound-design task: add a profile per kart and point its `audio_profile` at it.

## Source and processing policy

External sampled SFX must be CC0-1.0. Local project-generated ACE-Step/SA3 outputs use the narrowly validated LicenseRef-Project-Generated provenance exception; see AUDIO_SOUNDTRACK_INTEGRATION.md and audio-production/licenses/GENERATED_OUTPUTS.md. No attribution-only, NC, GPL-linked, unclear royalty-free
or ripped game audio is allowed. Verify the specific recording's page, not the
creator's general profile. Canonical provenance remains in
`assets/licenses/registry.json`; the generated
`assets/audio/licenses/AUDIO_ASSETS.md` and in-game credits expose it.

Source ZIPs, WAVs and official HQ previews are immutable under
`assets/audio/source/{kenney,opengameart,freesound,other}`. Never edit them or
extract into that directory. The Freesound previews are transparently documented
as MP3 derivatives, not lossless originals. Every source is SHA256 pinned.

```sh
./tools/audio acquire    # missing pinned sources only; refuses changed bytes
./tools/audio process    # deterministic recipes -> processed runtime files
./tools/assets data      # generated bank/config/credits resources
./tools/audio check
./tools/validate
./tools/defold build
```

Offline tools need Python numpy/scipy/soundfile and ffmpeg with libvorbis.
`assets/audio/recipes.json` records trims, EQ bands, pitch, layers, gain, tonal
accents, noise seeds and peak ceilings. DSP performs mono/44.1 kHz conversion,
RMS staging per raw layer, bandpass EQ, soft saturation, fades and raised-cosine
loop overlap. Peaks are limited downward only: quieter material is not all
normalized to maximum loudness. Recipes preserve PCM16 WAV processing inputs for short feedback/engine/contact sounds; native playback uses their Vorbis derivatives. Existing 10–12 second ambience remains Vorbis OGG. All new runtime files live exclusively
in `assets/audio/processed`; source assets do not enter the runtime dependency
graph. A manifest checks recipe/DSP hashes and output bytes; bit-exact OGG encoding
keeps repeated processing reproducible with the same toolchain. No track geometry edits
or asset/collision rebuild were required.

### Sounds computed by the project (SOUND-01, 2026-12-23)

Forty-five sounds are not cut from recordings but computed: race calls, the start, sustain, charge stages and end of a
drift, boost, jump and landings, scrape, groove, amplify, solo, shortcut, water and rain, the five ambience beds and the menu. `tools/audio_pipeline/riff_synth.py`
holds the instruments (plucked string, amplifier, drums, cymbals, metal bodies, wind, water, fire),
`riff_voices.py` one function per sound. A recipe with `"synth": "riff"` names its `voice`, the export peak and, in
`layers`, the CC0 recordings a voice mixes in (the landings, two ends, the audience of solo and shortcut). Every part has its own seed, so a recipe gives
the same samples each time. `peak_db` is set so that a sound is as loud as the one it replaced, which is how the owner
compared them. The choice is in `docs/engineering/audio-sprint-4/listening-approvals.json` (sets
`sound-01-listening-1` and `sound-01-listening-2`).

`./tools/audio` needs scipy and soundfile: `.cache/ui-qa/bin/python tools/audio process --only <part of the path>`.

## Legacy Mureka metadata boundary

`audio.hooks` accepts optional callbacks named menu, world_preview, race,
final_lap, solo, amplify, results and victory. Hooks carry state/route/preview
metadata; no track paths or music logic enter kart feedback. Existing selector
preview callbacks remain compatible. Future menu/race/results players and victory
stingers can consume these hooks and the Music category independently of SFX.

### Per-track Mureka metadata (Metal World 1)

Each `game/content/tracks.json` entry may carry a `mureka` block (validated by `shell_assets.validate`):
`music_id` (`mureka.metal.<track_id>`), `status` (`pending` until a real track is attached), `genre`, `bpm`, `mood`
and `hooks` for menu, preview, race, final_lap, results and victory. Race sessions put it in `session.mureka` and
`audio.music_hook(name, data)` fills `data.track_id` and `data.mureka` from `audio.music_context`, so a future player
can pick a stem set per track without any track branch in the audio code. Those legacy labels do not select the current local soundtrack; actual playback uses music.json and the persistent coordinator described in AUDIO_SOUNDTRACK_INTEGRATION.md. Genres/BPM: Razorline Riot (thrash, 176), Machine Reign (industrial, 120), Cathedral of Ash (doom, 74),
Frostfire Run (folk metal, 140); Iron Chorus has no `mureka` block yet (world tempo 148). Each overlay's music block
(`bpm`, `beats_per_section`, `sections`) uses the same tempo, so Groove/Amplify pulses and the BPM-locked Machine
Rhythm hazards stay in time with a future track.

### Per-track ambience (Metal World 1)

Every race collection embeds the shared `metal_world_1` sound bank and the track's own profile
`game/content/audio/worlds/<track_id>.json` (overlay key `audio`, `overlay.replace`). A profile lists
`global_layers`, per-art-zone `zones` loops, positional `emitters` (prefix of a landmark id), one-shot `accents` per
zone and optional `metal_routes`. `tools/audio_pipeline/content.py` checks zone ids against the track's art zones,
emitter prefixes against landmarks and accent names against `sounds.json`. New loops/accents are derived from
existing CC0 sources by recipes (`./tools/audio process`); `dsp.py` is untouched.

## Debugging and validation

`--audio-debug 1` prints speed, low/high gains, pitch, surface, zone, voices,
loops, lifetime peak and update mean/p95/max. `service.debug()` additionally
exposes recent SFX and every category volume. Nothing is displayed normally.

`./tools/defold audio-smoke --mode race --test-music 0 --probe-timeout 420`
records three laps. Repeat with `--test-music 1` for the original temporary riff.
`--mode fixture` exercises cues, pause and explicit bank cleanup using injected
events; add `--difficulty legendary_set` for a twelve-racer field and all five
player engine profiles. It does not replace physics/gameplay validation. The Linux probe forces
OpenAL through Pulse and records an isolated PipeWire monitor, routing only its
own stream. It restores/deletes its temporary sink, avoids progression writes,
rejects silent output/clipping and requires at least 6 dB SFX-only peak headroom.
Recordings, screenshots, metrics and logs live in `build/audio-evidence`.

Use headphones/speakers to audition those recordings and manual driving for
comfort, engine character and music masking. Automated level/event measurements
cannot certify that racing is subjectively satisfying.

## Task handoff

Safe Qwen work: add already-verified CC0 variants through recipes/registry;
tune profile gains/pitches within existing budgets; change charge cues; author
ambience layers/zones using existing rules; regenerate and run prescribed checks.

Codex/Claude work: alter allocation/lifecycle, native sound controls, event
semantics, collision/landing telemetry, music synchronization/streaming, new world
bank ownership, platform backend diagnosis or performance budgets. See sfx.md
for the concrete sound behavior and this pass's evidence.

## Current local soundtrack and Ogg runtime

See [AUDIO_SOUNDTRACK_INTEGRATION.md](AUDIO_SOUNDTRACK_INTEGRATION.md) for the 2026-11-08 provisional ACE-Step soundtrack. All native Sound resources now use Vorbis; existing processed WAVs remain unchanged as derivative inputs. `tools/audio_pipeline/vorbis.py` records the 72 additional Ogg exports and source/output hashes. Re-export with `.cache/ui-qa/bin/python tools/audio ogg-process`, then `./tools/assets data`.
