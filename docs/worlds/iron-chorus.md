# Iron Chorus / Metal Circuit

A 1.96 km heavy-metal festival circuit, with 3–7 laps and 5–12 racers selected by difficulty, laid out as a ring around one central landmark: the
**Main Stage** at the end of the start straight. Racers compete over 370 racing-line nodes and 17 ordered
checkpoints through seven named sections that all circle the stage, so the LED wall, the horned skull and the flame towers
stay in view from almost everywhere. The look is *Premium Stylized Low-Poly Anime Racing* in bright daylight: red, orange
and anthracite with electric blue and violet accents, a bright sky, large readable shapes and a road that always separates
from its background.

The lap geometry is authored in `tools/asset_import/tracks/iron_chorus.py` (layout, gates, pads, ramps, hazards, shortcuts)
and `tools/asset_import/tracks/iron_chorus_dress.py` (scenery and ambient life). `track.json` / `life.json` are their
checked-in output; never hand-edit generated arrays (see "Authoring").

> **FINAL / FROZEN BENCHMARK TRACK (V5, 2026-10-08).** Iron Chorus is the quality bar for the other four tracks. The layout, sections, Main
> Stage, amp canyon, forge, backstage, elevations, crowd and art direction are final. Change it only for a real bug, collision fault, AI or
> gameplay problem, regression, balance or performance problem or technical incompatibility, never for another look pass. After such a fix
> run `./tools/validate`, `./tools/defold smoke` and `lap-probe`; a layout change also raises `record_layout` (see below). What the other
> tracks should take from it is in "Benchmark for the other tracks".

## Competitive AI calibration update (2026-10-09)

The historical V4/V5 measurements below predate the shared boost correction.
All karts now respect the existing 38 m/s boost ceiling, and braking suppresses
boost acceleration. The old expert proxy benefited from overspeed acceleration;
its current analytic flying lap is 68.2 s (band 65–72 s), versus novice 85.7 s and
normal 78.1 s. Clean Amp/Backstage savings remain 1.90/2.23 s. Production Legendary
uses the new layered AI rather than the legacy proxy. Its clean/crowded pace,
seven-lap fields and real-Bullet evidence are recorded in
[competitive-ai-worklog.md](../competitive-ai-worklog.md). These bots do not replace
Daniel's personal Legendary balancing review. Earlier tables remain historical.

## Lap structure

The lap runs FAST ARENA -> RHYTHMIC CANYON -> ELEVATION AND VIEW -> TELEGRAPHED MACHINES -> ROUTE CHOICE -> SPECTACLE JUMP ->
FINAL SPRINT. Section names appear briefly in the HUD when the player enters them.

| # | Section | Nodes | Length | Peak height | Character |
| --- | --- | --- | ---: | ---: | --- |
| 1 | FESTIVAL ARENA | 1-49 | 273 m | 0 m | 160 m start straight between tall packed stands, banners, light masts and flame towers, straight at the Main Stage, then a wide left sweep (R44) in front of its LED wall; fan pit, boost pad |
| 2 | AMP CANYON | 50-111 | 309 m | 0 m | West bank: amp hairpin (R28), a big rhythmic S (R34, drift) between walls of giant amplifiers, **Amp Cut** corridor through the S, alternating pulse lanes; the canyon exit runs north **under** the guitar deck |
| 3 | GUITAR BRIDGE | 112-230 | 639 m | 13 m | NW corner: 40 m run-up, then the **loading spiral** (R30, 280 degrees, +9 m) winds around the guitar body and crosses **over** the canyon exit; flat body (40 m), 100 m neck that rises 2.5 m (strings and frets on the road), flat headstock with fire pads, a long high run east, then a curving descent on piers |
| 4 | STEELWORKS | 231-267 | 198 m | 0 m | East edge: two presses, the slag belt, a forge twist, a gauntlet of three presses; industrial walls, furnaces, crane, lava |
| 5 | BACKSTAGE | 268-306 | 185 m | 0 m | A loop around the crew compound (containers, flight cases, banners); **Backstage Cut** corridor with a crate slalom through the backstage hall |
| 6 | SPEAKER JUMP | 307-348 | 235 m | 4 m | South edge: corner, climb to a plateau, jump arch, two ramps between speaker monoliths with fire jets, long landing deck between stands |
| 7 | MAIN STAGE FINALE | 349-364 | 80 m | 0 m | The closing sweep (R50) back onto the start straight, stands on both sides |
| 0 | START GRID | 365-370 | 36 m | 0 m | Grid in front of the stands, the Main Stage ahead |

