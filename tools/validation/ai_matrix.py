#!/usr/bin/env python3
"""Development matrix runner and summaries for the competitive AI (analytic harness, `tests/ai_race.lua`).

Not part of ./tools/validate. Evidence goes to build/evidence/calibration/<tag>/ (races.jsonl, summary.md); nothing here ships.

  # run a matrix (races in parallel, one JSON line per race, resumable: finished combinations are skipped)
  python3 tools/validation/ai_matrix.py run --tag before --tracks all --difficulties legendary_set --seeds 731,1907 [--laps 3] [--options ghost] [--workers 12]
  # tables for one or several runs (race quality, drivers, win distribution, ghost results, per track)
  python3 tools/validation/ai_matrix.py summary before [after ...] [--by-driver] [--by-track]
  # side by side comparison of the headline metrics of two runs
  python3 tools/validation/ai_matrix.py compare before after

Races run on LuaJIT (the engine's Lua) through `lupa` (pip install --user lupa), about six times faster than the plain runner with identical
results (checked on a 12-kart race); RIFF_LUA=plain selects tools/validation/run_lua.py instead.

Definitions (all from the race itself, no recorded human data):
  ghost        entrant 1 driven by the same AI code with no random errors: a bracket for a strong human with the shared kart, not a human.
  front pace   mean flying lap (laps 2..n) of the three fastest finishers other than the ghost.
  delta/lap    ghost mean flying lap minus front pace (negative: the ghost is faster).
  position gains / lead changes are sampled every 0.25 s of race time; "gap" is the arrival gap between the first two at every gate.
"""
import argparse, collections, concurrent.futures as cf, json, os, shutil, statistics as st, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RIVALRY = ['incidents', 'incidents_ordinary', 'incidents_meaningful', 'incidents_severe', 'incidents_ambiguous', 'grudges', 'escalations', 'heated', 'resolutions', 'mutual',
           'revenge_attempts', 'revenge_defences', 'hazard_pressure', 'hazard_hits', 'hazard_yields']
TRACKS = ['iron_chorus', 'razorline_riot', 'machine_reign', 'cathedral_of_ash', 'frostfire_run']
LEVELS = ['warm_up', 'opening_act', 'headliner', 'encore', 'legendary_set']
OUT = Path(os.environ.get('CAL_OUT') or ROOT / 'build' / 'evidence' / 'calibration')


def combos(args):
    tracks = TRACKS if args.tracks == 'all' else args.tracks.split(',')
    levels = LEVELS if args.difficulties == 'all' else args.difficulties.split(',')
    seeds = [int(s) for s in args.seeds.split(',')]
    for track in tracks:
        for level in levels:
            for seed in seeds:
                yield track, level, seed


def one(job):
    track, level, seed, laps, options, tree = job
    runner = 'run_lua.py' if os.environ.get('RIFF_LUA') == 'plain' else 'run_luajit.py'
    cmd = [sys.executable, str(tree / 'tools/validation' / runner), 'tests/ai_race.lua', track, level, str(seed), str(laps or '-'), options]
    out = subprocess.run(cmd, cwd=tree, capture_output=True, text=True)
    for line in out.stdout.splitlines():
        if line.startswith('AIRACE '):
            return json.loads(line[7:])
    return {'v': 1, 'track': track, 'difficulty': level, 'seed': seed, 'error': (out.stdout + out.stderr)[-400:]}


def load(tag):
    path = OUT / tag / 'races.jsonl'
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []


def key(r):
    return (r['track'], r['difficulty'], r['seed'], r.get('options', ''))


