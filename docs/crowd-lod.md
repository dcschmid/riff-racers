# Crowd: people, stands, culling and budgets

Rebuilt on 2026-12-23 (owner decision: more detailed people, dressed for their track, and no stand that jumps as one block). The state before (one mesh per terrace that hopped as a whole,
people baked into the stands) is in the git history of this file.

## How it works

| Part | Where | What it does |
|---|---|---|
| Figures | `assets/blender/metal/crowd-figures.blend` / `.glb` | the parts of a person: body in one of nine outfits, head with a face, hair, headgear, arms in eight poses, things to hold; the bare stands |
| Stand maker | `tools/asset_import/crowd_build.py` (`--check` compares) | puts people together in the clothing family of the track and writes one GLB per terrace or stand. Drawn from the block's name: the same file every time |
| Placement | `crowd_entries`, `stand_people` in `tools/asset_import/layout_life.py` | every spectator block is an entry `crowd-*` of the track's `life.json`: one game object, one primitive, one draw call |
| Stands | `track.json` `landmarks`, baked into the circuit chunks | steps, rails, roofs, **without people**; the people stand at the same origin as life entries |
| Movement | `game/render/crowd.vp`, material `crowd` | every person moves on their own, on the GPU. The stand never moves |
| Clock | `move` in `game/core/environment/crowd.lua`, `racing.render_script` | bounces in the tempo of the music, its energy, the accessibility settings, the kart this view follows |
| Reactions | `game/core/environment/crowd.lua` | groups of blocks answer race events: they set how excited a block is (`crowd_react`), nothing else |
| Distance | `game/core/environment/life.lua` | reach 280 m x `prop_distance`, 30 m shrink band, then the model is disabled; distance to the nearest human viewer |
| Frustum culling | `game/render/world_pass.lua` | per object |

There is no mesh LOD and no instancing. `lod_bias` is set by the presets and read by no code.

### What a vertex knows

`TEXCOORD_0` of a `crowd-*` model is no texture coordinate:

* `u` = facing (0 to 15, sixteenths of a turn) + the person's own number between .02 and .98. Exactly 0 is a step, a rail or a lamp and stands still.
* `v` = height in the body (0 to .99), or 1 + how far down the left arm, or 2 + how far down the right arm.

From the person's number the shader draws who jumps and how high, who throws the head and who only nods, who waves and who pumps a fist. Everybody is on the beat, nobody hits it at the same moment.
More people jump the more there is to cheer: the energy of the music, a kart passing within 55 m, an event of the race.

### Tribunes

Blocks that stand within `area_gap` of each other (directly or through a neighbour) are one tribune and react together (`vfx.json`, `tracks.<id>.atmosphere.crowd`). 45 m on two tracks; **28 m on Razorline Riot, Thunderforge and Frostfire Run**.
On Razorline Riot the stands follow each other all round the lap: with 45 m 46 of its 54 blocks were one tribune, and a cheer at one place silenced nearly the whole lap for the cooldown. On Thunderforge ten of the 21
blocks, the main grandstand before the gate and the terraces opposite, were one tribune with 45 m (Sprint 6 T04-T04). On Frostfire Run it would have been the eight segments of the Thermal Hall, before and after the gate (F05-T04).

### Quality tiers

`crowd` in `game/render/quality_presets.lua` is the **share of the people on every stand** (PERFORMANCE to ULTRA .35/.50/.70/1/1), not the share of the stands. A person who stays at home shrinks to a point:
that saves pixels, not vertices. The reach (`prop_distance` .60/.75/.90/1/1.25) saves both. AUTO step 4 halves `crowd_rate`, step 5 shortens the reach by a quarter.

### Accessibility

Reduced motion and the other settings of `game/core/environment/comfort.lua` scale the whole movement (`crowd_clock.z`). A pause stops the clock.

## Rules (checked by `tools/validation/crowd_contract.py`, part of `./tools/validate`)