The lap closes at ground level (finish at y = 0, steepest grade 11.5 %). Exactly one place has overlapping roads in plan view: the
Guitar Bridge overpass (see below), declared in `track.crossings`; everywhere else the validator rejects overlaps. The road is 16-18 m
wide with 4 m shoulders and walls; the corridors are 6.0-6.4 m. The ring spans about 490 x 520 m. The placed landmarks, animated life entries, respawns and chunks are generated from the spec
(`python3 tools/asset_import/layout.py` prints the counts).

## Gameplay features

### Guitar Bridge overpass
The canyon exit (ground, node 100-128) runs north; the loading spiral comes back over it (node 139-168) with at least 8 m of free
height, so the driver sees the road below and later drives under the deck they raced over. This is the only crossing and the only
place where the runtime has to tell two levels apart:

- `track.crossings` (generated by `tracklayout.find_crossings`, never hand-edited) lists the `upper` and `lower` node ranges and
  the clearance; flat overlaps and clearances under 7 m (plus the 0.6 m deck slab) fail layout generation and `./tools/validate`.
- `query.nearest(track, x, z, y)` ranks segments of those ranges by plan distance plus a penalty for the height gap, so a kart is
  always matched to the deck it is on. Progress, ranking, recovery, scoring and AI pass the kart height; `query.crossed` rejects a
  gate crossing made on the other level. Without `y` (and on every other track) behaviour is unchanged.
- No gate or respawn sits inside the overlap, recovery places the kart on the level of its last gate, and a kart that falls
  onto the canyon exit simply drives the spiral again (no checkpoint credit is ever granted by changing level).

### Speaker Jump
Two ramps share one flat approach at node 304. **Normal**: 9.5 m wide on the left, 2.6 m high, impulse 8, landing strip
26-50 m after the lip. **Risk**: 5 m wide on the right, 4.0 m high, impulse 10.8, landing strip 38-58 m after the lip. A
landing inside the strip pays a *perfect landing* (14 Groove and a 9 m/s, 1 s boost) on the risk ramp; the normal ramp is a
clean landing without bonus. The landing deck lies on the +4 m plateau and the flight is framed by the speaker monoliths, the
jump arch, fire jets and the stands. Nothing is fatal; a missed strip only loses the bonus.

### Shortcuts
Both are ground-level walled corridors between the same two mandatory gates, never spanning a checkpoint (the validator
rejects that). Signboards stand before the forks, the corridors are narrower and harder than the main line, and a hard wall
hit costs speed (`wall_penalty`), so a sloppy run is slower than the main road.

| Route | Nodes | Width | Main line | Corridor | Exit boost | Reward |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| `amp_cut` AMP CUT (small risk/reward line) | 71 -> 106 | 6.4 m | 166 m | 128 m | 5 m/s, 0.5 s | 8 Groove per lap |
| `backstage_cut` BACKSTAGE CUT (the real shortcut) | 239 -> 274 | 6.0 m | 163 m | 105 m | 6 m/s, 0.6 s | 16 Groove per lap |

**The Backstage Cut has real obstacles**: four stage crates (`stage-crate`, 3.4 x 2.4 m, 2.0 m across, with collision boxes)
hug alternating walls of the 6 m corridor and force a slalom. Each leaves a free lane of 4 m; the route line weaves +-0.6 m
around them, so a clean bot drives it without touching a crate while a sloppy line hits one, fails the route and loses time
(`tests/test_validation.py` pins the geometry, `tests/lap_budget.lua` and the engine lap probe the behaviour). The Backstage Cut
is the harder, bigger shortcut (narrower than the road, bigger exit boost); AI uses the `drift_skill` (Amp Cut) and
`shortcut_usage` (Backstage Cut) traits.

