# Native Defold shell UI

Persistent `game/app/app.collection` hosts the controller, one native GUI and the
native UI audio bank. Generated static proxies reference registered scenes.
The existing generated `game/main/main.collection` remains the race collection;
its core systems and existing factory/HUD/sound interfaces are preserved.

- `game/ui/shell.gui_script`: thin screen dispatcher/lifecycle.
- `game/ui/common/view.lua`: native nodes, buttons, focus, aspect-fit canvas,
  preview images and 0.2-second scale transition; no input/state machine here.
- `common/navigation.lua`: one binding map, repeat state per physical device, .55 analog
   navigation threshold and .32s initial / .10s repeat. Held inputs must return to
    neutral across screen changes. `core/input/devices.lua` assigns devices to slots
    and uses the existing `kart/input.lua` API for normalized vehicle controls.
- `game/content/ui_themes.lua` / `common/theme.lua`: data-only decorative profiles and world-ID mappings, strict allowed fields,
  safe Default fallback and fresh colour tables. `theme_color.lua` shares contrast derivation with the HUD; Core focus/status/action,
  fonts, layout, input and timing cannot be themed. Setup/chrome/results/HUD resolve at build/session reset, and reuse existing nodes/textures.
  Global Main Menu/Settings/Credits stay Default. Registered showcase selection is a separate catalog/loader concern, refreshed on World Confirm.
  See [World-Theming](ui-fourth-iteration.md) for extension instructions, contrast limits, atlas budget and native verification.
- `common/tokens.lua` additionally holds the interaction `state` look (idle / disabled), `status` roles, panel `fill`s and `line.edge`; `common/banner.lua` is the
  status / warning / toast strip (UI sprint 2, package 01; clock-derived fade, REDUCED MOTION aware) and `common/kit_sheet.lua` a development-only QA sheet of every component
  state. See [docs/ui-design-system.md](ui-design-system.md) "Shared kit". The Controls screen is the pilot that uses them.
- `common/button_style.lua`: private rendering extracted from `view.lua`; Core focus uses the shared 55-ms constant.
  `common/feedback.lua` supplies a clock-derived 120-ms marker response, with no new nodes, timers or hit-box/label transforms.
  `view.target` marks real confirmation/disabled attempts; `view.command` remains a read-only query. Difficulty's selected underline
  uses the same pulse and keeps immediate data/launch behaviour. See [Animation and feedback](ui-fifth-iteration.md).
- `common/audio.lua`: registry-backed UI cues plus compatible highlight/stop-preview hooks. Shell sets only its current
  data theme and clears it on Race/Boot/final. Optional theme `ui_cues` accepts gain 0–1 and pitch .9–1.1 for the existing
  navigate/confirm/back/disabled sounds; no bank, resource, music or mixer ownership moves into themes.
- `intro`, `title`, `main_menu`, `track_select`, `pause`, `controls`, `settings`, `credits`: screen
  modules exposing `enter(view, state)`, optional `update(view, dt)`, `action`.
- `main_menu/`: seven shared commands, optional Continue Championship and stable Core buttons, using `common/buttons.lua` over
  the existing `view.button` focus/picking API. The official logo, ambient background modules
  and showcase resources remain. The earlier five-action four-format check used 86 nodes; the menu retains immediate input and a guarded
  230 ms leave. See [main-menu.md](main-menu.md).
- `common/setup/`: one presentation system for World Select, Track Select, Race Difficulty, Driving Assists and Local Co-op.
  `tokens.lua` uses pure `common/tokens.lua` compatibility roles and centralizes type sizes, safe margins and motion;
  `surface.lua` adapts the main-menu procedural surfaces; `skin.lua` builds clipped cards, framed previews,
  buttons, headings and arrows; its opt-in Core skin is used by World/Track Select. `scene.lua` reuses calmer main-menu ambience over the live showcase;
  `flow.lua` owns staggered entrance, reverse back motion, guarded departure and device-aware help.
  See [pre-race-ui.md](pre-race-ui.md) for layout, input contracts and validation.