def run(args):
    folder = OUT / args.tag
    folder.mkdir(parents=True, exist_ok=True)
    done = {key(r) for r in load(args.tag) if 'error' not in r}
    # The race code is copied first: editing game/ or tests/ while a long matrix runs must not leak into races that start later.
    tree = folder / 'tree'
    if tree.exists():
        shutil.rmtree(tree)
    for part in ('game', 'tests'):
        shutil.copytree(ROOT / part, tree / part, ignore=shutil.ignore_patterns('__pycache__'))
    (tree / 'tools').mkdir()
    shutil.copytree(ROOT / 'tools/validation', tree / 'tools/validation', ignore=shutil.ignore_patterns('__pycache__'))
    jobs = [(t, l, s, args.laps, args.options, tree) for t, l, s in combos(args) if (t, l, s, args.options) not in done]
    print(f'{len(jobs)} races to run, {len(done)} already in {folder}', flush=True)
    began = time.time()
    with open(folder / 'races.jsonl', 'a') as f, cf.ThreadPoolExecutor(args.workers) as pool:
        futures = {pool.submit(one, j): j for j in jobs}
        for n, fut in enumerate(cf.as_completed(futures), 1):
            r = fut.result()
            r['options'] = futures[fut][4]
            f.write(json.dumps(r, separators=(',', ':')) + '\n'); f.flush()
            tag = 'ERROR ' + r.get('error', '')[-120:] if 'error' in r else f"winner={r['winner']} margin={r['metrics']['winner_margin']:.1f}"
            print(f"[{n}/{len(jobs)} {time.time() - began:.0f}s] {r['track']} {r['difficulty']} {r['seed']} {tag}", flush=True)


def flying(d):
    laps = d['lap_times'][1:] or d['lap_times']
    return sum(laps) / len(laps) if laps else 0


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else 0


def table(rows, header):
    widths = [max(len(str(h)), *(len(str(r[i])) for r in rows)) if rows else len(str(h)) for i, h in enumerate(header)]
    line = lambda r: '| ' + ' | '.join(str(c).ljust(w) for c, w in zip(r, widths)) + ' |'
    return '\n'.join([line(header), '|' + '|'.join('-' * (w + 2) for w in widths) + '|'] + [line(r) for r in rows])


def headline(races):
    """Key metrics of a set of races (one dict of floats)."""
    ok = [r for r in races if r.get('finished')]
    if not ok:
        return {}
    ghosts = [r for r in ok if r.get('ghost')]
    m = collections.defaultdict(list)
    for r in ok:
        x = r['metrics']; ds = r['drivers']; laps = r['laps'] * len(ds)
        for k in ('position_gains', 'lead_changes', 'p1p2_avg', 'p1p2_max', 'winner_margin', 'spread'):
            m[k].append(x[k])
        m['contacts_per_lap'].append(x['kart_contacts'] / laps)
        m['walls_per_lap'].append(max(x['wall_contacts'], sum(d.get('walls', 0) for d in ds)) / laps)
        m['mistakes_per_lap'].append(x['mistakes'] / laps)
        m['shortcuts_per_lap'].append(x['shortcut_ok'] / laps)
        m['passes'].append(x['passes']); m['attempts'].append(x['attempts']); m['resets'].append(x['resets'])
        m['hard_walls'].append(x['hard_walls'])
        for k in RIVALRY:
            m[k].append(x.get(k, 0))
        m['start_contacts'].append(x.get('start_contacts', 0))
        for k in ('tight_share', 'chain_avg', 'train_share'):
            if k in x:
                m[k].append(x[k])
        ai = [d for d in ds if not (r.get('ghost') and d['entrant'] == 1)]
        front = sorted(ai, key=lambda d: d['position'])[:3]
        m['front_pace'].append(mean([flying(d) for d in front]))
        m['field_pace'].append(mean([flying(d) for d in ai]))
        m['best_ai_lap'].append(min(d['best'] for d in ai if d['best']))
    out = {k: mean(v) for k, v in m.items()}
    out['races'] = len(ok)
    if ghosts:
        g = [(r, r['drivers'][0]) for r in ghosts]
        out['ghost_pace'] = mean([flying(d) for _, d in g])
        out['ghost_best'] = mean([d['best'] for _, d in g])
        out['ghost_delta_lap'] = mean([flying(d) - mean([flying(a) for a in sorted(r['drivers'][1:], key=lambda a: a['position'])[:3]]) for r, d in g])
        out['ghost_win'] = sum(1 for r, _ in g if r['ghost_position'] == 1) / len(g)
        out['ghost_podium'] = sum(1 for r, _ in g if r['ghost_position'] <= 3) / len(g)
        out['ghost_pos_mean'] = mean([r['ghost_position'] for r, _ in g])
        out['ghost_gap'] = mean([r['ghost_gap'] for r, _ in g])
    return out


