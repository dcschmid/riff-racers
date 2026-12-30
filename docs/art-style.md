# True Low-Poly, Game-Ready Stylized 3D

This is the authoritative global art direction for **Riffcharged Racing**. It supersedes
all earlier art targets and production quotas, including instructions in old pass
reports, Blender recipes, agent prompts and benchmark documents. Technical delivery
is described in [3d-asset-standard.md](3d-asset-standard.md); the complete gate audit
is in [art-direction-migration.md](art-direction-migration.md).

> **Direction change, owner decision 2026-11-08.** The direction was previously titled
> "Premium Stylized Low-Poly Anime Racing" and asked for detail-rich "premium" assets that were
> explicitly not allowed to read as primitive low-poly. It is now **true low-poly, game-ready
> stylized 3D, Blender-friendly**: anime influence only in *attitude, silhouette and colour
> mood, not in complexity*. The roster is **not** rebuilt automatically: Mika Blaze and the Hard
> Rock Kart (about 5.5k driver triangles, 7.3k body triangles) are the first assets to the new
> direction, the other eleven drivers and the other karts keep their earlier, denser models until
> the owner asks for a rework, so the field is deliberately mixed (see
> [roster.md](roster.md#mixed-art-direction)). Where the text below still says "premium", read it
> as "polished and readable" and never as a reason to add complexity.

The binding reference-led production process is
[3d-asset-pipeline.md](3d-asset-pipeline.md), coordinated by `riff-racers-3d` above
the installed Blender specialists. Supplied reference designs define visual
identity within this project direction; generic style skills must not reinterpret
them. Front/Side/Back guide geometry/proportions; 3/4/Hero validate visual/style
fidelity through repeated comparison and correction in live Blender MCP.

**Low-poly is a deliberate visual style: true low-poly with faceted, readable forms.**
It is still not a polygon quota and never a reason to destroy a silhouette to lower a counter.

Riffcharged Racing should look polished, colorful, charming, energetic and intentionally
stylized. Quality comes from strong silhouettes, appealing proportions, clean
polygonal shapes, good topology, expressive animation, bold color blocking,
cohesive materials, excellent lighting and attractive composition. The anime
influence stays in the attitude, the silhouette and the colour mood; it does not
ask for anime-level complexity (many small facial features, hundreds of hair or
mechanical parts). PS1-like affine/texture artefacts, automatic decimation of an
existing model and visibly unfinished primitives still do not meet this standard.

## One visual world

This direction covers drivers, karts, wheels, tracks, terrain, architecture,
vegetation, props, gameplay objects, shortcuts, traps, obstacles, hazards, pickups,
boost elements, signs, barriers, grandstands, landmarks, garage spaces, co-op
lobbies, menus/world presentation, particles, VFX, lighting, materials and decals.
Music worlds have distinct themes within this shared visual language. Global
Riffcharged Racing branding remains genre-neutral; Metal imagery belongs to its world.
Rock, Punk, Country, Pop, Electronic, Hip-Hop, Funk, Soul and future genres can
have their own worlds. Shared DNA is stylized, music-driven, energetic arcade
racing, low-poly, strong silhouettes, high readability and distinctive worlds.
This migration changes art and production rules, not race rules or unrelated UX.

## Drivers

Use stylized anime-inspired anatomy with a slightly larger head, readable hands,
clean limb silhouettes and slightly exaggerated shoes where useful. Do not default
to chibi or uncanny semi-realistic anatomy.

Faces have large expressive anime-inspired eyes, clean eyelids, readable iris and
pupil construction, controlled highlights, a deliberately simplified nose,
minimal nostril definition, a simple mouth, subtle facial planes and an appealing
cheek/jaw silhouette. Realistic lips, realistic nasal anatomy, excessive facial
topology and tiny features that only work in still renders are inappropriate.
The simplified nose and graphic eye construction are intentional style features.

Hair uses large attractive clumps, layered polygonal locks and directional flow
with a strong silhouette, rather than hundreds of tiny strands. Clothing uses
bold panels, large folds, clean layering, strong color blocks, patches and decals.
Avoid invisible microdetail; retain geometry for the costume's primary shapes.

Preserve topology for seated poses, steering, shoulders, elbows, knees, head turns
and convincing hand placement. Production rigs support driving idle, steering
left/right, acceleration/braking reactions, hits, garage idle, victory, defeat/
reaction and selection presentation. A legacy static placeholder is not proof
that a new animated production driver has passed rig/deformation review.

## Karts and wheels

Karts are chunky, graphic, distinctive arcade racing machines: compact bodies,
large wheels, strong front identity, clear side silhouette, recognizable rear,
major body panels, graphic decals and simple mechanical logic. Spend geometry
on silhouette, wheels, cockpit, body curvature, spoiler, exhaust and visible
suspension. Avoid realistic mechanical microdetail, hundreds of components and
unnecessary greebling. Keep driver, wheel and exhaust anchors usable by the game.

Wheels remain convincingly round during motion and gameplay, with attractive
tire profiles and readable rims. Close-up wheels can use more geometry than race
or distant wheels. Judge roundness from oblique and garage views as well as side
views; a tiny historical wheel quota is never a reason to accept visible faceting.

## Geometry guidance: quality first

These are initial **soft LOD0 production ranges**, measured as rendered triangles,
not source polygons. They are neither ceilings nor minimum acceptance thresholds.

| Asset | Initial guidance |
| --- | --- |
| Primary driver | Approximately 15k–30k for the earlier drivers; the true low-poly Mika Blaze is about 5.5k |
| Hero kart body (separate wheels excluded) | Approximately 20k–40k for the earlier karts; the true low-poly Hard Rock Kart body is about 7.3k |
| Individual close-up wheel | Approximately 2k–6k (8k–24k for four instances); the Hard Rock wheels are 320 each |
| Tiny prop | Approximately 100–2k |
| Medium prop | Approximately 1k–10k |
| Hero prop | Approximately 5k–40k |
| Modular architecture unit | Approximately 3k–50k |
| Vegetation unit | Approximately 500–15k |
| Landmark | Approximately 10k–100k |
| Large set piece | Approximately 20k–200k; subdivide spatially when useful |

Allow higher counts for silhouette, face, hands, hair, clothing, deformation,
wheel roundness or presentation. Lower counts can be excellent when the design
supports them. No test, exporter or verifier may reject an asset solely for
exceeding these ranges. The shared policy emits an advisory warning above twice
a category's upper reference to prompt accidental-growth investigation and scene
profiling; warnings never trigger automatic reduction. Environment assets without
a declared category receive metrics, not a crude whole-environment quota.

Optimize only after silhouette, proportions, style, deformation, materials and
in-game appearance work. Establish a measured performance problem before changing
geometry. Assess realistic racer counts, visible geometry, instances, material
bindings, draw calls, overdraw, frame time and memory together.

## Tracks and environments

Use large readable shapes, stylized terrain, simplified architecture, chunky
structures, attractive polygonal cliffs/rocks, clustered foliage masses,
simplified trunks, stylized shrubs and graphic grass. Recognizable silhouettes,
large landmarks and modular construction take priority over tiny clutter and
texture noise. Avoid photogrammetry, scanned realism and mismatched realistic assets.
Props have a strong primary form, limited secondary forms and restrained tertiary
detail. Gameplay objects require especially clear recognition at speed.

Clearly separate racing surfaces, off-track terrain, shortcuts, hazards, traps,
jumps, obstacles and interactables. Preserve route entrances, checkpoint sight
lines, collision correspondence and gameplay silhouettes. Existing language uses
white/orange road edges, muted terrain, readable steel barriers, cyan boost and
magenta Solo accents; evolve it deliberately rather than obscuring its meaning.
Lighting must reveal the road and the kart against scenery. Readability at speed
is part of art quality, not a reason to remove environment identity.

## Metal world

Metal is a stylized interpretation: oversized speakers, amplifiers, stage
structures, stylized steelwork, dramatic arches, chains, flame motifs, concert
lights, exaggerated industrial forms, strong rock formations, banners and
controlled Metal imagery. Do not make everything dark, dirty, realistic or noisy.
Use blue/violet shadows and steel with confident warm accents and useful midvalues.
The five tracks retain their individual identities: Iron Chorus festival,
Razorline Riot rock/road energy, Machine Reign machinery, Cathedral Circuit
moonlit gothic ruin and Frostfire Run cold/warm contrast. Preserve their
existing gameplay, routes and collision while art is rebuilt in later tasks.
Their measured palettes, material codes, facet rule and advisory budgets are in the
[World 1 art standard](engineering/track-engineering-sprint-6/art-standard.md).

## Materials, shading and lighting

Prefer clean stylized PBR-compatible concepts: bold base colors, controlled
roughness, selective decals and limited normal detail. No photoreal scans,
excessive grunge, noisy material networks or Blender-only shader dependencies.
PBR-compatible authoring does not mean the current engine shader imports a Blender
node graph; use the explicit Defold material contract in the technical standard.

Use stylized smooth shading, selected hard edges, intentional polygonal planes,
bevels where valuable and clean highlight behavior. Do not make every surface
flat-shaded. Preserve authored normals, UVs and material information in masters;
export preparation must not silently discard details needed by the design.

Lighting provides readable silhouettes, clear roads, foreground/background
separation and distinct track identities, with cinematic staging for presentation.
Avoid muddy darkness and uncontrolled emissive color. The existing opaque
palette shader, toon transitions, practical light pools and 4× MSAA are usable
foundations. No complex Blender-only shader graph is required.

## Rendering 2.0 look (Iron Chorus, Razorline Riot)

Technology and numbers: [RENDERING_2_0.md](RENDERING_2_0.md). The art rule behind it: **the improvement comes from lighting,
materials, atmosphere, depth, landmarks and controlled effects, not from polygon count.** Dark is never invisible; readability beats
effects. These two tracks keep the shared Riffcharged Racing identity (chunky karts, bold colour blocks, vertex-colour materials,
no photorealism); their current binding uses no textures. New textures require the explicit runtime integration in the asset standard.
Their **look tables** (`environment.look`) let the same renderer give two clearly different worlds.

| | Iron Chorus: metal festival | Razorline Riot: thrash / punk industrial night |
|---|---|---|
| light | bright outdoor sun, blue sky, bright clouds, strong warm key, cool violet shadows | setting dusk, rose-magenta key, plum fill, hard violet shadows |
| palette | blue sky, orange fire, red, black, steel grey, controlled cyan accents, stage colours | red, black, deep violet, steel, orange fire |
| finish | exposure 1.03, saturation 1.16, contrast 1.07, soft warm bloom, vignette .09 | exposure .95, saturation 1.04, contrast 1.20, red-orange bloom, vignette .22 |
| surfaces | warm sheen on grey asphalt, gold fretboard on the Guitar Bridge, steel/amp metal reflecting the sky | dark asphalt with red neon sheen, steel reflecting violet sky, red rim light |
| landmarks | Main Stage with the 85 m horned **Skull Titan**, Guitar Bridge (fretboard and the 71 m **guitar monolith**), Speaker Jump, Amp Canyon | Riot Arena gantry, the **Riot Citadel** at the end of the Blade Line, Razor Bridge, Core Pit presses, driftwall ring, skyline and cranes |
| mood | energetic, spectacular, celebratory | aggressive, dangerous, dirty, intense |

Rules: emissive means a surface with code 0 (logos, arrows, warning strips, stage LED, neon, windows, flames); only those bloom. Real
shadows come from the sun only. Fire is a model + embers + smoke + a flickering light pool, never a lone sprite. Karts and drivers are
not redesigned; they receive only the new rim and hemisphere light. A landmark must read at race speed from at least 150 m.

## VFX and presentation

Dust, sparks, flames, smoke, speed streaks, impacts, debris and pickups use graphic,
stylized effects rather than hyperreal simulation. Control brightness, clutter and
overdraw so effects reinforce speed and object readability.
Garages, co-op lobbies and selection scenes use simplified intentional geometry,
strong staging, stylized lighting and clear driver/kart focus with the same material
language. Menu/world illustrations and decals share the color and shape discipline.
Do not redesign unrelated UX logic during art production.

## Blender MCP and non-destructive delivery

Build with primitives, extrusions, bevels, controlled subdivision, modular parts,
clear topology, simple UVs, reusable components, predictable modifiers, simple
materials and decals. Do not require delicate sculpting to make the pipeline work.
Do not automatically decimate an asset above an old or new preferred range.

SOURCE MASTER → export preparation on copies → separately requested LODs → runtime.
The source `.blend` retains the quality master. LOD0 is the intended hero model for
close-up, garage and selection. LOD1 is normal racing; LOD2 is distant racers or
environment; extra environment LODs are optional. Reductions operate on independent
meshes/files, preserve silhouette, facial readability, wheel shape, kart identity
and gameplay-important features, and never overwrite LOD0. Explicit LOD manifests
record source checksum and required variants. No automatic LOD switching is claimed
until runtime integration exists. Preserve original texture resolution; make hero,
gameplay and distant conversions from masters into separate outputs.

## Review and first benchmarks

Objective checks cover nonempty meshes, normals, colors, materials, texture
availability, valid indices/transforms, rig/weights, animation duration, successful
GLB export and source/LOD preservation. They report counts and growth warnings;
they do not pretend to judge artistic taste. Visual review covers front, side,
rear, three-quarter, gameplay, garage and deformed poses in Blender and Defold.

**Mika Blaze, Riff Runner and representative Metal environment assets** establish
the new standard before roster-wide rebuilding. Mika's eyes must read as anime,
her nose stay simple, hair use attractive large clumps and clothes strong shapes.
Riff Runner must be chunky and polished, with round wheels. Environments visibly
belong to the same world. Existing models and old recipe results remain migration
backlog until reviewed; this policy migration does not certify their appearance.
Do not regenerate all twelve drivers, twelve karts or all five tracks now.
