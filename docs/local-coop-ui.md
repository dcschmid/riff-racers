# Local Co-op lobby redesign

Reconnect now uses the shared safe quit confirmation. Back cannot discard the race directly;
KEEP RACE retains the paused session and lost slot. Owner/reclaim/tour rules remain unchanged.
See [third UI iteration](ui-third-iteration.md) for the current input and native evidence.

Current HUD update (4 November 2026): `coop/hud.lua` now shares Solo drawing helpers, Core colours and
weather words, with per-viewport geometry in `coop/hud_layout.lua`. Position/lap, time/weather,
Groove, score/feedback and speed/guidance remain separate per player. Session rules and this
lobby's join/ready/claim behaviour are unchanged. See [second UI iteration](ui-second-iteration.md)
for current native evidence and the combined 256-node budget check. Earlier verification figures
below document the lobby implementation's original baseline.


Implementation and verification record, 2026-10-08. The supplied Local Co-op
mockup guides the composition; the lobby uses the project's native Defold UI,
current roster and real device rules.

## 1. Visual changes

The screen now has a Build Your Band header, two large clipped player slots,
actual driver/kart previews, contextual action strips, a readiness panel with
two slot indicators, a real disabled/active Continue button and a compact live
device panel. P1 uses the shared cyan; P2 uses the shared orange/magenta.
Pale text, state words and checkmarks keep meaning independent of color.

The existing live menu stage provides depth behind dark panel interiors.
Shared light shafts, waveform motion and floor streaks remain subdued.
Cards enter from opposite sides. Joining, readying and leaving interpolate
brightness over 0.28 seconds; a ready check and short sweep mark confirmation.
Both-ready adds a restrained Continue pulse and slightly brighter ambience.

The refinement pass corrected device/roster text spacing, strengthened the
disabled/active button distinction, aligned preview ground lighting, added
a two-racer readiness icon and smoothed state dimming.

## 2. GUI files

- `game/ui/shell.gui`: registers the small roster-preview atlas.
- `game/ui/coop/previews.atlas`: two transparent player-preview entries.

The lobby remains runtime GUI nodes inside the existing shell. Its existing
GUI material and 512-node budget are retained.

## 3. Scripts

Lobby presentation: `game/ui/coop/lobby.lua`, `card.lua`, `layout.lua`,
`identity.lua`, `model.lua`, and the new `panels.lua`.

Shared presentation extensions: `game/ui/common/setup/surface.lua`,
`game/ui/main_menu/surface.lua`, `game/ui/common/icons.lua`, and
`game/ui/showcase/pose.lua`.

Input and entry handling: `game/ui/common/navigation.lua`,
`game/app/input_router.lua`, and `game/app/coop_flow.lua`.

Verification: `tests/lobby_model.lua`, `tests/lobby_router.lua`, and
`tools/validation/coop_shots_probe.py`. `game/content/credits.lua` is regenerated
from the legal registry. Existing unrelated working-tree changes are preserved.

## 4. Shared UI helpers reused

The lobby uses `common.setup.flow`, `skin`, `surface`, and `tokens`; common
`view`, `controls`, `motion`, `glow`, and `icons`; the title HUD tint helpers;
main-menu ambience and its procedural clipped surfaces; and the existing
showcase camera pose. Existing co-op transition sounds and shell rebuild/carry
handling remain in use. New player surfaces are cached specifications in the
shared surface helper.

## 5. Assets added

- `assets/processed/ui/coop-player-1.png`: Mika Blaze with Riff Runner.
- `assets/processed/ui/coop-player-2.png`: Jax Riot with Road Howler.
- `assets/processed/ui/coop-previews.json`: source/output SHA-256 hashes and
  reproducible render/assembly settings.

The two transparent 768×432 PNGs were rendered through the live Blender MCP
session from existing processed roster assets. Together they occupy about
472 KB on disk. Legal provenance is registered in `assets/licenses/registry.json`
and `ASSETS.md`, including the existing lettering font attribution. Source
assets and Blender masters were not edited or saved over.

## 6. Materials and shaders

No runtime material, shader, render target, particle system or dependency was
added or changed for this lobby. Preview lighting is baked into the two small
sprites. Existing premultiplied GUI surfaces supply clipped edges and dots.

## 7. Player state visualization

| State | Card presentation |
| --- | --- |
| Empty | OPEN SLOT, eligible device types, availability hint, PRESS CONFIRM TO JOIN |
| Joined | NOT READY, assigned device and owner, brighter preview, PRESS CONFIRM WHEN READY |
| Ready | LOCKED IN, READY strip, animated checkmark, stronger edge and preview |
| Unready | Returns to joined presentation; readiness check is removed |
| Left | Returns to open-slot presentation and releases ownership |
| Disconnected | DEVICE LOST, retained device label, DISCONNECTED warning and reconnect/takeover instructions; ready is cleared |

The readiness panel derives its count and slot markers from the same real
device state. The rebuild-safe carry ledger records transitions without
creating timers or listeners; initial entry establishes a silent baseline.

## 8. Device status visualization

Rows come from the existing device registry, including retained disconnected
owners. Keyboard and enumerated controllers have icons plus AVAILABLE,
IN USE - P1/P2, DISCONNECTED, UNMAPPED or NOT CONNECTED text. Status dots add
an extra visual cue. No fictional connected controller is displayed.