- `track_select/`: `screen.lua` (dispatch, input), `world.lua` / `track.lua` (stage layouts), `rail.lua`
  (one chip per track: number plus lock/trophy/open marker), `layout.lua` (geometry), `model.lua` (unchanged pure view-model:
  lock state, best finish, copy, summaries; unit-tested in `tests/select_model.lua`). `common/icons.lua` draws trophy/lock/diamond
  from boxes and `common/widgets.lua` supplies bars, chips, wrapping and device-aware keycaps.
  Select views use at most 174 nodes in the exercised campaign states; keep each view under about 240 because `shell.gui` frees
  a deleted view's nodes only after the new one is built. The world screen's rail is explicitly a track overview;
  only registered worlds can be selected. Track preview arrows and rail chips support pointer browsing.
  `view.lua` additions are opt-in: `button(...,{disabled=true})`, `animate_buttons(dt)` with `self.animated` (eased highlight and
  nudge), `self.on_device`, `self.custom_footer`, `self.no_pop` and `background(...,bleed)` / `layout_background` (full-bleed dim layer from
  `frame.get()`). A disabled button returns `nil,"disabled"` from `view.command` / `view.hit`.
  Setup uses a 0.28 s entrance, 0.045 s panel stagger and 0.20 s guarded leave. Highlight changes slide/fade;
  same-screen rebuilds preserve the clock and focus instead of replaying entrance. No `gui.animate` and no timers.
- `difficulty/` and `assists/` (Race Setup): pure models keep data from the existing difficulty/progression APIs.
  Difficulty has one active `committed` index (the public name remains for Assists compatibility), five horizontal cards,
  a selected value block and a fixed action row. `model.move` makes Left/Right select without wrapping; Down goes directly
  to START RACE. Enter/A on any tier starts; a pointer tier click only selects. Start, Assists and Back retain button indices
  6/7/8, but their visual row is Back/Assists/Start. `state.difficulty_focus` restores the Assists opener on return.
  Difficulty's compact geometry is separate from the existing Assist panel rectangles in `difficulty/layout.lua`.
  `common/tokens.lua` is pure data; `view`, title and setup preserve their old public palettes while new Difficulty and
  Results actions use semantic surface/text/action roles. `view.button`'s optional `contrast_label` preserves dark primary
  labels under Strong UI Focus. `controls.lua` retains its toggle/stat/context helpers for existing screens.
  Assists keep their current two rows and progression promise; pause/next-race/tour snapshots are unchanged.
- Settings opts into Core `common/setup/flow.lua`/`skin.lua`, keeps the native concert showcase and reuses Credits font measurement/wrapping.
  Six icon categories lead to seven visible, scrollable option rows and a live explanation/preset/controller panel.
  `settings/widgets.lua` shares slider, selector, rounded-toggle, binding and action focus behaviour; `dialogs.lua` owns
  binding capture, explicit conflict swaps and preference-only resets. `dialog_copy.lua` supplies precise action text;
  `common/status.lua` presents existing profile flags and mapping notices, without owning their lifecycle. `core/preferences/schema.lua` owns defaults,
  validation and descriptions; `runtime.lua` applies real engine capabilities. Audio steps are 5 %. Category swaps fade
  out for 80 ms and in for 120 ms without restarting the environment. See [Settings](settings.md) for the feature and test contract.
