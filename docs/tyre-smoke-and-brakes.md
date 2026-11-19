# Locking wheels, tyre smoke and glowing brake discs

Owner request (24 October 2026): on a dry road, a hard brake or the hand brake should lock the wheels, make little smoke clouds, and the brake discs should
glow once they get too hot. It applies to every kart (all six models, human and AI). It is a **visual layer only**: the handling is unchanged
(rule 8 of `docs/qwen-rules.md`, no tyre physics), nothing here is read back by the simulation.

## What the player sees

- **Hard brake** (brake input at least 0.7, rolling forward faster than 7 m/s, dry road, kart on the ground): all four wheels lock within about a
  twentieth of a second, stand still while the kart slides on, and smoke. They turn again below 3.5 m/s. A light brake locks nothing.
- **Hand brake** (the drift button, `k.drifting`): the rear pair locks and smokes with a thinner veil (at most 85 %); the front pair keeps rolling. Since Sprint 3 / AP-07 the
  drift smoke follows the **slide** of the kart and its **boost tier**, starts as a thin veil at the wheels and runs out behind the kart (details, measurements and parameters:
  `docs/engineering/vfx-sprint-3/03-driving-effects.md`, section Drift).
- **Smoke**: soft grey-white puffs from the contact patch of every locked wheel. They trail behind at the kart's speed, rise slowly, spread
  (a drift flings them sideways) and fade over about 1.3 s. More speed, more smoke; nothing below 3 m/s. A puff is born with the smoke its wheel made at the moment it was
  emitted (the kart hands the shader the smoke of the last 1.75 s), so a cloud grows from the wheels backwards and thins out behind the kart.
- **Brake discs**: each wheel has a slotted disc between its spokes (steel when cold). Braking puts heat in (the front pair 100 %, the rear 60 %), the hand brake adds a little
  to the rear, airflow and time take it out (a standing kart keeps its discs hot for seconds). Past a threshold the disc glows dull red, then orange,
  then yellow-white, and feeds the bloom like a lamp. One full stop from top speed only just lights the front discs; two or three in a row make them
  clearly orange. Ordinary braking and a long drift stay below the glow.
- **Dust (Sprint 3 / AP-08)**: a kart on the GROUND beside the road throws dust from the same wheels and the same GPU field, in the colour of that track's floor, above 4 m/s on dry ground. What lies
  under a kart comes from `game/core/track/material.lua` (asphalt, pit, route, metal, kerb, deck, ground; read-only, `query.surface` is unchanged): the kerb and the shoulder deck of elevated runs are hard and
  throw no dust; there is no grass, gravel or sand in these tracks. Every puff also stands on the ground height of the moment it was thrown (`trail_ground`). Details and measurements:
  `docs/engineering/vfx-sprint-3/03-driving-effects.md`, section Surfaces.
- **Dry only**: a wet or snowy road (weather system on) locks no wheel and makes no tyre smoke, the wheel spray (`docs/weather.md`) takes over. A damp road
  fades the effect (`tyres.dry`). Grass and the air lock nothing either; the discs still heat while braking on grass.

### The AI

The AI karts show all of it. A first version of this document said the AI brakes only gently and never locks: that was wrong. The AI's pace planner (`ai/speed.lua`) brakes
continuously up to input 1.0 (only the old fallback driver uses .35). Measured over two laps of Iron Chorus with twelve AI karts: every kart reaches input 0.7 or more about 20 to 30
times, but only for **0.03 to 0.13 s** each, a P controller's pulse into a corner, far too short to see. So a lock now **holds for at least 0.2 s** (`LOCK_HOLD`), the wheel
**spins up again slowly** (inertia, `RELEASE_RESPONSE`) and the smoke **thins out over about 0.25 s**: a pulse reads as one puff and a short squeal. The AI's racing is untouched:
nothing here changes its inputs, only how the same braking looks. The hand brake drifts of the AI (about 10 to 20 % of a lap) smoke and skid like the player's.
The same hold applies to a human who only taps the brake.

## Skid marks

