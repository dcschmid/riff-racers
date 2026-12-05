#!/usr/bin/env python3
"""Fairness comparison of the shortcuts and jumps of the five demo tracks (Sprint 5 S5-26). Reads only raw measurement files, changes nothing.

  python3 tools/validation/fairness_compare.py census <census file>... [--engine <engine file>...]

census files are the output of `tools/validation/track_elements_probe.lua census ...` (the lines starting `TE CENSUS`, one file may hold many races). engine files are the
output of `tools/validation/cut_probe.py` / `ramp_probe.py` route runs (lines starting `ROUTE ...`). Nothing is estimated: a column without data prints `-`.

Per route and condition (dry / wet / worn tyres at the risk points / worn and wet) over all seeds:
  take rate, success rate with a Wilson 95 % interval, sector time of the road / of a completed route / of a failed route (n-weighted), gain = road - completed, loss = failed - road,
  and the per-seed spread of the gain (a statement about a route is only made when its sign holds in every seed).
Break-even: with a clean gain G and a fault loss L (both seconds against the road), taking the route pays when the success rate p > L / (G + L). It needs no target seconds; it compares
what the route earns with what a failure costs and the success rate the drivers really reach.
"""
import math, re, sys
from collections import defaultdict

TAG = re.compile(r'^TE CENSUS (?P<profile>\w+) (?P<track>\w+) seed=(?P<seed>\d+) w=(?P<w>\d+) (?P<scenario>\S+)(?: wear=(?P<wear>[\d.]+))? (?P<kind>[A-Z_]+)(?::(?P<id>\S+))?(?P<rest>.*)$')
KV = re.compile(r'(\w+)=([^\s\[\]]+)')


def condition(scenario, wear):
    """dry / wet (rain or snow); with a wear fixture `worn@<condition>` and `worn@<condition>+wet`."""
    wet = scenario not in ('-', '')
    if wear:
        return f'worn@{float(wear):.2f}' + ('+wet' if wet else '')
    return 'wet' if wet else 'dry'


def condition_order(cond):
    """dry, wet, then the worn ones from the least to the most worn set."""
    if cond in ('dry', 'wet'):
        return (0 if cond == 'dry' else 1, 0.0, 0)
    base = cond.replace('+wet', '')
    return (2, -float(base.split('@')[1]), 1 if cond.endswith('+wet') else 0)


def wilson(k, n, z=1.96):
    if n == 0:
        return (float('nan'), float('nan'))
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def count_of(body, name):
    """The n of `name=<mean> (n=<count>)` in a census line; 0 when absent."""
    m = re.search(name + r'=\S+ \(n=(\d+)\)', body)
    return int(m.group(1)) if m else 0


