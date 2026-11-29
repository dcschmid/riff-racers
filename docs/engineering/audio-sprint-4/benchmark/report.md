| scenario | case | vs | metric | before median [min..max] | after median [min..max] | delta % | paired % | verdict |
|---|---|---|---|---|---|---|---|---|
| AB-01 | twelve drivers, full field | before | fps | 89.96 [86.55..97.97] n=7 | 85.84 [75.93..97.2] n=7 | -4.6 | -10.5 | within spread |
| AB-01 | twelve drivers, full field | before | median_ms | 11.08 [9.95..11.54] n=7 | 11.63 [10.26..14.26] n=7 | 5.0 | 12.8 | within spread |
| AB-01 | twelve drivers, full field | before | p99_ms | 22.46 [21.66..24.52] n=7 | 24.9 [21.53..27.79] n=7 | 10.9 | 12.4 | within spread |
| AB-01 | twelve drivers, full field | before | rss_mib_max | 402.9 [402.4..403.2] n=7 | 407.1 [405.9..452.4] n=7 | 1.0 | 1.1 | within spread |
| AB-01 | twelve drivers, full field | before | cpu_cores_audio_threads | 0.041 [0.036..0.042] n=7 | 0.039 [0.037..0.044] n=7 | -4.9 | 2.6 | within spread |
| AB-01 | twelve drivers, full field | before | voices_max | 14 [14..14] n=7 | 15 [15..15] n=7 | 7.1 | 7.1 | info |
| AB-01 | twelve drivers, full field | before | audio_update_ms_mean | 0.42 [0.399..0.446] n=7 | 0.641 [0.597..0.653] n=7 | 52.6 | 49.6 | AFTER WORSE (beyond spread) |
| AB-01 | twelve drivers, full field | before | load_to_racing_s | 5.56 [5.54..5.69] n=7 | 5.63 [5.56..5.69] n=7 | 1.3 | 0.9 | within spread |
| AB-01 | twelve drivers, full field | before | audio_problem_lines | 0 [0..0] n=7 | 0 [0..0] n=7 | None | None | within spread |
| AB-01 | twelve drivers, full field | before | script_errors | 0 [0..0] n=7 | 0 [0..0] n=7 | None | None | within spread |
| AB-01 | twelve drivers, full field | after_nochase | fps | 72.93 [70.05..83.62] n=3 | 85.84 [75.93..97.2] n=7 | 17.7 | 4.1 | within spread |
| AB-01 | twelve drivers, full field | after_nochase | median_ms | 13.6 [12.08..14.1] n=3 | 11.63 [10.26..14.26] n=7 | -14.5 | -3.7 | within spread |
| AB-01 | twelve drivers, full field | after_nochase | p99_ms | 29.74 [25.25..31.47] n=3 | 24.9 [21.53..27.79] n=7 | -16.3 | -6.6 | within spread |
| AB-01 | twelve drivers, full field | after_nochase | rss_mib_max | 406.2 [405.3..407.0] n=3 | 407.1 [405.9..452.4] n=7 | 0.2 | 0.4 | within spread |
| AB-01 | twelve drivers, full field | after_nochase | cpu_cores_audio_threads | 0.044 [0.04..0.047] n=3 | 0.039 [0.037..0.044] n=7 | -11.4 | -2.5 | within spread |
| AB-01 | twelve drivers, full field | after_nochase | voices_max | 15 [15..15] n=3 | 15 [15..15] n=7 | 0.0 | 0.0 | info |
| AB-01 | twelve drivers, full field | after_nochase | audio_update_ms_mean | 0.666 [0.624..0.693] n=3 | 0.641 [0.597..0.653] n=7 | -3.8 | -3.8 | within spread |
| AB-01 | twelve drivers, full field | after_nochase | load_to_racing_s | 5.55 [5.53..5.73] n=3 | 5.63 [5.56..5.69] n=7 | 1.4 | 1.4 | within spread |
| AB-01 | twelve drivers, full field | after_nochase | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=7 | None | None | within spread |
| AB-01 | twelve drivers, full field | after_nochase | script_errors | 0 [0..0] n=3 | 0 [0..0] n=7 | None | None | within spread |
| AB-01 | twelve drivers, full field | after_nocrowd | fps | 85.15 [80.0..95.83] n=3 | 85.84 [75.93..97.2] n=7 | 0.8 | 0.8 | within spread |
| AB-01 | twelve drivers, full field | after_nocrowd | median_ms | 11.77 [10.31..12.59] n=3 | 11.63 [10.26..14.26] n=7 | -1.2 | -1.2 | within spread |
| AB-01 | twelve drivers, full field | after_nocrowd | p99_ms | 23.92 [21.88..26.24] n=3 | 24.9 [21.53..27.79] n=7 | 4.1 | 4.1 | within spread |
| AB-01 | twelve drivers, full field | after_nocrowd | rss_mib_max | 406.0 [405.9..407.5] n=3 | 407.1 [405.9..452.4] n=7 | 0.3 | -0.0 | within spread |
| AB-01 | twelve drivers, full field | after_nocrowd | cpu_cores_audio_threads | 0.038 [0.038..0.039] n=3 | 0.039 [0.037..0.044] n=7 | 2.6 | 2.6 | within spread |
| AB-01 | twelve drivers, full field | after_nocrowd | voices_max | 15 [15..15] n=3 | 15 [15..15] n=7 | 0.0 | 0.0 | info |
| AB-01 | twelve drivers, full field | after_nocrowd | audio_update_ms_mean | 0.647 [0.619..0.657] n=3 | 0.641 [0.597..0.653] n=7 | -0.9 | 0.9 | within spread |
| AB-01 | twelve drivers, full field | after_nocrowd | load_to_racing_s | 5.6 [5.58..5.61] n=3 | 5.63 [5.56..5.69] n=7 | 0.5 | 0.5 | within spread |
| AB-01 | twelve drivers, full field | after_nocrowd | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=7 | None | None | within spread |
| AB-01 | twelve drivers, full field | after_nocrowd | script_errors | 0 [0..0] n=3 | 0 [0..0] n=7 | None | None | within spread |
| AB-01 | twelve drivers, full field | after_oldfinal | fps | 80.29 [75.56..93.49] n=3 | 85.84 [75.93..97.2] n=7 | 6.9 | 6.9 | within spread |
| AB-01 | twelve drivers, full field | after_oldfinal | median_ms | 12.64 [10.69..13.14] n=3 | 11.63 [10.26..14.26] n=7 | -8.0 | -8.0 | within spread |
| AB-01 | twelve drivers, full field | after_oldfinal | p99_ms | 25.2 [21.69..29.89] n=3 | 24.9 [21.53..27.79] n=7 | -1.2 | -1.2 | within spread |
| AB-01 | twelve drivers, full field | after_oldfinal | rss_mib_max | 407.8 [407.1..418.5] n=3 | 407.1 [405.9..452.4] n=7 | -0.2 | -0.3 | within spread |
| AB-01 | twelve drivers, full field | after_oldfinal | cpu_cores_audio_threads | 0.041 [0.038..0.042] n=3 | 0.039 [0.037..0.044] n=7 | -4.9 | -4.9 | within spread |
| AB-01 | twelve drivers, full field | after_oldfinal | voices_max | 15 [15..15] n=3 | 15 [15..15] n=7 | 0.0 | 0.0 | info |
| AB-01 | twelve drivers, full field | after_oldfinal | audio_update_ms_mean | 0.664 [0.6..0.695] n=3 | 0.641 [0.597..0.653] n=7 | -3.5 | -1.7 | within spread |
| AB-01 | twelve drivers, full field | after_oldfinal | load_to_racing_s | 5.58 [5.58..5.66] n=3 | 5.63 [5.56..5.69] n=7 | 0.9 | 0.9 | within spread |
| AB-01 | twelve drivers, full field | after_oldfinal | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=7 | None | None | within spread |
| AB-01 | twelve drivers, full field | after_oldfinal | script_errors | 0 [0..0] n=3 | 0 [0..0] n=7 | None | None | within spread |
| AB-01 | twelve drivers, full field | before_b | fps | 96.82 [91.69..100.06] n=3 | 85.84 [75.93..97.2] n=7 | -11.3 | -11.3 | within spread |
| AB-01 | twelve drivers, full field | before_b | median_ms | 10.04 [9.54..10.91] n=3 | 11.63 [10.26..14.26] n=7 | 15.8 | 15.8 | within spread |
| AB-01 | twelve drivers, full field | before_b | p99_ms | 21.98 [21.24..22.36] n=3 | 24.9 [21.53..27.79] n=7 | 13.3 | 11.4 | within spread |
| AB-01 | twelve drivers, full field | before_b | rss_mib_max | 403.0 [402.5..403.1] n=3 | 407.1 [405.9..452.4] n=7 | 1.0 | 1.0 | within spread |
| AB-01 | twelve drivers, full field | before_b | cpu_cores_audio_threads | 0.039 [0.037..0.045] n=3 | 0.039 [0.037..0.044] n=7 | 0.0 | -4.4 | within spread |
| AB-01 | twelve drivers, full field | before_b | voices_max | 14 [14..14] n=3 | 15 [15..15] n=7 | 7.1 | 7.1 | info |
| AB-01 | twelve drivers, full field | before_b | audio_update_ms_mean | 0.423 [0.418..0.425] n=3 | 0.641 [0.597..0.653] n=7 | 51.5 | 50.8 | AFTER WORSE (beyond spread) |
| AB-01 | twelve drivers, full field | before_b | load_to_racing_s | 5.58 [5.53..5.6] n=3 | 5.63 [5.56..5.69] n=7 | 0.9 | 0.9 | within spread |
| AB-01 | twelve drivers, full field | before_b | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=7 | None | None | within spread |
| AB-01 | twelve drivers, full field | before_b | script_errors | 0 [0..0] n=3 | 0 [0..0] n=7 | None | None | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | old | fps | 108.87 [107.62..115.42] n=3 | 105.88 [105.51..109.44] n=3 | -2.7 | -1.6 | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | old | median_ms | 8.96 [8.92..8.98] n=3 | 9.15 [8.8..9.43] n=3 | 2.1 | 2.1 | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | old | p99_ms | 15.74 [15.72..16.38] n=3 | 16.34 [15.99..17.65] n=3 | 3.8 | 3.9 | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | old | rss_mib_max | 386.5 [385.7..386.8] n=3 | 387.1 [386.4..387.3] n=3 | 0.2 | 0.1 | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | old | cpu_cores_audio_threads | 0.042 [0.04..0.046] n=3 | 0.044 [0.04..0.047] n=3 | 4.8 | 2.2 | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | old | voices_max | 13 [13..13] n=3 | 14 [14..14] n=3 | 7.7 | 7.7 | info |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | old | audio_update_ms_mean | 0.425 [0.409..0.453] n=3 | 0.529 [0.508..0.579] n=3 | 24.5 | 29.3 | AFTER WORSE (beyond spread) |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | old | load_to_racing_s | 5.55 [5.49..5.62] n=3 | 5.59 [5.49..5.59] n=3 | 0.7 | 0.0 | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | old | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-11 | twelve drivers, dense field (stress) - many drifts, bursts, weaves | old | script_errors | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | before | fps | 100.84 [86.73..104.27] n=7 | 95.53 [63.4..108.0] n=7 | -5.3 | -4.2 | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | before | median_ms | 9.81 [9.46..11.32] n=7 | 10.52 [9.17..14.9] n=7 | 7.2 | 1.7 | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | before | p99_ms | 20.33 [20.09..23.75] n=7 | 21.66 [19.71..30.61] n=7 | 6.5 | 5.1 | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | before | rss_mib_max | 393.1 [392.6..395.0] n=7 | 397.3 [396.5..439.4] n=7 | 1.1 | 1.1 | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | before | cpu_cores_audio_threads | 0.045 [0.042..0.049] n=7 | 0.045 [0.041..0.065] n=7 | 0.0 | 0.0 | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | before | voices_max | 14 [13..14] n=7 | 14 [13..14] n=7 | 0.0 | 0.0 | info |
| AB-07 | injected drifts, landings, collisions, pause/resume | before | audio_update_ms_mean | 0.444 [0.397..0.458] n=7 | 0.656 [0.599..0.759] n=7 | 47.7 | 53.1 | AFTER WORSE (beyond spread) |
| AB-07 | injected drifts, landings, collisions, pause/resume | before | load_to_racing_s | 5.53 [5.5..5.55] n=7 | 5.54 [5.5..5.71] n=7 | 0.2 | 0.4 | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | before | audio_problem_lines | 0 [0..0] n=7 | 0 [0..0] n=7 | None | None | within spread |
| AB-07 | injected drifts, landings, collisions, pause/resume | before | script_errors | 0 [0..0] n=7 | 0 [0..0] n=7 | None | None | within spread |
| AB-09 | final lap | before | fps | 125.75 [117.73..129.24] n=3 | 122.17 [121.86..132.86] n=3 | -2.8 | 3.5 | within spread |
| AB-09 | final lap | before | median_ms | 7.94 [7.54..8.34] n=3 | 7.87 [7.53..8.2] n=3 | -0.9 | -1.7 | within spread |
| AB-09 | final lap | before | p99_ms | 13.73 [13.71..13.92] n=3 | 13.78 [13.37..14.04] n=3 | 0.4 | -1.0 | within spread |
| AB-09 | final lap | before | rss_mib_max | 388.5 [385.9..433.9] n=3 | 391.9 [386.1..393.9] n=3 | 0.9 | 0.1 | within spread |
| AB-09 | final lap | before | cpu_cores_audio_threads | 0.039 [0.037..0.041] n=3 | 0.04 [0.033..0.04] n=3 | 2.6 | -2.4 | within spread |
| AB-09 | final lap | before | voices_max | 16 [16..16] n=3 | 18 [18..18] n=3 | 12.5 | 12.5 | info |
| AB-09 | final lap | before | audio_update_ms_mean | 0.335 [0.325..0.362] n=3 | 0.41 [0.382..0.415] n=3 | 22.4 | 22.4 | AFTER WORSE (beyond spread) |
| AB-09 | final lap | before | load_to_racing_s | 5.56 [5.55..5.69] n=3 | 5.61 [5.54..5.63] n=3 | 0.9 | -0.4 | within spread |
| AB-09 | final lap | before | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-09 | final lap | before | script_errors | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-10 | pit stop with crew | before | fps | 76.34 [75.87..95.2] n=3 | 79.37 [75.72..86.13] n=3 | 4.0 | -0.8 | within spread |
| AB-10 | pit stop with crew | before | median_ms | 13.14 [11.07..13.59] n=3 | 13.14 [12.47..14.27] n=3 | 0.0 | 8.6 | within spread |
| AB-10 | pit stop with crew | before | p99_ms | 24.34 [20.96..25.16] n=3 | 25.7 [22.16..26.7] n=3 | 5.6 | 5.7 | within spread |
| AB-10 | pit stop with crew | before | rss_mib_max | 390.5 [388.9..390.9] n=3 | 393.7 [393.6..393.9] n=3 | 0.8 | 0.9 | within spread |
| AB-10 | pit stop with crew | before | cpu_cores_audio_threads | 0.032 [0.029..0.034] n=3 | 0.028 [0.027..0.031] n=3 | -12.5 | -6.9 | within spread |
| AB-10 | pit stop with crew | before | voices_max | 7 [7..7] n=3 | 6 [6..7] n=3 | -14.3 | -14.3 | info |
| AB-10 | pit stop with crew | before | audio_update_ms_mean | 0.313 [0.306..0.344] n=3 | 0.467 [0.431..0.498] n=3 | 49.2 | 44.8 | AFTER WORSE (beyond spread) |
| AB-10 | pit stop with crew | before | load_to_racing_s | 2.66 [2.61..2.66] n=3 | 2.63 [2.6..2.66] n=3 | -1.1 | -0.4 | within spread |
| AB-10 | pit stop with crew | before | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-10 | pit stop with crew | before | script_errors | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-12 | eleven laps, the longest race | before | fps | 91.5 [86.45..95.33] n=3 | 85.92 [77.89..96.42] n=3 | -6.1 | -9.9 | within spread |
| AB-12 | eleven laps, the longest race | before | median_ms | 11.02 [10.54..11.63] n=3 | 11.63 [10.36..12.93] n=3 | 5.5 | 10.3 | within spread |
| AB-12 | eleven laps, the longest race | before | p99_ms | 22.28 [22.25..24.37] n=3 | 25.66 [22.77..27.57] n=3 | 15.2 | 13.1 | within spread |
| AB-12 | eleven laps, the longest race | before | rss_mib_max | 413.6 [413.3..416.0] n=3 | 415.0 [398.3..455.7] n=3 | 0.3 | 0.4 | within spread |
| AB-12 | eleven laps, the longest race | before | cpu_cores_audio_threads | 0.036 [0.031..0.036] n=3 | 0.034 [0.03..0.038] n=3 | -5.6 | -3.2 | within spread |
| AB-12 | eleven laps, the longest race | before | voices_max | 16 [16..16] n=3 | 16 [16..16] n=3 | 0.0 | 0.0 | info |
| AB-12 | eleven laps, the longest race | before | audio_update_ms_mean | 0.395 [0.381..0.401] n=3 | 0.607 [0.551..0.623] n=3 | 53.7 | 53.7 | AFTER WORSE (beyond spread) |
| AB-12 | eleven laps, the longest race | before | load_to_racing_s | 5.58 [5.57..6.2] n=3 | 5.58 [5.55..5.69] n=3 | 0.0 | -0.5 | within spread |
| AB-12 | eleven laps, the longest race | before | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-12 | eleven laps, the longest race | before | script_errors | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-06 | single kart | before | fps | 128.47 [126.64..138.53] n=3 | 135.32 [126.95..139.22] n=3 | 5.3 | 0.5 | within spread |
| AB-06 | single kart | before | median_ms | 7.54 [6.88..7.7] n=3 | 7.11 [6.87..7.51] n=3 | -5.7 | -0.4 | within spread |
| AB-06 | single kart | before | p99_ms | 13.88 [13.82..13.96] n=3 | 14.03 [13.01..14.87] n=3 | 1.1 | 0.5 | within spread |
| AB-06 | single kart | before | rss_mib_max | 382.8 [381.4..425.5] n=3 | 386.1 [385.5..387.0] n=3 | 0.9 | 0.9 | within spread |
| AB-06 | single kart | before | cpu_cores_audio_threads | 0.033 [0.032..0.033] n=3 | 0.029 [0.029..0.031] n=3 | -12.1 | -9.4 | AFTER BETTER (beyond spread) |
| AB-06 | single kart | before | voices_max | 10 [10..10] n=3 | 12 [12..12] n=3 | 20.0 | 20.0 | info |
| AB-06 | single kart | before | audio_update_ms_mean | 0.261 [0.26..0.287] n=3 | 0.315 [0.303..0.318] n=3 | 20.7 | 20.7 | AFTER WORSE (beyond spread) |
| AB-06 | single kart | before | load_to_racing_s | 5.91 [5.59..6.1] n=3 | 5.61 [5.53..5.91] n=3 | -5.1 | -5.1 | within spread |
| AB-06 | single kart | before | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-06 | single kart | before | script_errors | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-08 | menus, track select, race transition, music restart | before | fps | 419.84 [388.88..424.32] n=3 | 412.2 [407.64..412.44] n=3 | -1.8 | -1.8 | within spread |
| AB-08 | menus, track select, race transition, music restart | before | median_ms | 2.14 [2.13..2.19] n=3 | 2.18 [2.14..2.2] n=3 | 1.9 | 2.3 | within spread |
| AB-08 | menus, track select, race transition, music restart | before | p99_ms | 4.09 [4.03..4.27] n=3 | 4.21 [4.19..4.39] n=3 | 2.9 | 4.5 | within spread |
| AB-08 | menus, track select, race transition, music restart | before | rss_mib_max | 145.5 [145.4..145.5] n=3 | 146.2 [145.9..146.4] n=3 | 0.5 | 0.6 | within spread |
| AB-08 | menus, track select, race transition, music restart | before | cpu_cores_audio_threads | 0.009 [0.009..0.009] n=3 | 0.009 [0.008..0.01] n=3 | 0.0 | 0.0 | within spread |
| AB-08 | menus, track select, race transition, music restart | before | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-08 | menus, track select, race transition, music restart | before | script_errors | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-02 | other track: Razorline Riot | before | fps | 89.75 [85.83..100.84] n=3 | 85.2 [80.73..85.32] n=3 | -5.1 | -10.1 | AFTER WORSE (beyond spread) |
| AB-02 | other track: Razorline Riot | before | median_ms | 11.29 [9.96..11.84] n=3 | 12.07 [11.89..12.62] n=3 | 6.9 | 11.8 | AFTER WORSE (beyond spread) |
| AB-02 | other track: Razorline Riot | before | p99_ms | 21.68 [19.43..22.11] n=3 | 23.62 [22.8..24.86] n=3 | 8.9 | 14.7 | AFTER WORSE (beyond spread) |
| AB-02 | other track: Razorline Riot | before | rss_mib_max | 478.5 [476.3..479.0] n=3 | 480.0 [476.2..481.8] n=3 | 0.3 | 0.6 | within spread |
| AB-02 | other track: Razorline Riot | before | cpu_cores_audio_threads | 0.046 [0.045..0.047] n=3 | 0.046 [0.045..0.048] n=3 | 0.0 | 0.0 | within spread |
| AB-02 | other track: Razorline Riot | before | voices_max | 17 [17..17] n=3 | 16 [16..16] n=3 | -5.9 | -5.9 | info |
| AB-02 | other track: Razorline Riot | before | audio_update_ms_mean | 0.428 [0.427..0.447] n=3 | 0.693 [0.662..0.697] n=3 | 61.9 | 55.9 | AFTER WORSE (beyond spread) |
| AB-02 | other track: Razorline Riot | before | load_to_racing_s | 8.13 [6.93..8.62] n=3 | 7.55 [6.82..7.59] n=3 | -7.1 | -6.6 | within spread |
| AB-02 | other track: Razorline Riot | before | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-02 | other track: Razorline Riot | before | script_errors | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-03 | other track: Into the Cathedral | before | fps | 89.03 [78.59..93.34] n=3 | 94.37 [74.98..95.29] n=3 | 6.0 | 2.1 | within spread |
| AB-03 | other track: Into the Cathedral | before | median_ms | 10.9 [10.34..12.47] n=3 | 10.31 [10.04..12.93] n=3 | -5.4 | -2.9 | within spread |
| AB-03 | other track: Into the Cathedral | before | p99_ms | 22.51 [21.4..27.27] n=3 | 21.51 [21.26..35.55] n=3 | -4.4 | 0.5 | within spread |
| AB-03 | other track: Into the Cathedral | before | rss_mib_max | 293.9 [293.6..294.4] n=3 | 296.6 [292.6..296.7] n=3 | 0.9 | 0.9 | within spread |
| AB-03 | other track: Into the Cathedral | before | cpu_cores_audio_threads | 0.05 [0.047..0.054] n=3 | 0.044 [0.043..0.051] n=3 | -12.0 | -8.5 | within spread |
| AB-03 | other track: Into the Cathedral | before | voices_max | 16 [16..16] n=3 | 15 [15..15] n=3 | -6.2 | -6.2 | info |
| AB-03 | other track: Into the Cathedral | before | audio_update_ms_mean | 0.453 [0.452..0.482] n=3 | 0.614 [0.572..0.767] n=3 | 35.5 | 35.5 | AFTER WORSE (beyond spread) |
| AB-03 | other track: Into the Cathedral | before | load_to_racing_s | 4.7 [4.68..4.76] n=3 | 4.77 [4.68..4.8] n=3 | 1.5 | 0.2 | within spread |
| AB-03 | other track: Into the Cathedral | before | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-03 | other track: Into the Cathedral | before | script_errors | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-04 | other track: Thunderforge | before | fps | 98.42 [93.85..106.89] n=3 | 89.72 [86.92..97.75] n=3 | -8.8 | -8.6 | within spread |
| AB-04 | other track: Thunderforge | before | median_ms | 9.82 [8.74..10.41] n=3 | 10.94 [9.67..11.34] n=3 | 11.4 | 10.6 | within spread |
| AB-04 | other track: Thunderforge | before | p99_ms | 19.93 [19.21..20.46] n=3 | 22.39 [21.91..23.43] n=3 | 12.3 | 14.1 | AFTER WORSE (beyond spread) |
| AB-04 | other track: Thunderforge | before | rss_mib_max | 310.8 [310.6..311.0] n=3 | 314.1 [314.1..314.1] n=3 | 1.1 | 1.1 | within spread |
| AB-04 | other track: Thunderforge | before | cpu_cores_audio_threads | 0.051 [0.045..0.053] n=3 | 0.05 [0.048..0.052] n=3 | -2.0 | -1.9 | within spread |
| AB-04 | other track: Thunderforge | before | voices_max | 17 [16..17] n=3 | 17 [16..17] n=3 | 0.0 | 0.0 | info |
| AB-04 | other track: Thunderforge | before | audio_update_ms_mean | 0.44 [0.436..0.44] n=3 | 0.701 [0.681..0.767] n=3 | 59.3 | 59.3 | AFTER WORSE (beyond spread) |
| AB-04 | other track: Thunderforge | before | load_to_racing_s | 4.84 [4.82..4.91] n=3 | 4.84 [4.81..4.92] n=3 | 0.0 | 0.2 | within spread |
| AB-04 | other track: Thunderforge | before | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-04 | other track: Thunderforge | before | script_errors | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-05 | other track: Frostfire Run | before | fps | 95.2 [93.75..97.66] n=3 | 92.26 [90.95..94.18] n=3 | -3.1 | -1.6 | within spread |
| AB-05 | other track: Frostfire Run | before | median_ms | 10.14 [9.88..10.31] n=3 | 10.66 [10.39..10.67] n=3 | 5.1 | 3.4 | AFTER WORSE (beyond spread) |
| AB-05 | other track: Frostfire Run | before | p99_ms | 20.9 [20.76..21.84] n=3 | 21.08 [20.99..21.86] n=3 | 0.9 | 0.4 | within spread |
| AB-05 | other track: Frostfire Run | before | rss_mib_max | 302.2 [302.0..302.5] n=3 | 304.5 [304.4..305.4] n=3 | 0.8 | 0.8 | within spread |
| AB-05 | other track: Frostfire Run | before | cpu_cores_audio_threads | 0.044 [0.043..0.044] n=3 | 0.042 [0.042..0.043] n=3 | -4.5 | -2.3 | within spread |
| AB-05 | other track: Frostfire Run | before | voices_max | 21 [21..21] n=3 | 19 [19..19] n=3 | -9.5 | -9.5 | info |
| AB-05 | other track: Frostfire Run | before | audio_update_ms_mean | 0.382 [0.382..0.392] n=3 | 0.625 [0.575..0.628] n=3 | 63.6 | 60.2 | AFTER WORSE (beyond spread) |
| AB-05 | other track: Frostfire Run | before | load_to_racing_s | 4.78 [4.76..4.8] n=3 | 4.8 [4.79..4.8] n=3 | 0.4 | 0.4 | within spread |
| AB-05 | other track: Frostfire Run | before | audio_problem_lines | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
| AB-05 | other track: Frostfire Run | before | script_errors | 0 [0..0] n=3 | 0 [0..0] n=3 | None | None | within spread |
