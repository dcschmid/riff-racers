### repeat (Plan `repeat`, Fahrer `Standard`): **FAIL**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 107 snapshots, 15 cycles, 1650.9 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | iron_chorus: 6 snapshots, always 108 listeners on the race bus |
| R3 | PASS | razorline_riot: 6 snapshots, always 108 listeners on the race bus |
| R3 | PASS | cathedral_of_ash: 6 snapshots, always 108 listeners on the race bus |
| R3 | PASS | machine_reign: 6 snapshots, always 108 listeners on the race bus |
| R3 | PASS | frostfire_run: 6 snapshots, always 108 listeners on the race bus |
| R4 | FAIL | a menu holds more than the first menu after a race: [(2, 'menu after cycle', 'goc', 14, 13), (4, 'menu after cycle', 'goc', 14, 13), (5, 'menu after cycle', 'goc', 14, 13), (7, 'menu after cycle', 'goc', 14, 13)] |
| R5 | PASS | iron_chorus: 3 starts, scene {'collisionobjectc': 1093, 'factoryc': 127, 'goc': 2025, 'modelc': 270, 'particlefxc': 87}, instances [2025.0] |
| R5 | PASS | razorline_riot: 3 starts, scene {'collisionobjectc': 1113, 'factoryc': 135, 'goc': 2092, 'modelc': 290, 'particlefxc': 104}, instances [2092.0] |
| R5 | PASS | cathedral_of_ash: 3 starts, scene {'collisionobjectc': 1147, 'factoryc': 137, 'goc': 2121, 'modelc': 283, 'particlefxc': 95}, instances [2121.0] |
| R5 | PASS | machine_reign: 3 starts, scene {'collisionobjectc': 925, 'factoryc': 140, 'goc': 1823, 'modelc': 278, 'particlefxc': 34}, instances [1823.0] |
| R5 | PASS | frostfire_run: 3 starts, scene {'collisionobjectc': 1160, 'factoryc': 137, 'goc': 2123, 'modelc': 292, 'particlefxc': 99}, instances [2123.0] |
| R6 | INFO | iron_chorus process PSS (menu): visit 1 -> 2 (cycle 1 -> 6): +61.3 % (352492 -> 568585) (first load included) |
| R6 | INFO | iron_chorus GPU memory (menu): visit 1 -> 2 (cycle 1 -> 6): -3.2 % (146292 -> 141576) (first load included) |
| R6 | INFO | iron_chorus process PSS (race start): visit 1 -> 2 (cycle 1 -> 6): +53.4 % (370715 -> 568530) (first load included) |
| R6 | INFO | iron_chorus engine memory counter (start): visit 1 -> 2 (cycle 1 -> 6): +49.4 % (402864.0 -> 601692.0) (first load included) |
| R6 | INFO | iron_chorus Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 6): +12.2 % (14127 -> 15854) (first load included) |
| R6 | PASS | iron_chorus process PSS (menu): visit 2 -> 3 (cycle 6 -> 11): +4.8 % (568585 -> 596156) |
| R6 | PASS | iron_chorus GPU memory (menu): visit 2 -> 3 (cycle 6 -> 11): +0.0 % (141576 -> 141576) |
| R6 | PASS | iron_chorus process PSS (race start): visit 2 -> 3 (cycle 6 -> 11): +4.8 % (568530 -> 595879) |
| R6 | PASS | iron_chorus engine memory counter (start): visit 2 -> 3 (cycle 6 -> 11): +4.4 % (601692.0 -> 628448.0) |
| R6 | INFO | iron_chorus Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 6 -> 11): +31.2 % (15854 -> 20800) (garbage collected: see the trend in R10) |
| R6 | INFO | razorline_riot process PSS (menu): visit 1 -> 2 (cycle 2 -> 7): +20.0 % (496829 -> 596225) (first load included) |
| R6 | INFO | razorline_riot GPU memory (menu): visit 1 -> 2 (cycle 2 -> 7): -3.3 % (146336 -> 141476) (first load included) |
| R6 | INFO | razorline_riot process PSS (race start): visit 1 -> 2 (cycle 2 -> 7): +8.4 % (580867 -> 629865) (first load included) |
| R6 | INFO | razorline_riot engine memory counter (start): visit 1 -> 2 (cycle 2 -> 7): +7.8 % (614456.0 -> 662132.0) (first load included) |
| R6 | INFO | razorline_riot Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 2 -> 7): +11.7 % (14132 -> 15785) (first load included) |
| R6 | PASS | razorline_riot process PSS (menu): visit 2 -> 3 (cycle 7 -> 12): -3.5 % (596225 -> 575340) |
| R6 | PASS | razorline_riot GPU memory (menu): visit 2 -> 3 (cycle 7 -> 12): -0.0 % (141476 -> 141460) |
| R6 | WARN | razorline_riot process PSS (race start): visit 2 -> 3 (cycle 7 -> 12): +7.4 % (629865 -> 676688) |
| R6 | WARN | razorline_riot engine memory counter (start): visit 2 -> 3 (cycle 7 -> 12): +7.1 % (662132.0 -> 708856.0) |
| R6 | INFO | razorline_riot Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 7 -> 12): +9.0 % (15785 -> 17205) (garbage collected: see the trend in R10) |
| R6 | INFO | cathedral_of_ash process PSS (menu): visit 1 -> 2 (cycle 3 -> 8): +14.0 % (522983 -> 596077) (first load included) |
| R6 | INFO | cathedral_of_ash GPU memory (menu): visit 1 -> 2 (cycle 3 -> 8): -0.0 % (140972 -> 140924) (first load included) |
| R6 | INFO | cathedral_of_ash process PSS (race start): visit 1 -> 2 (cycle 3 -> 8): +16.8 % (510805 -> 596758) (first load included) |
| R6 | INFO | cathedral_of_ash engine memory counter (start): visit 1 -> 2 (cycle 3 -> 8): +15.4 % (544932.0 -> 628748.0) (first load included) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 3 -> 8): -0.5 % (16744 -> 16663) (first load included) |
| R6 | PASS | cathedral_of_ash process PSS (menu): visit 2 -> 3 (cycle 8 -> 13): -3.4 % (596077 -> 575660) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 2 -> 3 (cycle 8 -> 13): +0.6 % (140924 -> 141732) |
| R6 | PASS | cathedral_of_ash process PSS (race start): visit 2 -> 3 (cycle 8 -> 13): -3.6 % (596758 -> 575532) |
| R6 | INFO | cathedral_of_ash engine memory counter (start): visit 2 -> 3: NOT MEASURED |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 8 -> 13): +1.3 % (16663 -> 16885) (garbage collected: see the trend in R10) |
| R6 | INFO | machine_reign process PSS (menu): visit 1 -> 2 (cycle 4 -> 9): +10.5 % (538556 -> 595243) (first load included) |
| R6 | INFO | machine_reign GPU memory (menu): visit 1 -> 2 (cycle 4 -> 9): -0.0 % (140968 -> 140944) (first load included) |
| R6 | INFO | machine_reign process PSS (race start): visit 1 -> 2 (cycle 4 -> 9): +10.7 % (539038 -> 596586) (first load included) |
| R6 | INFO | machine_reign engine memory counter (start): visit 1 -> 2 (cycle 4 -> 9): +9.8 % (572732.0 -> 629020.0) (first load included) |
| R6 | INFO | machine_reign Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 4 -> 9): -10.3 % (15511 -> 13914) (first load included) |
| R6 | PASS | machine_reign process PSS (menu): visit 2 -> 3 (cycle 9 -> 14): -3.3 % (595243 -> 575588) |
| R6 | PASS | machine_reign GPU memory (menu): visit 2 -> 3 (cycle 9 -> 14): +0.6 % (140944 -> 141732) |
| R6 | PASS | machine_reign process PSS (race start): visit 2 -> 3 (cycle 9 -> 14): -3.5 % (596586 -> 575876) |
| R6 | PASS | machine_reign engine memory counter (start): visit 2 -> 3 (cycle 9 -> 14): -3.3 % (629020.0 -> 608388.0) |
| R6 | INFO | machine_reign Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 9 -> 14): +14.7 % (13914 -> 15964) (garbage collected: see the trend in R10) |
| R6 | INFO | frostfire_run process PSS (menu): visit 1 -> 2 (cycle 5 -> 10): +6.7 % (557593 -> 595118) (first load included) |
| R6 | INFO | frostfire_run GPU memory (menu): visit 1 -> 2 (cycle 5 -> 10): -0.6 % (141748 -> 140964) (first load included) |
| R6 | INFO | frostfire_run process PSS (race start): visit 1 -> 2 (cycle 5 -> 10): +6.9 % (558624 -> 596899) (first load included) |
| R6 | INFO | frostfire_run engine memory counter (start): visit 1 -> 2 (cycle 5 -> 10): +6.5 % (590648.0 -> 629272.0) (first load included) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 5 -> 10): +19.8 % (16542 -> 19819) (first load included) |
| R6 | PASS | frostfire_run process PSS (menu): visit 2 -> 3 (cycle 10 -> 15): -3.3 % (595118 -> 575626) |
| R6 | PASS | frostfire_run GPU memory (menu): visit 2 -> 3 (cycle 10 -> 15): +0.5 % (140964 -> 141696) |
| R6 | PASS | frostfire_run process PSS (race start): visit 2 -> 3 (cycle 10 -> 15): -3.5 % (596899 -> 575920) |
| R6 | PASS | frostfire_run engine memory counter (start): visit 2 -> 3 (cycle 10 -> 15): -3.4 % (629272.0 -> 607752.0) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 10 -> 15): -16.6 % (19819 -> 16521) (garbage collected: see the trend in R10) |
| R6 | INFO | PSS of the menu snapshots: 9.11 MiB per cycle over 15 cycles (new content included) |
| R7 | PASS | iron_chorus cycle 1 restart 1 racing +3: effects 18.0 (start 15.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | iron_chorus cycle 6 restart 1 racing +3: effects 9.0 (start 15.0), objects 2025.0 (start 2025.0) |
| R7 | FAIL | iron_chorus cycle 11 restart 1 racing +3: effects 8.0 (start 15.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | razorline_riot cycle 2 restart 1 racing +3: effects 20.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | razorline_riot cycle 7 restart 1 racing +3: effects 16.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | razorline_riot cycle 12 restart 1 racing +3: effects 15.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | cathedral_of_ash cycle 3 restart 1 racing +3: effects 5.0 (start 9.0), objects 2121.0 (start 2121.0) |
| R7 | PASS | cathedral_of_ash cycle 8 restart 1 racing +3: effects 4.0 (start 9.0), objects 2121.0 (start 2121.0) |
| R7 | PASS | cathedral_of_ash cycle 13 restart 1 racing +3: effects 4.0 (start 9.0), objects 2121.0 (start 2121.0) |
| R7 | PASS | machine_reign cycle 4 restart 1 racing +3: effects 1.0 (start 1.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | machine_reign cycle 9 restart 1 racing +3: effects 1.0 (start 1.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | machine_reign cycle 14 restart 1 racing +3: effects 1.0 (start 1.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | frostfire_run cycle 5 restart 1 racing +3: effects 4.0 (start 3.0), objects 2123.0 (start 2123.0) |
| R7 | PASS | frostfire_run cycle 10 restart 1 racing +3: effects 3.0 (start 3.0), objects 2123.0 (start 2123.0) |
| R7 | PASS | frostfire_run cycle 15 restart 1 racing +3: effects 3.0 (start 3.0), objects 2123.0 (start 2123.0) |
| R8 | PASS | iron_chorus cycle 1 paused 1: effects 0.0 while paused, 0.0 before |
| R8 | PASS | razorline_riot cycle 2 paused 1: effects 2.0 while paused, 2.0 before |
| R8 | PASS | cathedral_of_ash cycle 3 paused 1: effects 6.0 while paused, 6.0 before |
| R8 | PASS | machine_reign cycle 4 paused 1: effects 1.0 while paused, 1.0 before |
| R8 | PASS | frostfire_run cycle 5 paused 1: effects 3.0 while paused, 3.0 before |
| R8 | PASS | iron_chorus cycle 6 paused 1: effects 0.0 while paused, 0.0 before |
| R8 | PASS | razorline_riot cycle 7 paused 1: effects 0.0 while paused, 1.0 before |
| R8 | PASS | cathedral_of_ash cycle 8 paused 1: effects 8.0 while paused, 9.0 before |
| R8 | PASS | machine_reign cycle 9 paused 1: effects 2.0 while paused, 2.0 before |
| R8 | PASS | frostfire_run cycle 10 paused 1: effects 3.0 while paused, 3.0 before |
| R8 | PASS | iron_chorus cycle 11 paused 1: effects 0.0 while paused, 0.0 before |
| R8 | PASS | razorline_riot cycle 12 paused 1: effects 0.0 while paused, 0.0 before |
| R8 | PASS | cathedral_of_ash cycle 13 paused 1: effects 3.0 while paused, 2.0 before |
| R8 | PASS | machine_reign cycle 14 paused 1: effects 1.0 while paused, 1.0 before |
| R8 | PASS | frostfire_run cycle 15 paused 1: effects 1.0 while paused, 1.0 before |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 20.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | PASS | 15 pauses with two census samples: the effect count never grows inside a pause (samples [[0, 0], [2, 2], [6, 6], [1, 1]]) |
