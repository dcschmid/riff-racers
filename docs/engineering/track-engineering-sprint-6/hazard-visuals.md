# Hazard visuals: what exists, what is missing, the state pattern (A07)

Measured on `c2f08649` (2026-12-09). Subordinate to [art-standard.md](art-standard.md) and [hazard contract](../../validation.md) (`tests/hazard_contract.lua`).
Gameplay (timing, footprints, grip) stays in `game/core/track/gimmicks.lua`, `zones.lua` and the track packages `T09` to `T12`; this file is only about what a hazard looks like.

## The state pattern that already exists

A hazard is a `track.json` `timed_hazards` entry. Its look is `life.json` entries with `environment_animation {type: "timed", hazard: <id>, ...}`, driven by `game/core/environment/life.lua` from the same race clock as the gameplay.
No new visual API is needed for any state:

| State (gimmicks.stage) | What a life entry can show | Option |
|---|---|---|
| idle (cooldown) | hardware dark, a footprint or base stays visible | static entry (no animation) |
| telegraph (warning) | lamp on, creeping, a growing patch, shaking | `lamp`, `axis` + creep, `shadow`, `fall` |
| strike / extended (active) | full extent, full glow | same options at their end value |
| retract | shrinks, sinks, crumbles | same options, reversed |

Visual warnings never depend on audio and are not thinned out by the quality tier (`life.lua`, hazard parts).

## Distinct hazard looks per track today

Counted by hardware: one look = one set of modules (the two presses of one row are one look). Target of the sprint package: 4.

| Track | Hazards (instances) | Looks | Which |
|---|---:|---:|---|
| Iron Chorus | 9 | 3 | forge press ram, stage flame jet, lifting road barrier |
| Razorline Riot | 8 | 2 | core press, alley flame jet |
| Cathedral of Ash | 5 | 3 | falling rubble, gargoyle flame, bell pendulum |
| Thunderforge | 7 | 4 | arc bolt, falling rock, steam vent, hammer |
| Frostfire Run | 6 | 3 | falling ice, lava vent, steam vent |

All 35 hazards have animated hardware and a warning lamp or shadow. The gap to four looks is Iron 1, Razorline 2, Cathedral 1, Frostfire 1.

## Planned set H1 to H4 against the meshes (hardware only; behaviour is T09 to T12)

Status after A07 (2026-12-09). "Kit" = a prepared module set in `assets/blender/metal` (see its README: sizes, states, y offsets), not placed on any track. "Exists" = already on the track.

