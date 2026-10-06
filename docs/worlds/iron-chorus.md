# Iron Chorus / Metal Circuit

A 1.25 km heavy-metal festival circuit, three laps per race: ten named sections, two
shortcuts, a twin-ramp jump, timed pistons, pulsing boost lanes, a main-stage spectacle and
a drift-friendly arena. One player races four opponents through sixteen ordered checkpoints.
The lap geometry is authored in `tools/asset_import/layout.py`; `track.json` is its checked-in
output (never hand-edit generated arrays, see "Authoring" below).

## Lap structure

The lap alternates FAST → TECHNICAL → JUMP → TECHNICAL → ROUTE CHOICE → SPECTACLE →
FLOWING DRIFT → SPEED → SECRET SHORTCUT → FINAL SPRINT. Section names appear briefly in the
HUD when the player enters them.

| # | Section | Node range | Length | Road | Character |
| --- | --- | --- | ---: | --- | --- |
| 0 | START GRID | 225-227 | 22 m | 13 m | Pit apron behind the line, finish arch, case stacks |
| 1 | WALL OF SOUND | 1-16 | 76 m | 13 m | Fast opening sweep, the unchanged Wall of Sound, first drift corner |
| 2 | FURNACE RUN | 17-32 | 82 m | 10 m | Medium-speed S-bends, furnace banks, pipes, two timed pistons |
| 3 | BLAST FURNACE JUMP | 33-47 | 86 m | 20 m | Gantry, normal and risk ramps, long wide landing |
| 4 | BACKSTAGE CHICANE | 48-68 | 97 m | 9 m | Right-hander into four alternating bends, cases, trusses, speakers |
| 5 | SOLO ROUTE | 69-93 | 124 m | 13 m | Wide detour; elevated Solo bridge cuts across the inside |
| 6 | MAIN STAGE | 94-132 | 250 m | 14 m | West-edge run under the truss portal beside the stage, screens and crowd |
| 7 | MOSH PIT SPIRAL | 133-154 | 107 m | 16 m | Left U-turn, tightening radius, crowd arena inside, spotlights |
| 8 | AMP TUNNEL | 155-172 | 137 m | 12 m | Speaker tunnel, boost pads, alternating pulse lanes |
| 9 | MAINTENANCE SHORTCUT | 173-209 | 182 m | 13 m | Right-hand hairpin; detour around a service block with a hidden corridor |
| 10 | FINAL RIFF | 210-224 | 85 m | 15 m | Lit drift sweeper, final arch, sprint to the line |

Chunk, collision and prop counts are in "Performance" below.

## Gameplay features

### Blast Furnace Jump
Two ramps share the 20 m approach. **Normal**: 11 m wide, 2.3 m high, impulse 7.5, wide flat
landing. **Risk**: 5.2 m wide on the inside of the following right-hander, 3.6 m high, impulse
10 (about 36 m of flight at full speed). A landing inside the cyan strip pays a *perfect landing*
bonus (14 Groove and a 9 m/s, 1 s boost) and puts the kart on the inside line into the chicane
section; missing the strip, or the ramp, only loses the bonus. Nothing is fatal. A launch must
come from a ramp end zone, so falls and ground hops never pay.

### Solo Route (`shortcuts[1]`, `solo_bridge`)
Gate, elevated ramp, narrow bridge (4.8 m, up to 2.3 m high), S-kink corner, boost exit
(8 m/s, 0.8 s), merge. The main detour is 123 m, the deck chord 88 m. Skill bots save about
1.5-2 s; a sloppy attempt falls off the deck or misses a gate, fails the route and loses
2-5 s against the main route. Reward: 22 Groove once per lap.

### Maintenance Shortcut (`maintenance_corridor`)
A discovered, ground-level 6 m corridor through a service block (door frames at both mouths,
hazard-striped kerbs, solid visible side walls, no invisible collision). 81 m against the
104 m detour, about 1 s for a clean run. Reward: 10 Groove once per lap.
Both routes lie between the same two mandatory gates; neither can skip a checkpoint (the
validator rejects any route spanning a gate). They never grant checkpoint credit.

### Timed gimmicks (`game/core/track/gimmicks.lua`)
- **Furnace pistons**: two rams on opposite sides of the Furnace Run, 4 s cycle: idle 1.0 s,
  telegraph 0.9 s (lamps lit, slow creep out of the housing), 0.2 s strike, 1.5 s hold, 0.4 s
  retract. A ram reaches 7.5 m from the barrier, always leaving 6.25 m of free road. Contact is
  a soft push (at most 0.35 m per step); it is a solid obstacle, not a knockback. The cycle is a
  pure function of the race clock, so it is learnable, restart-safe and identical for visuals,
  AI and collision.
