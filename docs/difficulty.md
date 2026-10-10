# Difficulty and assists

`game/content/foundation/difficulties.json` owns `racer_count`, `lap_count`,
`reward_multiplier`, display character and compound AI capabilities. Generated
Lua is refreshed by `./tools/assets data`. Headliner remains the recommended default.
`core/race/difficulty.lua` derives the older grid/AI-count compatibility fields;
there are no separately editable counts.

| Difficulty | Racers total | Laps | Fans reward | Character |
| --- | ---: | ---: | ---: | --- |
| Warm-Up | 5 | 3 | x0.75 | FORGIVING |
| Opening Act | 6 | 4 | x1.00 | CASUAL |
| Headliner | 8 | 5 | x1.25 | RECOMMENDED |
| Encore | 10 | 6 | x1.50 | SHARP |
| Legendary Set | 12 | 7 | x2.00 | RELENTLESS |

A production race receives a session-local track view with the selected lap count.
Authored track metadata remains reusable; its legacy lap value is not production
race authority. Difficulty preview updates the track header, row captions and
panel. Track selection, reveal, HUD, pause, results, retry and championship launches
use the selected format. Total-time records are keyed by lap count; legacy records
are treated as three-lap records rather than compared with a longer race.

Track Select's dots still describe track intensity. Focus previews a difficulty;
Enter commits it. Driving Assists persist independently. Neither assist changes
AI capability or the Fans multiplier. Auto Recovery OFF disables the human stuck
timeout; mandatory out-of-world safety and AI recovery remain active. Guidance
shows the next validated checkpoint or active route.

The total grid is the same in Solo and co-op, capped by authored safe spawn capacity.
Co-op replaces two entrant slots with humans. AI roster order varies with the race
seed while human slots remain stable. Retry preserves the seed for reproducibility;
a new launch can choose another seed. Repeated drivers have distinct entrant IDs
and random streams; future roster additions only need data and legal assets.

Validation checks capability bounds and legacy-count consistency. Use
`./tools/defold foundation-smoke --difficulties warm_up,headliner,legendary_set`
for full-length real-Bullet races and `./tools/defold assists-smoke` for assist,
selection and restart persistence. See [ai-difficulty.md](ai-difficulty.md).
