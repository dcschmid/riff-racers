# World Championships and Racing Career

The native shell offers Quick Race, World Championship and My Racing Career.
Identity follows the owner's final confirmation: Mika Blaze 01, Kira Pulse 02 and
all twelve stable IDs in `racers.json`. Driver biographies are presentation copy
only. No driver physics, AI traits, kart assets or roster membership change.

## Ownership and rules

`core/championship/worlds.lua` adapts existing installed `content/catalog.lua` and
`foundation/championships.json`. Metal retains its stable world ID `metal` and cup
ID `metal_world_1`, including the co-op consumer. Its five existing track IDs are
`iron_chorus`, `razorline_riot`, `cathedral_of_ash`, `machine_reign`, `frostfire_run`.
The third track keeps its catalog display name, currently Cathedral Circuit.

`foundation/results.json.championship_points` is the single scoring authority:
25,20,16,13,11,9,7,5,4,3,2,1. DNF and disqualified entries score zero. Fans, Riff
Score, fastest-lap bonuses and challenges do not contribute championship points.
The existing co-op tour consumes this same centrally configured points table.

The existing `core/race/championship.lua` API now exports shared series rules
while retaining its co-op `new/add` calls. `core/championship/rules.lua` validates a complete classification and derives the
entire twelve-driver table from final results. Sort order: points; counts of first
through twelfth places; last classified race position; stable driver ID. DNF/DSQ
has no classified finishing place for countback. Movement is neutral in race one,
then compares against the previous championship table. Entrant slot shuffling
never changes a driver's championship identity.

`core/championship/manager.lua` owns one active instance **per world**. Driver,
difficulty, ordered tracks and roster are captured at start. The existing lap
counts (3/5/7/9/11) and twelve-driver grid remain authoritative. Each instance has
a saved increasing sequence plus timestamp/world ID; each race has the stable key
`instance_id/race/index`. Retry of an unfinished race retains that key. The five
final result journals are its authoritative score data, including each DNF/DSQ.

`app/championship_flow.lua` owns shell navigation and guarded launches. The normal
scene loader, participant resolver, race simulation and input devices still own
the race. A finished championship cannot be retried from Race Results. A fresh
attempt starts through World Selection; replacing unfinished progress asks once,
with Keep Progress focused first. Different worlds' active runs are independent.

## One-screen championship setup

World Championship opens one visible setup with all twelve canonical driver
cards, a selected-driver biography and registered kart name, all five difficulty
choices, and a permanent Start action. It preselects the saved run's driver and
difficulty (or the profile defaults), so the default setup starts with one further
confirmation. With only Metal installed there is no redundant world-picker step.
Additional installed worlds expose Change World without changing series logic.

Mouse users select cards directly. Arrows/D-pad move through the four-column
roster and the difficulty row; Tab/Page Down/right bumper jumps to the next
section, Page Up/left bumper to the previous section. Confirming a driver or tier
selects it and focuses Start. Section shortcuts never require traversing twelve
cards. Continue loads the saved run with its locked choices and next uncompleted
track. Editing a prospective new setup never changes that saved run.

The visual revision uses the existing FIT canvas, four-by-three portrait grid,
large driver preview, supplied biographies and the shared setup surfaces.
Portraits are renders of the canonical registered assets, including their
registered placeholder mappings. Models and roster membership are unchanged.
The career view uses world artwork, a personal score feature and five music-note
champion trophies; per-difficulty records retain their real driver references. All controls remain on screen
at 1280×720, 1024×768 and 2560×1080; no selection scroll is required.

## Finish and persistence transaction

The existing `app/results_flow.lua` waits for actual field completion or the
existing 20-second classification deadline after the human finishes. It snapshots
real immutable engine results and explicitly marks the result finalized.
`core/results/complete.lua` validates/consumes its championship context before
awarding the existing rewards, then saves **the same canonical profile once**.
The manager requires matching instance, race index/key, track, driver, difficulty,
solo mode, full distance, twelve unique drivers and unique final positions.
Live or stale events cannot advance the run. Race Results never calculates points.

The race ledger and existing reward ledger prevent double processing. The active
instance retains all five race IDs, independently of the bounded legacy Fans
ledger. The career bucket's last completed sequence additionally protects replay
of a championship completion. Final classification, progress, career records,
Fans and campaign state share the existing atomic desktop save. A failed save
keeps a coherent in-memory result and blocks advancing to the next race until a
save retry succeeds. A failed new-instance save restores the old active run and
career attempts. Quick Race carries no championship context.