* No part of a crowd block or stand reaches, at kart height (0.5 m below to 3 m above the road), into the road up to the barrier line, a shortcut route or the pit lane.
  The whole model surface is tested. The layout generators test a prop's centre only, so a generator that places long props has to test the outline itself
  (`razorline_dress.out_of_pit_lane`, `razorline_dress_crowd.behind_the_barrier`).
* No `crowd-*` entry carries an `environment_animation`: a stand that swings is the defect this rebuild removed.
* Budgets per track, a little above the largest of today's values:

| Budget | Limit | Largest today |
|---|---|---|
| triangles of one crowd block (one primitive) | 48 000 | 47 266 (`crowd-riot-pair-b`, two stands in one model) |
| crowd blocks | 56 | 54 (Razorline Riot) |
| crowd block triangles | 1 250 000 | 1 223 586 (Razorline Riot) |
| built-in stand triangles | 200 000 | 177 362 (Razorline Riot) |

Every crowd block is one model of the engine's `[model] max_count` (416). Razorline Riot uses 409 of them (`riff-capacity`: WARN at 98 %). **A new block there needs a freed one**, or the limit raised
with the owner's approval (`game.project`).

## Per track

| Track | blocks | meshes | block triangles | built-in stands | their triangles |
|---|---|---|---|---|---|
| Iron Chorus | 44 | 7 | 976 545 | 25 | 60 300 |
| Razorline Riot | 54 | 11 | 1 223 586 | 58 | 177 362 |
| Cathedral of Ash | 31 | 10 | 480 720 | 17 | 34 420 |
| Thunderforge | 21 | 10 | 426 458 | 9 | 26 810 |
| Frostfire Run | 36 | 16 | 969 628 | 24 | 47 768 |

## Frame rate and engine counters

Twelve karts, HIGH, 1280x800, 60 s of racing, the laptop's power-saver profile (`docs/performance.md`). *Before* = `5a7db954` (old crowd, before the frame rate package), *after* = both packages together.
What the people cost: at 1280x720 the finished frame rate package with the old crowd ran at 96 to 102 fps on Razorline Riot (dry) and at 100 on Iron Chorus (rain); with this crowd at 95 and 95, so about 5 %.
At 2560x1440 (AUTO) it was 92 and 91 before this crowd, and 80 and 85 with it, the latter while somebody worked on the machine.

| Track | Weather | fps before | fps after | frames over 20 ms before → after |
|---|---|---|---|---|
| Iron Chorus | dry / rain | 65 / 50 | 96 / 95 | 16.4 → 0.5 % / 38.7 → 0.7 % |
| Razorline Riot | dry / rain | 67 / 58 | 100 / 89 | 13.5 → 0.5 % / 24.1 → 0.9 % |
| Cathedral of Ash | dry / rain | 84 / 57 | 124 / 110 | 4.7 → 0 % / 23.8 → 0.4 % |
| Thunderforge | dry / rain | 94 / 85 | 116 / 121 | 2.4 → 0 % / 4.5 → 0 % |
| Frostfire Run | dry / snow | 79 / 74 | 107 / 108 | 4.4 → 0 % / 8.1 → 0 % |

**Thunderforge since Sprint 6 T04-T04** (main grandstand, gallery, fans; measured old and new in turn on a quiet computer, two runs each): racing 111 → 109 fps dry and 111 → 109 in heavy rain, no frame over 22 ms. Standing
in front of the grandstand 127 → 113 fps (+1 ms per frame, 37 to 171 m away) and 126 → 114 (175 to 315 m). Grid counters 131 / 288 draw calls and 1.82 / 3.86 M vertices; the table below shows the state before it.

**Frostfire Run since Sprint 6 F05-T04** (Thermal Hall, lookouts, concert crowd; old and new in turn, 22 runs): racing 101 -> 101 fps dry (five runs each) and 103 -> 106 in heavy snow, in front of the hall 114 -> 116 (27 to 170 m away) and
110 -> 110 (102 to 266 m): no measurable difference, the game is limited by one CPU core there. Grid counters 270 -> 275 draw calls and 2.99 -> 3.80 M vertices; the table below shows the state before it. The state measured first in a pair is a few
fps faster on this laptop: change the order before a difference of 5 % is believed.