def num(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


class Race:
    def __init__(self, key):
        self.key = key
        self.routes = {}      # route id -> dict
        self.ramps = {}       # ramp id -> dict of counters
        self.order = {}
        self.steps = {}       # route id -> dict
        self.places = {}      # route id | road -> dict
        self.flight = {}
        self.entry = {}       # 'route result' -> dict (tyre condition and speed at the entry)
        self.flight_ramp = {}
        self.digest = None
        self.race = {}


def parse_census(paths):
    races = {}
    for path in paths:
        with open(path, errors='replace') as handle:
            text = handle.read().splitlines()
        for line in text:
            if not line.startswith('TE CENSUS'):
                continue
            m = TAG.match(line)
            if not m:
                continue
            g = m.groupdict()
            key = (g['profile'], g['track'], int(g['seed']), int(g['w']), g['scenario'], g['wear'] or '')
            race = races.setdefault(key, Race(key))
            kind, ident, rest = g['kind'], g['id'], g['rest']
            if kind == 'ROUTE':
                rid = rest.split()[0]
                body = rest[len(rid):]
                kv = dict(KV.findall(body))
                fails = re.search(r'failed=(\d+) \[(.*?)\]', body)
                race.routes[rid] = {
                    'enter': int(kv['enter']), 'complete': int(kv['complete']), 'failed': int(fails.group(1)) if fails else 0, 'reasons': fails.group(2) if fails else '',
                    'passages': int(kv['passages']),
                    'road': (num(kv['split_road']), count_of(body, 'split_road')),
                    'done': (num(kv['split_complete']), count_of(body, 'split_complete')),
                    'fail': (num(kv['split_failed']), count_of(body, 'split_failed')),
                    'gain': num(kv['route_gain_s'])}
            elif kind in ('RAMP', 'HAZARD'):
                if kind == 'RAMP':
                    race.ramps[ident.lower()] = {k: int(v) for k, v in KV.findall(rest.replace('landing:', 'landing_')) if v.isdigit()}
            elif kind == 'ORDER':
                race.order = {k: v for k, v in KV.findall(rest)}
            elif kind == 'ORDER_STEP':
                parts = rest.split()
                rid, mode = parts[0], parts[1]
                kv = dict(KV.findall(rest))
                race.steps[(rid, mode)] = {k: num(v) for k, v in kv.items()}
            elif kind == 'ORDER_PLACES':
                parts = rest.split()
                kv = dict(KV.findall(rest))
                race.places[parts[0]] = {k: num(v) for k, v in kv.items()}
            elif kind == 'ENTRY':
                parts = rest.split()
                race.entry[(parts[0], parts[1])] = {k: num(v) for k, v in KV.findall(rest)}
            elif kind == 'FLIGHT':
                race.flight = {k: num(v) for k, v in KV.findall(rest)}
            elif kind == 'FLIGHT_RAMP':
                parts = rest.split()
                race.flight_ramp[parts[0]] = {k: num(v) for k, v in KV.findall(rest)}
            elif kind == 'DIGEST':
                race.digest = rest.split()[0]
            elif kind == 'RACE':
                race.race = {k: v for k, v in KV.findall(rest)}
    return races


def wmean(pairs):
    """n-weighted mean of (mean, n) pairs; None when there is no sample."""
    n = sum(c for v, c in pairs if v is not None and c)
    if not n:
        return None, 0
    return sum(v * c for v, c in pairs if v is not None and c) / n, n


def fmt(v, d=2, sign=False):
    if v is None:
        return '-'
    return (f'{v:+.{d}f}' if sign else f'{v:.{d}f}')


def route_tables(races):
    by = defaultdict(lambda: defaultdict(list))        # (track, route) -> condition -> [(race, data)]
    for key, race in races.items():
        cond = condition(key[4], key[5])
        for rid, data in race.routes.items():
            by[(key[1], rid)][cond].append((key, data))
    lines = []
    head = '| Strecke / Route | Bedingung | Rennen (Seeds) | Durchfahrten | Einfahrten (Quote) | abgeschlossen / gescheitert | Erfolgsquote (95 %-Intervall) | Straße | abgeschlossen | gescheitert | Gewinn | Verlust | Gewinn je Seed (min..max, Seeds > 0) |'
    lines += [head, '|' + '---|' * 13]
    summary = {}
    for (track, rid) in sorted(by, key=lambda x: (['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run'].index(x[0]), x[1])):
        for cond in sorted(by[(track, rid)], key=condition_order):
            rows = by[(track, rid)].get(cond)
            if not rows:
                continue
            passages = sum(d['passages'] for _, d in rows)
            entered = sum(d['complete'] + d['failed'] for _, d in rows)
            done = sum(d['complete'] for _, d in rows)
            failed = sum(d['failed'] for _, d in rows)
            lo, hi = wilson(done, done + failed)
            road, nr = wmean([d['road'] for _, d in rows])
            comp, nc = wmean([d['done'] for _, d in rows])
            fail, nf = wmean([d['fail'] for _, d in rows])
            gain = road - comp if road is not None and comp is not None else None
            loss = fail - road if fail is not None and road is not None else None
            seed_gains = [d['gain'] for _, d in rows if d['gain'] is not None]
            seeds = sorted({k[2] for k, _ in rows})
            spread = f'{min(seed_gains):+.2f}..{max(seed_gains):+.2f} ({sum(1 for g in seed_gains if g > 0)}/{len(seed_gains)})' if seed_gains else '-'
            quote = f'{done / (done + failed) * 100:.1f} % ({lo * 100:.1f}..{hi * 100:.1f})' if done + failed else '-'
            lines.append(f'| `{track}` / `{rid}` | {cond} | {len(rows)} ({",".join(map(str, seeds))}) | {passages} | {entered} ({entered / passages * 100:.0f} %) | {done} / {failed} | {quote} | {fmt(road)} (n={nr}) | {fmt(comp)} (n={nc}) | {fmt(fail)} (n={nf}) | {fmt(gain, 2, True)} | {fmt(loss, 2, True)} | {spread} |')
            summary[(track, rid, cond)] = {'done': done, 'failed': failed, 'gain': gain, 'loss': loss, 'seeds': len(rows), 'seed_gains': seed_gains}
    return lines, summary


ENGINE = re.compile(r'^ROUTE (?:(?P<cond>dry|rain|snow|heavy_rain|heavy_snow) )?(?P<track>\w+) (?P<route>\w+)\s+(?P<scn>\w+)\s*(?:v=(?P<v>\d+))?\s*\| outcome=(?P<outcome>\S+) gate_t=(?P<t>[\d.]+)')


def parse_engine(paths):
    data = {}
    for path in paths:
        cond_file = 'rain' if 'rain' in path.lower() else ('snow' if 'snow' in path.lower() else 'dry')
        with open(path, errors='replace') as handle:
            text = handle.read().splitlines()
        for line in text:
            m = ENGINE.match(line)
            if not m:
                continue
            g = m.groupdict()
            cond = {'heavy_rain': 'rain', 'heavy_snow': 'snow'}.get(g['cond'], g['cond']) if g['cond'] else cond_file
            v = int(g['v']) if g['v'] else 22
            data[(g['track'], g['route'], cond, g['scn'])] = (v, g['outcome'], float(g['t']))
    return data


def engine_table(engine):
    """Per route and condition: the clean gain against the road at the same speed and the cost of every failed scenario."""
    lines = ['| Strecke / Route | Bedingung | Gewinn sauber (Pad 22 m/s gegen Straße) | Szenarien (Auswahl, davon gescheitert) | Verlust gescheitert gegen die Straße bei 22 m/s (kleinster..größter) | Break-even Erfolgsquote L/(G+L) (kleinster..größter Verlust) |', '|' + '---|' * 6]
    out = {}
    keys = sorted({(t, r, c) for (t, r, c, _) in engine}, key=lambda x: (['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run'].index(x[0]), x[1], x[2]))
    for track, route, cond in keys:
        scn = {s: v for (t, r, c, s), v in engine.items() if (t, r, c) == (track, route, cond)}
        roads = {v: t for s, (v, o, t) in scn.items() if s.startswith('road') and not s.startswith('road_')}
        clean = scn.get('pad')
        gain = None
        if clean and 22 in roads and clean[1].startswith('complete'):
            gain = roads[22] - clean[2]
        fails = []
        for s, (v, o, t) in scn.items():
            if o.startswith('failed') and 22 in roads:
                fails.append((t - roads[22], s, o))     # against the safe choice at the cruise speed: a driver who stays on the road arrives at 22 m/s, whatever speed the failed attempt came in at
        fails.sort()
        total = len([s for s in scn if not s.startswith('road')])
        loss_lo = fails[0][0] if fails else None
        loss_hi = fails[-1][0] if fails else None
        be = None
        if gain is not None and gain > 0 and fails:
            be = (max(0.0, loss_lo) / (gain + max(0.0, loss_lo)), max(0.0, loss_hi) / (gain + max(0.0, loss_hi)))
        be_text = f'{be[0] * 100:.0f} %..{be[1] * 100:.0f} %' if be else '-'
        loss_text = f'{loss_lo:+.2f}..{loss_hi:+.2f}' if fails else 'keiner'
        lines.append(f'| `{track}` / `{route}` | {cond} | {fmt(gain, 2, True)} | {total}, davon {len(fails)} | {loss_text} | {be_text} |')
        out[(track, route, cond)] = {'gain': gain, 'loss': (loss_lo, loss_hi), 'fails': fails, 'break_even': be}
    return lines, out


def ramp_tables(races):
    agg = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))   # (track, ramp) -> cond -> counter
    for key, race in races.items():
        cond = condition(key[4], key[5])
        for rid, c in race.ramps.items():
            for k, v in c.items():
                agg[(key[1], rid)][cond][k] += v
    lines = ['| Strecke / Rampe | Bedingung | Abflüge | sauber | perfekt | ohne Landestreifen | perfekt-Quote der Landungen |', '|' + '---|' * 7]
    for (track, rid) in sorted(agg, key=lambda x: (['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run'].index(x[0]), x[1])):
        for cond in sorted(agg[(track, rid)], key=condition_order):
            c = agg[(track, rid)].get(cond)
            if not c:
                continue
            take = c.get('takeoff', 0)
            clean, perfect = c.get('landing_clean', 0), c.get('landing_perfect', 0)
            lines.append(f'| `{track}` / `{rid}` | {cond} | {take} | {clean} | {perfect} | {max(0, take - clean - perfect)} | {(perfect / (clean + perfect) * 100 if clean + perfect else 0):.0f} % |')
    return lines


