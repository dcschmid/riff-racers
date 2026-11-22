### soak-rain (Plan `rain`, Fahrer `Standard`): **PASS**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 32 snapshots, 4 cycles, 643.4 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | iron_chorus: 5 snapshots, always 103 listeners on the race bus |
| R3 | PASS | razorline_riot: 2 snapshots, always 103 listeners on the race bus |
| R3 | PASS | machine_reign: 2 snapshots, always 103 listeners on the race bus |
| R4 | PASS | the scene graph of 6 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | PASS | iron_chorus: 2 starts, scene {'collisionobjectc': 1093, 'factoryc': 127, 'goc': 2025, 'modelc': 270, 'particlefxc': 87}, instances [2025.0] |
| R5 | INFO | razorline_riot: one start only, nothing to compare |
| R5 | INFO | machine_reign: one start only, nothing to compare |
| R6 | INFO | iron_chorus process PSS (menu): visit 1 -> 2 (cycle 1 -> 4): +47.6 % (371311 -> 547972) (first load included) |
| R6 | INFO | iron_chorus GPU memory (menu): visit 1 -> 2 (cycle 1 -> 4): -0.7 % (150420 -> 149332) (first load included) |
| R6 | INFO | iron_chorus process PSS (race start): visit 1 -> 2 (cycle 1 -> 4): +43.8 % (378176 -> 543968) (first load included) |
| R6 | INFO | iron_chorus engine memory counter (start): visit 1 -> 2 (cycle 1 -> 4): +41.4 % (400740.0 -> 566692.0) (first load included) |
| R6 | INFO | iron_chorus Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 4): +0.6 % (21311 -> 21442) (first load included) |
| R6 | INFO | no track was visited three times: the growth from visit to visit is shown but cannot be judged (plan `repeat` does) |
| R6 | INFO | PSS of the menu snapshots: 53.84 MiB per cycle over 4 cycles (new content included) |
| R7 | PASS | iron_chorus cycle 1 restart 1 racing +3: effects 16.0 (start 15.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | iron_chorus cycle 1 restart 2 racing +3: effects 15.0 (start 15.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | iron_chorus cycle 4 restart 1 racing +3: effects 16.0 (start 15.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | razorline_riot cycle 2 restart 1 racing +3: effects 20.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | machine_reign cycle 3 restart 1 racing +3: effects 1.0 (start 1.0), objects 1819.0 (start 1819.0) |
| R8 | PASS | iron_chorus cycle 1 paused 1: effects 12.0 while paused, 12.0 before |
| R8 | PASS | razorline_riot cycle 2 paused 1: effects 0.0 while paused, 0.0 before |
| R8 | PASS | machine_reign cycle 3 paused 1: effects 4.0 while paused, 5.0 before |
| R8 | PASS | iron_chorus cycle 4 paused 1: effects 12.0 while paused, 12.0 before |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 25.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | PASS | 4 pauses with two census samples: the effect count never grows inside a pause (samples [[12, 12], [0, 0], [4, 4], [12, 12]]) |
