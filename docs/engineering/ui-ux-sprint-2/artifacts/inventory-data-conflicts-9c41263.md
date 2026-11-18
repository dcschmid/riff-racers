<!-- Paket 00, Rohinventar (Stand main @ 9c41263, 2026-11-12). Entstanden durch reines Code-Lesen (keine Engine, kein Build). Die Kernaussagen wurden stichprobenhaft am Code gegengeprüft (siehe 01-ui-audit.md Abschnitt 2); alles, was nicht aus dem Code beweisbar ist, steht als UNVERIFIED im Text. Sprache des Rohtexts: Englisch. -->

# Riff Racers inventory: data sources, persistence, conflict surfaces (read-only)

Checkout inspected: `main @ 9c41263` (worktree HEAD 9c41263, branch `ui-ux-sprint-2-package-00-baseline`, status clean at start).
Repo root `<repo>`. Method: Read/rg/sed/find/python-hashlib on data files only. Nothing under `./tools/`
was executed, no engine, no build, no git write, no repo file touched. Python was used only to parse JSON and to hash data files.
"UNVERIFIED" marks what could not be confirmed without running the generators/engine.

Counts confirmed: **12 drivers, 12 karts (one fixed pair each), 1 world (`metal`, display "Heavy Metal"), 5 tracks, 5 difficulty tiers**.

---------------------------------------------------------------------------------------------------------------------------------

## A. The twelve drivers

### A.1 Single source of truth
* Identity, slot, name, availability, asset links: **`game/content/racers.json`** (3961 lines). Sections: `drivers` :2, `driver_assets` :112, `karts` :606,
  `entries` :3889 (5 starter combos), `race_entries` :3911 (12). `game/content/racers.lua` is GENERATED from it
  (`tools/asset_import/presentation_assets.py:49-50`, header "-- Generated from racers.json.").
* `game/core/racers/definitions.lua:1-28` builds `definitions.order[slot]=id` (:5), `available(id)` (:6), `driver(id)` merging `drivers[id]` + `driver_assets[driver_asset]` (:15-28),
  `paired_kart` fixed pairs (:32-37).
* Docs/canon: `docs/roster.md:1-20` (table), `tests/roster.lua:26-31` restates the 12 ids independently and asserts `defined==12 and #definitions.order==12`.
* Secondary 12-id lists that are NOT derived from racers.json (must be edited together if the roster ever changes):
  `tools/asset_import/show_presentation.py:7` (DRIVERS slugs, drives the 12 presentation resources), `game/ui/presentation/catalog.lua:3` (ids) and `:5` (camera heights),
  `game/ui/presentation/palette.lua:4-6` (UI accent colours), `game/content/driver_bios.lua:3-14`, `game/content/foundation/personalities.json` (12 keys, `archetype`),
  `game/content/foundation/progression.json:27-40` (`initial_unlocks.driver`), `game/ui/championship/art.atlas` (24 portrait images), `assets/processed/ui/career-art.json` (`drivers`, 12).

### A.2 The 12 (slot, id, display name, fixed kart, UI strings)
`available=true` for all (racers.json `drivers.*.available`; checked by script). `driver_asset == id`, `kart_asset == fixed_kart` for all 12.

| Slot | id | Display name | kart_asset (kart display_name) | archetype (personalities.json) | bio title | genre | driver GLB |
|---:|---|---|---|---|---|---|---|
| 01 | mika_blaze | Mika Blaze | hard_rock_kart (Hard Rock Kart) | front_runner | The Headliner | Hard Rock / Arena Rock | assets/processed/drivers/mika-blaze.glb |
| 02 | kira_pulse | Kira Pulse | pulse_kart (Pulse Kart) | precision | The Timekeeper | Synthwave / Electro Pop | kira-pulse.glb |
| 03 | tex_rivers | Tex Rivers | backroad_kart (Backroad Kart) | defender | The Long-Haul Fox | Country Rock / Americana | tex-rivers.glb |
| 04 | nia_solara | Nia Solara | indie_pop_kart (Indie Pop Kart) | smooth | The Corner Artist | Indie Pop | nia-solara.glb |
| 05 | rhythm_kaur | Rhythm Kaur | dance_fusion_kart (Dance Fusion Kart) | strategist | The Choreographer | Bollywood Pop / Dance Fusion | rhythm-kaur.glb |
| 06 | zoe_volt | Zoe Volt | drum_bass_kart (Drum & Bass Kart) | attacker | The Bassline | Drum & Bass / EDM | zoe-volt.glb |
| 07 | jax_monroe | Jax Monroe | punk_rock_kart (Punk Rock Kart) | risk_taker | The Rebel | Punk Rock | jax-monroe.glb |
| 08 | luca_moretti | Luca Moretti | italo_disco_kart (Italo Disco Kart) | tactician | The Stylist | Italo Disco / Electro Groove | luca-moretti.glb |
| 09 | leo_cruz | Leo Cruz | latin_pop_kart (Latin Pop Kart) | all_rounder | The Crowd Favorite | Latin Pop / Reggaeton Fusion | leo-cruz.glb |
| 10 | sage_chen | Sage Chen | lofi_kart (Lo-fi Kart) | analyst | The Quiet Line | Lo-fi / Chillwave / Ambient Electronica | sage-chen.glb |
| 11 | valen_koa | Valen Koa | percussion_kart (Percussion Kart) | comeback | The Heartbeat | Percussion / World Fusion | valen-koa.glb |
| 12 | imani_reed | Imani Reed | neo_soul_kart (Neo Soul Kart) | closer | The Groove Strategist | Neo Soul / R&B / Funk Fusion | imani-reed.glb |

Starter `entries` (racers.json:3889): mika/hard_rock, kira/pulse, tex/backroad, nia/indie_pop, rhythm/dance_fusion. Co-op slots P1/P2 are `entries[1]`,`entries[2]` (`game/app/coop_flow.lua:11-15`,
`game/ui/coop/model.lua:93-97`); solo/quick race default player is `entries[1]` (`game/core/racers/roster.lua:14-18`, used by `game/app/flow.lua:71`). So the **only driver choice UI is the championship driver select**.

### A.3 How the driver-select screen obtains its list (tracing table)

