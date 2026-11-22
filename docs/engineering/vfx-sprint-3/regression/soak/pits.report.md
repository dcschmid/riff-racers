### soak-pits (Plan `pits`, Fahrer `Standard`): **PASS**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 12 snapshots, 1 cycles, 834.6 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | iron_chorus: 1 snapshots, always 103 listeners on the race bus |
| R4 | PASS | the scene graph of 2 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | INFO | iron_chorus: one start only, nothing to compare |
| R6 | INFO | no track was visited three times: the growth from visit to visit is shown but cannot be judged (plan `repeat` does) |
| R9 | PASS | cycle 1: 8 snapshots of one race, instances [2025.0, 2026.0], models [270.0], effects [15.0, 14.0, 18.0, 0.0, 14.0, 11.0, 17.0, 2.0] |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 18.0) |
| R-info | INFO | pit stops logged in the longest race: 13 |
| R8b | INFO | no pause with two census samples in the engine log: NOT MEASURED |
