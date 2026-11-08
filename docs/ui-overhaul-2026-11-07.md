# UI/UX overhaul pass, 2026-11-07

Request: bring every screen, game phase, interaction and feedback system to one coherent indie-arcade-racing level, with Steam Deck
(1280 x 800) as the smallest reference. This document records the audit, what was changed, what was verified and what is open.
Rules that apply from now on are in [ui-design-system.md](ui-design-system.md).

## 1. Audit result: the project was not a prototype collection

The audit read the repository, not the brief. Five documented UI iterations ([first](ui-first-iteration.md) ... [fifth](ui-fifth-iteration.md)),
the championship show ([championship-ui-overhaul.md](championship-ui-overhaul.md)), the career screens and a native HUD already existed, and
the complete screen inventory of 2026-11-03 is in [ui-ux-audit-inventory.md](ui-ux-audit-inventory.md). Nothing was rewritten. Brief section by section:

| Brief section | State found | Done in this pass |
|---|---|---|
| 2 Display (1280x800 reference, safe areas, central scaling) | FIT canvas 1280x720 + `common/frame.lua` bounds, HUD safe margins 52/38, tests at 1280x800 and 6 other sizes | **Text floor of 18 units enforced centrally** (about 100 literals were 9-17); native captures at 1280x800, 1920x1080, 2560x1440 |
| 3 Design system | Core tokens, theme layer, buttons, skins, icons | Written down in one place: [ui-design-system.md](ui-design-system.md) |
| 4 Menus | Intro, title, main menu, track/world select, difficulty (5 tiers), assists, settings (6 categories), controls, credits, pause with confirmations, loading, reconnect, co-op lobby/select, championship setup/standings/ceremony, career | Text floor and fitting fixes on all of them (career stats, lineup subtitle, co-op copy, controls legend, credits rows) |
| 5 HUD | Position, lap, speed, times, rivals, weather/road, Groove, pit, guidance, countdown, finish card, callouts; readable in rain/snow | New **rivalry callout** (AI racer's grudge against you); HUD labels floored at 18 units. No minimap exists and none was added (the brief asked only "if present") |
| 6 Results | Solo: results, performance, what's next with finalized data; championship: 12-driver classification with DNF/DSQ | See 7 |
| 7 Podium / race finish | 3D championship ceremony (7 own models, trophy lift) but **no finale for a Quick Race** | New **PODIUM page** (below) |
| 8 Interaction | Keyboard/mouse/gamepad, device-aware prompts, remapping, safe quit confirmations | New **REDUCED MOTION** option; verified key navigation of the new page |
| 9 Audio/animation | UI cue bank, staged reveals, focus pulses | Podium reuses the registered `reveal`/`trophy` cues; reduced motion applies to all clock-derived animation |
| 10 Architecture | Shared helpers, node budgets | No new engine, no new texture, no `game.project` change; podium 130-170 nodes |
| 11 QA | Many native probes | See section 4 |

## 2. Changes

**Type floor (18 units).** `tokens.type.min`; `view.text`, `skin.display`, `controls.fit` (shrink, then cut with `...`), `results/layout.fit`,
`hud/ui.put` enforce it where text is created; about 100 literal sizes were rewritten; `tests/test_ui_type_scale.py` guards the source.
Layout fixes that the larger text exposed: career stat labels (TITLES / WINS / PODIUMS), championship lineup subtitle, co-op card copy
(`DEVICE READY`, `NEEDS A PAD`, `BOTH MUST BE READY`), controls legend, credits row spacing, championship driver bio line pitch.

**Reduced motion.** New `accessibility.reduced_motion` preference (last accessibility row; default off; survives reset rules like the other
toggles). `common/motion.lua` gains `set_reduced` and `travel`; while set, every `seg` window is an 80 ms linear fade and slides vanish.
`common/calm.lua` joins it with REDUCED STAGE FLASHES for ambience (title/menu haze, confetti, spotlights, podium camera).

**Quick Race PODIUM page.** First page of a finalized solo race, cycle podium -> results -> performance -> next -> podium
(`ui/results/podium.lua`, pure data in `results/model.lua`). Real top three of the finalized standings with portraits, karts, times and gaps to the
winner, the winner's trophy and spotlight, a framed line about your own race (`YOUR FINISH 7TH   3:54.700   +10.200 BEHIND THE WINNER` /
`YOU DID NOT FINISH`), the crowd line, confetti only if you stood on the podium and never in calm mode. Only finished racers can stand on it; a DNF
leaves its slot empty. Confirm/Back skip the 1.75 s reveal; all exits (Race Again first) work after the 0.3 s guard; choosing PODIUM again replays it.
Championship races keep their own classification page. Details: [results.md](results.md).

**HUD rivalry callout.** `rivalry_change` (level 3-5 against the player) and `rivalry_resolved` on the race bus become a main-lane callout
(`<NAME>` / `IS NOW A RIVAL`, `HOLDS A GRUDGE`, `WANTS PAYBACK`) and a quiet info line (`<NAME> CALMS DOWN`). Read-only; the rivalry core was
not touched (its uncommitted work in the tree belongs to someone else and is unchanged). Details: [hud.md](hud.md).