| UI screen | reader (file:line) | data file(s) | key fields |
|---|---|---|---|
| Championship setup router | `game/ui/championship/setup.lua:20-21` (`state.champ_step=="driver"` -> `driver_select.enter`) | state only | `state.champ_step`, `state.champ_driver` |
| **Driver select** (4x3 grid) | `game/ui/championship/driver_select.lua:15` `model.build(state,state.settings)`; loop `:28-36` over `m.drivers` | via hub_model | one card per entry: `d.id`, `d.name`, `d.number`, `d.accent`; command `"champ_driver:"..d.id` (:30) |
| (list builder) | `game/ui/championship/hub_model.lua:24` `for i,id in ipairs(rules.grid()) do m.drivers[i]=driver_info.info(id) end` | - | - |
| (grid = available roster) | `game/core/championship/rules.lua:6-9` `M.grid()` = `definitions.order` filtered by `definitions.available` | `racers.json` `drivers[*].roster_index`, `.available` (`definitions.lua:5-6`) | order, availability |
| (per-driver facts) | `game/ui/championship/driver_info.lua:9-20` `info(id)` | `racers.json` (`display_name`,`roster_index`,`kart_asset`, `karts[*].display_name`), `game/content/driver_bios.lua` (`title`,`genre`,`bio`), `foundation/personalities.json` (`archetype` -> `style`), `ui/presentation/palette.lua` (`accent`), `ui/presentation/catalog.lua` (`has_model`), `ui/presentation/concept.lua` (`has_concept`) | name, number, title, genre, kart, own_kart, style, accent |
| Portrait / head on every card | `game/ui/championship/driver_select.lua:31` -> `championship/presentation.lua:11-25` `P.art(...,id.."_head")` | gui texture `career_art` = `game/ui/championship/art.atlas` (`shell.gui:7`) -> `assets/processed/ui/drivers/<id>.png`, `<id>_head.png` | flipbook ids `<id>`, `<id>_head` |
| Live 3D driver + kart on stage | `game/ui/presentation/select_scene.lua:41` (`state.champ_driver`), `:24-31` `actors.create` ; `driver_preview.lua:4-12`; `kart_preview.lua` (`kart_catalog.lua`) | `ui/presentation/catalog.lua` (factory `#<id>`, scale, height), `kart_catalog.lua` (generated from racers.json) | factory, scale, `height`; kart `wheels`, `steering`, part ids |
| Stats | none: `driver_info.lua:1-3` says "arcade handling is identical for every driver, so no stat bars". Screen shows name/title/genre/kart/style only (`driver_select.lua:56-61`). `bio` and `has_model` are returned but no reader found in `game/ui` (grep). | | |
| Confirm | `driver_select.lua:95-103` -> `game/app/championship_flow.lua:59-63` (`state.champ_driver=value`), `:87-94` (select/pick/cancel), `:36` `manager.start` | in-memory `state.champ_driver`; persisted only inside the run as `run.driver_id` | |
| Hub (shows chosen driver) | `game/ui/championship/hub_model.lua:13-23`, `hub.lua:17-39` (portrait `:27`, kart `:37`) | same | `selected = run.driver_id or state.champ_driver or default_player().driver` |

Selectable count = exactly 12, shown by: code path above (all 12 `available`), literal copy `"WORLD CHAMPIONSHIP  /  12 DRIVERS"` (`driver_select.lua:24`), grid maths `hub_model.lua:80-86`
(12 cards + Select = index 13), tests `tests/championship_hub.lua:19` (`#m.drivers==12`), `tests/championship_setup.lua:7-15` (grid_move), `tests/roster.lua:31`.
Hard 12 guards in core: `game/core/championship/manager.lua:12` (`#ids~=12` rejects start), `game/core/championship/save.lua:23` (`#r.driver_ids~=12` drops a saved run).
Other hard-coded UI copy: `"12 DRIVERS"` `hub.lua:68`, `career/detail.lua:25`; `"TWELVE DRIVERS"` `career/trophy_preview.lua:18`; `"OF 12"` `career/detail.lua:18`.

### A.4 3D assets each driver points to (all verified on disk for all 12)
Per driver (`racers.json` `driver_assets[id]`): `model` GLB, `factory` `#drivers_<id>`, `colors.accent`, `animated=true`, `motion_clips` (26 keys: start/left_hard/right_hard/drift*/hit*/angry*/brake_hard/handbrake/victory*/defeat_hold/react_*).
* Gameplay: `assets/processed/drivers/<slug>.glb` + `assets/processed/drivers/<slug>-animations/` (43 clip GLBs each) -> `game/content/drivers/<slug>.{model,go,factory,animationset}` (generated; `.animationset` has 36 lines).
* Presentation (UI 3D stage): `game/ui/presentation/<slug>.{model,go,factory,animationset}` (generated by `tools/asset_import/show_presentation.py:44-56`); `.animationset` = 12 clips
  (`stand_idle, victory_stand, victory_stand_hold, podium_gaze_left, podium_gaze_right, podium_nod, podium_shake, podium_confident, podium_disappointed, select_idle` from `<slug>-animations/`,
  plus `trophy_raise`, `trophy_hold` from `assets/processed/presentation/<slug>/`). All present for all 12.
* UI code depends on bone name `hand.R` (`driver_preview.lua:33`, `podium_scene.lua:63`) and these clip names (`select_scene.lua:25`, `podium.lua:14-17`, `core/reactions/podium.lua:53`).
* Kart (12): `assets/processed/karts/<kart-slug>.glb` + `-wheel-front/-wheel-rear/-steering/-handbrake` (+ `-pedal`, `-pushrod`, `-spring-*`, `-caliper-*` on hard-rock/latin-pop/lofi/percussion/neo-soul/pulse) -> `game/content/karts|wheels/*`;
  UI show karts: `game/ui/presentation/karts/<slug>-{body,wf,wr,st}.{go,factory}` (96 part files) + `root.go/.factory` = 98 files in `karts/`, plus `kart_catalog.lua`; all generated (`show_presentation.py:11-42`).
* Portraits: `assets/processed/ui/drivers/<id>.png` (384x512) and `<id>_head.png` (192x192), rendered from the driver GLBs (`career-art.json` `inputs` = sha256 of each driver GLB; `tests/test_career_art.py:28-36`).
* Leftover (not a "selectable driver"): `game/ui/presentation/concept.atlas` still lists `assets/processed/presentation/concept/imani_reed{,_head}.png` and `shell.gui:8` still declares texture `concept_art`; `concept.lua:3` returns `{}`
  so `has_concept` is false for all drivers.

### A.5 No placeholder / old-driver leftovers reachable (evidence)
* `racers.json` top-level keys are only drivers, driver_assets, karts, entries, race_entries (no `placeholders` key). `definitions.lua:4,7-11` : placeholder pool removed, `asset_id` asserts a `driver_asset`, `placeholder` is always false
  (docs/roster.md "Assets and fallbacks": removed 2026-11-10).
* `assets/processed/drivers/` holds exactly 12 GLBs + 12 `-animations/` dirs; `assets/processed/karts/` holds only the 12 current kart families; `assets/presentation.json` has 12 `drivers` and 12 `karts` entries (185 total, 102 environment, 59 wheels).
* rg for old ids (`ella_rune|kira_volt|miles_groove|nova_pulse|driver_01|jax_riot|groove_machine|ironclad|pulsefire|static_spark|road_howler|riff_runner`) over `game/` and `assets/presentation.json`: **no hits**.
  Hits exist only in tests (`tests/racers_view.lua:37-66,173-432` uses a `riff_runner` fixture kart, `tests/ai_race.lua:5` comment), `docs/`, and dead tool scripts (`tools/blender/racer_assets.py:21`, `racer_style.py:10`).
* Old Blender masters still sit in `assets/blender/drivers/` (driver-01, ella-rune, jax-riot, kira-volt, miles-groove, nova-pulse) and `assets/blender/karts/` (groove-machine, ironclad, kart-wheel, pulsefire-gt-1, pulsefire-wheel):
  source masters, nothing in `game/` or `assets/processed/` references them (UNVERIFIED: whether any tool still reads them).
* Dead code paths that still exist in the UI (unreachable today): `" (placeholder)"` kart suffix (`driver_select.lua:59`, `hub.lua:37`; `own_kart` is true for all 12, `driver_info.lua:15`), concept-art standee
  (`driver_select.lua:44-45,61-62,76-83`; `P.art` concept branch `presentation.lua:13-16`; `"3D PENDING"` tile `:17-21`).
* `assets/processed/kart.glb` and `spark.glb` are referenced by `game/core/kart/kart.model:1` / `game/core/feedback/spark.model:1` (collision/feedback prototypes), not driver art.

UNVERIFIED: that the generated outputs are byte-identical to what `./tools/assets data` would write now (needs the generators; `validate.py:174,178` is the check).

---------------------------------------------------------------------------------------------------------------------------------

## B. Five tracks of the Metal world