Locked wheels leave black rubber on a dry road (`game/render/weather_marks.lua`, the existing tyre-mark ring, kind 0 "rubber"): **all four wheels** of a hard brake, the **rear pair** of a hand brake,
each ribbon as wide as its tyre (front .28 m, rear .34 m) at the wheel's real position (taken from `racers.json`, so a Hard Rock Kart with its wider rear track marks where its tyres are).
The ribbons use the ring of 6144 segments the drift marks already used (a lock samples every 0.9 m); they fade by age like any rubber mark (18 s). On a wet or snowy road the water
and snow tracks stay as they were and no black skid is drawn. The marks belong to the weather pass (`weather_b.x`), which every real race has (a clear day is a weather); a race with
`racing.weather=off` and the probes (which run dry without the weather system) draw none, like they draw no drift marks.

## Sound

Three original synthesized sounds (`tools/audio_pipeline/skid.py`, recipes in `assets/audio/recipes.json`, CC0-1.0, no recorded source; `./tools/audio process --only kart/tyres` renders them):
`kart/tyres/skid_loop.wav` (a 1.6 s loop: a howling tone around 1.2 kHz that wanders and wobbles in stick-slip amplitude over bandpassed rubber noise), `lockup.wav` (a 0.3 s falling chirp with a
rubbery burst, played once when a wheel locks) and `disc_sizzle.wav` (a 2 s loop of high hiss with sparse crackle ticks). `game/core/audio/tyres.lua` plays them:
the human kart(s) hear their own squeal (level follows the smoke, pitch follows the speed, a fade in of .06 s and out of .22 s), the chirp and the sizzle of glowing discs; of the field the
two nearest opponents within 34 m squeal and chirp with a distance gain and a pan like the opponent engines. Nothing plays in the countdown or for a finished kart; loops die away instead of being cut.
The sounds were checked by spectrum and level (squeal peak at its pitch, sizzle mostly above 5 kHz, chirp falling, loops without a seam, `tests/test_tyre_sounds.py`),
**not by ear**: whether the squeal is too shrill or the sizzle too faint is a listening decision for the owner (gains are in `game/content/audio/sounds.json`: `tyre_skid` .32, `tyre_lockup` .45, `disc_sizzle` .5).

## How it is built

| Part | File | Role |
| --- | --- | --- |
| Kart state | `game/core/kart/controller.lua` | `k.brake = input.brake` (one new field, nothing reads it in the handling) |
| Tyre state | `game/core/racers/tyres.lua` | pure Lua: lock, smoke and heat per axle, hysteresis, dryness; tuning constants at the top |
| Wheels, glow | `game/core/racers/view.lua` | wheel spin x (1 - lock), the `heat` constant of the wheel models, publishes `session.tyres[i]` |
| Smoke | `game/render/tyre_smoke.lua`, `wx_smoke.vp/.fp/.material`, `game/content/fx/weather/wx_smoke.model` | one GPU particle field for 12 karts x 4 wheels on the wheel spray's mesh; no CPU emitters (the engine allows 64, the world effects use 52) |
| Disc glow | `game/render/lowpoly.fp`, `lowpoly.material` | surface code .375 = brake disc; constant `heat` (0..1) makes it emissive |
| Wheel models | `assets/processed/karts/{kart-wheel,riff-runner-wheel,hard-rock-kart-wheel-front,hard-rock-kart-wheel-rear}.glb` | the discs (see below) |
| Skid marks | `game/render/weather_marks.lua` | four wheels, black skids under locked wheels (dry) |
| Sound | `game/core/audio/tyres.lua`, `game/core/audio/session.lua`, `tools/audio_pipeline/skid.py`, `assets/audio/processed/kart/tyres/*.wav` | squeal loop, lock chirp, disc sizzle |
| Art review | `game/main/review.lua` | `racing.review_input` scripts the pedals of the player kart (dev only) |

**New surface code .375 (brake disc)** joins the contract (0 emissive, .25 hair, .375 brake disc, .5 metal, .625 skin, .75 satin, 1 matte):
it is lit like metal and glows with the wheel's `heat`; `tools/validation/art_quality.py` and `tests/test_anime_assets.py` accept it.

