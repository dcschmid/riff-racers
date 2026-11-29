#!/usr/bin/env python3
"""S4-31: the music of the presentation (menu, results, podium, champion, championship hub, garage, Riff Rewind) and the three stingers, measured on the files that ship, next to the five race songs.

  presentation_music.py [--write]     prints (and with --write stores in docs/engineering/audio-sprint-4/presentation-music.json) per cue: length, K-weighted loudness (BS.1770, ungated), integrated
                                      LUFS and true peak (ffmpeg ebur128), the level jump at the loop seam of a loop, how the end of a one-shot sounds, and what the cue is at runtime (gain, loop)
What it does not do: judge the music. These cues are `Provisional local ACE-Step; human review pending` in music.json; a number cannot approve them.
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kweight  # noqa: E402
import music_measure as mm  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/engineering/audio-sprint-4/presentation-music.json'
CUES = {'menu_main': .65, 'results_main': .65, 'global_podium': .65, 'global_champion': .65, 'global_championship': .65, 'global_garage': .65, 'global_riff_rewind': .65,
        'victory_sting': .65, 'new_record_sting': .65, 'reward_unlock_sting': .65}


def measure():
    music = json.loads((ROOT / 'game/content/audio/music.json').read_text())
    out = {}
    names = list(CUES) + [t['continuous'] for t in music['tracks'].values()]
    for name in names:
        cue = music['cues'][name]
        path = ROOT / cue['asset'].lstrip('/')
        x, rate = sf.read(str(path))
        mono = x.mean(axis=1) if x.ndim > 1 else x
        p = kweight.power(x, rate)
        m = mm.measure(str(path), loop=cue['loop'])
        entry = {'file': path.name, 'seconds': round(len(mono) / rate, 2), 'loop': cue['loop'], 'notes': cue.get('notes', '')[:80], 'k_lufs': round(float(kweight.lufs(p)), 1),
                 'lufs': m.get('integrated_lufs'), 'true_peak_db': m.get('true_peak_dbtp'), 'lra_lu': m.get('lra_lu'), 'runtime_gain': CUES.get(name, .8)}
        if cue['loop']:
            entry['seam_jump_db'] = m['loop_seam']['level_jump_db']
        else:
            entry['ending'] = m['ending']['kind']
        # the opening: the level of the first 8 s in 2-s blocks against the body of the piece (the median of 2-s blocks from 20 s to 50 s, or of the whole file when it is shorter)
        h = int(2 * rate)
        blocks = [kweight.lufs(p[a:a + h]) for a in range(0, len(p) - h, h)]
        body = float(np.median(blocks[10:25] if len(blocks) > 25 else blocks))
        entry['opening_vs_body_db'] = [round(b_ - body, 1) for b_ in blocks[:4]]
        # the last two seconds against the body: a one-shot that is cut at the end of its file is a click
        tail = mono[-int(.25 * rate):]
        entry['last_250ms_rms_db'] = round(10 * np.log10(float(np.mean(tail ** 2)) + 1e-12), 1)
        out[name] = entry
    return out


if __name__ == '__main__':
    result = measure()
    for k, v in result.items():
        print(k, json.dumps(v))
    if '--write' in sys.argv:
        OUT.write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
