# Razorline Riot (Thrash / Speed Metal, 176 BPM) — V2

Registry id `razorline_riot` · world `metal` · 3 laps · 12-slot grid · spec `tools/asset_import/tracks/razorline_riot.py` (layout, gates, pads,
hazards, shortcut) and `tools/asset_import/tracks/razorline_dress.py` (scenery, animated life, light pools).

> **V2 FULL REBUILD (2026-10-08).** The first Razorline (1119 m rounded rectangle, Breakneck Gates, Pit Dive) was replaced by a new
> 1.9 km lap built around the *Razorline Riot overview* concept art: a riot arena under a RIFF RACERS gantry, a knife-curve alley, a
> raised steel bridge, a roofed press pit, a catwalk shortcut, a painted driftwall ring and a flaming finale. Only the track id,
> the Thrash identity (176 BPM, crimson/black dusk), the registry slot and the shared systems were kept. Iron Chorus was not touched.

> **V2.1 POLISH (2026-10-09).** Layout, laps, gates, hazards, routes, AI and pace are unchanged; this pass is art only. The audit of the V2
> lap (arena, alley, breakneck, bridge, core pit, catwalk, ring, finale) found a thin outer ring (road + barrier + black backdrop), a bridge
> that read as a road on a platform, a core pit that was walls and signs, one repeated spiky skyline and a confetti-coloured crowd. The pass
> added three environment depths instead of one, a hero structure for the bridge, machine variety for the core pit, a mixed industrial
> skyline, calmer crowd clothing and a recoloured, brighter dusk fill. Details: "Polish pass V2.1" below; the new modules are in the kit README.

A clockwise, pear-shaped lap that starts bottom-left heading north (the HUD shows the section names briefly when a racer enters them):

| # | Section (HUD name) | Nodes | Length | Peak height | Normal bot | Character |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 1 | RIOT ARENA | 1-31 | 183 m | 0 | 7 s | 178 m start straight between scaffold stands, burner pylons, banners and speaker towers, the Riot Kicker (twin ramps) and the RIFF RACERS gantry over the line |
| 2 | KNIFE ALLEY | 32-70 | 192 m | 0 | 9 s | six rapid direction changes (r 22-26 m, 14-16 m wide, drift) between riot walls with crowd platforms; chevrons on every flick |
| 3 | RAZOR BRIDGE | 71-144 | 402 m | 8 m | 16 s | swing north-east, climb to a raised 11-12 m wide steel deck (W-piers every 20 m), a left kink, an S-flick, the 11 m neck under the arches, a right bow, an S-flick and the long descent |
| 4 | CORE PIT | 145-221 | 401 m | 0 | 17 s | the descent into the pit, a portal, a roof that turns the complex into a tunnel, three hanging-press rows, a left-right squeeze and a closing kink between machine walls |
| 5 | CATWALK CUT | 222-253 | 154 m | 3 m (route) | 7 s | the safe loop swings out and back in three drifting arcs; the shortcut crosses the infield on a narrow raised catwalk |
| 6 | DRIFTWALL RING | 254-319 | 313 m | 0 | 12 s | three big fast sweepers (r 96-150 m) along the painted driftwall: flow |
| 7 | RIOT FINALE | 320-365 | 226 m | 0 | 9 s | a straight, a fast flick, a knife chicane, the last corner and the line |
| 0 | START GRID | 366-371 | 36 m | 0 | 1 s | grid below the gantry |

371 nodes, 1906 m, 24 gates, 52 respawns, 12 spawns; 8 m peak (the bridge), steepest grade 10.2 % (limit 12 %), no overlapping roads and so no
`crossings`. The road is 11-18 m wide (neck 11 m, start 18 m) with 1.4-3 m shoulders; the barrier line hugs the narrow sections (`SHOULDER`
in the spec). Palette: asphalt `[.27 .27 .32]`, crimson/white kerbs, plum ground; lighting is a rose-magenta dusk key with violet shade
(`overlay.lua`).

## Pace (normal bot 78 s, 1:10-1:20 for a normal driver)

Measured with the real Bullet engine (`./tools/defold lap-probe --track razorline_riot`, AI-controlled player kart, parked field,
two laps, flying lap = lap 2; the pure-Lua harness `tests/track_report.lua` agrees to 0.1 s):

| Profile | Flying lap | Notes |
| --- | ---: | --- |
| novice bot | 84.95 s (harness) | 1:25, inside the beginner target of 1:20-1:30 |
| normal bot | 77.95 s (engine) | 0 recoveries, 0 hazard hits; takes the Catwalk but misses its narrow entry (2 deck failures, no penalty) |
| expert bot (drift, routes) | 69.47 s (engine) | catwalk 2/2, 0 failures; human laps are not measured (the expert bot is a calibrated bot, not a playtest) |
| route-only bot | 75.77 s (harness) | the Catwalk saves 2.2 s on the normal bot |