**Discs in the wheel models.** The Hard Rock wheels already had a steel disc between the spokes, now tagged .375 (Blender masters: the work file and
`hard-rock-kart.blend`, objects `K2W_front` / `K2W_rear`). `kart-wheel` (Ironclad, Static Spark, Groove Machine, Road Howler) and `riff-runner-wheel` got a new slotted
disc on each side (two `VIS_rotor` objects, 8 slots, 224 triangles each; kart wheel 1,072 to 1,520 triangles, Riff Runner wheel 4,624 to 5,072). Both
masters were updated. `pulsefire-wheel` (not used by any registered kart) is unchanged.

Tuning (all in `tyres.lua`): `BRAKE_LOCK`, `LOCK_SPEED`/`RELEASE_SPEED`, `HEAT_GAIN`, `REAR_SHARE`, `HAND_HEAT`, `COOL_REST`/`COOL_AIR`, `GLOW_FROM`.

## Reviewing it

```
./tools/defold build
PATH=$PWD/build/scratch/bin:$PATH ./tools/defold ...   # or any capture with:
  racing.review_node=156 racing.review_speed=24 racing.autoplay=0 \
  racing.review_input="throttle:0-60,brake:0.6-1.6,brake:2.6-3.6,brake:4.6-5.6"
```

`racing.review_input` is a list of `name:from-to` windows in race seconds (`throttle`, `brake`, `drift`, `left`, `right`); node 156 of Iron Chorus starts a 210 m straight.
Evidence of the first pass: `build/evidence/art-benchmark/tyres2` (smoke), `tyres3` (discs after three stops), `tyres7` (chase view while braking),
`tyres9` (AI drifting through a hairpin), `tyres10` (Riff Runner and Ironclad discs).

## Tests

`tests/racers_tyres.lua` (lock, release hysteresis, the hold of short pulses and the slow spin-up, hand brake, heat, glow threshold, cooling, wet, grass, air, reverse, dryness),
`tests/racers_view.lua` (wheels stand still while locked, glow written per axle and cleared, the session gets the tyre state, a wet road locks nothing),
`tests/weather_gpu.lua` (the marks: four wheels, skids at the real wheel positions, rear pair for a hand brake, none for a barely locked wheel, none on a wet road),
`tests/audio_tyres.lua` (squeal, chirp once per lock, sizzle, fade out, the field only within earshot and only the nearest two, countdown and finish, co-op),
`tests/test_tyre_sounds.py` (recipes, manifest and registry agree, rendering is deterministic and equals the shipped files, loops without a seam, spectrum),
`tests/test_weather_assets.py` (the smoke model, material, predicate and collection components). Engine evidence: `build/evidence/art-benchmark/skid1` (skids and smoke after a hard stop),
`ai1`, `ai2` (the AI kart braking into the corner at node 129: smoke, then skids), `audio2` (the debug line shows `tyre_loops=2` while the scripted kart brakes).

## Take-off and touch-down puffs (Sprint 3, AP-10)

The same smoke field also throws a short puff from all four wheels when a kart leaves a ramp (a small kick) and when it touches down (strength from the vertical impact speed). They have their own
envelopes in the tyre state (`puff_front`, `puff_rear`, `puff_dust`): the tyre squeal reads `smoke_front` / `smoke_rear` and must not hear a landing. The puff is smoke on a hard surface, dust on the
ground beside the road, nothing on a metal route (its contact is the sparks) and nothing on a wet or snowy road (its contact is the spray). In the air the puff is cut at once after a 0.2 s hold:
a flying kart has no trail. Details, data and evidence: `docs/engineering/vfx-sprint-3/03-driving-effects.md` (Sprung, Flug und Landung).

## Open

- Whether the three sounds sound right (see Sound: not judged by ear).
- Scene profiling with 12 karts all locking at once has not been measured; the smoke field costs nothing while no kart brakes (the pass is skipped), the marks cost a few microseconds per frame.
- The skid ribbons repeat the shader's tread pattern at a fixed scale (they look like short dashes at high speed); a long, plain skid would need its own pattern.