- Pause and Controls: `common/chrome.lua` is the scaffold
  (bleed-aware background or the Pause `scrim.lua`, soft cursor, an entrance-animated header layer, any number of further
  animated `layer`s, the device-aware keycap help bar, `update` housekeeping). `common/transition.lua` holds every duration
  (entrance .24 s + .05 s panel delay, leave .15, swap .16, page .2, shake .35: all inside the 150-300 ms window) as pure
  functions of `view.time`, so a rebuilt view leaves nothing running. `common/commands.lua` maps shell commands to click
  sounds (keeps `view.lua` under its 200-line cap), `slider.lua` is the ten-bar equalizer slider, `glyphs.lua` the keycaps
  and the position-drawn face-button cluster, `dialog.lua` the confirmation card.
  - `pause/` (`model.lua` item order, confirmation copy and the pure reducer `act(carry,name,command)`; `screen.lua`; `info.lua`
    paused-race card). Order RESUME, SETTINGS, RETRY, TRACK SELECT, CONTROLS, MAIN MENU. RETRY / TRACK SELECT / MAIN MENU open a
    YES/NO dialog that replaces the list inside the same screen (`carry.confirm` + a same-screen rebuild; NO is the default; Esc,
    B or Start mean NO). RESUME, Esc, B and Start start a `carry.leave_at` fade (.15 s) and send `resume` once it ends; input is
    ignored meanwhile and the race stays frozen until then. The in-race **R** key remains an instant restart by decision.
  - `controls/` (`model.lua` rows with the engine bindings they document, cross-checked against `controls.input_binding` by
    `tests/controls_model.lua`; `table.lua`; `screen.lua`). Keyboard and controller columns live in their own layers; the column
    for the device last used (`view.input_kind`) leads at full strength and the other is dimmed, crossfading when the device
    changes. Face buttons are drawn by position (no controller-family detection exists), triggers and bumpers use generic words.
- Pause stack: `game/app/pause_flow.lua`. `state.pause_ui` is set by `flow.pause` and cleared by `flow.enter` for any screen outside
  PAUSE / HELP / SETTINGS / ASSISTS / RECONNECT, which also clears `state.settings_return`, `state.pause_focus` and the pause owner.
  While it is set the race audio stays paused, the HUD stays hidden (`hud.gui_script`), menu music is not restarted and only the pause
  owner's device navigates. Settings opened from Pause returns through `settings_back`; Replay Intro is disabled there; assists only
  apply from the next race (they are snapshotted into `state.launch` when a race starts, and a co-op tour keeps its own).
- `common/motion.lua` (pure easing/`seg`/`damp`/`hash`), `common/frame.lua` (visible canvas
  bounds for the real window, from `window.get_size()`) and `common/glow.lua` (soft
  premultiplied textures generated once with `gui.new_texture`, drawn with `BLEND_ADD`)
  support the presentation screens. Intro and title derive every animated value from
  `view.time`; they use no timers or `gui.animate`, so a skipped or rebuilt view leaves
  nothing running. A screen that must survive a same-screen rebuild (controller connect,
  F1) sets `view.carry.keep_clock=true`; `view.carry` (plain data only) and the clock
  are then preserved by `shell.gui_script`. `view.group` creates an alpha-inheriting
  container (`view.into`) so a whole column can slide/fade. `shell.gui` allows 1024 nodes
  because a deleted view's nodes are freed after the new view is built.
- Intro/title layout uses the visible bounds (`x0..x1`, `y0..y1` in canvas units) so
  full-bleed layers cover ultrawide/4:3 bars. Intro keeps a 70-unit left margin;
  title keeps 52 units, limits its official logo to `min(730, visible_width * .51)`
  and preserves the artwork's 2048:682 ratio. Its footer follows the real bottom/right
  edges. The main menu also pins its outer columns/help to visible bounds; other
  screens still use the centred 1280×720 canvas.
- `race/screen.lua`: loading, landmark title and finish overlay; Reconnect delegates to `ui/reconnect.lua`, reusing the Pause quit copy and safe common dialog.
  Reconnect Back requests a transient confirmation; only its deliberate YES leaves. Router claim/return/owner logic stays in place.
- `coop`: device lobby, independent top/bottom HUD regions and shared team results. The lobby ("BUILD YOUR BAND") uses
  `common/setup/flow`, `skin`, `scene` and cached surfaces; Co-op Select ("YOUR NEXT SET") retains `chrome` behind the thin
  `coop/screen.lua` dispatcher. Copy, card states and numbers are the pure `coop/model.lua` (`tests/lobby_model.lua`); `card.lua`
  builds clipped player slots with transparent renders of the actual fixed roster, device ownership and a READY check/sweep;
  `panels.lua` builds readiness, the disabled/active Continue button and connected/disconnected device rows.
  `identity.lua` reuses setup cyan / orange with magenta surface edges; `layout.lua` derives card rects; `cues.lua` maps
  lobby events to registry sounds. Every lobby input rebuilds the view, so a ledger in `carry` records each slot's status and
  change time: animations are pure functions of that, sounds fire only on a real change, and the first build is a silent
  baseline. The lobby takes no nav messages (`app/input_router.lua` owns it). `common/navigation.press` tracks Confirm/Back
  aliases per device until every held binding releases, including across screen changes; Continue retains its .2 s guard.
  Co-op Select keeps the focus order SINGLE RACE,
  TOUR, RESUME (saved tour only), BACK TO LOBBY. `./tools/defold coop-shots` captures both screens at 1280x720, 1920x1080 and
  2560x1440 (`racing.menu_coop_tour=2:47` seeds a saved tour for the RESUME card). See [local-coop-ui.md](local-coop-ui.md).
