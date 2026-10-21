# Backstage Garage

The Garage is a live 3D workshop and deterministic collection hub. Four top tabs
lead to eight content slots. The catalog currently contains **34 earned rewards**,
six defaults, six existing drivers and five existing karts: **51 collection entries**.
(Since 2026-10-17 the driver list is the twelve official drivers in roster order, see [roster.md](roster.md); totals are
derived from the definitions.)
A fresh profile owns 17 entries. Existing demo roster ownership is preserved.

## Delivery record

| Requested area | Implementation |
| --- | --- |
| 1. Visual Garage | Navy workshop, cyan/magenta clipped shared surfaces, six-row swatch list, separate focus/equipped/locked/NEW states, useful detail card, next Fan reward and interactive collection tiles. Two composition and fine-polish passes completed in the engine. |
| 2. Environment | Original 3D floor, illuminated turntable, workshop cabinets, monitors, speaker stacks, tires, cables, cases, truss, stage lights and mesh RIFF RACERS sign. Separate retained Blender master; no static screen replacement. |
| 3. UI files | `game/ui/garage/{screen,layout,model,copy,tabs,cards,detail,fans,stage,collection}.lua`; `game/ui/shell.gui`; shared `common/{chrome,icons,navigation}.lua`. |
| 4. Scripts | `game/core/progression/{garage,profile,rewards,reward_progress}.lua`; `game/app/controller.script` and `game/app/{flow,input_router,garage_probe}.lua`; showcase `{garage_kart,pose}.lua`, `stage.script`, `metal.collection`; `game/main/bootstrap.script`, `game/main/controls.input_binding`, `game/core/feedback/effects.lua`, `game/core/racers/view.lua`, and low-poly lighting/material. Generated factories come from `tools/asset_import/shell_assets.py`. |
| 5. Shared UI | Existing shell FIT root, setup skin/surfaces/tokens, title HUD helpers, controls, widgets, focus/hit testing, motion, transitions, glow, audio and device navigation. No second UI framework. |
| 6. Catalog | `game/content/foundation/garage.json` owns categories/slots/defaults/result labels; `rewards.json` owns stable reward IDs, unlock IDs, condition, category/subcategory, blurb, style tier, color, preview/asset reference, compatibility and sort order. Generated Lua is rebuilt with `./tools/assets data`. |
| 7. Existing unlocks | All five original reward IDs and conditions survive. Stored ownership is never revoked. Original Chorus Orange, Chorus Cyan, Rising Fan and both titles remain usable and equipped. |
| 8. New categories | Kart bodies, drivers, paints, cosmetic rim finishes, drift trails, boost colors, titles and badges. Totals are derived from actual definitions. |
| 9. Requirements | Exact Fan, track, difficulty, challenge, podium-world and Gold-world requirements are generated from the same structured rules that grant rewards. Tables below enumerate every current rule. |
| 10. Fan track | Eighteen milestones, 500–15,000 Fans. Next reward, current/target and progress are prominent. Fans are cumulative and never spent. |
| 11. Track/trophy track | Track wins, existing Iron Chorus challenges/difficulties, every-world-track podiums, and Gold on every world track. Existing Results reward cards and Main Menu NEW indicators consume these rewards. |
| 12. Save compatibility | Schema remains 4. Additive sanitized `garage_loadouts[kart_id]` imports old equipped cosmetics for the selected kart. Unknown string IDs and future loadout slots survive. Existing backup/future-version/read-only protection remains intact. |
| 13. Preview | Selected rows produce transient `state.garage_preview`; locked colors, rims, effects and roster entries can be inspected without equipping or saving. Leaving clears it. Runtime display objects contain models only, with no race physics/scripts. |
| 14. Equip | Owned/compatible guard, immediate visual change, shared confirm cue, check/state update, short light sweep and save. Locked equip is refused through keyboard, mouse and controller paths. |
| 15. Multiple karts | Actual roster IDs drive rows, factories, wheel model/radius, seat position, base stats and Solo race selection. Per-kart cosmetics restore when switching. Page Up/Down or controller Y cycles owned karts. |
| 16. Multiple drivers | Actual driver IDs, names, personality/affinity and model factories drive selection and Solo races. Six existing drivers remain available. Lists scroll beyond six rows; twelve drivers/karts require content authoring, not numbered GUI branches. |
| 17. Controller | Linux Xbox-compatible virtual-device journey passed: A/B/Start, D-pad, stick, LB/RB categories, Y kart switching, unlocked driver equip, locked refusal, focus and hot-unplug. Dynamic prompts use the active input device. Physical controller verification remains a hardware follow-up. |
| 18. Resolutions | Engine screenshots reviewed at 1280×720, 1366×768, 1024×768, 1920×1080, 2560×1440, 1920×1200 and 2560×1080. Cards use the existing FIT canvas; ultrawide space reveals more workshop. |
| 19. Performance | Workshop: one mesh/material, 27,464 triangles, 33,502 exported vertices, 1,238,040 bytes, no textures. Reuses existing shader light/shadow pools and render passes. Effect preview has at most 18 opaque sparks. Garage views peak at 396 GUI nodes; shell capacity is 1024 to accommodate deferred deletion during rebuilds and the graphics overlay. No blur or new render target. Hardware FPS/memory profiling is still required. |
| 20. Build/tests | See verification record below. |
| 21. Limits | Wheels are rim finishes, not new wheel geometry. Boost/trail rewards color the shared sparks, not bespoke flame systems. Rows use shared procedural icons/swatches; driver identity is shown by the actual central 3D model rather than portrait textures. Only Mika currently supplies an authored idle animation. |
| 22. Expansion | Add authored liveries, wheel meshes/spoilers with compatibility, original short horns, driver outfits/poses, presets and world ambience once their asset/runtime support exists. Reserved future slot IDs do not appear as fake collection totals. |

