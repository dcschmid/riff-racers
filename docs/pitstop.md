# Pit stop, tyre wear and race strategy (World 1, all five tracks)

> Extended on 2026-11-09 by the tactical system in [pit-strategy.md](pit-strategy.md): grid tyre choice, local racing-line surface, strategy model, assistant, damage, crew-chief release check, Rewind highlights. The balance table below predates it (wear is now 0.0008 / s and also costs pace).

Gameplay on top of the existing pit lane infrastructure (`game/core/track/pitlane.lua` stayed
infrastructure: road surface, recovery, the AI line). One machine serves the player and every AI driver
with one pace and one rule; drivers differ only in what they decide. Data authority:
`game/content/foundation/pitstop.json` (generated `foundation/pitstop.lua`; edit JSON + `./tools/assets data`).

## Modules

| file | role |
|---|---|
| `game/core/pit/manager.lua` | the machine: request → entry → speed zone → bay/queue → service → release → exit → merge; bay bookings on the session (`session.pit`), never global |
| `game/core/pit/tyres.lua` | arcade rubber: one condition per racer (1.0..0), continuous dt-based wear, the grip curve, DRY/WET/SNOW fit to the road |
| `game/core/ai/pit.lua` | per-driver strategy from the resolved personality (`ai/quality.lua`) + the race seed: stint length, weather call, no fixed box lap |
| `game/main/runtime.lua` | the single orchestrator: machine step before the driver decides, pace/rubber in the multiplier window with the weather, request/cancel from the one-shot action |
| `game/ui/hud/w_pit.lua` | one BR-cluster line: rubber (`DRY 84%`) while racing, the machine in words on the lane |

State trail: `RIFF_PIT state=… s=… bay=…`.

## Rules that hold everywhere

- Commitment is the lane mouth: a request cancels until the kart reaches the lane; a second press cancels,
  a third asks again. No half-stops, no double service (`p.fitted`), no teleport in or out.
- The lane pace is the lane's own authored profile (`pitlane.points[].speed`, 12.5–21 m/s on the five lanes,
  cap multiplier in the data). It reaches the kart through `kart.speed_scale` exactly where the weather
  writes its scalars; rubber through `kart.grip_scale` in the same window. A racing racer and a dry road
  leave both at 1: nothing that raced before races differently.
- Bays are exclusive and booked once (`pitlane.bays[]` + `bay.lane` stop point). Six bays on Cathedral and
  Razorline, ten/twelve elsewhere; a queued racer stops one `queue_gap` behind the last held bay and, when
  no bay opens within `hold_time`, drives out with the lane and rejoins — no softlock, no double file.
  Booking begins after entering the speed-limited state. `speed_end` is the authored
  exit marker beyond the bays, so it must never gate booking. Approach/queue pace
  remains capped by the authored lane profile. The native QA regression uses the
  actual Iron Chorus anchors; the Bridge `pitstop` case drives service through merge.
