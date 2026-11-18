# Application flow

`game.project` contains the official title once: `project.title = RIFF RACERS`.
All shell logos read it through `sys.get_config_string`.

Production boot: **BOOT → INTRO → TITLE → MAIN_MENU → TRACK_SELECT (track) → DIFFICULTY →
RACE_LOADING → RACE_INTRO → RACE**. Intro plays on first launch only; any key,
controller direction/button or pointer click skips it (the hint advertises `ESC` for
keyboard and `B` for controller). Completion and skipping both save `intro_seen`
and send `intro_done` once (`flow.command` ignores it outside INTRO). It runs for
about 7.8 s of wall time (opening pulse, four genre hits, waveform collapse, logo
reveal, underline, tagline) and loads no 3D world.
Settings offers Replay Intro (an action, main menu only) and returns to Settings afterward.

Title: the camera frames the Metal stage large and right of centre (see
`game/ui/showcase/pose.lua`); the logo column enters once `state.scene_ready` (or
after 1.2 s). The first confirm/back/direction/click starts a ~0.28 s leave (prompt
punch, logo column slide/fade, dim, camera easing to the menu pose) and then sends
`title_done` once. `flow.enter` resets `state.title_leaving`. The prompt reads
`PRESS ANY KEY`, `PRESS ANY BUTTON` or, before any input with a controller
connected, `PRESS ANY KEY OR BUTTON`.

`game/app/controller.script` owns lifecycle and input ownership.
`flow.lua` lists explicit transitions/commands. `state.lua` is the small shared
presentation bridge; race modules still use `game/core/session.lua`.

Quick Race (Solo) opens Track Select directly, using the campaign recommendation on the first visit
and a valid unlocked track from the current session on return. Change World is an explicit
secondary action; Back returns to Main Menu (or Co-op Select). Left/right cycles registered content. Up/down chooses the screen's actions. The world stage is a progress hub
(tracks unlocked/completed, trophy tally, world-complete and all-gold markers). The track
stage lists every track in a rail: locked tracks stay visible and focusable but RACE SETUP is
disabled, Confirm plays the disabled cue and shakes the status panel, and `flow.command("start_race")`
refuses a locked track as a second guard. The first visit recommends the first open, uncompleted track; the track unlocked by the race just finished carries a one-time NEW tag. World Select remains available even with one world, but is not a mandatory Solo step. Difficulty shows five tiers horizontally; left/right selects immediately, and Enter/A on the
selection starts without visiting another action. Confirming Start Race unloads the showcase, asynchronously loads the selected race collection, waits
for `race_ready`, shows a skippable 1.2-second landmark shot, then automatically
starts the existing three-second countdown. No developer key starts normal play.
Retry omits the landmark shot and retains the countdown.

Enter/Escape or controller Start opens Pause: Resume, Settings, Retry, Track Select, Controls and
Main Menu, in that order. Retry, Track Select and Main Menu ask "yes or no" first (NO is the default;
Esc, B or Start mean NO); Resume, Esc, B and Start fade out in .15 s and only then resume the race. The
in-race **R** key is still an instant restart. Controls, Settings and Driving Assists (opened from Settings)
are nested screens of the pause stack (`state.pause_ui`, `game.app.pause_flow`): the race, its audio and
the HUD stay as they are, menu music is not restarted, Back returns one level (`settings_back`,
`help_back`, `assists_back`) and only Resume resumes. Replay Intro is unavailable there and assist
changes apply from the next race (a co-op tour keeps its own). Leaving to Track Select or the Main Menu
ends the stack and starts menu music once. Menu input is consumed before the race collection;
transitions clear held steering/throttle. Focus loss pauses normal racing and
clears inputs. The direct-race development mode retains the existing probe input
behavior. A finished player gets Retry / Track Select / Main Menu around existing
immutable finish stats; AI/race finish rules remain unchanged.

Co-op opens **COOP_LOBBY → COOP_SELECT**. Each device joins one slot, confirms
Ready, then either joined player continues when both are ready (BAND READY). Back first
unreadies, then leaves; an unassigned device's Back releases a lost slot, else exits
the lobby. Keyboard can join P1; any two mapped gamepads can join in
either physical order. Single Race uses the existing track/difficulty/assists
screens; Back from either selection stage returns to Co-op Select (`coop_select`), and Back to
Lobby (`coop_back`) keeps the joined racers. Metal World 1 Co-op Tour references the existing championship tracks.
Resume Saved Tour rejoins devices and loads the next leg with its saved setup.

Either assigned player pauses the whole race. The device that paused owns menu
navigation of the whole pause stack (Pause, Controls, Settings, Driving Assists). A missing assigned controller opens RECONNECT and freezes the proxy;
an unassigned mapped controller explicitly claims the missing slot. Confirm then
returns to the previous screen without resetting race progress. Reconnect Back opens a quit confirmation,
with KEEP RACE selected; cancel retains the pause and missing slot. Only deliberate YES returns to Main Menu. Co-op results
wait for both humans and show one shared standings/performance/rewards/actions
flow. A tour's completed leg is saved before Next Tour Race becomes available.