### Timed machines (`game/core/track/gimmicks.lua`)
- **Presses** (five, kind `press`): 3.24 s cycle (exactly eight beats at 148 BPM), 0.9 s telegraph with lit lamps and a slow
  creep, 0.18 s strike, 0.55 s hold, 0.45 s retract. A press reaches 6.5 m from the wall and always leaves at least 4.4 m of
  free road. Contact is a soft push (<= 0.35 m per step), not a knockback. The cycle is a pure function of the race clock, so
  it is learnable, restart-safe and identical for visuals, AI and collision. Respawns never sit inside or right before a
  press footprint (`respawn_avoid`).
- **Slag belt**: 26 m conveyor on the left of the twist (push 7 m/s), the free lane stays open.
- **Pulse lanes** after the Amp Canyon S: left/right boost lanes alternate on the beat (10 m/s, 0.9 s boost per entry); a
  missed lane costs nothing.
- **Fire fret pads** (2) on the flat headstock crest and **boost pads** at arena, canyon, forge exit, backstage and finale.

### Music-driven environment
Section energy drives the existing `concert` shader constant for every chunk. Emissive lamps, the LED lettering and the
flames avoid the shader's amber accent colour so they stay bright in daylight. Nothing in the race depends on the beat.

## Groove

Maximum 100. Every source has a **per-lap budget** (it refreshes when the driver completes a validated lap), so stopping and
repeating a trigger cannot farm Groove.

| Event | Gain | Budget |
| --- | --- | --- |
| Reaching drift tiers 1 / 2 / 3 | 3 / 5 / 7 | drift: 30 per section per lap (tiers and releases share it) |
| Releasing drift boosts 1 / 2 / 3 | 4 / 7 / 10 | same budget |
| Landing a ramp jump (>= 0.45 s air) | 8 | once per ramp per lap |
| Perfect landing in the strip | 14 | once per zone per lap, plus a short boost |
| Amp Cut / Backstage Cut | 8 / 16 | once per route per lap |
| Boost chains | 3 / 5 / 8 | second, third, fourth *different* boost within 1.8 s; 16 per section per lap |

At 60 Groove, Q spends it on AMPLIFY (4.5 s), unchanged.

## Respawn

`track.respawns` lists a recovery point at every gate plus roughly every 40 m, with extras after the jump landing, in the
corridors, before the press rows and on the guitar deck. Recovery picks the latest point at or behind the kart *inside its
current validated gate interval*, so a long lap never sends a driver far backwards, a kart behind its gate resets to the
gate, and recovery never grants checkpoint credit. A kart that falls off the guitar neck is placed back on the deck, not on
the ground below. Recovery points keep clear of the press footprints (`respawn_avoid`) and of walls and obstacles;
`tests/iron_chorus.lua` replays all of them.

### Keeping karts on the track

Three layers, outermost last:

1. **Closed geometry.** Both barrier lines are continuous colliders; the only gaps are the four shortcut openings. A corridor
   opening removes whole 5 m barrier segments, which used to leave a ~2 m pocket beside the corridor mouth. The Iron Chorus
   dressing (`seal_mouths`, using `tools/asset_import/track_mouths.py`) puts back every part of a removed segment that lies outside
   the corridor interior as `mouth_wall` barrier landmarks with a collision box, so each opening is exactly as wide as its
   corridor. They are ordinary landmarks, so the shared geometry generator and Blender builder (hashed into every track's build
   manifest) stay unchanged. `tests/test_containment.py` flood-fills the plan view from the start line (walls inflated by the kart
   radius) and fails if anything outside the road, shoulders and corridors is reachable, and it proves the seals are what closes it.
2. **Off-track watchdog** (`game/core/track/offtrack.lua`, `tests/offtrack.lua`). A grounded racer on the terrain for 3 s, or
   beyond the barrier line plus 3 m for 1 s, is put back by the normal recovery (latest respawn point inside its validated gate
   interval, no checkpoint credit) and a human driver sees BACK ON TRACK. It applies to humans and AI regardless of the assist
   settings; airborne time pauses the timers and time on the road drains them, so short excursions never add up. Corridor decks and
   the lower road under the overpass count as road.
