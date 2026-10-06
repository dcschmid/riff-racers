# AI difficulty

AI personalities are keyed by driver ID in `game/content/foundation/personalities.json`. Difficulty remains separate in difficulties.json. Shared decision coefficients and nominal target pace live in ai.json. `core/ai/quality.lua` combines these into session AI parameters; the shared `core/ai/driver.lua` executes every driver. Existing numeric/table world AI APIs remain supported for legacy fixtures and tuning tools.

Jax is aggressive, often chooses shortcuts and makes more mistakes. Nova is precise, consistent and skilled at drift. Miles prioritizes drift and smoothness with lower aggression. Kira is balanced; Ella is stable and conservative. Repeated entrants retain the driver's personality while distinct entrant IDs vary deterministic decisions.

Quality changes steering prediction, look-ahead, corner caution, braking margin, line wobble, deterministic mistake frequency, overtake avoidance/confidence, drift execution probability, earned Amplify timing and route choice. Physics, engine acceleration, maximum speed, kart sidegrade profiles and Groove costs are shared with the player. All production AI use the same nominal authored target-speed factor (1.12); difficulty does not add engine power.

Route planning requires the expected entry checkpoint and authored entry/exit geometry. The existing route engine still validates forward ordered crossings, deck position and per-lap completion. Recovery clears the active AI route, preserving scoring/Groove route claims. Solo and Maintenance usage scale with shortcut/technical personality and selected skill.

Rubber band adjusts authored target pace only, bounded to 3% on Warm-Up, 2% Opening Act, 1.5% Headliner, 0.5% Encore and zero Legendary Set. There is no teleport or unearned boost. Deterministic seeds permit comparisons; a race's seed changes on retry. Debug runs may print resolved values through the foundation probe.

`./tools/defold foundation-smoke` runs the full 5/6/8/10/12 grid matrix with real Bullet and requires every entrant to finish three validated laps. Isolated lap probes drive the player kart with the same AI implementation and park the field; these are calibrated bots, not human playtests. See foundation-verification.md for measured evidence and limits.
