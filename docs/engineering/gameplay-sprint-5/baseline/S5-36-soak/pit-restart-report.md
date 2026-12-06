### pit-restart (Plan `s536_pit_restart`, Fahrer `Standard`): **FAIL**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 19 snapshots, 3 cycles, 1450.8 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | iron_chorus: 5 snapshots, always 108 listeners on the race bus |
| R3 | PASS | razorline_riot: 2 snapshots, always 108 listeners on the race bus |
| R4 | PASS | the scene graph of 5 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | PASS | iron_chorus: 2 starts, scene {'collisionobjectc': 1093, 'factoryc': 127, 'goc': 2025, 'modelc': 270, 'particlefxc': 87}, instances [2025.0] |
| R5 | INFO | razorline_riot: one start only, nothing to compare |
| R6 | INFO | iron_chorus process PSS (menu): visit 1 -> 2 (cycle 1 -> 3): +26.1 % (332753 -> 419480) (first load included) |
| R6 | INFO | iron_chorus GPU memory (menu): visit 1 -> 2 (cycle 1 -> 3): -0.8 % (151048 -> 149892) (first load included) |
| R6 | INFO | iron_chorus process PSS (race start): visit 1 -> 2 (cycle 1 -> 3): +34.9 % (382633 -> 516129) (first load included) |
| R6 | INFO | iron_chorus engine memory counter (start): visit 1 -> 2: NOT MEASURED |
| R6 | INFO | iron_chorus Lua heap, lowest of the cycle: visit 1 -> 2 (cycle 1 -> 3): +18.4 % (17271 -> 20452) (first load included) |
| R6 | INFO | no track was visited three times: the growth from visit to visit is shown but cannot be judged (plan `repeat` does) |
| R6 | INFO | PSS of the menu snapshots: 42.35 MiB per cycle over 3 cycles (new content included) |
| R7 | PASS | iron_chorus cycle 1 restart in pit 1 racing +3: effects 17.0 (start 14.0), objects 2025.0 (start 2025.0) |
| R7 | FAIL | iron_chorus cycle 1 restart in pit 2 racing +3: effects 23.0 (start 14.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | iron_chorus cycle 3 restart in pit 1 racing +3: effects 15.0 (start 14.0), objects 2025.0 (start 2025.0) |
| R7 | PASS | razorline_riot cycle 2 restart in pit 1 racing +3: effects 21.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 23.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | INFO | no pause with two census samples in the engine log: NOT MEASURED |
