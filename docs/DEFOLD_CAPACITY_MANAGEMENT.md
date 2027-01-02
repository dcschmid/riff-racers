# Defold capacity management

Defold 1.14.0 sizes its pools from `game.project`. When a pool is too small the engine does not stop the build: the race simply fails to start
(`The game object instance could not be created since the buffer is full (2048)`), followed by Lua errors such as
`could not find component 'model' when resolving '(null)'`. This happened repeatedly while the roster grew (model 304 -> 320, factory 128 -> 256, collection instances 2048 -> 4096).
`./tools/riff-capacity` derives the needed sizes from the project instead of from a hand-kept formula, checks them on every build and validation, and proposes (never applies by itself) new values.

* Tool: `tools/riff-capacity` (package `tools/riff_capacity/`), tests `tests/test_riff_capacity.py`.
* Engine facts below were read from the pinned toolchain (bob.jar `meta.properties`, the `dmengine` binary, compiled `.collectionc`), not from memory. `riff-capacity verify-keys` repeats that check.
* Measured values come from the real engine (bisection, see "How the numbers are proven"). Everything the tool cannot prove is printed as **UNBEKANNT**.

## 1. How the limits work (Defold 1.14.0)

* **One pool per loaded collection ("world").** Component pools (`model`, `factory`, `sound`, `particlefx`, `collisionobject` ...) and the game-object table (`collection.max_instances`) exist once per collection that is loaded:
  the persistent `app.collection`, and the one race/presentation collection a collection proxy has loaded. `game/app/loader.lua` loads **exactly one proxy at a time and loads the next only after `proxy_unloaded`**,
  so there are always two worlds (the app shell and one scene) with separate pools, and no pool ever holds two scenes.
* **Bob's build-time count.** Bob writes, per collection, the number of components of each type into the compiled `.collectionc` (`component_types`, class `ComponentsCounter`). The engine uses the smaller of that count and the `game.project` value (observed: Bob counted 133-146 factory components in the Valen-era collections and the engine still logged `buffer is full (128)`, see `docs/valen-koa-lowpoly-build.md`).
  `0xFFFFFFFF` means "dynamic": the collection holds a factory whose prototype contains that type, so Bob cannot know the count and the `game.project` value applies in full.
  In this project every race collection holds factories, so `model`, `particlefx`, `collisionobject` ... are dynamic; only `factory` (127-140 per scene) and `sound` (112-128) get exact counts, and the tool reproduces both numbers (`riff-capacity check` compares them with Bob).
  Consequence: Bob's optimisation can only *shrink* a pool below the configured value, never raise it, so a configured value that is too low always bites.
* **Global limits** (`particle_fx.max_emitter_count`, `particle_fx.max_particle_count`, `sound.max_sound_*`, `resource.max_resources`, `physics.world_count`, `graphics.*`) exist once for the engine.
* **Key names are version specific.** The collection-proxy limit is `collection_proxy.max_count` (not `collectionproxy.max_count`); `rig.max_instance_count` is read by the engine but absent from `meta.properties` (default unknown here).

### Factory components are not factory instances

A `factory` *component* is one entry in a game object; it counts against `factory.max_count`. `factory.create` spawns an *instance* of its prototype; that costs one game object (`collection.max_instances`)
plus every component of the prototype (`model.max_count` for its model, ...). Raising `factory.max_count` therefore never lets the game spawn more karts. It only allows more factory components to exist:

| Quantity | Frostfire Run | Limit it counts against |
|---|---:|---|
| factory components in the scene (one per spawnable prototype) | 137 | `factory.max_count` (256) |
| objects spawned at race start (12 racers, 131 life entries, fx, pools) | 384 | `collection.max_instances` |
| bone game objects of the 12 driver rigs | 553 | `collection.max_instances` |
| static objects of the scene (track colliders) | 1176 | `collection.max_instances` |
| model components alive (12 racers 113, life 131, scene 30, feedback pool 18) | 292 (310 with two pit services) | `model.max_count` |