### B.1 Data files
* **World**: `game/content/worlds.json` (13 lines, 1 entry): `id: metal` (:3), `module: game.worlds.metal.world` (:4), `preview: /assets/processed/ui/iron-chorus.png`, `showcase: /game/ui/showcase/metal.collection`,
  `showcase_camera`, `motif: stage`, tagline "A NEW SOUND. A NEW CIRCUIT.", description, `soundtrack: metal`. Display name comes from `game/worlds/metal/world.lua:2` `name="Heavy Metal"`; UI uppercases it ("HEAVY METAL", `track_select/world.lua:16`).
* **Tracks**: `game/content/tracks.json` (151 lines; order = UI order = unlock chain). Fields: `id,name,world_id,description,difficulty(1-5 course intensity),preview,runtime_module,scene,camera,overlay,mureka{...},music_id` (+`intro`,`music` for iron_chorus).
* **Generated**: `game/content/registry.lua` (`tools/asset_import/shell_assets.py:26`, adds `proxy="#race_<id>"`, `texture=<preview stem>`, `runtime`, `overlay`, `laps`), `game/app/race_<id>.collectionproxy` x5, `showcase_metal.collectionproxy`,
  `game/app/app.collection` (`shell_assets.py:36`), `game/ui/previews.atlas` (`:37-38`).
* **Lookup API**: `game/content/catalog.lua` (`world()`, `track()`, `for_world()`, `track_ids(world)` = ordered unlock chain, `showcase()`); legacy `game/worlds/catalog.lua`.
* **Per-track geometry/gameplay (the "edit track JSON" files)**: `game/worlds/metal/track.json` (iron_chorus, 368 points, 20 chunks), `game/worlds/metal/{razorline_riot,cathedral_of_ash,machine_reign,frostfire_run}/track.json`
  (372/394/282/344 points; 19/24/23/24 chunks); each with generated `track.lua`, `circuit.collection`, `circuit_*.model`, `life.json`->`life.lua`, `overlay.lua`. All have `laps=3` in track.json (real lap count comes from the difficulty tier).
* **Championship**: `game/content/foundation/championships.json` (`metal_world_1`: name "Metal Championship", `world_id metal`, `races` = the 5 ids in order, `trophy_id metal_champion`, "Metal Champion Trophy", `enabled true`, `presentation_art metal-career-banner`) -> `championships.lua`.
* Other per-track tables: `foundation/tracks.json` (pace_target, record_layout, challenges), `foundation/coop.json` (tour `metal_world_1`).

### B.2 The five tracks (tracks.json order == championships.json order)

| # | id (tracks.json line) | name | course intensity | scene collection | proxy | preview PNG (`assets/processed/ui/`) | runtime module | foundation record_layout |
|---:|---|---|---:|---|---|---|---|---:|
| 1 | iron_chorus (:3) | Iron Chorus | 2 | /game/main/main.collection | #race_iron_chorus | iron-chorus.png | game.worlds.metal.track | 5 |
| 2 | razorline_riot (:40) | Razorline Riot | 4 | /game/main/race_razorline_riot.collection | #race_razorline_riot | razorline-riot.png | game.worlds.metal.razorline_riot.track | 2 |
| 3 | cathedral_of_ash (:68) | **Cathedral Circuit** | 3 | /game/main/race_cathedral_of_ash.collection | #race_cathedral_of_ash | cathedral-of-ash.png | ...cathedral_of_ash.track | 2 |
| 4 | machine_reign (:96) | **Thunderforge** | 4 | /game/main/race_machine_reign.collection | #race_machine_reign | machine-reign.png | ...machine_reign.track | 2 |
| 5 | frostfire_run (:124) | Frostfire Run | 5 | /game/main/race_frostfire_run.collection | #race_frostfire_run | frostfire-run.png | ...frostfire_run.track | 3 |

Note: ids and display names differ for #3 and #4. `foundation/tracks.json` and `foundation/progression.json` `initial_unlocks.track` list the order iron_chorus, razorline_riot, **machine_reign, cathedral_of_ash**, frostfire_run (swapped);
nothing in `game/ui` reads `initial_unlocks.track` (grep for `unlocks` shows only profile.lua and a probe), the real unlock chain is `catalog.track_ids` = tracks.json order.
"difficulty" on a track is a 1-5 course-intensity rating (UI meter `track_select/track.lua:21-22`) and is unrelated to the 5 difficulty tiers (section C).

`race_*.collectionproxy` (5 files, plus `showcase_metal.collectionproxy` and `presentation.collectionproxy`): each is two lines `collection: "<scene>"` / `exclude: false` (contents above). All 7 proxies are components of `app.collection`
(verified by decoding its embedded data: 36 components, incl. `presentation`, `showcase_metal`, `race_*` x5). `game/app/loader.lua:1` loads exactly one proxy at a time.

### B.3 Tracing table: how world / track select reads them

| UI screen | reader (file:line) | data file(s) | key fields |
|---|---|---|---|
| Track Select, both stages | `game/ui/track_select/screen.lua:15` `model.build(state,state.settings,content,model.unlock_all())` | `catalog.lua` <- `registry.lua` <- `worlds.json`,`tracks.json` | `catalog.worlds[state.world_index]`, `catalog.for_world(world.id)` |
| (view-model) | `track_select/model.lua:28-47` | + `profile.campaign` via `campaign.status/summary/suggested` | rows: `status` locked/unlocked/completed, `best`, `trophy`, `previous`, `next`; `summary` unlocked/completed/trophies/complete/perfect |
| World stage | `track_select/world.lua:14-48` (left column) / `:49-81` (card) | `world.config.name`, `.tagline`, `.description`, `.texture` (preview stem `iron-chorus`); `championships.json` via `game/core/championship/worlds.get` (`:56`); `profile.championships.active[world]`, `career.record` | "OF 5 COMPLETE" literal `:75`; trophy icons from `campaign.config.trophies` |
| Track stage | `track_select/track.lua:11-62` | `tracks.json`: `name`,`description`,`difficulty`,`texture`,`music_id`; `soundtrack.masters[music_id].subgenre` (`:14`); lap line = `difficulty.get(state.settings.difficulty).lap_count` (`:16`) | locked state -> `LOCKED` button disabled (`:36`) |
| Track rail (5 chips) | `track_select/rail.lua:10-33` | `m.rows` (n = number of tracks, not fixed 5) | trophy/lock/diamond icon per row |
| Preview art | `game/ui/common/setup/skin.lua:66` `skin.card(self,c,texture)` called at `track.lua:41` / `world.lua:51` | gui texture `previews` = `game/ui/previews.atlas` (`shell.gui:4`) -> 5 PNGs | flipbook name = preview file stem |
| Difficulty screen preview | `game/ui/difficulty/detail.lua:18` `view.image(...,track.texture)` | same atlas | |
| Championship hub route / world cards | `hub_model.lua:33-41` (`catalog.track(id).name/.texture`), `world_cards.lua:24` `for j=1,5` (hard-coded 5), `track_card.lua` | `championships.json` `races` | route state done/next/later |
| Minimap (HUD) | `game/ui/hud/w_map.lua:1-30`, `hud/present.lua:20-35` (`MAP={size=140,dots=120}`) | **no image asset**: outline sampled from `track.points` of the runtime track (`track.json`) | |
| Race launch | `game/app/flow.lua:63-67` `selected()`, `:89` `loader.request{proxy=track.proxy,camera=track.camera}` | registry `proxy`,`camera` | |
| Availability of the cup | `game/core/championship/worlds.lua:5-24` | `championships.json` + catalog | cup is offered only if `enabled`, `#races==5`, every track exists in the same world with a `proxy` (else hub shows "NO INSTALLED WORLDS", `setup.lua:11-12`) |

