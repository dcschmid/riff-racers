# First-demo devlog screenshot handoff

For brimframe.de, “Riff Racers: The Road to the First Demo”. Captured 11 October 2026 from the current working project, Defold 1.13.2, base commit `e9a76d8b8070ca832ad3d6f41e50d504c272e09e` plus the pre-existing uncommitted work. Selection restricted to tracks 1–3 as requested. The first public demo is **currently targeted for December 2026**; these images show work in progress.

Use the `-1920.webp` files on the website. Keep the PNG originals for archival use or larger layouts. All originals are **2560 × 1440**, all web copies **1920 × 1080**, all **16:9**. Display the whole image without an additional cover crop.

## Track / world — Cathedral Circuit (track 3)

- Original: `riff-racers-devlog-track-wip.png`
- Web: `riff-racers-devlog-track-wip-1920.webp`
- Shows: the rising bend at the Grand Apse, stained-glass windows, torchlit railings, stone arches and the moonlit skyline. HUD-free in-engine presentation.
- Selection: the curve leads into the scene, the elevated road remains readable, and the blue/orange windows establish an identity distinct from the other two screenshots. Chosen over higher overviews with large empty outer areas and lower views with obstructing pillars.
- **Caption:** Cathedral Circuit takes shape: a moonlit bend beside the Grand Apse. Track design and scenery are still work in progress.
- **Alt text:** A red kart on a curving elevated road beside glowing blue and orange cathedral windows, with gothic towers and a full moon behind.
- Placement: near **“The five tracks”**.
- WIP note: current scenery and layout, shown with a presentation camera. Layout and scenery are still evolving; this presentation image alone does not demonstrate collision behaviour.

## Driver + kart — Mika Blaze / Riff Runner on Iron Chorus (track 1)

- Original: `riff-racers-devlog-driver-kart-wip.png`
- Web: `riff-racers-devlog-driver-kart-wip-1920.webp`
- Shows: Mika and the complete Riff Runner in a front three-quarter view on Iron Chorus's actual starting grid, with Nova Pulse and Ella Rune behind. HUD-free in-engine presentation.
- Selection: Mika's face, hair, clothes, the kart silhouette and wheels remain readable at website size. All six currently registered drivers and all five karts were reviewed; this pairing has the strongest current detail. The final camera leaves space around the main kart instead of cropping its wheels or bumper.
- **Caption:** Mika Blaze in the Riff Runner — one current WIP pairing as we work toward twelve drivers and twelve karts.
- **Alt text:** Mika Blaze sits in the red, white and black Riff Runner kart on Iron Chorus's starting grid, with two other racers behind.
- Placement: near **“Twelve drivers, twelve karts”**.
- WIP note: the current runtime catalog has **six drivers and five karts**, with a five-entry default race roster. Twelve of each is the intended direction, not a completed roster claim. The differences in art maturity remain visible.

## Gameplay — Razorline Riot (track 2)

- Original: `riff-racers-devlog-gameplay-wip.png`
- Web: `riff-racers-devlog-gameplay-wip-1920.webp`
- Shows: Mika, Jax Riot and Miles Groove approaching the opening bends after the opening jump, at about 7.88 seconds of the first lap. The live HUD shows lap 1/3, position 1/5 and 89 km/h.
- Selection: three fully visible karts, readable road and turn signs, and a strong violet/orange environment. Compared nearby moments and a HUD-free run; retained the normal HUD to communicate current gameplay and race context.
- **Caption:** A close opening lap on Razorline Riot. Racing, handling and AI are still being tuned.
- **Alt text:** Three karts race toward a left-hand bend on Razorline Riot, surrounded by glowing red signs and grandstands, with the current race HUD visible.
- Placement: near **“The racing still needs work too”** or **“Why release a demo?”**.
- WIP note: captured during a continuous race using the existing autoplay driver and normal physics, AI, chase camera and live HUD. No review-node placement, synthetic HUD scenario or staged extra racers was used for this image.

## Capture and selection record

Captured directly from the game window on AMD Radeon 780M / Vulkan. The supported **ULTRA** preset, **100% render scale** and **dynamic resolution OFF** were selected through launch arguments. Native window capture was 2560 × 1440; there was no upscale. The game retains its authored lighting, shaders, post-processing and effects. UI/debug overlays, desktop chrome and cursor are absent from the two presentation shots; the gameplay shot retains only its normal game HUD.

The PNGs are exact copies of the selected captures: no crop, exposure adjustment, colour correction, retouching, compositing or generated imagery. WebP copies use Lanczos downsampling to 1920 × 1080 and quality 92; visually compared against the originals. No fourth image was selected because the three images already cover environment, character design and action with all three requested tracks represented.

Presentation camera changes were temporary, applied only to an isolated capture archive, and the original `game/main/showcase.lua` was restored byte-for-byte. Capture framing, for reproduction with the existing `showcase.lua` coordinate convention:

- Cathedral: `review_node=64`, `review_speed=0`, `autoplay=0`; camera offset `{11,12,-24}`, target `{0,8,34}`, vertical FOV 55 degrees. The existing review mode parks other racers away from the presentation scene.
- Mika: normal Iron Chorus grid, `review_driver=mika_blaze`, `review_kart=riff_runner`, `autoplay=0`; camera offset `{2.65,1.6,3.8}`, target `{0,.60,0}`, vertical FOV 34 degrees.
- Gameplay: unmodified normal chase camera, `autoplay=1`, five-driver smoke race; capture about 10 seconds after runtime ready. Exact frame timing depends on runtime speed.

## Validation and current limitations

- Original camera restored; normal project settings unchanged. No source art, geometry, collisions, production screenshots or pre-existing working changes were edited for this handoff.
- Final `./tools/defold build`: **PASS**, after restoring the original camera.
- Final `./tools/validate`: **PASS**: track, license and source-hash checks, syntax and gameplay/UI checks covering 312 Lua files, and all 149 Python tests. The initial run reported Cathedral's existing `GLB geometry stale` and `Landmark source changed` errors; the final run passed those checks. This screenshot task did not rebuild or change track assets. The images document the project at capture time.
- `./tools/defold smoke`: **PASS** against the restored normal build: five drivers, Bullet ground/ramp queries and three valid laps. The finish screenshot was also reviewed. This separate Xvfb check is functional verification, not a hardware performance measurement.
- The current renderer logged particle-emitter capacity warnings in the festival captures on both HIGH and ULTRA. No emitter capacity or effect content was changed for the images; the selected frames show what the current build actually rendered. The captures are not an FPS or performance claim. The selected launches also logged a startup `Could not find '@render' socket` message before the scenes loaded; no Lua script or resource errors occurred during those captures.

## Original capture checksums

- `riff-racers-devlog-track-wip.png`: SHA-256 `4d04a97eda433512dd64c27deee4e2c494475a71088ba8f2685af3a76e64fc3a`; 3,423,750 bytes. Web copy: 158,432 bytes.
- `riff-racers-devlog-driver-kart-wip.png`: SHA-256 `bc5be2f0b8480d17c8499e06b5ecac6ec660cd522a11830aaf3431a648ca865e`; 3,510,514 bytes. Web copy: 281,916 bytes.
- `riff-racers-devlog-gameplay-wip.png`: SHA-256 `ca64a226c70798a7655bb5d22b9d2ad3f4ba17d9d29fcad42730d12c790a3cf7`; 3,712,386 bytes. Web copy: 300,776 bytes.
