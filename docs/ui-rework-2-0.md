# UI/UX Rework 2.0: from "working menus" to a racing-game presentation (2026-11-07)

Brief: the first overhaul (see [ui-overhaul-2026-11-07.md](ui-overhaul-2026-11-07.md)) fixed type size, motion and flows, but the character
select, the championship, the podiums and the finale still read as technical tables. This pass changes the **presentation and the
number of required steps**, not only colours. Rules that outlive this pass are in [ui-design-system.md](ui-design-system.md); the
3D stage is documented in [championship-ui-overhaul.md](championship-ui-overhaul.md) (still valid, extended here).

## 1. Audit (what was wrong, measured against the code and 1280 x 800 captures)

| # | Problem found | Where |
|---|---|---|
| 1 | The championship entry was a *driver table*: 12 text cards, five difficulty tiles and Start on one dense screen; the 3D hero covered a quarter of the picture, text lines overlapped ("LIVE 3D" over the number, genre over bio). | `championship/setup*.lua` |
| 2 | Five of twelve cards said `3D PENDING` in an empty box (the five drivers without a rig), so 40 % of the roster looked broken. | `presentation.art` |
| 3 | Nothing showed the *championship itself*: no route, no result per race, no series standing, no trophy. Progress lived on a separate Standings screen. | whole flow |
| 4 | After a race: a flat 12-row table with a portrait strip. No podium, no real drivers, no celebration. Standings and the final ceremony were further mandatory stations (up to four screens after race five). | `race_results.lua`, `standings.lua` |
| 5 | The 3D ceremony existed but was dark and small: unlit steps, name plates on top of the actors, a classification panel that covered the third place, one trophy the size of a fist, no difference between "you are champion" and "somebody else is". | `ceremony.lua` |
| 6 | Steps: Main Menu -> Championship -> Start (2 inputs, fine) but then Race -> Results -> (Standings) -> Next Race, and after the last race Results -> Final table -> Standings -> Watch podium -> Ceremony -> classification -> Career. | flow |
| 7 | Quick Race results are a GUI podium page (portraits, no stage). | `results/podium.lua` |

## 2. What changed

### 2.1 Shared stage kit (`ui/stage/`, one visual language)
`shade` (edge scrims), `beams` (additive spotlight shafts that sweep), `crowd` (foreground audience with swaying light sticks),
`confetti` (three depth layers), `fireworks` (radial bursts). All of it is generated GUI nodes (no new texture, no asset), driven only by the
view clock, and switched off by *Reduced stage flashes / Reduced motion* (`common/calm`). The hub, the driver select, the race finish and the finale use
it, so they read as one show.