Hard-coded 5 in UI copy/loops: `world_cards.lua:20,24`, `standings.lua:13,33`, `track_select/world.lua:75-76`, `career/overview.lua:60`, `career/detail.lua:71`, `career/trophy_preview.lua:18`, `hub.lua:68` (via `m.total`). Core: `championship/save.lua:23,27,32,36`.

### B.4 Unlock rules, trophies, best place
* Unlock: `game/core/progression/campaign.lua:66-72` `M.unlocked(profile,ids,i)`: track 1 always open; else open if flagged in `profile.campaign.unlocked[id]`, or already raced (`best`), or previous track completed.
  "Completed" = best finish <= `unlock_position` = **3** (`foundation/progression.json:8`; `campaign.lua:59-62`). Trophy = gold/silver/bronze for best position 1/2/3 (`progression.json` `campaign.trophies`, `campaign.lua:17-21`).
  Dev switch `racing.unlock_all=1` (`track_select/model.lua:6`) unlocks every track in the UI (progress still recorded). UI copy for the rule: `track_select/model.lua:12-26`.
* Write path: `game/core/results/complete.lua:33` `commit` -> `:49` `campaign.apply` (`campaign.lua:103-135`) stores `tracks[id]={best_position,trophy}`, `unlocked[next]=true`, world flags `worlds[id]={complete,perfect}`; best only improves; `state.new_unlock` (`app/state.lua:9`) drives the NEW chip once.
* Championship trophy: `game/core/progression/career.lua:8-29` (`career.worlds[world][tier]` buckets, `trophy` set on a P1 finish), `manager.lua:26-45` (`accept`, `run.completed`, `champion_id`).
* Times: `game/core/progression/records.lua` (`profile.records[track_id].overall/difficulties[tier]`: best_total, best_lap, best_riff, best_rating, best_position, layout, total_laps, totals{laps}, legacy_times; layout revisions from `foundation/tracks.json` `record_layout`).

UNVERIFIED: runtime on-screen behaviour (no engine run); `foundation/progression.json` `initial_unlocks.track` has no UI reader, so its order swap is probably cosmetic.

---------------------------------------------------------------------------------------------------------------------------------

## C. Five difficulty tiers

### C.1 Data
* Source: `game/content/foundation/difficulties.json` (array of 5) -> generated `difficulties.lua` -> `game/core/race/difficulty.lua:1-39` (`M.data`, `get(id)` falls back to default, `index(id)`, `grid(track,id,mode)`, `track()`; derived `grid_size`, `solo_ai_count=racer_count-1`, `coop_ai_count=racer_count-2`).
* Default tier `headliner` (`difficulty.lua:3`, validator `foundation.py:69`).

| # | id (json line) | name | laps (line) | racers | ai_skill | ai_consistency | aggression | mistake_modifier | rubber_band | pace_lift | Fans multiplier | character | description |
|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1 | warm_up (:3) | Warm-Up | 3 (:14) | 12 | 0.504 | 0.5 | 0.75 | 1.6 | 1.0 | 1.0 | 0.75 | FORGIVING | A full field of forgiving opponents with generous racing room. |
| 2 | opening_act (:37) | Opening Act | 5 (:48) | 12 | 0.685 | 0.65 | 0.76 | 1.15 | 1.0 | 1.0 | 1.00 | CASUAL | A casual arcade challenge. |
| 3 | headliner (:71) | Headliner | 7 (:82) | 12 | 0.851 | 0.8 | 0.98 | 0.75 | 1.0 | 1.0 | 1.25 | RECOMMENDED | The intended Riff Racers experience. |
| 4 | encore (:105) | Encore | 9 (:116) | 12 | 0.948 | 0.92 | 1.12 | 0.4 | 1.0 | 1.0 | 1.50 | SHARP | Fast opponents and demanding racecraft over nine laps. |
| 5 | legendary_set (:139) | Legendary Set | 11 (:150) | 12 | 0.995 | 0.98 | 1.22 | 0.15 | 1.0 | **0.5** | 2.00 | RELENTLESS | Relentless racecraft. Precise lines. Every position must be earned. |

Laps 3/5/7/9/11 confirmed. What a tier changes: lap count, AI strength via `ai_skill/consistency/aggression/mistake_modifier/rubber_band/pace_lift` and a 17-key `ai{}` capability block (corner/braking/throttle/drift execution, overtaking,
defending, following_distance, decision_hz, shortcut/jump competence, mistakes_per_minute, mistake_severity, reaction_delay, line_accuracy, risk_tolerance, recovery_skill, boost_timing); Fans reward (`reward_multiplier`, `core/results/complete.lua:25`,
`core/coop/results.lua:54`); a label (`character`). It does NOT change the field size (`racer_count` 12 enforced for every tier, `tools/validation/foundation.py:71`; `character` must be one of the 5 names, `:75`; `lap_count` 1..12, `:72`).
Core readers (grep for the field names): `game/core/ai/pace.lua`, `game/core/ai/quality.lua`, `game/main/runtime.lua:55` (session.difficulty), `game/core/championship/manager.lua:35` (race lap_count must equal tier lap_count), `game/core/results/complete.lua:25`, `results/bonuses.lua`, `core/progression/records.lua`.

### C.2 Tracing table

| UI screen | reader (file:line) | data | key fields |
|---|---|---|---|
| Difficulty / race setup | `game/ui/difficulty/screen.lua:42` -> `model.build{track,mode,committed=state.settings.difficulty,tour}`; `difficulty/model.lua:5,31-50` | `difficulty.data` (json above); `difficulty.grid(track,id,mode)` (`model.lua:35`) | per row: `id,name,laps=lap_count,racers,requested,capped,fans=x%.2f(reward_multiplier),reward_note,skill=ai_skill,description,feel=character`; tone map `PRESENT` hard-codes the 5 ids (`model.lua:8-14`, with rank fallback `:17-22`) |
| Tier cards | `difficulty/cards.lua:10-31` | rows above | name, `laps` caption, SELECTED marker |
| Detail block | `difficulty/detail.lua:22-30` | rows above | `"<racers> RACERS / <laps> LAPS"`, `"FANS x1.25 / +25% FANS EARNED"`, description |
| Selection write | `difficulty/screen.lua:17-24` sets `state.settings.difficulty` then `save_settings` | persisted `profile.difficulty` (`profile.lua:27`) | |
| Layout | `difficulty/layout.lua` (`L.tiers`, `L.tier_x(i)`, `L.detail`, `L.preview`, `L.actions`) | none | positions |
| Championship hub | `hub_model.lua:18-23,88-93` (cycle), `hub.lua:14,115` (`TIER_DESC` hard-codes the 5 ids: RELAXED/BALANCED/CHALLENGING/INTENSE/LEGEND) | + `profile.championships.active[w].difficulty` | `tier_index`, `count=#difficulty.data` |
| Track Select lap line | `track_select/track.lua:16` | `settings.difficulty` | |
| Pause / results / career | `ui/pause/model.lua:40-41`, `ui/results/model.lua:195`, `ui/career/overview.lua:11-16`, `career/detail.lua:59`, `career/trophies.lua:11`, `career/screen.lua:10` | loop `difficulty.data` | |
| Assists screen (re-uses the model) | `ui/assists/screen.lua:65` | | |

UNVERIFIED: no engine run; copy "x laps" strings come from data, not hard-coded. `legendary_set` is the only tier with `pace_lift<1`.

---------------------------------------------------------------------------------------------------------------------------------

## D. Persistence the UI reads or writes (must not change)

