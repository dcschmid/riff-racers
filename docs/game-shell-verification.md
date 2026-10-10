# First game shell verification

See [foundation-verification.md](foundation-verification.md) for the current difficulty
setup, full results flow, Garage, persistent progression and additional engine checks.
The earlier thin finish overlay and Coming Soon Garage notes below are superseded.

The six-category Settings redesign and expansion (2026-10-09), its native input,
persistence and graphics checks, and platform limitations are recorded in
[settings.md](settings.md). That report supersedes the historical Settings scope,
10% stepping and fixed controller deadzone notes below.

Verified on 2026-10-03 with Defold 1.13.2, Linux x86_64, Bullet and native OpenGL
under private Xvfb displays. Screenshots are actual engine output. Build/evidence
files are ignored artifacts; regenerate them with the commands below.

## Player journey

The production default now follows BOOT → INTRO → TITLE → MAIN_MENU →
TRACK_SELECT → RACE_LOADING → RACE_INTRO → RACE. The ~8 s intro plays once,
can be skipped, and can be replayed from Settings. Play selects a world then a
track; Start Race loads the selected scene, presents its landmark, and starts the
existing countdown automatically. Pause provides controls, retry and menu return.
Finishing provides a detached position/time/best-lap snapshot and retry/return
actions. No developer key is required in this journey.

| Check | Result and coverage |
| --- | --- |
| `./tools/validate` | Passed Lua gameplay, polish, racers, world-life, shell contracts, content/resource freshness, licenses/source checksums and 39 Python tests. |
| `./tools/defold build` | Passed native resource compilation; every engine probe also rebuilt a fresh archive. |
| `./tools/defold menu-smoke` | Passed complete and skipped intros, title, main menu, world/track selection, loading/reveal/countdown, manual driving, pause/help/retry, repeated scene load/unload, persistent settings, intro replay, credits, quit and both development boot modes. |
| `./tools/defold menu-gamepad-smoke` | Passed actual Linux gamepad driver input: A/B/Start, D-pad, both stick navigation axes, selection, launch, pause/return and disconnect with held input. Requires writable `/dev/uinput`. |
| `./tools/defold menu-finish-smoke` | Passed a real completed race, immutable finish snapshot, finish overlay, retry/countdown and return to Track Select. |
| `./tools/defold smoke --probe-timeout 600` | Passed the existing five-driver race over three validated laps, Bullet ground/ramp queries, 92 boosts, 14 jumps and 14 landings. Race time was 165.85 seconds. |
| `./tools/defold input-smoke` | Passed real keyboard start/acceleration, charged drift/release boost, pause/resume including frozen scenery, recovery and restart. |
| `./tools/defold polish-smoke` | Passed physical Bullet Solo traversal and paid Amplify activation/expiry. |

The menu probes use isolated save files and remove them afterward. The gamepad
fixture creates and destroys a temporary uinput device using the pinned Xbox 360
mapping; it does not mock Lua input or modify the normal gamepad database.

The input probe still tests acceleration on the actual starting grid. Its
opt-in `racing.input_probe_node=154` fixture then relocates the player onto a clear
straight using the existing spawn/Bullet interface for charged drift assertions.
This avoids the starting area's pit barrier interrupting the scripted hold. It is
disabled in normal play; no handling or AI parameters were changed to pass it.

## Visual evidence

- [Abstract intro](../build/evidence/shell/intro-worlds.png),
  [title showcase](../build/evidence/shell/title.png),
  [main menu](../build/evidence/shell/main-menu.png).
- [World selection](../build/evidence/shell/world-select.png),
  [track selection](../build/evidence/shell/track-select.png),
  [loading](../build/evidence/shell/loading.png),
  [race landmark](../build/evidence/shell/race-intro.png).
- [Normal HUD](../build/evidence/shell/race-hud.png),
  [pause](../build/evidence/shell/pause.png),
  [controller focus](../build/evidence/shell/gamepad-pause.png),
  [finish actions](../build/evidence/shell/finish-actions.png).
- [Settings](../build/evidence/shell/settings.png),
  [credits](../build/evidence/shell/credits.png),
  [asset licenses](../build/evidence/shell/asset-licenses.png).

Race regression logs are `build/evidence/runtime.log`, `input.log` and
`polish.log`; shell probe logs and captures are in `build/evidence/shell`.