3. **Existing fall recovery:** below -8 m, below the deck of an elevated road (guitar, spiral), and the stuck timer.

The camera snaps (`camera.snap_distance` 25 m in the Iron Chorus overlay) instead of gliding across the map on a recovery.

## AI

`ai/driver.lua` reads `world.ai.personalities`; Iron Chorus routes are `amp_cut` and `backstage_cut`. Personalities: balanced
(1.12, drifts, Backstage 25 %), safe (1.0, rarely Backstage), technical (1.08, drifts, Amp 80 %, Backstage 20 %), aggressive
(1.18, drifts, Backstage 85 %, Amp 30 %), steady (1.04). Route choice is deterministic per driver, route and lap; a missed
route falls back to the main line. Drift is used only on nodes with the `drift` flag (the sweeps, hairpin, S and descent).
Presses are predicted from the race clock and only dodged when extended on arrival. Lane and width allow several karts side by
side; no straight is longer than the 160 m start straight, the 100 m neck or the 255 m jump leg.

## Timed laps

Measured with calibrated bots built from the same AI module (pure-Lua harness for iteration, real Bullet in the engine lap
probe). They are proxies for skill, **not human playtests**; no human handling or comfort test was possible in the authoring
environment. See `docs/verification.md` for the recorded numbers and evidence.

Real-engine lap probe on **V4 (1955 m, overpass layout)**, `./tools/defold lap-probe` (Bullet ground, ramps, walls, crates, presses;
three laps each, the other karts parked), 2026-10-08. "Flying lap" is the mean of laps 2 and 3 (lap 1 includes the standing start).

| Profile (bot) | Flying lap | Laps | Target band | Notes |
| --- | ---: | --- | --- | --- |
| **Novice** (slow, no shortcuts, no drift) | 85.23 s | 86.27 / 85.27 / 85.20 | beginner 1:20-1:30 (human beginners are slower than this bot) | main line only; twice entered the Backstage mouth by accident and left it |
| **Normal** (no shortcuts, no drift) | 77.99 s | 79.02 / 77.98 / 78.00 | normal 1:10-1:20 | Riff 852 |
| **Amp Cut** only | 76.18 s | 77.25 / 76.13 / 76.23 | -1.81 s against Normal | 3/3 clean runs |
| **Backstage Cut** only | 75.70 s | 76.58 / 75.77 / 75.63 | -2.29 s against Normal | 3/3 clean runs through the crate slalom |
| **Sloppy Backstage Cut** (late steering, too fast) | 92.48 s | 87.93 / 97.67 / 87.30 | +14.5 s against Normal | drives full speed into the face of crate 2, the route fails every lap (0/4) and the bot, which never reverses, is reset by the stuck rule after 3 s (4 recoveries, 0 watchdog resets) |
| **Sloppy Amp Cut** | 79.51 s | 82.43 / 79.32 / 79.70 | +1.5 s against Normal | completes the corridor (3/3) but clips the walls (2 hits) |
| **Expert** (both shortcuts, drifts every flagged sweeper, Groove 100) | 63.75 s | 66.28 / 63.78 / 63.72 | very good 0:58-1:08 | 24 drifts, 15 boosts, 3 landings, Riff Score 31138; Amp Cut 3/3, Backstage Cut 2/3 clean |

V5 (2026-10-08) repeated the whole table on the final build: normal, novice, expert, Amp Cut and Backstage Cut reproduce V4 to the hundredth
(77.99 / 85.23 / 63.75 / 76.18 / 75.70 s flying lap, no recovery, no press hit); only the sloppy Backstage run varies between runs (91.7-95.5 s,
4-5 stuck-rule resets in front of crate 2, it never reverses).