def integrity(races):
    total = defaultdict(float)
    bad = []
    for key, race in races.items():
        o = race.order
        if not o:
            continue
        for k in ('crossings', 'gate_order_viol', 'gate_multi_viol', 'place_viol', 'rank_viol', 'finish_viol', 'route_event_viol', 'routes_open_at_end', 'enters', 'enter_with_other_next_gate', 'samples'):
            total[k] += float(o.get(k, 0))
        total['races'] += 1
        total['finished'] += float(o.get('finished', 0))
        if any(float(o.get(k, 0)) for k in ('gate_order_viol', 'gate_multi_viol', 'place_viol', 'rank_viol', 'finish_viol', 'route_event_viol', 'enter_with_other_next_gate')):
            bad.append(key)
    return total, bad


def step_tables(races):
    agg = defaultdict(lambda: {'n': 0, 'sum': 0.0, 'max': -1e9, 'min': 1e9, 'gain': 0, 'loss': 0, 'races': 0})
    for key, race in races.items():
        for (rid, mode), s in race.steps.items():
            a = agg[(key[1], rid, mode)]
            n = int(s.get('n') or 0)
            a['n'] += n; a['sum'] += (s.get('mean_m') or 0.0) * n; a['max'] = max(a['max'], s.get('max_m') or 0.0); a['min'] = min(a['min'], s.get('min_m') or 0.0)
            a['gain'] += int(s.get('place_gain') or 0); a['loss'] += int(s.get('place_loss') or 0); a['races'] += 1
    lines = ['| Strecke / Route | Übergang | Fälle | Sprung im Fortschrittswert (Mittel / min..max, m) | davon mit sofortigem Platzgewinn | mit Platzverlust |', '|' + '---|' * 6]
    for (track, rid, mode) in sorted(agg, key=lambda x: (['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run'].index(x[0]), x[1], x[2])):
        a = agg[(track, rid, mode)]
        lines.append(f'| `{track}` / `{rid}` | {mode} | {a["n"]} | {a["sum"] / a["n"]:+.1f} / {a["min"]:+.1f}..{a["max"]:+.1f} | {a["gain"]} ({a["gain"] / a["n"] * 100:.0f} %) | {a["loss"]} |')
    return lines