* **One save file**: `sys.get_save_file("riff_racers", suffix or "preferences")` (`game/core/progression/profile.lua:75-78`); suffix = config `racing.preferences` (isolated QA profiles). Linux per docs: `$XDG_DATA_HOME/riff_racers/preferences`
  (default `~/.local/share/riff_racers/preferences`) (`docs/save-migrations.md:8-12`; UNVERIFIED on this machine, not listed). Companion files: `<path>.backup` (`profile.lua:120`), `<path>.migration-backup` (`:97`), `<path>.staging` on HTML5 (`storage.lua:13-24`).
* **Schema version**: `game/core/version.lua:4` `SAVE_VERSION = 5`; migrations 1->5 `game/core/progression/migrations.lua:8-21`; unsupported/newer schema -> read-only "SAVE PROTECTED" (`profile.lua:82-110`). Release preflight requires these files (`tools/release/validation.py:69-71`).
* **Keys** (`profile.sanitize`, `profile.lua:22-74`):

| Key | Content | Reader / writer in UI flow |
|---|---|---|
| `version` | 5 | `profile.save` :116 |
| `master, music, sfx, ambience, ui` | mixer 0..1 at the ROOT (legacy layout kept) | Settings; `schema.lua:47,55` |
| `deadzone` | legacy read-only field (0.05..0.4) | profile.lua:26 |
| `intro_seen` | boolean, first-run intro | read `game/app/controller.script:72`; written `game/app/flow.lua:123` on `intro_done` |
| `seen_intros` | `{[track_id]=true}` for RACE INTRO "FIRST TIME PER TRACK" | written `controller.script:142`; read `game/app/race_options.lua:65-67` |
| `difficulty` | tier id (default headliner) | written `ui/difficulty/screen.lua:21`; read hub/track/pause |
| `fans` | number 0..1e12 | `core/results/complete.lua`; shown in menus (`controller.script:45`) |
| `assists` | `{auto_recovery,track_guidance}` booleans (defaults `progression.json`) | `ui/assists/screen.lua:51` |
| `unlocks` | `{driver,kart,track,world}` initial lists (`progression.json:27-40`); not read by `game/ui` (grep) | profile.lua:70-72 |
| `challenges`, `challenge_difficulties`, `discoveries`, `awarded` | challenge/bonus bookkeeping | `core/progression/challenges.lua`, results |
| `records` | `{[track_id]={overall,difficulties{[tier]}}}` best_total/best_lap/best_riff/best_rating/best_position/layout/total_laps/totals/legacy_times | `core/progression/records.lua`; results UI |
| `coop_records`, `coop_tours` | `players[1..2]`, `teams`; `active`, `completed` | `core/progression/coop_save.lua:47-60`; coop UI |
| `campaign` | `tracks{[id]={best_position,trophy}}`, `unlocked{[id]=true}`, `worlds{[id]={complete,perfect}}` | `campaign.lua:28-40` sanitize; track_select |
| `championships` | `{sequence, active{[world]=run}, recovery{[world]=damaged run}, format_version=1}`; run = instance_id, sequence, championship_id, world_id, difficulty, driver_id, driver_ids(12), track_ids(5), results[1..5].rows(12), completed_race_ids, started_at, updated_at, ceremony_seen | `core/championship/save.lua:9-39,58-85`; `manager.lua:9-45`; written by `app/championship_flow.lua:9,36-43` |
| `career` | `worlds[world][tier]` = attempts, completed, titles, race_wins, podiums, races, last_sequence, best_points, best_finish, trophy | `save.lua:61-77`, `career.lua` |
| `preferences` | `version=1` + groups `audio` (menu_music, dynamic_music, mute_unfocused), `controls` (steering/throttle/brake deadzone, sensitivity, response, `bindings`), `graphics` (quality, display_mode, dynamic_resolution, vsync, frame_limit, render_scale, auto_level[hidden]), `gameplay` (race_intro, speed_effects, character_reactions), `accessibility` (hud_scale, high_contrast, reduced_flashing, reduced_brightness, reduced_fog, reduced_motion, **hud_detail**) | `core/preferences/schema.lua:8-37` (definitions), `:59-68` sanitize; applied `game/app/preferences.lua:8-15`, `core/preferences/runtime.lua:14-40` |

* Not persisted (in-memory UI state, `game/app/state.lua:2-13`): `world_index, track_index, track_stage, champ_world, champ_driver, champ_difficulty, champ_step, track_memory, new_unlock`. The chosen driver/difficulty are persisted only inside a started run.
* Save triggers (all call `profile.save`): `app/flow.lua:119,123,173,192`, `app/controller.script:142,153`, `app/championship_flow.lua:9`, `app/coop_flow.lua:40`, `app/results_flow.lua:36`.
* Separate files: Riff Rewind highlights `sys.get_save_file("riff-racers", "[<fixture>-]rewind-v1-<slot>.json")`, 8 slots, 6 MiB (`game/core/rewind/storage.lua:2-8`; UI entry "SAVED HIGHLIGHTS" `track_select/screen.lua:29`);
  dev recordings `sys.get_save_file("riff_racers_dev","x")` dir (`game/app/devtools.lua:20`, only with `racing.devtools=1`).
* UI work constraint: any new setting must be an additive entry in `schema.lua` (done for `hud_detail`, UI sprint 2b) with a default; no `SAVE_VERSION` bump needed (`docs/save-migrations.md:50-61`); `schema.clean` falls back to defaults for unknown values.

UNVERIFIED: actual file contents on this machine (not read); the HTML5 path.

---------------------------------------------------------------------------------------------------------------------------------

## E. Conflict surfaces with the parallel Blender / MCP / asset pipeline

### E.1 What the pipeline is (from docs)
* `docs/blender-mcp.md`: only Blender surface = MCP for Blender 2.2.7 into live Blender 5.3.0 (loopback 9876, safe mode; no saved bpy scripts, no headless modelling; `tools/blender_upgrade/` = qualification probes only, write below `build/scratch/`).
  The only headless exception is `./tools/assets build` (`tools/assets`: `build` -> `tools/blender/build.py`, `data` -> `tools/asset_import/generate.py`, `layout`).
* `docs/3d-asset-pipeline.md:212-232`: candidates in `build/scratch`, evidence in `build/evidence`, editable masters `assets/blender`, approved delivery `assets/processed`, provenance `assets/licenses`; "Never overwrite immutable `assets/source`"; no implicit roster rebuild.
* `AGENTS.md:5` never modify `assets/source` (currently exactly one file: `assets/source/kenney/car-kit.zip`, registered `assets/licenses/registry.json` pack `kenney-car-kit`, sha256 `fac7dac...`; gate `validate.py:112-117` "SOURCE ASSET MODIFIED"/"unregistered source pack").
* `docs/content-registry.md`: worlds/tracks authority = `worlds.json` + `tracks.json`; generated outputs listed; `docs/DEFOLD_CAPACITY_MANAGEMENT.md`: pool sizing, `./tools/riff-capacity`.

