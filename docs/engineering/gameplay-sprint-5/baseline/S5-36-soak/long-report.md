### long (Plan `s536_long`, Fahrer `Standard`): **PASS**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 22 snapshots, 2 cycles, 1469.1 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | iron_chorus: 2 snapshots, always 108 listeners on the race bus |
| R3 | PASS | frostfire_run: 1 snapshots, always 108 listeners on the race bus |
| R4 | PASS | the scene graph of 3 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | INFO | iron_chorus: one start only, nothing to compare |
| R5 | INFO | frostfire_run: one start only, nothing to compare |
| R6 | INFO | no track was visited three times: the growth from visit to visit is shown but cannot be judged (plan `repeat` does) |
| R8 | PASS | iron_chorus cycle 1 paused 1: effects 16.0 while paused, 11.0 before |
| R9 | PASS | cycle 1: 11 snapshots of one race, instances [2025.0, 2026.0], models [270.0], effects [14.0, 14.0, 20.0, 9.0, 14.0, 15.0, 19.0, 0.0, 10.0, 11.0, 13.0] |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 20.0) |
| R-info | INFO | pit stops logged in the longest race: 15 |
| R8b | PASS | 1 pauses with two census samples: the effect count never grows inside a pause (samples [[16, 16]]) |