## Current rewards

### Fans

| Fans | Reward | Slot |
| ---: | --- | --- |
| 500 | Rising Fan | Badge; original rule |
| 1,000 | Riff Blue | Paint |
| 1,250 | Roadie | Title |
| 1,500 | Stage Chrome | Rim finish |
| 2,000 | Stage Magenta | Trail |
| 2,500 | Electric Violet | Paint |
| 3,000 | Blue Flame | Boost sparks |
| 3,500 | Neon Ring | Rim finish |
| 4,000 | Festival White | Paint |
| 5,000 | Molten Orange | Trail |
| 5,500 | Headliner | Title |
| 6,000 | Amp Burst | Boost sparks |
| 7,500 | Amp Forged | Rim finish |
| 8,000 | Purple Feedback | Trail |
| 10,000 | Neon Pulse | Paint |
| 11,000 | Encore | Title |
| 12,000 | Electric Feedback | Boost sparks |
| 15,000 | Midnight Chrome | Paint |

These use the existing economy unchanged: `floor((100 + placement*0.1 +
Riff*0.05 + bonus*0.025) * difficulty_multiplier)`, plus completed challenge Fans.
Difficulty multipliers remain 0.75, 1, 1.25, 1.5 and 2. As a concrete reference,
a Headliner win with 5,000 Riff and zero bonus/challenges earns 562 Fans: the first
badge arrives after one such race, Neon Pulse after about 18, and the final Fan
paint after about 27. This is an illustrative calculation, not a measured player
average; tune thresholds from playtest telemetry without revoking earned items.

### Tracks and world

| Requirement | Reward |
| --- | --- |
| Complete Iron Chorus's First Headliner challenge (Top 3) | Iron Chorus Headliner title; original |
| Finish Iron Chorus on Encore or higher | Chorus Orange paint; original |
| Win Iron Chorus on Legendary Set | Legendary Chorus title; original |
| Complete every Iron Chorus challenge on Headliner or higher | Chorus Cyan trail; original |
| Win Iron Chorus, any difficulty | Molten Rim finish |
| Win Razorline Riot, any difficulty | Amp Black paint and Golden Encore trail |
| Win Machine Reign, any difficulty | Molten Metal paint |
| Win Cathedral of Ash, any difficulty | Inferno Red paint |
| Win Frostfire Run, any difficulty | Frostfire paint |
| Earn a podium on every Heavy Metal track | Championship Rims, Heavy Metal Sparks trail, Metal Master title |
| Earn Gold on every Heavy Metal track | Stage Gold paint, Encore Sparks boost, Gold Collector badge |

World milestones reuse campaign proof from Solo or local co-op, at any difficulty.
They retain already-earned campaign milestones as the existing campaign does.
All rewards are deterministic. Rarity labels describe presentation/prestige only.
There is no currency spending, randomness, loot box or cosmetic handling bonus.

## Runtime boundaries

