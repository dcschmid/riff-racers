### soak-snow-2 (Plan `snow`, Fahrer `Standard`): **PASS**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 32 snapshots, 4 cycles, 648.3 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | frostfire_run: 7 snapshots, always 103 listeners on the race bus |
| R3 | PASS | cathedral_of_ash: 2 snapshots, always 103 listeners on the race bus |
| R4 | PASS | the scene graph of 6 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | PASS | frostfire_run: 3 starts, scene {'collisionobjectc': 1160, 'factoryc': 137, 'goc': 2119, 'modelc': 292, 'particlefxc': 95}, instances [2119.0] |
| R5 | INFO | cathedral_of_ash: one start only, nothing to compare |
| R6 | INFO | frostfire_run process PSS (menu): visit 1 -> 2 (cycle 1 -> 2): +0.5 % (346725 -> 348621) (first load included) |
| R6 | INFO | frostfire_run GPU memory (menu): visit 1 -> 2 (cycle 1 -> 2): +0.0 % (150544 -> 150564) (first load included) |
| R6 | INFO | frostfire_run process PSS (race start): visit 1 -> 2 (cycle 1 -> 2): +24.8 % (279290 -> 348518) (first load included) |
| R6 | INFO | frostfire_run engine memory counter (start): visit 1 -> 2 (cycle 1 -> 2): +21.9 % (311652.0 -> 379828.0) (first load included) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 2): -18.3 % (17849 -> 14586) (first load included) |
| R6 | PASS | frostfire_run process PSS (menu): visit 2 -> 3 (cycle 2 -> 4): +3.9 % (348621 -> 362283) |
| R6 | PASS | frostfire_run GPU memory (menu): visit 2 -> 3 (cycle 2 -> 4): -0.9 % (150564 -> 149228) |
| R6 | PASS | frostfire_run process PSS (race start): visit 2 -> 3 (cycle 2 -> 4): +4.1 % (348518 -> 362824) |
| R6 | PASS | frostfire_run engine memory counter (start): visit 2 -> 3 (cycle 2 -> 4): +4.0 % (379828.0 -> 394904.0) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 2 -> 4): +27.9 % (14586 -> 18651) (garbage collected: see the trend in R10) |
| R6 | INFO | PSS of the menu snapshots: 5.86 MiB per cycle over 4 cycles (new content included) |
| R7 | PASS | frostfire_run cycle 1 restart 1 racing +3: effects 3.0 (start 4.0), objects 2119.0 (start 2119.0) |
| R7 | PASS | frostfire_run cycle 1 restart 2 racing +3: effects 4.0 (start 4.0), objects 2119.0 (start 2119.0) |
| R7 | PASS | frostfire_run cycle 2 restart 1 racing +3: effects 4.0 (start 4.0), objects 2119.0 (start 2119.0) |
| R7 | PASS | frostfire_run cycle 4 restart 1 racing +3: effects 4.0 (start 4.0), objects 2119.0 (start 2119.0) |
| R7 | PASS | cathedral_of_ash cycle 3 restart 1 racing +3: effects 11.0 (start 10.0), objects 2121.0 (start 2121.0) |
| R8 | PASS | frostfire_run cycle 1 paused 1: effects 16.0 while paused, 15.0 before |
| R8 | PASS | frostfire_run cycle 2 paused 1: effects 16.0 while paused, 15.0 before |
| R8 | PASS | cathedral_of_ash cycle 3 paused 1: effects 12.0 while paused, 10.0 before |
| R8 | PASS | frostfire_run cycle 4 paused 1: effects 15.0 while paused, 14.0 before |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 16.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | PASS | 4 pauses with two census samples: the effect count never grows inside a pause (samples [[16, 16], [16, 16], [12, 12], [15, 15]]) |
