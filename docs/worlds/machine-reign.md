# Machine Reign (Industrial Metal, 120 BPM)

Registry id `machine_reign` · world `metal` · 3 laps · 12-slot grid · spec `tools/asset_import/tracks/machine_reign.py`.
Counter-clockwise lap of about 1102 m, 206 nodes, up to 2.6 m of height (mezzanine at the Press Floor). Sodium/teal
foundry lighting, smog sky.

## Layout

Line Zero (FAST) → Hydraulic Row (rhythm hazards) → Assembly Bend (TECHNICAL right angles, brake boards) → Conveyor Cut
(ROUTE) → Fan Hall (FLOW, boost plates) → Press Floor (SPECTACLE: mezzanine climb and crane jump) → Robot Alley
(TECHNICAL S-turns) → Smelter Sweep (drift) → Final Cycle (gate sprint).

## Signature: MACHINE RHYTHM

Twelve machines of three kinds share one beat grid at 120 BPM (a beat is 0.5 s): `piston` (the Iron Chorus hardware),
`gate` (period 4 s = 8 beats) and `press` (period 2 s = 4 beats, visual axis y, `solid` threshold 0.9). Every offset is a
whole number of beats, so a lap of the row can be learned and hummed. They are never mandatory: reach and phase leave
at least 4.4 m free at all times, and AI/collision/visuals read the same pure clock function. Fan rotors and gear wheels turn BPM-synchronised
(`bpm_sync`), robot arms sweep, steam plumes scroll over the stacks; all of it is visual only.

## Shortcut: CONVEYOR CUT

A 6.2 m corridor with a 4.6 m belt (`conveyors[]`, push 14 m/s, along-belt, not boost-capped) along the middle of its
chord. Straight entries ride the belt out; a ragged entry touches the corridor walls and `wall_penalty` (speed x0.45 on a hit of
7.5 m/s or more) makes it a net loss. Reward `conveyor`, label CONVEYOR CUT, `ai_trait` `shortcut_usage`.

## Art and audio

New Blender assets: `press-head`, `press-frame`, `machine-arch`, `robot-arm`, `gear-wheel`, `steam-vent-stack`,
`factory-smokestack`, machine barriers. Reused: pistons, fans, pipes, furnace gantry, smoke plumes, speaker towers.
Ambience: factory hum, machinery loops, steam vents on beat accents (`machine_reign.json`).
