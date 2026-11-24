#!/usr/bin/env python3
"""S4-15: cut the recorded FIELD of a real twelve-driver race out of an engine log into the replay fixture tests/fixtures/audio_field_engine_iron_chorus.csv.

The log comes from `RIFF_AUDIO_STATE=1 ./tools/defold audio-smoke` (the dev recorder of game/core/audio/session.lua): every 50 ms one AUDIO_LISTENER line (the player's kart and the real
chase camera) and one AUDIO_OPP line for each rival within 42 m. The window is cut by the recorder's own clock (t = 0 is the first audio frame of the race: the intro and the countdown are in it).
Nothing is modified or filtered, rows are copied as they were logged; the first lines tell where they come from and how many rows to expect.

usage: field_fixture.py LOG --from SECONDS --to SECONDS [--out FILE] [--note TEXT]
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / 'tests/fixtures/audio_field_engine_iron_chorus.csv'
LINE = re.compile(r'(AUDIO_LISTENER|AUDIO_OPP) ([-0-9.,e+]+)')


def cut(log_text, start, end):
    """The listener rows and rival rows of [start, end), each rival row after the listener row of its tick."""
    listeners, rivals = [], {}
    for kind, payload in LINE.findall(log_text):
        fields = payload.split(',')
        t = float(fields[0])
        if not start <= t < end:
            continue
        if kind == 'AUDIO_LISTENER':
            listeners.append((t, fields))
        else:
            rivals.setdefault(t, []).append(fields)
    rows, rival_rows = [], 0
    for t, fields in listeners:
        rows.append('L,' + ','.join(fields))
        for rival in rivals.get(t, []):
            rows.append('O,' + ','.join(rival))
            rival_rows += 1
    return rows, len(listeners), rival_rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('log')
    parser.add_argument('--from', dest='start', type=float, required=True)
    parser.add_argument('--to', dest='end', type=float, required=True)
    parser.add_argument('--out', default=str(DEFAULT))
    parser.add_argument('--note', default='')
    args = parser.parse_args(argv)
    text = Path(args.log).read_text(errors='replace')
    rows, listener_rows, rival_rows = cut(text, args.start, args.end)
    if listener_rows < 100:
        sys.exit('the window holds %d listener rows: wrong window or a log without RIFF_AUDIO_STATE=1' % listener_rows)
    header = [
        '# S4-15 recorded field (real engine): the real chase camera and every rival within 42 m, twelve drivers, Defold 1.14.1, Bullet 3D, Iron Chorus, AI-driven ./tools/defold audio-smoke with '
        'RIFF_AUDIO_STATE=1 (racing.audio_state=1), 20 Hz, t = %g..%g s of the audio clock (t = 0: the first audio frame of the race, the intro and the countdown included), unprocessed. %s'
        % (args.start, args.end, args.note),
        '# expect listener_rows=%d rival_rows=%d' % (listener_rows, rival_rows),
        '# columns L: kind,t,kart_x,kart_z,kart_yaw,camera_x,camera_y,camera_z,quat_x,quat_y,quat_z,quat_w   columns O: kind,t,id,x,z,vx,vz',
    ]
    Path(args.out).write_text('\n'.join(header + rows) + '\n')
    print('wrote', args.out, 'listener_rows=%d rival_rows=%d' % (listener_rows, rival_rows))


if __name__ == '__main__':
    main()
