### soak-same-3b (Plan `same`, Fahrer `Standard`): **PASS**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 42 snapshots, 10 cycles, 497.3 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | cathedral_of_ash: 10 snapshots, always 103 listeners on the race bus |
| R4 | PASS | the scene graph of 11 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | PASS | cathedral_of_ash: 10 starts, scene {'collisionobjectc': 1147, 'factoryc': 137, 'goc': 2121, 'modelc': 283, 'particlefxc': 95}, instances [2121.0] |
| R6 | INFO | cathedral_of_ash process PSS (menu): visit 1 -> 2 (cycle 1 -> 2): +0.1 % (308510 -> 308683) (first load included) |
| R6 | INFO | cathedral_of_ash GPU memory (menu): visit 1 -> 2 (cycle 1 -> 2): +0.5 % (145612 -> 146404) (first load included) |
| R6 | INFO | cathedral_of_ash process PSS (race start): visit 1 -> 2 (cycle 1 -> 2): +8.9 % (284398 -> 309850) (first load included) |
| R6 | INFO | cathedral_of_ash engine memory counter (start): visit 1 -> 2 (cycle 1 -> 2): +7.8 % (318324.0 -> 343092.0) (first load included) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 2): +0.6 % (20665 -> 20799) (first load included) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 2 -> 3 (cycle 2 -> 3): +0.2 % (308683 -> 309313) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 2 -> 3 (cycle 2 -> 3): +0.0 % (146404 -> 146424) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 2 -> 3 (cycle 2 -> 3): -0.3 % (309850 -> 309050) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 2 -> 3 (cycle 2 -> 3): +0.0 % (343092.0 -> 343128.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 2 -> 3): -18.0 % (20799 -> 17058) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 3 -> 4 (cycle 3 -> 4): +0.2 % (309313 -> 309938) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 3 -> 4 (cycle 3 -> 4): -0.0 % (146424 -> 146380) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 3 -> 4 (cycle 3 -> 4): +0.3 % (309050 -> 309931) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 3 -> 4 (cycle 3 -> 4): +0.1 % (343128.0 -> 343592.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 3 -> 4 (cycle 3 -> 4): +19.9 % (17058 -> 20455) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 4 -> 5 (cycle 4 -> 5): -0.0 % (309938 -> 309914) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 4 -> 5 (cycle 4 -> 5): +0.0 % (146380 -> 146380) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 4 -> 5 (cycle 4 -> 5): +0.2 % (309931 -> 310486) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 4 -> 5 (cycle 4 -> 5): -0.0 % (343592.0 -> 343532.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 4 -> 5 (cycle 4 -> 5): -9.7 % (20455 -> 18466) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 5 -> 6 (cycle 5 -> 6): +0.1 % (309914 -> 310277) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 5 -> 6 (cycle 5 -> 6): +0.0 % (146380 -> 146380) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 5 -> 6 (cycle 5 -> 6): +0.1 % (310486 -> 310650) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 5 -> 6 (cycle 5 -> 6): +0.1 % (343532.0 -> 343860.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 5 -> 6 (cycle 5 -> 6): -10.4 % (18466 -> 16554) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 6 -> 7 (cycle 6 -> 7): +1.1 % (310277 -> 313769) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 6 -> 7 (cycle 6 -> 7): +0.0 % (146380 -> 146424) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 6 -> 7 (cycle 6 -> 7): -0.0 % (310650 -> 310547) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 6 -> 7 (cycle 6 -> 7): -0.1 % (343860.0 -> 343624.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 6 -> 7 (cycle 6 -> 7): -11.4 % (16554 -> 14674) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 7 -> 8 (cycle 7 -> 8): -0.0 % (313769 -> 313618) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 7 -> 8 (cycle 7 -> 8): -0.0 % (146424 -> 146408) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 7 -> 8 (cycle 7 -> 8): +1.1 % (310547 -> 313995) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 7 -> 8 (cycle 7 -> 8): +1.2 % (343624.0 -> 347860.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 7 -> 8 (cycle 7 -> 8): +3.5 % (14674 -> 15187) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 8 -> 9 (cycle 8 -> 9): +0.0 % (313618 -> 313666) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 8 -> 9 (cycle 8 -> 9): -0.0 % (146408 -> 146404) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 8 -> 9 (cycle 8 -> 9): +0.2 % (313995 -> 314542) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 8 -> 9 (cycle 8 -> 9): -0.0 % (347860.0 -> 347704.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 8 -> 9 (cycle 8 -> 9): -7.4 % (15187 -> 14062) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 9 -> 10 (cycle 9 -> 10): +0.2 % (313666 -> 314354) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 9 -> 10 (cycle 9 -> 10): -0.6 % (146404 -> 145588) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 9 -> 10 (cycle 9 -> 10): -0.0 % (314542 -> 314390) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 9 -> 10 (cycle 9 -> 10): +0.1 % (347704.0 -> 348080.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 9 -> 10 (cycle 9 -> 10): +43.0 % (14062 -> 20113) (garbage collected: see the trend in R10) |
| R10 | PASS | cathedral_of_ash: process PSS at the race start over 10 visits (visit 1 loads: 278 MiB): trend +0.70 MiB per visit from visit 2 on, +5.6 MiB over 8 visits = +1.8 % of the mean (278, 303, 302, 303, 303, 303, 303, 307, 307, 307) |
| R10 | PASS | cathedral_of_ash: Lua heap (lowest value of the cycle) over 10 visits (visit 1 loads: 20 MiB): trend -0.42 MiB per visit from visit 2 on, -3.4 MiB over 8 visits = -19.9 % of the mean (20, 20, 17, 20, 18, 16, 14, 15, 14, 20) |
| R6 | INFO | PSS of the menu snapshots: 0.72 MiB per cycle over 10 cycles (new content included) |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 15.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | INFO | no pause with two census samples in the engine log: NOT MEASURED |