def fmt(v, d=2):
    return '-' if v is None else (f'{v:.{d}f}' if isinstance(v, float) else str(v))


def summary_one(tag, races, by_driver, by_track):
    ok = [r for r in races if r.get('finished')]
    bad = [r for r in races if not r.get('finished')]
    lines = [f'## {tag}: {len(ok)} finished races' + (f', {len(bad)} NOT finished/errored' if bad else '')]
    rows = []
    for level in LEVELS:
        sel = [r for r in ok if r['difficulty'] == level]
        if not sel:
            continue
        h = headline(sel)
        rows.append([level, h['races'], fmt(h['front_pace']), fmt(h['field_pace']), fmt(h['best_ai_lap']),
                     fmt(h.get('ghost_pace')), fmt(h.get('ghost_delta_lap')), fmt(h.get('ghost_best')),
                     f"{h['ghost_pos_mean']:.1f} / {h['ghost_win'] * 100:.0f}% / {h['ghost_podium'] * 100:.0f}%" if 'ghost_win' in h else '-',
                     fmt(h['p1p2_avg'], 1), fmt(h['winner_margin'], 1), fmt(h['spread'], 1), fmt(h['position_gains'], 0), fmt(h['lead_changes'], 1),
                     fmt(h['contacts_per_lap'], 3), fmt(h['walls_per_lap'], 3), fmt(h['mistakes_per_lap'], 2), fmt(h['shortcuts_per_lap'], 2), fmt(h['resets'], 1), fmt(h.get('tight_share', 0) * 100, 0) + '%', fmt(h.get('chain_avg', 0), 1), fmt(h.get('start_contacts', 0), 1)])
    lines.append(table(rows, ['difficulty', 'races', 'front AI lap', 'field lap', 'best AI lap', 'ghost lap', 'ghost-front /lap', 'ghost best', 'ghost pos/win/podium',
                              'P1-P2 gap', 'win margin', 'spread', 'pos gains', 'lead chg', 'kart ct/lap', 'wall ct/lap', 'mistakes/lap', 'routes/lap', 'resets', 'tight', 'chain', 'start ct']))
    rows = []
    for level in LEVELS:
        sel = [r for r in ok if r['difficulty'] == level]
        if sel:
            h = headline(sel)
            rows.append([level, h['races']] + [fmt(h[k], 2) for k in RIVALRY])
    if rows and any(float(c) for r in rows for c in r[2:]):
        lines += ['', '### rivalry and hazards (per race)', table(rows, ['difficulty', 'races'] + ['incidents', 'ordinary', 'meaningful', 'severe', 'ambiguous', 'grudges', 'escalations', 'heated', 'resolved', 'mutual',
                                                                                            'revenge att', 'revenge def', 'hazard pressure', 'hazard hits', 'hazard waits'])]
    if by_track:
        rows = []
        for track in TRACKS:
            for level in LEVELS:
                sel = [r for r in ok if r['track'] == track and r['difficulty'] == level]
                if not sel:
                    continue
                h = headline(sel)
                rows.append([track, level, h['races'], fmt(h['front_pace']), fmt(h['field_pace']), fmt(h.get('ghost_pace')), fmt(h.get('ghost_delta_lap')),
                             f"{h['ghost_pos_mean']:.1f}" if 'ghost_win' in h else '-', fmt(h['winner_margin'], 1), fmt(h['lead_changes'], 1), fmt(h['contacts_per_lap'], 3), fmt(h['resets'], 1)])
        lines += ['', '### per track', table(rows, ['track', 'difficulty', 'races', 'front lap', 'field lap', 'ghost lap', 'ghost-front', 'ghost pos', 'win margin', 'lead chg', 'kart ct/lap', 'resets'])]
    # Driver table over AI entrants (ghost excluded), all selected races.
    stats = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in ok:
        n = r['laps']
        for d in r['drivers']:
            if r.get('ghost') and d['entrant'] == 1:
                continue
            s = stats[d['profile']]
            s['pos'].append(d['position']); s['win'].append(1 if d['position'] == 1 else 0); s['pod'].append(1 if d['position'] <= 3 else 0)
            s['clean'].append(d['median_clean']); s['mean'].append(d['mean'])
            laps = d['lap_times'][1:]
            if len(laps) > 2:
                s['std'].append(st.pstdev(laps) / (sum(laps) / len(laps)) * 100)
            s['att'].append(d['attempts'] / n); s['pass'].append(d['passes'] / n); s['abort'].append(d['aborted'] / n); s['def'].append(d['defenses'] / n)
            s['kc'].append(d['kart_contacts'] / n); s['wc'].append(max(d['wall_contacts'], d.get('walls', 0)) / n); s['hit'].append(d['impacts'] / n)
            s['mist'].append(d['mistakes'] / n); s['sev'].append(d['severe'] / n); s['route'].append(d['route_laps'] / n); s['jump'].append(d['jump_att'] / n)
            s['drift'].append(d['drift_boosts'] / n); s['boost'].append(d['boost_share']); s['rec'].append(d['recoveries'] / n); s['gain'].append(d['gains'])
            s['lead'].append(d['time_leading'] / max(1, d['time']))
            if 'lap1_gain' in d:
                s['lap1'].append(d['lap1_gain']); s['final'].append(d['final_gain'])
            s['grudge'].append(d.get('grudges', 0)); s['rv_att'].append(d.get('revenge_attempts', 0)); s['rv_def'].append(d.get('revenge_defences', 0))
            s['caused'].append(d.get('as_offender', 0)); s['suffered'].append(d.get('as_victim', 0)); s['hazhit'].append(d.get('hazard_hits', 0))
            s['hazyield'].append(d.get('hazard_yields', 0)); s['hazpress'].append(d.get('hazard_pressure', 0))
    if stats:
        field_clean = mean([mean(s['clean']) for s in stats.values()])
        rows = []
        for name in sorted(stats, key=lambda k: mean(stats[k]['pos'])):
            s = stats[name]
            rows.append([name, len(s['pos']), fmt(mean(s['pos']), 1), f"{mean(s['win']) * 100:.0f}%", f"{mean(s['pod']) * 100:.0f}%", fmt(mean(s['clean']) / field_clean * 100 - 100, 2) + '%',
                         fmt(mean(s['std']), 2) + '%', fmt(mean(s['att']), 2), fmt(mean(s['pass']), 2), fmt(mean(s['abort']), 2), fmt(mean(s['def']), 2), fmt(mean(s['kc']), 3), fmt(mean(s['wc']), 3), fmt(mean(s['mist']), 2),
                         fmt(mean(s['sev']), 3), fmt(mean(s['route']), 2), fmt(mean(s['jump']), 2), fmt(mean(s['drift']), 1), fmt(mean(s['boost']), 2), fmt(mean(s['rec']), 3), fmt(mean(s['lap1']), 2), fmt(mean(s['final']), 2)])
        lines += ['', '### drivers (AI entrants; per lap unless noted; clean lap = median clean lap vs the field mean)',
                  table(rows, ['driver', 'n', 'finish', 'wins', 'podium', 'clean lap', 'lap std', 'att', 'pass', 'abort', 'defend', 'kart ct', 'wall ct', 'mistake', 'severe', 'route', 'jump', 'drift bst', 'boost', 'recov', 'lap1 gain', 'last-lap gain'])]
        rows = []
        for name in sorted(stats):
            s2 = stats[name]
            rows.append([name, len(s2['pos']), fmt(mean(s2['grudge']), 2), fmt(mean(s2['rv_att']), 2), fmt(mean(s2['rv_def']), 2), fmt(mean(s2['caused']), 2), fmt(mean(s2['suffered']), 2),
                         fmt(mean(s2['hazhit']), 2), fmt(mean(s2['hazyield']), 2), fmt(mean(s2['hazpress']), 3)])
        if any(mean(stats[n]['rv_att']) or mean(stats[n]['grudge']) for n in stats):
            lines += ['', '### drivers: rivalry (per race)', table(rows, ['driver', 'n', 'grudges formed', 'attacks on a rival', 'defences vs a rival', 'incidents caused', 'incidents suffered', 'hazard hits', 'hazard waits', 'hazard pressure'])]
        wins = collections.Counter(r['winner'] for r in ok)
        lines += ['', '### winners: ' + ', '.join(f'{k} {v}' for k, v in wins.most_common())]
    if by_driver:
        rows = []
        for r in ok:
            for d in r['drivers']:
                rows.append([r['track'], r['difficulty'], r['seed'], d['position'], d['profile'], d['kart'], fmt(d['time'], 1), fmt(d['best'], 2), fmt(d['median_clean'], 2), d['attempts'], d['passes'], d['kart_contacts'], d['wall_contacts'], d['mistakes'], d['route_laps']])
        lines += ['', '### every finisher', table(rows, ['track', 'level', 'seed', 'pos', 'driver', 'kart', 'time', 'best', 'clean', 'att', 'pass', 'kc', 'wc', 'mist', 'route'])]
    if bad:
        lines += ['', '### unfinished / errors'] + [f"- {r['track']} {r['difficulty']} {r['seed']}: {r.get('error', 'not finished')[-160:]!r}" for r in bad]
    return '\n'.join(lines)