- Rubber lives with the lane: on a track without a lane nothing touches a kart (no `kart.tyres`, the road's
  own multipliers stay exactly the road's — the weather suites hold every lane-less session). Wear starts
  where a service bay exists; without one, ageing a tyre could never be undone.
- Rubber wears only while the wheels turn, from speed, steering, drifting, braking, the road (wet/snow) and
  the compound fit; arcade-mild by design (`base_wear` per second; clean stint vs stint of drifts ≈ 1:2).
  The grip curve is continuous through the 0.70/0.50/0.30/0.15 thresholds (loss 0→34 %, `tyres.grip_loss`).
- A stop pays the lane plus `service_time_min..max` (2–4 s) — about 0.23–0.31 of a clean lap on the five
  lanes. Strategy is time, never a bonus: no speed, grip or position is handed to anyone.
- Recovery is machine-safe: a racer the lane loses for `hold_time` races again; a stopped, serviced car
  keeps its bay until it drives out.
- Compound choice follows the road (`w.gameplay` term/snow_share), never the sky label; the service fits
  fresh rubber on the compound the road wants, inside the lane only.

## Strategy (twelve drivers, one seed)

Decisions ride the resolved personality (`risk`, `composure`, `patience`) and the race seed
(`ai/random.lua` streams, identity-keyed): stint length = race length × (0.55 ± 0.30·seeded) for the first
stop, the road breaking under the compound is an honest weather call, the last `last_lap_lockout` laps and
every Warm-Up (3 laps) run on one set. Undercut, late stop, two-stop (races of `two_stop_laps`+) and
no-stop fall out of these numbers; the field spreads its stops instead of sharing one lap.
Difficulty moves decision quality, never the rules.

## Where the lane rules live

- lane geometry/exploits: `tools/validation/pitlane.py`, `pit_probe.py` (3–14 s loss vs the racing line,
  gates once, walls, recovery) — unchanged, still authoritative
- behaviour contract: `tests/pitstop.lua` (machine walk, exclusivity, queue release, rubber curve,
  strategy spread) inside `./tools/validate`
- warm-up never forces a stop; `foundation_probe` counts machine lane visits apart from racing intrusions
- player action: `pit` (T / LEFT FACE, rebindable through the Settings controls screen, one-shot like
  Remix/Recover); HUD line above the speed numeral

## Balance table (clean reference pace, machine-computed)

| lane | lap | wear/lap | 3/5/7/9/11 laps spent | stop cost |
|---|---|---|---|---|
| Iron Chorus | ~89 s | 0.108 | 0.33 / 0.54 / 0.76 / 0.98 / 1.0 | ~21 s ≈ 0.24 lap |
| Razorline Riot | ~84 s | 0.107 | 0.32 / 0.53 / 0.75 / 0.96 / 1.0 | ~26 s ≈ 0.31 lap |
| Cathedral of Ash | ~112 s | 0.141 | 0.42 / 0.70 / 0.99 / 1.0 / 1.0 | ~27 s ≈ 0.24 lap |
| Thunderforge | ~107 s | 0.139 | 0.42 / 0.69 / 0.97 / 1.0 / 1.0 | ~25 s ≈ 0.23 lap |
| Frostfire Run | ~108 s | 0.145 | 0.44 / 0.73 / 1.0 / 1.0 / 1.0 | ~25 s ≈ 0.23 lap |

Warm-Up always keeps its set; Headliner is the first race where a stop pays; Encore/Legendary run the
field onto fresh rubber — worn rubber is a mild, constant price, never a cliff, so no-stop stays a
gambit, not an error.

## Extension points (documented, not built)

Damage repair hooks into the service (`manager.lua` service step); future worlds need only a lane with
markers/bays (the machine derives anchors per track); a pit-fee or second-stop tuning is data, not code.

## The initial visible-service prototype (2026-11-08, superseded below)

Gameplay never changed here; every line below reads the machine, never writes it — a broken visual can
never break a service, and no visual invents a state the machine did not cross.

| slice | file | what it shows |
|---|---|---|
| wheel swap | `game/core/racers/view.lua` | the service phase (`kart.pit.service`) drives the four wheels off their hubs (lift + rest beside the bay) and back as new rubber; `reset()` seats them again |
| compound skin | `game/core/racers/view.lua` | the fitted compound reads on the wheel face (dry neutral, wet cool-blue, snow pale) via the wheel `tint`, so a change is visible, not announced |
| working crew | `game/core/environment/life.lua` | a `pit-crew` prop beside a bay under service sways at 2.4× (own clock, no phase snap); crew assets stay authored props, never statues mid-service |
| release chime | `manager.lua` emits `pit_release` on the session bus (guarded); `audio/feedback.lua` plays one chime for the driver's own let-go |
| pit framing | `camera/chase.lua` `pit_fov` | a racer standing at its bay gets +6° FOV through the same follow math — crew and wheels in frame, no cut, AI cameras untouched (they have none) |
| advisor | `game/core/pit/advisor.lua` → `hud/present.lua` → `w_pit.lua` | one line, only when it is worth reading: last lap stays quiet whatever the rubber; ≤30% asks (NOW), ≤50% plans (PLAN), a road that wants other rubber calls the compound; a suggestion, the fingers decide |

## Into the Pits production improvement (2026-11-08)

The earlier wheel sway and accelerated decorative props have been replaced at the serviced kart by four articulated corner mechanics. `racers/pit_service.lua` draws at most two nearby services (eight technicians/eight spare wheels), using the existing kart's exact front/rear wheel factories and anchors. `racers/service_motion.lua` defines the normalized tool, removal and installation stages. Technicians use the registered Metal crew identity, a 16-bone single-root skin and three baked hub-height clips. The existing crew props remain part of the authored garage dressing.

All presentation reads the production service clock. Rubber is now fitted at 74% service progress, when the new wheels reach all four hubs; the kart remains halted until release. `audio/pit.lua` plays two wrench passes and a mounting accent from registered CC0 source derivatives. The HUD retains tyre condition alongside advice, names the currently assigned bay, and explicitly says SERVICE COMPLETE. Bay ownership is per stop; permanent personal bays are not implemented. Weather compounds use the existing wheel meshes with a tint; dedicated wet/snow tread geometry is still absent.

`main/devcap.lua` extends the existing director with explicit development-only camera plans and read-only 10 Hz state/frame/window logs. The optional end-stint fixture initializes lap four and 28% condition; it never changes subsequent wear, grip or AI decisions. QA media options can send a single normal pit control or initialize an AI convoy on the authored approach. They are ignored by release builds. `tools/devlog/capture_pit.py` records the actual owned GPU window and isolated PulseAudio monitor. It does not build or modify game state. Raw dimensions, native crop, configuration and wall-clock start are retained with every take.

The service target is the authored `pitlane.bays[].x/z` on the marked apron, not `bay.lane` on the through lane. `pit/bay_path.lua` derives a per-bay approach/return detour inside the existing drivable apron; AI and the development input pilot follow it. The final approach aims at the actual stop point, and the machine requires physical proximity before halting for service. Lane progress alone cannot trigger service. Through-lane traffic keeps the original pit line. No road, wall or bay geometry was moved for filming.

Crew models explicitly disable `create_go_bones`: the animation uses the GPU skeleton and has no attached objects. This avoids allocating 16 otherwise unused game objects per technician. Confirmed against the Defold 1.14.0 model schema; no game.project capacity change.

The original balance table above predates apron parking. The Iron Chorus native entry-to-merge fixture changed from 19.65 s to 23.98 s after the physical detour into the box. These are partial-race fixture timings, not complete grid-start lap measurements. Service duration, tyre wear/grip and AI traits were not retuned for the trailer. The media pilot now keeps following the pit line until the physical exit before handing controls to ordinary racing AI; the earlier merge-state observation alone was too early for that handoff.

## Pit entry and limit (Sprint 6 P01, 2026-12-09)

What the lane's mouth is, measured on the five real lanes (`tools/validation/pitlane.py` `entry_rules` keeps it, counter-cases in `tests/test_pitlane.py`; contract in [nav-contract.md](nav-contract.md)):

- The lane starts on the racing line at its entry node and leaves it within 3.6 degrees of the road's heading; no lane turns more than 7.5 degrees between two points. Nobody reverses or turns round to pit.
- **An approach board stands on the racing road before the mouth** (`pit_sign_approach_1`, the same sign module as the entry board; placed by `pit_dress.mouth_sign` 20 to 65 m before the lane mouth outside the barrier on the side the lane leaves to, facing the field, at the road's height, with the most free ground around it). Iron Chorus and Cathedral have it 27 and 48 m (straight line) before the mouth because the road is raised on the jump deck / descent further back. `pitlane.py` requires exactly one, 18 to 70 m before the mouth and outside the barrier. Rebuilt for all five tracks with `./tools/assets build --track <id>` (one chunk GLB each, 13 to 23 min per track); one Thunderforge floodlight moved because the board reserves 3 m of ground.
- Between the lane and the racing road a pit wall runs from 1 to 9 m behind the entry gantry (Frostfire 9 m, the others 1 to 4 m) to the exit limit; before that the gantry's own pylons close the mouth. The gantry stands on `pit_speed_start` and cannot stand earlier: its pylons would be inside the racing road.
- **The limit the machine enforces is the lane's authored profile.** `pitlane.prepare` used to give the segments no `speed`, so `manager.cap` fell back to a flat 19 m/s for every racer in a pit state while the 15 / 14 to 12.5 / 11 m/s profile of `track.json` only steered the AI line. The segments now carry the speed. A human pays about 5.0 s (Iron Chorus) to 6.7 s (Cathedral, Thunderforge, Frostfire) more lane time per stop. The AI changes too where its own line was faster than the profile: on Razorline and Cathedral a probe racer drove the straight at the full 19 m/s and now drives 15 m/s there (Iron Chorus, Thunderforge, Frostfire it already drove at the profile). Measured at 26 m/s at the mouth the racer is at the cap 10 m into the lane and holds it (`pit_lane_probe.lua entry`).
- The lane's own profile reaches the limit 18.2 m (Iron Chorus), 14.4 m (Razorline) and 20.2 m (Cathedral) before the entry gantry that announces it (2.9 m Thunderforge, 6.9 m Frostfire). The gantry cannot move earlier (its pylons would stand in the racing road) and the lane speeds are generated (`tools/asset_import/tracks/*_pit.py`) and hashed into the GLB geometry signature, so the data stays. `manager.cap` therefore eases the enforced pace down linearly from the lane's first speed to the profile value at the gantry: **the limit is reached at the gantry, never before it** (`tests/pitstop.lua`). From the gantry on the cap is the authored profile. `pitlane.py` still fixes the authored data (never after the gantry, at most 21 m before it).
- `request_distance` is 100 m (was 150 m). A request that does not reach the lane within `hold_time` (6 s) falls back to racing; at the 22 m/s of the Iron Chorus mouth 150 m take 6.8 s, so an AI that asked at the edge of the window never arrived (Iron Chorus: 0 of 1 stop with one asking driver, 7 of 19 requests with twelve; Razorline 24 m/s the same at a smaller scale). 100 m is 4.5 s at 22 m/s.
- Not changed, belongs to P05 / P07: with all eleven AI drivers arriving together the bays and the queue serve fewer of them (see the P01 report).
- A request is not dropped on the road: `hold_time` starts counting once the requested kart is within `request_distance` of the mouth (`p.near`). A human who presses the button earlier keeps the request until then; a kart that passes the mouth without entering falls back after `hold_time` as before. Pressing the button just after the mouth waits for the next lap (press it again to cancel).

## Twelve slots: identity, reservation, room (Sprint 6 P02, 2026-12-09)

Five lanes with twelve bays each, 60 in all (`pitlane.bays` in each `track.json`, generated from `tools/asset_import/tracks/*_pit.py`).

- **Identity.** A bay is named `pit_bay_01` .. `pit_bay_12` in lane order; its place in the lane is its index, and the name is the slot id. The machine's anchors carry the id (`manager.anchors(track).bays[i].id`), `manager.slot_id(session, racer.pit)` names the bay a racer holds, and the HUD readout (`manager.readout`) has `slot_id` next to the index. Ids come from the track data only, so they are the same in every session and every race (`tests/pitstop.lua`).
- **Reservation.** `book` hands out the first free bay at or ahead of the racer's station, in the order the racers ask; the booking is held until the racer leaves the lane (merge, lane loss, queue timeout), and nobody's lease can free another racer's bay. A racer that finds no bay waits (`PIT_WAITING`) and is never given a held one. Twelve racers asking together get twelve different bays, a thirteenth waits (tested on all five real lanes with a negative proof: without the `busy` test two racers share a bay).
- **Room.** Per bay: pocket 6.0 m (along the lane) by 3.8 m (deep), garage 10.0 by 5.2 m, pitch 10.0 m, pocket centre 6.0 m beside the lane centre. Against a kart of 3.2 m by 3.4 m (half width 1.6 m as measured against the pit wall; the longest kart body is 3.22 m; the wheels' protrusion is UNKNOWN) the data keeps: pocket depth at least 0.4 m more than the kart's width, 1.0 m between two karts that stop 2.5 m (`stop_radius`) off their bays towards each other, garages no wider than the pitch, 8.1 m of lane free beside a stopped kart (two karts side by side need 7.2 m), a lane radius of at least 25 m up to the last bay (30 to 36 m measured) and a run-in from the speed zone to the first bay of three queue gaps (57 to 186 m). `tools/validation/pitlane.py` `slot_rules` keeps all of it, counter-cases in `tests/test_pitlane.py`.
- **Every bay on its own.** `python3 tools/validation/run_lua.py tools/validation/pit_lane_probe.lua bays <track> <seed> [k]` drives one AI racer from the lane's mouth at 22 m/s to each of the twelve bays in turn (the bays before it held by others) and checks the bay and slot id it was given, the stop, the single service, the merge, the pace against the lane cap and the distance to the pit walls (never closer than the wall sensor's 1.30 m).
- **Measured, not changed (P03 / P06 / P08):** in that probe the racer stops 0.37 to 0.38 m from the bay point on all 60 bays. At bay 01 of every track it stops 41 to 44 degrees off the lane's heading (bays 02 to 12: at most 3 degrees; the racer turns into the pocket in the last 6 m of bay 01's approach and stops before it has straightened), which is wider than the pocket is deep once the footprint is rotated; and on the way into and out of the bay row the kart centre comes within 1.62 to 1.89 m of a pit wall's centre line, the wall sensor (1.30 m) is not touched but the visible body (2.05 m) is. Exact stop pose and release belong to P03 and P06.

## Stop pose, approach and brake hand-off (Sprint 6 P03, 2026-12-09)

The service used to start when the kart was within 1.2 m of the bay point and slower than 0.8 m/s; the kart's heading was never read, and the state machine went `PIT_STOPPED` -> `PIT_SERVICING` on the next tick whatever the kart was doing. On bay 01 of every lane the AI turned into the pocket in the last 6 m and halted 41 to 44 degrees off the lane. Now (all numbers in `pitstop.json`, validated by `tools/validation/foundation.py`):

- **The pose** is read in the bay's own frame (`manager.pose(bay, kart)`: `along` the lane, `across` it, `heading` against the bay's yaw, which is the lane's heading there). The service needs `|heading|` at most `stop_heading_deg` (10), `|across|` at most `stop_across` (0.35 m), `|along|` at most `stop_along` (1.0 m) and a speed below `stop_speed` (0.8 m/s), inside the old `stop_radius` of the lane station (`manager.pose_ok`). A kart that arrives outside it stays in `PIT_APPROACH` and can still correct itself; the old guards (swept past the bay by 1 m, `approach_timeout` 25 s) drive it out unserved exactly as before, so nothing can strand a driver. The window is the pocket's: `pitlane.py` `pose_rules` checks on all 60 bays that a 3.2 x 3.4 m body at the edge of the window stays 0.5 m clear of the garage's back wall, reaches at most 0.5 m into the lane and inside the pocket's length, that two karts at the along edges of neighbouring bays keep 1.0 m, and that the kart's centre keeps the measured wall contact distance (2.05 m) from every pit wall.
- **The hand-off** is the pace the lane allows near the bay: `manager.dock_pace` = `dock_floor` (0.7 m/s, below the stop speed) + `dock_gain` (1.0 m/s per metre) times the distance to the bay point, never above the lane's own limit. It replaces `2 x distance`; a kart that holds the throttle still rolls past at about 1.5 m/s and is served nothing (the HUD's `BRAKE TO STOP`). The AI's final aim point is no longer the bay centre but a point on the bay's own axis `dock_look` (2.0 m) ahead of the kart (`ai/special.lua`, only for the route to a service bay), so it closes on the axis and arrives parallel.
- **No push, no early animation:** `PIT_STOPPED` holds the controls and the lane's pace at zero; `PIT_SERVICING` (the only state the crew animation, the wheel swap, the service HUD and the fitted rubber read) begins when the kart's speed is at most `halt_speed` (0.05 m/s), or after `halt_wait_max` (1.5 s), so no state waits for ever. The probe measures the kart's speed at the start of the service and how far it moves and turns during it.
- **HUD:** inside 6 m of the box a kart turned past the window reads `BOX 01 / STRAIGHTEN` instead of the brake word (read only; `readout.straighten`).