`core/progression/garage.lua` resolves owned selected roster IDs, compatibility,
per-kart cosmetic loadouts and real kart handling multipliers. Cosmetic paths never
mutate handling. Titles/badges and the selected driver are profile-wide; paints,
rim finishes, trails and boosts are saved per kart. Local co-op retains its existing
per-player roster assignment; its shared profile cosmetics follow the existing
co-op appearance policy.

`ui/garage/model.lua` is pure Lua. It derives rows, real counts, requirement copy,
next milestone, preview and equip permission. Rewards are sorted by catalog order.
The GUI owns focus, scroll and restrained visual feedback. Its carry preserves the
clock through rebuilds, preventing repeated entry motion and delayed selection.
Viewing an owned NEW row clears its flag when leaving that row or the Garage;
equipping clears it immediately. Startup sync grants newly added catalog rewards
already proven by old saves, so Main Menu NEW can advertise them before entering.

`ui/showcase/garage_kart.lua` spawns only the chosen body, driver and four wheels.
It changes the hierarchy only when a roster ID changes, damps color changes,
plays the available driver idle, applies a gentle turntable sway and supports
Q/E rotation without consuming navigation. Effects use the shared spark pool.
The preview lifetime is separate from race feedback. Leaving hides the hierarchy,
clears the transient preview and restores the Title/Main Menu lighting setup.

The base stat bars display actual roster `speed`, `acceleration`, `steering` and
`drift` multipliers, with numeric values. **Since 19 October 2026 every kart's multipliers are 1.00** (owner decision: all karts drive alike, the kart is a look and a
sound; `tests/racers.lua` enforces it), so every bar reads 1.00x; see [ai-pressure.md](ai-pressure.md) section 4. They change only when browsing/selecting
a different kart. Bar scale is fixed at 1.5× and clamped; the number remains exact.
Future drivers/karts need registry entries, legal asset registration, runtime
models and model-only generated factories. Future slots require their real preview
and race renderer before they become visible collection categories.

## Verification record

- Pure Garage model: 142 assertions covering ownership/conditions, old saves,
  unknown fields, preview isolation, locked guards, NEW, per-kart restoration,
  real roster counts and unchanged cosmetic stats.
- Racer view: original driver/wheel/pause/result tests plus human-only cosmetic
  rim bindings and unchanged wheel radius.
- Shared shell, devices, camera bounds, setup, Results (330 assertions), HUD,
  Pause, Settings, Controls, Credits, co-op models/router all pass.
- Python suite: 137 tests pass.
- Garage engine probe: fresh, 9,515-Fan milestone, earned item equip, real restart
  persistence, unseen/seen flags, full legacy equipment and keyboard focus/scroll.
- Controller journey passes through the actual Linux joystick driver.
- Workshop GLB structural/surface/art validation passes without warnings; source
  checksums are recorded in `assets/licenses/ASSETS.md` and credits regenerated.
- Required `./tools/validate` is blocked by concurrent Razorline freshness work.
  The latest run reports stale `razorline_riot/track.json` requiring its authored
  layout and assets to be regenerated; an earlier run reported geometry and
  landmark-source freshness. The first run reached all track/gameplay suites;
  its Garage integration failure was fixed and the affected suites pass.
  Existing Razorline work is preserved; geometry/collision consistency is not claimed.
- Native build and `./tools/defold smoke` pass: five racers complete three
  validated laps, with boost-pad crossings and ramp jump/landing checks.
- `./tools/defold input-smoke` passes actual start, acceleration, drift charge,
  release boost, pause/resume with frozen scenery, recovery and restart.
- Final Garage rerun passes fresh, 9,515-Fan milestone, earned equip and actual
  restart persistence, NEW/seen behavior, full legacy equipment and keyboard
  navigation/scroll/locked refusal. Peak view: 396 nodes.
- Final scene adjustment rechecked at 2560×1080 and 1024×768. The complete
  RIFF RACERS sign remains visible, with cards, collection and footer inside bounds.
- Generated catalogs/credits/factories match their authored inputs; registered
  workshop master/GLB checksums and changed-file whitespace checks pass.
- Task-owned screenshots, probe logs, test profiles and `.blend1` backup removed.
  Older evidence and existing track/skybox/Blender work preserved. Git status
  inspected; the workspace retains these intentional changes and concurrent work.

Probes are intentional development-only tooling, gated by `build_info.dev_config`.
QA profiles and screenshots are temporary and removed after review. No debug unlock
path was added to production. No immutable source pack, gameplay upgrade system,
external sound or unrelated Results redesign was introduced.
