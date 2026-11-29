| scenario | case | vs | metric | before median [min..max] | after median [min..max] | delta % | paired % | verdict |
|---|---|---|---|---|---|---|---|---|
| AB-01 | twelve drivers, full field | before | fps | 99.83 [92.33..108.85] n=3 | 92.61 [83.95..92.62] n=3 | -7.2 | -9.1 | within spread |
| AB-01 | twelve drivers, full field | before | median_ms | 9.68 [8.93..10.83] n=3 | 10.85 [10.78..11.98] n=3 | 12.1 | 12.1 | within spread |
| AB-01 | twelve drivers, full field | before | p99_ms | 20.93 [18.98..22.84] n=3 | 22.16 [21.61..24.26] n=3 | 5.9 | 6.2 | within spread |
| AB-01 | twelve drivers, full field | before | rss_mib_max | 403.3 [402.6..442.4] n=3 | 406.6 [401.8..406.7] n=3 | 0.8 | -0.2 | within spread |
| AB-01 | twelve drivers, full field | before | cpu_cores_audio_threads | 0.04 [0.039..0.041] n=3 | 0.039 [0.037..0.04] n=3 | -2.5 | -2.4 | within spread |
| AB-01 | twelve drivers, full field | before | voices_max | 14 [14..14] n=3 | 15 [15..15] n=3 | 7.1 | 7.1 | info |
| AB-01 | twelve drivers, full field | before | audio_update_ms_mean | 0.404 [0.396..0.418] n=3 | 0.538 [0.518..0.557] n=3 | 33.2 | 30.8 | AFTER WORSE (beyond spread) |
| AB-01 | twelve drivers, full field | before | load_to_racing_s | 5.58 [5.55..6.88] n=3 | 5.61 [5.59..5.77] n=3 | 0.5 | 0.5 | within spread |
| AB-01 | twelve drivers, full field | before | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-01 | twelve drivers, full field | before | script_errors | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-01 | twelve drivers, full field | after | fps | 93.14 [84.64..93.54] n=3 | 92.61 [83.95..92.62] n=3 | -0.6 | -0.8 | within spread |
| AB-01 | twelve drivers, full field | after | median_ms | 10.61 [10.58..11.89] n=3 | 10.85 [10.78..11.98] n=3 | 2.3 | 1.6 | within spread |
| AB-01 | twelve drivers, full field | after | p99_ms | 22.59 [22.32..24.8] n=3 | 22.16 [21.61..24.26] n=3 | -1.9 | -2.2 | within spread |
| AB-01 | twelve drivers, full field | after | rss_mib_max | 407.0 [406.5..407.6] n=3 | 406.6 [401.8..406.7] n=3 | -0.1 | -0.1 | within spread |
| AB-01 | twelve drivers, full field | after | cpu_cores_audio_threads | 0.039 [0.037..0.042] n=3 | 0.039 [0.037..0.04] n=3 | 0.0 | 0.0 | within spread |
| AB-01 | twelve drivers, full field | after | voices_max | 15 [15..15] n=3 | 15 [15..15] n=3 | 0.0 | 0.0 | info |
| AB-01 | twelve drivers, full field | after | audio_update_ms_mean | 0.606 [0.594..0.623] n=3 | 0.538 [0.518..0.557] n=3 | -11.2 | -13.6 | AFTER BETTER (beyond spread) |
| AB-01 | twelve drivers, full field | after | load_to_racing_s | 5.55 [5.54..5.83] n=3 | 5.61 [5.59..5.77] n=3 | 1.1 | 0.9 | within spread |
| AB-01 | twelve drivers, full field | after | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-01 | twelve drivers, full field | after | script_errors | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | after | fps | 111.04 [106.25..117.14] n=3 | 113.11 [111.84..114.66] n=3 | 1.9 | 1.9 | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | after | median_ms | 8.77 [8.17..8.9] n=3 | 8.49 [8.14..8.97] n=3 | -3.2 | -4.6 | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | after | p99_ms | 16.15 [15.65..17.4] n=3 | 15.98 [15.16..16.1] n=3 | -1.1 | -3.1 | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | after | rss_mib_max | 388.3 [387.3..388.6] n=3 | 387.3 [387.0..388.5] n=3 | -0.3 | -0.3 | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | after | cpu_cores_audio_threads | 0.045 [0.043..0.045] n=3 | 0.043 [0.039..0.043] n=3 | -4.4 | -4.4 | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | after | voices_max | 14 [14..14] n=3 | 14 [14..14] n=3 | 0.0 | 0.0 | info |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | after | audio_update_ms_mean | 0.54 [0.499..0.54] n=3 | 0.513 [0.458..0.527] n=3 | -5.0 | -2.4 | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | after | load_to_racing_s | 5.57 [5.56..5.57] n=3 | 5.59 [5.53..5.61] n=3 | 0.4 | 0.4 | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | after | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | after | script_errors | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | after | fps | 100.2 [93.21..108.88] n=7 | 100.32 [92.29..107.39] n=7 | 0.1 | -1.6 | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | after | median_ms | 9.76 [8.68..11.1] n=7 | 9.61 [8.9..10.97] n=7 | -1.5 | 1.2 | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | after | p99_ms | 20.56 [18.18..24.24] n=7 | 20.33 [19.52..21.8] n=7 | -1.1 | -4.4 | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | after | rss_mib_max | 397.4 [395.1..398.5] n=7 | 396.6 [395.2..397.4] n=7 | -0.2 | -0.2 | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | after | cpu_cores_audio_threads | 0.044 [0.04..0.046] n=7 | 0.045 [0.039..0.046] n=7 | 2.3 | -2.2 | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | after | voices_max | 14 [13..14] n=7 | 13 [13..14] n=7 | -7.1 | 0.0 | info |
| AB-07 | injected drifts, landings, collisions, pause/resume | after | audio_update_ms_mean | 0.628 [0.59..0.683] n=7 | 0.559 [0.533..0.615] n=7 | -11.0 | -11.8 | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | after | load_to_racing_s | 5.58 [5.51..5.61] n=7 | 5.57 [5.5..5.71] n=7 | -0.2 | -0.2 | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | after | audio_problem_lines | 0 [0..0] n=7 | 0 [0..0] n=7 | None | None | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | after | script_errors | 0 [0..0] n=7 | 0 [0..0] n=7 | None | None | within spread |
| AB-10 | pit stop with crew | after | fps | 94.11 [85.12..97.3] n=7 | 91.31 [83.57..101.25] n=7 | -3.0 | -2.3 | within spread |
| AB-10 | pit stop with crew | after | median_ms | 11.09 [10.62..13.37] n=7 | 11.4 [10.21..12.26] n=7 | 2.8 | 2.8 | within spread |
| AB-10 | pit stop with crew | after | p99_ms | 20.59 [19.54..22.13] n=7 | 22.23 [19.06..24.38] n=7 | 8.0 | 4.4 | within spread |
| AB-10 | pit stop with crew | after | rss_mib_max | 393.5 [391.5..393.9] n=7 | 392.9 [391.2..394.4] n=7 | -0.2 | -0.2 | within spread |
| AB-10 | pit stop with crew | after | cpu_cores_audio_threads | 0.024 [0.023..0.028] n=7 | 0.025 [0.023..0.029] n=7 | 4.2 | 4.2 | within spread |
| AB-10 | pit stop with crew | after | voices_max | 6 [6..6] n=7 | 6 [6..6] n=7 | 0.0 | 0.0 | info |
| AB-10 | pit stop with crew | after | audio_update_ms_mean | 0.446 [0.41..0.522] n=7 | 0.379 [0.361..0.418] n=7 | -15.0 | -11.5 | within spread |
| AB-10 | pit stop with crew | after | load_to_racing_s | 2.61 [2.56..2.68] n=7 | 2.6 [2.58..2.68] n=7 | -0.4 | 0.8 | within spread |
| AB-10 | pit stop with crew | after | audio_problem_lines | 0 [0..0] n=7 | 0 [0..0] n=7 | None | None | within spread |
| AB-10 | pit stop with crew | after | script_errors | 0 [0..0] n=7 | 0 [0..0] n=7 | None | None | within spread |
