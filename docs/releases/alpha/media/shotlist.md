# ALPHA-09 shotlist and coverage

The picture list with captions, alt texts, source runs and hashes is generated from `shots.json` by `curate.py`: see [shotlist.generated.md](shotlist.generated.md). 39 JPEGs (1920×1080) are in [screenshots/](screenshots/); the 1920×1080 PNG originals are under `build/alpha09/` (not in Git, SHA-256 in `shots.json`).

## How they were taken

`tools/release/media_capture.py` starts a game inside a headless `gamescope` (the Radeon renders, no desktop window) and takes `gamescopectl screenshot` pictures. **release:** the release engine of the Alpha candidate bundle (`dist/beta/0.1.0-alpha.1/linux/RiffRacers`, `0.1.0-alpha.1+rc.1`, commit `dcc468cd`) started through its own `riff-racers` launcher, fresh save profile, real key presses. **dev:** the debug engine of the same game content (working tree at `52a8de9d`, build recorded per picture in `shots.json`) with developer switches (track, seed, AI drives the player's kart); no developer overlay. The dev engine is used for the four tracks that a fresh profile has not unlocked and for the finish flow, because the release engine ignores developer switches. This is stated, not hidden.

## Coverage against the task

| Required | Covered by | Gap |
|---|---|---|
| All released tracks | Iron Chorus, Razorline Riot, Cathedral Circuit, Thunderforge, Frostfire Run: 3 to 4 gameplay pictures each (dev), Iron Chorus also from the release engine | none |
| Races | 19 gameplay pictures (dev) and 3 release-engine race pictures, the start "GO!", the pack, jumps and ramps | none |
| HUD | position, lap, timer, speed, minimap, tyre damage with pit advice (release), forecast panel (release) | no picture of an active pit stop (the player does not pit in autoplay; the pit advice is shown) |
| Drivers and karts | driver select with the 3D stage (two pictures), championship hub, race karts | no per-kart close-ups |
| Audio and effects scenes | boost pads and boost trails, sparks and fire, rain (Thunderforge) and snow (Frostfire Run), crowds, tunnel effects; the teaser carries the sound | stills cannot show audio |
| Menus | title, main menu, track select, difficulty, pause, championship, career, settings | credits, accessibility and co-op lobby are not pictured; the settings picture comes from the candidate, which does not yet show the version line at the top (A7-04) |
| After the race | podium, results table, Riff Rewind offer, replay, save dialog | none |

## Rules for use

Only these pictures, labelled as Alpha. The career key art (`assets/processed/ui/metal-career-banner.png`) is an AI illustration and is **not** among them. After the final rebuild, take the pictures that show changed UI again (settings, credits) with `media_capture.py --engine release`; the gameplay pictures stay valid as long as tracks and HUD do not change.
