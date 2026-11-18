# Difficulty and assists

`game/content/foundation/difficulties.json` owns `racer_count`, `lap_count`,
`reward_multiplier`, display character and compound AI capabilities. Generated
Lua is refreshed by `./tools/assets data`. Headliner remains the recommended default.
`rubber_band` (0 to 1, shipped 1.0 on every row) is the strength of the AI's pack pace: how much the gap to the karts ahead and behind moves a driver's execution toward a flawless driver
of the same kart and makes the leader lift a little. 0 switches it off. See [ai-pressure.md](ai-pressure.md) section 7.
`core/race/difficulty.lua` derives the older grid/AI-count compatibility fields;
there are no separately editable counts.

| Difficulty | Racers total | Laps | Fans reward | Character |
| --- | ---: | ---: | ---: | --- |
| Warm-Up | 12 | 3 | x0.75 | FORGIVING |
| Opening Act | 12 | 5 | x1.00 | CASUAL |
| Headliner | 12 | 7 | x1.25 | RECOMMENDED |
| Encore | 12 | 9 | x1.50 | SHARP |
| Legendary Set | 12 | 11 | x2.00 | RELENTLESS |

A production race receives a session-local track view with the selected lap count.
Authored track metadata remains reusable; its legacy lap value is not production
race authority. Difficulty preview updates the track header, row captions and
panel. Track selection, reveal, HUD, pause, results, retry and championship launches
use the selected format. Total-time records are keyed by lap count; legacy records
are treated as three-lap records rather than compared with a longer race.

Track Select's meter still describes track intensity; its second line names the saved tier and
its laps ("HEADLINER  /  7 LAPS"). On Race Setup the arrow keys / D-pad select a tier and save it at
once (cards, detail block and header follow; Back keeps it); Enter / A starts the race with the focused
tier, a click only selects. Each card carries the tier's character word (`character` in
`difficulties.json`: FORGIVING, CASUAL, RECOMMENDED, SHARP, RELENTLESS). Driving Assists persist independently. Neither assist changes
AI capability or the Fans multiplier. Auto Recovery OFF disables the human stuck
timeout; mandatory out-of-world safety and AI recovery remain active. Guidance
shows the next validated checkpoint or active route.

The total grid is the same in Solo and co-op, capped by authored safe spawn capacity.
Co-op replaces two entrant slots with humans. AI roster order varies with the race
seed while human slots remain stable. Retry preserves the seed for reproducibility;
a new launch can choose another seed. The full grid uses twelve distinct driving
profiles from `racers.json.race_entries`: one per official driver ([roster.md](roster.md)),
each on the calibrated placeholder kart of its slot. Legacy five-kart calibration probes still use
`entries`; they do not configure production difficulty races.

Validation checks capability bounds and legacy-count consistency. Use
`./tools/defold foundation-smoke --difficulties warm_up,headliner,legendary_set`
for full-length real-Bullet races and `./tools/defold assists-smoke` for assist,
selection and restart persistence. See [ai-difficulty.md](ai-difficulty.md). How the field closes in and slips under pressure: [ai-pressure.md](ai-pressure.md).
