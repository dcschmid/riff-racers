# Trophies

Since 2027-01-01, by the owner's order: the Metal World has a champion's trophy of its own, and every track has one too. The neutral cup (`championship-trophy.glb`, two small handles and a star) stays as
the fallback for a world without an own trophy.

| Trophy | Shape | Where it is seen |
|---|---|---|
| `metal_champion` | golden chalice with two horns, a crown of spikes, fire, a plectrum with a bolt, five stones (one for each track) | championship ceremony and trophy room (3D), career, world selection, PERFECT SET |
| `iron_chorus` | loudspeaker cabinet with horns | results, podium, track selection |
| `razorline_riot` | saw blade with a skull | the same |
| `cathedral_of_ash` | gothic window with organ pipes between two small towers (no cross) | the same |
| `machine_reign` (Thunderforge) | war hammer with a bolt | the same |
| `frostfire_run` | round shield, half ice, half fire | the same |

Each exists in gold, silver and bronze. Accents (fire, ice, lamps) keep their colour in every medal, so the track stays readable. No letters, runes or crosses.

## Files

- Master: `assets/blender/metal-trophies.blend`, one object for each design and medal, and `metal_champion-stage`: the same shape as `metal_champion-gold` in colours for the stage. The stage lamps are orange and
  pink; gold in its real colour looks like apricot there, so this object is greener and has more contrast between upper and lower faces.
- 3D: `assets/processed/presentation/metal-champion-trophy.glb`, 2,424 triangles, exported from `metal_champion-stage` under the name `metal-champion-trophy`. Registered in `manifest.json` beside it.
- Pictures: `assets/processed/ui/trophies/trophy-<design>-<medal>.png` (256 px) and `assets/processed/ui/career-trophy.png` (384 px), all in `game/ui/championship/art.atlas`. Recipe and checksums:
  `assets/processed/ui/trophies.json`.
- `icons.trophy(self,x,y,size,medal,track)` in `game/ui/common/icons.lua` draws a picture; without a track it is the champion's trophy, without a medal a dark one (not won yet).
- `game/ui/presentation/theme.lua` binds the 3D trophy of a world (`trophy="#trophy_metal"`). `tools/asset_import/show_presentation.py` generates its `.model`, `.go` and `.factory`.

A new world needs: its own champion's trophy (GLB with the origin .12 above the underside of the foot and a foot of about .074 m radius), a picture for every track and medal, a line in `theme.lua`.

## The champion and the trophy

The trophy stands on the open right hand. Until 2027-01-01 the fist was closed around the stem: the foot of the cup swallowed the wrist, and the bowl was 1 to 6 cm inside the hair, head or sleeve of ten drivers
(5 to 12 cm inside chest or arm on the way up).

- `tools/asset_import/trophy_lift.py`, called by `reaction_clips.py`, writes `trophy_raise` (5.97 s) and `trophy_hold` for every driver from the driver's own `standing_idle`. The palm points up all the time, the
  wrist goes round the shoulder, the forearm takes its share of the twist, `corr_elbow_R` follows the elbow.
- It also measures the point of the hand on which the trophy stands and writes it to `trophy_hand` in `game/content/racers.json`.
- `LIFTS` in that file lists what a driver does differently: Mika holds it further forward (ponytail), Zoe waits further out (hair), Nia, Rhythm and Jax hold it nearer to the finger tips (cuff, bangles, studs).
- `game/ui/presentation/driver_preview.lua` moves the trophy (`M.HELD`, `M.trophy_at`): it comes down from above edge on, lands at 1.05 s, gives the hand a small dip and turns its front to the camera while it goes up.
  With REDUCED MOTION it grows on the hand instead. After a skipped ceremony it is up at once.
- `tests/test_show_presentation.py` checks for every driver: palm up, the trophy clear of the figure from the landing to the end, both clips meet, and the numbers in Lua and Python agree.