### E.2 `game/ui/presentation/*` (167 files) - what they are
Mixed hand-authored UI code and fully generated Defold resources:
| Group | Files | Origin |
|---|---:|---|
| `<slug>.model/.go/.factory/.animationset` for 12 drivers | 48 | GENERATED `tools/asset_import/show_presentation.py:44-56`; `.model` references `assets/processed/drivers/<slug>.glb` (mesh+skeleton), material `/game/render/mika_skinned.material` |
| `stage.*`, `trophy.*` (.model/.go/.factory) | 6 | GENERATED (`show_presentation.py:57-62`) from `assets/processed/presentation/championship-{stage,trophy}.glb`, material `/game/render/lowpoly.material` |
| `karts/*.go/.factory` (12 karts x {body,wf,wr,st}) + `root.go/.factory` | 98 | GENERATED (`show_presentation.py:11-42`) |
| `kart_catalog.lua` | 1 | GENERATED (`:39`) |
| `show.collection` | 1 | GENERATED (`:64`) (+ `game/app/presentation.collectionproxy`, `:65`) |
| `camera.lua, catalog.lua, concept.lua, driver_preview.lua, kart_preview.lua, palette.lua, podium.lua, podium_scene.lua, select_scene.lua, select_view.lua, theme.lua`, `scene.script`, `concept.atlas` | 13 | HAND-AUTHORED UI/presentation (the only free-to-edit files in this folder) |
Total 48+6+98+1+1+13 = 167. No GLB or texture lives in the folder: GLBs/clips are in `assets/processed/drivers|karts|presentation`, textures in `assets/processed/ui` and `assets/processed/presentation/concept`.
Gate: `tools/validation/validate.py:170-174` regenerates `presentation_assets.artifacts()` and compares every generated file byte-for-byte ("presentation resource stale: <path>"); `:176-178` the same for `shell_assets.artifacts()`.
NOTE: `presentation_assets.artifacts()` writes `race_*.collection` content, `game/content/{drivers,karts,wheels,environment}/*`, `racers.lua`, `life.lua`, audio banks; `shell_assets.artifacts()` writes `registry.lua`, `race_*/showcase_*.collectionproxy`, `app.collection`, `previews.atlas`, `credits.lua`, `THIRD_PARTY_NOTICES.txt`, `foundation/*.lua`, plus `show_presentation` outputs.

### E.3 Shared files: who touches what

| Path / file | UI work | Asset pipeline | Collision / gate |
|---|---|---|---|
| `game/ui/presentation/{catalog,palette,concept,select_scene,podium_scene,kart_preview,driver_preview,select_view,camera,theme}.lua`, `scene.script`, `concept.atlas` | edits (stage/camera/layout) | driver replacement edits `catalog.lua` heights, `palette.lua`, `concept.lua` | HIGH merge risk (same hand files) |
| generated part of `game/ui/presentation/*` (154 files) | must not be hand-edited | rewritten by `./tools/assets data` whenever `racers.json`/`presentation.json` change | `presentation resource stale` (validate.py:174) |
| `game/content/racers.json`, `racers.lua`, `driver_bios.lua`, `foundation/personalities.json` | reads | writes (new driver/kart data) | `foundation.py`, `presentation_assets.validate_content` (:92-164, incl. model capacity formula using `game.project` [model]); `tests/roster.lua`, `racers.lua`, `racers_view.lua` |
| `assets/presentation.json` (185 entries) | none | writes | `validate.py:182-186` duplicates, missing mesh |
| `assets/processed/drivers/*.glb`, `*-animations/*.glb` | indirect (UI plays clips) | writes on every rig/clip change | `tests/test_career_art.py:12-28` (`test_canonical_portraits`: portrait `inputs` sha256 = driver GLB, PNG sizes 384x512 / 192x192), `tests/test_show_presentation.py:25-42` (manifest `source_sha256`/`outputs`; 12 rigs must keep `trophy_raise`/`trophy_hold`, hand rises > .28 m), GLB inspection pass `validate.py:204` |
| `assets/processed/presentation/{manifest.json, <slug>/trophy_*.glb, championship-*.glb, concept/*.png}` | UI reads | pipeline writes | manifest hashes verified by `test_show_presentation.py` (all currently match) |
| `assets/processed/ui/{drivers/*.png, career-art.json, career-trophy.*, metal-career-banner.*, <track>.png, coop-player-*.png, riff-racers-logo.png, menu-*.ogg/wav}` | UI art lives here | portraits are re-rendered from driver GLBs via Blender MCP | `tests/test_career_art.py:30-60` (`test_registered_checksums_and_atlas`: 26 outputs sha256, atlas membership, registry entries `riff-career-presentation`, `riff-metal-career-key-art`, cup `presentation_art` in atlas); `tests/test_title_assets.py:16-23` (logo pack, 2048x682) |
| `game/ui/championship/art.atlas`, `game/ui/coop/previews.atlas`, `game/ui/title/logo.atlas`, `game/ui/presentation/concept.atlas` | edits (UI) | art refresh | art.atlas pinned by test_career_art; `previews.atlas` is GENERATED (shell_assets.py:37-38) |
| `game/ui/previews.atlas`, `game/app/app.collection`, `game/app/*.collectionproxy`, `game/content/registry.lua`, `credits.lua`, `THIRD_PARTY_NOTICES.txt`, `foundation/*.lua` | do not hand-edit | regenerated by `./tools/assets data` | `shell resource stale` (validate.py:178) |
| `game/content/worlds.json`, `tracks.json` | reads (select screens) | writes when a track is added/renamed/reviewed | `shell_assets.validate` (previews, mureka, ids), `tests/test_validate_suite.py:43-51` (TRACK_SHARDS vs registry) |
| `game/worlds/metal/**` (track.json, track.lua, *.model, circuit.collection, life.*), `game/main/race_*.collection`, `assets/processed/metal/**` | none | writes (track rebuilds) | `validate.py:134-148` (track.lua/collection stale, build-manifest hashes of `tools/blender/build.py`, `metal_props.py`, `tools/asset_import/generate.py`, `circuit_{features,chunks,wear,masonry}.py`, `track_geometry.py`) |
| `game/ui/showcase/*.model` (title/menu 3D stage) | UI | rebuilds of metal props | reference `assets/processed/metal/{main-stage,stage-portal,spotlight-tower,light-sweep,smoke-plume,stage-panel}.glb` (a renamed/removed GLB breaks the menu stage) |
| `assets/licenses/registry.json` (37 packs, 30 local_assets), `ASSETS.md`, `assets/licenses/*` | must register any new UI art/font | registers every GLB/texture | `validate.py:102-117` (metadata, license allow-list, sha256 of `source`, unregistered `assets/source` zips); both streams edit adjacent JSON -> merge conflicts likely; fonts: packs `lato-blackitalic`, `lato-bold` pin the TTFs in `game/ui/fonts/` (registry.json:21-33) |
| `game/ui/fonts/{hud_label.font,hud_display.font,hud_display_vector.font,Lato-*.ttf}` | edits | none | `tools/asset_import/credits_audit.py:16-19,51-52` (every credits/license character must exist in `hud_label.font` `characters:`), `tests/test_ui_rendered_size.py` (Lato OS/2 metrics), registry sha256 of the TTFs |
| `game.project` | reads; limits | approval-gated raises | see F; `credits_audit.py:42` reads it (legal `custom_resources`); `tests/test_riff_window.py:41`; `tests/test_presentation.py:12` ([model] max_count); `validate.py:134` |
| `game/render/*` (materials `mika_skinned`, `lowpoly`, `layout.lua`, `racing.render_script`) | UI shares the gui/world pass; `layout.lua` | materials for new models | no pin found (UNVERIFIED) |
| `docs/` (roster.md, ui-*.md), `CHANGELOG.md`, `README.md` | both write | both write | textual conflicts only |
| `build/` (git-ignored) | probes write `build/evidence/*`, `build/default` Defold output | `build/scratch`, `.blend` work files, `build/qa/baseline` | never run wrapper and MCP builds concurrently (AGENTS.md:20); `defold_clean` disabled because it deletes `build/` |
| `tests/*.lua`, `tools/validation/lua_modules.py`, `tests/test_validate_suite.py` | adds UI tests | adds track/driver tests | count pin 105 (below) |

### E.4 Tests/gates that pin counts or hashes (what a UI add/remove can trip)

