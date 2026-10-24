# Fans and saves

Fans is the only progression resource. Display naming and earning coefficients live in `game/content/foundation/progression.json`.

Race Fans = floor((completion + placement_reward * placement_weight + Riff Score * riff_weight + bonus_score * bonus_weight) * difficulty.reward_multiplier). New challenge Fans are added afterward. Every difficulty earns normal progression; assists apply no multiplier. Riff Score, race score, Fans and championship points are separate values.

`core/progression/profile.lua` owns one canonical profile. `app/preferences.lua` preserves the existing API and uses that same table; saving audio settings cannot overwrite racing progression. Version 4 accepts version-1/2/3 audio, settings, Solo progression and co-op records/tours and adds the campaign (below). The existing `riff_racers/preferences` path remains in use, with the existing optional isolated filename override.

Profile fields: version, campaign, master/music/sfx/deadzone/intro_seen, difficulty, assists, fans, challenges by track, challenge_difficulties by track/challenge (highest qualifying tier), unlocks by type/ID (tracks; drivers and karts are all open from the start), records by track (overall and difficulties), discoveries by track/route and awarded race IDs. Starter drivers, karts, Iron Chorus and Metal remain available. Records contain best_total, best_lap, best_riff, best_rating and best_position (the best finishing place; absent in older saves, which is safe). Future modes can add a records namespace without changing result data.

**Record layout revision.** Times belong to the lap they were driven on. A track that was rebuilt declares `record_layout` in `foundation/tracks.json` (Iron Chorus: 5, its V6 circuit with the re-aligned layout and the pit lane; 4 was V4/V5); `records.apply` stamps `layout` on the record it writes, and `records.times(record, track_id)` is the only way HUD baseline, NEW BEST, the `personal_best` bonus and co-op read `best_total`/`best_lap`: times from another revision (or an unstamped record on a declared track) do not count. The first race on the new revision moves the old times, untouched, into one `legacy_times` slot and sets new ones, however slow. `best_riff`, `best_rating` and `best_position` are never retired (they only get easier on a longer lap, and reward progress must survive). Tracks without `record_layout` behave exactly as before. When a track is rebuilt again, raise its number; no save migration is involved.

Writes use Defold sys.save. A successful write refreshes a backup. Corrupt/unreadable main files fall back to the backup; malformed fields are sanitized. Future save versions load as a read-only view and are never overwritten. A write failure retains earned progress in memory and reports pending saving; leaving results retries. There is no cloud save. Abrupt termination during a failed write can still lose unsaved in-memory progress.

Result finalization computes bonuses against the previous profile, then commits challenges, records, discoveries, Fans and unlocks once. A bounded ledger of the last 64 race IDs prevents duplicate application by retries of the same finalization. Retrying a race creates a fresh ID. Reveals are presentation only. Restart persistence, backup recovery, future-version protection and disk failure are covered by tests/foundation.lua; engine journey fixtures use isolated profiles.

Co-op uses one completion, both placement rewards, both individual Riff Scores,
personal bonuses and configured team bonuses in the existing Fans formula. The
difficulty multiplier applies once; newly completed challenge Fans apply afterward
once per challenge. Team Riff Score itself is the raw sum plus team bonuses.
Permanent rewards/unlocks belong to the shared host profile. Solo `records` stay
unchanged; `coop_records.players[1/2]` and `coop_records.teams` store co-op records.

`coop_tours.active` saves setup, humans, completed legs, cumulative player/team
points, Riff Score, Fans, rewards and championship standings. Native device indices
are never saved. Restart requires a fresh lobby join, then resumes the next leg.
`coop_tours.completed` keeps the best finished tour per difficulty. Each leg pays
normal race Fans; there is no extra tour payout. Below Bronze still completes.

## Campaign: track unlocks, best finish and trophies

`core/progression/campaign.lua` (pure, no gui, no catalog dependency) owns per-track progress. Config is
`campaign` in `progression.json`: `unlock_position` (3) and an ordered `trophies` list (gold 1st, silver 2nd,
bronze 3rd). Callers pass the ordered track ids of one world (`catalog.track_ids(world_id)`), so the registry
order is the unlock chain: edit `tracks.json`, not code.

Stored in the profile (same save file, backup and read-only protection as everything else):
`campaign = {tracks = {[track_id] = {best_position, trophy}}, unlocked = {[track_id] = true}, worlds = {[world_id] = {complete, perfect}}}`.

