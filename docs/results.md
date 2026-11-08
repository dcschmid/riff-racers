# Race results

Solo: finish -> **finish card** (HUD, 1.9-second coast) -> live standings while the field is classified -> **PODIUM** -> RESULTS (four pages, below).
Every finalized solo page has direct **RACE AGAIN / DIFFICULTY / TRACK SELECT / NEXT TRACK (if open) / details / MAIN MENU** actions.
Performance and What's Next are optional detail pages; they cycle back to Results. Co-op retains its original page chain.
The field still has 20 simulation seconds to finish; remaining entrants receive DNF ordered by validated progress.
Finish times, classification, scoring and the one-time result commit are unchanged.

`core/results/standings.lua` snapshots any grid size. Rows contain unique entrant_id, driver_id, kart_id, driver/kart display names, position, is_player, status (racing/finished/dnf), total_time, best_lap, laps, progress and championship_points. Repeated roster pairs have numbered names. The live waiting room and co-op table display seven rows at once and scroll with Up/Down, starting near the player; finalized solo results fit up to twelve rows. Times use milliseconds. The field is classified before any result action becomes active.

`core/results/complete.lua` returns race_id, world_id, track_id, driver_id, kart_id, difficulty, assists, grid_size, player_position, total_time, best_lap, riff_score, telemetry, position_reward, bonuses, bonus_score, race_score, rating, rating_name, rating_score, progression_earned, challenges_completed, challenge_qualifying, rewards_unlocked, standings and, after `commit`, `campaign` (see progression.md). Result modules never draw UI. `app/results_flow.lua` finalizes and saves once before revealing performance.

Race score = position reward + Riff Score + selected bonuses. Rating score additionally includes a capped track pace component. Rating tiers/display names and thresholds are configurable (`content/foundation/results.json`). **Race Difficulty and Performance Rating are separate vocabularies.** Difficulty is Warm-Up / Opening Act / Headliner / Encore / Legendary Set; the rating is **Rough Mix / Solid / Electric / Showstopper / Chart Topper**, and `tests/foundation.lua` fails if a rating id or name ever equals a difficulty's. ("Perfect Set" is not a rating: it is the all-gold world banner.) Each rating keeps a `legacy_id` (the old difficulty-named id) so a `best_rating` stored by an older save keeps its order. The PERFORMANCE page shows `DIFFICULTY` and `PERFORMANCE RATING` as two labelled values. Position rewards extend through a configurable tail for future fields.

The native GUI follows the shell's navy/cyan stage graphics with gold podium accents, a highlighted player row and brief staged reveals. Background and waveform use the shared World Theme; player/status colours, trophies and actions stay Core. See [World-Theming](ui-fourth-iteration.md). After a fixed 0.3-second entry guard, Confirm activates the focused action even while decorative details are revealing. Race Again is the default; detail pages have an explicit action. Rewards are already committed, so speeding up reveals cannot lose them. Saving failures remain in memory and retry on leaving results. Solo results offer NEXT TRACK (to race setup, behind the same lock guard as Race Setup); co-op still has no next-race button.

Championship preparation lives in `core/race/championship.lua`. `new(id)` and `add(championship,result)` maintain races and entrant-indexed standings (driver_id, points, wins, podiums). Adding one race twice is rejected. Finished rows earn configured championship points; DNF rows earn none. Riff Score and Fans do not affect championship points. No tournament mode or UI exists yet.

Co-op's final page still shows the compact Track Result card from `result.campaign` (`ui/results/campaign.lua`): the trophy earned
in this race, `TROPHY UPGRADED` or `NEW BEST FINISH`, and either the newly unlocked track, the next ready track, or the top-3 hint.

## Podium (Quick Race finale)