- `showcase`: bounded model-only stage composition with a slow camera, two light
  sweeps, restrained opaque smoke motion and pool breathing. Replace the registry
  showcase collection/camera to change the title environment. `stage.script` eases a
  blend between the menu orbit and the title pose (`pose.lua`: 45° lens ≈62 u back,
  slid sideways so the stage centre sits at 70 % of the window width; vertical fov is
  widened below 16:9 to keep the canvas-relative framing). The title blend also adds
  cyan/magenta/drum key light pools and wider sweeps. A default-zero `title_stage`
  material constant enables selective rim light, LED dot matrix and a continuous
  waveform on the existing physical screen during Title/Main Menu. The main-menu
  pose lifts the stage above its theme block, adds a venue skyline in the existing
  sky pass and enables multicolour LED tiles with `title_stage.w`. Soft GUI haze
  replaces opaque smoke clusters on these two screens. Pre-race setup retains the menu pose and skyline with dimmer GUI ambience;
  Assists opened while paused retains the frozen race background.
- `title/`: `screen.lua` owns the clock-derived entrance and 280 ms leave;
  `layout.lua` is pure geometry, `hud.lua` builds angled native GUI framing and
  device-aware copy, `ambience.lua` animates soft light, sparse dust, venue lamps,
  floor curves and the small build equalizer. The official PNG has its own atlas.
  The screen uses 111 nodes; same-screen rebuilds preserve the entrance clock and
  fresh title entries restart it. See [title-screen.md](title-screen.md) for assets,
  validation and retained visual evidence.
- `game/main/shell.lua`: additive race lifecycle, clear-input, camera-reveal and
  start/pause/retry message hooks. Uses existing countdown and restart code.

Canvas: 1280×720, centered parent with native FIT adjustment. A selection has a
high-contrast panel, left bar and `>` marker, so color is never its only cue. Fonts
reuse licensed Lato. Title and remaining legacy setup views retain their palettes. Main Menu, World/Track Select, Difficulty and Pause share pure Core surface/text/action roles through common buttons.
Migrated Difficulty distinguishes a selected underline/label from keyboard/controller focus; Start uses a stable cyan surface. Background motif/preview and
optional preview-music fields are registry content, not track-specific branches.

Keyboard: WASD/arrows navigate, Enter/Space confirm, Escape back. Gamepad: stick or
D-pad navigates, south face button (A) confirms, east (B) backs out, Start pauses.
The root proxy-host GO owns input focus and routes both gameplay and menus; the
race script receives logical player controls through the central registry. The
direct-race development entry still accepts its legacy probe input. Mouse buttons
support primary button picking; touch is prepared through the same binding.
Full touch/mobile UX and physical controller hardware review remain separate.
The gamepad probe uses a temporary Linux uinput device with the pinned Xbox 360
mapping; it exercises the actual engine driver rather than mocked Lua events.

Highlight callbacks are `on_world_highlighted(world)` and
`on_track_highlighted(track)`. Optional `preview_music` is a short cue resource,
not the full looping race music. Install `audio.listeners.world`, `.track`, and
`.stop` for a future player. Missing hooks/cues are silent; no middleware is added.