**Probe repairs.** `hud_shots_probe.to_race` waited for nothing between two presses and lost the second press inside the guarded 0.2 s departure;
it now waits for the track stage. New probe cases: `results-shots --cases podium_*`, HUD preview scenario `rivalry`.

## 3. Deliberate decisions

* **GUI podium, not the 3D ceremony, for Quick Race.** The race proxy must stay loaded behind Results so Race Again restarts in place, and the loader
  keeps exactly one proxy resident, so the championship `show.collection` cannot be shown at the same time. Portraits come from the shared
  identity atlas; the five drivers without an own approved 3D model keep the project's neutral `3D MODEL PENDING` treatment (never another
  character's face). The 3D podium, driver models and trophy lift remain the championship finale.
* **No minimap, no menu UI-scale option, no Quick Race driver selection.** The first is only "if present"; the second is covered by the FIT
  canvas plus the 18-unit floor and the existing HUD scale; the third was removed with the Garage on 2026-10-23 and re-adding it is a product decision.
* `game.project` is unchanged (fullscreen start stays).

## 4. Verification

Pure Lua (all green): `ui_accessibility` 22, `results_model` 371 (adds podium, DNF, tie, empty-field cases), `hud_model` 180 (adds rivalry
cases incl. pause and queue bound), `hud_ui` 943, `setup_model` 245, `settings_model` 62, `controls_model` 100, `pause_model` 69, `credits_ui` 52,
`select_model` 51, `shell`, `input_devices` 33, `lobby_model` 70, `lobby_router` 45, `championship_*`. Python: `tests/test_ui_type_scale.py`.
Full `./tools/validate`: see the result line at the end of this section.

Native runs (Vulkan, nested Xwayland so no key reaches the desktop, **keyboard** input via XTest; none of this is a Steam Deck or GPU-performance claim):

| Probe | Size | Result |
|---|---|---|
| `results-shots` gold, perfect | 1280x800 | pass (pages RESULTS / PERFORMANCE / WHAT'S NEXT, next-track setup, back) |
| `results-shots` podium_gold, podium_loss | 1280x800, 1920x1080 | pass incl. page cycle, replay, exits, node budget (167/154 nodes) |
| `results-shots` podium_small (5 drivers), podium_gold at 2560x1440 | 1280x800 / 2560x1440 | small field pass; 2560x1440 captured, interaction not drivable (see open) |
| `select-shots`, `setup-shots` (difficulty, assists, settings, rebuild) | 1280x800 | pass |
| `show-review` selection, standings, results, career, trophy | 1280x800 | pass (visual fixtures, synthetic series) |
| `menu-shots`, `title-shots`, `shell-shots` pause + credits + settings | 1280x800 | pass |
| `hud-shots` weather (clear, rain, snow, dark, Thunderforge rain), preview incl. rivalry | 1280x800 | pass |
| `menu-finish-smoke` | 640x360 window | **pass**: real twelve-racer race to the finish, PODIUM page, cycle through all four pages, one commit, Retry, pause, Track Select, Main Menu, persisted rewards |
| `smoke`, `input-smoke` | 1280x720 | pass (three valid laps / keyboard start, drift, boost, pause, recovery, restart) |

Probe repairs needed to get those runs: `hud_shots_probe.to_race` lost its second Return inside the guarded 0.2 s departure (now waits for the track stage).

## 5. Open

* **No physical Steam Deck test**; no frame-time claim. 1280x800 was reproduced in a window.
* `settings-smoke` fails at `tools/validation/settings_probe.py:58` (Left + Return in the binding-swap dialog does not apply). It fails identically on an
  unchanged checkout of HEAD, so it is not caused by this pass, and it ends before the accessibility step: the new REDUCED MOTION toggle is covered by the
  schema/model tests and the probe lines added for it, not by a passing native run. Worth a look: during a swap dialog the settings input path seems
  to keep treating arrow keys as binding capture.
* `coop-shots` failed waiting for `CONTROLLER 1` (the virtual pad was numbered `CONTROLLER 2` here), so co-op screens were checked only from the
  captures taken before it stopped (lobby). Physical controller families remain unverified.
* The nested-X probes cannot drive 2560x1440 (key auto-repeat on slow frames doubles a press), so that size is verified by capture only.
* The HUD rivalry callout is verified by unit tests and one preview capture; it has not been seen in a real race, and it only appears when the rivalry system
  actually escalates against the player.
* Missing assets: own 3D models/rigs for Luca Moretti, Leo Cruz, Sage Chen, Valen Koa and Imani Reed (announced owner pass); a dedicated podium
  sting/cheer sound (the page reuses `reveal`/`trophy`); kart renders for the GUI podium (karts appear by name).
* Not done on purpose: minimap, menu UI-scale option, Quick Race driver/kart selection (see section 3).
