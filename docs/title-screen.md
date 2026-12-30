# Official Riffcharged Racing title screen

The title now presents the supplied chrome/neon logo above an angled subtitle frame
and a clear cyan/magenta start frame. The existing model stage remains live 3D:
title-specific lighting separates its truss, speakers and drums, a dot-matrix LED
wall surrounds a continuous animated waveform, and restrained soft haze, venue
lamps, dust and curved floor lights connect the concert and racing themes.
Existing music and the confirm cue are retained. Fonts reuse licensed Lato.

## Assets and rendering

`docs/reference/riffcharged-racing-logo.png` is the untouched supplied original (RGBA,
1800 × 600; SHA-256
`a11002c76febc4ecd47aa4e2e67134e8efc376c7f3b73ea23378d0e0804f642a`).
`assets/processed/ui/riffcharged-racing-logo.png` is a losslessly optimized copy with identical
pixels and alpha (709,923 bytes versus 748,398). It replaced the logo of the earlier name
Riff Racers on 2026-12-30 ([rebranding](rebranding-riffcharged.md)). Transparent corner pixels,
partial alpha and the original ratio are verified. Neither version is cropped.

`game/ui/title/logo.atlas` is a dedicated single-image atlas with no trimming or
padding expansion. The compiled page is 2048 × 1024, approximately 8 MiB RGBA.
It uses the project's existing linear filtering, premultiplied GUI blending and
default lossless texture profile; no global texture settings change. This retains
crisp source resolution at the tested sizes. Provenance is recorded as user-supplied
project artwork under `LicenseRef-User-Supplied-Riffcharged-Logo`, not CC0.

`lowpoly.material` and `lowpoly.fp` add a default-zero `title_stage` constant and the
small `title_stage.glsl` helper. Only the existing showcase objects receive a nonzero
constant, which fades with the title pose. No geometry, source models, render passes,
render targets, blur pipeline, dependencies or external music are added. The new
floor curve is one 256 × 96 premultiplied texture generated once at runtime and reused
by three native GUI nodes. The complete title uses 111 nodes within the shell's
512-node allocation, including rebuild overlap.