### Bone game objects (structural finding)

A skinned model whose `.model` does not set `create_go_bones` gets **one game object per bone** in Defold 1.14.0 (compiled default `create_go_bones = 1`, verified in `build/default/**/*.modelc`).
The twelve drivers have 50, 50, 29, 50, 50, 55, 34, 53, 50, 34, 50 and 48 joints: **553 game objects, 25-30 % of a race world**, and they are transformed every frame. The pit crew models already opt out (`create_go_bones: false`).
Nothing in the race reads those objects (`model.get_go` is used only in `game/ui/presentation/driver_preview.lua`, which has its own `.model`). Together with the spawned objects this is what pushes every track beyond 2048 objects (2090-2235 at race start; Thunderforge, 1815, stays below).
Setting `create_go_bones: false` on the race driver models would free 553 objects and per-frame bone transforms without touching any visual; it is **not applied** (it changes generated model files and needs a visual/skinning check): see section 9.

## 2. Current configuration and status

`./tools/riff-capacity check` (add `--all` for every row, `report` for Markdown + JSON in `build/capacity/`). State of 2026-11-10 after the approved raises of section 6, 12 racers:

| Resource | Configured | Need (worst track) | Share | Status | Approval state |
|---|---:|---:|---:|---|---|
| `collection.max_instances` | 4096 | 2235 (Iron Chorus, with pit crews) | 55 % | OK | **uncommitted working-tree change** (2048 -> 4096); the session that made it reports the owner's go-ahead, not verified by the analyzer session |
| `model.max_count` | 576 | 432 (Razorline Riot, with pit crews and 64 shared parts; Iron Chorus 392 with 84) | 75 % | OK | 416 -> 512 -> 576 applied 2026-12-31 with the owner's approval in chat; 304 -> 320 in `5463bba`; 320 -> 400 applied 2026-11-10 with the owner's approval in chat (was 97 %); 400 -> 416 applied 2026-12-14 with the owner's approval in chat (Iron Chorus 326 after the I01-T12 Forge Grates, was 81.5 % WARN) |
| `factory.max_count` | 256 | 140 (Thunderforge) | 55 % | OK | committed in `5463bba` |
| `physics.max_collision_object_count` | 1600 | 1256 (Iron Chorus, includes uncommitted V7 colliders) | 79 % | OK | 1536 -> 1600 applied 2026-11-10 with the owner's approval in chat (was 82 %); re-check when V7 is committed |
| `collection_proxy.max_count` | 12 | 7 (app: five races, showcase, presentation) | 58 % | OK | set explicitly 2026-11-10 with the owner's approval in chat (Defold default 8 was 88 %); room for five more worlds |
| `particle_fx.max_emitter_count` | 64 (default, not set) | 64 (by design: `fx.lua` 52 + `start_fx.lua` 12) | 100 % | INFO | the game throttles itself against the default; pin it explicitly (proposal) |
| `sound.max_component_count` | 192 | 128 | 67 % | OK | |
| `sound.max_sound_data` | 128 (default) | 91 distinct files | 71 % | OK | |
| `particle_fx.max_count` | 256 | 104 | 41 % | OK | |
| `collectionfactory.max_count` | 128 (default) | 17 | 13 % | OK | |
| `physics.world_count` | 4 (default) | 2 | 50 % | OK | |
| `sound.max_sound_instances` (48), `particle_fx.max_particle_count` (4096) | | | | **UNBEKANNT** | depend on what plays at the same time; runtime only |
| `rig.max_instance_count` | default unknown | 22 | | **UNBEKANNT** | engine key absent from `meta.properties` |
| `resource.max_resources` | 8192 | archive holds 12268 resources | | **UNBEKANNT** | an upper bound over everything in the archive, not what is loaded at once |