The engine's own counters on software Vulkan at the same places (*grid*: twelve karts at the start, *stand*: next to a grandstand). Two kinds of frames exist: the first number is a frame without, the second one with a
newly drawn shadow map. Millions of vertices include the shadow pass.

| Track | grid: draw calls | grid: M vertices | stand: draw calls | stand: M vertices |
|---|---|---|---|---|
| Iron Chorus | 197 / 364 → 209 / 397 | 4.77 / 8.02 → 5.78 / 10.21 | 208 / 242 → 208 / 242 | 3.80 / 6.19 → 3.52 / 5.73 |
| Razorline Riot | 180 / 368 → 196 / 397 | 4.05 / 7.41 → 4.50 / 8.13 | 136 / 212 → 143 / 221 | 3.85 / 6.02 → 3.02 / 4.75 |
| Cathedral of Ash | 178 / 339 → 190 / 358 | 1.72 / 3.26 → 2.30 / 4.32 | 174 / 234 → 174 / 234 | 1.33 / 2.27 → 1.71 / 2.93 |
| Thunderforge | 128 / 278 → 128 / 278 | 1.17 / 2.26 → 1.52 / 2.97 | 218 / 248 → 218 / 248 | 1.65 / 2.45 → 2.02 / 3.20 |
| Frostfire Run | 127 / 266 → 130 / 274 | 0.97 / 2.03 → 1.31 / 2.92 | 138 / 192 → 140 / 195 | 1.30 / 2.26 → 1.59 / 2.92 |

## Clothing families

One family per track (`TRACKS` in `crowd_build.py`), so a stand reads as that track's audience. Values are `COLOR_0` as stored in the mesh.

| Track | Who stands there | Colours |
|---|---|---|
| Iron Chorus | metal fans: denim and leather vests with patches over band shirts, long hair, bandanas, flags, scarves | gold, orange, crimson, red, white on black, denim and leather |
| Razorline Riot | rioters: cut-off vests with studs, mohawks, dyed hair, hard hats, sticks, megaphones | yellow, crimson, red, white, silver on black |
| Cathedral of Ash | pilgrims: robes with hoods, gowns, long dark or silver hair, lanterns | indigo, plum, violet, moon silver, candle gold |
| Thunderforge | forge crews in leather aprons, caped Norse fans with horned helmets, hammers, their own flag with a diamond (`prop_flag_tf`; no bolt, as on the shields) | orange, steel blue, light steel, cold white on black |
| Frostfire Run, driver's left (`ff-frost`) | the frost camp: parkas and long fur coats, wool hats, fur hoods, ear muffs, goggles, a few dragon and horned helmets, blowing horns, flags with a snowflake (`prop_flag_frost`) | cyan, ice, navy, snow, a few in orange |
| Frostfire Run, driver's right (`ff-fire`) | the fire camp: the same winter clothes, flags with a flame (`prop_flag_fire`) | fire orange, lava red, amber, charcoal, a few in ice blue |
| Frostfire Run, pit crews (`ff`) | parkas as before Sprint 6 F05-T04 | cyan, ice, fire orange, navy, snow |

`crowd_palette.py` (C03-T04) recoloured the old meshes. It was removed on 2026-12-23: a run would have written the old Cathedral crowds over the new ones.

## Changing something

* **Another person, outfit or colour:** edit the figure in `crowd-figures.blend` (live Blender, export the GLB) or the family in `TRACKS`, then `python3 tools/asset_import/crowd_build.py`.
  Nothing is hand-edited in `assets/processed/metal/crowd-*.glb`.
* **Another stand:** the bare stand is in the library too; after a change of a baked stand the circuit of its track has to be rebuilt.
* **Too expensive:** first the reach and the shares that exist, then fewer people per row (`BLOCKS`: spacing), then a second coarse mesh swapped by the distance band.