The atlas, alpha and scaling choices follow the official [atlas documentation](https://defold.com/manuals/atlas/),
[texture profiles](https://defold.com/manuals/texture-profiles/) and
[GUI layout documentation](https://defold.com/manuals/gui/).

## Motion, input and scaling

After the showcase is ready, the logo fades/scales from 0.2–0.7 s, the headline
appears from 0.5–1.0 s with a small word stagger, the subtitle from 0.8–1.3 s and
the start frame from 1.1–1.6 s. Startup falls back after 1.2 s if scene readiness is
late. Idle motion is slow: a small glow pulse, readable start-text breathing,
light-pool movement, LED/waveform movement, dust and the compact equalizer.

Input remains active during the entrance. The existing input router, keyboard,
controller detection and held-input suppression remain in use. The prompt adapts
between key/button/both wording and measures longer labels to fit the same frame.
First input plays the existing confirm cue and leaves through a 280 ms fade/slide.
One guarded completion message triggers the existing next-screen flow.

Every animated value derives from the screen clock. There are no timers or
animation callbacks. Controller connect/disconnect rebuilds preserve the clock;
returning from the menu starts a fresh entrance and resets the leave guard.

The existing 1280 × 720 native FIT root remains. `frame.get()` derives visible
canvas bounds from the actual window. The logo width is `min(730, visible_width * .51)`;
height always follows 2048:682. The left column has a 52-unit margin, the footer follows
the visible bottom edge, and version/equalizer follow the visible right edge.
The stage camera places its center at 70% of window width, widens its vertical FOV
below 16:9, and keeps the stage/portal in view. The outer right lighting tower may
crop intentionally at narrower formats; important UI remains fully visible.

## Changed files

| Files | Purpose |
| --- | --- |
| `game/ui/title/screen.lua`, `ambience.lua` | Composition, entrance/idle/leave, atmospheric layers |
| `game/ui/title/layout.lua`, `hud.lua`, `logo.atlas` (new) | Responsive geometry, angled frames, official logo |
| `game/ui/shell.gui` | Register the dedicated logo atlas |
| `game/ui/common/glow.lua` | Add the shared procedural floor-curve texture |
| `game/ui/showcase/pose.lua`, `stage.script` | Title framing, lighting and material constants |
| `game/ui/showcase/title_stage.glsl` (new), `game/render/lowpoly.fp`, `lowpoly.material` | Selective stage rim/LED/waveform response |
| `docs/reference/riffcharged-racing-logo.png`, `assets/processed/ui/riffcharged-racing-logo.png` | Preserved reference and game-ready artwork |
| `assets/licenses/RIFFCHARGED-LOGO.txt`, `registry.json`, `ASSETS.md`, `game/content/credits.lua` | Provenance, source checksum, generated credits |
| `tools/validation/title_assets.py`, `tests/test_title_assets.py` (new), `tools/validation/validate.py`, `tests/test_credits_parse.py` | Narrow supplied-artwork provenance rule, alpha/pixel tests and expected credits license |
| `tests/ui_motion.lua` | Responsive logo/spacing and procedural-texture checks |
| `tools/validation/title_shots_probe.py` | Wait for the actual showcase before taking title evidence |
| `tools/validation/runtime_probe.py`, `input_probe.py` | Faster desktop PNG capture with an isolated evidence option; acknowledge race start before injecting acceleration |
| `docs/ui-architecture.md`, `docs/title-screen.md`, `docs/reference/title-screen/` | Architecture, delivery notes and selected screenshots |

Existing unrelated Iron Chorus work was present before this task and is excluded
from this file inventory. No files beneath `assets/source` were modified.

## Verification

The first visual review prompted a second pass: the stage lighting was reduced,
the waveform was extended across the actual panel backing, and framing was checked
at desktop, tall and ultrawide sizes. Selected final captures:

- [1920 × 1080 / 16:9](reference/title-screen/1920x1080.png)
- [1920 × 1200 / 16:10](reference/title-screen/1920x1200.png)
- [2560 × 1080 / ultrawide](reference/title-screen/2560x1080.png)

Actual engine captures also passed at 2560 × 1440 and 1366 × 768. A final native-GPU
run verified 1280 × 720. Important text, original logo aspect, alpha, margins,
version label and transition remain visible at all these sizes. The screenshot
matrix uses Xvfb software rendering; it verifies composition, not GPU performance.

| Check | Result |
| --- | --- |
| Linux Defold build | PASS, including the compiled logo atlas and shaders |
| Windows `x86_64-win32` Defold build | PASS; Windows runtime unavailable here |
| `./tools/defold smoke --output build/title-qa --display real --backend opengl` | PASS: five drivers, Bullet ground/ramp queries, three valid laps |
| `./tools/defold input-smoke --output build/title-qa --backend opengl` | PASS: keyboard start/acceleration, charged drift/release boost, frozen native scenery during pause, resume, recovery and restart |
| Title keyboard/controller integration | PASS: early Space, held-key guard, Enter, virtual Xbox A/B, hotplug/disconnect, four title entries and stable 111 nodes |
| Lua syntax and UI contracts | PASS: all 268 Lua sources; shell/input/layout/motion and the existing selection, setup, results, HUD, pause, settings, garage, controls, credits and lobby suites |
| Full Python suite | PASS: 135 tests, including exact logo pixels/alpha/checksum, provenance exceptions, credits and presentation content |
| `./tools/validate` | FAIL at stale GLB geometry / changed landmark source checks while independent Iron Chorus asset work continues; no title model or track geometry was changed |

The final direct checksum comparison confirms that the current track geometry
signature and four backstage landmark assets (`backstage-cases`, `backstage-rack-wall`,
`backstage-truss-lights`, `backstage-wagon`) differ from their build manifest. These
are outside the title changes and need the independent asset build to finish.

The native Radeon 780M / OpenGL 4.6 run at an actual 1280 × 720 sampled 477 main
frames over eight seconds, with a median frame interval of 16.628 ms (about 60 FPS)
and no engine errors. This is a bounded idle-title check, not a benchmark for weak
systems or the full resolution matrix. Larger native-desktop windows were slower;
high-resolution performance still deserves profiling on target hardware.

The initial general input smoke missed its short start press on the software host.
The probe now waits for the existing `INPUT_PROBE_STARTED` acknowledgement before
accelerating. A diagnostic run then passed start, charged drift/boost, native-scenery
pause/resume, recovery and restart. Game input code was not changed.

Temporary probes, intermediate screenshots and the isolated Linux/Windows test
builds are removed after verification. Only the original logo and these three
selected screenshots remain in the explicit reference folder. Pre-existing files
and concurrent work are preserved.

The stage keeps its current stylized geometry. Haze, shafts and floor light curves
are inexpensive GUI accents; there are no true volumetrics, mirrored floor rendering
or a bloom pipeline. A physical controller and Windows runtime still need hardware
verification. Further stage geometry/material art work should follow normal visual
review rather than changing masters or rebuilding the asset roster for this screen.
