### soak-repeat-baseline-2b (Plan `repeat`, Fahrer `Standard`): **FAIL**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | FAIL | the driver stopped: TimeoutError('the race did not advance 5 s in 55 s of wall time (from 28.17)') |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R4 | PASS | the scene graph of 11 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | PASS | iron_chorus: 3 starts, scene {'collisionobjectc': 1093, 'factoryc': 127, 'goc': 2025, 'modelc': 270, 'particlefxc': 87}, instances [2025.0] |
| R5 | PASS | razorline_riot: 3 starts, scene {'collisionobjectc': 1113, 'factoryc': 135, 'goc': 2092, 'modelc': 290, 'particlefxc': 104}, instances [2092.0] |
| R5 | PASS | cathedral_of_ash: 2 starts, scene {'collisionobjectc': 1147, 'factoryc': 137, 'goc': 2107, 'modelc': 283, 'particlefxc': 81}, instances [2107.0] |
| R5 | PASS | machine_reign: 2 starts, scene {'collisionobjectc': 925, 'factoryc': 140, 'goc': 1821, 'modelc': 278, 'particlefxc': 32}, instances [1821.0] |
| R5 | PASS | frostfire_run: 2 starts, scene {'collisionobjectc': 1160, 'factoryc': 137, 'goc': 2119, 'modelc': 292, 'particlefxc': 95}, instances [2119.0] |
| R6 | INFO | iron_chorus process PSS (menu): visit 1 -> 2 (cycle 1 -> 6): +22.7 % (349384 -> 428667) (first load included) |
| R6 | INFO | iron_chorus GPU memory (menu): visit 1 -> 2 (cycle 1 -> 6): +0.1 % (146280 -> 146444) (first load included) |
| R6 | INFO | iron_chorus process PSS (race start): visit 1 -> 2 (cycle 1 -> 6): +17.8 % (364985 -> 430073) (first load included) |
| R6 | INFO | iron_chorus engine memory counter (start): visit 1 -> 2 (cycle 1 -> 6): +11.1 % (397356.0 -> 441572.0) (first load included) |
| R6 | INFO | iron_chorus Lua heap, lowest of the cycle: visit 1 -> 2: NOT MEASURED |
| R6 | FAIL | iron_chorus process PSS (menu): visit 2 -> 3 (cycle 6 -> 11): +18.2 % (428667 -> 506684) |
| R6 | PASS | iron_chorus GPU memory (menu): visit 2 -> 3 (cycle 6 -> 11): +0.0 % (146444 -> 146444) |
| R6 | FAIL | iron_chorus process PSS (race start): visit 2 -> 3 (cycle 6 -> 11): +18.5 % (430073 -> 509704) |
| R6 | FAIL | iron_chorus engine memory counter (start): visit 2 -> 3 (cycle 6 -> 11): +17.5 % (441572.0 -> 518928.0) |
| R6 | INFO | iron_chorus Lua heap, lowest of the cycle: visit 2 -> 3: NOT MEASURED |
| R6 | INFO | razorline_riot process PSS (menu): visit 1 -> 2 (cycle 2 -> 7): -5.9 % (499816 -> 470142) (first load included) |
| R6 | INFO | razorline_riot GPU memory (menu): visit 1 -> 2 (cycle 2 -> 7): +0.0 % (146336 -> 146340) (first load included) |
| R6 | INFO | razorline_riot process PSS (race start): visit 1 -> 2 (cycle 2 -> 7): +5.0 % (533601 -> 560450) (first load included) |
| R6 | INFO | razorline_riot engine memory counter (start): visit 1 -> 2 (cycle 2 -> 7): +1.3 % (564588.0 -> 572084.0) (first load included) |
| R6 | INFO | razorline_riot Lua heap, lowest of the cycle: visit 1 -> 2: NOT MEASURED |
| R6 | INFO | razorline_riot process PSS (menu): visit 2 -> 3: NOT MEASURED |
| R6 | INFO | razorline_riot GPU memory (menu): visit 2 -> 3: NOT MEASURED |
| R6 | WARN | razorline_riot process PSS (race start): visit 2 -> 3 (cycle 7 -> 12): +8.0 % (560450 -> 605452) |
| R6 | WARN | razorline_riot engine memory counter (start): visit 2 -> 3 (cycle 7 -> 12): +7.3 % (572084.0 -> 613784.0) |
| R6 | INFO | razorline_riot Lua heap, lowest of the cycle: visit 2 -> 3: NOT MEASURED |
| R6 | INFO | cathedral_of_ash process PSS (menu): visit 1 -> 2 (cycle 3 -> 8): -6.1 % (515404 -> 484138) (first load included) |
| R6 | INFO | cathedral_of_ash GPU memory (menu): visit 1 -> 2 (cycle 3 -> 8): +0.0 % (146624 -> 146640) (first load included) |
| R6 | INFO | cathedral_of_ash process PSS (race start): visit 1 -> 2 (cycle 3 -> 8): -5.8 % (514180 -> 484506) (first load included) |
| R6 | INFO | cathedral_of_ash engine memory counter (start): visit 1 -> 2 (cycle 3 -> 8): -9.3 % (546672.0 -> 495736.0) (first load included) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 1 -> 2: NOT MEASURED |
| R6 | INFO | machine_reign process PSS (menu): visit 1 -> 2 (cycle 4 -> 9): +102.0 % (210971 -> 426115) (first load included) |
| R6 | INFO | machine_reign GPU memory (menu): visit 1 -> 2 (cycle 4 -> 9): -0.0 % (146668 -> 146632) (first load included) |
| R6 | INFO | machine_reign process PSS (race start): visit 1 -> 2 (cycle 4 -> 9): -9.8 % (469732 -> 423786) (first load included) |
| R6 | INFO | machine_reign engine memory counter (start): visit 1 -> 2 (cycle 4 -> 9): +2.1 % (501464.0 -> 512136.0) (first load included) |
| R6 | INFO | machine_reign Lua heap, lowest of the cycle: visit 1 -> 2: NOT MEASURED |
| R6 | INFO | frostfire_run process PSS (menu): visit 1 -> 2 (cycle 5 -> 10): +34.7 % (317984 -> 428206) (first load included) |
| R6 | INFO | frostfire_run GPU memory (menu): visit 1 -> 2 (cycle 5 -> 10): -0.0 % (146612 -> 146600) (first load included) |
| R6 | INFO | frostfire_run process PSS (race start): visit 1 -> 2 (cycle 5 -> 10): +35.0 % (316255 -> 426972) (first load included) |
| R6 | INFO | frostfire_run engine memory counter (start): visit 1 -> 2 (cycle 5 -> 10): +34.2 % (326500.0 -> 438312.0) (first load included) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 1 -> 2: NOT MEASURED |
| R6 | INFO | PSS of the menu snapshots: 8.26 MiB per cycle over 11 cycles (new content included) |
| R7 | PASS | iron_chorus cycle 1 restart 1 racing +3: effects 17.0 (start 16.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | iron_chorus cycle 6 restart 1 racing +3: effects 17.0 (start 16.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | iron_chorus cycle 11 restart 1 racing +3: effects 16.0 (start 16.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | razorline_riot cycle 2 restart 1 racing +3: effects 20.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | razorline_riot cycle 7 restart 1 racing +3: effects 20.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | cathedral_of_ash cycle 3 restart 1 racing +3: effects 5.0 (start 6.0), objects 2107.0 (start 2107.0) |
| R7 | PASS | cathedral_of_ash cycle 8 restart 1 racing +3: effects 6.0 (start 6.0), objects 2107.0 (start 2107.0) |
| R7 | PASS | machine_reign cycle 4 restart 1 racing +3: effects 3.0 (start 3.0), objects 1821.0 (start 1821.0) |
| R7 | PASS | machine_reign cycle 9 restart 1 racing +3: effects 3.0 (start 3.0), objects 1821.0 (start 1821.0) |
| R7 | PASS | frostfire_run cycle 5 restart 1 racing +3: effects 5.0 (start 6.0), objects 2119.0 (start 2119.0) |
| R7 | PASS | frostfire_run cycle 10 restart 1 racing +3: effects 6.0 (start 6.0), objects 2119.0 (start 2119.0) |
| R8 | PASS | iron_chorus cycle 1 paused 1: effects 2.0 while paused, 3.0 before |
| R8 | PASS | razorline_riot cycle 2 paused 1: effects 4.0 while paused, 4.0 before |
| R8 | PASS | cathedral_of_ash cycle 3 paused 1: effects 13.0 while paused, 15.0 before |
| R8 | PASS | machine_reign cycle 4 paused 1: effects 4.0 while paused, 5.0 before |
| R8 | PASS | frostfire_run cycle 5 paused 1: effects 4.0 while paused, 4.0 before |
| R8 | PASS | iron_chorus cycle 6 paused 1: effects 0.0 while paused, 0.0 before |
| R8 | PASS | razorline_riot cycle 7 paused 1: effects 4.0 while paused, 4.0 before |
| R8 | PASS | cathedral_of_ash cycle 8 paused 1: effects 13.0 while paused, 15.0 before |
| R8 | PASS | machine_reign cycle 9 paused 1: effects 5.0 while paused, 5.0 before |
| R8 | PASS | frostfire_run cycle 10 paused 1: effects 4.0 while paused, 4.0 before |
| R8 | PASS | iron_chorus cycle 11 paused 1: effects 2.0 while paused, 3.0 before |
| R8 | PASS | razorline_riot cycle 12 paused 1: effects 1.0 while paused, 2.0 before |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 21.0) |
| R8b | PASS | 12 pauses with two census samples: the effect count never grows inside a pause (samples [[2, 2], [4, 4], [13, 13], [4, 4]]) |