**Update 2026-11-07 (UI Rework 2.0, [ui-rework-2-0.md](ui-rework-2-0.md)):** a Quick Race (and every solo race) classified by the real race flow now opens on
the **3D podium finish** (`championship/finish.lua`, quick mode of `finish_model.lua`): the race proxy is released, the real top three stand on the stage, your own race and the
campaign news (trophy, new best, unlocked track, Fans) sit in the left card, and the exits below are exactly the model's `buttons` (Race Again first). Race Again loads the same track
again through the normal launch (the resident race proxy is gone), `FULL RESULTS` (Y / Tab) opens the classification in place, `RESULTS` still leads to the detail pages
(results -> performance -> what's next -> podium). The GUI podium page below remains the fixture/probe and coop-free fallback when no `state.podium` exists (results-shots).
The older description follows.

`state.result_page=podium` is the first page of a finalized solo Quick Race (championship races keep `championship/race_results`). Cycle:
`podium -> results -> performance -> next -> podium`; the podium is pure presentation (nothing is awarded on it), so choosing it again replays the
ceremony, cues included, while the other pages stay static on a revisit.

* Data (`results/model.lua`, pure, `tests/results_model.lua`): `M.podium(r)` returns places 1-3 of the finalized standings. Only a **finished** row can
  stand on a place; a DNF/unfinished racer leaves the slot empty (`NO FINISH`) and no time is invented. Gaps are measured to the winner, equal times show no gap.
  `M.you_line(r)` is one line about the player's own race for any place (`YOUR FINISH 7TH   3:54.700   +10.200 BEHIND THE WINNER`, or `YOU DID NOT FINISH`).
  The crowd line reuses the HUD finish card copy (`THE CROWD GOES WILD` ... `KEEP THE RIFF GOING`).
* View (`results/podium.lua`): three plinths (winner centre), each with the real driver's portrait from the shared `career_art` atlas, kart name,
  place numeral, time and gap; a gold trophy and spotlight for the winner; a framed strip for the player's own result; confetti only when the player is on the
  podium. Timeline 1.75 s, Confirm/Back skip, all exits (Race Again first) are usable after the 0.3 s guard. About 130-170 nodes.
* Driver identity follows `championship/presentation.art`: the five drivers without an own approved 3D model (Luca, Leo, Sage, Valen, Imani) get the neutral
  monogram card with `3D MODEL PENDING`, never another character's face.
* Why GUI portraits and not the 3D ceremony: the race proxy has to stay resident behind Results so Race Again restarts in place; the one-proxy loader
  cannot show the championship `show.collection` at the same time. The 3D podium, driver models and trophy remain championship-only (docs/championship-ui-overhaul.md).
* Fixture: `racing.menu_results="track=iron_chorus,pos=3,grid=10,page=podium"`; `./tools/defold results-shots --cases podium_gold,podium_bronze,podium_loss,podium_small`.

## Solo results flow

One authoritative path: `app/results_flow.lua` waits for classification, snapshots the result, calls `complete.commit` once
(race-id ledger, Fans, records, challenges, campaign, rewards, save) and only then sets `state.result_page` to `results`.
The screens never score, unlock or save; they read `state.result` and `result.campaign`. A rebuild of the view (controller
connect, resize) or a second finish callback cannot repeat an unlock or a trophy, because presentation state is disposable
and the commit is keyed by `race_id`. The race session is already paused and its input cleared before the first frame.

Pages (`state.result_page`): `standings` (live waiting room, unchanged) -> `results` -> `performance` -> `next`. `app/flow.lua` `PAGES` holds the
optional cycle, returning `next` to `results`. Every page has the same exits; no detail page is required before retry.
Back leaves to Track Select. Save failures remain visible at the top of the staged pages and retry on departure.

Modules (`game/ui/results/`): `model.lua` (pure view-model: page titles, buttons, timelines, input gate; `tests/results_model.lua`),
`pages.lua` (pure data of pages 2 and 3: score rows, rewards, next-track card), `reveal.lua` (page runner: clock, skip, guard, cues, buttons),
`hero.lua` / `panels.lua` / `field.lua` (page 1), `performance.lua` (page 2), `upnext.lua` (page 3), `banner.lua` (unlock / world banners),
`layout.lua` (geometry), `cues.lua` (audio map). `model.build(result,ctx,page)` always returns every page's data; `page` selects the buttons,
timeline and cues. Each page has its own reveal clock and entry guard; a per-page cue ledger survives revisits so rewards are not replayed. A resize preserves these values; the gameplay dim-in (`carry.t`) plays once for the whole flow.

Timelines are 0.8 - 3 s per page (asserted); stages that do not apply are skipped, so a 4th place is the shortest page 1.

- **Finish card first.** The big place, the trophy line and the NEW BEST / TROPHY UPGRADED chip are announced once, by the HUD finish card (hud.md),
  judged by `campaign.judge` against the best finish snapshotted at race start. Page 1 only settles the place (112% to 100%, no slam).
- **Page 1, RESULTS:** the place, its Gold / Silver / Bronze trophy (`progression.json` `campaign.trophies`; none below 3rd), the chips, a **persistent
  `BEST FINISH  2ND - SILVER`** line (the stored best, shown whatever the chips say; just the place below the podium), race time, best lap, laps and the
  standings (5 to 12 racers fit without scrolling; a larger grid shows a window around the player; DNF rows read `DNF`). The shared direct action row remains visible independently of the reveal.
- **Page 2, PERFORMANCE:** left card: `DIFFICULTY` (with the Fans multiplier), the score rows (place, Riff Score, each bonus; more than seven rows fold
  the tail into one `N MORE BONUSES` row that still adds up), `TOTAL` and `PERFORMANCE RATING`. Right column, only the sections that apply, stacked:
  FANS EARNED (counting up, plus `NEW TIME RECORD`), COMPLETED CHALLENGES (up to 3, `+N MORE`) and the banner. Fans remain the only currency; Driving Assists
  are not read. An already-awarded result shows no Fans, trophy or banner. (The cosmetic reward cards of earlier versions are gone with the Garage.)
- **Banner** (first that applies, each reported once by the campaign core): `PERFECT SET` (all gold; `WORLD COMPLETE` as its kicker if both happen together),
  `WORLD COMPLETE` with the world name, or `NEW TRACK UNLOCKED / RAZORLINE RIOT / Heavy Metal - Track 02` with the preview, genre and laps. A replay shows none.
- **Page 3, WHAT'S NEXT:** total Fans (and this race's earnings), the next-track card (preview, name, `Heavy Metal - Track 02`), or the encouraging hint
  (`FINISH TOP 3 TO UNLOCK THE NEXT TRACK`, `... TO CLEAR THE FINAL TRACK`, `FINAL TRACK CLEARED`).
  Its action row matches Results and Performance. NEXT TRACK opens the next unlocked track's Difficulty screen;
  WORLD SELECT replaces it after the finale is cleared. Race Again remains the default.
