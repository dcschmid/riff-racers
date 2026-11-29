### soak-same (Plan `same`, Fahrer `Standard`): **WARN**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 42 snapshots, 10 cycles, 497.0 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | cathedral_of_ash: 10 snapshots, always 103 listeners on the race bus |
| R4 | PASS | the scene graph of 11 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | PASS | cathedral_of_ash: 10 starts, scene {'collisionobjectc': 1147, 'factoryc': 137, 'goc': 2121, 'modelc': 283, 'particlefxc': 95}, instances [2121.0] |
| R6 | INFO | cathedral_of_ash process PSS (menu): visit 1 -> 2 (cycle 1 -> 2): +0.4 % (316793 -> 318049) (first load included) |
| R6 | INFO | cathedral_of_ash GPU memory (menu): visit 1 -> 2 (cycle 1 -> 2): -0.0 % (146420 -> 146380) (first load included) |
| R6 | INFO | cathedral_of_ash process PSS (race start): visit 1 -> 2 (cycle 1 -> 2): +7.9 % (294760 -> 317937) (first load included) |
| R6 | INFO | cathedral_of_ash engine memory counter (start): visit 1 -> 2 (cycle 1 -> 2): +7.2 % (317040.0 -> 339900.0) (first load included) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 2): -21.2 % (16711 -> 13168) (first load included) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 2 -> 3 (cycle 2 -> 3): +0.4 % (318049 -> 319261) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 2 -> 3 (cycle 2 -> 3): +0.0 % (146380 -> 146384) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 2 -> 3 (cycle 2 -> 3): +0.3 % (317937 -> 318757) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 2 -> 3 (cycle 2 -> 3): +0.2 % (339900.0 -> 340572.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 2 -> 3): +26.9 % (13168 -> 16713) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 3 -> 4 (cycle 3 -> 4): +0.4 % (319261 -> 320460) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 3 -> 4 (cycle 3 -> 4): +0.0 % (146384 -> 146424) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 3 -> 4 (cycle 3 -> 4): +0.4 % (318757 -> 319944) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 3 -> 4 (cycle 3 -> 4): +0.5 % (340572.0 -> 342236.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 3 -> 4 (cycle 3 -> 4): -5.2 % (16713 -> 15843) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 4 -> 5 (cycle 4 -> 5): +0.1 % (320460 -> 320664) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 4 -> 5 (cycle 4 -> 5): -0.0 % (146424 -> 146380) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 4 -> 5 (cycle 4 -> 5): +0.3 % (319944 -> 320745) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 4 -> 5 (cycle 4 -> 5): +0.4 % (342236.0 -> 343768.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 4 -> 5 (cycle 4 -> 5): +1.8 % (15843 -> 16127) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 5 -> 6 (cycle 5 -> 6): -0.0 % (320664 -> 320560) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 5 -> 6 (cycle 5 -> 6): +0.0 % (146380 -> 146380) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 5 -> 6 (cycle 5 -> 6): +0.1 % (320745 -> 321200) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 5 -> 6 (cycle 5 -> 6): -0.1 % (343768.0 -> 343444.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 5 -> 6 (cycle 5 -> 6): +5.3 % (16127 -> 16980) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 6 -> 7 (cycle 6 -> 7): +0.0 % (320560 -> 320600) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 6 -> 7 (cycle 6 -> 7): +0.0 % (146380 -> 146380) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 6 -> 7 (cycle 6 -> 7): +0.0 % (321200 -> 321220) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 6 -> 7 (cycle 6 -> 7): -0.0 % (343444.0 -> 343284.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 6 -> 7 (cycle 6 -> 7): -15.2 % (16980 -> 14404) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 7 -> 8 (cycle 7 -> 8): +1.9 % (320600 -> 326840) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 7 -> 8 (cycle 7 -> 8): -0.5 % (146380 -> 145616) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 7 -> 8 (cycle 7 -> 8): -0.0 % (321220 -> 321172) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 7 -> 8 (cycle 7 -> 8): -0.1 % (343284.0 -> 342896.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 7 -> 8 (cycle 7 -> 8): +2.6 % (14404 -> 14783) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 8 -> 9 (cycle 8 -> 9): -0.0 % (326840 -> 326808) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 8 -> 9 (cycle 8 -> 9): +0.5 % (145616 -> 146404) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 8 -> 9 (cycle 8 -> 9): +1.8 % (321172 -> 327024) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 8 -> 9 (cycle 8 -> 9): +2.0 % (342896.0 -> 349704.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 8 -> 9 (cycle 8 -> 9): +45.6 % (14783 -> 21520) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 9 -> 10 (cycle 9 -> 10): +0.1 % (326808 -> 327168) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 9 -> 10 (cycle 9 -> 10): -0.0 % (146404 -> 146380) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 9 -> 10 (cycle 9 -> 10): +0.0 % (327024 -> 327160) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 9 -> 10 (cycle 9 -> 10): -0.1 % (349704.0 -> 349332.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 9 -> 10 (cycle 9 -> 10): -25.1 % (21520 -> 16109) (garbage collected: see the trend in R10) |
| R10 | PASS | cathedral_of_ash: process PSS at the race start over 10 visits (visit 1 loads: 288 MiB): trend +1.05 MiB per visit from visit 2 on, +8.4 MiB over 8 visits = +2.7 % of the mean (288, 310, 311, 312, 313, 314, 314, 314, 319, 319) |
| R10 | WARN | cathedral_of_ash: Lua heap (lowest value of the cycle) over 10 visits (visit 1 loads: 16 MiB): trend +0.36 MiB per visit from visit 2 on, +2.9 MiB over 8 visits = +18.4 % of the mean (16, 13, 16, 15, 16, 17, 14, 14, 21, 16) |
| R6 | INFO | PSS of the menu snapshots: 1.14 MiB per cycle over 10 cycles (new content included) |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 15.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | INFO | no pause with two census samples in the engine log: NOT MEASURED |