| Gate | Pins | Trips on |
|---|---|---|
| `tests/test_validate_suite.py:30` `len(CORE)+len(UI)==105`; `:35` job count `3+105-1+len(TRACK_SHARDS)`; `:22` every listed module has `tests/<name>.lua` | `tools/validation/lua_modules.py:11-32` (CORE 84 + UI 21 = 105; UI list: championship_navigation, championship_setup, championship_hub, championship_finish, ui_motion, ui_accessibility, ui_contrast, select_model, setup_model, results_model, hud_ui, hud_model, hud_map, hud_shapes, hud_detail, pause_model, settings_model, controls_model, credits_ui, lobby_model, lobby_router) | adding or removing a Lua test module (bump both numbers); a test file not listed simply never runs (e.g. `ui_theme`, `ui_feedback`, `setup_motion` run via `tests/ui_motion.lua:9-11`) |
| `tools/validation/lua_suite.py:46-50` job `syntax+world` | `assert(loadfile())` for EVERY `.lua/.script/.gui_script/.render_script` under `game/` (`validate.py:219`) | any syntax error in a new/changed UI file; `shell` job runs `tests/shell.lua` + `tests/input_devices.lua` |
| `tests/test_ui_type_scale.py:20-38` | scans all `game/ui/**/*.lua` (except `/hud/` and `debug`) for literal text sizes < 18; `tokens.lua` must contain `min=18` and `view.lua` `type.min` | new UI code with a text size below 18 |
| `tests/test_ui_rendered_size.py` | Lato metrics vs `tokens.type.min`; `schema.lua` hud_scale values >= 90 | font/token/schema changes |
| `tests/test_riff_capacity.py:127` -> `tools/riff_capacity/spawn.py:13-18,134-143` | `SPAWN_SITES` counts of `factory.create(`/`collectionfactory.create(` per file; UI entries: `ui/presentation/select_scene.lua` 2, `podium_scene.lua` 2, `kart_preview.lua` 2, `driver_preview.lua` 2, `scene.script` 1; also `core/audio/music_banks.lua` 1 | adding/removing/moving a `factory.create` in ANY file under `game/` (hard FAIL in the unit test; the capacity gate only prints UNBEKANNT, `gate.py:16`) |
| `tests/test_career_art.py`, `tests/test_show_presentation.py` | art + manifest sha256 pins (all currently consistent, checked) | regenerating/replacing portraits, driver GLBs, trophy clips, concept cut-outs |
| `tests/test_championship_config.py:24`, `tests/roster.lua:31`, `tests/championship_hub.lua:19`, `tests/test_credits_parse.py:19` (6 credit sections) | 5 races per cup, 12 drivers, 6 credits sections | roster/track/credits changes |
| `tools/validation/validate.py:170-178` | generated-file freshness (`presentation`, `shell`) | any hand edit of a generated file, or any JSON source change without `./tools/assets data` |
| `tools/validation/validate.py:180` `credits_audit` | credits/licence text vs registry; glyph coverage of `hud_label.font`; `game.project` `custom_resources` contain each legal file (`credits_audit.py:42-48`) | credits copy with a glyph missing from the font, font `characters:` edits |
| `tools/validation/foundation.py:65,69-75,98-99` | 5 tracks in tactics.pit_loss, default headliner, `racer_count==12`, character names, challenge track ids, `record_layout` | changing difficulties/tracks data |
| `tools/riff_capacity` gate in `validate.py:166-170` and `./tools/defold build` | game.project limits vs modelled demand; stale-build warning | raising counts of models/factories/proxies; a proven overrun is FAIL |
| `tools/release/versioning.py:41-65` | release source fingerprint = sha256 over every file under `game/ assets/ tools/ scripts/ launcher/` + `game.project` + `.defignore`; `build/validation-stamp.json` is keyed by it (`tests/test_validation_stamp.py`) | ANY file change invalidates the cached full-gate stamp |
| `docs/audio-production/baseline-hashes.json` | historical audio baseline, lists hashes of `game/ui/*`, `game/render/*.appmanifest`, ... | not enforced by any test/tool found (only referenced in `docs/audio-production/changed-files.txt:103`); UNVERIFIED that nothing reads it |
| UI node budgets (engine probes, not in `./tools/validate`) | `shell.gui:11` / `hud.gui:7` `max_nodes: 1024`; probes: `menu_probe.py:138` (<400), `shell_shots_probe.py:20` (380), `setup_shots_probe.py:15` (240), `settings_probe.py:38` (<=380), `settings_hud_probe.py:70` (<=256 solo+coop), `hud_shots_probe.py:44`/`theme_probe.py:62` (<1000), `coop_shots_probe.py:22` (1000) | adding GUI nodes to a screen |

Which of these can a PURE UI change collide with in a merge (ranked):
1. `game/ui/presentation/*.lua` hand files + `scene.script` (also touched when drivers/karts are rebuilt).
2. `assets/licenses/registry.json` / `ASSETS.md` (every new art/font; pipeline adds entries too).
3. `assets/processed/ui/**`, `career-art.json`, `game/ui/championship/art.atlas` (portraits are pipeline renders).
4. `game/content/racers.json`, `driver_bios.lua`, `catalog`-style secondary lists (A.1) when a driver changes.
5. `tests/*.lua`, `tools/validation/lua_modules.py`, `tests/test_validate_suite.py` (105 pin), `CHANGELOG.md`, `docs/`.
6. `tools/riff_capacity/spawn.py` (SPAWN_SITES) if UI code adds a `factory.create`.
7. `game.project` (approval-gated by AGENTS.md:19).
A pure UI change that edits only existing hand-authored `game/ui/**` Lua (no new files, no `factory.create`, text >= 18, no new image) trips none of the content gates above.

UNVERIFIED: whether `.delta/` (git-excluded via `.git/info/exclude`, holds nested worktree copies of the repo incl. `game.project` and appmanifests) is skipped by Bob (`.defignore` does not list it); the engine/MCP processes currently running; no gate was executed.

---------------------------------------------------------------------------------------------------------------------------------

## F. `game.project` and app manifests (values quoted from the file, line numbers of `game.project`)

No `[project] dependencies`, no `[library]`, no `[gui]`, no `[graphics]` section (so Defold defaults apply for those; capacity tool records `gui.max_count` default 64: `tools/riff_capacity/limits.json`; engine default itself UNVERIFIED here).
Native extension: `native/riff_window/` (`ext.manifest` `name: "RiffWindow"`, `src/riff_window.cpp`, README) is found through its `ext.manifest`; `game.project` deliberately does not name it (`tests/test_riff_window.py:5-6,41`). Lua side: `game/core/preferences/wm_fullscreen.lua`, `display.lua` (Settings > Graphics > DISPLAY MODE).

