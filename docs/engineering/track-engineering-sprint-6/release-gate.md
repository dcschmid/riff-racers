# Track Engineering Sprint 6: release gate and hand-over (F04)

State of the sprint on `ee40af7e`, branch `0.3.0-alpha.1`, 2026-12-30, plus the fixes of D-01, D-02 and D-03 from the same day. Baseline of the sprint: `27c52917`; `main` is `7c4adb63`, 135 commits behind. World 1 only: no World 2 content is in the branch.

**Verdict: `SPRINT6_COMPLETE`, declared by the owner on 2026-12-30. No open defect stops a race, loses data or blocks a release build (no P0, no P1).** This gate is not a release approval; the release of the same day has [its own record](../../releases/0.3.0-alpha.1/README.md).

PASS means that a check ran and passed; its log is named. What no person has judged stays `NOT_RUN`.

## 1. Gate

| Gate | Result | Evidence |
|---|---|---|
| All 118 packages before F04 closed, with report and commit | PASS | five audits (T00) changed nothing; six follow-ups (FPS-01, LOOK-01, SOUND-01, REWORK-01, KERBS, WINDING) closed too |
| Five loops, and per track 2 shortcuts, 2 jumps, 4 hazards, 12 bays | PASS, 105 of 105 | F01 object list, repeated in F02 on today's data; [nav-contract](../../nav-contract.md) |
| Source of truth: generator, data, collision, navigation agree | PASS | `./tools/validate`; all five layouts regenerate byte for byte |
| Pit logic for player and AI, twelve at once | PASS | F02: 442 of 442 stops served in 75 engine races; twelve karts in twelve bays at once in the model, dry, wet and dark |
| All five race distances, 12 karts, dry and two bad weathers | PASS, 75 of 75 engine races | F02 |
| Night | not applicable | the game has no night mode |
| Gamepad, laps, recovery, collision | PASS, 216 gamepad runs, 75 engine checks | F02, virtual pad |
| Performance against the measured baseline, 1280x720 and 1280x800 | PASS on the reference laptop: every run above 60 fps on average, slowest 75.1, faster than the baseline in all ten cases | F03. Single frames are slower than 16.7 ms, see D-05 |
| Accessibility: flashes, contrast, reduced motion, font sizes | PASS: at most 1 flash a second (limit 3) | F03; a technical scan, not a conformance test |
| Music identity in the picture: stage, stands, crowd, garages | placed and compared with the five reference pictures: PASS; does a person recognise the genre: `NOT_RUN` | F03 and F04 pictures; owner |
| Licences | PASS with conditions, section 4 | registry, F04 licence log |
| Protected systems | PASS with named changes, section 5 | `git diff v0.2.0-alpha.1 HEAD` |
| `game.project` | one approved change: `model.max_count` 400 to 416 (`14f48aa2`) | `git diff` |
| Way back | PASS, section 3 | [integration.md](integration.md) |
| Full `./tools/validate`, build, smoke | PASS: 1,926 tests, 0 failures; build PASS; smoke PASS with three valid laps; the same again after the fixes of D-01 to D-03 | F04 logs, `F04_followup_evidence/logs` |
| Release packages, Linux and Windows | PASS as a trial in a throwaway clone with version `0.3.0-alpha.1`: both ZIPs built, checksums right, the Linux package starts and runs for 40 s with an empty profile; licence audit of both without a finding. Windows package not started. Not a release candidate (`dirty`), deleted again | F04 log |
| Windows, macOS, other graphics cards, a second controller, normal power profile | `NOT_RUN` | no hardware here |
| The owner's own drive, controller feel, listening | `NOT_RUN` | owner |

## 2. Open defects

None is P0 or P1. P2: visible or felt in a race, the race goes on. P3: small or rare.