Credits use `common/setup/flow`, `skin`, `scene`, `surface`, native icons and the shared device footer.
Six sections replace the old provenance page book. Editorial content is in `game/content/credits.json`;
external entries reference `assets/licenses/registry.json` pack IDs, so creator, URL and license values are generated.
`tools/asset_import/credits_parse.py` produces `game/content/credits.lua` and `THIRD_PARTY_NOTICES.txt` through the existing
shell asset pipeline. Never edit generated output. Internal art and original AceMusic soundtrack records stay out of the
external list. Development provenance documents and all real legal files remain intact.
`credits_audit` checks external registry coverage, exact file hashes, bundled custom resources, font glyphs and the engine pin.
The reader loads one selected legal file using `sys.load_resource`, wraps with real label-font metrics, and reuses twelve
visible text nodes. No license bodies or fifty-page GUI book are instantiated at startup. Up/down or WASD browse the rail,
external list or reader. Left/right change sections or the selected notice; LB/RB change sections. PageUp/PageDown scroll
by twelve lines; mouse clicks and wheel work without hover focus. Back returns through license -> item -> list -> section
-> the actual parent menu. Entry and section motion use the shared clock, with no timers. See [Credits audit](credits-audit.md).

Type, display and motion rules (18-unit text floor, 1280x800 reference, reduced motion) are collected in [ui-design-system.md](ui-design-system.md).

## Validation

`./tools/validate` (adds `tests/pause_model.lua`, `settings_model.lua`, `controls_model.lua`, `credits_ui.lua` and `test_credits_parse.py`),
`./tools/defold build`, `smoke`, `input-smoke`, `polish-smoke`, `menu-smoke` (Pause confirmations, the pause stack, every credits section with
`SHELL_CREDITS` overflow and node checks) and `menu-finish-smoke`; `shell-shots` captures Pause, Controls, Settings and Credits. `./tools/defold menu-gamepad-smoke` requires writable
`/dev/uinput`; the fixture destroys its device and isolated save on exit.
`tests/shell.lua` verifies content lookup with multiple worlds,
preference sanitation, navigation ownership/threshold/repeat/disconnect and
asynchronous load cancellation. The menu probe sends actual keyboard input under
Xvfb, captures screens, tests repeated load/unload and persistent settings using
isolated save profiles. Negative content tests reject missing resources/IDs,
unknown worlds, invalid cameras and colliding preview names.
Evidence lives in `build/evidence/shell`; see
[game-shell-verification.md](game-shell-verification.md).
`./tools/defold coop-smoke` exercises two native virtual gamepads, joining, analog
driving, hot-plugging, pause ownership, reconnects, resize and a saved five-track
tour. Run virtual-gamepad probes sequentially because devices are globally visible.
`./tools/defold pre-race-smoke --cases keyboard,gamepad` exercises the full setup journey, all five tier commits,
held confirmation, locked-track refusal, pointer browsing, assist adjustment, return flow, race launch and profile reload.
Use `--cases layout --sizes 1920x1080,2560x1440,1920x1200,2560x1080` for the four-screen capture matrix.
`tests/setup_motion.lua` checks safe areas, the setup camera target and premultiplied procedural surfaces.

The shell now dispatches DIFFICULTY, ASSISTS and RESULTS modules. RESULTS consumes data from core/results without scoring in GUI code. Its standings viewport renders seven reusable rows, scrolls any supported field and highlights the player. RACE_FINISH is only the brief coast presentation; for solo the in-race HUD owns its finish card (the shell draws nothing there, co-op keeps its overlay; see hud.md). Results reveal state is disposable; progression commit state belongs to the app/profile.
Solo reveal cue tails are expanded from the existing cue map and stepped on the page carry clock; leaving/skipping cannot leave delayed decoration in the global audio queue. The Co-op classification cues keep their existing owner.

Solo RESULTS plays four staged pages, `podium` -> `results` -> `performance` -> `next` (`results/podium.lua`; details in results.md) (`ui/results/reveal.lua` is the page runner; `hero`, `panels`, `field` build page 1, `performance.lua` page 2, `upnext.lua` page 3, plus `banner`, `layout`, the pure `model.lua` / `pages.lua` and the audio map `cues.lua`; details in results.md). Each page keeps its own clock in the view carry (`carry.rt`, `carry.done`, `carry.guard`, reset when `carry.page` changes), so a same-screen rebuild resumes where it was without replaying sounds or motion, while the gameplay dim-in (`carry.t`) plays once. Each page uses about 130 to 150 nodes (shell.gui allows 1024). `widgets.help` gained `mode(widgets.SKIP)` for a single "confirm = skip" cap while input is blocked. Leaving results goes through `app/results_nav.lua` (`next_track`, `results_tracks`, `results_world` commands in `flow.lua`).