## Resource budget and repair

Only one showcase or race collection proxy is resident at a time. The showcase
contains eight approved model instances, 12,164 triangles and 810,700 bytes of
referenced mesh buffers. It has no collision bodies, AI, racers or race session.
The intro uses native GUI geometry (about 105 nodes) and the title about 70 nodes plus
three runtime-generated light textures (64², 32×64, 128×2 RGBA). Transitions take 0.2
seconds, the title leave about 0.42 s; loading has no artificial minimum duration.
`./tools/defold title-shots` captures intro frames, title, title leave and menu at
1280×720, 1920×1080 and 2560×1080 into `build/evidence/title/<size>/`. These are content budgets, not measured frame rates.

The static Iron Chorus preview is an unmodified HUD-free native-engine capture
(1280×720, 223,408 bytes). Two original PCM menu cues total 36,028 bytes. Their
provenance is registered with the existing asset-license database.

The pre-existing decorative right Solo gate overlapped the driving corridor.
Its authored layout fraction was moved from .22 to .25; track/life JSON and the
complete Blender asset set were regenerated. Validation confirms matching
geometry/collision fingerprints and unchanged legal source checksums. No files in
`assets/source` were edited.

## Limits and follow-up

Settings cover master/music/SFX gains and steering deadzone; display toggles are
outside this pass. Track previews are static, and world/track music-preview
callbacks are prepared without a preview soundtrack. The Garage is implemented
(see [rewards.md](rewards.md#garage); `./tools/defold garage-shots`). Driver/Kart Select, full Results, Championship, Time Trial and
progression remain future integrations described in [game-flow.md](game-flow.md).

Linux software-rendered validation does not establish target-GPU performance,
physical controller comfort, other-platform behavior or full touch/mobile UX.
The host logs a nonfatal profiler web-server startup failure; profiler HTTP was
not validated. No script/resource errors occurred in the passing probes.

Content additions and stronger-model integration boundaries are documented in
[content-registry.md](content-registry.md) and [handoff.md](handoff.md).

## World/track select and campaign (2026-10-04)

Track unlocks, best finish and trophies (see [progression.md](progression.md)) and the redesigned select screens
(see [ui-architecture.md](ui-architecture.md)). Defold 1.13.2, Linux, software-rendered Xvfb.

| Check | Result and coverage |
| --- | --- |
| `tests/campaign.lua`, `tests/select_model.lua`, `tests/foundation.lua` | Pure Lua: first track open and the rest locked; 4th place or worse never unlocks; 3rd/2nd/1st unlock only the next; Bronze to Gold upgrade and no downgrade; tracks appended, inserted or reordered later; hostile save data; save/load, backup and read-only future version through the real profile path; once-per-race commit for solo and co-op; lock copy and summaries. Not a proof that the GUI renders. |
| `tests/test_campaign_config.py` | Negative cases for the campaign/trophy JSON. |
| `./tools/defold menu-finish-smoke` | A real autoplay race: `SHELL_CAMPAIGN` is consistent with the finishing position (Bronze at 3rd and Silver at 2nd in the two runs, each unlocking Razorline Riot, applied once), the Track Result card and the NEW tag appear, and a restarted process reloads the same status (`iron_chorus=completed:<place>:<trophy> razorline_riot=unlocked`). |
| `./tools/defold menu-gamepad-smoke` | Virtual Xbox pad on `/dev/uinput`: D-pad onto a locked track, A refused (`SHELL_LOCKED`), back again; help bar switches to `D-PAD / STICK`, `A`, `B`. |
| `./tools/defold menu-smoke`, `assists-smoke`, `input-smoke`, `smoke` | Unchanged journeys still pass (world to track to race, settings, assists, input, five-driver race). |
| `./tools/defold select-shots` | Fresh, mixed (bronze, silver, best 5th, locked) and perfect (all gold) profiles at 1280x720, 1920x1080 and 2560x1440, plus 2560x1080 and 1024x768. Output in `build/evidence/select/<size>/`; the view uses 127-144 nodes. Confirm on a locked track never leaves Track Select. |

Notes and limits: the three 16:9 sizes render identically because the canvas scales uniformly; only the dim layer and footer band
follow the real window (ultrawide and 4:3 checked). A press and a release inside one slow software-rendered frame merge in the
engine, so `select_shots_probe.py` waits for both input edges. Screenshots were inspected by eye, not by pixel diff. Physical
controller hardware, GPU frame rates and touch input were not tested. Moving between tracks is a rebuild with a 0.34 s slide/fade
in; there is no cross-fade from the previous view.

## Finish card, three-page results flow, rating vocabulary and Garage polish (2026-10-05)

Supersedes the 2026-10-04 rows below where they describe the single reveal page and SCORE DETAILS: solo results are now RESULTS ->
PERFORMANCE & REWARDS -> WHAT'S NEXT (see [results.md](results.md)). Defold 1.13.2, Linux, software-rendered Xvfb at **1280x720 only**
(1920x1080 and 2560x1440 were not captured for this change).

| Check | Result and coverage |
| --- | --- |
| `./tools/validate` (all Lua suites, 120 Python tests) | Pass (exit 0): `campaign` 117 (adds `campaign.judge` and the explicit Iron Chorus 2nd place -> Razorline Riot unlock, announced once), `results_model` 328 (three pages, difficulty vs rating rows, folded bonus row, reward kinds, unlock reveal on page 2 only, 0.8-3 s timelines, button sets incl. MAIN MENU), `hud_model` 167 (ordinal, trophy line, NEW BEST / TROPHY UPGRADED, no downgrade, no chip below the podium), `foundation` 81 (no rating shares a difficulty id or name), `garage_model` 79 (header, where-used copy), `hud_ui` 322. |
| `./tools/defold hud-shots --cases preview` (finish, finish_silver, finish_back via `HUD_SCENARIOS`) | Finish card inspected for 1st (GOLD TROPHY, TROPHY UPGRADED), 2nd (SILVER TROPHY, TROPHY UPGRADED) and 5th (no trophy, no chip, `KEEP THE RIFF GOING`). The other preview scenarios were not re-captured; `hud_ui` still passes the cluster-disjointness test with the taller centre extent. |
| `./tools/defold results-shots` (all cases, `skip`, `pad`, `persist`) | Exit 0. Every case boots RESULTS and checks `SHELL_CAMPAIGN`; all three pages are captured (`<case>-p1-final`, `-p2-final`, `-p3-final`); the worst-case page 2 (record, 3 challenges, 4 rewards, 9 bonuses, unlock) fits; MAIN MENU, NEXT TRACK, TRACK SELECT and CONTINUE navigate; a mashed Confirm triggers nothing before `ready`; the pad reaches WHAT'S NEXT; persistence across processes. 130 to 150 nodes per page (limit 300 in the probe). The banner was adjusted afterwards and `perfect` / `world` re-run. |
| `./tools/defold garage-shots` (all cases) | Exit 0, max 198 nodes (probe limit 240): header strip, swatch, `WHERE IT'S USED`, equip flow. |
| `./tools/defold menu-finish-smoke` | A real autoplay race through the three pages: one `SHELL_REVEAL done` per page, button count follows the result, retry, pause, Track Select, restart persistence. |
| `./tools/defold smoke`, `input-smoke`, `coop-smoke` | Pass (the finish coast changed from 1.2 s to 1.9 s; co-op results and the five-track tour unchanged). |

Not verified: motion timing on a GPU (software rendering lowers the frame rate, so the page timelines are clock values), physical controllers, and
window sizes other than 1280x720. The Garage kart was not enlarged: its conservative bounding box already fills the middle column
(x in [-0.363, 0.301] of the canvas, test limit [-0.38, 0.34]), so a larger kart means narrower side panels.

## Results reveal, trophies, unlocks and world achievements (2026-10-04)

Solo results reveal (see [results.md](results.md)) and the campaign additions in [progression.md](progression.md). Defold 1.13.2, Linux,
software-rendered Xvfb at 1280x720. The pure Lua tests do not prove the GUI renders; the engine rows do.

| Check | Result and coverage |
| --- | --- |
| `tests/campaign.lua` (107) | Adds world achievements: WORLD COMPLETE and PERFECT SET reported once, a combined finish, silver-to-gold upgrade to perfect, sticky flags after a track is appended, no world id means no achievement, `next_open`, hostile/legacy `worlds` data, real profile save/load with nothing re-announced. |
| `tests/results_model.lua` (235) | Real `complete.commit` to view-model: first 1st/2nd/3rd (Gold/Silver/Bronze, next unlocked once), 4th and worse (no trophy, locked, hint, no NEXT TRACK), Bronze to Silver to Gold upgrades, Gold kept after worse results, Gold replay (no NEW BEST, no unlock, unchanged save), duplicate `race_id`, assists off, walking a whole world, final track (no next track, CONTINUE), WORLD COMPLETE once, PERFECT SET once, save/load, stats and Fans copy for every difficulty, 5 to 16 racer grids, timeline length 1.5 to 3 s, input gate, every audio cue id exists in the registry, NEXT TRACK guard. |
| `./tools/validate`, `python3 -m unittest`, full Lua suites | Pass (183 Lua files). |
| `./tools/defold results-shots` | Boots `racing.boot_mode=results` (a synthetic race committed through the real rules) and checks `SHELL_CAMPAIGN` for ten cases: gold, silver, bronze, 4th and last place on a 12-racer Legendary Set grid, 5-racer Warm-Up grid, Bronze to Silver upgrade, Gold replay, WORLD COMPLETE, PERFECT SET. Screenshots at 0.45, 1.0, 1.6 s and when ready are in `build/evidence/results/1280x720/` and were inspected by eye. The view uses 139 to 184 nodes (limit 512). |
| Same, interaction cases | Confirm skips; a Down and Confirm inside the 0.3 s guard are blocked and no state changes before `ready`; `NEXT TRACK` opens Difficulty and never starts loading a race; Back from setup returns to the track stage; SCORE DETAILS then performance, rewards and back to the settled reveal shows no second reveal; TRACK SELECT opens the track stage; CONTINUE opens the world stage with the world marker. |
| Same, `pad` | Virtual Xbox pad on `/dev/uinput`: A skips, a D-pad press in the guard is ignored, D-pad and wraparound move focus, A on NEXT TRACK reaches Difficulty, B returns to Track Select; the help bar reads `D-PAD / STICK`, `A`, `B`. |
| Same, `persist` | Three processes on one profile: a finale win commits WORLD COMPLETE and PERFECT SET once; the restarted process reports every track `completed:1:gold` and `world:metal=perfect` and World Select shows `ALL GOLD - PERFECT WORLD`; a gold replay in a third process announces nothing. |
| `./tools/defold menu-finish-smoke` | A real autoplay race: one `SHELL_CAMPAIGN` commit consistent with the finishing position, the staged reveal and skip, button count matching the result, details pages returning to the settled reveal without replay, Retry into the countdown, pause to Track Select, and the saved campaign reloaded by a restarted process. |
| `./tools/defold menu-smoke`, `menu-gamepad-smoke`, `coop-smoke` | Unchanged shell, gamepad menu and co-op journeys (including co-op results pages and the five-track tour) still pass after the results changes. `smoke` and `input-smoke` were not rerun: race physics, rendering and in-race input were not touched. |

Notes and limits: the dim, waveform, trophy glow and banner motion were judged from still frames, not timed in motion on a GPU;
software rendering lowers the frame rate, so the 1.5 to 3 s reveal is a clock value, not a measured wall time. Physical controllers,
other window sizes for the results screen and audible cue quality were not tested (probes run with `sound.device=null`; the cue map only
reuses existing UI sounds). Grids larger than 12 racers are covered only by the pure window logic (`model.window`), not by a screenshot.


## Race Setup: difficulty and driving assists (2026-10-04)

Redesign of the Race Difficulty and Driving Assists screens (tier cards, previewed/committed detail panel, sliding ON/OFF
toggles, progression-promise strip, keycap help bar). No data-flow or save-format change; the linear focus order and every
probe log marker are unchanged. Architecture: `ui-architecture.md` (difficulty/, assists/, common/controls.lua).

| Check | What it proves |
| --- | --- |
| `tests/setup_model.lua` (155 assertions, pure Lua) | Tier order/names/descriptions follow the data; exactly one recommended tier (= `difficulty.default_id`); solo/co-op racer counts equal `difficulty.grid`; capped fields (synthetic track) are flagged; Fans text, bars and the +/-% reward note; unknown committed id never yields index 0; preview-vs-committed rules and device-aware hint; assist rows, defaults, effect copy per state (Auto Recovery quotes `tuning.recovery_timeout`), `set`/`flip`, kicker per origin; copy fits (`widgets.wrap`); **no track challenge defines `assists`** (the "assists never block progression" promise). |
| `./tools/defold setup-shots [--sizes ...] [--cases difficulty,assists,settings,rebuild]` | Real engine + screenshots in `build/evidence/setup/<size>/`. `difficulty`: all five tiers previewed, committed != focused, action-row Left/Right (no wrap), commit survives a trip through Assists, no race starts. `assists`: both toggles flip visually and in the profile, Left/Right on BACK never leaves the screen, Esc returns. `settings`: Assists from Settings keeps its cyan identity and returns to Settings. `rebuild`: a profile path made unwritable raises the save error, rebuilds the screen, keeps focus and shows the error. Each case asserts `SHELL_NODES <= 240` (observed 118 for both screens, 93 from Settings). |
| Sizes inspected by eye | 1280x720, 1920x1080, 2560x1440 (all four cases), plus 2560x1080 and 1024x768 (difficulty, assists): content stays on the centred 1280x720 canvas, the dim layer is full-bleed and the keycap bar follows the real window bottom. |
| `assists-smoke`, `menu-smoke`, `menu-gamepad-smoke`, `coop-smoke`, `input-smoke`, `menu-finish-smoke` | Unchanged journeys still pass on the final code (difficulty -> assists -> race with persisted toggles, Down x3 to START RACE, virtual Xbox pad, co-op tour, full autoplay race). |
| `./tools/defold results-shots --cases gold,pad` | NEXT TRACK still stops at Race Difficulty and Esc/B returns to Track Select. The `pad` case failed twice (once inside the chain, once alone) because its guard press landed after the 0.3 s results input guard (engine-side timing in `pad_next_track`); it then passed on the original code and three times in a row on the final code. Treat it as timing-sensitive, not as a Race Setup defect. |

Behaviour fixes made on the way: a click on empty space no longer triggers the focused button (`view.target`); Left/Right on
BACK in Driving Assists no longer leaves the screen; a failed save is visible and no longer resets focus; `setup_back` /
`assists_back` play the back cue.

Limits: no physical controller, GPU frame-rate or live window-resize test; motion (entrance, preview slide, toggle easing,
cursor glow, equalizer ambience) is time-derived and was judged from stills and code, not from video; gamepad keycap wording is
covered by the pure tests, and by pad navigation in `menu-gamepad-smoke`, but screenshots were keyboard-only; the co-op tour
variant of both screens ("CO-OP TOUR" context, lock notes, "LEG 1") is covered by tests and `coop-smoke` flow but was not
screenshotted; mouse clicks on tiers, panels and empty space are a manual check.

## Pause, Controls, Settings and Credits polish (2026-10-04)

This is historical verification. The Credits page book, pagination tests and node counts below were superseded on
2026-10-09 by the six-section system and on-demand license reader. Current Credits evidence: [credits-audit.md](credits-audit.md).

Pause, Controls, Settings and the Credits reader now share one scaffold (`common/chrome.lua`, `transition.lua`, `slider.lua`,
`glyphs.lua`, `dialog.lua`, `scrim.lua`). Pause asks before Retry / Track Select / Main Menu and fades out on Resume; Controls is a
two-column table that leads with the active device; Settings uses equalizer-bar sliders; Credits is generated into structured entry
cards and paginated at runtime. Architecture: `ui-architecture.md`; flow rules (pause stack): `game-flow.md`.

| Check | What it proves |
| --- | --- |
| `tests/pause_model.lua` (69), `settings_model.lua` (45), `controls_model.lua` (100), `credits_ui.lua` (2209), `setup_model.lua` (160) | Pure Lua. Pause item order, confirmation only for the three destructive items, the key reducer (NO/Esc/Start cancel a dialog, input ignored while the resume fade runs), pause-stack lifetime; 10 % slider stepping without float drift, min/max edges, caption copy; every documented binding exists in `controls.input_binding`, portable controller wording, tips verbatim, README no longer wrong; credits wrapping/pagination with a fake variable-width font (no lost character, no overflow, cards kept whole, continuation titles, no widows, node budget, contrast >= 4.5:1, opt-in bumper paging). Not a proof that the GUI renders. |
| `tests/test_credits_parse.py` (20) and `credits_audit.audit` in `./tools/validate` | Every word of ASSETS.md / AUDIO_ASSETS.md and every license file survives the transformation (token multiset, verbatim license bodies), no Markdown syntax leaks, only glyphs the label font can draw, deterministic output; negative mutations (dropped bullet or field, `Kenney`->`Kenny`, removed license word, injected Markdown, `->` glyph, removed registry creator) are caught. |
| `./tools/validate`, `./tools/defold build` | Pass on the final tree (237 Lua files). |
| `./tools/defold menu-smoke` | Real keyboard journey: Pause order, Controls and back to the same row, Pause -> Settings -> Assists -> back -> back without leaving the pause (`SHELL_PAUSE ... paused=true return=PAUSE`, no `SHELL_STATE RACE`, no menu music hook, Replay Intro unavailable), Retry / Track Select / Main Menu confirmations (NO returns, YES acts), exactly one menu-music start when leaving Pause for the main menu, Settings persistence (`SHELL_SETTINGS 0.9 true` after restart), Replay Intro as an action, **every credits page** (`SHELL_CREDITS n/total chapter nodes overflow`: each page once, `overflow=0`, page nodes <= 60), final-page clamp. |
| `./tools/defold menu-gamepad-smoke` | Virtual Xbox pad: Start and B resume through the fade, B backs out of Controls / Settings / dialogs, D-pad left/right adjusts a slider (`SHELL_VOLUME master 0.9`), D-pad right + A confirms Main Menu, bumpers turn Credits pages, disconnect with a held stick. |
| `./tools/defold shell-shots [--sizes ...] [--cases pause,settings,credits]` | Real engine screenshots in `build/evidence/shell/<size>/` at 1280x720, 1920x1080, 2560x1440, 2560x1080 and 1024x768: pause menu, three confirmations, Controls (keyboard column leads), Settings and Driving Assists from Pause, Settings minimum / blocked press, first page of every credits chapter, middle and last page. Asserts the pause stack never resumes, node budget (<= 160 observed against 240), credits overflow and no script/resource error. |
| `coop-smoke`, `menu-finish-smoke`, `assists-smoke`, `input-smoke`, `audio-smoke`, `hud-shots --cases live`, `setup-shots`, `smoke --probe-timeout 600` | Unchanged journeys still pass; `coop-smoke` now also proves a non-owner keyboard cannot move inside Settings opened by the owner pad. |

Behaviour fixes made on the way: leaving Pause for the main menu or a reconnect used to skip the menu-music hook and could leave
the race music frozen; Settings or Assists opened under Pause would have restarted menu music (guard keyed on `state.pause_ui`
now); a stale `pause_owner` survived Retry / Main Menu; the HUD would have shown over Settings and Assists opened from Pause;
`help_back` now plays the back click.

Limits: no blur behind Pause (it needs a render target); Ambience has no menu sound, so its slider answers with the navigate click only;
SFX / Music previews rely on `service.apply_group` and the engine knowing the group (no preview plays otherwise); Master scaling
every group is Defold-documented, not measurable here; the controller deadzone is fixed engine configuration, shown as read-only
information; in-race **R** stays an instant restart by decision; the Controls controller column is captured by `menu-gamepad-smoke`
(`gamepad-controls.png`) and no physical pad, GPU frame-rate or video check was done; Credits is 47 pages (36 before) because
entries now use a 648-unit reading column; the unreferenced `kenney-impact.txt` / `kenney-ui.txt` license texts and the
`Łukasz` / `Lukasz` spelling difference between ASSETS.md and the registry are pre-existing and untouched.

## Co-op lobby and Co-op Select redesign

| Check | Result |
| --- | --- |
| `./tools/validate` | New `lobby_model` and `lobby_router` suites pass with the existing ones (card states, shared status, copy tied to content, ASCII-only copy, sound events, the router's join / ready / continue / Back / lost-slot / claim / release / refusal rules, Co-op Select blocked for unjoined controllers). |
| `./tools/defold coop-shots --sizes 1280x720,1920x1080,2560x1440` | Real route Main Menu -> CO-OP with the keyboard and a uinput controller: empty, joined, ready, BAND READY, unplugged, replugged, reclaimed, continue, Back to Lobby keeps the band, unplug inside Co-op Select (modes disabled, focus on BACK TO LOBBY), plus the saved-tour Co-op Select. Asserts each state through `SHELL_LOBBY`, node budget <= 240 and no engine error. Shots are in `build/evidence/coop/<size>/` and are inspected by eye. |