def places_table(races):
    agg = defaultdict(lambda: {'s': 0.0, 'gain': 0, 'loss': 0})
    for key, race in races.items():
        for rid, p in race.places.items():
            a = agg[(key[1], rid)]
            a['s'] += p.get('seconds') or 0.0; a['gain'] += int(p.get('gain') or 0); a['loss'] += int(p.get('loss') or 0)
    lines = ['| Strecke / Zustand | Fahrer-Sekunden | Platzgewinne je 100 s | Platzverluste je 100 s |', '|' + '---|' * 4]
    for (track, rid) in sorted(agg, key=lambda x: (['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run'].index(x[0]), x[1] != 'road', x[1])):
        a = agg[(track, rid)]
        lines.append(f'| `{track}` / {"Straße" if rid == "road" else "auf `" + rid + "`"} | {a["s"]:.0f} | {a["gain"] / a["s"] * 100:.2f} | {a["loss"] / a["s"] * 100:.2f} |')
    return lines


def entry_table(races):
    """Tyre condition and speed of the kart when it entered a route, by how the route ended (only races that carry ENTRY lines)."""
    agg = defaultdict(lambda: {'n': 0, 'c': 0.0, 'cmin': 9.0, 'v': 0.0, 'vmin': 99.0})
    for key, race in races.items():
        for (rid, result), e in race.entry.items():
            a = agg[(key[1], rid, condition(key[4], key[5]), result)]
            n = int(e['n'])
            a['n'] += n; a['c'] += e['tyre_condition_mean'] * n; a['cmin'] = min(a['cmin'], e['tyre_condition_min']); a['v'] += e['speed_mean'] * n; a['vmin'] = min(a['vmin'], e['speed_min'])
    lines = ['| Strecke / Route | Bedingung | Ausgang | Einfahrten | Reifenzustand beim Einfahren (Mittel / kleinster) | Tempo beim Einfahren (Mittel / kleinstes, m/s) |', '|' + '---|' * 6]
    for (track, rid, cond, result) in sorted(agg, key=lambda x: (['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run'].index(x[0]), x[1], condition_order(x[2]), x[3])):
        a = agg[(track, rid, cond, result)]
        lines.append(f'| `{track}` / `{rid}` | {cond} | {result} | {a["n"]} | {a["c"] / a["n"]:.2f} / {a["cmin"]:.2f} | {a["v"] / a["n"]:.1f} / {a["vmin"]:.1f} |')
    return lines


