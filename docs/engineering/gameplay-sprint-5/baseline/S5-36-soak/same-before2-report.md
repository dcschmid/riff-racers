### same-before2 (Plan `same`, Fahrer `Standard`): **FAIL**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 42 snapshots, 10 cycles, 498.7 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | cathedral_of_ash: 10 snapshots, always 108 listeners on the race bus |
| R4 | FAIL | a menu holds more than the first menu after a race: [(2, 'menu after cycle', 'goc', 14, 13), (4, 'menu after cycle', 'goc', 14, 13), (6, 'menu after cycle', 'goc', 14, 13), (7, 'menu after cycle', 'goc', 14, 13)] |
| R5 | PASS | cathedral_of_ash: 10 starts, scene {'collisionobjectc': 1147, 'factoryc': 137, 'goc': 2121, 'modelc': 283, 'particlefxc': 95}, instances [2121.0] |
| R6 | INFO | cathedral_of_ash process PSS (menu): visit 1 -> 2 (cycle 1 -> 2): +0.0 % (311949 -> 312001) (first load included) |
| R6 | INFO | cathedral_of_ash GPU memory (menu): visit 1 -> 2 (cycle 1 -> 2): -0.0 % (146404 -> 146380) (first load included) |
| R6 | INFO | cathedral_of_ash process PSS (race start): visit 1 -> 2 (cycle 1 -> 2): +8.1 % (289721 -> 313145) (first load included) |
| R6 | INFO | cathedral_of_ash engine memory counter (start): visit 1 -> 2 (cycle 1 -> 2): +7.1 % (322028.0 -> 345020.0) (first load included) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 2): +24.5 % (13416 -> 16697) (first load included) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 2 -> 3 (cycle 2 -> 3): +0.1 % (312001 -> 312181) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 2 -> 3 (cycle 2 -> 3): +0.0 % (146380 -> 146428) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 2 -> 3 (cycle 2 -> 3): -0.2 % (313145 -> 312673) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 2 -> 3 (cycle 2 -> 3): +0.2 % (345020.0 -> 345552.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 2 -> 3): +28.4 % (16697 -> 21431) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 3 -> 4 (cycle 3 -> 4): +0.0 % (312181 -> 312241) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 3 -> 4 (cycle 3 -> 4): -0.0 % (146428 -> 146380) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 3 -> 4 (cycle 3 -> 4): +0.1 % (312673 -> 312893) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 3 -> 4 (cycle 3 -> 4): -0.2 % (345552.0 -> 344948.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 3 -> 4 (cycle 3 -> 4): -34.6 % (21431 -> 14012) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 4 -> 5 (cycle 4 -> 5): +1.2 % (312241 -> 316129) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 4 -> 5 (cycle 4 -> 5): +0.0 % (146380 -> 146404) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 4 -> 5 (cycle 4 -> 5): -0.0 % (312893 -> 312773) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 4 -> 5 (cycle 4 -> 5): +0.2 % (344948.0 -> 345572.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 4 -> 5 (cycle 4 -> 5): +61.6 % (14012 -> 22639) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 5 -> 6 (cycle 5 -> 6): +0.1 % (316129 -> 316505) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 5 -> 6 (cycle 5 -> 6): -0.5 % (146404 -> 145612) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 5 -> 6 (cycle 5 -> 6): +1.3 % (312773 -> 316989) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 5 -> 6 (cycle 5 -> 6): +1.1 % (345572.0 -> 349320.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 5 -> 6 (cycle 5 -> 6): +0.1 % (22639 -> 22670) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 6 -> 7 (cycle 6 -> 7): +0.1 % (316505 -> 316849) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 6 -> 7 (cycle 6 -> 7): +0.5 % (145612 -> 146404) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 6 -> 7 (cycle 6 -> 7): +0.1 % (316989 -> 317253) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 6 -> 7 (cycle 6 -> 7): +0.2 % (349320.0 -> 350016.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 6 -> 7 (cycle 6 -> 7): -35.1 % (22670 -> 14715) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 7 -> 8 (cycle 7 -> 8): +0.1 % (316849 -> 317077) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 7 -> 8 (cycle 7 -> 8): +0.0 % (146404 -> 146424) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 7 -> 8 (cycle 7 -> 8): +0.2 % (317253 -> 317745) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 7 -> 8 (cycle 7 -> 8): -0.1 % (350016.0 -> 349640.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 7 -> 8 (cycle 7 -> 8): +52.9 % (14715 -> 22505) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 8 -> 9 (cycle 8 -> 9): +0.0 % (317077 -> 317133) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 8 -> 9 (cycle 8 -> 9): -0.6 % (146424 -> 145588) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 8 -> 9 (cycle 8 -> 9): +0.0 % (317745 -> 317833) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 8 -> 9 (cycle 8 -> 9): +0.1 % (349640.0 -> 350052.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 8 -> 9 (cycle 8 -> 9): -17.1 % (22505 -> 18654) (garbage collected: see the trend in R10) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 9 -> 10 (cycle 9 -> 10): +0.0 % (317133 -> 317149) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 9 -> 10 (cycle 9 -> 10): +0.6 % (145588 -> 146404) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 9 -> 10 (cycle 9 -> 10): -0.0 % (317833 -> 317821) |
| R6 | PASS | cathedral_of_ash engine memory counter (start): visit 9 -> 10 (cycle 9 -> 10): -0.0 % (350052.0 -> 350028.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 9 -> 10 (cycle 9 -> 10): -6.1 % (18654 -> 17510) (garbage collected: see the trend in R10) |
| R10 | PASS | cathedral_of_ash: process PSS at the race start over 10 visits (visit 1 loads: 283 MiB): trend +0.79 MiB per visit from visit 2 on, +6.3 MiB over 8 visits = +2.0 % of the mean (283, 306, 305, 306, 305, 310, 310, 310, 310, 310) |
| R10 | PASS | cathedral_of_ash: Lua heap (lowest value of the cycle) over 10 visits (visit 1 loads: 13 MiB): trend +0.06 MiB per visit from visit 2 on, +0.5 MiB over 8 visits = +2.8 % of the mean (13, 16, 21, 14, 22, 22, 14, 22, 18, 17) |
| R6 | INFO | PSS of the menu snapshots: 0.72 MiB per cycle over 10 cycles (new content included) |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 15.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | INFO | no pause with two census samples in the engine log: NOT MEASURED |
