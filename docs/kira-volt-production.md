# Kira Volt — Driver 02

The production master is `assets/blender/drivers/kira-volt.blend`. The game mesh
is `assets/processed/drivers/kira-volt.glb`; its fourteen baked animation files
live in `assets/processed/drivers/kira-volt-animations/`. All character authoring,
source saves, GLB exports and round-trip imports were performed in the live
Flatpak Blender session through MCP for Blender. No standalone Blender scripts,
external character meshes or destructive LOD0 reduction were used.

`tools/blender/benchmark_driver.py` describes the superseded October 3 Kira
reconstruction and must not overwrite this master or GLB. Character revisions
and exports use the live MCP workflow. `./tools/assets data` refreshes the
presentation/roster resources without regenerating character geometry.

## Visual authority and authorship

The supplied sheet is preserved at `assets/blender/references/kira-volt.png` and
registered in `golden-sample.json`. Its SHA-256 is
`4c765675e36352a12b077fa5681208dc59df6dc0c8df2f058e7bde20ebc32ce8`.
It is a user-supplied visual reference; its registration does not assert a
third-party redistribution license. `assets/source` was not modified.

The reference establishes the narrow tapered jaw, focused almond eyes with
amber/brown irises, small nose and restrained mouth; the asymmetric dark
graphite/brown ponytail with large cyan clumps; cropped white/charcoal technical
jacket and black top; loose tapered cargo trousers; fingerless gloves; large
layered white/black/cyan sneakers; and neck headphones with lightning graphics.
Driver `02`, checker panels and electric motifs appear on the clothing and
accessories without external sponsor branding.

Mika's approved anatomical topology and compatible cockpit bone layout supplied
an internal starting point. Kira's face proportions, eyes, brows, hair, jacket
silhouette, trouser volume, accessories, graphics, expressions and animation
attitude were separately shaped or authored. Mika's production files remain
unchanged. A neutral-material side-by-side review checked the different head,
hair and outfit silhouettes independently of cyan versus red coloring.

## Runtime contract

LOD0 has 36,936 rendered triangles, one mesh, one material and 72 skeleton bones
under one `root` bone. The master retains separate editable parts. The export
joins evaluated copies and leaves those source parts intact. No LOD1/LOD2 is
required by the current presentation contract; neither was generated implicitly.

The master uses metres, Blender Z-up and -Y forward, with identity armature scale
and rotation. Its origin is the shared seat/hip pivot. The standing review spans
approximately 1.73 m including the hair. GLB export converts to Y-up/+Z forward.
The shared kart attachment position in `racers/view.lua` remains the authority.

`Color` vertex colors provide the runtime palette. Their alpha values select
the existing skinned shader's surface responses: cloth, skin, hair, plastic and
painted metal. The existing `/game/render/mika_skinned.material` is shared shader
infrastructure, despite its historical name. There are no external runtime
textures or Blender-only shading dependencies. Every vertex has normalized
weights with at most four influences; the rig includes articulated fingers,
five ponytail bones, two strap bones and skeletal expression controls.

The GLB mesh contains the skeleton but no embedded clips. Each animation GLB
contains one fully sampled action at 24 fps. Defold's animation IDs come from
the filenames listed in `kira-volt.animationset`, following the existing Mika
contract; the glTF action's internal `Animation` label is not its Defold ID.

| Defold ID | Frames | Behavior |
| --- | ---: | --- |
| `stand_idle` | 73 | Composed standing breath, scan and headphone check |
| `garage_idle` | 73 | Seated glove check and focused scan |
| `drive_idle` | 61 | Stable seated breath and blink |
| `drive_left` / `drive_right` | 37 each | Precise steering with counterbalanced torso |
| `drive_accel` / `drive_brake` | 20 each | Short acceleration/braking reactions |
| `start_anticipation` | 49 | Focused start-line preparation |
| `drive_boost` | 20 | Quick controlled acceleration response |
| `drive_hit` | 18 | Sharp recoil, blink and recovery |
| `drive_airborne` | 37 | Restrained airborne scan and secondary motion |
| `drive_land` | 20 | Landing compression and recovery |
| `victory` | 60 | Controlled raised-hand gesture and small smile |
| `defeat` | 60 | Restrained bowed-head reaction |