- Only the first track of each world is open. A race finished within `unlock_position` unlocks the next one;
  4th or worse records the best finish but unlocks nothing. Any difficulty counts. Solo and co-op both apply
  (co-op uses `player_position`, the better of the two humans, like `rewards.unlock`); a DNF has no result.
- Best position only improves, so a trophy upgrades (Bronze to Gold) but never downgrades. `trophy` is always
  re-derived from `best_position` on load, so a stale or edited value cannot contradict the config.
- Completed = best finish within `unlock_position` (that is, a trophy). A track raced but not completed is
  `unlocked` and shows "BEST FINISH 5TH". Status is `locked | unlocked | completed`.
- Reachable = first in its world, or flagged in `unlocked`, or already raced, or the previous track is
  completed. The flag keeps earlier unlocks if the order or threshold changes. The derived rules make a track added
  later reachable after a finished finale, while a track inserted in the middle waits for its predecessor. The
  "already raced" rule keeps co-op tour legs (which ignore locks) from showing a trophy on a locked track.
- `complete.commit` calls `campaign.apply` once per race (behind the `awarded` race-id guard) and puts the report on
  `result.campaign` (`position`, `race_trophy`, `trophy`, `previous_trophy`, `previous_best`, `new_best`, `improved`,
  `completed`, `unlocked_id`, `next_id`, `next_open`, and for a world `world_id`, `world_complete`, `world_perfect`,
  `world_state`). Menus read it; they never recompute it. The per-race verdict inside it (`race_trophy`, `trophy`, `previous_trophy`, `previous_best`, `best_position`, `new_best`, `improved`, `completed`) comes from the pure `campaign.judge(previous_best, position)`, which the in-race finish card also calls against the best finish snapshotted at race start, so the card and the commit cannot disagree. `unlocked_id` is set only when the next track was locked
  before this race; `next_open` says whether the next track is reachable afterwards (it drives NEXT TRACK).
- World achievements: WORLD COMPLETE = every track of the world completed (top 3); PERFECT SET = every track won (Gold).
  `world_complete` / `world_perfect` in the report are true only on the race that reaches the state for the first time.
  The state lives in `campaign.worlds[world_id]` as sticky flags, written only once earned (a perfect set implies a
  complete world). They survive later content changes: if a track is added to a finished world, the flags stay, no
  achievement is announced again, and `campaign.summary(profile, ids, world_id)` / `campaign.world_state` report the
  world as still complete/perfect for World Select. Without a world id (`apply(profile, result, ids)` as old callers do)
  no world state is touched. The last track of a world has no `next_id`: nothing is unlocked and the world state is
  checked instead; any track can be the one that completes the world.
- Unlock once, no downgrade, no double award: the next track unlocks only if it was locked before the race;
  `best_position` only improves; a repeated `race_id` is rejected by `complete.commit` before the campaign is touched;
  replaying a Gold win rewrites identical values (the stored table is unchanged). Driving Assists are never read.
- Saves from before the campaign (version 3) load with empty progress: only the first track of each world is open
  until it is raced again. Unknown or removed track ids are kept untouched.
- `racing.unlock_all=1` (`./tools/defold run --unlock-all 1`) makes every track selectable for development;
  progress is still recorded. Starter drivers, karts and cosmetics stay unlocked as before.
- Results presentation (`ui/results/`) reads the report; see [results.md](results.md). NEXT TRACK on the results
  screen points the existing world/track selection at `next_id` and opens race setup (difficulty); it never starts a race.
- Not implemented: locking whole worlds (only one exists, so no "next world" unlock), per-difficulty trophies,
  a "next race" shortcut that skips race setup, sector/checkpoint statistics on results (the game does not track them).

**Removed 2026-10-23: the Garage and the cosmetic reward catalog.** The profile no longer holds `equipped`, `seen_rewards` or `garage_loadouts`; the 34 cosmetic rewards (paints, rim finishes, trails, boost effects, titles, badges) and their equipping are gone. An old save that still carries those fields loads normally and drops them at its next save. Fans, trophies, challenges, records and the campaign are unchanged. Solo races Mika Blaze on his own Hard Rock Kart (`roster.default_player()`); there is no driver or kart selection screen in Solo, co-op still selects in its lobby. The removal is one commit and can be reverted as a whole.
