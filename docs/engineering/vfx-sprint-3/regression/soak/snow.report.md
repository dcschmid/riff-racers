### soak-snow (Plan `snow`, Fahrer `Standard`): **WARN**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 32 snapshots, 4 cycles, 637.8 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | frostfire_run: 7 snapshots, always 103 listeners on the race bus |
| R3 | PASS | cathedral_of_ash: 2 snapshots, always 103 listeners on the race bus |
| R4 | PASS | the scene graph of 6 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | PASS | frostfire_run: 3 starts, scene {'collisionobjectc': 1160, 'factoryc': 137, 'goc': 2119, 'modelc': 292, 'particlefxc': 95}, instances [2119.0] |
| R5 | INFO | cathedral_of_ash: one start only, nothing to compare |
| R6 | INFO | frostfire_run process PSS (menu): visit 1 -> 2 (cycle 1 -> 2): +7.6 % (312958 -> 336638) (first load included) |
| R6 | INFO | frostfire_run GPU memory (menu): visit 1 -> 2 (cycle 1 -> 2): +0.5 % (149740 -> 150560) (first load included) |
| R6 | INFO | frostfire_run process PSS (race start): visit 1 -> 2 (cycle 1 -> 2): +17.2 % (287834 -> 337305) (first load included) |
| R6 | INFO | frostfire_run engine memory counter (start): visit 1 -> 2 (cycle 1 -> 2): +15.5 % (310744.0 -> 358828.0) (first load included) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 2): -27.6 % (17316 -> 12533) (first load included) |
| R6 | WARN | frostfire_run process PSS (menu): visit 2 -> 3 (cycle 2 -> 4): +9.7 % (336638 -> 369306) |
| R6 | PASS | frostfire_run GPU memory (menu): visit 2 -> 3 (cycle 2 -> 4): -0.9 % (150560 -> 149196) |
| R6 | WARN | frostfire_run process PSS (race start): visit 2 -> 3 (cycle 2 -> 4): +8.6 % (337305 -> 366205) |
| R6 | WARN | frostfire_run engine memory counter (start): visit 2 -> 3 (cycle 2 -> 4): +8.4 % (358828.0 -> 388876.0) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 2 -> 4): +31.4 % (12533 -> 16468) (garbage collected: see the trend in R10) |
| R6 | INFO | PSS of the menu snapshots: 18.92 MiB per cycle over 4 cycles (new content included) |
| R7 | PASS | frostfire_run cycle 1 restart 1 racing +3: effects 3.0 (start 4.0), objects 2119.0 (start 2119.0) |
| R7 | PASS | frostfire_run cycle 1 restart 2 racing +3: effects 4.0 (start 4.0), objects 2119.0 (start 2119.0) |
| R7 | PASS | frostfire_run cycle 2 restart 1 racing +3: effects 4.0 (start 4.0), objects 2119.0 (start 2119.0) |
| R7 | PASS | frostfire_run cycle 4 restart 1 racing +3: effects 3.0 (start 4.0), objects 2119.0 (start 2119.0) |
| R7 | PASS | cathedral_of_ash cycle 3 restart 1 racing +3: effects 11.0 (start 11.0), objects 2121.0 (start 2121.0) |
| R8 | PASS | frostfire_run cycle 1 paused 1: effects 15.0 while paused, 15.0 before |
| R8 | PASS | frostfire_run cycle 2 paused 1: effects 16.0 while paused, 15.0 before |
| R8 | PASS | cathedral_of_ash cycle 3 paused 1: effects 11.0 while paused, 10.0 before |
| R8 | PASS | frostfire_run cycle 4 paused 1: effects 16.0 while paused, 15.0 before |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 16.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | PASS | 4 pauses with two census samples: the effect count never grows inside a pause (samples [[15, 15], [16, 16], [11, 11], [16, 16]]) |
