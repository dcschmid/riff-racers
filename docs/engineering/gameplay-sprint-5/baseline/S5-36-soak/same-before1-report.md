### same-before1 (Plan `same`, Fahrer `Standard`): **FAIL**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 42 snapshots, 10 cycles, 499.1 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | cathedral_of_ash: 10 snapshots, always 108 listeners on the race bus |
| R4 | FAIL | a menu holds more than the first menu after a race: [(4, 'menu after cycle', 'goc', 14, 13), (5, 'menu after cycle', 'goc', 14, 13), (8, 'menu after cycle', 'goc', 14, 13)] |
| R5 | PASS | cathedral_of_ash: 10 starts, scene {'collisionobjectc': 1147, 'factoryc': 137, 'goc': 2121, 'modelc': 283, 'particlefxc': 95}, instances [2121.0] |
| R6 | INFO | cathedral_of_ash process PSS (menu): visit 1 -> 2 (cycle 1 -> 2): +0.3 % (311363 -> 312334) (first load included) |
| R6 | INFO | cathedral_of_ash GPU memory (menu): visit 1 -> 2 (cycle 1 -> 2): +0.0 % (146404 -> 146404) (first load included) |
| R6 | INFO | cathedral_of_ash process PSS (race start): visit 1 -> 2 (cycle 1 -> 2): +8.4 % (288143 -> 312235) (first load included) |
| R6 | INFO | cathedral_of_ash engine memory counter (start): visit 1 -> 2 (cycle 1 -> 2): +7.4 % (321440.0 -> 345168.0) (first load included) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 2): +33.1 % (14417 -> 19188) (first load included) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 2 -> 3 (cycle 2 -> 3): +0.9 % (312334 -> 315003) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 2 -> 3 (cycle 2 -> 3): +0.0 % (146404 -> 146404) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 2 -> 3 (cycle 2 -> 3): +0.1 % (312235 -> 312590) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 2 -> 3 (cycle 2 -> 3): +0.1 % (345168.0 -> 345496.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 2 -> 3): -0.3 % (19188 -> 19130) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 3 -> 4 (cycle 3 -> 4): -0.0 % (315003 -> 314983) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 3 -> 4 (cycle 3 -> 4): -0.0 % (146404 -> 146380) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 3 -> 4 (cycle 3 -> 4): +1.0 % (312590 -> 315663) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 3 -> 4 (cycle 3 -> 4): +0.7 % (345496.0 -> 347912.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 3 -> 4 (cycle 3 -> 4): -30.2 % (19130 -> 13344) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 4 -> 5 (cycle 4 -> 5): +0.4 % (314983 -> 316163) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 4 -> 5 (cycle 4 -> 5): +0.0 % (146380 -> 146380) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 4 -> 5 (cycle 4 -> 5): -0.2 % (315663 -> 315183) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 4 -> 5 (cycle 4 -> 5): +0.2 % (347912.0 -> 348500.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 4 -> 5 (cycle 4 -> 5): +7.0 % (13344 -> 14280) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 5 -> 6 (cycle 5 -> 6): +0.1 % (316163 -> 316471) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 5 -> 6 (cycle 5 -> 6): +0.0 % (146380 -> 146404) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 5 -> 6 (cycle 5 -> 6): +0.3 % (315183 -> 316171) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 5 -> 6 (cycle 5 -> 6): +0.2 % (348500.0 -> 349140.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 5 -> 6 (cycle 5 -> 6): +62.7 % (14280 -> 23237) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 6 -> 7 (cycle 6 -> 7): +0.5 % (316471 -> 317978) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 6 -> 7 (cycle 6 -> 7): +0.0 % (146404 -> 146408) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 6 -> 7 (cycle 6 -> 7): +0.0 % (316171 -> 316179) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 6 -> 7 (cycle 6 -> 7): +0.1 % (349140.0 -> 349496.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 6 -> 7 (cycle 6 -> 7): -23.4 % (23237 -> 17807) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 7 -> 8 (cycle 7 -> 8): +0.1 % (317978 -> 318226) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 7 -> 8 (cycle 7 -> 8): -0.6 % (146408 -> 145588) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 7 -> 8 (cycle 7 -> 8): +0.6 % (316179 -> 317998) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 7 -> 8 (cycle 7 -> 8): +0.6 % (349496.0 -> 351576.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 7 -> 8 (cycle 7 -> 8): +5.9 % (17807 -> 18858) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 8 -> 9 (cycle 8 -> 9): +0.0 % (318226 -> 318259) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 8 -> 9 (cycle 8 -> 9): +0.6 % (145588 -> 146404) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 8 -> 9 (cycle 8 -> 9): +0.1 % (317998 -> 318278) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 8 -> 9 (cycle 8 -> 9): +0.0 % (351576.0 -> 351592.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 8 -> 9 (cycle 8 -> 9): +10.4 % (18858 -> 20821) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 9 -> 10 (cycle 9 -> 10): +0.5 % (318259 -> 319705) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 9 -> 10 (cycle 9 -> 10): -0.5 % (146404 -> 145612) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 9 -> 10 (cycle 9 -> 10): +0.2 % (318278 -> 319043) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 9 -> 10 (cycle 9 -> 10): -0.0 % (351592.0 -> 351496.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 9 -> 10 (cycle 9 -> 10): -24.8 % (20821 -> 15667) (garbage collected: see the trend in R10) |
| R10 | PASS | cathedral_of_ash: process PSS at the race start over 10 visits (visit 1 loads: 281 MiB): trend +0.81 MiB per visit from visit 2 on, +6.5 MiB over 8 visits = +2.1 % of the mean (281, 305, 305, 308, 308, 309, 309, 311, 311, 312) |
| R10 | PASS | cathedral_of_ash: Lua heap (lowest value of the cycle) over 10 visits (visit 1 loads: 14 MiB): trend +0.09 MiB per visit from visit 2 on, +0.7 MiB over 8 visits = +4.1 % of the mean (14, 19, 19, 13, 14, 23, 17, 18, 20, 15) |
| R6 | INFO | PSS of the menu snapshots: 0.84 MiB per cycle over 10 cycles (new content included) |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 15.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | INFO | no pause with two census samples in the engine log: NOT MEASURED |