## Service events and the stop's record (Sprint 6 P04, 2026-12-10)

There is one service and one set of events; P04 added no second implementation. What a stop emits, all from `game/core/pit/manager.lua` on the race's bus (`game/core/audio/events.lua`), is unchanged in kind, count and tick:

| moment | event / record field | tick |
|---|---|---|
| the pose gate holds, `PIT_STOPPED` | record `stopped_at`, `bay`, `slot_id` | the tick the pose is in the window |
| the kart has halted (`halt_speed`, or `halt_wait_max`), `PIT_SERVICING` | record `service_at`, `service_duration` | the tick of the state; the crew, wheel swap and sounds read `p.service` from here |
| the wheels sit, `p.service >= 0.74` | **`tyres_fitted`** `{driver_id, compound, from, damage, bay, slot_id}`; record `fitted_at` | exactly the tick `service_motion.sample(t).fitted` turns true (error 0.000 s on all five lanes) |
| the chief lets the kart go, `PIT_RELEASE` | **`pit_release`** `{driver_id, bay, slot_id}`; record `released_at` | not before `service_at + service_duration + release_check`, at most `release_hold_max` later |
| the kart passes the merge point | **`pit_stop_done`** `{driver_id, entry}`; record `merged_at` | only for a visit that was served (`fitted`); a visit the queue gave up is `aborted` and emits nothing |

