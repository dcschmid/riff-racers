# Character reactions and rivalries

Purely visual: the twelve drivers show who they are through head, face and upper-body gestures that come out of real race events. **No speech, no radio, no subtitles, no speech bubbles, no run-time AI.** Nothing in this feature touches physics, AI decisions, grudges (`core/ai/rivalry.lua`), scoring, timing or results; with the feature off the game behaves exactly as before.

The six relationships are **creative drafts** (`00_STORY_VERBINDUNGEN.md`: "Entwurf, nicht freigegebener Spielkanon"), not approved story canon. They are the same six pairs as `rivalry.json -> seeds`, and a validator keeps the two lists identical. They only decide *which gesture* a driver tends to show toward a particular rival. Mika/Kira and every other pair of the 66 simply use the two drivers' own profiles.

## Architecture

```
race event -> evaluation -> driver profile -> relationship context -> reaction choice -> animation request -> driver clip
```

| Responsibility | File |
|---|---|
| Data (profiles, relationships, events, limits, clip names) | `game/content/foundation/reactions.json` (+ generated `.lua`) |
| Relationship lookup (6 drafts, 66 pairs) | `game/core/reactions/relationships.lua` |
| Profile weights (relationship > own profile > default) | `game/core/reactions/profiles.lua` |
| Pure seeded choice | `game/core/reactions/choice.lua` |
| Event adapter (passes, duels, near misses, incidents, start) | `game/core/reactions/detect.lua` |
| Controller (cooldowns, priorities, visibility, queue, metadata) | `game/core/reactions/controller.lua` |
| Result clips after the line | `game/core/reactions/finish.lua` |
| Podium choreography (pure plan) | `game/core/reactions/podium.lua` |
| Level from setting + graphics tier | `game/core/reactions/level.lua` |
| Clip arbitration (steering always wins) | `game/core/racers/driver_motion.lua` (`react`, `REACT_*`); while steering or boosting `game/core/racers/animation_layers.lua` |
| Engine glue | `game/core/racers/view.lua`, `game/ui/presentation/podium_scene.lua`, `select_scene.lua`, `driver_preview.lua` |
| Clip generator | `tools/asset_import/reaction_clips.py` |

The controller is created lazily by the racers *view* (the presentation layer), so the analytic AI harness and every headless race never load it. It only **reads** the session; `tests/reactions.lua` asserts that kart state is unchanged and that the stream of reaction random numbers is its own (`core/weather/rng`, stream `"reaction"+driver id`), never one of the AI streams.

## Events

Only evidence the race code already established is used.

| Event | Source | Notes |
|---|---|---|
| `pre_race` | race phase `countdown`, or the intro's `grid` phase | once; partner = nearest driver within 12 m (a related one preferred); skipping the intro cannot hang it |
| `race_start` | first `racing` sample | level 3 only |
| `overtake_completed` / `position_lost` | progress lead that held 0.6 s between two racers that are really racing | pit lane, airborne, finished and recovered racers (3 s) are excluded |
| `clean_pass` | the same pass with no contact for 3 s | both drivers |
| `close_duel` | within 9 m for 2 s | both drivers, 30 s cooldown |
| `near_miss` | closed to 1.8-3.4 m at >= 6 m/s relative and separated without a touch; or a contact nobody can be blamed for | never an accusation |
| `collision_received` / `collision_caused` | `race_incident` with blame confidence >= 0.6 (conservative blame of `core/race/blame.lua`) | grudge level only *read* to sharpen the gesture |
| `hard_collision` | `race_incident` of class severe (rank 4) | both drivers |
| `race_finished` | the driver's result clip (once, cached) | see below |
| `podium_entered` / `championship_result` | podium plan of the race / the finale | `podium_above`, `podium_below`, `podium_follow` are the per-driver beats |

Malformed events (wrong types, unknown drivers or events) are ignored; `tests/reactions.lua` feeds garbage to the real bus.

## Reaction choice

`choice.choose(stream, driver, event, ctx)`: chance = `event.chance x profile.frequency (+ relationship bonus) x distance scale`; then a weighted pick over the eight-gesture vocabulary `focus gaze nod shake surprise confident disappointed` (`focus` is a deliberate non-reaction). The same gesture twice in a row is down-weighted; a real quarrel (rivalry level >= 3, read only) sharpens the answer (`shake` x1.8, playback 12 % faster). Every call draws exactly three numbers from the driver's stream, so the stream never depends on the outcome. Variation (pick, playback rate 0.78-1.35 by driver, latency) stays inside the profile's bounds.

