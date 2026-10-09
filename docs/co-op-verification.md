# Local co-op implementation and verification

Riff Racers now supports Solo and two-player local co-op through Defold 1.13.2's
native gamepads. Co-op shares one live race world, physics update, AI field, race
clock, profile and soundtrack context. There is no networking or controller dependency.

## 1–2. Files created and modified

The exact inventory is [co-op-files.md](co-op-files.md), measured against the
workspace snapshot taken before implementation. Main additions are the device
registry/input router, generic participants, co-op results/tour/save adapters,
second-camera factory, viewport/world-pass helpers, lobby/HUD/results modules,
configuration and automated/native probes. Existing runtime, renderer, scoring,
progression, audio, menus and generated collections were extended.

`assets/source`, track JSON, track geometry and collision data were not changed.
Generated data/collections/audio voice components were refreshed with
`./tools/assets data`.

## 3. Input architecture

`core/input/devices.lua` owns PLAYER_1/PLAYER_2 assignments. Keyboard is one device
and can join only P1. A gamepad's native `action.gamepad` index selects its device
state; a reconnect creates a new generation and needs an explicit claim. Vehicle
code receives normalized steer/throttle/brake/drift/boost/recovery state. It does
not select physical controllers. Device assignments survive race setup and tour
legs, and are intentionally rejoined after restarting the game.

Enter/Start/Confirm joins; the next confirm readies; once both are ready either
joined player confirms to continue. Back unreadies, then leaves. Any two mapped
controllers can join in either order. The pausing device owns the global menu.
A disconnect freezes the whole race, identifies the missing slot, preserves the
other assignment, and allows an unassigned mapped device to claim it. A further
confirm resumes. A previously paused/results screen stays paused after recovery.
Unknown mappings show a message; raw axes never control vehicles.

Lobby additions (device rules above are unchanged): a refused join (keyboard while a
controller holds P1, or both slots taken) sets `state.lobby_notice` and the lobby says
why; Continue is held for 0.2 s after the last racer readies so a double-tap cannot skip
BAND READY; Back from an unassigned device releases a *lost* slot (`devices.release`)
instead of exiting the lobby, otherwise it exits as before; an unjoined controller cannot
drive Co-op Select but may reclaim a lost slot there. `devices.SLOTS`, `next_slot`,
`refusal`, `card` and `ready_at` expose the rules to the UI, which only draws them
(`game/ui/coop/`, see ui-architecture.md). A keyboard that is P1 while the controller
holding P2 vanishes has no unassigned device that could release the lost slot: Back leaves
P1 first, then releases P2.

The pinned Defold gamepad mapping has a zero native gate; the shared preference input layer
applies one radial steering deadzone (20 % by default) and preserves analog strength outside it.
Sensitivity and response are bounded, trigger filtering rescales remaining travel to full strength,
and these general preferences apply to both local players. Menu navigation retains its independent threshold.
Debug assignments/cameras/viewports use `racing.input_debug=1` in development builds.

## 4. Controller mappings

| Physical input | Racing | Menus |
| --- | --- | --- |
| Left stick X | Continuous steering | Horizontal navigation |
| Left stick Y | — | Vertical navigation |
| Right trigger | Analog acceleration | — |
| Left trigger | Analog brake/existing reverse | — |
| D-pad left/right | Digital steering fallback | Horizontal navigation |
| D-pad up/down | — | Vertical navigation |
| South face / A / Cross | Existing Boost/Amplify | Confirm |
| East face / B / Circle | Drift/handbrake | Back |
| Start / Options | Global pause | Pause/resume/confirm where appropriate |
| North face / Y / Triangle | Existing recovery | — |
| West face / X / Square | Reserved | — |

Existing keyboard controls and optional shoulder bindings remain. UI action
prompts use neutral labels. The actual project resource is
`game/main/controls.input_binding`; Defold's built-in mapping database is used.

## 5. Split-screen rendering

`main/cameras.lua` creates P2's independent chase camera only for co-op, retaining
the existing follow/speed/FOV behavior. `render/layout.lua` derives P1's top and
P2's bottom viewport from actual window dimensions, including odd heights.
The renderer sets each camera's aspect to its viewport width/height, then uses
`render.set_camera()` and `render.set_viewport()` with frustum culling. It clears
the full backbuffer/depth once before the disjoint world passes and restores the
full viewport for one GUI pass. Solo uses one camera/viewport/world pass.