The five demo tracks, twelve racers each (Mika Blaze, Daniel Stormforge, Tex Rivers, Nia Solara, Rhythm Kaur, Zoe Volt, Jax Monroe, Luca Moretti, Leo Cruz, Sage Chen, Valen Koa, Imani Reed):
`count == 12` equals the roster, and every driver has a fixed kart, so **the field is the same twelve driver/kart pairs whoever the human plays** (co-op only adds a second camera object).
Difficulty changes laps (3, 5, 7, 9, 11 for Legendary Set), not the field.

| Track | Static objects | Spawned (no bones) | Bone objects | Peak (grid) | Peak (with pits) | Model comps (grid) | (with pits) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Iron Chorus | 1277 | 387 | 553 | 2217 | 2235 | 287 | 305 |
| Razorline Riot | 1124 | 413 | 553 | 2090 | 2108 | 290 | 308 |
| Cathedral Circuit ("Into the Cathedral") | 1163 | 389 | 553 | 2105 | 2123 | 283 | 301 |
| Thunderforge | 940 | 322 | 553 | 1815 | 1833 | 278 | 296 |
| Frostfire Run | 1176 | 384 | 553 | 2113 | 2131 | 292 | 310 |

### The original 304 / 306 report

The reported `model.max_count` 304 < 306 for Frostfire Run with Imani Reed was the *hand formula* in `presentation_assets.validate_content` (`life + chunks + field + 18 + 8 + 16`), not an engine measurement.
The analyzer counts the same thing from the resource graph and the spawn code: Frostfire Run needs **292 model components at race start and 310 with two pit services** (18 pit objects: 8 technicians, 2 chiefs, 8 spare wheels),
so 306 was a fair estimate and 304 was indeed too small, and 320 is enough but leaves 3 %. The second part of the report, the factory limit, was real and independent of models: factory *components* were 134-146 per collection against the default 128 (now 137-140 against 256).
The reproducible fixture is `OLD` in `tests/test_riff_capacity.py` (the `game.project` before `5463bba`): the gate reports `model.max_count=304`, `factory.max_count=128` and `collection.max_instances=2048` failures.
The third failure, `collection.max_instances`, was **not** in the report and was the one that actually stopped every Metal track: Frostfire Run needs 2113 objects at race start.

## 3. Using the analyzer

```bash
./tools/riff-capacity scan [--terms]     # every world: components per type, game objects, bones; --terms lists each spawn term with its source file
./tools/riff-capacity check [--all] [--strict]   # RIFF CAPACITY CHECK; exit 1 on FAIL (and on WARN/spawn drift with --strict)
./tools/riff-capacity check --driver imani_reed   # one driver's share per track (objects, bone objects, models) next to the track totals
./tools/riff-capacity report             # build/capacity/report.md + report.json (CI-readable, includes engine measurements)
./tools/riff-capacity propose            # build/capacity/game.project.diff + proposal.json; writes nothing to game.project
./tools/riff-capacity apply --approve model.max_count=400 --approved-by "owner, chat 2026-11-10" --why "..." [--write]
./tools/riff-capacity rollback           # previous values of the last applied change(s)
./tools/riff-capacity measure frostfire_run instances   # engine bisection of one limit (instances|model|factory|collisions|proxies|any key)
./tools/riff-capacity verify-keys        # limits.json against bob.jar meta.properties and the engine binary
./tools/riff-capacity classify <log>     # map "buffer is full" lines of an engine/Bob log to game.project keys
```

Integration: `./tools/validate` runs the gate (a proven overrun is a `FAIL`, warnings are printed); `./tools/defold build` (and therefore every probe action) runs it first and stops on a proven overrun
(`--skip-capacity` or `RIFF_CAPACITY=off` builds anyway); `runtime_probe.py` names the limit when an engine log contains a capacity error. The Bob build itself is never replaced; Bob does not check runtime pools, so a Bob failure is not a capacity error.

### Reading the output

| Status | Meaning |
|---|---|
| OK | need below 80 % of the configured value |
| WARN | need at 80 % or more: there is no headroom for the next driver/track; plan the raise |
| FAIL | need above the configured value: the world cannot start (build gate stops) |
| UNKNOWN | no demand model, or only a bound that cannot decide (an upper bound above the limit, a lower bound below it) |
| INFO | a budget the game enforces itself (emitters) |

