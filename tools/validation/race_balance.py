#!/usr/bin/env python3
"""Balance tables from race logs (analytic `tests/competitive_report.lua` or native foundation-probe logs).

Development evidence only: it reads `RIFF_TELEMETRY`, `RIFF_LAPS` and `RIFF_ROUTE_LAPS` lines (see game/core/race/telemetry.lua) from
files named `<track>-<difficulty>-<seed>.log` and prints per-profile, per-difficulty, per-track or per-race tables.

    python3 tools/validation/race_balance.py [--by profile|difficulty|track|race] [--csv out.csv] [--difficulty X] LOGDIR_OR_FILE...
"""
import argparse, collections, csv, glob, os, re, statistics, sys

NAME = re.compile(r'(.+?)-(warm_up|opening_act|headliner|encore|legendary_set)-(\d+)')


def fields(line):
    return dict(re.findall(r'(\w+)=([^\s]+)', line))


def read_race(path):
    """One list of per-driver dicts (with lap times and route laps) for a finished 12-kart race log, else None."""
    rows, laps, routes = {}, {}, {}
    for line in open(path, errors='replace'):
        if 'RIFF_TELEMETRY ' in line:
            row = fields(line); rows[int(row['id'])] = row
        elif 'RIFF_LAPS ' in line:
            row = fields(line); laps[int(row['id'])] = [float(v) for v in row.get('values', '').split(',') if v]
        elif 'RIFF_ROUTE_LAPS ' in line:
            row = fields(line); routes[int(row['id'])] = {int(v) for v in row.get('laps', '').split(',') if v}
    for i, row in rows.items():
        row['lap_times'] = laps.get(i, []); row['route_laps'] = routes.get(i, set())
    return list(rows.values()) if len(rows) == 12 else None


def shape(rows):
    """Race-shape metrics from cumulative lap times: order changes at the line, lead changes, margins and spread."""
    count = min(len(r['lap_times']) for r in rows)
    cumulative = {int(r['id']): [sum(r['lap_times'][:n + 1]) for n in range(count)] for r in rows}
    orders = [sorted(cumulative, key=lambda i: cumulative[i][n]) for n in range(count)]
    swaps = leads = 0
    for n in range(1, count):
        before = {d: p for p, d in enumerate(orders[n - 1])}; after = {d: p for p, d in enumerate(orders[n])}
        ids = list(before)
        swaps += sum(1 for a in range(len(ids)) for b in range(a + 1, len(ids)) if (before[ids[a]] - before[ids[b]]) * (after[ids[a]] - after[ids[b]]) < 0)
        leads += orders[n][0] != orders[n - 1][0]
    finish = sorted(float(r['time']) for r in rows)
    margins = [sorted(cumulative[i][n] for i in cumulative)[1] - min(cumulative[i][n] for i in cumulative) for n in range(count)]
    return dict(margin=finish[1] - finish[0], spread=100 * (finish[-1] - finish[0]) / finish[0], swaps=swaps / max(1, count - 1),
                lead_changes=leads, max_margin=max(margins))


def load(paths, difficulty=None):
    files = []
    for path in paths:
        files += sorted(glob.glob(os.path.join(path, '*.log'))) if os.path.isdir(path) else [path]
    races = []
    for path in files:
        match = NAME.match(os.path.basename(path))
        rows = read_race(path) if match else None
        if rows and (not difficulty or match.group(2) == difficulty):
            races.append((match.group(1), match.group(2), match.group(3), rows))
    return races


def summary(entries):
    """Aggregate (race, row) pairs: results, racecraft, incidents, route use and lap variation."""
    n = len(entries); laps = sum(int(r['laps']) for _, r in entries)
    pos = [int(r['position']) for _, r in entries]
    total = lambda key: sum(int(r.get(key, 0)) for _, r in entries)
    attempts = total('attempts'); passes = total('passes')
    routes = sum(int(r['shortcuts'].split('/')[1]) for _, r in entries)
    jumps = sum(int(r['jumps'].split('/')[1]) for _, r in entries)
    cv = []
    for _, r in entries:                       # main-road variation: flying laps in which no route was entered
        flying = [t for k, t in enumerate(r['lap_times'], 1) if k > 1 and k not in r['route_laps']]
        if len(flying) >= 2: cv.append(100 * statistics.pstdev(flying) / statistics.mean(flying))
    return {'n': n, 'win%': 100 * sum(p == 1 for p in pos) / n, 'pod%': 100 * sum(p <= 3 for p in pos) / n, 'avgpos': statistics.mean(pos),
            'passes': passes / n, 'attempts': attempts / n, 'conv%': 100 * passes / max(1, attempts), 'defences': total('defenses') / n,
            'mist/lap': total('mistakes') / laps, 'severe/lap': total('severe') / laps, 'kart/lap': total('kart_contacts') / laps,
            'wall/lap': total('wall_contacts') / laps, 'impact/lap': total('impacts') / laps, 'start15s': total('start_contacts') / n,
            'route/lap': routes / laps, 'jump/lap': jumps / laps, 'lead%': 100 * sum(float(r['leading']) for _, r in entries) / sum(float(r['time']) for _, r in entries),
            'lap_cv%': statistics.mean(cv) if cv else float('nan')}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('paths', nargs='+'); parser.add_argument('--by', default='profile', choices=['profile', 'difficulty', 'track', 'race'])
    parser.add_argument('--difficulty'); parser.add_argument('--csv')
    args = parser.parse_args()
    races = load(args.paths, args.difficulty)
    if not races: sys.exit('no finished 12-kart race logs found')
    table = []
    if args.by == 'race':
        for track, mode, seed, rows in races:
            s = shape(rows); winner = min(rows, key=lambda r: int(r['position']))['profile']
            table.append({'track': track, 'difficulty': mode, 'seed': seed, 'winner': winner, **{k: round(v, 2) for k, v in s.items()},
                          'passes': sum(int(r['passes']) for r in rows), 'kart_contacts': sum(int(r['kart_contacts']) for r in rows)})
    else:
        groups = collections.defaultdict(list)
        for track, mode, seed, rows in races:
            for row in rows:
                key = {'profile': row['profile'], 'difficulty': mode, 'track': track}[args.by]
                groups[key].append(((track, mode, seed), row))
        for key in sorted(groups, key=lambda k: statistics.mean(int(r['position']) for _, r in groups[k])):
            table.append({args.by: key, **{k: round(v, 2) for k, v in summary(groups[key]).items()}})
    print(len(races), 'races')
    columns = list(table[0])
    print(' '.join(f'{c:>14}' if i else f'{c:36}' for i, c in enumerate(columns)))
    for row in table: print(' '.join(f'{str(row[c]):>14}' if i else f'{str(row[c]):36}' for i, c in enumerate(columns)))
    if args.csv:
        with open(args.csv, 'w', newline='') as out:
            writer = csv.DictWriter(out, columns); writer.writeheader(); writer.writerows(table)


if __name__ == '__main__':
    main()
