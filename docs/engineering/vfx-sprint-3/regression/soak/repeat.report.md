### soak-repeat (Plan `repeat`, Fahrer `Standard`): **FAIL**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 107 snapshots, 15 cycles, 1604.7 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | iron_chorus: 6 snapshots, always 103 listeners on the race bus |
| R3 | PASS | razorline_riot: 6 snapshots, always 103 listeners on the race bus |
| R3 | PASS | cathedral_of_ash: 6 snapshots, always 103 listeners on the race bus |
| R3 | PASS | machine_reign: 6 snapshots, always 103 listeners on the race bus |
| R3 | PASS | frostfire_run: 6 snapshots, always 103 listeners on the race bus |
| R4 | PASS | the scene graph of 16 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | PASS | iron_chorus: 3 starts, scene {'collisionobjectc': 1093, 'factoryc': 127, 'goc': 2025, 'modelc': 270, 'particlefxc': 87}, instances [2025.0] |
| R5 | PASS | razorline_riot: 3 starts, scene {'collisionobjectc': 1113, 'factoryc': 135, 'goc': 2092, 'modelc': 290, 'particlefxc': 104}, instances [2092.0] |
| R5 | PASS | cathedral_of_ash: 3 starts, scene {'collisionobjectc': 1147, 'factoryc': 137, 'goc': 2121, 'modelc': 283, 'particlefxc': 95}, instances [2121.0] |
| R5 | PASS | machine_reign: 3 starts, scene {'collisionobjectc': 925, 'factoryc': 140, 'goc': 1823, 'modelc': 278, 'particlefxc': 34}, instances [1823.0] |
| R5 | PASS | frostfire_run: 3 starts, scene {'collisionobjectc': 1160, 'factoryc': 137, 'goc': 2123, 'modelc': 292, 'particlefxc': 99}, instances [2123.0] |
| R6 | INFO | iron_chorus process PSS (menu): visit 1 -> 2 (cycle 1 -> 6): +41.8 % (361471 -> 512707) (first load included) |
| R6 | INFO | iron_chorus GPU memory (menu): visit 1 -> 2 (cycle 1 -> 6): +0.1 % (146284 -> 146440) (first load included) |
| R6 | INFO | iron_chorus process PSS (race start): visit 1 -> 2 (cycle 1 -> 6): +39.0 % (375800 -> 522504) (first load included) |
| R6 | INFO | iron_chorus engine memory counter (start): visit 1 -> 2 (cycle 1 -> 6): +36.8 % (398544.0 -> 545128.0) (first load included) |
| R6 | INFO | iron_chorus Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 6): +23.5 % (15502 -> 19149) (first load included) |
| R6 | PASS | iron_chorus process PSS (menu): visit 2 -> 3 (cycle 6 -> 11): -4.8 % (512707 -> 488288) |
| R6 | PASS | iron_chorus GPU memory (menu): visit 2 -> 3 (cycle 6 -> 11): +0.0 % (146440 -> 146444) |
| R6 | WARN | iron_chorus process PSS (race start): visit 2 -> 3 (cycle 6 -> 11): +9.4 % (522504 -> 571879) |
| R6 | WARN | iron_chorus engine memory counter (start): visit 2 -> 3 (cycle 6 -> 11): +9.0 % (545128.0 -> 594344.0) |
| R6 | INFO | iron_chorus Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 6 -> 11): -17.9 % (19149 -> 15726) (garbage collected: see the trend in R10) |
| R6 | INFO | razorline_riot process PSS (menu): visit 1 -> 2 (cycle 2 -> 7): +5.6 % (541167 -> 571452) (first load included) |
| R6 | INFO | razorline_riot GPU memory (menu): visit 1 -> 2 (cycle 2 -> 7): +0.0 % (146324 -> 146336) (first load included) |
| R6 | INFO | razorline_riot process PSS (race start): visit 1 -> 2 (cycle 2 -> 7): +8.0 % (560264 -> 605051) (first load included) |
| R6 | INFO | razorline_riot engine memory counter (start): visit 1 -> 2 (cycle 2 -> 7): +7.7 % (582504.0 -> 627648.0) (first load included) |
| R6 | INFO | razorline_riot Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 2 -> 7): +4.8 % (14113 -> 14794) (first load included) |
| R6 | PASS | razorline_riot process PSS (menu): visit 2 -> 3 (cycle 7 -> 12): +4.0 % (571452 -> 594447) |
| R6 | PASS | razorline_riot GPU memory (menu): visit 2 -> 3 (cycle 7 -> 12): +0.0 % (146336 -> 146336) |
| R6 | PASS | razorline_riot process PSS (race start): visit 2 -> 3 (cycle 7 -> 12): +3.8 % (605051 -> 627839) |
| R6 | PASS | razorline_riot engine memory counter (start): visit 2 -> 3 (cycle 7 -> 12): +3.6 % (627648.0 -> 650388.0) |
| R6 | INFO | razorline_riot Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 7 -> 12): +24.2 % (14794 -> 18377) (garbage collected: see the trend in R10) |
| R6 | INFO | cathedral_of_ash process PSS (menu): visit 1 -> 2 (cycle 3 -> 8): +12.6 % (434096 -> 488948) (first load included) |
| R6 | INFO | cathedral_of_ash GPU memory (menu): visit 1 -> 2 (cycle 3 -> 8): -0.0 % (146636 -> 146600) (first load included) |
| R6 | INFO | cathedral_of_ash process PSS (race start): visit 1 -> 2 (cycle 3 -> 8): -5.2 % (509867 -> 483159) (first load included) |
| R6 | INFO | cathedral_of_ash engine memory counter (start): visit 1 -> 2 (cycle 3 -> 8): -5.1 % (533332.0 -> 505892.0) (first load included) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 3 -> 8): -35.1 % (20531 -> 13334) (first load included) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 2 -> 3 (cycle 8 -> 13): +0.8 % (488948 -> 492891) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 2 -> 3 (cycle 8 -> 13): +0.0 % (146600 -> 146640) |
| R6 | FAIL | cathedral_of_ash process PSS (race start): visit 2 -> 3 (cycle 8 -> 13): +23.0 % (483159 -> 594483) |
| R6 | FAIL | cathedral_of_ash engine memory counter (start): visit 2 -> 3 (cycle 8 -> 13): +22.0 % (505892.0 -> 617196.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 8 -> 13): +18.9 % (13334 -> 15858) (garbage collected: see the trend in R10) |
| R6 | INFO | machine_reign process PSS (menu): visit 1 -> 2 (cycle 4 -> 9): +7.7 % (460468 -> 495767) (first load included) |
| R6 | INFO | machine_reign GPU memory (menu): visit 1 -> 2 (cycle 4 -> 9): -0.5 % (146628 -> 145856) (first load included) |
| R6 | INFO | machine_reign process PSS (race start): visit 1 -> 2 (cycle 4 -> 9): +7.5 % (460967 -> 495592) (first load included) |
| R6 | INFO | machine_reign engine memory counter (start): visit 1 -> 2 (cycle 4 -> 9): +7.4 % (482920.0 -> 518592.0) (first load included) |
| R6 | INFO | machine_reign Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 4 -> 9): -8.7 % (19362 -> 17687) (first load included) |
| R6 | PASS | machine_reign process PSS (menu): visit 2 -> 3 (cycle 9 -> 14): +1.4 % (495767 -> 502703) |
| R6 | PASS | machine_reign GPU memory (menu): visit 2 -> 3 (cycle 9 -> 14): +0.5 % (145856 -> 146640) |
| R6 | PASS | machine_reign process PSS (race start): visit 2 -> 3 (cycle 9 -> 14): +1.6 % (495592 -> 503524) |
| R6 | PASS | machine_reign engine memory counter (start): visit 2 -> 3 (cycle 9 -> 14): +1.4 % (518592.0 -> 526056.0) |
| R6 | INFO | machine_reign Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 9 -> 14): +5.4 % (17687 -> 18649) (garbage collected: see the trend in R10) |
| R6 | INFO | frostfire_run process PSS (menu): visit 1 -> 2 (cycle 5 -> 10): +3.3 % (479947 -> 495787) (first load included) |
| R6 | INFO | frostfire_run GPU memory (menu): visit 1 -> 2 (cycle 5 -> 10): +0.0 % (146604 -> 146612) (first load included) |
| R6 | INFO | frostfire_run process PSS (race start): visit 1 -> 2 (cycle 5 -> 10): +3.2 % (480316 -> 495791) (first load included) |
| R6 | INFO | frostfire_run engine memory counter (start): visit 1 -> 2 (cycle 5 -> 10): +3.3 % (502484.0 -> 519008.0) (first load included) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 5 -> 10): -4.1 % (16323 -> 15659) (first load included) |
| R6 | PASS | frostfire_run process PSS (menu): visit 2 -> 3 (cycle 10 -> 15): +1.4 % (495787 -> 502719) |
| R6 | PASS | frostfire_run GPU memory (menu): visit 2 -> 3 (cycle 10 -> 15): -0.0 % (146612 -> 146608) |
| R6 | PASS | frostfire_run process PSS (race start): visit 2 -> 3 (cycle 10 -> 15): +1.4 % (495791 -> 502624) |
| R6 | PASS | frostfire_run engine memory counter (start): visit 2 -> 3 (cycle 10 -> 15): +1.4 % (519008.0 -> 526176.0) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 10 -> 15): +6.4 % (15659 -> 16669) (garbage collected: see the trend in R10) |
| R6 | INFO | PSS of the menu snapshots: 5.24 MiB per cycle over 15 cycles (new content included) |
| R7 | PASS | iron_chorus cycle 1 restart 1 racing +3: effects 17.0 (start 16.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | iron_chorus cycle 6 restart 1 racing +3: effects 17.0 (start 16.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | iron_chorus cycle 11 restart 1 racing +3: effects 18.0 (start 16.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | razorline_riot cycle 2 restart 1 racing +3: effects 20.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | razorline_riot cycle 7 restart 1 racing +3: effects 20.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | razorline_riot cycle 12 restart 1 racing +3: effects 20.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | cathedral_of_ash cycle 3 restart 1 racing +3: effects 10.0 (start 11.0), objects 2121.0 (start 2121.0) |
| R7 | PASS | cathedral_of_ash cycle 8 restart 1 racing +3: effects 11.0 (start 11.0), objects 2121.0 (start 2121.0) |
| R7 | PASS | cathedral_of_ash cycle 13 restart 1 racing +3: effects 11.0 (start 11.0), objects 2121.0 (start 2121.0) |
| R7 | PASS | machine_reign cycle 4 restart 1 racing +3: effects 3.0 (start 3.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | machine_reign cycle 9 restart 1 racing +3: effects 3.0 (start 3.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | machine_reign cycle 14 restart 1 racing +3: effects 3.0 (start 3.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | frostfire_run cycle 5 restart 1 racing +3: effects 5.0 (start 6.0), objects 2123.0 (start 2123.0) |
| R7 | PASS | frostfire_run cycle 10 restart 1 racing +3: effects 6.0 (start 6.0), objects 2123.0 (start 2123.0) |
| R7 | PASS | frostfire_run cycle 15 restart 1 racing +3: effects 6.0 (start 6.0), objects 2123.0 (start 2123.0) |
| R8 | PASS | iron_chorus cycle 1 paused 1: effects 0.0 while paused, 0.0 before |
| R8 | PASS | razorline_riot cycle 2 paused 1: effects 2.0 while paused, 2.0 before |
| R8 | PASS | cathedral_of_ash cycle 3 paused 1: effects 14.0 while paused, 12.0 before |
| R8 | PASS | machine_reign cycle 4 paused 1: effects 4.0 while paused, 3.0 before |
| R8 | PASS | frostfire_run cycle 5 paused 1: effects 4.0 while paused, 4.0 before |
| R8 | PASS | iron_chorus cycle 6 paused 1: effects 2.0 while paused, 2.0 before |
| R8 | PASS | razorline_riot cycle 7 paused 1: effects 1.0 while paused, 2.0 before |
| R8 | PASS | cathedral_of_ash cycle 8 paused 1: effects 14.0 while paused, 14.0 before |
| R8 | PASS | machine_reign cycle 9 paused 1: effects 5.0 while paused, 5.0 before |
| R8 | PASS | frostfire_run cycle 10 paused 1: effects 4.0 while paused, 4.0 before |
| R8 | PASS | iron_chorus cycle 11 paused 1: effects 0.0 while paused, 0.0 before |
| R8 | PASS | razorline_riot cycle 12 paused 1: effects 1.0 while paused, 2.0 before |
| R8 | PASS | cathedral_of_ash cycle 13 paused 1: effects 14.0 while paused, 12.0 before |
| R8 | PASS | machine_reign cycle 14 paused 1: effects 4.0 while paused, 3.0 before |
| R8 | PASS | frostfire_run cycle 15 paused 1: effects 3.0 while paused, 4.0 before |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 20.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | PASS | 15 pauses with two census samples: the effect count never grows inside a pause (samples [[0, 0], [2, 2], [14, 14], [4, 4]]) |
