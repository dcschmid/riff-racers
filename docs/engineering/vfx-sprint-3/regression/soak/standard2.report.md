### soak-standard2 (Plan `standard`, Fahrer `Standard`): **PASS**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 87 snapshots, 10 cycles, 1959.9 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | iron_chorus: 5 snapshots, always 103 listeners on the race bus |
| R3 | PASS | razorline_riot: 5 snapshots, always 103 listeners on the race bus |
| R3 | PASS | cathedral_of_ash: 4 snapshots, always 103 listeners on the race bus |
| R3 | PASS | machine_reign: 5 snapshots, always 103 listeners on the race bus |
| R3 | PASS | frostfire_run: 5 snapshots, always 103 listeners on the race bus |
| R4 | PASS | the scene graph of 13 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | PASS | iron_chorus: 2 starts, scene {'collisionobjectc': 1093, 'factoryc': 127, 'goc': 2025, 'modelc': 270, 'particlefxc': 87}, instances [2025.0] |
| R5 | PASS | razorline_riot: 2 starts, scene {'collisionobjectc': 1113, 'factoryc': 135, 'goc': 2092, 'modelc': 290, 'particlefxc': 104}, instances [2092.0] |
| R5 | PASS | cathedral_of_ash: 2 starts, scene {'collisionobjectc': 1147, 'factoryc': 137, 'goc': 2121, 'modelc': 283, 'particlefxc': 95}, instances [2121.0] |
| R5 | PASS | machine_reign: 2 starts, scene {'collisionobjectc': 925, 'factoryc': 140, 'goc': 1823, 'modelc': 278, 'particlefxc': 34}, instances [1823.0] |
| R5 | PASS | frostfire_run: 2 starts, scene {'collisionobjectc': 1160, 'factoryc': 137, 'goc': 2123, 'modelc': 292, 'particlefxc': 99}, instances [2123.0] |
| R6 | INFO | iron_chorus process PSS (menu): visit 1 -> 2 (cycle 1 -> 7): +65.2 % (340502 -> 562632) (first load included) |
| R6 | INFO | iron_chorus GPU memory (menu): visit 1 -> 2 (cycle 1 -> 7): +13.3 % (146380 -> 165872) (first load included) |
| R6 | INFO | iron_chorus process PSS (race start): visit 1 -> 2 (cycle 1 -> 7): +59.3 % (371651 -> 591859) (first load included) |
| R6 | INFO | iron_chorus engine memory counter (start): visit 1 -> 2 (cycle 1 -> 7): +56.1 % (398464.0 -> 621812.0) (first load included) |
| R6 | INFO | iron_chorus Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 7): -4.0 % (15539 -> 14919) (first load included) |
| R6 | INFO | razorline_riot process PSS (menu): visit 1 -> 2 (cycle 2 -> 9): +23.4 % (461003 -> 568845) (first load included) |
| R6 | INFO | razorline_riot GPU memory (menu): visit 1 -> 2 (cycle 2 -> 9): +12.7 % (146424 -> 165020) (first load included) |
| R6 | INFO | razorline_riot process PSS (race start): visit 1 -> 2 (cycle 2 -> 9): +23.1 % (544926 -> 671018) (first load included) |
| R6 | INFO | razorline_riot engine memory counter (start): visit 1 -> 2 (cycle 2 -> 9): +22.4 % (572536.0 -> 700620.0) (first load included) |
| R6 | INFO | razorline_riot Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 2 -> 9): +29.4 % (12711 -> 16449) (first load included) |
| R6 | INFO | cathedral_of_ash process PSS (menu): visit 1 -> 2 (cycle 3 -> 8): +18.7 % (476661 -> 565619) (first load included) |
| R6 | INFO | cathedral_of_ash GPU memory (menu): visit 1 -> 2 (cycle 3 -> 8): +13.9 % (145940 -> 166172) (first load included) |
| R6 | INFO | cathedral_of_ash process PSS (race start): visit 1 -> 2 (cycle 3 -> 8): +18.3 % (475643 -> 562540) (first load included) |
| R6 | INFO | cathedral_of_ash engine memory counter (start): visit 1 -> 2 (cycle 3 -> 8): +17.4 % (503928.0 -> 591792.0) (first load included) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 3 -> 8): +55.8 % (14710 -> 22925) (first load included) |
| R6 | INFO | machine_reign process PSS (menu): visit 1 -> 2 (cycle 4 -> 10): +14.8 % (493689 -> 566867) (first load included) |
| R6 | INFO | machine_reign GPU memory (menu): visit 1 -> 2 (cycle 4 -> 10): +12.9 % (145936 -> 164692) (first load included) |
| R6 | INFO | machine_reign process PSS (race start): visit 1 -> 2 (cycle 4 -> 10): +14.7 % (494305 -> 566885) (first load included) |
| R6 | INFO | machine_reign engine memory counter (start): visit 1 -> 2 (cycle 4 -> 10): +13.9 % (523480.0 -> 596348.0) (first load included) |
| R6 | INFO | machine_reign Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 4 -> 10): -14.2 % (15644 -> 13428) (first load included) |
| R6 | INFO | frostfire_run process PSS (menu): visit 1 -> 2 (cycle 5 -> 6): -0.0 % (515416 -> 515344) (first load included) |
| R6 | INFO | frostfire_run GPU memory (menu): visit 1 -> 2 (cycle 5 -> 6): -0.9 % (146732 -> 145400) (first load included) |
| R6 | INFO | frostfire_run process PSS (race start): visit 1 -> 2 (cycle 5 -> 6): +0.7 % (512281 -> 515945) (first load included) |
| R6 | INFO | frostfire_run engine memory counter (start): visit 1 -> 2 (cycle 5 -> 6): +0.5 % (542396.0 -> 545132.0) (first load included) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 5 -> 6): +15.6 % (17316 -> 20021) (first load included) |
| R6 | INFO | no track was visited three times: the growth from visit to visit is shown but cannot be judged (plan `repeat` does) |
| R6 | INFO | PSS of the menu snapshots: 20.38 MiB per cycle over 10 cycles (new content included) |
| R7 | PASS | iron_chorus cycle 1 restart 1 racing +3: effects 19.0 (start 16.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | iron_chorus cycle 1 restart 2 racing +3: effects 17.0 (start 16.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | razorline_riot cycle 2 restart 1 racing +3: effects 21.0 (start 21.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | razorline_riot cycle 2 restart 2 racing +3: effects 20.0 (start 21.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | razorline_riot cycle 9 restart 1 racing +3: effects 21.0 (start 21.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | cathedral_of_ash cycle 3 restart 1 racing +3: effects 10.0 (start 10.0), objects 2121.0 (start 2121.0) |
| R7 | PASS | cathedral_of_ash cycle 3 restart 2 racing +3: effects 10.0 (start 10.0), objects 2121.0 (start 2121.0) |
| R7 | PASS | machine_reign cycle 4 restart 1 racing +3: effects 3.0 (start 3.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | machine_reign cycle 4 restart 2 racing +3: effects 3.0 (start 3.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | machine_reign cycle 10 restart 1 racing +3: effects 4.0 (start 3.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | frostfire_run cycle 5 restart 1 racing +3: effects 6.0 (start 6.0), objects 2123.0 (start 2123.0) |
| R7 | PASS | frostfire_run cycle 5 restart 2 racing +3: effects 5.0 (start 6.0), objects 2123.0 (start 2123.0) |
| R7 | PASS | frostfire_run cycle 6 restart 1 racing +3: effects 5.0 (start 6.0), objects 2123.0 (start 2123.0) |
| R8 | PASS | iron_chorus cycle 1 paused 1: effects 12.0 while paused, 12.0 before |
| R8 | PASS | iron_chorus cycle 1 paused 2: effects 14.0 while paused, 14.0 before |
| R8 | PASS | razorline_riot cycle 2 paused 1: effects 1.0 while paused, 2.0 before |
| R8 | PASS | razorline_riot cycle 2 paused 2: effects 25.0 while paused, 23.0 before |
| R8 | PASS | cathedral_of_ash cycle 3 paused 1: effects 9.0 while paused, 8.0 before |
| R8 | PASS | cathedral_of_ash cycle 3 paused 2: effects 12.0 while paused, 10.0 before |
| R8 | PASS | machine_reign cycle 4 paused 1: effects 7.0 while paused, 5.0 before |
| R8 | PASS | machine_reign cycle 4 paused 2: effects 2.0 while paused, 2.0 before |
| R8 | PASS | frostfire_run cycle 5 paused 1: effects 16.0 while paused, 15.0 before |
| R8 | PASS | frostfire_run cycle 5 paused 2: effects 12.0 while paused, 12.0 before |
| R8 | PASS | frostfire_run cycle 6 paused 1: effects 5.0 while paused, 2.0 before |
| R8 | PASS | iron_chorus cycle 7 paused 1: effects 12.0 while paused, 23.0 before |
| R8 | PASS | razorline_riot cycle 9 paused 1: effects 2.0 while paused, 3.0 before |
| R8 | PASS | machine_reign cycle 10 paused 1: effects 11.0 while paused, 8.0 before |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 26.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | PASS | 14 pauses with two census samples: the effect count never grows inside a pause (samples [[12, 12], [14, 14], [1, 1], [25, 25]]) |