def flight_table(races):
    agg = defaultdict(lambda: {'ticks': 0, 'max': 0.0, 'bad': 0})
    jumps = 0
    causes = defaultdict(int)
    for key, race in races.items():
        jumps += int(race.flight.get('jumps', 0))
        for name in ('cause_kart_contact', 'cause_wall', 'cause_other'):
            causes[name] += int(race.flight.get(name) or 0)
        for rid, f in race.flight_ramp.items():
            a = agg[(key[1], rid)]
            a['ticks'] += int(f.get('airborne_tick_pairs') or 0); a['max'] = max(a['max'], f.get('max_deviation_m') or 0.0); a['bad'] += int(f.get('over_2cm') or 0)
    lines = ['| Strecke / Rampe | Flugtick-Paare | größte Abweichung von der freien Flugbahn (m) | Abweichungen über 2 cm |', '|' + '---|' * 4]
    for (track, rid) in sorted(agg, key=lambda x: (['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run'].index(x[0]), x[1])):
        a = agg[(track, rid)]
        lines.append(f'| `{track}` / `{rid}` | {a["ticks"]} | {a["max"]:.4f} | {a["bad"]} |')
    return lines, jumps, dict(causes)


def main(argv):
    census, engine_paths, mode = [], [], 'census'
    for a in argv[1:]:
        if a == 'census':
            mode = 'census'
        elif a == '--engine':
            mode = 'engine'
        elif mode == 'census':
            census.append(a)
        else:
            engine_paths.append(a)
    if not census:
        print(__doc__)
        return 2
    races = parse_census(census)
    print(f'# Fairnessvergleich (Rohdaten: {len(census)} Dateien, {len(races)} Rennen)\n')
    lines, _ = route_tables(races)
    print('## Abkürzungen im Rennen (zwölf Fahrer, echte KI), alle Seeds zusammen\n')
    print('\n'.join(lines))
    if engine_paths:
        print('\n## Engine (Pad, 22 m/s): Gewinn sauber und Verlust im Fehler, Break-even\n')
        print('\n'.join(engine_table(parse_engine(engine_paths))[0]))
    print('\n## Rampen\n')
    print('\n'.join(ramp_tables(races)))
    total, bad = integrity(races)
    print('\n## Rennintegrität (Zwölferfeld)\n')
    print(f'Rennen mit Prüfung: {int(total["races"])}; ins Ziel gekommen: {int(total["finished"])} Fahrerplätze; Gate-Überquerungen: {int(total["crossings"])}; Platz-Stichproben: {int(total["samples"])}; Routeneinfahrten: {int(total["enters"])}')
    print(f'Verletzungen: Gate-Reihenfolge {int(total["gate_order_viol"])}, mehrere Gates in einem Tick {int(total["gate_multi_viol"])}, Platzvergabe {int(total["place_viol"])}, Rang gegen Fortschritt {int(total["rank_viol"])}, Zielreihenfolge/Rundenzahl {int(total["finish_viol"])}, Routenereignisse {int(total["route_event_viol"])}, Einfahrt bei anderem nächsten Gate {int(total["enter_with_other_next_gate"])}; Routen offen am Rennende {int(total["routes_open_at_end"])}')
    if bad:
        print('Rennen mit Verletzung: ' + ', '.join(str(k) for k in bad))
    print('\n## Fortschrittswert an Routenübergängen (aus ihm entstehen die Plätze)\n')
    print('\n'.join(step_tables(races)))
    print('\n## Platzwechsel auf der Route gegen auf der Straße\n')
    print('\n'.join(places_table(races)))
    ft, jumps, causes = flight_table(races)
    print(f'\n## Flugbahn (ist ein Sprung unsichtbar korrigiert?), {jumps} Abflüge\n')
    print('\n'.join(ft))
    print(f'\nUrsachen der Abweichungen über 2 cm (nur Rennen mit Zuordnung): Kartkontakt {causes.get("cause_kart_contact", 0)}, Barriere/Korridorwand {causes.get("cause_wall", 0)}, ungeklärt {causes.get("cause_other", 0)}')
    et = entry_table(races)
    if len(et) > 2:
        print('\n## Reifenzustand und Tempo beim Einfahren (Rennen mit ENTRY-Zeilen)\n')
        print('\n'.join(et))
    digests = sorted((k, r.digest) for k, r in races.items() if r.digest)
    print('\n## Fingerabdrücke (DIGEST) der Rennen\n')
    for k, d in digests:
        print(f'{k[0]} {k[1]} seed={k[2]} w={k[3]} {k[4]}{" wear=" + k[5] if k[5] else ""} {d}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