## Garage (removed)

The Backstage Garage (screen, 3D workshop, kart/driver selection, cosmetic loadouts and the 34 cosmetic rewards) was removed on 2026-10-23 in one commit, which
can be reverted as a whole. `ui/showcase/metal.collection` keeps the title/menu stage; its controller is `ui/showcase/stage_controller.go` (only `stage.script`).
`pose.lua` keeps the title and menu camera poses. Quick Race has no driver selection screen; World Championship now has its own registry-driven selection. For Quick Race, `roster.default_player()` returns the first starter driver on that driver's own kart
(Mika Blaze on the Hard Rock Kart). The Tab binding is now `menu_tab` (Settings pages and Championship setup sections); `garage_rotate` is gone. Main menu: QUICK RACE, WORLD CHAMPIONSHIP, MY RACING CAREER, CO-OP, SETTINGS, CREDITS, QUIT, plus CONTINUE CHAMPIONSHIP when a series is active.


## In-race HUD

The race HUD is not a shell screen: `game/ui/hud.gui_script` runs inside the race collection and
builds its nodes at runtime (`game/ui/hud/`), driven by a pure view-model (`model.lua`) that
only reads the live session. It follows the shell conventions (one `ADJUST_FIT` root, clock-driven
animation with no timers or `gui.animate`, `frame.lua` bounds for edge pinning) and shares
`motion.lua` and the view colours. Architecture, layout, callouts, data sources and
verification are in [hud.md](hud.md).

## World Championships and personal career

`championship/` provides one-screen world/driver/difficulty setup with a four-by-three
portrait grid, a large driver preview, scoped section shortcuts and a fixed Start action, a compact twelve-driver
standings screen and the animated final ceremony. `career/` provides profile
statistics, installed-world records, difficulty filters and persistent trophies.
Both reuse Core buttons, FIT coordinates, theme resolution and logical device
navigation. See [world-championships.md](world-championships.md).

The career/selection visual revision shares `championship/presentation.lua`, which
uses existing setup skins, surfaces, glows, fonts and native hit boxes.
`championship/art.atlas` contains the registered driver portraits and music-note
trophy; their exact source/output provenance is in
`assets/processed/ui/career-art.json`. No live rendering cameras or additional
3D models are instantiated for the GUI. Career opens with its world record in
focus; Up/Down moves between filters, world records and actions.

**UI Rework 2.0 (2026-11-07, [ui-rework-2-0.md](ui-rework-2-0.md)):** the presentation proxy now serves four scenes: the driver/hub stage (`select_scene`, `select_view`, own kart via `kart_preview`),
the race podium and the finale (`podium_scene`, pure layout/camera/projection in `podium`), and the trophy room. GUI screens `championship/{hub,driver_select,finish,ceremony}` sit on top
with the shared `ui/stage` kit (shade, beams, crowd, confetti, fireworks). Pure models: `hub_model`, `finish_model`, `ceremony_model`, `driver_info`, `stage_data`.

Championship show extension: `ui/presentation/show.collection` is an alternative single loaded proxy for the driver selection, podium ceremony and trophy inspection. It includes the existing post-process quad, uses the normal 3D camera/world pass and `session.showcase` lighting bridge, and draws GUI afterward. `presentation/driver_preview.lua` owns native actor lifetimes and a `model.get_go(...,"hand.R")` attachment. Dedicated per-skeleton animation sets reference unchanged production meshes. Only original identity models are shown; missing own models are explicit. `ui/championship/presentation`, `track_card`, `points_gain`, `race_results`, `standings` and the career trophy preview share the show styling; all points are read from finalized data. Details and evidence: `docs/championship-ui-overhaul.md`.