| game.project line | key = value | UI features that depend on it / what breaks if exceeded |
|---|---|---|
| 2 | `[project] title = RIFF RACERS` | Intro logo text `game/ui/intro/screen.lua:56`, debug HUD `hud/w_debug.lua:19` |
| 3 | `custom_resources = ...licenses/*.txt, tools/release/Defold-LICENSE.txt` (27 legal files) | Credits screen loads exact legal texts; `credits_audit.py:42-48` fails with "unbundled legal resource" |
| 5-6 | `[native_extension] app_manifest = /game/render/desktop.appmanifest` | whole graphics backend (see manifests below); all UI renders through it |
| 9 | `main_collection = /game/app/app.collectionc` | the shell (`shell.gui`), UI sounds, music banks and all 7 proxies live here |
| 10 | `render = /game/render/racing.renderc` | GUI pass `racing.render_script:27,161` (predicate "gui"); UI scaling assumes ADJUST_FIT root over 1280x720 (`ui/common/frame.lua:1-24`) |
| 13-18 | `[display] width=1280 height=720 fullscreen=1 vsync=1 swap_interval=1 samples=0` | design canvas 1280x720 (`frame.lua:6`); DISPLAY MODE / V-SYNC settings (`schema.lua:22,24`); fullscreen at boot |
| 21-24 | `[input] game_binding=/game/main/controls.input_bindingc`, `gamepads=/game/main/gamepads.gamepadsc`, `gamepad_database=/builtins/input/gamecontrollerdb.txt`, `gamepad_deadzone=0.0` | UI navigation actions mapped in `game/ui/common/navigation.lua:5-13`: `menu_up/down/left/right, pad_up/down/left/right, pad_confirm, pad_back, pad_start, start, back, click, wheel_up/down, page_up/down, menu_tab, pad_remix/pad_drift (paging)`; `controls.input_binding` (95 lines) also holds Sprint 6 `dev_record` (End)/`dev_marker` (Delete); a removed trigger silently kills that UI input |
| 26-31 | `[physics] type=3D scale=1.0 use_fixed_timestep=1 max_fixed_timesteps=2 max_collision_object_count=1600` | not UI (race colliders: Iron Chorus needs 1256) |
| 33-34 | `[collection] max_instances = 4096` | per loaded collection. Presentation world (select/podium) spawns driver + bone game objects (29-55 per rig, `create_go_bones` default) + kart parts; race worlds need up to 2235. Exceeded: "game object instance could not be created since the buffer is full" -> select/podium actors fail to spawn |
| 36-37 | `[resource] max_resources = 8192` | engine-wide; archive holds 12268 resources (docs capacity sec. 2, "UNBEKANNT" what is resident at once) -> UNVERIFIED whether UI loads approach it |
| 39-41 | `[particle_fx] max_count = 256`, `max_particle_count = 4096` | not UI (race FX) |
| 43-44 | `[model] max_count = 400` | per loaded collection; presentation world = upper bound (every factory spawned once) not measured; race worst case 310. Exceeded: model spawn fails -> driver/kart/stage/trophy invisible on select/hub/podium; also read by `validate.py:134` and `tests/test_presentation.py:12` |
| 46-47 | `[factory] max_count = 256` | factory COMPONENTS per collection: `show.collection` embeds 12 drivers + stage + trophy + 48 kart parts + root + script (generated), race collections 137-140. Exceeded: collection fails to load |
| 49-50 | `[engine] fixed_update_frequency = 60` | not UI |
| 52-53 | `[script] shared_state = 1` | REQUIRED by the UI architecture: `game.app.state`, `game.core.session`, preferences are Lua singletons shared between `controller.script`, `shell.gui_script`, `hud.gui_script` and race scripts; with 0 they would diverge |
| 55-56 | `[light] max_count = 8` | not UI |
| 58-65 | `[sound] stream_enabled=0 stream_cache_size=4194304 stream_preload_size=262144 stream_chunk_size=262144 use_linear_gain=1 max_component_count=192 max_sound_instances=48` | UI cues (`ui/common/cue.sound`, `pulse.sound`, 8 `a_*` banks, music collectionfactories) are sound components of `app.collection`; capacity analyzer: 128 of 192 modelled (`DEFOLD_CAPACITY_MANAGEMENT.md` sec. 2). Exceeded: menu sounds/music stop |
| 67-77 | `[racing] boot_mode=shell track=iron_chorus native_lights=0 skybox=1 native_animation=1 post_processing=1 toon=1 surface_detail=1 test_music=0 audio_debug=0` | custom keys: `boot_mode=shell` starts the UI (`controller.script:72`); dev/probe keys read through `build_info.dev_config` (`racing.menu_probe`, `racing.unlock_all`, `racing.devtools`, ...) |
| 79-80 | `[collection_proxy] max_count = 12` | `app.collection` holds 7 proxies (5 race + `showcase_metal` + `presentation`); a new UI scene proxy is possible up to 12; beyond, a scene cannot be loaded. Key name is `collection_proxy.max_count` (not `collectionproxy`) |
| `shell.gui:11`, `hud.gui:7` (not game.project) | `max_nodes: 1024` per GUI component | Menus: a screen building more than 1024 nodes loses nodes (`gui.new_*` fails: "Could not create the node since the buffer is full", mapped in `riff_capacity/errors.py:20-21`); probes enforce 240-1000 per screen (E.4) |

App manifests (the only `*.appmanifest` in the build tree; `benchmarks/defold-1.14.1/probes/feature-probe/desktop.appmanifest` is a separate benchmark project and `.delta/worktrees/*/game/render/*.appmanifest` are git-excluded copies):
* `game/render/desktop.appmanifest` (referenced by `game.project:6`): generated from Defold 1.13.2 graphics choices; keeps the default OpenGL adapter and adds Vulkan: `x86_64-linux` libs `[platform_vulkan, graphics_vulkan, X11-xcb]`, dynamicLibs `[vulkan]`, symbol `GraphicsAdapterVulkan`;
  `x86_64-win32` `libplatform_vulkan, libgraphics_vulkan, vulkan-1`; `x86_64-osx` and `arm64-osx` Metal (`graphics_metal`, frameworks OpenGL/Metal/IOSurface/QuartzCore, exclude Vulkan/MoltenVK). Docs: `docs/graphics-backends.md:14`, `docs/architecture.md:215`.
* `game/render/opengl.appmanifest`: NOT referenced by `game.project`; swapped in only by `tools/graphics-opengl.settings` (`[native_extension] app_manifest = /game/render/opengl.appmanifest`) for a separate Linux OpenGL-only build: excludes `graphics_vulkan`, `platform_vulkan`, dynamic `vulkan`, symbol `GraphicsAdapterVulkan` (starts without libvulkan.so.1).
* Both manifests are listed in `docs/audio-production/baseline-hashes.json` (:91, :111) as historical baseline entries only (caller takes sha256 separately; nothing was modified).
* `game.project` raises are approval-gated (AGENTS.md:19; `docs/DEFOLD_CAPACITY_MANAGEMENT.md` sec. 6: `riff-capacity apply --approve ... --approved-by ... --write`; no flag approves for the agent). Values last raised with owner approval 2026-11-10: model 320->400, collision objects 1536->1600, `[collection_proxy]` section added (12); instances 4096, factory 256 earlier.
* Stale doc: `docs/3d-asset-standard.md:88-90` still states the old pools (1,536 collision, 2,048 instances, 2,048 resources, 256 models); `game.project` and `docs/DEFOLD_CAPACITY_MANAGEMENT.md` are current.

---------------------------------------------------------------------------------------------------------------------------------

## Appendix: counts at this checkout (checked by script or grep)
* `game/ui`: 366 files (167 in `presentation/`, 199 elsewhere; 171 Lua outside presentation); `game/` has 463 Lua/script sources, 1687 files.
* `game/ui` dirs by file count: presentation 167, common 32, hud 28, championship 22, showcase 14, results 14, coop 13, settings 8, credits 7, track_select 6, main_menu 6, title 5, stage 5, fonts 5, difficulty 5, career 5, pause 3, intro 3, controls 3, assists 3, rewind 2, race 2.
* GUI components: `game/ui/shell.gui` (app.collection) + one `game/ui/hud.gui` per race collection; textures declared in `shell.gui:4-8`: previews, title_logo, coop_previews, career_art, concept_art.
* Tests: 140 `tests/*.lua`, 47 `tests/test_*.py`, 105 modules in `lua_modules.py` (CORE 84 + UI 21).
* Hash consistency check done read-only: `career-art.json` inputs/outputs, registry entries for career art and banner, `presentation/manifest.json` source_sha256/outputs and concept cut-outs all MATCH the files on disk (no mismatches).
