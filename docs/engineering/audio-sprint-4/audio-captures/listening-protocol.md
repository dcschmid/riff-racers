# Listening protocol (S4-38)

Everything on this page that is a RATING is **SUBJECTIVE** and belongs to the owner: no tool and no model has heard these stimuli. The recordings behind them went through the real route (OpenAL Soft -> PipeWire/Pulse -> an isolated virtual sink); the numbers about them are in `route-log.csv` and `captures.json`.

## Before you start

1. `build/s438/listening/` holds the stimuli (rebuild: `listening_protocol.py build --field build/s438/field_pulse --race build/s438/race_pulse`). Nothing plays by itself.
2. Play one with `.cache/ui-qa/bin/python tools/audio_pipeline/listening_protocol.py play LT-01` (default output) or any player. `--device NAME` plays to another sink; `--dry` prints the command.
3. Set the volume ONCE with LT-00 (1 kHz): comfortable, not loud. Left must come from the left, right from the right (3 s each after the first tone). Do not change the volume afterwards.
4. Fill the answer sheet `listening-answers.json` (copy of `listening-answers.template.json`): 1 = bad .. 5 = very good (SUBJECTIVE: the owner rates, nothing here is measured).

## Stimuli

| id | what | seconds | sample peak dBFS |
|---|---|---|---|
| LT-00 | level reference and channel check (1 kHz, -20 dBFS: both, left, right) | 12.0 | -20.0 |
| LT-01 | race start: the first 25 s with sound | 25.0 | -9.2 |
| LT-02 | largest loudness step of the field race after the start (music change, flag, ...), 20 s around it | 20.0 | -8.3 |
| LT-03 | loudest 20 s of the field race (everything at once) | 20.0 | -5.7 |
| LT-04 | quietest 20 s of the race after the start (the least going on) | 20.0 | -8.3 |
| LT-05 | mono fold-down (L+R)/2 of LT-03, on both channels | 20.0 | -5.8 |
| LT-07 | one whole race with music (3 laps, twelve karts), from the first sound to the end | 264.0 | -8.3 |

## Conditions

* **C1 headphones** - wear your usual headphones, system volume fixed once with LT-00 and not changed afterwards. Stimuli: LT-00, LT-01, LT-02, LT-03, LT-04.
* **C2 laptop speakers** - the built-in speakers (the machine default): set the volume again with LT-00 so that the 1 kHz tone is comfortable, then do not change it. Stimuli: LT-00, LT-01, LT-03, LT-04.
* **C3 mono** - headphones or speakers, LT-05 is the mono fold-down of LT-03: compare it with LT-03 (is something missing, hollow or suddenly quiet?). Stimuli: LT-03, LT-05.
* **C4 longer session** - LT-07 is one whole race with music (about 5 min): listen to it twice in a row (10 min) and note when, if ever, you want to turn it down. Stimuli: LT-07.

## Questions per stimulus (1-5, SUBJECTIVE)

* `balance` - Balance: music, engines, effects and crowd stand in a good relation (nothing buried, nothing sticking out)
* `clarity` - Clarity: the cues that matter (flag, collision, final lap) are easy to recognise
* `harshness` - Comfort: nothing is harsh, shrill or tiring (5 = completely comfortable)
* `transitions` - Transitions: music changes and loop points sound natural (5 = I do not notice them)
* `click_or_crackle` - Did you hear a click, crackle or dropout that does not belong to the game? (yes/no, with the time)

## What a result may and may not say

* A rating applies to THIS machine, THIS headphone or speaker and THIS volume; it is not a statement about other hardware.
* The technical numbers of the same recordings (peaks, jumps, mono loss, holes) are measured in `captures.json`; they do not replace a rating and a rating does not replace them.
* An empty field means "not heard", never "fine". `listening_protocol.py summary` lists the unanswered fields.
