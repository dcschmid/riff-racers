### soak-gl (Plan `gl`, Fahrer `Standard`): **PASS**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 17 snapshots, 2 cycles, 247.0 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | iron_chorus: 2 snapshots, always 103 listeners on the race bus |
| R3 | PASS | frostfire_run: 2 snapshots, always 103 listeners on the race bus |
| R4 | PASS | the scene graph of 4 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | INFO | iron_chorus: one start only, nothing to compare |
| R5 | INFO | frostfire_run: one start only, nothing to compare |
| R6 | INFO | no track was visited three times: the growth from visit to visit is shown but cannot be judged (plan `repeat` does) |
| R7 | PASS | iron_chorus cycle 1 restart 1 racing +3: effects 16.0 (start 15.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | frostfire_run cycle 2 restart 1 racing +3: effects 6.0 (start 6.0), objects 2123.0 (start 2123.0) |
| R8 | PASS | iron_chorus cycle 1 paused 1: effects 9.0 while paused, 9.0 before |
| R8 | PASS | frostfire_run cycle 2 paused 1: effects 14.0 while paused, 13.0 before |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 16.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | PASS | 2 pauses with two census samples: the effect count never grows inside a pause (samples [[9, 9], [14, 14]]) |