`loader.lua` permits exactly one resident showcase or race proxy. Requests made
while loading are resolved after completion/unload. The render script accepts
`active_camera` and clears stale pool/shadow data when switching. No camera is
queried during the unloaded gap. No AI, kart objects, collisions, race session or
full track is loaded in the showcase. Loading has no artificial minimum duration;
a slow-load message offers Back without blocking the UI.

## Development boot

```sh
./tools/defold run                      # production shell
./tools/defold run --boot track_select  # skip intro/title/main menu
./tools/defold run --boot race --track iron_chorus
```

`--unlock-all 1` (config `racing.unlock_all=1`) makes every track selectable so a specific track can be started
from a fresh profile. The co-op tour, `--boot race` and the probes do not pass through the lock.

Equivalent editor config keys are `racing.boot_mode = shell|race|track_select` and
`racing.track = <registry ID>`. Production default is shell. Direct race retains
ready/Enter and optional `racing.autoplay=1`; normal shell launches automatically.
Every legacy engine probe and art-capture command explicitly selects race mode.
F1 toggles normal race debug or a hidden shell state/content-count inspector.

Settings has Audio, Controls, Graphics, Gameplay, Accessibility and Credits categories.
The original five mixer gains and assists retain their saved values; new typed preferences
use an independent version-1 schema nested inside the existing progression profile.
Audio sliders step by 5 % without quantizing valid old values during migration.
Controls use a configurable 20 % default radial gate, analog response and validated physical bindings.
The context shows immediate, next-race/tour or restart timing. Changes save through `save_settings`; a failed write
leaves the session usable, retains NOT SAVED after reentry and offers RETRY SAVE. Protected profiles remain protected. Confirmed resets only restore preferences and assists.
Progress, difficulty, records, unlocks and intro-seen survive. Profiles still use
`sys.get_save_file("riff_racers", "preferences")`; probes use isolated files.
See [Settings](settings.md) for supported graphics options and verification.

## Future integration

Reserved states: DRIVER_SELECT, KART_SELECT, TIME_TRIAL.

World Championships now use CHAMPIONSHIP_SETUP (world, driver, difficulty),
CHAMPIONSHIP_STANDINGS and CHAMPIONSHIP_CEREMONY, with the independent CAREER
screen. The existing finalized results transaction commits their progress;
Continue reloads the locked series configuration. Grand Championship remains
unavailable. See [world-championships.md](world-championships.md).
SETTINGS and RESULTS are implemented (the cosmetic GARAGE was removed on 2026-10-23).

The launch request carries world/track, legacy driver/kart IDs, mode, logical human
participants, difficulty/assists and an optional tour leg. Human identities reach
the existing roster before `runtime.new`; device identities remain in the input
registry. Future Driver/Kart Select screens can update the same human entries.

`game/app/result.lua` preserves the original detached finish snapshot API and
delegates complete scoring/rewards to `core/results`. RESULTS consumes those
snapshots and offers retry, difficulty, track select, main menu or the next tour leg without
recomputing finish values. Current Groove balance is not earned Groove.

Race Setup combines immediate difficulty selection and launch, with Driving Assists reached separately from it or Settings
(`state.assists_return` records the origin). Finished races coast briefly and show live standings until classification.
Every finalized solo page then offers Race Again, Difficulty, Track Select, Main Menu and an optional Next Track / World Select.
A solo race (Quick Race or championship) opens on the 3D podium finish (real top three, your own result and the campaign news, skippable); the exits sit below it and
Results, Performance and What's Next are optional detail pages (podium -> results -> performance -> next -> podium). The race proxy is released for the podium, so Race Again loads the track again.
The World Championship hub (`CHAMPIONSHIP_SETUP`, step `setup`) replaces the old driver-first setup: Start/Continue is one press, the driver select (`step=driver`) is an optional detour. Co-op retains its performance, challenges/rewards and exit chain.
Retry starts a fresh race ID; rewards are committed before presentation. See [results.md](results.md).
The hub also says where the series stands (a card with place, points, leader and gap once a race is finished), marks each of the five races DONE / NEXT RACE / LATER, offers
`WATCH THE FINALE` first for a finished series whose finale was never watched, and names a saved series that cannot be continued or read instead of offering a Continue that would
be refused (UI sprint 2, package 08; [ui-rework-2-0.md](ui-rework-2-0.md) 2.3). Replacing a running, unreadable or unresumable series still asks first.
The standings page of a series that cannot be continued offers the hub instead of NEXT RACE (the same `main_menu.resumable` verdict), and a driver who is no longer in the game is drawn with a neutral tile.
