# Scoring, results and progression handoff — 2026-10-03

This extends the existing Defold 1.13.2 racer, checkpoint manager, event bus, shell,
Bullet bodies and native GUI. Kart handling, track geometry and rendering ownership
are preserved. New grid slots and metadata are generated from the track layout.
Foundation JSON is editable; matching Lua is generated with `./tools/assets data`.

## Implemented foundation

| Area | Delivered behavior | Reference |
| --- | --- | --- |
| Scoring implemented | Eleven configured events, five style tiers, source/lap claims, cooldowns and valid forward progress; completed scores freeze | [scoring.md](scoring.md) |
| Results flow | Finish coast, live full-field classification, scrolling standings, performance, challenges/rewards, retry and exit; confirm speeds reveals | [results.md](results.md) |
| Difficulty system | Five selectable modes; separate performance rating; configurable Fans multipliers | [difficulty.md](difficulty.md) |
| Grid size behavior | 5/6/8/10/12 entrants; capacity capped by track metadata and available spawns; repeated roster pairs have unique entrant IDs | [difficulty.md](difficulty.md) |
| AI scaling | Prediction, braking, precision, consistency, mistakes, drift, earned boost and route decisions; identical physical limits and nominal target pace across modes | [ai-difficulty.md](ai-difficulty.md) |
| AI personalities | Jax aggressive, Nova precise, Miles smooth/drift focused, Kira balanced, Ella conservative; one shared driver implementation | [ai-difficulty.md](ai-difficulty.md) |
| Driving assists | Auto Recovery and Track Guidance independently saved; no progression penalty | [difficulty.md](difficulty.md) |
| Iron Chorus challenges | Top 3, Solo Route, 6900 Riff Score, zero respawns, lap below 52 seconds; higher difficulty qualification retained | [challenges.md](challenges.md) |
| Progression | Fans from completion, placement, style, bonuses and challenges; difficulty increases race earnings | [progression.md](progression.md) |
| Rewards | Badge, titles, Encore paint and Headliner+ challenge trail; ownership schema supports future content types | [rewards.md](rewards.md) |
| Save data | Canonical version-2 profile, version-1 migration, backup, pending writes, future-version protection, overall/difficulty records | [progression.md](progression.md) |
| Championship preparation | Separate configured points and pure cumulative standings adapter; no tournament mode/UI | [results.md](results.md) |

## Validation evidence

`./tools/validate` passes: 72 foundation assertions, existing gameplay/route/lap/
roster/shell checks and 39 Python tests. Source/license hashes and generated content
remain valid. `./tools/defold build` and archived builds in every engine wrapper pass.
Actual-engine smoke passes with `--probe-timeout 420`; input-smoke and polish-smoke
pass. The longer smoke timeout accommodates CPU software rendering.

The actual-engine matrix uses fixed seeds and real Bullet. Every entrant finished
three ordered, validated laps; no recoveries were needed. `build/evidence/foundation/
matrix.json` and per-mode logs hold the evidence. These are one-seed balance samples,
not statistical difficulty guarantees. Compare fields with care because grids differ.

| Difficulty | Entrants | Total time range (s) | Mean best lap (s) | Recoveries |
| --- | ---: | ---: | ---: | ---: |
| Warm-Up | 5 | 151.000–156.833 | 50.147 | 0 |
| Opening Act | 6 | 145.250–152.833 | 47.719 | 0 |
| Headliner | 8 | 137.400–152.000 | 46.386 | 0 |
| Encore | 10 | 136.300–150.600 | 46.558 | 0 |
| Legendary Set | 12 | 134.300–151.200 | 46.712 | 0 |

Warm-Up used Maintenance; the other fields also completed Solo. Spawn pairs are at
least 2.8 m apart, exceed kart contact diameters, and pass static-road clearance checks.
The 12-entrant runtime also fits the existing scene/effect budgets and extended shadow
array. No additional physics engine or unearned boost was introduced.

Fresh isolated player-kart bot laps measured the current 1246.483 m Iron Chorus:
normal 50.77 / 49.73 / 50.95 s (1212 Riff Score), technical 45.27 / 43.80 / 45.73 s
(9252 Riff Score), both with zero respawns. The technical bot completed Solo and
Maintenance on all three laps. These measurements set Sound Barrier at 52 s and
Keep the Groove at 6900 points. Rating thresholds are 0/1800/4000/7000/10500 and
include position, style, selected bonuses and a capped track-pace component.
See `build/evidence/lap-probe.json`; these were bots driving the player kart.

The complete menu journey and Linux virtual gamepad journey pass. The finish journey
passes an actual Headliner race, standings scrolling, all result pages, retry/countdown,
unload to Track Select, process restart with the same earned Fans, and Garage equipment.
Its latest profile reload retained 1485 Fans. `./tools/defold assists-smoke` verifies
both assists OFF survive restart independently of Opening Act, then launches six
racers. Screenshots and logs are in `build/evidence/shell/`.

A native-GUI fixture with ten configured rewards also passes Garage scrolling in
both directions, selection of the last reward, and the Back action. Unlock descriptions
come from reward configuration and wrap within the existing layout.

An isolated appearance profile also loaded equipped Chorus Orange paint and Chorus
Cyan trail into a live Headliner Bullet race without script/resource errors. The
chase capture shows the orange player kart (`equipped-paint-trail.png`). Test profiles
are removed after use; these fixtures do not alter the player's normal profile.

Run virtual gamepad probes sequentially: uinput devices are visible to all running
engine processes. A concurrent gamepad probe paused other fixtures; the affected
finish and Encore runs were discarded and rerun without that device. The engine's
local web-server is unavailable on this host; fixtures do not depend on it. No script
or resource errors occurred in accepted runs.

## Known limitations

- Human full-race handling, challenge comfort, physical controllers, target-GPU
  performance and non-Linux platforms still need playtesting. Keyboard and virtual
  controller journeys verify input behavior, not physical feel.
- Initial rewards present paint, trails, titles and badges. Outfits, boost/special
  effects and new drivers/karts/tracks/worlds have ownership hooks; their new assets
  and selection/presentation adapters are future work. Starter gameplay stays available.
- Steering, drift and camera assists are deferred. Manual recovery and essential
  safety recovery remain available when automatic stuck recovery is disabled.
- Records persist overall and per difficulty; race-mode record namespaces are deferred.
  Championship and Next Race are prepared interfaces, not implemented game modes.
- Failed writes remain in memory and retry; abrupt termination before a successful
  save can lose pending progress. No cloud saves are provided.

## Safe Qwen tasks

Add challenges with existing predicates; add rewards with existing presentation types;
tune difficulty/personality coefficients; adjust position/championship points and
Fans coefficients; refine bounded GUI copy/spacing. Edit foundation JSON, regenerate
data, run validate/build and the relevant engine probe. Preserve stable IDs and sidegrades.

## Codex / Claude tasks

New challenge predicates involving checkpoint/route invariants, save schema changes,
new AI tactics, new assist algorithms, content selection adapters, new reward visual
types, track capacity/geometry changes, shader work and Championship lifecycle need
integration judgment and appropriate engine/hardware evidence.