Certainty column: `modelled` (derived from resources, data and the spawn code, and proven against the engine where listed in section 4), `upper-bound` / `lower-bound` (a bound, never a verdict on its unsafe side),
`budget` (declared in Lua), `unknown`. The scenario column says which case produced the number: `grid` (race start, no pit stop), `pit` (plus two pit services, a code-enforced maximum), `banks`, `upper bound`.

Recommendation policy (`check.py`): *dynamic* pools (objects that spawn at run time and fluctuate): need x 1.25, at least +8; *static* pools (counted from files): x 1.10, at least +2; both rounded up (4 / 16 / 64 by size).
Example: 306 -> 384, 310 -> 400, 7 proxies -> 12. A recommendation never lowers a value. Budgets and unknowns get none.

## 4. How the numbers are proven

Per track the model (`demand.py`, `spawn.py`) adds the static scene (resource graph, flattened like Bob), the 12 racers (port of `game/core/racers/view.lua`), life entries and animation pivots (`life.lua`),
fx sources (`fx.lua`), start smoke (`start_fx.lua`), the 18-object feedback pool (`effects.lua`), the pit services (`pit_service.lua`, at most two) and bone objects. `spawn.drift()` fails a test when a `factory.create` appears in any Lua file the model does not know.

The engine is the judge. `riff-capacity measure <track> <key>` starts the real `dmengine` in a private Xvfb display with the full 12-racer field, overrides one limit with `--config`, and bisects for the smallest value without a capacity error,
then demands that the value one below **fails**: a clean run alone proves nothing, because a world that never loaded is also clean. Results (`build/capacity/measurements.json`, merged into the report):

| Track | Limit | Modelled | Engine minimum | Match | Engine build | Engine runs |
|---|---|---:|---:|---|---|---:|
| Iron Chorus | `collection.max_instances` | 2217 | 2217 | exact, value-1 fails | isolated snapshot | 7 |
| Razorline Riot | `collection.max_instances` | 2090 | 2090 | exact, value-1 fails | build/default | 7 |
| Cathedral Circuit | `collection.max_instances` | 2105 | 2105 | exact, value-1 fails | build/default | 7 |
| Thunderforge | `collection.max_instances` | 1815 | 1815 | exact, value-1 fails | isolated snapshot | 5 |
| Frostfire Run | `collection.max_instances` | 2113 | 2113 | exact, value-1 fails | build/default | 7 |
| App world | `collection_proxy.max_count` | 7 | 7 | exact, value-1 fails | build/default | 4 |
| Iron Chorus | `factory.max_count` | 127 | 127 | exact, value-1 fails | build/default | 6 |
| Thunderforge | `factory.max_count` | 140 | 140 | exact, value-1 fails | build/default | 6 |
| Iron Chorus | `model.max_count` | 287 | 287 | exact, value-1 fails | isolated snapshot | 7 |
| Frostfire Run | `model.max_count` | 292 | 292 | exact, value-1 fails | build/default | 7 |
| Iron Chorus | `physics.max_collision_object_count` | 1256 | 1256 | exact, value-1 fails | isolated snapshot | 7 |

Notes: the scenario is a real race (`racing.difficulty=legendary_set`, no probe flags). `racing.smoke` and the other probe flags reduce the field to the 5 starters (`bootstrap.script`), and every automated flag including `racing.autoplay` makes `race_options.lua` switch the weather system off, which makes `fx.lua`
create the track's own precipitation emitters (4 for Frostfire Run and Thunderforge); the first measurements of those two (2117 and 1819) contained these 4 extra objects, which is why the scenario avoids all probe flags. Pit crews are **not** engine-measured (they need a pit stop in a full race).

