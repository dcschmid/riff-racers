### soak-repeat-2 (Plan `repeat`, Fahrer `Standard`): **FAIL**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 107 snapshots, 15 cycles, 1632.2 s |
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
| R6 | INFO | iron_chorus process PSS (menu): visit 1 -> 2 (cycle 1 -> 6): +84.3 % (300819 -> 554366) (first load included) |
| R6 | INFO | iron_chorus GPU memory (menu): visit 1 -> 2 (cycle 1 -> 6): +0.1 % (145532 -> 145652) (first load included) |
| R6 | INFO | iron_chorus process PSS (race start): visit 1 -> 2 (cycle 1 -> 6): +50.6 % (367127 -> 552926) (first load included) |
| R6 | INFO | iron_chorus engine memory counter (start): visit 1 -> 2 (cycle 1 -> 6): +46.8 % (398384.0 -> 584884.0) (first load included) |
| R6 | INFO | iron_chorus Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 6): -0.9 % (16529 -> 16388) (first load included) |
| R6 | WARN | iron_chorus process PSS (menu): visit 2 -> 3 (cycle 6 -> 11): +8.3 % (554366 -> 600630) |
| R6 | PASS | iron_chorus GPU memory (menu): visit 2 -> 3 (cycle 6 -> 11): +0.0 % (145652 -> 145684) |
| R6 | WARN | iron_chorus process PSS (race start): visit 2 -> 3 (cycle 6 -> 11): +8.6 % (552926 -> 600578) |
| R6 | WARN | iron_chorus engine memory counter (start): visit 2 -> 3 (cycle 6 -> 11): +8.1 % (584884.0 -> 632356.0) |
| R6 | INFO | iron_chorus Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 6 -> 11): -4.2 % (16388 -> 15694) (garbage collected: see the trend in R10) |
| R6 | INFO | razorline_riot process PSS (menu): visit 1 -> 2 (cycle 2 -> 7): +21.3 % (469254 -> 569201) (first load included) |
| R6 | INFO | razorline_riot GPU memory (menu): visit 1 -> 2 (cycle 2 -> 7): -0.5 % (146336 -> 145568) (first load included) |
| R6 | INFO | razorline_riot process PSS (race start): visit 1 -> 2 (cycle 2 -> 7): +26.3 % (553327 -> 698698) (first load included) |
| R6 | INFO | razorline_riot engine memory counter (start): visit 1 -> 2 (cycle 2 -> 7): +24.8 % (585348.0 -> 730524.0) (first load included) |
| R6 | INFO | razorline_riot Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 2 -> 7): -7.5 % (16925 -> 15651) (first load included) |
| R6 | WARN | razorline_riot process PSS (menu): visit 2 -> 3 (cycle 7 -> 12): +5.6 % (569201 -> 601182) |
| R6 | PASS | razorline_riot GPU memory (menu): visit 2 -> 3 (cycle 7 -> 12): +0.5 % (145568 -> 146332) |
| R6 | PASS | razorline_riot process PSS (race start): visit 2 -> 3 (cycle 7 -> 12): +4.6 % (698698 -> 730618) |
| R6 | PASS | razorline_riot engine memory counter (start): visit 2 -> 3 (cycle 7 -> 12): +4.3 % (730524.0 -> 762184.0) |
| R6 | INFO | razorline_riot Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 7 -> 12): +7.2 % (15651 -> 16777) (garbage collected: see the trend in R10) |
| R6 | INFO | cathedral_of_ash process PSS (menu): visit 1 -> 2 (cycle 3 -> 8): +17.9 % (483138 -> 569454) (first load included) |
| R6 | INFO | cathedral_of_ash GPU memory (menu): visit 1 -> 2 (cycle 3 -> 8): +0.5 % (145848 -> 146624) (first load included) |
| R6 | INFO | cathedral_of_ash process PSS (race start): visit 1 -> 2 (cycle 3 -> 8): +17.7 % (483734 -> 569242) (first load included) |
| R6 | INFO | cathedral_of_ash engine memory counter (start): visit 1 -> 2 (cycle 3 -> 8): +16.6 % (515748.0 -> 601424.0) (first load included) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 3 -> 8): +20.5 % (13769 -> 16593) (first load included) |
| R6 | WARN | cathedral_of_ash process PSS (menu): visit 2 -> 3 (cycle 8 -> 13): +5.5 % (569454 -> 600674) |
| R6 | PASS | cathedral_of_ash GPU memory (menu): visit 2 -> 3 (cycle 8 -> 13): -0.5 % (146624 -> 145828) |
| R6 | WARN | cathedral_of_ash process PSS (race start): visit 2 -> 3 (cycle 8 -> 13): +5.6 % (569242 -> 601374) |
| R6 | WARN | cathedral_of_ash engine memory counter (start): visit 2 -> 3 (cycle 8 -> 13): +5.2 % (601424.0 -> 632804.0) |
| R6 | INFO | cathedral_of_ash Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 8 -> 13): +37.1 % (16593 -> 22752) (garbage collected: see the trend in R10) |
| R6 | INFO | machine_reign process PSS (menu): visit 1 -> 2 (cycle 4 -> 9): +13.9 % (500082 -> 569466) (first load included) |
| R6 | INFO | machine_reign GPU memory (menu): visit 1 -> 2 (cycle 4 -> 9): -0.0 % (146664 -> 146648) (first load included) |
| R6 | INFO | machine_reign process PSS (race start): visit 1 -> 2 (cycle 4 -> 9): +13.9 % (500470 -> 569922) (first load included) |
| R6 | INFO | machine_reign engine memory counter (start): visit 1 -> 2 (cycle 4 -> 9): +12.9 % (532580.0 -> 601388.0) (first load included) |
| R6 | INFO | machine_reign Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 4 -> 9): -11.7 % (15614 -> 13794) (first load included) |
| R6 | WARN | machine_reign process PSS (menu): visit 2 -> 3 (cycle 9 -> 14): +5.6 % (569466 -> 601218) |
| R6 | PASS | machine_reign GPU memory (menu): visit 2 -> 3 (cycle 9 -> 14): -0.0 % (146648 -> 146640) |
| R6 | WARN | machine_reign process PSS (race start): visit 2 -> 3 (cycle 9 -> 14): +5.5 % (569922 -> 601182) |
| R6 | WARN | machine_reign engine memory counter (start): visit 2 -> 3 (cycle 9 -> 14): +5.3 % (601388.0 -> 633060.0) |
| R6 | INFO | machine_reign Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 9 -> 14): -2.1 % (13794 -> 13502) (garbage collected: see the trend in R10) |
| R6 | INFO | frostfire_run process PSS (menu): visit 1 -> 2 (cycle 5 -> 10): +9.7 % (519078 -> 569674) (first load included) |
| R6 | INFO | frostfire_run GPU memory (menu): visit 1 -> 2 (cycle 5 -> 10): -0.0 % (146612 -> 146608) (first load included) |
| R6 | INFO | frostfire_run process PSS (race start): visit 1 -> 2 (cycle 5 -> 10): +9.9 % (518601 -> 569942) (first load included) |
| R6 | INFO | frostfire_run engine memory counter (start): visit 1 -> 2 (cycle 5 -> 10): +9.1 % (550844.0 -> 601208.0) (first load included) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 5 -> 10): -6.2 % (15849 -> 14859) (first load included) |
| R6 | WARN | frostfire_run process PSS (menu): visit 2 -> 3 (cycle 10 -> 15): +5.5 % (569674 -> 600818) |
| R6 | PASS | frostfire_run GPU memory (menu): visit 2 -> 3 (cycle 10 -> 15): -0.0 % (146608 -> 146604) |
| R6 | WARN | frostfire_run process PSS (race start): visit 2 -> 3 (cycle 10 -> 15): +5.6 % (569942 -> 601685) |
| R6 | WARN | frostfire_run engine memory counter (start): visit 2 -> 3 (cycle 10 -> 15): +5.3 % (601208.0 -> 633296.0) |
| R6 | INFO | frostfire_run Lua heap, lowest of the cycle: visit 2 -> 3 (cycle 10 -> 15): +27.3 % (14859 -> 18912) (garbage collected: see the trend in R10) |
| R6 | INFO | PSS of the menu snapshots: 14.51 MiB per cycle over 15 cycles (new content included) |
| R7 | PASS | iron_chorus cycle 1 restart 1 racing +3: effects 16.0 (start 15.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | iron_chorus cycle 6 restart 1 racing +3: effects 15.0 (start 15.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | iron_chorus cycle 11 restart 1 racing +3: effects 18.0 (start 15.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | razorline_riot cycle 2 restart 1 racing +3: effects 20.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | FAIL | razorline_riot cycle 7 restart 1 racing +3: effects 6.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | razorline_riot cycle 12 restart 1 racing +3: effects 20.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R7 | PASS | cathedral_of_ash cycle 3 restart 1 racing +3: effects 11.0 (start 10.0), objects 2121.0 (start 2121.0) |
| R7 | PASS | cathedral_of_ash cycle 8 restart 1 racing +3: effects 11.0 (start 10.0), objects 2121.0 (start 2121.0) |
| R7 | PASS | cathedral_of_ash cycle 13 restart 1 racing +3: effects 11.0 (start 10.0), objects 2121.0 (start 2121.0) |
| R7 | PASS | machine_reign cycle 4 restart 1 racing +3: effects 3.0 (start 3.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | machine_reign cycle 9 restart 1 racing +3: effects 3.0 (start 3.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | machine_reign cycle 14 restart 1 racing +3: effects 3.0 (start 3.0), objects 1823.0 (start 1823.0) |
| R7 | PASS | frostfire_run cycle 5 restart 1 racing +3: effects 5.0 (start 6.0), objects 2123.0 (start 2123.0) |
| R7 | PASS | frostfire_run cycle 10 restart 1 racing +3: effects 6.0 (start 6.0), objects 2123.0 (start 2123.0) |
| R7 | PASS | frostfire_run cycle 15 restart 1 racing +3: effects 6.0 (start 6.0), objects 2123.0 (start 2123.0) |
| R8 | PASS | iron_chorus cycle 1 paused 1: effects 0.0 while paused, 0.0 before |
| R8 | PASS | razorline_riot cycle 2 paused 1: effects 4.0 while paused, 4.0 before |
| R8 | PASS | cathedral_of_ash cycle 3 paused 1: effects 14.0 while paused, 12.0 before |
| R8 | PASS | machine_reign cycle 4 paused 1: effects 4.0 while paused, 3.0 before |
| R8 | PASS | frostfire_run cycle 5 paused 1: effects 4.0 while paused, 4.0 before |
| R8 | PASS | iron_chorus cycle 6 paused 1: effects 2.0 while paused, 2.0 before |
| R8 | PASS | razorline_riot cycle 7 paused 1: effects 4.0 while paused, 4.0 before |
| R8 | PASS | cathedral_of_ash cycle 8 paused 1: effects 14.0 while paused, 13.0 before |
| R8 | PASS | machine_reign cycle 9 paused 1: effects 3.0 while paused, 4.0 before |
| R8 | PASS | frostfire_run cycle 10 paused 1: effects 2.0 while paused, 2.0 before |
| R8 | PASS | iron_chorus cycle 11 paused 1: effects 2.0 while paused, 3.0 before |
| R8 | PASS | razorline_riot cycle 12 paused 1: effects 2.0 while paused, 2.0 before |
| R8 | PASS | cathedral_of_ash cycle 13 paused 1: effects 14.0 while paused, 14.0 before |
| R8 | PASS | machine_reign cycle 14 paused 1: effects 4.0 while paused, 5.0 before |
| R8 | PASS | frostfire_run cycle 15 paused 1: effects 2.0 while paused, 2.0 before |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 20.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | PASS | 15 pauses with two census samples: the effect count never grows inside a pause (samples [[0, 0], [4, 4], [14, 14], [4, 4]]) |