No profile except the sloppy Backstage run needed a recovery, and none hit a press. The pure-Lua harness (`tests/lap_budget.lua`, kart
model on the same AI) agrees within 0.3 s: novice 85.2, normal 78.0, expert 63.7, safe AI 85.2, aggressive AI 71.6, Amp Cut -1.5 s,
Backstage Cut -2.2 s. The bands asserted are novice 78-92 s, normal 70-80 s, expert 57-67 s. The Backstage Cut is the shortcut with a
real payoff: 58 m shorter than the main line plus a boost, but only a clean line through the crates keeps it, and a head-on hit is
expensive for a bot that cannot steer out of it. A human steers 1.3 m into the free lane (or reverses); the crates are bright orange and
red, stand 14 m apart and leave a 4 m lane. The Amp Cut is the smaller, wider second risk/reward line. The V3 table (1836 m, normal 73.2 s,
expert 59.0 s, sloppy Backstage 75.5 s) is superseded by the V4 numbers above.

Calibration derived from the V4 runs (`game/content/foundation/tracks.json`): Sound Barrier (best lap below 70 s), Keep the
Groove 23300 Riff Score (75 % of the 31138 measured by the expert bot over three laps, rounded down to 100), pace target
76 s. These are bot measurements; **no human playtest was possible**, so human comfort, the learnability of the presses and
the crate slalom and the real beginner time remain to be confirmed by playtesting.

## Authoring

- `tools/asset_import/tracks/iron_chorus.py` (spec): sections of straights/arcs -> racing line, gates, respawns, pads,
  ramps, landing zones, presses, belt, pulse lanes and both shortcuts. The closure solver finds the run-up behind the stage,
  the steelworks straight and the closing angle. `tools/asset_import/tracks/iron_chorus_dress.py` places scenery and ambient
  life from node-relative rules with clearance checks, never from hand coordinates (only the stage, the Ferris wheel and the
  far-field rocks are anchored).
- `./tools/assets build --track iron_chorus` writes `track.json`/`life.json`, the generated Lua and the frustum-culled chunk
  GLBs; validation fails if checked-in output differs. `python3 tools/asset_import/layout.py --plot out.svg` draws the annotated
  map and prints the section report.
- Kit modules (57 new assets, listed in `assets/blender/metal/README.md`) were modelled interactively through the
  Blender MCP; masters live in `assets/blender/metal/*.blend`, runtime GLBs in `assets/processed/metal/`. All share the one
  `Surface` / COLOR_0 vertex-colour material contract (no textures, no extra materials). Remember the shader's alpha codes:
  emissive parts must not use the amber accent colour (r > .75, g > .28, b < .15) or the music breathing dims them.
- Lighting: `game/worlds/metal/iron_chorus_overlay.lua` (bright daylight key, violet shade, warm haze, practical light pools on
  the stage, presses, furnaces, jump arch and backstage hall); sky: `sky-iron-chorus` cubemap (`game/render/iron-day.cubemap`).

## Performance

Measured with the engine's own profiler (`--config=racing.profile_dump=1`, opt-in, prints four profiled frames and the process
memory) in the chase view at seven nodes, under Xvfb/llvmpipe (software GL). Frame time in software rendering is not
representative of a GPU, so the table lists structural counters rather than milliseconds.

| Node | Section | Draw calls | Vertices submitted |
| ---: | --- | ---: | ---: |
| 1 | Arena at the line (stands, stage ahead) | 48 | 0.69 M |
| 40 | Amp Canyon | 76 | 1.73 M |
| 110 | NW corner / run-up behind the stage | 70 | 1.22 M |
| 155 | Guitar neck | 78 | 1.50 M |
| 215 | Steelworks | 43 | 0.78 M |
| 296 | Speaker Jump ramp (maximum) | 111 | 2.87 M |
| 335 | Finale | 44 | 1.21 M |

- Visual: 13 frustum-culled node chunks (24-30 nodes each, largest about 190k triangles), the ground plane and four far-field
  quadrants, all in one vertex-colour `Surface` material. The whole lap is 1.06 M triangles; only the chunks in view are drawn.
  The stands dominate: the two detailed pairs nearest the line carry 17.6k-triangle fans, every other stand uses the lite
  variant (6.9k triangles, no arms). 92 animated life entries; 159 model components in use of the 256 allowed
  (`game.project`, was 192).