Priorities and rests: `hard_collision` 5, `collision_*` 4, `clean_pass` / `near_miss` 3, passes and duels 2, start 1. A queued reaction is only replaced by a higher priority; low-priority events respect a per-driver rest (4 s x the profile's `cooldown`) after any gesture; the same event has its own cooldown per driver; at most 2/4/6 drivers animate at once (level 1/2/3).

## Driving always wins (the Defold constraint)

A reaction ships as a **pre-combined clip**: the driver's own `drive_idle` (seated, hands on the wheel) with a short overlay on `spine/chest/neck/head` and the face bones. In the seat the arms make up for the turned chest (`hold_hands`, since 2027-01-01), so both hands stay on the steering wheel exactly where `drive_idle` has them. Fingers, legs and pelvis, and on the podium the arms too, are copied sample for sample from the base clip.

`driver_motion.step` treats a reaction as the lowest-priority one-shot:
* it only **starts** while the steering pose is the calm idle and the stick is below 0.22, the kart is grounded and not drifting, and the speed change is below the accel/brake thresholds (before the start the start pose also qualifies);
* a queued request waits at most its `window` (1.2-3 s) for such a moment and is then dropped;
* it **ends at once** (cross-fade to the wheel pose) when steering exceeds 0.5, a drift begins, the kart leaves the ground, hard acceleration/braking begins, or a hit or rival bump starts; the existing hit/steer/drift/boost/landing clips are never delayed;
* it never moves the kart: only the driver model plays a different clip. The kart keeps playing `drive_idle`.

**While the driver steers or boosts** (since 2027-01-01) the reaction is shown by the head alone, on an animation layer over the clip that drives; hands, steering wheel and front wheels go on as if there was none, and the face stays
that of the driving clip. Drift, jump, hit and braking refuse it as before, and so does REDUCED MOTION. Rules, rewind and measurements: [animation-layers.md](engineering/defold-1.14.2/animation-layers.md#in-the-game).

## Clips

Per driver, 14 clips (and the two trophy clips) in `assets/processed/drivers/<slug>-animations/`, generated from the shipped base clips by `python3 tools/asset_import/reaction_clips.py` (deterministic; `tests/test_reactions.py` checks that the shipped files equal a fresh run).

| Group | Clips | Base | Used by |
|---|---|---|---|
| Seated (7) | `react_gaze_left/right`, `react_nod`, `react_shake`, `react_surprise`, `react_confident`, `react_disappointed` | `drive_idle` | race (registered in `racers.json` `motion_clips` + `presentation.json` clips) |
| Standing (6) | `podium_gaze_left/right`, `podium_nod`, `podium_shake`, `podium_confident`, `podium_disappointed` | `standing_idle` | podium (`game/ui/presentation/<slug>.animationset`) |
| Select (1) | `select_idle` | `standing_idle`, one closed loop | driver select / hub |

The requested animation library maps to: `focused_idle` = `drive_idle` (the existing idle, no extra clip), `look_side` = `react_gaze_*`, `respect_nod` = `react_nod`, `annoyed_shake` = `react_shake`, `surprised_reaction`, `confident_reaction`, `disappointed`, `victory_fist` = the result clip `seated_victory`, plus the optional gestures `podium_*` (greeting, congratulation) and the personal `select_idle`.

Each driver's gestures differ in the *clip itself*: `profiles.<id>.style` (`amp`, `snap`, head-tilt habit, chest involvement, brow/eye/mouth emphasis, which brow lifts) and `idle` (sway, scan, relax, groove, bounce, elegant, breathe, steady) are baked in, on top of the run-time weights, frequency, latency and playback rate. Every gesture starts and ends on the base pose; angles, per-frame speed and the place of the hands on the wheel are asserted.

**Method:** the clips are derived at the glTF level from each driver's own approved clips (head, neck, chest, spine) and the driver's own facial expressions (brows, eyelids, mouth as morph weights, since
2026-12-30, [forma-racers.md](forma-racers.md)). All twelve models are open-faced.

## Race start

`pre_race` fires once from the intro's grid phase (or the countdown when the intro is skipped or off) for drivers near the player. Mika looks confident and challenging, Daniel stays focused, Zoe is impatient, Tex stays calm, Jax challenges his neighbours; known rivals starting side by side tend to look at each other (a gaze to the partner's real side). `driver_motion` lets a reaction survive the start-pose cancel; at GO it ends or finishes by itself and hands over to the normal driving clips. The whole start remains skippable and no animation can hang: reactions are one-shots of 1.0-1.9 s.

## After the line and on the podium

`finish.lua` extends the existing graded result clips (it keeps them when reactions are off): the winner cheers loudly or restrained (`profile.finish.win`), a podium finisher who led on the final lap or lost a close finish (< 0.4 s, `limits.close_gap`; renamed from `photo_gap` in package 13 because 0.4 s is Riff Rewind's *close* limit, its *photo* limit is 0.05 s) shows disappointment or composure (`lost_lead`), a climb of >= 4 places shows satisfaction (`comeback`), a calm finisher who ended directly behind a related driver acknowledges them with a head gesture that hands over to the idle loop. Big gestures only happen after the finish, when the kart no longer needs the player.

`podium.plan` builds the ceremony beats from the **actual** finishing order: runners-up and third place choose a reaction toward the winner (or toward a related driver on the podium) after the winner's reveal, then a follow-up beat (mostly a nod: "Jax is disappointed, then acknowledges the win"). The winner keeps the victory performance; skipping the ceremony skips the beats; no menu clicks. The seed comes from the result (ids and times), so the same result always gives the same ceremony and different results differ.

**The real quarrel (UI sprint 2, package 13).** When the race the player has just finished left a real falling-out (`result.rival`, the same read of the rivalry record that the finish card shows as `RIVAL: ...`; `app/result.lua`) and both of the pair stand on the race podium, `podium.plan` aims each one's beat at the other instead of at the winner and hands the choice the quarrel's level as `grudge` (`ai/rivalry.level(peak)`, at least 3 for a rival), which `choice.lua` already knows: more shaking of the head, no cheerful nods or startled answers, a 12 % faster gesture. Nothing else changes: a quarrel with a driver who is not on the podium, a player outside the podium and a quarrel of two other drivers change nothing, the plan stays deterministic, and nothing is written back (visual only, no speech). Covered by `tests/reactions.lua` (podium quarrel block) and by the engine cases `rival-third` / `rival-winner` of `tools/validation/finish_call_probe.py`.


## Riff Rewind

`recorder.finish` attaches `clip.reaction = "event:gesture"` (what the highlighted driver's face did inside the clip window) when the feature is on. It is descriptive only: recording, selection, limits, storage format and the "temporary unless the player saves" rule are unchanged.

## Configuration

* **Setting** `gameplay.character_reactions` = `FULL | REDUCED | OFF` (Settings > Gameplay, "DRIVER REACTIONS"). REDUCED = collisions and the finish only; OFF = nothing (the legacy result clips remain). The accessibility setting REDUCED MOTION caps FULL at REDUCED. There is no second quality setting: the graphics tier decides through one field in `render/quality_presets.lua`, `reactions` = 1 (Performance, Low) / 2 (Medium) / 3 (High, Ultra), which is also what AUTO's current tier selects.
* **Levels** (`level.lua`): 1 essential (collisions, hard collisions, finish, podium); 2 + passes, duels, near misses, start (distant drivers react less often); 3 everything incl. `race_start`.
* **Master switch** `reactions.json -> enabled`.
* **Development**: `racing.reactions=OFF|REDUCED|FULL`, `racing.reaction_debug=1` (prints one `REACTION ...` line per played gesture), `racing.reaction_dry=1` (the controller decides and books everything but never requests a clip, for profiling), `racing.show_clip=<podium clip>` and `racing.review_clip=react_nod` to look at a clip.

## Performance design

Event based: the per-frame cost is one table check; the sampler runs at 5 Hz, only evaluates pairs where at least one driver is near a human player (radius 28/48/75 m by level), never creates tables per frame, and a driver far from every player is not animated at all. The face bones live in the same clips (no extra per-frame work); no run-time model, no allocation in the update path except the rare decision tables. Memory: 14 more clips per driver on disk (about 1.8 MB per driver); only the seven seated clips are part of the race model's animation set.

## Tests

* `tests/reactions.lua` (Lua, in `validate.py`): data integrity of 12 profiles / 6 relationships / 66 pairs, seeded choice and per-driver distributions, relationship behaviour of all six pairs, level gating, the `driver_motion` arbitration, the event adapter on a real session and bus (passes, clean passes, duels, near misses, incidents, malformed events, simultaneous events, cooldowns, hidden drivers, levels, re-binding, determinism, read-only), finish clips, podium plans, Riff Rewind metadata.
* `tests/test_reactions.py` (Python): clip files (rig contract, structural glTF validity, only head chain, face and in the seat the arms move, hands stay on the wheel, start/end on the base pose, loop closure, per-frame limits, amplitudes differ per driver, gaze turns to the right side, deterministic generator) and negative validation cases for `reactions.json`.
* `tools/validation/foundation.py`: structure of `reactions.json`, the six pairs equal the rivalry seeds, creative-draft status, no-speech note, clip files present.

* `tests/reactions_isolation.lua` (Lua, in `validate.py`): two real sessions on each of the five tracks run tick by tick, one with the controller bound and real clip states behind its sink; every kart value, race state, score, AI state and grudge value must stay **bit-identical** (40 s per track in `validate`, `RIFF_ISOLATION_SECONDS=240 RIFF_ISOLATION_TRACK=iron_chorus` for a full race length).
* `tools/validation/reaction_races.py` (engine, run under `xvfb-run`): native twelve-driver Legendary Set races on the five tracks with weather, reaction counts per race, script/resource errors, and an OFF/OFF/FULL identity comparison.

## Results

Everything below was measured on one development machine (Framework 16, Radeon 890M iGPU through Vulkan/OpenGL, Linux, other agent sessions running at the same time, so the machine load was high and varying: load average 5-11). No Steam Deck or other hardware was available; nothing here is a hardware acceptance.

### Build and tests (2026-11-11)

| Check | Result |
|---|---|
| `tests/reactions.lua` | PASS, 1844 checks |
| `tests/reactions_isolation.lua` | PASS: five tracks x 40 s and Iron Chorus x 240 s, 12 racers, bit-identical (155 + 51 reactions played during the runs) |
| `tests/test_reactions.py` | PASS, 18 tests (clip files, rig contract, structural glTF validity, determinism of the generator, validation negatives) |
| Python unit suite (`tests/test_*.py`, QA interpreter) | PASS, 333 tests |
| Neighbouring Lua suites (driver_motion, racers_view, graphics_quality, settings_model, select_model, results_model, rewind*, roster, racers, foundation, race_intro*, rivalry, revenge, pitstop, final_polish, hud_model, championship_finish, ui_motion, ui_accessibility, display_mode, look) | PASS |
| `./tools/defold build` | PASS, no glTF validator or resource errors (the first build failed on stale skin accessors in generated clips; fixed and covered by a test) |
| `./tools/defold smoke --display real` | PASS on the final build (five drivers, three valid laps, no script/resource errors) |
| `./tools/validate` | exit 0 on the final tree (includes `tests/reactions.lua`, `tests/reactions_isolation.lua`, the foundation validator with the new reaction rules and the 333 Python tests) |
| Semgrep `p/python` on the new Python files | 151 rules, 0 findings |

### Native races with reactions (12 drivers, Legendary Set, 3 laps, seed 731, OpenGL under a private X display)

| Case | Reactions played | Script/resource errors |
|---|---|---|
| Iron Chorus, dry | 52 | 0 |
| Razorline Riot, heavy rain + fog | 68 | 0 |
| Cathedral Circuit (Into the Cathedral), fog rolling in | 50 | 0 |
| Thunderforge, heavy rain + fog | 119 | 0 |
| Frostfire Run, heavy snow + fog | 58 | 0 |

Over the five races: `clean_pass` 133, `close_duel` 71, `overtake_completed` 36, `position_lost` 32, `pre_race` 30, `near_miss` 15, `hard_collision` 13, `collision_received` 11, `collision_caused` 6; gestures `nod` 118, `gaze` 88, `confident` 84, `surprise` 34, `shake` 23. Per driver: Rhythm 56, Nia 52, Zoe 47, Jax 44, Mika 37, Leo 36, Luca 23, Tex 16, Valen 12, Kira 12, Imani 7, Sage 5, which is the intended spread from loud to quiet. A synthetic stress study (20 seeded 240 s races in a plain Lua loop with all twelve drivers packed around the player) gave a median of 218 reactions per race, 18.5 % of consecutive gestures of one driver repeating (a uniform choice among five gestures would give 20 %), so the memory rule keeps repetition at or below chance. Not run: a full-length 11-lap race in the engine, the pit lane with reactions on, shortcuts and jumps specifically (they occur on the tracks and raised no error, but were not singled out), the close-finish case, and a multi-race session for visual repetition by a human.

### Frame time (reactions OFF vs FULL)

`tools/render_audit/benchmark.py`, Vulkan, 1920x1080 window (the window manager shim did not apply 1280x720), HIGH tier, 12 racers in racing, 30 s window, alternating OFF/FULL, 9 complete pairs:

* paired difference of the median frame time FULL - OFF: **0.00 ms** on average (range -3.7 .. +2.0 ms);
* paired change of the average fps: +1.9 % on average, standard deviation 21 %;
* frame spikes of 150-280 ms occurred in both arms (OFF 156/208/281 ms, FULL 178/179/202 ms): machine noise, not a reaction effect.

The run-to-run noise (about +-10 % even between identical runs; fps drifted from about 85 to about 36 over the series because other sessions loaded the machine) is larger than any effect that could be resolved, so this only shows that **no difference above that noise is visible**. The cost of the Lua side was measured separately in a pure LuaJIT loop (12 karts in range, 100 simulated seconds at 60 Hz): `controller.step` costs **5.3 us per frame on average** (about 0.03 % of a 16.7 ms frame), at worst 0.8 ms in the single frame of a 5 Hz sample, 133 B/frame of allocation on average (about 8 KB/s, made of the rare decision tables), and 0.007 us per frame when the feature is off. GPU cost: the gestures use bones that the skinned models already have, so there is no new draw call, texture or mesh; a GPU delta is not separately measurable here.

Memory and disk: the 7 seated clips x 12 drivers are 9.9 MB of GLB files and are part of the race models' animation sets in every mode (so they are not an effect of the switch); 7 standing/select clips x 12 drivers are 12.4 MB and are only part of the presentation models. The engine's resident memory with and without the clips was **not** measured.

### Reactions and the determinism of native races (a finding, not a bug of the feature)

The native probe races are bit-reproducible: OFF / OFF repeated, and OFF at the LOW and ULTRA graphics tiers, all gave the identical finishing time of every driver. Reactions FULL, however, changed the final lap times of the back pack by up to 0.9-3.5 s in several runs (finishing order unchanged in the comparison that checked it), although

* `tests/reactions_isolation.lua` shows the controller never changes any kart/race/score/AI/grudge value (240 s race, five tracks),
* a **dry** mode (`racing.reaction_dry=1`: the controller decides and books every reaction but never requests a clip) deviated as well, so playing clips is not the cause,
* and **OFF with 0.3 ms or 2 ms of artificial busy-wait per frame (no reactions at all)** deviated from OFF without it for all twelve drivers by up to 3.4 s.

So the native race outcome depends on the exact CPU time of every frame (most likely through the timing of physics/Bullet messages against the fixed-step ticks), and *any* additional per-frame work, from this feature or from a particle effect, shifts it. That is a property of the existing engine path and was already there; this feature is only the first change that was measured against a bit-exact baseline. Consequences: results of two native runs are comparable only when their per-frame cost is identical; the "no gameplay effect" proof for this feature is the logical one (the Lua isolation test plus the code review that the controller only reads), not a native bit comparison; and anybody who wants native bit-exactness has to fix the cadence of fixed-step message delivery, which is outside this feature. (If a later decision requires that reactions can never shift a native race, the options are a fixed-step-synchronised delivery of Bullet messages or running the reaction sampler on the fixed clock.)

## Known limitations and open items

* **Clips are derived, not authored in Blender.** They come from the driver's idle clips and face shapes at glTF level (see *Clips*). The measurements above are from the models of November 2026.
* All twelve models have open faces, so the closed-helmet rule (`face: "closed"`) is implemented but unused. A driver added later with an opaque visor needs only that field.
* The drafted relationships bias *which gesture* is shown; they have no gameplay effect and are not canon. Third place on the podium can show a short disappointed head bow depending on the draw; this is intended variety, not a rule.
* Verified only in the pure tests, not natively: the opening cinematic skip with reactions on (the start logic is covered by `tests/reactions.lua` and `tests/race_intro*.lua`), co-op split screen, Riff Rewind playback with reaction clips in the engine, the new Settings row (the Lua settings model passes; `settings-smoke` was not run), the select-screen idle on ten of the twelve drivers (Zoe and Sage were checked in the engine: with reactions on the clip `select_idle` is requested and playing, with OFF `stand_idle` plays; the other drivers use the same code path and their clips are covered by the clip tests; the head rotation of the idle loops ranges from 0.4 degrees for Sage to 13 degrees for Mika), controller input (not touched, `input-smoke` not run).
* Performance on a Steam Deck or another weak device is unmeasured; the design levers are the tier mapping, the 5 Hz sampler, the radius limits and the active-driver cap.
* Reaction counts per real race are 50-119 for twelve drivers over three laps; whether that feels right in a long session is a play-test question for the owner.