| ID | Level | Track | Defect | Where |
|---|---|---|---|---|
| D-01 | P3 (was P2) | Razorline, Iron Chorus | **Mostly fixed 2026-12-30.** AI karts hit walls in rain because they planned bends at the limit of the wet road. Crashes per race with twelve karts: Razorline 7.0 to 1.2, Iron Chorus 4.5 to 1.2; new seeds 1.3 and 1.2. Single crashes are left | Razorline nodes 70 to 73 behind the boost pad; Iron Chorus 115 to 120 and 275 to 280 |
| D-02 | done 2026-12-30 | all but Frostfire | Road slabs lay too flat in bends on a slope. Largest step on the centre line now: Iron Chorus 2.3 cm (17.8), Thunderforge 3.6 (16.4), Cathedral 2.2 (7.9), Razorline 1.1 (6.5). Five metres beside it up to 11.5 cm stay, the price of flat boxes on a twisted road | `true_slope` on all five tracks; `STEP` in `tests/test_road_clear.py` |
| D-03 | done 2026-12-30 | Cathedral | A ruined pier of the Choir Gallery stood 3 m inside the road without a collider. It stands 14 m beside the asphalt now; no other model stands on any of the five roads | `gallery_pier_1`; the test has no exceptions any more |
| D-04 | P2 | Frostfire | On the special routes an AI kart does not see the one ahead: pile-ups in Glacier Cut and on the High Road | `game/core/ai/traffic.lua`; touches the general AI |
| D-05 | P2 | all | Single slow frames: in the worst run 2.4 % above 20 ms; rare dips to 75 to 84 fps; Thunderforge and Frostfire cost 1 to 2 ms more in bad weather than on December 23 | F03 |
| D-06 | P3 | Thunderforge | AI wall hits in rain behind the steam vents | nodes 121, 122, 187, 192 to 197 |
| D-07 | P3 | Frostfire | Pillar behind the Frostfire Leap (9 hits in the F02 races), 35 of 772 runs through Glacier Cut not completed, the AI rarely takes the Glacier Shelf Hop | nodes 177, 224 |
| D-08 | P3 | Cathedral | A puddle now and then pushes karts into the outer wall; the pit lane costs 13.62 s of 14 allowed | nodes 105 and 106 |
| D-09 | P3 | Cathedral | The entry gate of the Crypt Passage lies 0.2 m too near the road (10.4 m, rule 10.6 m) | `cloister_cut`, `confirm_gate` 3 |
| D-10 | P3 | all | Tyre smoke and spray treat the front wheels like the rear ones: the import flips a texture axis | `game/render/wx_smoke.vp`, spray alike; found in T04-T10, unchanged since |
| D-11 | P3 | Thunderforge | The edge line of the pit lane has a contrast of 2.6 to 2.9 to 1 in heavy rain | T04-T13 |
| D-12 | P3 | Razorline | 409 of 416 models in use: no room for another moving object without `game.project` | `riff-capacity` |
| D-13 | P3 | three tracks | Lap times 5 to 8 s above the wanted 60 to 90 s | T16 reports |
| D-14 | P3 | tools | Unused modules in the repository. Six are from this sprint: `iron-side-stage`, `ff-cinder-drift-warn`, `ff-thermal-vent-plate`, `iron-sweeper-base`, `razor-shutter-frame`, `tf-sweeper-base`. A search by name finds about 60 older ones that no track names; some of them may be loaded by prefix | import register |

From Sprint 5 ([open issues](../gameplay-sprint-5/11-open-issues.md)): O-81 is done (both missing elements are built). O-110 is done in part, five routes carry a real risk now. O-41, O-61, O-65, O-113, O-114 and O-142 were handed to this sprint and no
report of it closes them; they stay open. O-149 was seen once in 147 jumps in the engine.
Unknown since the first audit: `track-briefs/World-01/*.md` was never found.

## 3. Way back

Rehearsed on `ee40af7e` in throwaway clones, commands in [integration.md](integration.md): the whole sprint, eleven package borders, and each track alone. All five rolled-back tracks build and finish a lap with twelve karts. A single
rolled-back track fails its contracts and tests until those go back too, so it is an emergency way for playing, not a release.

**The archive of the published builds is gone.** `~/dev/backups/riff-racers-alpha/`, named in older documents, no longer exists. The six published ZIPs are still in `dist/beta/0.1.0-alpha.1/` and `dist/beta/0.2.0-alpha.1/`, all checksums right.
`tools/release/build.py` empties `dist/<channel>/<version>` before it builds, and `game/core/version.lua` still says `0.2.0-alpha.1`. **Do not start a `beta` build in this repository before the version is raised or the ZIPs are copied elsewhere:**
it would delete the last local copy of what is public.

## 4. Licences