P04 added only these fields: `slot_id` and `bay` on `tyres_fitted`, `slot_id` on `pit_release` and `bay`, `slot_id`, `stopped_at`, `service_at`, `service_duration`, `released_at` in the stop's record (`session.pit_log`, also carried by `pit_stop_done`). They are read-only scalars written at transitions that already existed; no state, pace, clock or random draw depends on them, the order of the transitions is untouched. Every existing consumer (`audio/feedback.lua`, `rewind/strategy.lua`, `app/devtools_events.lua`, the vfx bindings, `qa_observe.lua`) reads other fields and ignores these.

Contract, checked from the events and the record alone (`tools/validation/pit_service_probe.lua timeline <track> <seed> [N]`, checks S6-S8, `tests/pit_service.lua`): the slot id on both events is the booked bay's id; `stopped_at <= service_at` (at most `halt_wait_max` apart); `service_duration` is the duration the machine drew; `fitted_at = service_at + 0.74 * service_duration` (two ticks); `released_at` is the tick of `pit_release`; `merged_at` is later; no two visits hold one slot id over an overlapping `stopped_at .. released_at`; one `pit_stop_done` per merged served visit and none for an aborted one.

Known and left as it is: a racer the lane loses **after** the fit (a recovery onto the racing line in the lane) has had `tyres_fitted` and `pit_release` but gets no `pit_stop_done` (its record is closed with `lane_lost_at`); the probe counts these (`lost after the fit`, 0 in every measured run). Visits the queue gives up are the occupancy rule of P05.