Lesson from two first runs: the engine describes its *build*, the model the *current tree*. Iron Chorus' model components measured 267 against a `build/default` that was older than a live edit of `life.json` (model said 287); on a fresh isolated build
(`./tools/defold build --output build/capacity-snap`, then `measure ... --build build/capacity-snap`) it is 287. Thunderforge's 1810 against `build/default` is 1815 on the snapshot. `measure` therefore records `sources_newer` (inputs newer than the build) and `inputs_stable`
(inputs unchanged during the run); an exact match stays valid, a difference is only a model error when both are clean. The snapshot rows above are the fresh ones.

## 5. Memory and performance

Measured with the real engine (`rss_mb` of `riff_capacity.runtime`, `/proc/<pid>/status` VmRSS, maximum over the run). The baseline pair differs by 0.7 MB, so differences below that are noise.

| Case (Frostfire Run, 12 racers, 20 s after start) | Overrides changed | Peak RSS | Capacity error |
|---|---|---:|---|
| baseline A | collection.instances=4096, model.count=320 | 379.4 MB | none |
| baseline B | collection.instances=4096, model.count=320 | 380.1 MB | none |
| instances 2560 | collection.instances=2560, model.count=320 | 377.6 MB | none |
| instances 16384 | collection.instances=16384, model.count=320 | 380.8 MB | none |
| model 4096 | collection.instances=4096, model.count=4096 | 381.2 MB | none |
| model 4096 (2) | collection.instances=4096, model.count=4096 | 381.0 MB | none |
| instances 65536 | collection.instances=65536, model.count=320 | 388.8 MB | none |

* Raising `collection.max_instances` from 4096 to 16384 changed resident memory by +1.4 MB and to 65536 by +9.4 MB (baseline noise 0.7 MB).
* Raising `model.max_count` from 320 to 4096 changed resident memory by +1.8 MB (second run +1.6 MB).
* Derived: about 0.16 KB per game-object slot (65536 case, 61440 extra slots) and about 0.5 KB per model slot (3776 extra slots, within the noise, so an order of magnitude only). Raising `model.max_count` 320 -> 400 costs roughly 37 KB, `collection.max_instances` 2048 -> 4096 roughly 0.3 MB.
* Pool slots that are not used cost little resident memory in this measurement; this is **not** a statement about GPU memory, load time, or a Steam Deck, none of which was measured.


## 6. Approval and change procedure

1. `check` / `propose` only analyse. `game.project` is never written by the analyzer on its own.
2. `propose` writes a reviewable diff and `proposal.json` (old value, new value, reason).
3. The owner approves per value. `apply --approve KEY=VALUE ... --approved-by "who/where"` is a **dry run** that prints the diff; only `--write` changes the file. It refuses without `--approve` and `--approved-by`,
   edits nothing but the named value lines (comments and other settings stay byte-identical), and appends the old value, new value, approver and reason to `build/capacity/changes.jsonl`.
4. `rollback` lists the previous values; reverting is again an explicit `apply`.
5. There is no flag, environment variable or file that approves for you. AGENTS.md still applies: ask before `game.project` or dependency changes.

### Applied 2026-11-10 (owner approval in chat) and still proposed

Applied with `apply --approve ... --approved-by "owner, chat 2026-11-10 (ja mach das bitte)" --write` (old values are in `build/capacity/changes.jsonl`; rollback = the old values below):

```diff
 [model]
-max_count = 320
+max_count = 400            # Frostfire Run needs 310 with pit crews (97 % of 320); +25 % -> 388 -> 400
 [physics]
-max_collision_object_count = 1536
+max_collision_object_count = 1600   # Iron Chorus 1256 (82 % of 1536), includes uncommitted V7 colliders
 [collection_proxy]         # new section (was the Defold default 8)
+max_count = 12             # app world holds 7
```

After the change `check` reports no WARN or FAIL, and the engine starts Frostfire Run with these values without a capacity error at the same resident memory (379.6 MB against 379.4-380.1 MB, `build/capacity/after.log`).
Still only a suggestion, not applied and not produced by `propose` (budget limits get no computed recommendation): `[particle_fx] max_emitter_count = 64`, which pins the default that the 52 + 12 emitter budget of `fx.lua` silently depends on.