### 2.2 Driver select (`championship/driver_select.lua`, `presentation/select_scene.lua`)
* 4 x 3 grid of all twelve drivers (portrait, number, name, accent bar in the driver's colour). Moving the focus switches the driver **at once**
  (3D rig pops in, own kart pops in, stage lights take the driver's colour); no dialog. A confirms and returns to the hub; B returns with the previous driver.
* Big name, role ("The Headliner"), music genre, kart name, rival style (the character's archetype). Arcade handling is identical for every
  driver, so no stat bars imply otherwise.
* The seven drivers with an approved rig stand on the stage as live 3D; the six with their *own* registered kart stand next to it
  (`presentation/kart_preview.lua`, `kart_catalog.lua` generated from `racers.json`). A driver whose registered kart is a placeholder gets no 3D kart and the
  text says `(placeholder)`.
* **Luca Moretti, Leo Cruz, Sage Chen, Valen Koa, Imani Reed** (no integrated rig yet) are shown from their approved hero concept art: transparent
  cut-outs made from `~/Downloads/Drivers/<id>/character/hero.png` by `tools/asset_import/concept_cutouts.py` (backdrop removed by connected
  flood fill, nothing redrawn), registered with source hashes in `assets/processed/presentation/manifest.json`, shown as a standee on the stage
  and labelled `CONCEPT ART / 3D MODEL IN PRODUCTION`. They also replace the old `3D PENDING` boxes in every portrait slot (standings, tables, plates).

### 2.3 Championship hub (`championship/hub.lua`, `hub_model.lua`, `hub_card.lua`, `hub_route.lua`)
One screen: world title, the chosen driver (card with portrait, role, genre, kart, style), difficulty as **one** left/right control, the five-race route
(real track pictures, a DONE word and your real place and points per driven race, `NEXT RACE` highlighted, `LATER` dimmed), the series standing
(UI sprint 2, package 08: a card top right with your place of twelve, your points, the leader and the gap, one pip per race driven), and one big primary action.
The 3D stage shows the giant trophy on the winner's step, your driver and your kart.

| State | Card (top right) | Primary action | Secondary |
|---|---|---|---|
| No series | none | `START CHAMPIONSHIP` (focus starts here; one press) | Back |
| Series running | `SERIES STANDING / 2 OF 5 RACES DONE`, `3RD  33 PTS`, `LEADER TEX RIVERS / 41 PTS / 8 BEHIND` (none before the first race is finished) | `CONTINUE CHAMPIONSHIP` (`RACE 3 OF 5 / CATHEDRAL CIRCUIT`); driver and difficulty are shown as locked | Standings, New championship (asks first), Back |
| Series complete, finale not watched yet | `FINAL STANDING / 5 RACES`, place, points, `YOU ARE THE CHAMPION` or the champion | `WATCH THE FINALE` | Final standings, New championship, Back |
| Series complete, finale watched | the same | `START NEW CHAMPIONSHIP` | Watch the finale, Final standings, Back |
| Saved series that cannot be continued (track list changed, a driver gone) | warning: `THIS SERIES CAN'T BE CONTINUED`, the reason, your standing kept; the route shows the series as driven and puts the rest `ON HOLD` | `START NEW CHAMPIONSHIP` (asks first: `Replace saved progress?`), driver and difficulty free | Standings (its page says `SERIES ON HOLD`, the stage card `ON HOLD`, and the primary action is `CHAMPIONSHIP HUB`, not `NEXT RACE`), Back |
| Saved series that cannot be read (kept as recovery data by the loader) | warning: `THE SAVED SERIES CAN'T BE READ`, career and trophies are safe | `START CHAMPIONSHIP` (asks first: `Replace damaged progress?`) | Back |

Nothing on the hub writes the profile: the notices and the card read `rules.table`, `rules.movements` and `championships.recovery` as they are (`tests/championship_hub.lua`
compares the whole profile before and after building every state). Details and measurements: [engineering/ui-ux-sprint-2/07-menu-improvements.md](engineering/ui-ux-sprint-2/07-menu-improvements.md) Part F.

There is no separate driver page in the way: the driver is already chosen (last used, or the running series' driver) and the select is an optional detour.
The route order and the points rules are read from the existing championship configuration (`foundation/championships`, `core/championship/rules`);
nothing was hard-coded.

### 2.4 Race finish = podium + result + next race (`championship/finish.lua`, `finish_model.lua`)
When a championship race is classified the race proxy is replaced by the 3D stage (`flow.podium`, `results_flow`): the real top three finishers
stand on gold/silver/bronze steps (own rigs; concept-art standees for the five without rig), staged reveal 3rd -> 2nd -> 1st, camera sweep, light pools,
audience, confetti when you are on the podium. Left column: who won the race, then **your** race (place, time, points gained, series position and movement).
Plates hang on the real step fronts. Buttons: **NEXT RACE** (focus), `FULL RESULTS` (a same-screen overlay with the race classification and the championship table
side by side), `PERFORMANCE`. After race five the primary action is `CHAMPIONSHIP FINALE`. Confirm/Back skip the reveal once; everything stays reachable.
UI sprint 2, package 12: the card says in three lines what the race did to the series (points of the race, `SERIES #7 / 21 PTS`, and the distance `LEADING BY 13 PTS` /
`49 PTS BEHIND 1ST` / `TIED …`, read from the series table), a change of place has its own line (`UP 2 FROM #6`), the footer names only keys that act, and a mashed Confirm
(taps closer than 0.4 s) can no longer start the next race before the card is visible (`focus.mashed`); a championship page opens on its first action.
The strongest falling-out the player had in the race hangs under the card as `RIVAL: JAX MONROE` / `2 PLACES AHEAD` (read from the live rivalry record when the result is frozen, display only: it is not part of the saved result).
UI sprint 2, package 13: a close finish of the podium is named on a plate above it - `PHOTO FINISH` (the two finishers less than 0.05 s apart) or `RACE TO THE LINE` (less than 0.4 s) with the margin (`WIN BY 0.031 S`, `2ND PLACE BY 0.020 S`) - using the limits and words of the Riff Rewind highlight, and one soft stage-light flash when the better of the two appears (none with REDUCED STAGE FLASHES / REDUCED MOTION or after a skip). Coming back from `SAVED HIGHLIGHTS` is a replay: the show is not played again. In the finale the three name plates keep one plate of distance in the wide shot, and mashed Esc / Enter skips the show once.
Race winner and series champion are never mixed: the race view reads `result.standings`, the finale reads `rules.table(run)`.

### 2.4b Quick Race finish (same screen, quick mode)
A Quick Race ends on the same 3D podium: real top three, your own race, trophy/new best/unlocked track/Fans from the results model, and the unchanged exit row
(`RACE AGAIN`, `DIFFICULTY`, `TRACK SELECT`, `NEXT TRACK`, `RESULTS` details, `MAIN MENU`). `FULL RESULTS` shows the classification only. `SAVED HIGHLIGHTS` below it opens the Riff Rewind library; Back returns to the same finish (a championship race and co-op do not offer it).

### 2.5 Championship finale (`championship/ceremony.lua`, `ceremony_model.lua`, `presentation/podium_scene.lua`)
Three acts: (1) a giant rotating trophy under searchlights with `AND THE WORLD CHAMPION IS...`; (2) the trophy leaves, the camera cranes out, third and second place
appear, then the champion; (3) the champion lifts the trophy, push-in, confetti, six firework bursts, audience. Title, name, points and wins come from the series table.
If you did not win: the same show with the real champion plus your own verdict card (`4TH / 65 PTS / 55 PTS BEHIND`), and if you are outside the podium
your driver stands apart in front of the stage. `RECAP & STANDINGS` (Tab / Y / RB, UI sprint 2 package 15) overlays the 12-row table beside the recap of the five stages (winner of each race, your own finish and points, your season, the state of the world's trophy; `ceremony_model.stages` / `trophy`); `CONTINUE` returns to the hub, `MY RACING CAREER` opens the trophy room.

### 2.6 Steps (the numbers the brief asks for)
| Path | Before | Now |
|---|---|---|
| Main menu -> first race (driver already chosen) | 2 inputs (Championship, Start) | 2 inputs, but the hub shows route, driver, difficulty and standing |
| Main menu -> running series -> race | 1 input (Continue Championship) | 1 input (unchanged) |
| Race end -> next race | 1 press, on a flat table (podium and standings optional but separate screens) | 1 press, on the podium screen; tables open in place |
| Race five end -> finale | Results -> Final table -> Standings -> Watch podium (4 screens) | Finish -> Finale (1 screen change, 1 press) |
| Finale -> next action | Classification overlay -> Career | Continue (hub) or Career, tables in place |
| Re-picking the driver or difficulty between races | not required | not required (locked per series) |

## 3. Architecture notes
* One proxy at a time is unchanged. The race proxy is released when a **solo** race is classified (`results_flow` sets `state.podium`, then `flow.podium` swaps the proxy).
  Race Again after the swap loads the same track through the normal launch (`flow.command("retry")`), so it passes the loading screen and the 1.2 s landmark shot instead of
  restarting in place. Co-op keeps its GUI pages and the resident proxy. The GUI podium page stays as the fixture/fallback when no `state.podium` exists (results-shots probes).
* `state.podium` (set by `flow.podium` from `stage_data.race`) tells the presentation scene which occupants to build; the finale builds from the series table.
* The GUI plates, concept standees and the 3D camera share the pure functions in `presentation/podium.lua` / `select_view.lua` (`project`, `camera`, `REST`);
  `tests/championship_finish.lua` pins that the plates fit and never overlap.
* Clips: the rigs' `victory_small`, `defeat` and `garage_idle` are *seated* (kart pose) and look wrong on a podium. The stage uses the standing set
  (`stand_idle`, `victory_stand`, `victory_stand_hold`); a dejected player stands apart, idle played slowly and turned away. A true standing defeat clip needs new authoring in Blender (open).
* New dev switches (development builds only): `racing.show_hold=<s>` freezes the show at a scene time, `racing.show_clip=<clip>` overrides the podium clip, `SHOW_T` log lines carry the scene clock.

## 3b. Stage and trophy rework (2026-11-08, live Blender MCP)

The owner asked for a better stage and trophy; drivers and karts were left untouched on purpose (they are being rebuilt). Both props were modelled directly in the live Blender session
(master `assets/blender/championship-stage-v2.blend`, 360 KB; the old `championship-presentation.blend` is unchanged), exported with the project settings
(`export_vertex_color='NAME'`, no UVs, one `Surface` material, alpha = surface code) and read back with `tools/render_audit/glb_info.py`.

| | Before | Now |
|---|---|---|
| Stage | one slab, three plain boxes, flat bars, 1,714 tris | vinyl-record stage floor (grooves, steel rim, cyan/pink glow ring, dashed lane lines, chequered strip); chamfered podium steps with a footing, lit frame on the standing surface and a framed numeral panel; sunburst backdrop with a halo ring, steel frame and LED lines; segmented LED equalizer with peak markers; two truss towers and a header truss with seven aimed spot fixtures; two PA stacks with woofers; 9,076 tris |
| Trophy | funnel cup with stepped handles, 1,224 tris | goblet with a plinth and glowing ring, stem knob and bead ring, chequered-flag band, bowl with a lip, bezier handles with rivets, an equalizer-in-a-shield emblem on both faces; 3,180 tris; the same stem origin, height and grip offset |

Contract kept: footprint, step top heights, step x positions, plate anchors and the camera framing in `presentation/podium.lua` did not change, so no Lua layout code was touched. Surface codes:
emissive 0 (LEDs, glow rings, lenses, numerals), metal .5 (gold, steel, rims), matte 1 (navy panels, cabinets, rubber). Faces were audited for orientation after a first export showed floor rings and backdrop rays facing
away (fixed in the master, not hidden by double-sided rendering). All seven rigs were rendered as champion with the new trophy (hand attachment holds); the lifted trophy is scaled 1.35 because 1.6 touched the header truss for the tall Kira. Re-verified after the swap: `./tools/validate` (Lua + 277 Python tests), build, smoke, input-smoke, menu-finish-smoke, show-input and championship-ui-smoke (keyboard) all pass; the five-race native run was **not** repeated after the asset swap (no flow code changed). **Not verified:** frame time with the heavier stage on target hardware (software-rendered captures only).

## 4. Verification (2026-11-07/08)

All native runs: Defold 1.14.0 debug engine, Vulkan, nested Xwayland (no key reaches the desktop), software or iGPU rendering. **None of this is a Steam Deck measurement or a frame-time claim.**

| Check | Result |
|---|---|
| `./tools/validate` (Lua phase: 411 files, all tracks, AI, championship, results, UI models incl. new `championship_hub` 59, `championship_finish` 76, `championship_setup` 78 assertions) | PASS |
| Python phase with the QA interpreter (`.cache/ui-qa`), 277 tests incl. a new concept-art cut-out test | OK (one test had to be adapted: it assumed every folder under `presentation/` is a rig; it now requires the seven rig folders explicitly) |
| `./tools/defold build`, `smoke`, `input-smoke` | PASS |
| `menu-finish-smoke`: a real twelve-racer race ends on the new 3D podium, details cycle, one result commit, Race Again (reload), pause, Track Select, Main Menu, persisted rewards | PASS |
| `championship-smoke` (native, five real races, restart after race two, real classification per race, finale, career) | PASS: 12 real results each; player Mika 5th with 54 points, champion Valen Koa (no rig, shown as concept-art standee) |
| `championship-formats` (five difficulties, 12 drivers, ten-world save capacity) | PASS |
| `championship-ui-smoke`, 1280 x 800, **keyboard + virtual gamepad (uinput)**: hub, driver select, five difficulties, one-press start, resume, standings, restart confirm, career | PASS |
| `show-input`, keyboard + virtual gamepad: skip, tables overlay, career, trophies, immutable data, next race from the finish screen | PASS |
| Captures 1280 x 800 (all eight required screens), 1280 x 720, 1920 x 1080, plus 640 x 360 alignment check | see `~/Downloads/Riff Racers/UI-Rework-2-0/` |
| Node budget (1024): hub 234, race finish 398, finale 430 | within budget |

Number of required inputs, measured by the probes: hub with chosen driver -> race = **1** (Start/Continue); race finish -> next race = **1**; after race five -> finale = **1**.

## 5. Not verified / open (honest list)

* **No physical Steam Deck and no physical controller.** 1280 x 800 is a window; gamepad input is a virtual uinput pad. Controller families and rumble are untested.
* **No frame-time or GPU-load measurement** of the new scenes (the finale has 430 GUI nodes, a crowd, confetti and fireworks on top of the 3D stage).
* **Audio was muted in every run.** The finale and the finish use the existing licensed cues and music hooks (`victory` / `results`); no new music or sting was produced, and the audible result was not checked.
* **Blender MCP was not connected during the first pass**; in the follow-up (2026-11-08) it was, and the **stage and trophy were rebuilt** (section 3b). Drivers and karts are unchanged on purpose. The audience is still GUI silhouettes, not 3D. Consequences:
  * no standing *defeat* clip exists (the rigs' defeat clips are seated). A dejected player stands apart in a slowed, turned idle pose; a real clip needs authoring in Blender;
  * five drivers still have no rig (Luca, Leo, Sage, Valen, Imani) and six have no own kart (those five and Jax): concept-art standees and `(placeholder)` kart labels document this honestly;
  * the winner-of-the-race animation uses the original `victory_stand` clips only.
* The *won championship* and the Quick Race podium at 1280 x 800 were captured from synthetic fixtures (real modules, constructed results); the real runs verified the *lost* case at full length and the Quick Race flow at 640 x 360.
* Rough edges seen in the captures: confetti can overlap the left card; the halo ring of the stage backdrop passes behind the name block of the driver select (a scrim keeps the text legible). Fixed in the follow-up: the kart is no longer cut by the frame edge and `CONCEPT ART` has its own line on the plates. **Correction (UI sprint 2, package 05, 2026-11-14):** with the twelve own karts the kart *was* cut by the right edge again (-16 to -73 px at 1280 x 720, measured); each kart is now placed from its own model bounds (`select_view.fit`), see `docs/engineering/ui-ux-sprint-2/07-menu-improvements.md` Part C.
* Not re-run in this pass: `coop-shots`, `settings-smoke` (known failure from before this pass, see ui-overhaul-2026-11-07.md), `hud-shots`. Co-op results keep their GUI pages and were not touched.
* Quick Race still has no driver selection (product decision, unchanged). Only the Metal world exists, so per-world accents beyond Metal are untested.

## 6. Files

New: `game/ui/stage/*`, `game/ui/presentation/{podium,podium_scene,select_scene,select_view,kart_preview,kart_catalog,palette,concept}.lua`, `presentation/concept.atlas`,
`presentation/karts/*`, `game/ui/championship/{hub,hub_model,hub_card,hub_route,driver_select,driver_info,finish,finish_model,finish_card,finish_tables,ceremony_model,stage_data}.lua`,
`tools/asset_import/concept_cutouts.py`, `assets/processed/presentation/concept/*`, `tests/championship_{hub,finish}.lua`.
Rewritten: `championship/{setup,ceremony}.lua`, `presentation/scene.script`. Removed: `championship/{race_results,ceremony_final,setup_cards,setup_hero,setup_model}.lua`.
Changed: `app/{flow,championship_flow,results_flow,results_nav,championship_probe,show_review_probe,results_probe}.lua`, `ui/results/screen.lua`, `ui/shell.gui`,
`tools/asset_import/show_presentation.py` (generates kart parts + catalog and the standing clip sets), probes under `tools/validation/`.
Older text in [championship-ui-overhaul.md](championship-ui-overhaul.md) that mentions the removed modules describes the previous iteration.