- Collision: 901 static boxes plus 5 karts = 906 live collision objects (budget 1400, engine cap 1536). The profiler counter
  `rmtp_CollisionObjectBullet3D` reads 906 per fixed step, so frames that catch up several steps show multiples of it; it is
  not a live count. Straight boxes are merged (<= 30 m), curves keep one box per node, corridor walls are plain boxes, the four
  crates are the only decorative-looking bodies and they are real obstacles.
- Memory: 610-670 MB process memory in the debug engine under software GL (Razorline: 455 MB with the same counters); Lua heap
  7-9 MB. No dynamic lights, no decorative physics, no additional materials. Measured CPU work (`Sim`/`Update`) stays at
  2.4-12 ms per frame under software rendering.
- Optimisation from measurement: the first dense version (all stands detailed) reached 1.35 M triangles and 3.5-3.8 M submitted
  vertices at several nodes and made the software-rendered probes noticeably slower; the lite stand variant cut the circuit to
  1.06 M triangles. Material changes: one `Surface` material for every chunk and kit asset, so there is no material switching
  beyond the sky and HUD.

## V5 final polish (2026-10-08)

Release polish on the V4 circuit: no layout, section, stage, kit or collision change (1015 static colliders, 17 gates, 45 respawns, 1955 m).
Found by reviewing chase-camera captures along the whole lap (fixed review nodes, not a human drive) and by measuring the generated data:

- **Chevron boards pointed away from the bend.** The rule picked the mirrored glyph for every board (the board on the outside of a left bend
  showed an arrow to the right). `chevron(side)` in `iron_chorus_dress.py` now picks the glyph that points into the bend (canyon 5, twist 2,
  finale 4 boards). The twist boards need a real bend now (more than 0.1 rad per node), which drops the one at the weak entry and the one at
  the S inflection of the forge, where a board stood on the inside of the bend.
- **Every flame has a visible emitter and the same layered flame.** The 12 baked static torch-tower flames (headstock, jump, finale) and the two
  ground jets at the ramp lips (a flame out of the floor) are now brazier towers (`fire_tower`) with the animated outer flame and its lighter
  core; the core is 1.35x the outer scale so it reads as an inner flame. The flame towers at the lips stand beside the flight path.
- **Nothing floats.** Four jump monoliths and four landing stands were lifted to deck height although they stand on the terrain (up to 4 m above
  the ground); they now stand on the terrain (`ground=True`). The plateau of the Speaker Jump (65 m of deck 4 m high, plus its climb and
  descent) had nothing under it: five `bridge-pier` supports, the asset of the guitar piers, now carry it.
- **Less copy-paste.** Bridge, finale, backstage, jump and north-east speaker towers vary 0.9-1.2x in size and +-0.1 rad in heading from their
  own generator (`var`), so no other rule's random draws moved. The start straight keeps its formal symmetry.
- **Light.** The blue practical light at the finale sweep (intensity 2.0) washed the road out to near white; it is 1.25 now. The unused torch-tower
  light rule is removed from the overlay.
- **Personal bests.** A save from before V2 shows `BEST 0:39.80` on a 78 s lap, and `NEW BEST` and the `personal_best` bonus could never trigger.
  Times are now tied to a track layout revision (`record_layout` 4 in `foundation/tracks.json`; see progression.md): old times are parked, the
  first race sets new ones, scores, ratings and finishing places are kept.
- **A bump on a gate line cost a whole lap.** The 8-kart field of `foundation-smoke` found it: one kart, rear-ended by a faster one exactly on the
  Speaker Jump gate (node 339), was pushed 0.18 m over the gate plane by `separate_karts` between two steps. `race_manager.progress` only looked
  at the segment of one step, never saw the crossing, and the kart had to drive a full extra lap (+72 s, no recovery). The segment of a step now
  starts where the previous one ended (`kart.end_x/z`), so a contact push is bridged; moves over 1.5 m (placement) never are, and
  `controller.reset` (every respawn) clears the mark, so a recovery still earns no credit. `tests/iron_chorus.lua` pins all 17 gates: push credited,
  6 m teleport not, respawn not (the test fails on the old runtime). This is core race code and applies to every track.