## Occupancy, waiting and the end of an approach (Sprint 6 P05, 2026-12-10)

Eleven AI drivers that ask for a stop together reach the lane as one platoon and take the bays in the order they arrive (`book`: the first free bay at or ahead of the racer, unchanged). A racer's route to its bay (`bay_path.route`) leaves the lane up to 30 m before the bay point, so it passes the pocket of the bay in front of it; while that bay is being served the racer creeps behind it (0.4 m/s, in the trace of Razorline Riot at about 13 m before its bay). The lane therefore clears **in booking order, one service after the other**: on Razorline Riot the last of eleven merged 52.8 s after its request, and nobody was stuck for good (no deadlock; the AI's own recovery reversed one racer for one second on four of the five lanes, before and after).

What failed was the clock, not the queue. `approach_timeout` was a flat 25 s counted from the speed limit marker, so the racers at the back of the platoon had spent most of it just driving the lane (up to 17 s to the last bay) and were sent out without a service: with all eleven asking, 4 of 11 (Razorline Riot), 5 (Cathedral of Ash), 8 (Iron Chorus), 9 (Frostfire Run) and 10 (Machine Reign) were served.

- **The approach ends by getting nowhere.** `p.stall` counts seconds in which the racer comes no closer to its bay (`approach_progress` = 1.0 m better than ever before resets it, `p.nearest`) **and** no served bay is moving the queue on (`M.queue_moves`: a held bay under `PIT_STOPPED`/`PIT_SERVICING`/`PIT_RELEASE` whose timer is not overdue). At `approach_timeout` (25 s, now a stall limit) the racer drives out unserved as before.
- **A hard cap bounds everything.** `approach_cap` (120 s) ends any approach, however slowly it creeps closer or however long a queue is "moving". Longest approach measured: 36.7 s (Razorline Riot, 12 karts).
- **Order and waiting place are unchanged on purpose:** the order is the booking order (first come, first served, no overtaking in the booking), the racer waits in the lane in `PIT_APPROACH` at the lane's pace (never in a bay it does not hold, never past the bay it booked), the bay stays booked while it waits, and the anti-softlock rules are the same ones: a racer that does not come closer for 25 s with nothing being served, a racer swept past its bay by more than 1 m, a lane lost for `hold_time`, a queue with no free bay (`hold_time` / `queue_wait_max`).
- **No second queue, no new controller:** the machine's existing states carry the wait; no AI code, route, geometry, bay order or pose rule was touched.

