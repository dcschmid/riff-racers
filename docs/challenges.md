# Track challenges

Generic challenge evaluation is `core/progression/challenges.lua`; per-track definitions live in `game/content/foundation/tracks.json`. New tracks need only data, without Iron Chorus conditions inside the engine.

Schema: id, display_name, description, condition, target, reward, completed, repeatable; optional min_difficulty and assists. `completed` is the definition's initial state; actual completion belongs to the profile. Reward initially contains fans. Conditions supported: position (at most target), route (route ID completed), riff_score (at least target), respawns (at most target), best_lap (strictly below target). All evaluations require the completed player's result. Route claims are the validated gameplay completion events.

Iron Chorus: First Headliner (Top 3), Take the Cut (Backstage Cut), Keep the Groove (24200 Riff Score: 75% of the measured expert three-lap score of 32331, rounded down to 100; V6 layout, 2026-10-10), Clean Set (zero respawns; the automatic off-track reset counts), Sound Barrier (lap under 70 seconds). Track pace target and rating contribution are also data. See foundation-verification.md for score calibration.

One-time challenges grant Fans once globally. Repeatable challenges grant their reward once per distinct completed race. The profile separately remembers the highest qualifying difficulty for every challenge, including later runs of already-completed one-time challenges. This powers Headliner+ all-challenge prestige without paying a challenge twice. Per-challenge assist requirements are explicit; unrestricted challenges accept all assist settings.

A new condition needs one small predicate in the engine plus validator/test coverage. Adding a definition using existing conditions needs only JSON/data generation/validation. Challenge rewards are independent from the configured race bonus for at least one new completed challenge.
