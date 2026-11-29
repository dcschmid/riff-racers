### soak-snow-baseline (Plan `snow`, Fahrer `Standard`): **FAIL**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 32 snapshots, 4 cycles, 647.7 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R4 | PASS | the scene graph of 6 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | PASS | frostfire_run: 3 starts, scene {'collisionobjectc': 1160, 'factoryc': 137, 'goc': 2115, 'modelc': 292, 'particlefxc': 91}, instances [2115.0] |
| R5 | INFO | cathedral_of_ash: one start only, nothing to compare |
| R6 | INFO | frostfire_run process PSS (menu): visit 1 -> 2 (cycle 1 -> 2): +1.1 % (300683 -> 303911) (first load included) |
| R6 | INFO | frostfire_run GPU memory (menu): visit 1 -> 2 (cycle 1 -> 2): +0.5 % (149748 -> 150540) (first load included) |
| R6 | INFO | frostfire_run process PSS (race start): visit 1 -> 2 (cycle 1 -> 2): +16.4 % (280589 -> 326651) (first load included) |
| R6 | INFO | frostfire_run engine memory counter (start): visit 1 -> 2 (cycle 1 -> 2): +14.8 % (312308.0 -> 358412.0) (first load included) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 1 -> 2: NOT MEASURED |
| R6 | FAIL | frostfire_run process PSS (menu): visit 2 -> 3 (cycle 2 -> 4): +16.3 % (303911 -> 353541) |
| R6 | PASS | frostfire_run GPU memory (menu): visit 2 -> 3 (cycle 2 -> 4): -0.9 % (150540 -> 149196) |
| R6 | WARN | frostfire_run process PSS (race start): visit 2 -> 3 (cycle 2 -> 4): +6.8 % (326651 -> 348863) |
| R6 | WARN | frostfire_run engine memory counter (start): visit 2 -> 3 (cycle 2 -> 4): +6.2 % (358412.0 -> 380532.0) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 2 -> 3: NOT MEASURED |
| R6 | INFO | PSS of the menu snapshots: 19.78 MiB per cycle over 4 cycles (new content included) |
| R7 | PASS | frostfire_run cycle 1 restart 1 racing +3: effects 3.0 (start 4.0), objects 2115.0 (start 2115.0) |
| R7 | PASS | frostfire_run cycle 1 restart 2 racing +3: effects 3.0 (start 4.0), objects 2115.0 (start 2115.0) |
| R7 | PASS | frostfire_run cycle 2 restart 1 racing +3: effects 4.0 (start 4.0), objects 2115.0 (start 2115.0) |
| R7 | PASS | frostfire_run cycle 4 restart 1 racing +3: effects 3.0 (start 4.0), objects 2115.0 (start 2115.0) |
| R7 | PASS | cathedral_of_ash cycle 3 restart 1 racing +3: effects 6.0 (start 6.0), objects 2107.0 (start 2107.0) |
| R8 | PASS | frostfire_run cycle 1 paused 1: effects 14.0 while paused, 14.0 before |
| R8 | PASS | frostfire_run cycle 2 paused 1: effects 14.0 while paused, 15.0 before |
| R8 | PASS | cathedral_of_ash cycle 3 paused 1: effects 7.0 while paused, 7.0 before |
| R8 | PASS | frostfire_run cycle 4 paused 1: effects 14.0 while paused, 14.0 before |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 15.0) |
| R8b | PASS | 4 pauses with two census samples: the effect count never grows inside a pause (samples [[14, 14], [14, 14], [7, 7], [14, 14]]) |
