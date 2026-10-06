# Razorline Riot (Thrash Metal, 176 BPM)

Registry id `razorline_riot` · world `metal` · 3 laps · 12-slot grid · spec `tools/asset_import/tracks/razorline_riot.py`.
Clockwise rounded-rectangle lap of about 1119 m, 205 nodes, up to 3 m of height (one crest at the Stage Dive).
Red/white strobe dusk: maroon shadows, magenta key, black-and-red banners.

## Layout (rhythm FAST → TECHNICAL → GIMMICK → TECHNICAL → ROUTE → SPECTACLE → FLOW → TECHNICAL → FAST)

| Zone | Role | Notes |
| --- | --- | --- |
| Blade Line | FAST | start straight under the razor-blade arch, a visual flick, `blade_boost` pad |
| Brake Zone | TECHNICAL | speed targets fall over 40 m into a 100° hairpin; three brake boards (3/2/1 slashes) |
| Breakneck Row | FAST + gimmick | three gate rows, 34 m apart |
| Saw Chicane | TECHNICAL | four rapid direction changes between pit walls |
| Pit Dive | ROUTE | service corridor through the pit block (see below) |
| Stage Dive | SPECTACLE | climb to a 3 m plateau, twin ramps (wide normal, narrow risk), long landing |
| Slash Drift | FLOW | long fast arc (r 46) |
| Mosh Wall | TECHNICAL | left/right hairpins on the speaker wall, a second pair of gate rows on the connector |
| Final Thrash | FAST | closing corner, small chicane, grid straight |

## Signature: BREAKNECK GATES

Ten `gate` hazards (`kind = "gate"`): period 4.0 s, 1.2 s telegraph (lamp + creep), 0.35 s strike, 1.1 s extended,
0.5 s retract. A row has one gate per side half a period apart, so exactly one half of the road is open and the open
side flips each half-period; a gate's reach is measured from the wall (3.75 m beyond the road edge), so a 12 m gate crosses 8.25 m of the 16 m road, and the
validator checks that opposite gates never leave less than 4.4 m free. Rows 1 and 2 are
phased for a driver holding speed on the same side; row 3 flips it, so reading the telegraph beats luck. Visuals
(gate housing, sliding leaf, lamp 7 m before each row, gate-gantry over each row) are driven by the same pure function
of the race clock as the collision and the AI free-lane rule.

## Shortcut: PIT DIVE

A 6.2 m ground corridor (`kind = "corridor"`) through the inside of the pit complex with both walls kept. A wall contact
of 7.5 m/s or more applies `wall_penalty` (speed ×0.45, 1.0 s cooldown) and the route stops counting as clean.
A clean pass saves about 1-2 s on the normal bot (engine best lap 45.88 s against 47.8 s); the Groove/route reward is granted once per lap. Entry is detected
over `entry_width` 9 m at `entry_u` 0.8; the main-barrier openings are generated segment-accurately from the corridor
polyline. Respawn point `dive_mid` lies inside the corridor.

## AI

Route chances come from the track's `ai_trait` (`shortcut_usage`). Hazard dodging uses the shared `hazard_lane`
(free-lane/centre rule), no Razorline-specific code. Normal-bot flying lap 44.5–50.5 s (band in
`foundation/tracks.json`); the engine measurement is listed in `metal-world-1.md`.

## Art and audio

New Blender assets: `razor-blade-arch`, `razor-banner`. Shared: `gate-housing`, `gate-leaf`, `gate-lamp`, `gate-gantry`,
`brake-board-a/b/c`, `razor-barrier-a/b`. Reused: speaker towers, case stacks, spotlights, maintenance block/door, crowd
rows, skyline compounds and distant rigs. Ambience profile `game/content/audio/worlds/razorline_riot.json`: stage crowd,
spark accents, machinery at the gate bays, a `pit_dive` tunnel rumble.
