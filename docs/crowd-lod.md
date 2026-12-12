# Crowd, culling and LOD (Sprint 6, G09)

What exists, what it costs, which limits hold, and what to change only when a measurement asks for it.

## What exists

| Part | Where | What it does |
|---|---|---|
| Moving crowd blocks | `life.json` (`asset: crowd-*`), `game/core/environment/life.lua` | one game object per terrace of about 16 m, one model, one primitive, material `lowpoly`: one draw call each |
| Reactions | `game/core/environment/crowd.lua` | groups of blocks answer race events; no extra objects |
| Built-in stands | `track.json` `landmarks`, baked into the circuit chunks | no draw calls of their own, always as detailed as near |
| Distance | `life.lua` | reach 280 m x `prop_distance`, 30 m shrink band, then the model is disabled; distance to the nearest human viewer |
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
| Iron Chorus | 180 / 334 | 4.45 / 7.57 | 101 / 159 | 1.83 / 4.60 |
| Razorline Riot | 160 / 324 | 4.07 / 6.93 | 117 / 187 | 3.69 / 5.74 |
| Cathedral of Ash | 178 / 329 | 1.50 / 2.84 | 159 / 217 | 1.14 / 2.02 |
| Thunderforge | 128 / 278 | 1.11 / 2.13 | 218 / 248 | 1.59 / 2.33 |
| Frostfire Run | 127 / 266 | 0.88 / 1.84 | 138 / 192 | 1.23 / 2.14 |

**A hidden prop's model is disabled** (`life.lua`, all four classes: crowd, fire, deco, storm). Shrinking it to scale 0.001 alone saved pixels only: the engine still
drew it with every vertex. What disabling saved, draw calls and vertices (M), before → after; quality PERFORMANCE hides the most and has no shadow pass:

| Track (PERFORMANCE) | grid draw calls | grid vertices | crowd draw calls | crowd vertices |
|---|---|---|---|---|
| Iron Chorus | 195 → 155 | 4.47 → 4.25 | 95 → 88 | 1.83 → 1.72 |
| Razorline Riot | 168 → 141 | 4.09 → 4.05 | 128 → 93 | 3.79 → 3.63 |
| Cathedral of Ash | 173 → 166 | 1.54 → 1.37 | 157 → 146 | 1.29 → 0.99 |
| Thunderforge | 126 → 114 | 1.11 → 1.05 | 236 → 202 | 1.70 → 1.46 |
| Frostfire Run | 121 → 121 | 0.88 → 0.88 | 136 → 128 | 1.35 → 1.23 |

On HIGH the same views lost 0 to 24 draw calls.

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
  1. the tier shares and reach that exist;
  2. fewer or simpler **built-in stands** (by far the larger part of the spectator triangles on Iron Chorus and Razorline Riot);
  3. a second, coarse crowd mesh swapped by the existing distance band;
  4. instancing.

  Today's whole moving crowd is small: at most 19 draw calls and 0.53 M vertices on Cathedral, with every block in view.

## Near and far look

Near and far show the **same mesh**: close up single spectators with heads and arms, far off (about 80 m) a coloured, textured band on the stand. Beyond the reach a block
shrinks away over 30 m. Built-in stands never change.

## Clothing families (Sprint 6, A05)

One family per track, so a stand reads as that track's audience. A family only changes vertex colours (tops and dyed hair; skin and legs stay), so it costs nothing at
runtime. Values are `COLOR_0` as stored in the mesh.

| Track | Tops |
|---|---|
| Iron Chorus | gold .95/.75/.10, orange .95/.42/.05, crimson .60/.05/.12, red .85/.10/.08, steel .35/.37/.42, white .88/.86/.82 |
| Razorline Riot | yellow .95/.78/.03, crimson .60/.05/.12, red .85/.10/.08, white .88/.86/.82, silver .50/.56/.64, black .05/.05/.07 |
| Cathedral of Ash | gold .95/.68/.20, plum .28/.06/.30, violet .45/.20/.70, indigo .12/.10/.42, moon silver .62/.66/.75 |
| Thunderforge | orange .95/.36/.03, steel blue .10/.22/.50, light steel .25/.45/.75, black .06/.06/.08, cold white .90/.93/1.0 |
| Frostfire Run | cyan .25/.75/.90, ice .45/.82/.92, pale ice .65/.88/.95, fire orange .95/.30/.03, navy .03/.07/.22, black .09/.09/.10, snow .90/.93/.95 |

**Applied on Iron Chorus stands only** (since I01-T04: `grandstand-iron-crowd` and its variants `-b`, `-c` on all 18 stands). Iron Chorus's stage pit blocks `crowd-block-a/-b`
were recoloured into the family too (I01-T04 follow-up: teal, blue, violet and pink tops). The moving crowd blocks of the other four tracks keep their old colours.

## Prepared far layer and standing group (Sprint 6, A05)

Both are Iron Chorus modules in `assets/processed/metal/`. Since I01-T04 `crowd-iron-group` and its mirrored variant `crowd-iron-group-b` (tops and hair swapped between the fans) are in the catalog and placed eight times, alternating, on the inside of bends (`fan_groups` in
`iron_chorus_dress.py`, at least 30 m apart); the far layer is still **not placed** (every Iron Chorus stand is passed at about 6.5 m from the barrier).

| Module | Triangles | Vertices | Use |
|---|---|---|---|
| `grandstand-iron-crowd` (near) | 10 506 | 13 287 | stands the player passes |
| `grandstand-iron-crowd-far` | 3 502 | 7 004 | same people and colours, block heads, no backs; for stands only ever seen from the front |
| `crowd-iron-group` | 684 | 1 476 | six standing fans, three poses, for the safe infield; animated by the existing crowd motion and reactions |

* The far layer is a coarse mesh, not a billboard. A first version with flat figures (1 236 triangles) turned into thin strips from along the stand and was dropped.
* Nothing swaps near and far by distance; it is chosen at placement. A runtime swap would need a change in `life.lua`.
* The group hops as one object (`oscillate`), so all six move together. It is named `crowd-*` and counts against the 20 blocks per track.

## Benchmark base (Sprint 6, A05)

What the moving crowd of each track costs today: `tools/vfx_lod_profile.py run --scene crowd --arms base,no_crowd`, quality HIGH, software Vulkan, frames that also
redraw the static shadows. Counters only, no frame-time claim.

| Track | draw calls with → without | model vertices with → without | blocks |
|---|---|---|---|
| Iron Chorus | 159 → 142 | 4 599 621 → 4 311 063 | 11 |
| Razorline Riot | 187 → 185 | 5 742 579 → 5 691 987 | 4 |
| Cathedral of Ash | 217 → 203 | 2 016 102 → 1 662 102 | 19 |
| Thunderforge | 248 → 238 | 2 328 891 → 2 082 363 | 10 |
| Frostfire Run | 193 → 188 | 2 141 853 → 1 998 753 | 14 |

Compare like with like: one repeat can set a shadow frame against a plain one. A single run did that on Thunderforge and Frostfire; their rows come from three repeats.