One full-screen GUI places independent position/lap/speed/Riff/style/Groove/boost
and existing feedback indicators in both halves, labelled P1/P2, with a divider.
Pause, reconnect and results remain shared overlays. No track, Bullet world or AI
objects are duplicated, and no new off-screen render target is required.

## 6. Race, difficulty and scoring

One participant list contains humans and AI, with shared checkpoint/ranking and
standings logic. Co-op waits for both human finishes indefinitely. The existing
20-second classification limit applies to unfinished AI after the last human.
The existing five difficulty tiers retain their tuning and fair AI physics.

| Difficulty | Solo AI | Co-op AI |
| --- | ---: | ---: |
| Warm-Up | 4 | 4 |
| Opening Act | 5 | 6 |
| Headliner | 7 | 8 |
| Encore | 9 | 10 |
| Legendary Set | 11 | 10 |

Team Riff Score = P1 Riff Score + P2 Riff Score + stacking configured bonuses:
Both Finished 200; Top Five Duo 300; Double Podium 500; Perfect Duo 750.
The existing score, Style Multiplier and anti-farming rules run separately for
each human. Results show the full grid, P1/P2 markers, both performances, team
score/bonuses, shared Fans, completed challenges and unlocked rewards.

Metal World 1 Co-op Tour references the existing championship's five tracks:
Iron Chorus, Razorline Riot, Cathedral of Ash, Machine Reign and Frostfire Run.
It accumulates P1/P2 championship points, team points, Riff Score, Fans and rewards.
Bronze/Silver/Gold thresholds are 60/90/120 team points. A weak finish does not
invalidate a tour; below Bronze still completes. Setup is locked across legs.

## 7. Progression and saves

The existing host profile migrates to version 3. Solo records/settings/Fans and
unlocks are preserved. Co-op adds `coop_records` and `coop_tours`; no second save
or controller index is written. Shared Fans use one completion, both placements,
both scores and configured bonuses, with the difficulty multiplier applied once.
Challenge grants and permanent unlocks are deduplicated. The existing awarded-race
ledger and a tour-leg guard prevent repeated team grants.

Each tour leg saves before presenting Next Tour Race. Restart rejoins devices and
resumes the next track. Completed tours keep their best result per difficulty.
No mid-race persistence or additional tour payout is introduced. Existing backup,
save-failure retry and future-version protection remain active.

Both human vehicles reuse centralized SFX banks with a configured 0.5 vehicle
mix gain. Opponent engine voices, ambience and effects keep one bounded shared
pool. Countdown, race, final-lap and results soundtrack hooks remain shared.

## 8. Validation and known limitations

Checks completed:

- `./tools/validate`: passed; 146 Lua files, 66 Python tests, 117 co-op assertions,
  22 device assertions and the existing 1,171 five-track regression assertions.
- `./tools/defold build`, `smoke`, `input-smoke`, `polish-smoke`: passed.
- `./tools/defold coop-smoke`: passed the complete native journey described below.
- `./tools/defold menu-smoke`: passed the existing keyboard menu/lifecycle/settings journey.
- `./tools/defold menu-gamepad-smoke`: passed native controller menus, pause ownership,
  navigation and unplug handling.
- Native Solo finish probe: passed a full three-lap race, staged results/rewards,
  retry/countdown, track return, restart and persisted Fans/version-3 profile.
- Native audio fixture: passed the 12-racer Legendary Set recording, SFX, shared
  hooks, pause/resume and unload checks; 66.13 seconds, zero clipped samples,
  peak −14.03 dBFS. Two-human engine mixing and event ownership also pass Lua tests.

The final two probes ran against the same successful build with separate Xvfb
displays and profiles:

```sh
xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/validation/menu_finish_probe.py .cache/defold/dmengine
xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/validation/audio_probe.py .cache/defold/dmengine fixture 0 legendary_set
```

Evidence includes [split-screen HUD](../build/evidence/shell/coop-split-hud.png),
[Solo finish log](../build/evidence/shell/finish-actions.log) and
[native audio measurements](../build/audio-evidence/fixture-legendary_set-music0.json).