The brief's 7-section time budget (10 / 12 / 13 / 15 / 12 / 16 / 12 s of a 90 s lap) is met in order and proportion on the 78 s lap
(7 / 9 / 16 / 17 / 7 / 12 / 9 s); the bridge is the longest section on purpose (hero moment, kinks and the descent).
The engine foundation smoke (`./tools/defold foundation-smoke --track razorline_riot --difficulties headliner,legendary_set`) races 8 and 12 AI
karts for three laps: all finish, 0 recoveries, a finish spread of about 11 s, and 11 of 12 karts take the Catwalk at least once. The five-driver race
smoke, `polish-smoke` (Solo traversal and Amplify on the Catwalk) and the keyboard `input-smoke` (start node 12) pass; physical gamepads were not tested. Foundation bands
(`game/content/foundation/tracks.json`): novice 80-92, normal 72-84, expert 62-74; challenge `breakneck_pace` under 72 s; `record_layout` 2
parks the old 45 s times (see progression.md).

## Signature: PRESS ROWS (Core Pit)

Six `press` hazards in three rows (A on the entry straight, B after the squeeze, C on the exit kink): period 4.09 s (12 beats at 176 BPM),
1.0 s telegraph (lamp 7 m before the row and the ram creeping), 0.2 s strike, 0.7 s extended, 0.5 s retract, reach 6.5 m on 12-13 m of road.
Each row has one press per side half a period apart so one half of the road is always open (the validator keeps >= 4.4 m free; AI uses the
shared `hazard_lane` rule). Visuals (`razor-press-frame` cantilever, animated `razor-press-head` ram with chains and hazard stripes, `gate-lamp`)
share the clock of the hazard through life entries; there is no random timing.

## Jump: RIOT KICKER

Two ramps on the flat start straight (node 21, 66 m after the first grid mark) between burner pylons: a wide safe ramp on the left (7.6 m wide,
1.9 m high, impulse 7.0, clean landing) and a narrow one on the right (4.4 m wide, 3.2 m high, impulse 9.5) whose landing strip 30-48 m later pays a
*perfect landing* (14 Groove and a 9 m/s, 1 s boost). Nothing is fatal; a missed strip only loses the bonus. It gives the race the one jump the shared race
smoke requires (`jumps > 0`) and a risk/reward choice in the first seconds.

## Shortcut: CATWALK CUT

A 6.6 m wide `bridge` route (`kind = "bridge"`) between the same two mandatory gates as the safe loop (`cut_entry` 221 -> `cut_exit` 253;
no gate lies between, the validator rejects a gate inside the window). The mouth is flared to 10 m (`entry_width`) and sits on the inside of the
fork; after 25 m of flat approach the deck climbs 3 m, weaves 1.3 m left and right over three kinks and drops back. Falling off the deck is
recovered without checkpoint credit; a clean traversal pays the Groove reward `catwalk` (18) once per lap and an exit boost (7 m/s, 0.7 s).
Route length is 124 m against 154 m of main road, so the saving is real but the line is narrow, raised and weaving. SHORTCUT boards stand on
the outside of the fork. Respawn point `catwalk_mid` lies on the deck.

## Art and VFX

The V2 kit was 29 new original modules (V2.1 added 36 and rebuilt six, see the polish section and the kit README; riot-stand-a/-b and riot-tower-b were removed) (`assets/blender/metal/README.md`, "Razorline Riot V2 kit"): the RIFF RACERS gantry, two scaffold
grandstands (every fan a person, 2 rows per terrace), riot walls with crowd platforms, the W-pier and the A-frame arch of the bridge, the press
frame/ram, the core wall, portal and roof, painted driftwall pairs, bend boards, burner pylons with a layered flame (outer tongues + bright core
+ embers), banners, speaker towers and a gothic skyline (towers, factory-cathedrals, cranes) plus a dusk cubemap with moon, magenta-violet
gradient and lit skyline layers. Counts on the lap (V2.1): 630 landmarks and 114 life entries, 1.54 M triangles in 14 node chunks plus ground and four far-field quadrants (V2: 1.48 M with 342 landmarks and 83 life entries; Iron Chorus: 1.39 M),
1010 static colliders of the 1400 budget (decorations carry none), 231 of 256 model components (V2: 200; the budget formula is life entries + chunks + 98). Frame time on a real GPU is not measured: only software
rendering under Xvfb was available. Chevrons only stand on the outside of real bends and point into them; the driftwall carries the
direction on the outside of the ring.

## Polish pass V2.1 (2026-10-09)

Goal: from a playable level to a finished one, without touching the lap. Everything below is art, lighting and placement; no gate, node, pad,
hazard, route, collider, AI or tuning value changed (`./tools/validate` pace bands and the lap probes are unchanged, see "Evidence").

**Audit.** The V2 lap was driven at 20 chase-camera nodes (arena, three in the alley, breakneck, three on the bridge, the descent, four in the
pit, catwalk, two on the ring, two in the finale, finish) and judged for readability, density, depth, landmark, asset quality, light, material
variety, crowd, repetition and silhouette. Findings and what was done:

