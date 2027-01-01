# Bringing a driver and kart into the game (handoff to Sprint 7; Sprint 6.5, package 6.5.14, 2027-01-01)

Written after all twelve drivers went through the pilot run of package 6.5.14, not only Mika Blaze. All twelve are already in the game with the approved exports of 2026-12-22, so this is the procedure for the **next
change**: a revised export, a new clip, a thirteenth driver. What an import does to the files: [forma-racers.md](../../forma-racers.md). What a model promises: [driver-rig-contract.md](driver-rig-contract.md).
Nothing here allows replacing a driver without the owner's order.

## Order of work

One driver at a time, until it passes everything. Never all twelve at once.

| # | Step | Command or file | Passed when |
| --- | --- | --- | --- |
| 1 | **Is the export the approved one?** | `python3 tools/asset_import/forma_racers.py --check` | `FORMA RACERS match the registered exports`. A difference is either the ordered change or a fault; find out which before going on |
| 2 | **Mark the way back** | a local git tag before the first changed file, like `baseline/pre-forma-racers` | the tag exists |
| 3 | **Import** | `python3 tools/asset_import/forma_racers.py --driver ID`, then `python3 tools/asset_import/reaction_clips.py --driver ID` | only files of this driver and kart changed (`git status`) |
| 3a | **Against the reference sheet** | `tools/asset_import/likeness.py` (karts), tables `BRAIDS` and `WIND` in `gestures.py` | every difference from the sheet is either corrected there or named to the owner. The package itself is never changed; step 3 applies the corrections on every import |
| 4 | **Rig** | `python3 tools/validation/driver_rig.py`; for a new or changed skeleton `--write`, then read the difference in `assets/driver-rig.json` | `DRIVER RIG PASS`, no clip under `hands_leave_the_wheel` that should hold the wheel |
| 5 | **Grip and gestures** | tables `GRIP` and `HAND` in `tools/asset_import/steering_grip.py`, tables in `gestures.py`, `LIFTS` of the trophy in `trophy_lift.py` | `python3 -m unittest tests.test_driver_rig` |
| 6 | **Game data** | `./tools/assets data` | `game/content/racers.lua` holds the new lengths and the steering table with 65 entries |
| 7 | **Checksums** | `assets/processed/presentation/manifest.json`, `assets/processed/ui/career-art.json`, `coop-previews.json`, `assets/licenses/registry.json` | renewed only after the portrait was compared; if the driver looks different, render the portraits again |
| 8 | **Driver and kart in step** | `python3 tools/driver_sync.py FOLDER`, then `./dmengine` there | `SYNC ALL PASS` |
| 9 | **In the real race** | `./tools/defold build`, then the game with `--config=racing.review_driver=ID` | the list "Look at it" below |
| 10 | **Gates** | `./tools/defold smoke`, one full `./tools/validate` at the very end | both PASS |

Steps 3 to 6 always run in this order and from the start. Grip and gestures must never run twice over the same clips.

## The code it meets

| Part | File | What it expects |
| --- | --- | --- |
| which model belongs to whom | `game/content/racers.json` (written by the import) | `fixed_kart` and `fixed_driver` name each other, `clip_seconds` has 25 entries, the kart has `steer.left` and `steer.right` |
| which clip plays | `game/core/racers/driver_motion.lua` | the clip names of the contract. It knows nothing about single drivers; do not add an exception for one |
| how it plays | `game/core/racers/view.lua` | driver and kart have a clip of the same name and length; every clip has a track for every bone that any clip moves |
| gestures on the head alone | `game/core/racers/animation_layers.lua` | the bone `neck`. Reactions while the driver steers or boosts, see "Head layer" |
| reactions | `game/core/reactions/` | the seven `react_*` clips of `reaction_clips.py` |

## Look at it

Measured numbers do not replace this. From the front, the side and behind, in motion and not in single pictures:

1. Standing on the grid, then the start. Do the hands go from the gesture of the grid to the wheel without a jump?
2. Full lock left and right. Hands, steering wheel, front wheels in the same picture; elbows outside the body; thumbs on the rim.
3. Drift both ways, braking, reversing. Hair, braids, coats and bags beside the seat and the side pods.
4. Take-off and landing with the wheel turned.
5. Hit from the side, rammed from behind (outburst), finish as first and as last.
6. Recovery onto the road and restart of the race: same seat, no gesture left over.
7. Against the reference sheet: silhouette, colours, emblems, face. Say what differs; do not give a score without a measurement behind it.

## Traps this project fell into

- **A clip played once shows the standing rest pose afterwards.** Every base clip runs as a loop and is handed over 0.08 s before its end.
- **A bone without a track jumps** at the end of a cross-fade ([skinning-and-sync.md](skinning-and-sync.md)).
- **A third clip during a cross-fade drops the first one in one picture.** `driver_motion.lua` lets the fade out of a far pose finish. Long gestures with the hands off the wheel need this.
- **The same bone name does not mean the same axes.** Rotations cannot be copied from one driver to another.
- **A small separate mesh in a skinned model vanishes close to the camera** (Luca's lenses). Give it the box of the whole driver.
- **Clip times in bones are one picture old in `update`.** Whoever copies a bone does it in `late_update`.
- **Open surfaces vanish from behind**, and parts turned inside out look like holes. Look at the model with backface culling.
- **`kart.speed` has no sign.** Driving backwards shows only in the velocity against the heading. A test that sets a negative speed proves nothing about the game.
- **Other drivers' ids are seeds.** A renamed id changes the seeded races; that is no fault of the import.
- **The importer's format check demands 65 entries in the steering table.** Forgetting `./tools/assets data` leaves the old table in the game while every file looks right.
- **Feet are under the nose of most karts on purpose**, and cloth touches seat and side pods. Only what comes out on the other side is a fault.

## Head layer

Since 2027-01-01 the game shows the gestures of the head also while the driver steers or boosts, in the Riff Rewind too, and not with REDUCED MOTION: [In the game](animation-layers.md#in-the-game). A new driver needs nothing for it but the bone `neck`
and the seven `react_*` clips.

## Clips that do not exist yet (Sprint 11)

None of them was invented here. Today the clip in the last column plays.

| Missing | Plays today |
| --- | --- |
| hand brake (the package has no clip that reaches for a lever, the karts have no lever) | `brake` or the drift clip |
| shake of hands and head by the surface (kerb, gravel, ice); the kart gives the view no such signal either | the driving pose |
| suspension of the single wheels: no bones, no signal | the kart leans as a whole |
| spin-out or rolling over | `bump_left`, `bump_right` |
| waiting in the pit stop | `drive_idle`; Rhythm Kaur's braid therefore flies in the wind there although the kart stands |
| using the special ability | `boost` or the driving pose |
| podium climb: `victory_podium` exists but fits the podium of the package, not ours | `victory_jubilation` |
| face on the head layer: a layer moves bones, not the face | the face of the base clip |