Pure tests
cover all 25 track/difficulty combinations, independent logical input, score
ownership/anti-farming, team bonus scenarios, multiplier/idempotence, migration,
five tour legs with reloads, and viewport calculations. Native probes use Linux
uinput devices and the real Defold/Bullet renderer/input driver.

Native tour result fixtures cross the authored checkpoints in order; they verify
classification, results and saving, rather than representing human-driven lap
times. Physical Xbox/PlayStation/unmapped hardware, Windows, low-end GPU frame
budgets and live window-manager fullscreen transitions still require manual
testing. Fullscreen startup and native resize/return dimensions are automated.
The existing audio system provides SFX and soundtrack hooks; the repository's
pending production soundtrack delivery/player remains outside this feature.
P1/P2 use the agreed existing Kira Volt/Riff Runner and Jax Riot/Road Howler entries.

## 9. Exact manual test steps

1. Run `./tools/defold run`. Select Solo with the keyboard, choose Iron Chorus and
   Headliner, start, and verify the original full-screen HUD/handling. Drive three
   laps; scroll the complete standings and continue through performance/rewards.
2. Repeat Solo using one connected controller for every menu and driving. Check
   proportional steering/triggers, D-pad fallback, boost, drift, recovery and Start.
3. Select Co-op. Enter joins Keyboard as P1; Enter readies it. Connect a controller
   in the lobby, Confirm joins P2, Confirm readies it. The shared status turns to
   BAND READY; Confirm continues (and does nothing within 0.2 s of the second ready).
   Verify Back unreadies then leaves, and one device cannot fill both slots. With a
   controller in P1 first, Enter on the keyboard must show the refusal notice.
4. Repeat with two controllers already plugged in before launch. Join the higher
   native index first. Verify P1/P2 follow join order and keyboard cannot join P2.
5. Disconnect a lobby controller: its card says CONTROLLER DISCONNECTED, the status is
   not BAND READY and Continue is withheld. Reconnect it: it is listed AVAILABLE until
   Confirm on it claims the slot (or Back on it releases the slot). Back to Lobby from
   Co-op Select keeps the joined racers; unplugging in Co-op Select disables the mode
   cards and focuses BACK TO LOBBY. Start Single Race;
   navigate world/track, difficulty and assists with each controller. Verify
   independent acceleration, steering, braking/reverse, drift and score gains.
6. Press Start on P2. Confirm both cars/AI/timer stop. P1 must not navigate this
   menu. Resume with P2. Repeat from P1; test Controls, Retry and return to menu.
7. Disconnect P2 while racing. Check the overlay names P2, P1 keeps its assignment,
   and all simulation pauses. Connect/claim a replacement with Confirm, then
   Confirm again. Check timer/checkpoints/scores continue from the paused values.
   Repeat for P1 and both controllers, including a disconnect while already paused.
8. Resize to 980×650, then 1280×720 and a tall/odd-height window. Use the platform's
   fullscreen/windowed transition and return. Verify readable independent views,
   vehicle proportions, anchored HUDs and divider with no overwritten half.
9. Complete both humans with P1/P2, a double podium, both top five, and one human
   last. Let one finish over 20 seconds ahead; results must wait for the other.
   Verify full standings, both scores, appropriate bonuses and one shared award.
10. Repeat co-op on all five named tracks and all five difficulty tiers. Check
    the configured grid counts, checkpoints, ramps/routes, AI fairness, scoring,
    vehicle SFX and shared final-lap music hooks. Use both device combinations.
11. Start Metal World 1 Co-op Tour. Finish leg 1, note Fans/rewards/tour points,
    return to Main Menu and exit. Restart, rejoin controllers, choose Resume Saved
    Tour; verify leg 2 and preserved difficulty/assists/totals. Complete all five
    legs, including a weak P2 finish, and check cumulative rating and rewards.
12. Restart again. Verify Fans, earned cosmetics/titles/badges in Garage and the
    completed tour. Launch Solo, finish a race and check its records/results and
    rewards still use the same profile without duplicate co-op awards.

## 10. Remaining TODOs

Complete the physical-controller/Windows/fullscreen-transition/performance checks
above on target hardware. Optional future work: controller glyph sets and the
existing production soundtrack integration. Online multiplayer is not implemented.