- **Pulse lanes** in the Amp Tunnel: left/right boost lanes alternate every two beats (4-beat
  period at 148 BPM). An active lane boosts once per entry (10 m/s, 0.9 s); a missed or inactive
  lane costs nothing. The lane lamps use the same beat function.

### Music-driven environment
Section energy drives the existing `concert` shader constant for every chunk: the Main Stage LED
wall and rig light up on chorus, magenta cells and Solo gates take the dedicated solo channel,
and Amplify drives a strong temporary response. Animated sweeps, crowds and lamps keep their
life.json configuration; nothing in the race depends on the beat.

## Groove

Maximum 100. Every source has a **per-lap budget** (it refreshes when the driver completes a
validated lap), so stopping and repeating a trigger cannot farm Groove.

| Event | Gain | Budget |
| --- | --- | --- |
| Reaching drift tiers 1 / 2 / 3 | 3 / 5 / 7 | drift: 30 per section per lap (tiers and releases share it) |
| Releasing drift boosts 1 / 2 / 3 | 4 / 7 / 10 | same budget |
| Landing a ramp jump (>= 0.45 s air) | 8 | once per ramp per lap; ground hops and falls never pay |
| Perfect landing in the cyan strip | 14 | once per zone per lap, plus a short boost |
| Solo Route / Maintenance Shortcut | 22 / 10 | once per route per lap |
| Boost chains | 3 / 5 / 8 | second, third, fourth *different* boost within 1.8 s; 16 per section per lap |

At 60 Groove, Q spends it on AMPLIFY (4.5 s), unchanged.

## Respawn

`track.respawns` lists a recovery point at every gate plus roughly every 40 m, and extra points
after the jump landing, mid-Solo, mid-corridor, mid-tunnel and at the stage front. Recovery
picks the latest point at or behind the kart *inside its current validated gate interval*, so a
long lap never sends a driver far backwards, a kart behind its gate resets to the gate, and
recovery never grants checkpoint credit.

## AI

`ai/driver.lua` is unchanged in structure and now reads `world.ai.personalities`, each a speed
factor or `{speed, drift, routes={route_id=chance}}`. Route choice is deterministic per driver,
route and lap; route following uses the authored per-point route speeds; a missed route falls
back to the main line. Optional tactical drifting uses the `drift` node flag on sweepers
(Wall of Sound, Mosh Pit, hairpin, final sweeper). Pistons are predicted from the race clock and
only dodged when they will be extended on arrival. Personalities: balanced (1.12, drifts,
Solo 25%), safe (1.0, rarely Solo), technical (1.08, drifts, Maintenance 80%), aggressive
(1.18, drifts, Solo 85%), steady (1.04).

## Timed laps

Measured with calibrated bots built from the same AI module (pure-Lua harness for iteration,
real Bullet in the engine lap probe). They are proxies for skill, not human playtests.
See `docs/verification.md` for the recorded numbers and evidence.

## Authoring

- `tools/asset_import/layout.py` (+ `layout_path.py`, `layout_features.py`,
  `layout_props.py`, `layout_scenery.py`, `layout_life.py`): section spec of straights/arcs ->
  racing line, gates, respawns, pads, ramps, landing zones, pistons, pulse lanes, both routes,
  chunks, props, ambient life and light pools. `./tools/assets layout` writes
  `track.json` and `life.json`; validation fails if they differ from the tool output.
  `python3 tools/asset_import/layout.py --plot out.svg` draws the annotated map.
- Wall of Sound entry and nodes 1-17 are preserved verbatim from `layout_legacy.json`.
- Lap length and shape are tuned by section lengths/radii/speeds in `layout.py`; closure is
  solved by two free straights (west edge and final run).
- Modules are authored in Blender (`tools/blender/metal_kit_circuit_{a,b,c}.py`); see
  `assets/blender/metal/README.md`. Scenery is placed from node-relative rules with clearance
  checks (`layout_props.Placer`), never from hand coordinates.

## Performance

The circuit is split into frustum-culled visual chunks (`track.chunks`: contiguous node ranges,
ground, four far-field quadrants) sharing one vertex-colour Surface material. Straight
collision boxes are merged (<= 30 m); curves keep one box per node. `game.project` caps were
raised to 1536 collision objects / 2048 instances / 192 models for this circuit. No dynamic
lights, no decorative physics, no additional materials.

## Controls, handling, camera, Amplify

Unchanged. See `docs/gameplay.md` and `game/core/kart/tuning.lua`.