`collection.max_instances = 4096` is already in the working tree (uncommitted); the model's recommendation for its need (2235) is 2816, so 4096 is 83 % above the need. Do not shrink it below 2816.

### Applied 2026-12-14 (owner approval in chat)

`apply --approve model.max_count=416 --approved-by "owner, chat 2026-12-14 (Ja mach das bitte)" --write` after Sprint 6 I01-T12 (13 Forge Grate model components): Iron Chorus needs 326 with pit crews,
81.5 % of 400 (WARN), now 78.4 % of 416 (OK). Rollback: `apply --approve model.max_count=400 ...`; the old value is in `build/capacity/changes.jsonl`.

### Applied 2026-12-31 (owner approval in chat)

`apply --approve model.max_count=512 --approved-by "owner, chat 2026-12-31" --write` (package 6.5.09): 84 parts of Iron Chorus are models of their own now
(`shared_parts`, [geometry-reuse.md](engineering/defold-1.14.2/geometry-reuse.md)), it needs 392 with pit crews. Razorline Riot needed 368 of 416 before (88 %, WARN).

`apply --approve model.max_count=576 --approved-by "owner, 2026-12-31: raise the limit if it helps" --write` the same day: Razorline Riot got 64 shared parts and needs 432 with
pit crews, 84 % of 512 (WARN), now 75 % of 576 (OK).

Rollback: take `SHARED_MODELS` out of `tools/asset_import/tracks/razorline_riot.py` and `iron_chorus.py`, rebuild both tracks, then `apply --approve model.max_count=416 ...`.

## 7. Troubleshooting

| Engine message | Key | Usual cause |
|---|---|---|
| `The game object instance could not be created since the buffer is full (N)` | `collection.max_instances` | statics + spawns + **bone objects**; check `scan --terms` for the biggest term |
| `Factory could not be created since the buffer is full (N)` | `factory.max_count` | factory *components* in one collection (every driver/kart part is one) |
| `Model could not be created ...` | `model.max_count` | life entries, racer parts, pit crew, feedback pool |
| `Physics world buffer full` | `physics.world_count` | more than 4 loaded collections with physics |
| `Max number of emitters reached` | `particle_fx.max_emitter_count` | fx.lua budget raised without raising the limit |
| `Out of sound data slots` / `all sounds instances are used` | `sound.max_sound_data` / `sound.max_sound_instances` | distinct sounds / simultaneous voices |
| `could not find component 'model' when resolving '(null)'` | none (follow-on) | a failed spawn before it; fix the real limit |

`riff-capacity classify <engine.log>` does this mapping. A stale `build/` runs old limits: `check` prints `STALE BUILD` when `game.projectc` differs from `game.project`.

## 8. Adding drivers, karts and tracks

* **Driver / kart:** each pair adds one factory component per distinct prototype (driver, kart, kart body, four wheels) to `factory.max_count`, one object per spawned part to
  `collection.max_instances`, one model per part to `model.max_count`, and **one object per bone** (29-55) to `collection.max_instances`. The field is fixed at twelve pairs, so a thirteenth driver changes the field logic first.
* **Track:** a new scene needs a `collection_proxy` component (the app world is at 7 of 8) and its own static count; run `check` after `./tools/assets data`.
* **Any new `factory.create`:** register it in `SPAWN_SITES` and add a term in `spawn.py`, otherwise `tests/test_riff_capacity.py` fails and the gate prints UNBEKANNT.
* Run `./tools/riff-capacity check` after content changes; at WARN raise the limit in the same change set **after** the owner approved it.

## 9. Structural causes and proposals (not applied)

* **Bone objects** (section 1): `create_go_bones: false` in the race driver `.model` files (generated by `tools/asset_import/presentation_assets.py`). Saves 553 objects per race world and their per-frame transform updates.
  Needs: confirm no race script reads bone objects (none found), compare skinned output before/after, then re-measure.