Measured on all five lanes with 1, 2, 6 and 12 karts asking (`tools/validation/pit_lane_probe.lua stress`, 20 runs, V1–V6 unviolated): every asking racer is served (11 of 11 at 12 karts, was 4–10), the race still finishes with correct lap and finish times, 1 and 2 karts are identical to before, the race ends 2.9 s earlier (Frostfire Run) to 4.1 s later (Cathedral of Ash) at 12 karts, because the racers now take their full service. Bodies in the lane are reported by the probe (racers closer than 1.7 m, AI recovery ticks): identical before and after (a full field has pairs of racers within 1.7 m for 0.2 to 1.7 s per race, summed over pairs, and one racer reverses for one second on four of the five lanes).

Left to P06 / P07: the serial clearing itself (a full field needs about 50 s from request to the last merge; filling the bays from the far end first would let racers pass no occupied pocket but moves the human racer's bay away from the lane mouth), the release wait of 2.5 to 3.5 s on Razorline Riot, and the AI throttling into the racer in front while it waits (the cause of the one-second recovery).

## Release, exit and merge (Sprint 6 P06, 2026-12-10)

The release check (`release_clear`) only looks at other racers *in the lane*; the racing line was never looked at (the tuning key `merge_guard` existed, nothing read it). A racer that left the lane joined the road on its own clock. Now:

- **Racing traffic keeps the road, the lane yields.** From `merge_zone` (30 m) before the merge line (`merge_line`, 3 m before the merge anchor) on, a racer in `PIT_EXIT` asks `manager.merge_conflict`: does any racing kart (not in the lane, not finished, within `merge_look` 300 m behind the join, or `merge_alongside` 8 m past it) reach the lane's join with the racing line between `merge_ahead` (1.2 s) before and `merge_guard` (2.0 s) after the racer's own arrival? The racer's arrival is `merge_eta`: its speed, `merge_accel` (7 m/s2) and the lane's own speed cap on the way (`M.cap`); a racing kart's speed is floored at 8 m/s. If so the racer waits (`p.merge_wait`, HUD `HOLD - TRAFFIC`), the lane pace falls to zero at the line, and `kart.pit_halt` idles the controls below 2 m/s so the AI neither pushes nor reverses.
- **The pace is a ceiling, not a hint.** The lane pace reaches the kart as `speed_scale` (`game/main/runtime.lua`): a driver who keeps the throttle down through `HOLD - TRAFFIC` meets a top speed that falls to zero at the line (`(line - s) * 2`). The probe records how far a waiting racer gets past the line: never (largest value -0.2 m, i.e. short of it).
- **Bounded, and a gap is looked for until it matters.** The wait is at most `merge_hold_max` (6 s) per stop (`p.merge_hold`, counted while it rolls to the line as well). The racer is committed (`p.merge_go`, no stop-and-go while it accelerates) only when no racer is a reason to wait AND it is within `merge_commit` (10 m) of the line; farther out it looks again each tick. After the budget it merges as before P06: nobody is held for ever.
- **No blind merge, no set-down.** The merge keeps its geometry (angle 2.2-2.6 degrees, lane end 4.5-7.2 m from the racing node, lane-end speed 0.78-0.88 of the road's): `pitlane.exit_rules` makes that a data contract (join angle <= 10 degrees, lane end <= 8 m from the road, >= 30 m open towards the road, end speed >= 70 % of the road's). The probe's V7 checks every tick that a racer in the lane never moves further than its speed allows (no teleport).
- `merge_look 0` is the merge without a look (P05's behaviour): the probe's `merge ... blind` mode uses it for the comparison. The stop record gets `merge_held` (seconds waited). The existing events (`tyres_fitted`, `pit_release`) are unchanged; Sprint-5 strategy, tyre change and animation are untouched.

Measured (`pit_lane_probe.lua merge <id> 731 [blind]`: six racers leave the lane one after the other and, as each is at the stretch before the merge line, a racing kart is taken out of the field and sent along the racing line at 24 m/s (it does not look, brake or steer: the worst case), aimed from 3 s before to 3.5 s after the racer; the gap is timed at the plane across the racing line at the lane's exit node, for the racing kart and for the racer alike):
- **Forecast against reality** (25 cases): the manager's estimate of the racer's time to the lane end at the moment it is let go was off by 0.42 s on average (-0.7 .. +0.8 s) with `merge_accel` 7; with 5 and the plain formula it had been 0.3-2.1 s too slow (a first series measured that, `merge_eta` then got the lane cap and the acceleration was raised).
- **Closest centre distance of the 25 cases:** with the look 8.3 m at least (no contact); without it 3.9 m (several racing karts reach the lane end 0.1-1.2 s behind or 0.4 s ahead of the racer). 22 of the 25 racers waited with the look (3.7 s on average, at most the 6 s budget; the injected racing kart is in the window by design in half of the cases and the field's own racers add to it).
- The 12-kart stress runs (20 runs, V1-V7) are unchanged except two (Razorline 275.6 -> 273.7 s, Cathedral 335.2 -> 330.9 s at N=12; all 11 askers served). In-engine merge with real karts: NOT RUN in this package (P08).

Not done (open): the AI racing kart does not slow for a merging racer (it does not know the lane); the safety is on the lane side. The forecast is a forecast: a racer that is 0.8 s faster than forecast narrows the 1.2 s margin to 0.4 s.

## Twelve stops at once: stress, weather, re-entry (Sprint 6 P07, 2026-12-10)

`tools/validation/pit_lane_probe.lua p07 <track> <seed> <dry|wet|dark> <together|stagger|reentry> [N] [log]` plays a 3-lap race of twelve AI racers (the lap harness' `slot_ai`: the human slot never asks by itself, so earlier runs had eleven askers) and asks for stops through the strategy's own flag. `together`: the first N (1, 2, 6, 12) ask at once; `stagger`: two waves of six, one per lap; `reentry`: all twelve in lap 1 and all twelve again in lap 2 (24 stops). Weather: `dry` = stable_clear, `wet` = rain_front (Frostfire Run: snow_front), `dark` = storm (Cathedral of Ash: wet_day, Frostfire Run: heavy_snow), the darkest weather state each track can run (its own profile decides). **There is no night / time of day in the repository** (`docs/av-contract.md`): `dark` is a weather proxy, a night run is NOT RUN.

One verdict line per run: every ask served and merged (none aborted, none left open), the race finishes with all laps counted, V1-V7, one holder per bay, the slot id of a bay is the same on every visit and the one the events carried, and with 12 asking twelve different bays. The replay log (every state change with kart, bay and slot id, and the finishing order) is hashed (FNV-1a, 32 bit); `log` prints it ("PLOG" lines). The same arguments give the same hash (10 of 10 reruns).

What the first runs found, and what was changed (nothing else in the pit code):
- **A racer was reversed in the lane.** The AI's recovery counts "throttle down, under 2 m/s for 0.4 s" as stuck; a racer that rolls up the column or waits for its bay trips it (measured: a 1.7 s reverse at bay 3, Iron Chorus, 12 asking; up to 412 ticks in the busiest re-entry runs). In `PIT_APPROACH` / `PIT_WAITING` the machine now holds `kart.stuck` at zero: it ends those states itself (stall clock, approach cap, queue wait, P05). Other lane states keep the controller's counter.
- **That reverse had been hiding a dock defect.** With it gone, lone racers on Cathedral of Ash (N = 1, 2, 6) were sent out without service: the dock pace (`dock_floor` 0.7 m/s + `dock_gain` times the distance) only reached its floor AT the bay point, so the speed gate (under `stop_speed` 0.8 m/s) was open for the last 0.1 m only, and the kart rolled through it at 0.81-0.84 m/s. `manager.dock_pace` now holds the floor from `dock_hold` (0.5 m) before the bay point (new data key; the validator keeps it inside the along window): the gate is open over the last 0.6 m. The 60 single-bay runs still stop inside the pose window (along -0.05..-0.58 m, across at most 0.15 m, heading at most 10 deg).

Measured, 60 runs (5 tracks x {dry, wet, dark} x {together, stagger, reentry} with 12 askers, plus dry together with 1, 2 and 6): all 60 PASS; twelve different bays for twelve askers on every track and weather; every bay visited once (together), the first six twice (stagger, two waves) or twice (re-entry: 14 of 15 runs; in one a racer's second stop was given another bay, so the visits ran 3 2 2 2 2 2 2 2 2 2 2 1); no racer reversed in the lane (0 recovery ticks in 60 runs); wet and dark runs fit wet / snow tyres where the AI's own tyre logic asks for them (Sprint 5 unchanged); closest centres between two racers in the lane 1.70 m in the five 12-kart stress runs and the Iron Chorus run that was measured for it (the 60-run table records the overlap ticks only; 1.70 m is contact, not overlap, of the analytic collision circles; in-engine collision is NOT RUN, P08). Regression of the earlier probes after the change: 60 of 60 bays drivable, `disturb` and the 20 stress runs (1/2/6/12 x 5) without a violation, all asking racers served, race times within 2.6 s of P06; the P06 merge cases without a contact (closest 8.4 m).

Not done (open): a slow racing kart ahead of the join (the merge rule of P06 looks at traffic that arrives from behind or is alongside: Iron Chorus, 12 asking, one merger at 12 m/s met a 7 m/s kart in the prediction, 0.3 m, never closer than 1.7 m in the run); a night (no time-of-day system: Sprint 14); a 12-kart race in the engine (the lap harness is Lua with an analytic ground); the body overlap counts of the busy runs (up to 424 ticks of two racers closer than 1.7 m, never closer than 1.70 m) are P08's to judge with real colliders.


## Collision matrix, boundary and respawns (Sprint 6 P08, 2026-12-10)

**Matrix (checked by `tests/test_pit_collision.py` on the five generated collections).** The kart is one kinematic sphere (0.85 m; group `kart`, mask `wall`). Everything it can touch is group `wall` (mask `kart`): the barrier, the ramp bodies, the pit wall pieces (0.9 m thick, from `pitlane.walls`) and the authored `collision_boxes` of landmarks (gantry pylons, nose pieces, barrier connectors, apron props of Iron Chorus). Every slab of road, lane (`pitroad`), deck, ramp top and the terrain is group `ground`, mask `kart`+`probe`: a target of the height rays, never a contact (the kart's mask does not name it). Pit crew (the life props `pit-crew-*`, the four service technicians a stop spawns, the spare wheels), banners, stands, trusses, tyre stacks and the bay interiors have **no** collision component at all (prototypes in `game/content/environment/*` carry none; `pit_service.lua` calls no physics); the test also counts that the collection holds exactly one collider per authored box, so a prop cannot become solid without being in the track data. No new layer or group was added (`game.project` untouched).

**Boundary.** No pit cut: between the first and the last bay no station of the lane sees the racing road without a pit wall in between (`pitlane.boundary_rules`; the open stretches are the two ends only: the first 36-50 m at the entry and the last 38-52 m before the exit, the parts P01/P06 need). Checkpoints/lap/timing are the existing mechanism, unchanged: the lane crosses exactly the gates between its entry and exit once each inside their `span` (`pitlane.check`), `tests/lap_integrity.lua` drives the lane in the middle and on both edges, `tests/recovery_zones.lua` covers the pit respawns, `step_guard` forbids a hidden teleport. The game has no pit-lane speeding penalty (the limiter is enforced by the machine), so there is none to protect and none was added; the `pit_timing` marker is a hook only.

**Respawns.** All 48 pit respawns (8-12 per lane, every 36 m) stand on the lane centre line, face along it (0 degrees), carry the gate of their station, and are now required to be at least 1.15 m (kart radius + 0.3 m) from every solid; measured minimum 1.17 m (Cathedral respawn 11, after the fix below), 3.6 m or more on the other four lanes.

**One defect found and fixed.** Cathedral of Ash, lane station 369: the tip of `pit_nose_2` carried a 0.5 m wide box (`solid3`) whose edge was 0.78 m from the lane's centre line, inside the kart's 0.85 m: a racer that drove the middle of the exit stretch scraped decor (8 ticks in the 12-kart run; respawn 11 stood 1.05 m from it). `tools/asset_import/ghost_colliders.py` now shortens a prop box on the side that faces the pit lane until it is `LANE_KEEP` (1.0 m) from the centre line (not below 0.25 m; a box that cannot be trimmed is dropped); only that one box changed (0.5 to 0.25 m wide; `track.json`, `track.lua`, `circuit.collection` of Cathedral regenerated; on the other four lanes every prop box is already at least 1.9 m from the centre line, so the rule changes nothing there). The validator `pitlane.boundary_rules` states the rule as data for all five lanes, with a counter-case that finds the old box again.

**Measured, not changed (open).** `pit_lane_probe.lua` (`p07` and `stress`) now also reports `PL-P08`: every tick, every racer in the lane against every pit wall piece and prop box, from the same data the collision scene is built from (the harness has no wall response, so a touch is counted, not resolved). `dry together`, N = 1/2/6/12 on the five tracks (20 runs, all PASS by the P07 rules): with 12 racers every track has contact ticks (33-52 on four tracks, 242 on Iron Chorus), at the corner of the outer pit wall in front of bay 01 (0.46-0.57 m from its surface, i.e. the sensor overlaps it by up to 0.4 m) and, on Iron Chorus, at four apron props beside the bays 02, 05, 07, 10 (0.55 m); with one racer only Iron Chorus and Machine Reign touch the bay-01 corner (0.73 / 0.77 m). Cathedral of Ash and Razorline Riot with N <= 6 and Frostfire Run with N <= 2: no contact. Reading: the dock path closes on the bay's axis (P03) and cuts the corner of the wall that begins the garage row; with the lane crowded the AI swings out and meets the props. In the engine the wall script pushes a sphere out and takes the speed along the wall; `qa smoke --case pitstop` (human, bay 1) and `pit_queue` (bay 12) PASS with 0 recoveries, but whether a real engine race with 12 racers scrapes there is NOT_RUN. Not changed here: moving the dock path or the wall would reopen the P03 pose contract (60/60). Suggested for a later package: a clearance rule for the dock path against walls and prop boxes (as `pose_rules` has for the stop pose).
