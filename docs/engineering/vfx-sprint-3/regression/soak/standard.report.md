### soak-standard (Plan `standard`, Fahrer `Standard`): **FAIL**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | FAIL | the driver stopped: RuntimeError("result action track_select not offered (['retry', 'results_difficulty', 'results_tracks', 'next_track', 'results_next', 'main_menu', 'tables', 'rewind_library'])") |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | iron_chorus: 5 snapshots, always 103 listeners on the race bus |
| R3 | PASS | razorline_riot: 3 snapshots, always 103 listeners on the race bus |
| R3 | PASS | cathedral_of_ash: 4 snapshots, always 103 listeners on the race bus |
| R3 | PASS | machine_reign: 3 snapshots, always 103 listeners on the race bus |
| R3 | PASS | frostfire_run: 5 snapshots, always 103 listeners on the race bus |
| R4 | PASS | the scene graph of 8 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | PASS | iron_chorus: 2 starts, scene {'collisionobjectc': 1093, 'factoryc': 127, 'goc': 2025, 'modelc': 270, 'particlefxc': 87}, instances [2025.0] |
| R5 | INFO | razorline_riot: one start only, nothing to compare |
| R5 | PASS | cathedral_of_ash: 2 starts, scene {'collisionobjectc': 1147, 'factoryc': 137, 'goc': 2121, 'modelc': 283, 'particlefxc': 95}, instances [2121.0] |
| R5 | INFO | machine_reign: one start only, nothing to compare |
| R5 | PASS | frostfire_run: 2 starts, scene {'collisionobjectc': 1160, 'factoryc': 137, 'goc': 2123, 'modelc': 292, 'particlefxc': 99}, instances [2123.0] |
| R6 | INFO | iron_chorus process PSS (menu): visit 1 -> 2 (cycle 1 -> 7): +55.0 % (378061 -> 586147) (first load included) |
| R6 | INFO | iron_chorus GPU memory (menu): visit 1 -> 2 (cycle 1 -> 7): +13.3 % (146284 -> 165776) (first load included) |
| R6 | INFO | iron_chorus process PSS (race start): visit 1 -> 2 (cycle 1 -> 7): +59.3 % (378942 -> 603494) (first load included) |
| R6 | INFO | iron_chorus engine memory counter (start): visit 1 -> 2 (cycle 1 -> 7): +55.9 % (401548.0 -> 626136.0) (first load included) |
| R6 | INFO | iron_chorus Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 7): -14.0 % (16066 -> 13816) (first load included) |
| R6 | INFO | cathedral_of_ash process PSS (menu): visit 1 -> 2: NOT MEASURED |
| R6 | INFO | cathedral_of_ash GPU memory (menu): visit 1 -> 2: NOT MEASURED |
| R6 | INFO | cathedral_of_ash process PSS (race start): visit 1 -> 2 (cycle 3 -> 8): +29.5 % (452653 -> 586139) (first load included) |
| R6 | INFO | cathedral_of_ash engine memory counter (start): visit 1 -> 2 (cycle 3 -> 8): +28.0 % (475480.0 -> 608704.0) (first load included) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 3 -> 8): +36.9 % (13758 -> 18838) (first load included) |
| R6 | INFO | frostfire_run process PSS (menu): visit 1 -> 2 (cycle 5 -> 6): -0.0 % (499222 -> 499034) (first load included) |
| R6 | INFO | frostfire_run GPU memory (menu): visit 1 -> 2 (cycle 5 -> 6): -0.9 % (146616 -> 145248) (first load included) |
| R6 | INFO | frostfire_run process PSS (race start): visit 1 -> 2 (cycle 5 -> 6): +0.0 % (499970 -> 500055) (first load included) |
| R6 | INFO | frostfire_run engine memory counter (start): visit 1 -> 2 (cycle 5 -> 6): -0.0 % (521900.0 -> 521644.0) (first load included) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 5 -> 6): +25.7 % (16626 -> 20897) (first load included) |
| R6 | INFO | no track was visited three times: the growth from visit to visit is shown but cannot be judged (plan `repeat` does) |
| R6 | INFO | PSS of the menu snapshots: 27.04 MiB per cycle over 7 cycles (new content included) |
| R7 | PASS | iron_chorus cycle 1 restart 1 racing +3: effects 17.0 (start 16.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | iron_chorus cycle 1 restart 2 racing +3: effects 18.0 (start 16.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | razorline_riot cycle 2 restart 1 racing +3: effects 20.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | razorline_riot cycle 2 restart 2 racing +3: effects 20.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | cathedral_of_ash cycle 3 restart 1 racing +3: effects 11.0 (start 11.0), objects 2121.0 (start 2121.0) |
| R7 | PASS | cathedral_of_ash cycle 3 restart 2 racing +3: effects 11.0 (start 11.0), objects 2121.0 (start 2121.0) |
| R7 | PASS | machine_reign cycle 4 restart 1 racing +3: effects 3.0 (start 3.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | machine_reign cycle 4 restart 2 racing +3: effects 3.0 (start 3.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | frostfire_run cycle 5 restart 1 racing +3: effects 6.0 (start 6.0), objects 2123.0 (start 2123.0) |
| R7 | PASS | frostfire_run cycle 5 restart 2 racing +3: effects 5.0 (start 6.0), objects 2123.0 (start 2123.0) |
| R7 | PASS | frostfire_run cycle 6 restart 1 racing +3: effects 6.0 (start 6.0), objects 2123.0 (start 2123.0) |
| R8 | PASS | iron_chorus cycle 1 paused 1: effects 12.0 while paused, 12.0 before |
| R8 | PASS | iron_chorus cycle 1 paused 2: effects 9.0 while paused, 10.0 before |
| R8 | PASS | razorline_riot cycle 2 paused 1: effects 0.0 while paused, 1.0 before |
| R8 | PASS | razorline_riot cycle 2 paused 2: effects 25.0 while paused, 26.0 before |
| R8 | PASS | cathedral_of_ash cycle 3 paused 1: effects 11.0 while paused, 9.0 before |
| R8 | PASS | cathedral_of_ash cycle 3 paused 2: effects 13.0 while paused, 13.0 before |
| R8 | PASS | machine_reign cycle 4 paused 1: effects 7.0 while paused, 6.0 before |
| R8 | PASS | machine_reign cycle 4 paused 2: effects 2.0 while paused, 2.0 before |
| R8 | PASS | frostfire_run cycle 5 paused 1: effects 17.0 while paused, 16.0 before |
| R8 | PASS | frostfire_run cycle 5 paused 2: effects 7.0 while paused, 8.0 before |
| R8 | PASS | frostfire_run cycle 6 paused 1: effects 14.0 while paused, 13.0 before |
| R8 | PASS | iron_chorus cycle 7 paused 1: effects 12.0 while paused, 24.0 before |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 26.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | PASS | 12 pauses with two census samples: the effect count never grows inside a pause (samples [[12, 12], [9, 9], [0, 0], [25, 25]]) |
