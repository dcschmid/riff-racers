# Cathedral of Ash (Doom Metal, 74 BPM)

Registry id `cathedral_of_ash` · world `metal` · 3 laps · 12-slot grid · spec `tools/asset_import/tracks/cathedral_of_ash.py`.
Counter-clockwise lap of about 1324 m, 244 nodes, 13.2 m of height at the Bell Tower climb. Ember-lit nave: warm key from
below the vault, ash-violet shadows, brazier light pools.

## Layout

Nave Approach (FLOW, long climb) → Ash Procession (broad drift arcs) → Doom Gates (hall) → Furnace Altar (SPECTACLE:
twin ramps over the pit) → Crypt Drop (ROUTE) → Bell Tower Climb (ascent) → Chain Hall (chicanes) → Organ Sweep (long
descending sweeper back to height 0) → Requiem Straight (rose window, `requiem_boost` pad).

## Signature: DOOM GATES

Two pairs of `doom` leaves (period 14 s, telegraph 4 s with a slow creep, strike 3.0 s, extended 2.5 s, retract 3.0 s).
The leaves reach 11 m from the wall (7.25 m onto the 20 m road), so a centre gap of 5.5 m stays open even when both are out; the AI centres
in the gap (`hazard_lane` rule for two blocked sides). Visuals are 14 m tall pylons and iron leaves readable from far
away; lamps and the long creep telegraph the strike.

## Shortcut: CRYPT DROP

A `drop` route: a ledge ramp on the last flat plateau segment launches over the chapel bump (a four-turn, 6 m descent with
shoulders removed so the void is real) onto the same-direction lower road. A clean landing earns the route boost and about
2 s (engine: 51.68 s against 53.85 s); missing it lands on terrain below (recovery, lost time), never an instant failure; the sloppy engine bot missed it three times. The main line is the descending
bump. Respawn extras `altar_landing` and `crypt_low` keep recovery sane on the lower road.

## Art and audio

New Blender assets: `doom-gate-leaf`, `doom-gate-bay`, `cathedral-column`, `cathedral-rib-arch`, `rose-window`,
`crypt-ledge`, `chain-gantry`, `fire-brazier`, ash barriers. Reused: pipe modules, furnace modules/gantry, track lights.
Ambience: cavern drone, chains, fire crackle, distant crowd (`cathedral_of_ash.json`).
