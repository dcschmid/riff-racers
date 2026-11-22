### imani_reed (Plan `drivers`, Fahrer `imani_reed`): **PASS**

| Regel | Ergebnis | Befund |
|---|---|---|
| R1 | PASS | engine alive after 9 snapshots, 1 cycles, 120.0 s |
| R2 | PASS | no ERROR/WARNING line of the kinds shader/factory/particle/script/graphics |
| R3 | PASS | razorline_riot: 2 snapshots, always 103 listeners on the race bus |
| R4 | PASS | the scene graph of 2 menu snapshots after a race never holds more than the first one ({'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0}) |
| R4 | INFO | the menu before the first race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 13, 'modelc': 9, 'particlefxc': 0}, after a race: {'collisionobjectc': 0, 'factoryc': 0, 'goc': 14, 'modelc': 9, 'particlefxc': 0} |
| R5 | INFO | razorline_riot: one start only, nothing to compare |
| R6 | INFO | no track was visited three times: the growth from visit to visit is shown but cannot be judged (plan `repeat` does) |
| R7 | PASS | razorline_riot cycle 1 restart 1 racing +3: effects 20.0 (start 20.0), objects 2092.0 (start 2092.0) |
| R8 | PASS | razorline_riot cycle 1 paused 1: effects 1.0 while paused, 2.0 before |
| R9 | PASS | at no snapshot more than 64 effects alive (peak 20.0) |
| R-info | INFO | pit stops logged in the longest race: 0 |
| R8b | PASS | 1 pauses with two census samples: the effect count never grows inside a pause (samples [[1, 1]]) |