- **Input:** the fixed 0.3-second entry guard prevents carry-over input; before it expires Confirm/Back can only skip.
  Reveals never extend the guard. Afterwards Up/Left and Down/Right move focus, Confirm activates and click works.
  A tier change from results points at the same raced track without starting or awarding anything.
- **Audio:** `cues.lua` maps reveal steps to registered UI sounds (`screen_transition`, `reward_unlock`, `personal_best`,
  `challenge_complete`); replace an id there when a dedicated sound exists. Page 1 plays position / trophy / best, page 2 record / challenge / reward /
  unlock, page 3 only the transition. Skipping or revisiting a page never replays sounds. Co-op keeps its original scheduled cues (`cues.classified`).

Probe-only fixture: `racing.boot_mode=results` with `racing.menu_probe=1` commits a synthetic race through the real rules
(`racing.menu_results="track=iron_chorus,pos=1,grid=8,difficulty=headliner,fans=1250,record=1,challenges=2,rewards=4,bonuses=9"`; `rewards=N` cycles badge / trail / title / kart color, `bonuses=N` earns N bonuses, earlier progress
from `racing.menu_campaign`). `./tools/defold results-shots` drives it (see game-shell-verification.md).


Solo reveal sound tails use the existing page clock and played ledger (`cues.expand` / `cues.step`), so leaving or skipping cancels unplayed decoration. Already played sound decays naturally; score/commit and Co-op classification keep their existing ownership. See [Animation and feedback](ui-fifth-iteration.md).

World Championship results reuse this finalization and reward transaction. Their
primary action opens Championship Standings; difficulty and post-finish retry
are replaced by the locked series flow. Quick Race retains its original actions.
See [world-championships.md](world-championships.md).