* 142 registry rows. 51 source files match their SHA-256; 7 music masters are kept outside git on purpose; no license text is missing.
* New from outside since `0.2.0-alpha.1`: six CC0 packs (iPoly3D concert props, tevy pit garage and pit wall, three Freesound recordings). Nothing was paid for. URL, version and hash are in `assets/licenses/registry.json`.
* tevy publishes under a pseudonym and does not say how the models were made. The owner allowed them on 2026-12-08; [evidence](../../../assets/licenses/tevy-pit-models.txt).
* 136 sounds: 121 CLEAR, 15 on `REVIEW` (CC0 recordings without a chain of authorship: 6 crowd, 3 engine, 3 grate, 2 gust, 1 kerb). Low risk, the owner decides again at the next release. Ten of them were released by the owner on 2026-11-30, the grate and gust sounds are new.
* Every license text a registry row asks for is in both trial packages, and the 136 sounds in them are exactly the 136 of the inventory. The packages name the owner's public GitHub account in 20 registry rows, as the address of the music tool
  (3 rows were accepted for 0.1.0-alpha.1); no home path, no mail address.
* Two concept pictures, `imani_reed*.png`, have no registry row (accepted by the owner on 2026-11-30).
* **Before a release:** `docs/releases/alpha/artifacts/final/audio-runtime-asset-list.csv` is the list of an old build. Make a new one with `tools/audio_pipeline/final_audit.py assets --out FILE` and pass it to `tools/release/license_audit.py --rights`.

## 5. Protected systems

Unchanged since `0.2.0-alpha.1`: driving physics (`game/core/kart`), championship, progression and saves. No new general AI, no new rivalry logic, no new weather or audio engine. 40 files under `game/core` did change, 1,122 lines added and 243
removed. Most of it is track elements, pit lane, scenery and speed. These touch protected ground, each for a named fault, a new track element or an order of the owner:

| File | Change |
|---|---|
| `game/core/ai/driver.lua` | a kart that yields keeps to the road |
| `game/core/ai/navigation.lua`, `special.lua` | a route may name a bend to brake for, heat fields on a route, line mistakes on two routes, docking along the axis of the bay |
| `game/core/ai/speed.lua`, `game/core/weather/response.lua`, `weather.json` `ai.corner` | on a wet or snowy road no AI plans a bend above 80 % of what the road holds; a dry road is unchanged (D-01, 2026-12-30) |
| `game/core/ai/revenge.lua`, `traffic.lua` | hazards that lie on a route or beside the road no longer count on the road; a kart's own place is clamped to the road |
| `game/core/race/contact.lua` | a kart that lands on another is no longer thrown aside in one step |
| `game/core/race/free_spot.lua` (new), `manager.lua` | a recovery never drops a kart onto another one |
| `game/core/weather/lines.lua` | ice only where the track paints it |
| `game/core/pit/tyres.lua` | speed tyres are poor on ice and snow (owner's order, G06) |
| `game/core/camera/chase.lua` | the same view with fewer objects per frame (FPS-01) |
| `game/core/audio/*` | sounds of the new hazards and the mix the owner approved on 2026-12-23 |

## 6. Hand-over

1. **Owner:** done. The owner declared Sprint 6 complete on 2026-12-30 (`SPRINT6_COMPLETE`). The `NOT_RUN` rows in section 1 stay as they are: the acceptance does not replace those checks.
2. Version number: decided by the owner on 2026-12-30, `0.3.0-alpha.1`, set together with the new name ([rebranding](../../rebranding-riffcharged.md)). Tried before in a throwaway clone: with that one line changed the full `./tools/validate` passes.
3. **Sprint 6.5** (Defold 1.14.2, 26 packages) lies between Sprint 6 and Sprint 7. Its first package asks for exactly this: the acceptance, the five track acceptance records (reports `I01-T16`, `R02-T16`, `C03-T16`, `T04-T16`, `F05-T16`), a clean
   `HEAD`, known defects, platform coverage and the baseline commands `./tools/validate`, `./tools/defold build`, `./tools/defold smoke`, `./tools/defold input-smoke`. Without the acceptance it may only read.
4. **Sprint 7** follows after package 6.5.25. World 2 is not part of either.
5. D-01, D-02 and D-03 were done on 2026-12-30 on the owner's order, before the baseline of 6.5.02 is measured. Worth doing next: D-04.

Nothing of this has been started.
