#!/usr/bin/env python3
"""Compare a human's recorded race (RIFF_HUMAN lines) with the AI reference ("ghost") on the same track. Development evidence, not shipped.

Record: run a dev build with `racing.record_pace=1` (`./tools/defold run --boot race --record-pace --difficulty legendary_set --track iron_chorus --race-seed 918273`, or add the
config to the engine arguments of any probe); the game prints one `RIFF_HUMAN {json}` line per finished human entrant. Save the game output to a file, then:

    python3 tools/validation/human_vs_ai.py game.log [more.log ...] [--laps 6]

Per race it prints: your mean flying lap against the ghost's solo lap on the same track (the percentage is your "H": how far a strong
imperfect human sits behind the toolbox-complete reference), best lap, segment-by-segment deltas (the eight equal gate groups of a lap,
where the time goes), and what the ghost does with the shared kart that you did not (shortcut laps, drift boosts per lap, boost share).
The ghost is the same AI code with every capability at its maximum and no random errors; it is a reference, not a recording of anyone.
"""
import argparse, collections, json, re, subprocess, sys, statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_cache = {}


def ghost(track, laps, kart):
    key = (track, laps, kart)
    if key not in _cache:
        options = 'ghost,solo' if kart in (None, 'hard_rock_kart') else f'ghost:nia_solara:{kart},solo'
        out = subprocess.run([sys.executable, str(ROOT / 'tools/validation/run_luajit.py'), 'tests/ai_race.lua', track, 'legendary_set', '731', str(laps), options],
                             cwd=ROOT, capture_output=True, text=True).stdout
        m = re.search(r'AIRACE (.*)', out)
        if not m:
            raise SystemExit(f'ghost run failed for {track}: {out[-300:]}')
        _cache[key] = json.loads(m.group(1))['drivers'][0]
    return _cache[key]


def flying(d):
    laps = d['lap_times'][1:]
    return sum(laps) / len(laps) if laps else d['lap_times'][0]


def main():
    p = argparse.ArgumentParser()
    p.add_argument('logs', nargs='+')
    p.add_argument('--laps', type=int, default=6, help='laps of the ghost reference run')
    args = p.parse_args()
    rows = []
    for path in args.logs:
        for line in Path(path).read_text(errors='replace').splitlines():
            m = re.search(r'RIFF_HUMAN (\{.*\})', line)
            if m:
                rows.append(json.loads(m.group(1)))
    if not rows:
        raise SystemExit('no RIFF_HUMAN lines found (start the game with racing.record_pace=1 in a dev build)')
    by_track = collections.defaultdict(list)
    for r in rows:
        g = ghost(r['track'], args.laps, r['kart'])
        lt = r['lap_times']
        mean = sum(lt[1:]) / len(lt[1:]) if len(lt) > 1 else lt[0]
        h = (mean / flying(g) - 1) * 100
        by_track[r['track']].append(h)
        print(f"\n{r['track']}  {r['difficulty']}  seed {r['seed']}  {r['laps']} laps  {r['driver']} on {r['kart']}  finished P{r['position']} in {r['finish']:.1f}s")
        print(f"  laps      {', '.join(f'{v:.2f}' for v in lt)}")
        print(f"  flying    you {mean:.2f}s   ghost {flying(g):.2f}s   -> you are {h:+.2f}% from the reference   (best lap you {r['best']:.2f}s, ghost {g['best']:.2f}s)")
        seg = [a - b for a, b in zip(r['segments'], g['segments'])]
        if seg:
            worst = sorted(range(len(seg)), key=lambda i: -seg[i])[:3]
            print('  segments  ' + '  '.join(f'S{i + 1}:{d:+.2f}' for i, d in enumerate(seg)) + f"   (biggest losses: {', '.join('S' + str(i + 1) for i in worst)})")
        n = max(1, r['laps'])
        print(f"  you       shortcuts on {r['route_laps']}/{n} laps, drift boosts {r['drift_boosts']} (tier 1/2/3), Remix {r['remix']}, pads {r['pads']}, boosted {r['boost_share'] * 100:.0f}% of the time, "
              f"drifting {r['drift_share'] * 100:.0f}%, walls {r['walls']} ({r['hard_walls']} hard), resets {r['resets']}")
        gl = g['lap_times']
        gn = max(1, len(gl))
        print(f"  ghost     shortcuts on {g['route_laps']}/{gn} laps, drift boosts {g['drift_boosts'] / gn:.1f}/lap ({g['tier3'] / gn:.1f} tier-3), Remix {g['remix'] / gn:.1f}/lap, boosted {g['boost_share'] * 100:.0f}%, drifting {g['drift_share'] * 100:.0f}%")
    print('\nSummary (your pace against the reference; 0% would be the reference itself):')
    for t, hs in by_track.items():
        print(f'  {t:18s} {st.mean(hs):+.2f}%  over {len(hs)} race(s)')


if __name__ == '__main__':
    main()