- **Validation.** The presentation validator's default model limit was still 192 (game.project says 256, and validate.py passes the real value);
  the circuit uses 229 of 256 model components (111 animated entries + 20 chunks + the 98 reserved for karts, feedback and presentation).

Measured and deliberately left alone: the crowd (every fan a person, two stand variants alternating, no flat colour blocks), the stands, the Main
Stage, the amp canyon, the forge, the backstage compound, the jump arch and ramps, the overpass, all collision, the routes and the AI.

**Boost speed (global, not changed).** `maximum_boost_speed = 38` in `kart/tuning.lua` does not hold while a boost is active (the boost
adds 1.5x acceleration, the clamp brakes less than that): the pure-Lua kart model, which runs the same controller, peaks at 43 m/s on an
arena pad, 49 on a fret pad, 53 with a tier-3 drift boost and about 78 m/s while Amplify runs. An Amplify run through the Speaker Jump lands
15-21 nodes (90-120 m) past the lip, at the foot of the descent or on the start of the finale sweep, at 57-74 m/s (the test does not steer after
the landing, so it ends against the sweep wall). Pad, drift and landing boosts land on the plateau or the descent. That is a handling decision for
every track, so it belongs to the owner of `controller.lua`, not to this freeze.

## Benchmark for the other tracks

What a finished track should reach, measured on this circuit:

- **Crowd.** Stands, not colour blocks: terraces with benches, aisle, rails, side cheeks, advertising board, roof truss, floodlights and hanging
  speakers; every fan a person (head with hair or cap, torso, arms, legs, nine poses). Near field 33k-triangle stands, far field 12k lite
  stands, two variants alternating; the pit crowd moves subtly on the beat (`oscillate`, amplitude 0.09 m). Never a flat block.
- **Landmark size.** A hero landmark per section that reads from 150 m or more (Main Stage 127 x 84 x 52 m model placed at 1.3x, in view from most of the
  lap; guitar 54 x 182 m; jump arch; forge gantry with its sign). Prefer one large readable element to ten small ones.
- **Detail and density.** Kit modules from under 0.5k to about 33k triangles in one `Surface` vertex-colour material, no textures. Whole circuit 1.39 M triangles in
  15 frustum-culled node chunks (largest 294k) plus the ground and four far-field quadrants, 408 landmarks and 111 animated entries, 180 model components in use of 256, 1015 static colliders of a
  1400 budget, no dynamic lights, no decorative physics. Fill only where a stretch of road has nothing within 45 m (checked per node); none is empty.
- **Vertical.** 13 m peak, one overpass with 8 m clearance, every raised deck on piers, towers on the terrain. A raised road needs supports.
- **Lighting.** Warm key, violet shade, warm haze; practical light pools are shader-only accents ranked by importance. Warm pools may be strong
  (up to about 2.8); a blue accent of 2.0 whitened the road, 1.25 keeps the markings readable. Emissive parts avoid the shader's amber code.
- **VFX.** A flame always stands on a visible emitter (tower burner, stage burner, nozzle): opaque outer tongues with a flicker, a lighter core
  that swirls on its own clock, unlit. No particles and no transparency, so there is no overdraw.
- **Signs.** Chevrons only on the outside of a real bend, pointing into it; shortcut boards before the fork; no sign on a straight.
- **Gameplay.** 1.9-2.0 km, 1:10-1:20 for a normal driver (78 s measured), 1:25 for a beginner, about 1:04 for an expert with both shortcuts; a
  shortcut worth about 2 s whose sloppy line costs 14 s; one jump with a wide safe ramp and a narrow rewarded one; every kart that leaves the road
  is put back by the watchdog without checkpoint credit.
- **Method.** Generator rules with clearance checks, never hand coordinates; re-run `layout.py` and the full asset build after every change; judge
  the chase camera, not the editor viewport; measure before reducing anything.

## Controls, handling, camera, Amplify

Unchanged. See `docs/gameplay.md` and `game/core/kart/tuning.lua`.