| Area | Finding in V2 | V2.1 |
| --- | --- | --- |
| Riot Arena | good, but dark crowd and stands that read as black blocks | two new grandstands (open / roofed) with a readable two-row crowd in a calm wardrobe, speaker towers (V2 never placed them because the start straight wraps over the finish line), lamp masts |
| Knife Alley | walls + one giant chevron per bend | overhead light spans with speakers and pennants, scaffold crowd towers, sponsor boards, tyre piles, barrier lamps, stage and yard gear; every third bend board is a compact post-mounted one |
| Breakneck Row | no identity | a tight scaffold net on both sides (12 towers, every 13 m), five light spans |
| Razor Bridge | a road on a platform, black void beside it | parapet trusses on both deck edges, two razor-blade portals (entrance and exit with lit signs and braziers), cable-stay fans from the three arches, a portal bent with a maintenance catwalk on every third support, hanging service walkways, scaffold towers, silos, halls and containers beside it |
| Core Pit | track + walls + signs | rebuilt portal with a lit CORE PIT sign, four wall types (plain, furnace bay, ventilation fans, pipe manifold with a service catwalk), roof rig with duct, pipe bundle and caged lamps, hoists, rebuilt presses (frame with guide rails, hydraulic housing and service platform; ram with rod, crosshead and roller shoes); the fans spin and the hoist load swings (life entries) |
| Catwalk Cut / Ring / Finale | thin outer ring: road, barrier, dark backdrop | three depths (below), lamp masts on the sweepers, brighter driftwall with buttress ribs and lit coping, painted yards and a rail siding on the infield |
| Skyline | one spiky silhouette repeated | the cubemap has three mixed layers (halls, silos, stacks, cranes, lattice masts, stepped blocks, a few gothic towers) and the placed skyline mixes tower-c, boiler stacks, masts, stage towers, halls, silos and cranes |

**Three depths.** Foreground (`razorline_dress_outer.trackside`, `overhead`): barrier lamps, sponsor boards, tyre piles, crowd fences, chevron posts,
stage/yard gear, light spans. Midground (`midground`, `breakneck`, `lamp_posts`): scaffold towers, container stacks, halls, silos, small stands 12-60 m
from the road, standing on the terrain. Background (`skyline` plus the cubemap): 64 mixed placements 70-210 m out and the three sky layers.
Placement is node-relative and seeded; `Placer.put` keeps non-spanning props clear of every road, route and previously placed prop, and
`route_clear` keeps the spanning boards, lamps, fences and gear 4-8 m away from the shortcut deck and its mouth flare.

**Crowd.** Fans are people (head with hair, torso, two-segment arms) in nine poses with six hair and four skin tones, a calmer wardrobe (dark band
tees, denim, a few reds, one-off pops), size variation and the occasional empty seat; two terrace variants alternate along the straights and the
sides of the arena, plus a crowd fence run, small stands and scaffold platforms.

**Materials and light.** Anthracite, graphite panel, concrete, rust, brick and chrome steel replace flat black in the new modules (alpha codes keep
paint / metal / matte / emissive separation). The dusk fill was lifted (`shade_color` .60 .42 .68, `fill_color` .36 .27 .43) so black shapes keep
their form, and practical light rules were added for the bridge gate, the furnace walls, the roof rig, the lamp masts and the stage tower.

**Pyro.** `flame-riot` was rebuilt as bulbous, S-curved tongues (red -> orange -> yellow) around the existing animated bright core and embers;
the flicker/stretch animation and the burners are unchanged, the bridge gates carry two braziers each.

**Gameplay safety.** No new collider; decoration stands outside the barrier line (pylon inner faces 9.3 m against a 8.7 m barrier line at the pit
portal, gate blades at the deck edge + 0.7 m, deck parapet trusses at the edge + 0.2 m). The one structure over the road is the light span at 7.2 m and
above (the chase camera and the kart pass below it).

**Review tooling.** `racing.showcase` has three opt-in track-review views for any `racing.review_node` shot: `5` side view from outside the road,
`6` from below and beside raised decks, `7` a high overview from behind (`tools/render_audit/capture.py --config racing.showcase=6 --node name=NODE:SPEED`).

**Where things live.** `tools/asset_import/tracks/razorline_dress.py` (orchestration, arena, alley, ring, finale), `razorline_dress_bridge.py` (truss, gates,
stays, piers, catwalks), `razorline_dress_core.py` (walls, roof rig, hoists, animated machine parts) and `razorline_dress_outer.py` (the three
depths, breakneck, lamp masts, ground patches, skyline). New life assets are registered in `assets/presentation.json`. The kit table is in
`assets/blender/metal/README.md`; the dusk cubemap comes from `tools/render_audit/skyboxes.py razorline_dusk`.

## AI

Route chances come from the track's `ai_trait` (`shortcut_usage`); hazard dodging uses the shared `hazard_lane`. Normal and novice bots enter
the Catwalk mouth but rarely hold it (their lateral error at the fork exceeds the 3.3 m half-width of the deck and the attempt is dropped without
penalty); expert and route bots complete it. No Razorline-specific code exists in the AI or the runtime.

## Audio

Ambience profile `game/content/audio/worlds/razorline_riot.json` (zones `arena`, `alley`, `bridge`, `core`, `detour`, `ring`, `finale`, `pit`;
emitters on every `press_frame`; route `catwalk_cut`). Music ids and the 176 BPM clock are unchanged.
