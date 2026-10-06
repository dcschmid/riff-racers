# Riff Score

Riff Score is driving style, separate from placement rewards, bonuses, Fans, difficulty and championship points. Editable data lives in `game/content/foundation/scoring.json`; run `./tools/assets data` after edits. Runtime modules are `core/scoring/score.lua`, `events.lua` and `racecraft.lua`.

Events: drift, perfect_drift, jump, airtime, clean_landing, overtake, near_miss, boost_chain, solo_route, shortcut and amplify_action. Each defines ID, base points, cooldown and minimum speed. Drift is awarded on release; tier 3 uses perfect drift. Airtime requires an authored ramp. Clean/perfect authored landing strips qualify. Route-to-score mapping is configuration. Boost chains require different sources within the configured window. Amplify must consume real Groove through the existing interface.

Style levels are x1 / x1.2 / x1.5 / x2 / x3 after 0 / 2 / 5 / 9 / 15 accepted actions. An event uses the current multiplier, then advances it. Significant collisions lose one tier; recovery loses two. Inactivity starts decay after 15 seconds, then one tier per six seconds. Earned points are never removed.

Anti-farming checks race phase, finish state, minimum speed, forward velocity along the track, validated checkpoint interval, forward progress high-water, event progress spacing, cooldown and source claim per lap. Reverse movement, stationary drift, repeated triggers and recovery cannot reset claims. Overtakes and near misses claim an opponent plus checkpoint interval. Physical contacts invalidate near misses. Routes still require their ordered directional gates; scoring grants no checkpoint credit.

Player telemetry freezes on the finish simulation step. Opponent finishing and the coast cannot add score or remove a clean-race bonus. The normal HUD shows Riff Score and Style. `racing.scoring_debug=1` prints accepted event/base/multiplier/award; normal play does not print scoring logs.

Initial ratings use score thresholds 0 / 1800 / 4000 / 7000 / 10500, calibrated against the current normal and technical bot runs. The track pace component adds up to 500 points. The tiers are **Rough Mix, Solid, Electric, Showstopper, Chart Topper**: a performance vocabulary that never reuses a Race Difficulty name (Warm-Up, Opening Act, Headliner, Encore, Legendary Set) or the Perfect Set world banner; `tests/foundation.lua` enforces it. Old saves keep their stored `best_rating` through each tier's `legacy_id`.

Bonuses are defined separately in `results.json`: fastest lap, previous personal best, clean race, no respawn, Solo completion, first shortcut discovery and at least one new challenge. Fastest lap compares all valid completed laps including DNF entrants. The first recorded race establishes a personal record without a Personal Best bonus.
