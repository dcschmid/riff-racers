# Sound and music (Sprint 6.5, package 6.5.16, 2027-01-01)

Pipeline and API: `docs/audio.md`, `docs/music.md`. How the sound of a race is built: `docs/engineering/audio-sprint-4/`.

## Streaming: switched off, and it stays off

`game.project` has `stream_enabled = 0`. Every sound lies complete in memory; **none of the 136 sound files is streamed**.

1.14.2 corrects a crash in the cache for streamed sounds (`resource_chunk_cache.cpp`, Defold #13685, #13691: a part of a file that two readers asked for at
the same moment was thrown out of the cache twice). The game never uses this cache, so it was never affected, and **the correction was not exercised here**.

Why nothing changes:

| | Sound data in memory |
| --- | --- |
| Main menu | 1.1 MB |
| Track select with a preview | up to 4.5 MB |
| Race | 6.1 to 6.9 MB, one song of about 3 MB included |
| All 136 files together | 36.5 MB, 33.1 MB of it music |

A song is loaded with its screen and given back after it (`music_banks.lua`). Streaming could save 3 MB at most and would bring back a cache, reads during the race and the
fault of 1.14.0 that `tools/defold_audio.py` works around. Before anyone switches it on, the tests below have to be repeated.

## What 1.14.2 changes for sound

Found by comparing every file of `engine/sound`, `engine/gamesys` and `engine/resource` of both versions:

- **Mac only:** `device_avaudio.mm`. When the sound output closes, 1.14.1 waited for a player that never reports its end; 1.14.2 queues a short silence and waits for it, 0.2 s at most.
  This runs when the game closes or the output device changes. NOT_RUN, no Mac (see `macos-metal.md`, also for the open crash when a Mac wakes up, #14027).
- The mixer, the decoders, `sound.play` and its relatives, the component limits and the other platforms are unchanged. The release article does not mention sound.
- All 353 compiled sound files of the game (217 `.soundc`, 136 `.oggc`) have the same bytes in both versions.

## Inventory

103 registered sounds (57 race, 24 Metal World, 13 Iron Chorus, 9 menus) and 30 music cues; 217 components, 136 Vorbis files at 44.1 kHz, 116 mono and 20 stereo.
Forty of the files are loops. The data: `game/content/audio/sounds.json`, `music.json`.

Limits in `game.project` against the highest value measured: 48 voices (27 at most, in a race on Thunderforge), 160 sound files at once (114), 192 components in a collection (169 loaded in a race, in three collections).

## Measured, 1.14.1 against 1.14.2

Real engine, real mix (OpenAL's drivers that write to a file or to nothing; no sound reached the speakers), the same game code in both.

| Case | 1.14.1 | 1.14.2 |
| --- | --- | --- |
| Every registered sound played once and compared with its file | 103 of 103 | 103 of 103, the same levels |
| Volume sliders, mute, focus lost and back | exact (−6.02, −12.04 dB, silence) | the same |
| Options for hearing (width, engine volume, reduced dynamics) | within 0.04 dB of Sprint 4, three recordings | the same |
| Gain, pan and stop of single voices, unload and load again | 20 of 20 | 20 of 20 |
| 40 cycles on one track (80 races, 40 restarts, 120 pauses) | 0 findings, memory +0.36 MB a cycle | 0 findings, memory +0.37 MB a cycle |
| 15 cycles through all five tracks | 0 findings | 0 findings |
| A whole race, results, Riff Rewind, retry, leave | 0 findings | 0 findings |
| 16 loads broken off after 0 to 1.75 s, 16 quick restarts | no voice left | no voice left |
| Pause of 60 s | silence; the song goes on 0.2 s before the place where it stopped | the same |
| Loops started and ended | equal in every one of about 2,000 counts | the same |
| Voices the engine holds and the game does not know | 0 in 310 counts | 0 in 310 of 311 counts; once one voice at the start of the Riff Rewind, whose stop was just on its way |
| Whole races, twelve karts, eleven laps, full sound | three tracks: −20.9, −20.7, −20.1 LUFS, peaks −4.8 dB and lower, at most 22 voices, 0 failures | the same three: −20.9, −20.7, −20.1 LUFS, peaks −4.6 dB and lower, at most 22 voices; Thunderforge −20.2, Frostfire −20.7, at most 27 voices, 0 failures |
| The soundtrack of whole races of eleven laps, five tracks, 90 minutes | not repeated | followed from the first to the last second: race song with 5 to 8 loops, final lap, results; no gap, no second song |

Memory: a slope below 0.57 MB a cycle counts as stable (the limit of Sprint 4: a fifth of the sound data of a race).

Not covered: Windows, macOS, real speakers and headphones, changing the output device, the web. Whether it sounds good is for the owner to judge.

## Rules that follow

- **Setting `gain`, `pan` or `speed` of a component with `go.set` reaches every voice on it**, also a loop the game holds there at a gain of 0. Set a voice by its `play_id`.
- **A stop sent while its collection is unloaded gets no answer.** The engine still ends the voice. Count what the engine holds (`racing.audio_life=flood`), not the answers.
- **A gamepad that connects or goes stops a race that is being recorded.** Hide `/dev/input` from a measured game (`bwrap --tmpfs /dev/input`).
- Measure time-exact protocols (`access`, `voice`, `group`) two at a time at most and with nothing else running: when the game falls behind, the recording runs on.

## The tools

Nothing new, the recorders of Sprint 4. Four of them had become wrong since the sounds and the final-lap songs of December and are corrected:

| Tool | Was | Now |
| --- | --- | --- |
| `game/main/group_probe.lua` | turned up a silent loop of the track together with its own test sound | stops that loop first |
| `game/app/soundtrack_probe.lua` | called the change to the final-lap song a fault, and expected the full volume 0.4 s after a pit stop | expects one change; 1.2 s after the stop the music must be on its way up |
| `tools/audio_pipeline/voice_protocol.py` | took the first seconds of the track for the start of the protocol | looks for the test voices |
| `tools/audio_pipeline/access_protocol.py` | took the time from the first sound, measured the hits together with the engine loop under them, and named the engine 1.14.1 whatever ran | takes the time from all sounds of the protocol, measures the hits on the side where the loop is 16 dB weaker, compares the loop with itself two turns earlier, reads the version from the log |
| `tools/audio_pipeline/life_report.py` | did not know sixteen newer race sounds, and counted the last race, which is only remembered weakly, as memory held by the sound modules | asks the registry; leaves that reference out |

New: `life_journey.py ENGINE abort --cycles N` leaves a race while it loads, a little later each time, and then restarts one race N times as fast as the menus allow.