`expression_review` is an authoring action, excluded from the Animation Set.
Its review frames are 1 neutral, 13 subtle smile, 25 confident, 37 determined,
49 surprised, 61 happy and 73 blink. These expressions are also used by the
runtime clips. Ponytail and strap movement is baked; no live simulation is needed.

Kira's roster `motion_clips` maps the optional countdown, boost, airborne and
landing states. Drivers without those mappings keep the existing motion behavior.
Hits retain priority, continuous boosts do not restart the clip every frame,
and race resets preserve the driver's mappings. Finishing still chooses the
existing victory/defeat IDs. The roster's handling/AI profile was preserved.

## Visual review and reproduction

Repeated passes covered proportions, face, hair, outfit, surface colors,
skinning, expressions, animation and runtime rendering. Full-body front, front
three-quarter, side, back, back three-quarter and elevated views were inspected.
Face front, three-quarter, profile and expression views were inspected. Joint
stress included raised/forward arms, steering grip, elbow/wrist movement, seated
hip/knee/ankle bends and head rotation/tilt. Export round-trip review checked an
actual steering clip on the imported GLB skeleton.

Runtime review caught and corrected inward-facing graphic triangles that hid
parts of the checker, `02` and headphone lightning with backface culling. Further
passes corrected crop-top/lapel intersections, happy-mouth teeth, trouser-number
contrast and reaction readability. The final reference review checks focused
amber eyes, a small nose, asymmetric cyan hair, cropped outfit color balance,
readable `02`, loose trousers, chunky shoes and restrained character-specific
animation. These are visual assessments, separate from the numeric validators.

Final visual assessment against the supplied sheet and Mika benchmark:

| Area | Assessment |
| --- | --- |
| Face | Focused amber/brown eyes, restrained brows and mouth, tapered jaw and small nose work in front, three-quarter and profile views. Kira's face and head silhouette differ from Mika's. |
| Hair | Asymmetric diagonal bangs, dark brown/graphite clumps, prominent cyan locks and a large rear ponytail retain the reference's electric silhouette in front, side and rear views. |
| Outfit | Cropped technical jacket, black top, white/charcoal/cyan balance, readable `02`, checker and lightning graphics, loose cargo trousers and large layered sneakers carry the reference identity. |
| Style | Smooth stylized facial shading and deliberate clothing/hair facets preserve the premium anime racing direction. LOD0 was retained without decimation. |
| Expressions | Neutral focus, small smile, confidence, determination, surprise, victory and blink were inspected close up. The expression range stays restrained. |
| Animation and skinning | Standing, seated, steering, garage, victory, defeat and reaction samples were inspected in Blender; every exported clip was loaded in Defold. Joint stress and grip checks found no significant visible collapse or accessory intersections in the reviewed poses. |
| Kart fit | Seated reach and clearance were reviewed with Riff Runner. Amp Surge-specific fit remains a future integration check. |

Use the existing debug review path to inspect any clip in Defold:

```sh
./tools/defold build
xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/render_audit/capture.py \
  --engine build/engines/debug/combined/x86_64-linux/dmengine \
  --label kira-review --driver kira_volt --kart riff_runner \
  --views none --showcase 1,2,3,4 --config racing.review_clip=victory
```

`racing.review_clip` is opt-in and restricted to a development/debug build.
It holds a known clip on the first driver for inspection without race-state
transitions replacing it. Omit it for normal race behavior. The standing clip
is an asset review pose; the race fixture still attaches the driver to a kart.
Add `--config racing.review_loop=1` to repeat a short reaction during review;
ordinary races and the default review preserve each clip's normal playback mode.

The established Riff Runner cockpit was used to review seated fit and clearance.
Amp Surge has not been authored by this task. Its final seat, steering, knee,
shoe and hair clearance must be reviewed when that kart is integrated, using
these proportions rather than deforming Kira to force a fit.

Relevant checks are `art_quality.inspect(..., require_rig=True)`,
`check_driver_clips`, `tests.driver_motion`, `tests.racers_view`, `./tools/validate`,
`./tools/defold build` and `./tools/defold smoke`. Temporary review captures,
candidate masters and diagnostic output are removed after review; the source,
mesh, clips, reference, generated resources and this production record remain.
