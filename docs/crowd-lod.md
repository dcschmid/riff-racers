# Crowd, culling and LOD (Sprint 6, G09)

What exists, what it costs, which limits hold, and what to change only when a measurement asks for it.

## What exists

| Part | Where | What it does |
|---|---|---|
| Moving crowd blocks | `life.json` (`asset: crowd-*`), `game/core/environment/life.lua` | one game object per terrace of about 16 m, one model, one primitive, material `lowpoly`: one draw call each |
| Reactions | `game/core/environment/crowd.lua` | groups of blocks answer race events; no extra objects |
| Built-in stands | `track.json` `landmarks`, baked into the circuit chunks | no draw calls of their own, always as detailed as near |
| Distance | `life.lua` | reach 280 m x `prop_distance`, 30 m shrink band, distance to the nearest human viewer |
| Share and rate | `game/render/quality_presets.lua` | PERFORMANCE to ULTRA: share of blocks .35/.50/.70/1/1, updates per second 8/12/20/30/60, `prop_distance` .60/.75/.90/1/1.25 |
| AUTO pressure | same file | step 4 halves the crowd rate, step 5 shortens the reach by a quarter |
| Frustum culling | `game/render/world_pass.lua` | per object, `use_frustum` |

There is **no mesh LOD and no instancing**. `lod_bias` is set by the presets and read by no code.

## Rules (checked by `tools/validation/crowd_contract.py`, part of `./tools/validate`)

* No part of a crowd block or stand reaches, at kart height (0.5 m below to 3 m above the road), into the road up to the barrier line, a shortcut route or the pit lane.
  The whole model surface is tested. The layout generators test a prop's centre only, so a generator that places long props has to test the outline itself
  (`razorline_dress.out_of_pit_lane`, `razorline_dress_crowd.behind_the_barrier`).
* Budgets per track, a little above the largest of today's values:

| Budget | Limit | Largest today |
|---|---|---|
| triangles of one crowd block (one primitive) | 12 000 | 11 920 (Cathedral) |
| crowd blocks | 20 | 19 (Cathedral) |
| crowd block triangles | 200 000 | 176 704 (Cathedral) |
| built-in stand triangles | 800 000 | 733 278 (Razorline Riot) |

## Engine counters

Draw calls and model vertices of one frame at 1280x720, quality HIGH, 12 karts, seed 731, measured on software Vulkan (the counts do not depend on the GPU).
The larger value is a frame that also redraws the static shadows (HIGH does so every second frame). `grid` is the frozen start grid, `crowd` the raised review view
8 nodes before the first tribune (`tools/vfx_lod_profile.py` scenes).

| Track | grid draw calls | grid vertices (M) | crowd draw calls | crowd vertices (M) |
|---|---|---|---|---|
| Iron Chorus | 201 / 355 | 4.47 / 7.59 | 101 / 159 | 1.83 / 4.60 |
| Razorline Riot | 174 / 338 | 4.09 / 6.95 | 133 / 203 | 3.79 / 5.84 |
| Cathedral of Ash | 182 / 333 | 1.58 / 2.92 | 164 / 222 | 1.29 / 2.16 |
| Thunderforge | 133 / 283 | 1.11 / 2.14 | 242 / 272 | 1.70 / 2.45 |
| Frostfire Run | 127 / 266 | 0.88 / 1.84 | 142 / 196 | 1.35 / 2.25 |

**Hiding a block saves no draw call and no vertex.** `life.lua` shrinks a hidden prop to scale 0.001 and leaves its model enabled. Proven on Cathedral at node 262:
with `racing.quality_override=crowd=0` the terraces are gone from the picture, the counters are the same (193 draw calls, 1 996 230 vertices). So the tier share and
the reach save pixels only. The same code hides the fire, deco and storm props (their counters were not compared).

A change that raises a view's draw calls or model vertices by more than 10 % needs a reason. This is a manual gate: it needs an engine run.
Frame time keeps the 60 fps target of `docs/RENDERING_2_0.md`; counters say nothing about it.

## Variety, materials, draw calls

* Variety is in the meshes: vertex colours in one shared material. A new variant costs memory, **no draw call and no material**. Each track has 2 to 4 variants;
  keep at least 2 and do not add textures or a material per variant.
* **Instancing is not worth it today.** It could save at most (blocks − variants) draw calls, 2 to 15 per track, and only with every block in view.
  Defold needs ([materials manual](https://defold.com/manuals/material/)) local vertex space (`lowpoly` has it), at least one vertex attribute per instance
  (`mtx_world` is a uniform in `lowpoly.vp`) and the same constants and textures for all instances (`life.lua` sets `fog_color` and `concert` per object).
  It would take a second material and shader for the crowd. Whether equal per-object constants still batch is untested.
* Order of levers if a view gets too expensive:
  1. disable the model of a hidden prop in `life.lua` (`msg.post(model, "disable")`, `"enable"` on return), so that share and reach save draw calls and vertices.
     Proposed, **not built**; it needs a test of the native crowd animations after re-enabling;
  2. fewer or simpler **built-in stands** (by far the larger part of the spectator triangles on Iron Chorus and Razorline Riot);
  3. a second, coarse crowd mesh swapped by the existing distance band;
  4. instancing.

  Today's whole moving crowd is small: at most 19 draw calls and 0.53 M vertices on Cathedral, with every block in view.

## Near and far look

Near and far show the **same mesh**: close up single spectators with heads and arms, far off (about 80 m) a coloured, textured band on the stand. Beyond the reach a block
shrinks away over 30 m. Built-in stands never change.