* **One hand formula less:** `presentation_assets.validate_content` (model limit formula) and `bootstrap.script` (smoke assert with `model.max_count` default 192 and a formula that omits steering/lever/pedals) duplicate this analysis with other numbers; they could call `riff_capacity` instead.
* **Game objects after the race:** `life.lua` and `view.lua` never delete what they spawn; they rely on the proxy unload, and `restart()` only resets. No growth over repeated restarts was found in the code (no spawn happens in `restart`); the repeated-race run is listed under open measurements.
* **Riff Rewind:** no game objects or components, only recorded data bounded by `core/rewind/config.lua` (16 MiB budget, 6 clips, 36 s) and released after playback (`state.rewind_loaded = nil`).

## 10. Capacity Auto-Tuning Policy (proposal, **not active**)

A future, separately approved project rule could let a coding agent raise a limit without asking, only when **all** hold: the value is one of an allow-list (`model.max_count`, `collection.max_instances`, `factory.max_count`, `physics.max_collision_object_count`, `collection_proxy.max_count`);
the new value is at most the tool's recommendation and at most 2x the old one; `riff-capacity check` shows FAIL or WARN for that key with certainty `modelled`/`measured`; the change is made by `apply --write` (so it is logged);
the commit message states the old value, new value and the report line; `particle_fx.max_particle_count`, `sound.*`, `resource.max_resources`, `physics.world_count` and every key not on the list stay approval-only; a drop in a value is never automatic.
This text is documentation only. Nothing in the tool or in AGENTS.md reads it; enabling it needs the owner's explicit decision.

## 11. Regression tests

* `tests/test_riff_capacity.py` (part of `./tools/validate`'s unit run): parser, resource graph (hierarchy, factories, bone default and opt-out), thresholds at 79/80/100/101 %, bound semantics, the 304/306 conflict as a unit case, rounding (306 -> 384),
  the approval-gated change module (refuses without approval, dry run, byte-preserving edit, log and rollback values), engine message classification, the bisection logic, and against the real repository: all five tracks with 12 racers,
  Imani's 50 bones and 10 models on Frostfire Run, spawn-site registry, replay of the pre-`5463bba` `game.project` and agreement with Bob's compiled counts.
* Engine runs (`measure`, section 4) are not part of the unit run (they need a build, take about two minutes each and use a display); rerun them after any change to spawn code.

## 12. Known limits and open measurement points

* Pit crew objects, `sound.max_sound_instances`, `particle_fx.max_particle_count` and a full multi-lap race (including Legendary Set's 11 laps, repeated races, the championship hand-over and the podium) were **not** measured in the engine. The static and code analysis covers them as bounds: after the start the only spawn site that runs during a race is the pit service (`pit_service.lua`, capped at two services and deleted again), so lap count does not enter the model.
* **Pit crew change (Sprint 6 F02, 2026-12-29).** `go.delete` takes effect at the end of the frame, so a crew that leaves still holds its nine models while a new one is created. When the two nearest stops changed in one frame,
  Razorline Riot reached 409 + 9 = 418 of 416 models and the race ended with a Lua error (one of 75 full engine races, Legendary Set in the rain, at 405 s). `pit_service.lua` now counts the leaving crew until the next frame, so at
  most two crews exist at any time (`tests/audio_pit.lua`, 600 frames with deferred deletes). Any other code that deletes and creates models in the same frame needs both at once: plan the peak, not the steady state.
* The presentation world (podium, select) is an upper bound (every factory spawned once), not a measurement.
* GPU/CPU frame time, Steam Deck behaviour and load time before/after a limit change were not measured; the machine is a Framework laptop (RTX 5070 Laptop under Xvfb), not a Deck.
* The music-bank model assumes at most two banks loaded at once (`music_banks.lua`); `rig.max_instance_count`'s default is unknown here.
* The type names behind Bob's hashes are known for `factory`, `sound` and `light` only (verified by value across all five collections).