The compact panel displays up to three rows; larger registries show two rows
and a truthful extra-device count. Card labels still identify each owner.
Controller names are sanitized and fitted to the existing font/layout.

## 9. Join and ready flow

Keyboard can join only P1. A mapped controller joins the lowest free slot.
An assigned device confirms again to ready, and Back first unreadies and then
leaves. An available device can claim a disconnected slot under the existing
takeover rules; that operation restores its ready state. Both-ready enables
Continue to the existing Co-op Mode Select, with the existing 0.2-second guard.

Returning from Mode Select preserves the band. A fresh entry from Main Menu
resets the lobby and prompt preference, then reflects connected hardware.
Device-disconnect handling clears readiness and prevents forward navigation.
Footer prompts follow the last accepted keyboard/controller lobby action and
fall back to keyboard when no usable controller remains.

## 10. Double-input prevention

Confirm and Back use a release gate per source device and action family.
Controller A/Start aliases share the Confirm gate. A duplicate press or held
button cannot join and ready, or unready and leave, without release. A release
from another device cannot clear the owner's gate. Gates survive screen
changes so the menu-opening press cannot also join, and are cleared on
device disconnect or a full navigation reset. Other screens retain their
existing action behavior.

## 11. Responsive layout

The shared 1280×720 FIT root and safe-area frame keep the two equal-width
cards centered with a fixed design-space gap. Cards do not widen excessively
on ultrawide displays; the live background fills the extra width. Header,
readiness and device panels remain inside the frame. The shared footer uses
the visible lower safe edge, including 16:10 displays. Text fitting handles
long controller names, notices and readiness labels.

Implementation was checked against the official [GUI manual](https://defold.com/manuals/gui/),
[GUI API](https://defold.com/ref/stable/gui/) and
[gamepad input manual](https://defold.com/manuals/input-gamepads/).

## 12. Device combinations tested

Native Linux keyboard and virtual controllers were exercised through actual
Defold input events, rather than fabricated lobby state:

- Keyboard only: P1 join/ready/unready/leave; P2 correctly requires a controller.
- One controller: detection, controller-first P1 join/ready/unready/leave, and
  independent assigned-slot actions.
- Keyboard plus controller: ownership, both-ready, disconnect, reconnect,
  takeover, return from Mode Select and fresh lobby reopening.
- Two controllers: reverse connection-order joining, separate readiness,
  unready/leave/rejoin and disconnect handling.
- Held Confirm: no automatic ready after joining; the next released press works.
- Unit checks additionally cover aliases, foreign-device releases, unmapped
  controllers, disconnected generations and the press opening the lobby.

These are virtual Linux input devices, not a claim of testing physical
controller brands or other operating systems.

## 13. Resolutions tested

Native lobby/device journeys passed at 1280×720, 1920×1080, 2560×1440,
1920×1200 and 2560×1080. Screenshots were visually reviewed for spacing,
contrast and safe-area behavior. Final refinement captures also passed at
1280×720 and 1920×1080, including saved-tour Mode Select regression.
The final observed maximum is 189 GUI nodes for the two-controller journey.

## 14. Build and test results

- `./tools/defold build`: passed, including the final native capture build.
- `./tools/validate`: passed after final implementation and helper cleanup,
  including licenses/source hashes, 280 Lua files, gameplay/track simulations
  and all 137 Python tests. Lobby model: 70 assertions. Lobby router: 40 assertions.
- `./tools/defold input-smoke`: passed keyboard driving, drift, pause/resume,
  recovery and restart.
- `./tools/defold smoke --probe-timeout 900`: passed five drivers, Bullet
  ground/ramp queries and three valid laps.
- `./tools/defold coop-shots`: passed all five resolutions for lobby and
  controllers; final lobby/select/controllers capture passed at two sizes.
  The added controller-first P1 check also passed natively at 1280×720.
- `./tools/defold coop-smoke`: passed keyboard/controller and two-controller
  driving, analog/deadzone isolation, pause ownership, hot-plug/reconnect,
  viewport resize, fullscreen startup, five-track tour continuation,
  restart/progression, results and Solo controller regression. Results/tour
  completion uses the existing opt-in checkpoint fixture; ordinary input and
  driving checks use native device events.

The dedicated capture/co-op build uses `--output build/coop-lobby-qa` to keep
its native engine independent of other builds running in the shared workspace.

## 15. Limitations and cleanup

The roster previews show the existing fixed co-op racers in their default
appearance. Existing controller mapping support and
keyboard-P1 ownership rules are unchanged. The compact device panel summarizes
overflow. Existing keyboard/controller navigation remains the interaction
model; mouse joining was not introduced.

Software-rendered native QA verifies behavior and layout, not console or
target-GPU performance. Physical-controller and platform-specific checks remain.
Temporary Blender content is removed and no source master is changed. Unused
preview-paint and identity-dimming helpers are removed. Task-generated review
screenshots, QA logs and isolated build output are removed; pre-existing co-op
screenshots are restored. Existing user assets and unrelated working-tree
changes are preserved. The final diff has no whitespace errors.

## 16. Sensible next refinements

Validate physical controllers on the intended shipping platforms, including
vendor-specific reconnect behavior. If controller mapping exposes reliable
vendor glyphs, extend the existing footer helper with those prompts. The current sprites avoid a separate rendering subsystem.