Save schema **5** adds `championships` and `career` through sequential migration
4 → 5. Existing settings, Fans, campaign, challenges, records and co-op data stay.
The existing migration backup/future-version/read-only recovery policy remains.
`core/championship/save.lua` validates classifications and rebuilds progress and
standings instead of trusting saved totals. Uncertain damaged active data is
retained in `championships.recovery`; it is never silently replayed. Starting a
replacement requires explicit confirmation. Missing installed content retains
its saved active run and personal records; it cannot be launched until restored.

## Career definitions

`core/progression/career.lua` is personal profile data, separate from the series.
Each world/difficulty bucket has bounded counters and three real attempt summaries:
best points, best finish, and first trophy win. Each summary includes instance ID,
sequence, driver, champion, final points/place, timestamp, wins/podiums and the
player's five actual race outcomes. These three records may come from different
attempts. Ties keep the existing record unless the other record criterion improves.

Total Career Points = sum of **best completed points per installed world and
difficulty**, filtered by difficulty when selected. Repeating 100 then 115 adds
115; another 90 leaves 115. Maximum per bucket is 125. Temporarily absent DLC's
records remain stored; its points rejoin automatically when installed again.

World Championships Won counts actual player championship victories across
completed attempts. Race Wins, Podium Finishes and Total Races count classified
finishes (wins/podiums) and races in **completed championships only**. Championships
Completed counts completed attempts; Championship Attempts counts successfully
saved new instances including subsequently abandoned ones. Best Championship
Finish is the smallest completed final position. A running set's points are
shown separately in world detail and do not change these completed statistics.

Trophies unlock only when the selected driver wins the final table. The first
winning instance is retained per world/difficulty, regardless of later attempts.
The detail table shows the driver for points, finish and trophy records. Legendary
Set has a distinct purple trophy panel. Trophy identity/name come from the cup
configuration; the native trophy primitive is replaceable by a future asset.

The career screen provides six filters, four main statistics, installed world
records, active progress and per-difficulty trophy detail. Championship Standings
fits all twelve drivers in one view. Ceremony presents the actual top three,
champion, points/wins, player result and earned trophy, with bounded GUI spotlights
and confetti. Records are already atomically saved before the ceremony, so closing
the game during the animation cannot lose a championship.

## Adding worlds and future series

1. Install/register the real world, five tracks and race proxies through the
   existing content pipeline; do not add dummy planned tracks/worlds.
2. Add one enabled championship definition for its stable world ID to
   `foundation/championships.json`, with name, five existing `races`, points key,
   `trophy_id`, `trophy_name` and genre. The validator rejects multiple enabled
   championships for one world, missing trophies and a non-five-race set.
3. Run `./tools/assets data`, validate/build and perform native race verification.

No central manager or career change is needed for worlds 02–10. Only installed
worlds are selectable. Existing world/cup/driver/difficulty IDs must not be reused
for different content. Ten worlds fit two columns of five career/world entries.

Grand Championship is deliberately unavailable. The reusable pure classification,
countback and table rules operate on a real ordered series, not personal bests.
A future Grand mode must own its own instance, consistent driver/difficulty,
ordered worlds/tracks and final-result journal. Career data must never be used to
construct a fabricated twelve-driver global championship table.

## Reproducible checks

- `./tools/validate`: existing content/Lua/Python checks plus `tests/championship.lua`
  and `tests/championship_commit.lua`, plus navigation and one-screen setup tests
  (rules, replay, save failures, migration,
  worlds, difficulty formats and independent Quick Race).
- `./tools/defold build`, `smoke`, `input-smoke`: authoritative engine gates.
- `./tools/defold championship-smoke`: five full native Metal races on Warm-Up,
  twelve actual finish classifications each, process restart after race two,
  final standings, ceremony and persisted career. Existing Autoplay produces real
  ordinary controls; the native race collection runs at factor four with normal
  fixed physics steps. No shortened laps, teleportation or injected finishes.
- `./tools/defold championship-formats`: native launches on all five difficulties,
  actual selected Kira and twelve-driver grid, abort/no-credit assertions, plus
  a **synthetic serialization-capacity fixture** for ten worlds/fifty record sets.
  This fixture is never persisted or presented as real gameplay progress.
- `./tools/defold championship-ui-smoke --device keyboard|gamepad --size WxH`:
  real navigation, mouse start, all difficulty selections, resume, career filters,
  trophies, Back and restart cancellation. Uses an isolated profile; gamepad mode
  uses a temporary Linux virtual controller. Physical hardware certification is
  separate.

Native logs/screenshots/reports are under `build/evidence/championship/`.

Native controller probes must run sequentially with other interactive engines.
Linux uinput devices are global, including across separate Xvfb displays: a
controller's Start can pause an unrelated race. Run the baseline smoke without
concurrent controller fixtures. Pure Lua validation can run independently.
