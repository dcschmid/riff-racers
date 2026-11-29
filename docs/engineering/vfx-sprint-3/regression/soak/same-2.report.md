### soak-same-2 (Plan `same`, Fahrer `Standard`): **PASS**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 42 snapshots, 10 cycles, 497.2 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | cathedral_of_ash: 10 snapshots, always 103 listeners on the race bus |
| R4 | PASS | the scene graph of 11 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | PASS | cathedral_of_ash: 10 starts, scene {'collisionobjectc': 1147, 'factoryc': 137, 'goc': 2121, 'modelc': 283, 'particlefxc': 95}, instances [2121.0] |
| R6 | INFO | cathedral_of_ash process PSS (menu): visit 1 -> 2 (cycle 1 -> 2): +4.7 % (304047 -> 318312) (first load included) |
| R6 | INFO | cathedral_of_ash GPU memory (menu): visit 1 -> 2 (cycle 1 -> 2): -0.5 % (146380 -> 145632) (first load included) |
| R6 | INFO | cathedral_of_ash process PSS (race start): visit 1 -> 2 (cycle 1 -> 2): +6.6 % (294186 -> 313727) (first load included) |
| R6 | INFO | cathedral_of_ash engine memory counter (start): visit 1 -> 2 (cycle 1 -> 2): +5.9 % (316988.0 -> 335796.0) (first load included) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 2): -30.7 % (22918 -> 15887) (first load included) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 2 -> 3 (cycle 2 -> 3): +0.0 % (318312 -> 318317) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 2 -> 3 (cycle 2 -> 3): +0.5 % (145632 -> 146404) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 2 -> 3 (cycle 2 -> 3): +1.8 % (313727 -> 319220) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 2 -> 3 (cycle 2 -> 3): +1.7 % (335796.0 -> 341372.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 2 -> 3): +48.5 % (15887 -> 23600) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 3 -> 4 (cycle 3 -> 4): +0.5 % (318317 -> 319932) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 3 -> 4 (cycle 3 -> 4): -0.0 % (146404 -> 146380) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 3 -> 4 (cycle 3 -> 4): +0.0 % (319220 -> 319372) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 3 -> 4 (cycle 3 -> 4): +0.1 % (341372.0 -> 341692.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 3 -> 4 (cycle 3 -> 4): -24.6 % (23600 -> 17788) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 4 -> 5 (cycle 4 -> 5): +0.0 % (319932 -> 319980) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 4 -> 5 (cycle 4 -> 5): -0.5 % (146380 -> 145632) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 4 -> 5 (cycle 4 -> 5): +0.3 % (319372 -> 320332) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 4 -> 5 (cycle 4 -> 5): +0.4 % (341692.0 -> 343132.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 4 -> 5 (cycle 4 -> 5): +14.3 % (17788 -> 20331) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 5 -> 6 (cycle 5 -> 6): +0.3 % (319980 -> 320860) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 5 -> 6 (cycle 5 -> 6): +0.5 % (145632 -> 146380) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 5 -> 6 (cycle 5 -> 6): +0.1 % (320332 -> 320596) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 5 -> 6 (cycle 5 -> 6): +0.0 % (343132.0 -> 343236.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 5 -> 6 (cycle 5 -> 6): -34.3 % (20331 -> 13361) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 6 -> 7 (cycle 6 -> 7): -0.1 % (320860 -> 320536) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 6 -> 7 (cycle 6 -> 7): +0.0 % (146380 -> 146424) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 6 -> 7 (cycle 6 -> 7): +0.2 % (320596 -> 321344) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 6 -> 7 (cycle 6 -> 7): +0.2 % (343236.0 -> 343920.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 6 -> 7 (cycle 6 -> 7): +52.4 % (13361 -> 20361) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 7 -> 8 (cycle 7 -> 8): +0.1 % (320536 -> 320731) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 7 -> 8 (cycle 7 -> 8): -0.0 % (146424 -> 146380) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 7 -> 8 (cycle 7 -> 8): -0.0 % (321344 -> 321255) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 7 -> 8 (cycle 7 -> 8): +0.0 % (343920.0 -> 343984.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 7 -> 8 (cycle 7 -> 8): -10.1 % (20361 -> 18310) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 8 -> 9 (cycle 8 -> 9): +0.0 % (320731 -> 320790) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 8 -> 9 (cycle 8 -> 9): -0.5 % (146380 -> 145612) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 8 -> 9 (cycle 8 -> 9): +0.1 % (321255 -> 321455) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 8 -> 9 (cycle 8 -> 9): -0.1 % (343984.0 -> 343664.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 8 -> 9 (cycle 8 -> 9): -13.5 % (18310 -> 15838) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 9 -> 10 (cycle 9 -> 10): +0.2 % (320790 -> 321407) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 9 -> 10 (cycle 9 -> 10): -0.0 % (145612 -> 145588) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 9 -> 10 (cycle 9 -> 10): +0.1 % (321455 -> 321701) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 9 -> 10 (cycle 9 -> 10): +0.0 % (343664.0 -> 343804.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 9 -> 10 (cycle 9 -> 10): +26.9 % (15838 -> 20093) (garbage collected: see the trend in R10) |
| R10 | PASS | cathedral_of_ash: process PSS at the race start over 10 visits (visit 1 loads: 287 MiB): trend +0.71 MiB per visit from visit 2 on, +5.6 MiB over 8 visits = +1.8 % of the mean (287, 306, 312, 312, 313, 313, 314, 314, 314, 314) |
| R10 | PASS | cathedral_of_ash: Lua heap (lowest value of the cycle) over 10 visits (visit 1 loads: 22 MiB): trend -0.09 MiB per visit from visit 2 on, -0.7 MiB over 8 visits = -3.9 % of the mean (22, 16, 23, 17, 20, 13, 20, 18, 15, 20) |
| R6 | INFO | PSS of the menu snapshots: 1.11 MiB per cycle over 10 cycles (new content included) |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 15.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | INFO | no pause with two census samples in the engine log: NOT MEASURED |