| Track | H1 | H2 | H3 | H4 |
|---|---|---|---|---|
| Iron Chorus | Resonance Hammers: placed (I01-T09, `resonance_hammer_1/2`, held `swing`) | Hot Grates: placed (I01-T10, `hot_grate_1/2`, kind `grate`, heat slalom on the apexes of the guitar descent S) | Scaffold Sweeps: placed (I01-T11, `scaffold_sweep_1/2`, kind `sweep`, two light trusses on the outside of the guitar body, a wave six beats apart; `iron-scaffold-sweeper` + new light fan `iron-sweeper-warn`, the ring base `iron-sweeper-base` is not used) | Forge Grates: placed (I01-T12, `forge_grate`, kind `grate` with `cue` "forge", the apex of the finale U on its inside; six `iron-forge-grate` plates with the new life `judder`, six `-warn` outlines with `shadow` + `glow`, a beacon) |
| Razorline Riot | Shutters: placed (R02-T09, `razor_shutter_1/2`, kind `gate`, ring straight nodes 314 / 324; the leaf `razor-shutter` x1.8 plus a new cantilever `razor-shutter-gantry`, the A07 `-frame` is not used: its inner post would stand on the road) | Gravel & Dust: placed (R02-T10, `gravel_dust_1/2`, kind `grate` with `cue` gravel, bridge S nodes 116 / 129; the kit `razor-gravel-patch` rises out of the deck on the hazard clock, `razor-gravel-warn` is its outline with `shadow` + `lamp` + `glow`) | Cargo Sliders: placed (R02-T11, `cargo_slider_1/2`, kind `gate` with a 28-beat crawl cycle, nodes 233 inside / 242 outside of the Driftwall's long left bend; the kit `razor-slider-track` rail lies across the shoulder from a pocket behind the barrier, `razor-cargo-slider` slides along it on the hazard clock, both scaled 1.15, a beacon 24 m before) | Deck Rivets: placed (R02-T12, `deck_rivets_1/2`, kind `grate` with `cue` rivets, outside of the finale bend nodes 365 / 370; five `razor-deck-rivets` strips lie inlaid in the deck and stand up 7 cm on the hazard clock, each under a `razor-deck-rivets-warn` outline with `shadow` + `lamp` + `glow`, a beacon 22 m before the first field and 6 m before the second) |
| Cathedral | Bell Pendulums: exists (`cath-bell-pendulum`) | Stage Fog: no mesh (a fog effect) | Organ Shutters: kit (`cath-organ-shutter`, `-frame`) | Stone Drips: kit (`cath-stone-drip`, `-warn`, `cath-drip-spout`), placed in Sprint 6 C03-T12 with one new model `cath-drip-cornice` (the gutter gallery the spouts hang from) |
| Thunderforge | Thunder Coils: placed (T04-T09, `arc_climb`, `arc_climb_2`, `arc_run`, kind `burst`, on the outsides of the climb's S at nodes 45 / 47 and of Thunder Run at node 249; `tf-arc-coil` and `tf-arc-bolt` remodelled, new `tf-arc-charge` with the life option `fill`: the core loads one window per beat) | Steam Vents: placed (T04-T10, `steam_vent_1/2`, kind `grate` with `cue` "steam" instead of the earlier `burst`, on the outside of the Forge bend at nodes 118 / 124; `tf-vent-stack` and `tf-vent-grate` remodelled; the steam is a GPU smoke field, `game/render/steam.vp` with the life option `steam`, over a painted 12 x 7.5 m field) | Hammer Sweepers: placed (T04-T11, `hammer_sweeper_1/2`, kind `sweep` with a `head`, lying `ahead` of the hub, in the S of the Forge Drop at nodes 147 / 159; `tf-hammer-sweeper` remodelled as a war hammer, new `tf-sweeper-heat` (hot parts, swing + `lamp`) and `tf-sweeper-warn` (fan, `shadow`); `tf-sweeper-base` not used) | Storm Crosswind: no mesh (a gust effect) |
| Frostfire Run | Thermal Vent Sequence: placed (F05-T09, `lava_vent_1` to `_8`, kind `grate` with `cue` thermal, four rows of two fields on the run-up to the leap; new `ff-thermal-field` and `ff-thermal-field-glow`, `ff-vent-stack` with a flame; the kit plate `ff-thermal-vent-plate` is not used: 4 x 4 m, 11 cm high, ice-cyan edge) | Ice Bridge Winds: placed (F05-T10, `bridge_wind`, kind `grate` with `cue` icewind, on the climb of the High Road; the gust is the GPU field `ff-spindrift`, the endangered half is painted ice `ff-wind-field` with a lit kerb `ff-wind-edge`, arrows `ff-wind-rune` on the board `ff-wind-sign`, four streamers `ff-wind-pennant`) | Icefall Signals: placed (F05-T11, `ice_fall_v`, `ice_fall_1`, `ice_fall_2`, kind `grate` with `cue` icefall; new `ff-ice-field`, `ff-ice-crack`, the ledge, the ice and the ring remodelled, small versions `-verge` for the practice zone) | Cinder Drifts: placed (F05-T12, `cinder_drift_1/2`, kind `grate` with `cue` cinder, on the outside of the basalt bend after the leap at nodes 197 / 203; `ff-cinder-drift` remodelled as a sheet of dunes that grows out of the barrier, new `ff-cinder-bed` (painted floor) and `ff-cinder-scree` (the lava scree behind the barrier), embers from the GPU field `ff-cinder-gust`; `ff-cinder-drift-warn` not used) |

Looks per track once the kit is placed: Iron Chorus 3 now (press, jet, lift) plus four planned, Razorline 2 plus four, Cathedral 3 plus two, Thunderforge 4 plus one, Frostfire 3 plus two. Every track reaches four distinct looks as soon as T09 to T12 create the hazards;
until then the count of looks actually on a track is the table at the top. The three effects (fog, two winds) are the only planned hazards without a mesh.

Open for the gameplay packages: a `swing` hazard for the hammer and for each sweeper (today only `bell_pendulum` swings; the sweepers turn about a vertical axis, which `life.lua` supports as `swing` with `axis: "y"`), and the grip numbers of every surface strip (`grip_zones`).

## How the kit is built

Surface strips share one construction: a static base that is always visible, a `-warn` layer bound with `shadow`, and a grip zone. Movers are a static frame or track plus a panel or stopper bound with `axis x`. The probe of 2026-12-09
rendered every module on its own track with an existing hazard of that track driving it (idle, late telegraph, active); the swinging hardware was checked in its rest pose only. Pictures and scripts are in the package report folder `A07_evidence`.