def summary(args):
    for tag in args.tags:
        races = [r for r in load(tag) if not args.difficulty or r['difficulty'] in args.difficulty.split(',')]
        text = summary_one(tag, races, args.by_driver, args.by_track)
        (OUT / tag).mkdir(parents=True, exist_ok=True)
        (OUT / tag / 'summary.md').write_text(text + '\n')
        print(text + '\n')


def compare(args):
    a, b = (headline([r for r in load(t) if r.get('finished')]) for t in args.tags)
    names = [('front_pace', 'front AI mean flying lap (s)'), ('field_pace', 'field mean flying lap (s)'), ('best_ai_lap', 'best AI lap (s)'), ('ghost_pace', 'ghost mean lap (s)'),
             ('ghost_delta_lap', 'ghost - front, per lap (s)'), ('ghost_pos_mean', 'ghost mean finish'), ('ghost_win', 'ghost win rate'), ('winner_margin', 'winner margin (s)'),
             ('p1p2_avg', 'avg P1-P2 gap (s)'), ('position_gains', 'position gains / race'), ('lead_changes', 'lead changes / race'), ('contacts_per_lap', 'kart contacts / driver-lap'),
             ('walls_per_lap', 'wall contacts / driver-lap'), ('mistakes_per_lap', 'mistakes / driver-lap'), ('shortcuts_per_lap', 'shortcuts / driver-lap'), ('resets', 'hard resets / race'),
             ('hazard_hits', 'hazard hits / race'), ('grudges', 'grudges formed / race'), ('revenge_attempts', 'attacks on a rival / race'), ('incidents', 'incident episodes / race')]
    rows = [[label, fmt(a.get(k), 3), fmt(b.get(k), 3), fmt((b.get(k) or 0) - (a.get(k) or 0), 3) if k in a and k in b else '-'] for k, label in names if k in a or k in b]
    print(table(rows, ['metric', args.tags[0], args.tags[1], 'change']))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--tag', required=True); r.add_argument('--tracks', default='all'); r.add_argument('--difficulties', default='legendary_set')
    r.add_argument('--seeds', default='731'); r.add_argument('--laps', type=int, default=0); r.add_argument('--options', default=''); r.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 4) - 2))
    s = sub.add_parser('summary'); s.add_argument('tags', nargs='+'); s.add_argument('--difficulty', default=''); s.add_argument('--by-driver', action='store_true'); s.add_argument('--by-track', action='store_true')
    c = sub.add_parser('compare'); c.add_argument('tags', nargs=2)
    args = p.parse_args()
    {'run': run, 'summary': summary, 'compare': compare}[args.cmd](args)


if __name__ == '__main__':
    main()
