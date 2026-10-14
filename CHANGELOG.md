# Changelog

Human-written release notes. Versions identify application builds; save schemas
are documented separately. No release has been published by this preparation.

## 0.1.0 — demo candidate (unreleased)

### Added

- **Thunderforge integration pass** ([docs/thunderforge-integration-pass.md](docs/thunderforge-integration-pass.md), [docs/handover-track-4.md](docs/handover-track-4.md) section 9): the track was audited a second time and held up (static audit 0 / 0 / 0, `lap-probe` 105.56 / 99.11 / 92.33 s to the hundredth, `cut-probe`, `pit-probe`, the 12-kart field race with 0 recoveries and 0 hazard hits), and the new destructive **`collision_probe.py --boost`** (the same solids at boost speed) found **one real hole: the pocket beside every shortcut mouth and merge** (an opening removes whole barrier segments, 2-4 m of shoulder remain between the end of the barrier and the corridor's own wall, a kart that bounced along the barrier drove off the 30 m plateau at the Furnace Cut). Closed with 17 seal pieces and 13 connectors (barrier landmarks with a collision box, `track_mouths.py`, 906 -> 936 of 1400 colliders) and pinned by 24 new `opening` trials judged by the kart's whole trace (the real-engine probe passes 365 of 365, the boost variant 359 of 359 with 11 plane-only crossings excused and listed). **Pit lane**: the orange edge of the flared mouth was a flight of steps (a shared builder bug, fixed opt-in with `palette.pit_edge_smooth`, mutation-tested), the twelve service bays hold a tool cart, a tyre stack and a timing board and their light pools hang over the bay fronts. **The Hammer**: a raised loading dock on each side of the road at the height of the ramp lips (on trestles: the plateau is a viaduct) so the twin ramps read as the loading ramps of an old yard. **People and signs**: every crowd jumps when the kart passes (`cheer`), two observation decks, eight SECTOR boards. **Background**: a cableway across the valley with a gondola. 15 new CC0 modules modelled through the Blender MCP; model components 236 -> 239 of 256. Not done and why: a widened road before each fork (it would move gates, pads and the pace), a parallel pit entry (the 110 % anti-shortcut rule), a second electric hazard, cubemap reflections.
- **Cathedral Circuit integration pass** ([docs/cathedral-integration-pass.md](docs/cathedral-integration-pass.md)): the track was driven and audited again and held up (static audit 0 / 0 / 0, real-engine collision probe 407 of 407, a destructive boost-speed variant with 364 trials, physics debug over the whole lap, the 12-kart field race with 0 recoveries). **Fixed**: the grandstands of the start / finish straight were cone figures and are now
  68 / 66 people each (animated life entries, structure baked), the twin ramps are the stone of the road with dimmed edge lines and warning bars instead of dark planks with neon, the six pit bays hold a tool cart, a tyre stack and a timing board. **New**: `environment_animation.cheer` (crowds jump higher and flames flare as the player's kart passes, `motion.cheer`, tested). Five CC0 Blender modules; model budget 244 of 256.
  **Found**: `defold_run` through the Defold MCP plays sound (`sound.device=null` does not mute, `ALSOFT_DRIVERS=null` does; docs/defold-mcp.md corrected), and the wrapper's 900 s probe cap is too short for the 407-trial collision probe.
- **Razorline Riot corrective gameplay pass** ([docs/razorline-riot-corrective-pass.md](docs/razorline-riot-corrective-pass.md)): audited, not rebuilt. **Collision**: the static audit found 28 gaps in the barrier (up to 1.72 m), 14 nodes with holes in the raised road and 43 solid props without a collider
  and now reports 0 / 0 / 0 (opt-in corner mitre; a barrier line that never steps by more than 0.6 m from one node to the next; collision boxes for the legs and struts of the three bridge arches, the pit apron props and the steel ramp bodies; bridge truss ends and pit wall noses moved onto their lines;
  the hanging ballast blocks of the Core Pit lifted out of kart height); the real-engine `collision-probe` passes 308 of 308 and the 40 collision boxes of the landmarks were checked against their meshes (none is invisible). **Hazards**: two riot pyro jets in Knife Alley (`burst`, 176 BPM beat grid, a pilot flame, a beacon
  and a painted footprint announce each, 15 % of the speed, never a stop) next to the six Core Pit presses, whose row C moved one node away from its gate. **Shortcut and ramps**: the Catwalk Cut's mouth and merge are painted lanes that split off the road (the plate that lay on the asphalt is gone, the deck lies
  2.5 cm above the asphalt where they overlap, the kinks are eased to 0.8 m), the Riot Kicker's ramps stand on steel bodies with a blue (safe) / red-orange (risky) colour code and a 4.6 m free strip between them; the press and flame footprints are painted on the road (steel variant of `circuit_masonry.py`, opt-in).
  **Life**: three slewing cranes, five waving banners, a chase of stage lights, three turning pit mechanics, red and green pit status lights and smoke on three stacks, inside the 256 model components of the race collection (251 used). **Probes**: the `cut-probe` (17 scenarios), `pit-probe` (11), lap probe and the 12-kart field
  reproduce the calibrated times. A new `tests/razorline_circuit.lua` (976 assertions) and `RazorlineAuditTest` pin the pass. No new Blender module: the pyro hardware, the crane, the banners and the crew are existing kit modules under Razorline's own catalog keys; the unused `razor-cut-apron` module is retired.
- **Iron Chorus gameplay pass** ([docs/iron-chorus-gameplay-pass.md](docs/iron-chorus-gameplay-pass.md)): the benchmark track was audited, not redesigned. **Collision**: 134 gaps in the barrier of the bends, 40 nodes with holes in the raised road and 37 solid props
  without a collider fixed (opt-in corner mitre, a width step behind the Speaker Jump eased, tool carts, tyre racks and case stacks of the pit apron flush against the counter wall with a box each, a guitar-monolith flame tower that stood under the edge of the deck, a pit wall nose that lay across the lane);
  the static audit reports 0 / 0 / 0 and the real-engine `collision-probe` passes 373 of 373 (it failed one trial before). **Traps**: two pairs of new traps on the 148 BPM beat grid next to the five forge presses, each telegraphed and fair: stage pyro on the inside of the arena sweep (new `burst` cue `flame`)
  and two lifting road barriers in the Amp Canyon; four new CC0 Blender modules. **Shortcuts and ramps**: the dark patch laid on the road at each mouth is a painted lane that splits off the road, the Speaker Jump ramps stand on steel bodies with coloured lanes and a repaved approach (the steel variant of
  `circuit_masonry.py`, opt-in). **Life**: the gantry crane and the ladle gantry roll on their rails (`local_axis` oscillation), four pit mechanics turn, and **every counter-rotating prop (a negative `speed`: the forge gear of Iron Chorus, one prop of the Cathedral, three of Thunderforge) turned at 0.06 degrees per second** (the native animation clamped the speed; this also made the default Iron Chorus smoke fail with "Fan did not move";
  fixed in `native_animation.lua`). **Probes**: the lap probe's pit profile and the pit probe's convoy fixture no longer break on the new ramp bodies; the 12-kart field probe counts hazard hits per hazard and driver (0 hits). **Particles**: the engine's cap of 64 emitters was exceeded at the HIGH tier (56 warnings in 210 s: every flame tower plays two effects of two emitters); `fx.lua` now budgets the emitters nearest-first and counts the effects that are still dying out (0 warnings in 330 s of a full-grid Vulkan race), for every track. Layout, gates, routes, ramp data, pit lane numbers and pace are unchanged (normal bot 78.5 s).
- **Thunderforge gameplay pass** ([docs/thunderforge-gameplay-pass.md](docs/thunderforge-gameplay-pass.md), [docs/handover-track-4.md](docs/handover-track-4.md) section 8): audited, not rebuilt. **Collision**: the static audit found 142 gaps in the barrier of the bends (up to 2.35 m), 199 nodes with holes in the raised road and 145 ghost footprints,
  and now reports 0 / 0 / 0 (corner mitre, solid steel ramp cheeks, 906 of 1400 colliders); the real-engine `collision-probe` has corner trials and passes 311. The **pit wall and the hall's wall panels stood across their wall lines as fins** (long axis along Z in the kit, along X in the shared placement rule) and are continuous now; a gate leg,
  a rib and a truss that stood on the road are moved. **Hazards**: a lightning arc, two rockfalls, two steam vents and a pair of hammers on the 120 BPM beat grid, each telegraphed (beacon, lit grate or hanging head, painted danger field), fair (a free lane, no instant loss) and dodged by the AI; steam and arc are the new non-solid `burst` kind.
  **Shortcuts and ramps**: the mouths are painted into the road instead of a dark patch laid over it (steel variant of `circuit_masonry.py`, bolted threshold plates, striped barrier terminals), the Hammer ramps stand on steel bodies with a blue (safe) / red-orange (risky) colour code and a shared, repaved approach with a gore.
  **Pit lane**: a continuous wall, an eight-node widening of the mouth, an 80 m merge (the swing is bound by the 110 % anti-shortcut rule). **Life**: four slewing cranes, a cargo train and two ingot carts on rails, roof fans, a turning pit crew, in the quality tiers by `deco_rank`; 13 new CC0 Blender modules. Also a latent `life.lua` bug (props thinned out by the
  quality tier never came back at their size) and the Thunderforge lap calibration (105.56 / 99.11 / 92.33 s).
- **Cathedral Circuit gameplay pass** ([docs/worlds/cathedral-of-ash.md](docs/worlds/cathedral-of-ash.md), [docs/handover-track-3.md](docs/handover-track-3.md) section 12): the track was not rebuilt, it was audited and
  made solid and alive. **Collision**: 83 gaps in the barrier of the bends and 217 nodes with holes in the raised road fixed by an opt-in corner mitre (`corner_miter`), solid debris and ramp cheeks, the arch gates cleaned of the blocks that lay in the road, 1138 of 1400 colliders,
  a static audit (`tools/asset_import/collision_audit.py`) and a real-engine `collision-probe` (249 trials). **Traps**: two rubble falls, a pair of gargoyle flame jets and a swinging bell (new `swing` hazard kind),
  every one on the beat grid, telegraphed, with a free lane and no instant death, dodged by the AI. **Architecture**: flagstone corridor floors, stone gallery deck, stone ramp bodies with repaved approaches, landing
  platforms and jump gates (`tools/blender/circuit_masonry.py`, opt-in), barrier variants by stretch, 16 new CC0 Blender modules. **Life**: swinging lanterns, bat flocks, smoke, breathing water, a pit crew that
  watches, three kinds of crowd motion, rubble dust and a synthesised bell with hazard sound cues. Layout, gates, routes, ramp data, pit lane and pace are unchanged.
- **Final track polish** ([docs/final-track-polish.md](docs/final-track-polish.md)): all five tracks got the same last pass. **Road wear** (tyre marks in every bend and braking zone, repair patches, oil stains, cracks, dirt and
  gravel at the edge, generated from the lap and never on pads, ramps, route mouths or the pit lane); the **pit lane floor** now matches the racing asphalt (no seam at the mouth); **eight animated spectator terraces** of people
  you can read as people (head, neck, torso, arms in eight poses, legs; pilgrims, forge crews, clansfolk and punks) at the jumps, the gallery, the start and the finale, on stone balconies or rock plinths where the road is
  raised; **the Forge Works** around Thunderforge (warehouses, containers, tanks, floodlights, flare stacks, cooling towers, pipe racks), the **ruined city** around the Cathedral Circuit, flags and windsocks that sweep in the
  wind, marshal posts; **collision for big solid props that stood in the way** (flame towers, press frames, gate legs, bridge masts, crew gear, burner pylons) and props moved off the asphalt (the High Road merge portal,
  the Glacier Cut mouth crystals, the backstage gear). 28 new CC0 Blender modules. Layouts, gates, routes, jumps and pace are unchanged. All QA runs are now silent (`./tools/defold run --mute` for interactive runs).
- **Frostfire Run** (track 5, `frostfire_run`, rebuilt in place as the finale of the first demo): a 2516 m lap over 27 m of height in seven sections (Frostfire Gate, Frozen Fang, Split Rune Pass, Dragon's Maw, Inferno Rift, Frostfire Collapse, Valhalla Descent),
  the High Road / Low Road split, the Hellfire Leap (32 m jump over the lava) and the Glacier Cut corridor, two Valhalla kickers, a 12-bay pit lane, a dusk look with snow, 127 new CC0 Blender modules, the `frostfire-dual` sky, eight audio zones, challenges and AI/checkpoint data,
  `record_layout` 2 (old best times do not compete). A fall off the High Road or into the rift now recovers near the fork and costs real time. See [docs/worlds/frostfire-run.md](docs/worlds/frostfire-run.md) and [docs/handover-track-5.md](docs/handover-track-5.md).
- **Thunderforge** (track 4, `machine_reign`, rebuilt in place): a 2467 m thunderstorm over a mountain forge in eleven phases (start gate, Lightning Climb, Broken Bridge, Cliff Run, the Forge, Forge Drop,
  the Hammer, Maintenance Tunnel, Thunder Run), the Furnace Cut and Maintenance Tunnel corridors, the Broken Bridge jump, the Hammer twin ramps, a 12-bay pit lane, a storm look with light rain and distant lightning,
  81 new CC0 Blender modules, audio zones (outside, forge interior, tunnel), challenges and AI/checkpoint data, `record_layout` 2. The rain, deco and storm effects scale with the quality tier (`rain`, `deco`, `storm`)
  and never change gameplay. The particle effects now carry colour curves (embers, smoke and sparks had been drawn black). See [docs/worlds/machine-reign.md](docs/worlds/machine-reign.md).
- **Cathedral Circuit** (track 3, `cathedral_of_ash`, rebuilt in place): a 2521 m moonlit gothic ruin over four levels with the Grand Apse, the Cloister Cut and the Broken Gallery
  shortcuts, the Ruin Gap and Bell Tower jumps, a pit lane, a dedicated night look, 72 new CC0 Blender modules, new audio zones, challenges and AI/checkpoint data,
  `record_layout` 2 (old best times do not compete). See [docs/worlds/cathedral-of-ash.md](docs/worlds/cathedral-of-ash.md).
- **Rendering 2.0** ([docs/RENDERING_2_0.md](docs/RENDERING_2_0.md)): scene render target with dynamic resolution, HDR bloom of emissive surfaces,
  sun shadow map, FXAA / MSAA per tier, stylized asphalt and metal response, particle embers / smoke / sparks, per-track look tables,
  and one central graphics quality system (AUTO, Performance, Low, Medium, High, Ultra) with a frame-time controller.
- Desktop builds start **fullscreen** on the first launch; a saved Windowed choice is remembered and applied by one restart.
- Iron Chorus: Main Stage with a large horned Skull Titan, Guitar Bridge fretboard. Razorline Riot: night look with red neon bloom.
- Landmark pass: a 71 m upright **guitar monolith** beside the Iron Chorus Guitar Bridge (the bridge now has a silhouette from the road) and a **Riot Citadel**
  (skull, razor blades, lit towers, burning stacks) at the end of the Razorline Riot Blade Line. Layout, gameplay and collision are untouched.

- Linux-based release packaging for Linux x86_64, Windows x86_64 and HTML5.
- Canonical application/save versions, dev/beta/stable channels and title build label.
- SHA-256 package checksums, release manifest, build reports and size visibility.
- Protected sequential save migrations and bounded migration/recovery backups.
- Release checklist, QA matrix and distribution/updater/CI documentation.
- Garage: KART / PROFILE / COLLECTION tabs, a live 3D kart preview with paint and boost-spark preview, a detail card that says what each
  reward is, how to unlock it (with real progress) and what equipping does, a Fans milestone card, NEW markers, and a Player Card for
  the equipped title and badge. Rewards are cosmetic only. Unlocks are derived from the saved progression; saves stay compatible.
- Results flow: one finish card (FINISH, the place at hero size, Gold / Silver / Bronze trophy, NEW BEST / TROPHY UPGRADED, a crowd line), then three
  pages: RESULTS (with a persistent BEST FINISH line), PERFORMANCE & REWARDS (difficulty, score, rating, Fans, challenges, `NEW BADGE`-style reward
  cards and the one-time NEW TRACK UNLOCKED reveal) and WHAT'S NEXT (NEXT TRACK, RETRY, TRACK SELECT, MAIN MENU).

- Local Co-op lobby ("BUILD YOUR BAND") redesigned around player cards: one state per card (join prompt, NOT READY, a locked-in READY
  with border pulse and check, CONTROLLER DISCONNECTED), a kart silhouette tinted with the equipped Garage paint, driver and kart names,
  P1 cyan / P2 ember identity, a shared status (WAITING FOR PLAYERS / READY UP / BAND READY / CONTROLLER DISCONNECTED) with a CONTINUE chip,
  a CONNECTED DEVICES panel, lobby keycaps, join/ready/leave/band sounds, and a notice when the keyboard cannot join.
- Co-op Mode Select ("YOUR NEXT SET") shows each mode as a card (what it is, how it is structured), a preview of the focused mode (track
  or the five-race tour path with its Bronze/Silver/Gold targets), the band's devices and a short "how co-op counts" strip; a lost
  controller disables the modes and points back to the lobby.

### Changed

- Iron Chorus V6 (layout aligned with the concept-card track map, plus the **Festival Service Lane**; other tracks untouched). The connecting geometry between the feature kernels was refitted to the
  card's minimap (a long diagonal across the infield on both sides of the Main Stage, the amp hairpin on the west bank and the U-turn into the start straight; mean distance of the digitised map from the
  racing line 31 m, V5 55 m); the guitar spiral and overpass, the Amp Cut S, the forge twist, the Backstage loop and crates and the Speaker Jump keep their size. 1949 m, 368 nodes, 18 gates, steepest grade 11.5 %.
  Bot laps (real Bullet): novice 85.8 s, normal 78.2 s, expert 68.5 s (boost-capped), Amp Cut 76.3 s, Backstage Cut 75.7 s, 0 recoveries; the Backstage Cut fork gate moved 15 m ahead of the corridor
  mouth, so a normal driver no longer drifts into the corridor by accident. The pit lane is infrastructure only (no speed limit, stops, service or AI use): it leaves the road after the Speaker Jump landing,
  loops outside the finale U-turn and runs up the west side of the start straight past ten numbered service bays (276 m, 8 m wide, 1.26 times the racing line it replaces), then merges before the arena
  sweep; the gates it crosses (18, finish, 2) carry a lateral span so a lap through it counts once and a reverse run, a skipped gate or a wall cut earns nothing; closed pit walls and sealed barrier
  mouths; named hooks (entry, speed zone start / end, lane begin / end, ten bay positions with service zones, timing line, merge, exit), AI pit line shaped like a route, 8 pit respawns. 32 new original `iron-pit-*`
  kit modules (Blender masters and GLBs), a painted floor with bay numbers (the shared floor painter now draws multi-digit numbers), a restaggered stand behind the pit. Shared code: the pit-lane data
  builder moved to `tools/asset_import/pit_data.py` (Razorline Riot's generated data is byte-identical), barrier sealing for pit openings is opt-in. Tooling: `./tools/defold pit-probe --track iron_chorus`
  (11 real-engine scenarios incl. a four-kart convoy), `pit-gamepad-probe`, `tests/iron_chorus_pit.lua`, `tests/iron_chorus_exploit.lua`, `capture.py --showcase 8` (top-down). Keep the Groove is now 24200 Riff Score,
  `record_layout` 5 parks the old Iron Chorus times.
- Razorline Riot Round 5 (final polish, validation and freeze; no new content): the Catwalk Cut is only announced once a kart is on its narrow deck (`confirm_gate`), so bots and humans that drive the safe loop no longer trigger a shortcut attempt, its cue and a `deck` failure at the shared mouth (16 failures per AI race before, 0 now); the painted pit-lane floor no longer z-fights with the racing road; the jump probe measures the risk / reward in seconds (a clean jump saves 2.2 s, a deliberate fall costs at least 2.3 s), a gate-level anti-exploit test covers the finish line in the lane, and controller trials drive Knife Alley and the jump through a virtual gamepad. Razorline Riot is marked final / frozen (docs/worlds/razorline-riot.md).
- Razorline Riot Round 4, the **pit lane** ("Underground Riot Service Area"): a service lane that leaves the Riot Finale before the last chicane, loops outside the last corner, runs beside the start
  straight past six service bays and merges back before the Riot Kicker. Infrastructure only: no speed limit, stops, service or AI use yet, but a complete foundation for them: a clear PIT ENTRY gantry and
  orange-edged mouth, a PIT EXIT gantry and merge, named hooks (entry, speed zone start / end, six bay positions, timing line, exit), service zones, AI-pit-line-shaped centre line, respawns inside the lane.
  The lane shares the race checkpoints (gates 22, 23, 24, finish, 2 carry a lateral span), so a lap through it counts exactly once and a reverse run, a skipped gate or a wall cut earns nothing; it is 18 % longer
  than the racing line and costs about 9 s over the same stretch by geometry alone. 29 new original kit modules (steel pit wall with a hazard band, LED strip and catch fence; three equipment variants of an open
  workshop bay with fascia, trusses, tool cabinets, tyre racks, hoist and loft; numbered bay signs; entry / exit gantries; overhead service trusses; a crew platform with a strategy desk; masts, carts, cases, tyre
  stacks, signs and three static crew figures), a painted floor (centre dashes, numbered service boxes, chevrons, the finish line across the lane) and scaffold crowd towers outside. The crowd and stands of the track side
  stay; the pit side of the arena is the service area. Tooling: `./tools/defold pit-probe` (10 real-engine scenarios), `tests/razorline_pit.lua`, `tests/test_pitlane.py`, `tools/validation/pitlane.py`, the lap probe
  profile `pit:<laps>`, `racing.review_route=riot_pit:<metres>`. The racing line, every gate, hazard, route and pace band are unchanged.
- Razorline Riot Polish 3: the Catwalk Cut is now a real risk / reward shortcut with a **risk jump** over a machinery pit (SHORTCUT gate, climb, ramp, a 22 m gap with
  fire, wrecked conveyors and a crane with hanging loads, a landing platform and a descent; 5.8 m wide deck, about 17 m/s needed at the lip; it grants no checkpoint credit
  and pays once per lap). The grandstands and the Knife Alley platform have a new crowd of individual fans (14 poses, 8 hair / headwear styles, flags, phones, flares),
  the Core Pit roof carries chain and ballast rigs, and the near-black share of the kit fell from 26 % to 4 % (an early colour-space bug that made the new modules too dark was found and fixed). 12 new kit modules; the safe loop around the infield is wider.
  Tooling: `./tools/defold cut-probe`, `tests/razorline_cut.lua`, `racing.review_route`, a route may declare `ai_min_speed`; a bridge route with a route ramp may have an airborne leg.
- Razorline Riot V2 (full rebuild of the second Metal track; Iron Chorus untouched). A new 1.9 km, 371-node clockwise lap in seven sections: Riot
  Arena (RIFF RACERS gantry, scaffold stands with a packed crowd, burner pylons), Knife Alley (six rapid direction changes between riot walls), Razor Bridge
  (an 8 m raised steel deck with W-piers and A-frame arches), Core Pit (a roofed tunnel with six telegraphed hanging presses), Catwalk Cut (a narrow raised
  shortcut over the infield, Groove reward `catwalk`), a twin-ramp Riot Kicker on the start straight, Driftwall Ring (three big sweepers along a painted wall) and Riot Finale. 29 new original kit
  modules, a layered flame and a dusk sky with a moon and a gothic skyline. Bot laps (engine): normal 77.95 s, expert 69.47 s, 0 recoveries; pace
  bands, challenges (`dive_deep` now asks for the Catwalk, `breakneck_pace` under 72 s) and `record_layout` 2 follow the new lap, so the old 45 s
  personal bests no longer block NEW BEST. Test tooling: the lap harness notes the reason of a failed route; `presentation.json` items may now
  name a `track` to be loaded by that race collection only.
- Iron Chorus V5 (final polish, validation and freeze; Iron Chorus is the frozen benchmark track for the other four). Chevron boards point into the
  bend (the glyphs were mirrored), every flame stands on a visible burner tower with the layered animated flame (12 baked torch flames and two
  ground jets replaced), the jump monoliths and landing stands stand on the terrain instead of floating, the Speaker Jump plateau has piers, speaker
  towers vary in size and heading, and the blue light at the finale no longer whites out the road. Race code: a kart bumped across a gate plane
  between two steps is now credited (in traffic it used to cost a whole lap; all tracks), and personal-best times are tied to a track layout
  revision (`record_layout`), so the 40 s lap of an old save no longer blocks NEW BEST on the 78 s circuit; additive save fields, no schema change.
  Bot laps are unchanged (normal 78.0 s, expert 63.8 s); 1.39 M triangles, 1015 colliders, 229 of 256 model components.
- Iron Chorus V4 (quality, art, layout and gameplay pass; other tracks untouched). Layout: 1.96 km with a loading spiral that carries the
  guitar bridge 13 m up and over the Amp Canyon exit, the first overpass in the game (`track.crossings`, height-aware `query.nearest`
  and gate crossing; the validator still rejects flat overlaps). Art: fan stands where every fan is a person with head, hair, torso, arms and
  legs in nine poses, a much larger Main Stage with roof truss, burners, skull pedestal and detailed rear, a varied Amp Canyon (guitar amp
  stacks, subwoofer walls with line arrays, PA towers, leaning stacks, gateway gantries), a guitar bridge you can read as a guitar, a forge with
  silos, pipe bridges, ladle crane and conveyor, a backstage with racks, cases, wagons and truss lights, a finish gantry, and layered flames
  (new `flicker` motion) on braced burner towers. Safety: shortcut corridor mouths are sealed, `tests/test_containment.py` proves the road is
  closed, and an off-track watchdog (`game/core/track/offtrack.lua`) puts a lost racer back on the road with no checkpoint credit.
  Bot laps (real Bullet): novice 85.2 s, normal 78.0 s, expert 63.8 s. Challenge calibration (Sound Barrier 70 s, Keep the Groove 23300) follows.
- Iron Chorus rebuilt from scratch as the quality benchmark for the other tracks: a 1.84 km, 344-node ring around the Main
  Stage in seven sections (Festival Arena, Amp Canyon, Guitar Bridge, Steelworks, Backstage, Speaker Jump, Main Stage Finale)
  in bright stylized daylight. New layout with elevation (guitar bridge 9 m, jump plateau 4 m), five deterministic forge presses,
  a slag belt, two walled shortcut corridors (Amp Cut, Backstage Cut with a real crate slalom), a twin-ramp Speaker Jump and 17
  checkpoints; 57 new original Blender kit assets (LED-wall Main Stage, packed stands, light masts, banners, giant guitar, forge
  walls, containers, crates and more), a daylight sky and overlay lighting. Routes `solo_bridge` and `maintenance_corridor`
  became `backstage_cut` and `amp_cut`; Iron Chorus challenges are recalibrated from real-engine bot laps. The legacy Iron Chorus
  layout generator was removed in favour of the generic track spec; the circuit model capacity is 256 and the smoke timeout 600 s.
  Bot laps (not human playtests): see `docs/worlds/iron-chorus.md`.

- Riff Runner rebuilt as the first premium stylized kart: red/white/black/orange hero design with the `01` hood
  panel, equalizer side graphic, speaker pods, gold dampers, glowing twin exhausts, a crowned bucket seat and an
  octagonal steering wheel, plus its own wider hero wheel (per-kart wheel model and radius). Mika Blaze's seat fit
  was verified across all driving clips. See `docs/riff-runner-premium-rebuild.md`.
- Refined all five kart bodies and seated drivers, shared wheels and trackside figures with
  distinct anime street silhouettes, open cockpits, lower rear wings and music-tech trim.
  Garage paint preserves seats, trim and stripes.

- Co-op lobby: Back from an unassigned device releases a lost slot instead of exiting; Continue is held 0.2 s after the last racer
  readies; an unjoined controller can no longer drive Co-op Select (it may still reclaim a lost slot there); BACK TO LOBBY plays the back
  sound; Back from the co-op Single Race world stage returns to Co-op Select, so joined devices are kept.

- Performance ratings are now Rough Mix / Solid / Electric / Showstopper / Chart Topper, so they no longer share names with the Race Difficulties.
  Saves stay compatible (old stored ratings keep their order).
- The finish coast before results is 1.9 s (was 1.2 s) so the finish card can play in full.
- Garage header shows Fans with thousands separators and `rewards owned / total`; kart colors and trails show a swatch.

- Public channels disable developer boot paths, shortcuts, cheats and debug overlays.
- HTML5 starts music through the browser's first user interaction.

### Known issues

- Real Windows QA, physical controller QA and Ubuntu 22.04 baseline hardware QA
  remain required before claiming public support. See the platform matrix.
- Browser save persistence depends on available storage and a stable hosting origin.
- Firefox audio after reload requires a click inside the game; Enter alone did not
  activate sound in the tested browser.
- Fullscreen coverage on a scaled X11 desktop remains unverified; physical-mode
  activation passed. Other display modes need the maintained platform checks.

Existing demo content: Metal World 1 — Iron Chorus, Razorline Riot, Cathedral of Ash,
Machine Reign and Frostfire Run. This release engineering change does not claim
those existing tracks as newly implemented gameplay.
