#!/usr/bin/env python3
"""S5-31: natural race variation. Tables from the raw lines of tools/validation/difficulty_matrix_probe.lua (`DM` lines) and tools/validation/variation_events_probe.lua (`VE` lines).

    python3 tools/validation/variation_report.py <raw file> [<raw file> ...]

Raw files hold `### <name>` headers followed by the lines of one race; the file kind is told by the line prefix. Only races typed `slot=ai` (all twelve karts driven alike) count for the
spread over seeds, unless a table says otherwise. Everything printed is computed from those lines; a cell without data prints `NOT TESTED`, a number the data cannot give prints `-`.
Nothing is estimated and no random number is drawn.
"""
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from itertools import combinations

sys.path.insert(0, __import__('os').path.dirname(__file__))
import difficulty_matrix_report as dm  # noqa: E402  (the DM parser of S5-27..S5-29 is the one source for the DM lines)

KV = re.compile(r'(\w+)=(\S+)')
VE = re.compile(r'^VE (RACE|OVT|EVT|RIV|LAPPOS) (\w+) (\w+) (\d+) (\d+) (\S+)(?: #(\d+))?(?: (.*))?$')


def f(v, digits=1, plus=False):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return '-'
    return f'{v:+.{digits}f}' if plus else f'{v:.{digits}f}'


def median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def spearman(a, b):
    """Rank correlation of two equally long lists of numbers (no ties handling beyond average ranks)."""
    def ranks(xs):
        order = sorted(range(len(xs)), key=lambda i: xs[i])
        r = [0.0] * len(xs)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    ra, rb = ranks(a), ranks(b)
    n = len(a)
    if n < 3:
        return None
    ma, mb = sum(ra) / n, sum(rb) / n
    va = sum((x - ma) ** 2 for x in ra)
    vb = sum((y - mb) ** 2 for y in rb)
    if va == 0 or vb == 0:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / math.sqrt(va * vb)


def eta_squared(groups):
    """Share of the variance of a number explained by a grouping (between-group sum of squares / total)."""
    values = [v for g in groups.values() for v in g]
    if len(values) < 3:
        return None
    mean = sum(values) / len(values)
    total = sum((v - mean) ** 2 for v in values)
    if total == 0:
        return None
    between = sum(len(g) * ((sum(g) / len(g)) - mean) ** 2 for g in groups.values())
    return between / total


def r_squared(xs, ys):
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sx = sum((x - mx) ** 2 for x in xs)
    sy = sum((y - my) ** 2 for y in ys)
    if sx == 0 or sy == 0:
        return None
    return (sum((x - mx) * (y - my) for x, y in zip(xs, ys)) ** 2) / (sx * sy)


class Events:
    def __init__(self, key):
        self.key = key
        self.fields, self.ovt, self.evt, self.riv, self.lappos = {}, [], {}, {}, {}


def parse_events(paths):
    races = {}
    for path in paths:
        with open(path) as handle:
            for line in handle:
                m = VE.match(line.rstrip('\n'))
                if not m:
                    continue
                kind, profile, track, seed, wseed, scenario, driver, rest = m.groups()
                key = (profile, track, int(seed), int(wseed), scenario)
                race = races.setdefault(key, Events(key))
                data = {k: dm.num(v) for k, v in KV.findall(rest or '')}
                if kind == 'RACE':
                    race.fields = data
                elif kind == 'OVT':
                    race.ovt.append(dict(KV.findall(rest or '')))
                elif kind == 'EVT':
                    race.evt = data
                elif kind == 'RIV':
                    race.riv = data
                elif kind == 'LAPPOS':
                    race.lappos[int(driver)] = ([int(x) for x in rest.split()[-1].split(',') if x.isdigit()] if rest else [])
    return races


def ai_races(races):
    """The races with every kart driven alike (slot 1 takes the AI decisions) and the shipped pack pace."""
    return [r for r in races.values() if r.slot == 'ai' and r.pack == 'shipped' and r.human == '-' and len(r.finishers) == int(r.fields.get('drivers', 12))]


def group(races):
    out = defaultdict(list)
    for r in races:
        out[(r.profile, 'dry' if r.scenario == '-' else r.scenario)].append(r)
    return out


def order_of(race):
    return [d['driver'] for d in race.finishers]


# ---- 1. reproducibility ------------------------------------------------------------------------------------------------------------------------------------------
def repeat_table(paths):
    """Races that appear in more than one raw file (the same race run again, in another package): how many, and whether the fingerprints agree."""
    seen = defaultdict(list)
    for path in paths:
        for key, race in dm.parse([path]).items():
            if race.digest:
                seen[key].append(race.digest)
    repeated = {k: v for k, v in seen.items() if len(v) > 1}
    return repeated, [k for k, v in repeated.items() if len(set(v)) > 1]


# ---- 2. the spread over seeds -------------------------------------------------------------------------------------------------------------------------------------
def spread_table(races):
    lines = ['| Profil | Wetter | Strecke | Saaten | verschiedene Sieger | häufigster Sieger (Anteil) | verschiedene Podien | Sieger-Zeit Streuung (Variationskoeffizient %) | Abstand 1.–2. (s, Median) | mittlere Rangkorrelation der Zielreihenfolgen | gleiche Zielreihenfolge |', '|---|---|---|---|---|---|---|---|---|---|---|']
    for (profile, weather), rs in sorted(group(ai_races(races)).items(), key=lambda kv: (dm.PROFILES.index(kv[0][0]), kv[0][1])):
        by_track = defaultdict(list)
        for r in rs:
            by_track[r.track].append(r)
        for track in dm.TRACKS:
            tr = {r.seed: r for r in by_track.get(track, [])}.values()          # one race per seed
            tr = list(tr)
            if len(tr) < 3:
                continue
            winners = Counter(order_of(r)[0] for r in tr)
            podiums = {tuple(order_of(r)[:3]) for r in tr}
            times = [r.finishers[0]['finish'] for r in tr]
            cv = statistics.pstdev(times) / statistics.mean(times) * 100
            gap = median([r.finishers[1]['finish'] - r.finishers[0]['finish'] for r in tr])
            rhos, same = [], 0
            for a, b in combinations(tr, 2):
                da, db = order_of(a), order_of(b)
                rhos.append(spearman([da.index(x) for x in da], [db.index(x) if x in db else 12 for x in da]))
                same += da == db
            top = winners.most_common(1)[0]
            lines.append(f'| {profile} | {weather} | `{track}` | {len(tr)} | {len(winners)} | {top[1]} von {len(tr)} ({top[0]}) | {len(podiums)} | {f(cv, 2)} | {f(gap, 1)} | {f(median(rhos), 2)} | {same} |')
    return lines if len(lines) > 2 else ['NOT TESTED (keine Rennen)']


# ---- 3. dominance by driver ---------------------------------------------------------------------------------------------------------------------------------------
def dominance_table(races):
    lines = ['| Profil | Wetter | Rennen | Fahrer | Siege | Siege (Anteil, Erwartung 8,3 %) | Podien | mittlerer Platz | Streuung des Platzes (Standardabweichung) | bester / schlechtester Platz |', '|---|---|---|---|---|---|---|---|---|---|']
    for (profile, weather), rs in sorted(group(ai_races(races)).items(), key=lambda kv: (dm.PROFILES.index(kv[0][0]), kv[0][1])):
        n = len(rs)
        if n < 6:
            continue
        per = defaultdict(list)
        for r in rs:
            for d in r.drivers.values():
                per[d['driver']].append(d['pos'])
        rows = sorted(per.items(), key=lambda kv: statistics.mean(kv[1]))
        for name, places in rows:
            wins = sum(1 for p in places if p == 1)
            pods = sum(1 for p in places if p <= 3)
            lines.append(f'| {profile} | {weather} | {n} | {name} | {wins} | {f(wins / n * 100, 1)} % | {pods} | {f(statistics.mean(places), 2)} | {f(statistics.pstdev(places), 2)} | {min(places)} / {max(places)} |')
    return lines if len(lines) > 2 else ['NOT TESTED (keine Rennen)']


def dominance_summary(races):
    lines = ['| Profil | Wetter | Rennen | Siege des erfolgreichsten Fahrers (Anteil) | Spanne der mittleren Plätze (bester bis schlechtester) | Zufallsniveau der erklärten Varianz (12 Gruppen, nur Rauschen) | Erklärte Platzvarianz: Fahrer | Startplatz | Strecke | Zwischenfälle (Kontakte, Drehungen, Neustarts, Wände) | Boxenstopps |', '|---|---|---|---|---|---|---|---|---|---|---|']
    for (profile, weather), rs in sorted(group(ai_races(races)).items(), key=lambda kv: (dm.PROFILES.index(kv[0][0]), kv[0][1])):
        n = len(rs)
        if n < 6:
            continue
        wins, per, by_grid, by_track = Counter(), defaultdict(list), defaultdict(list), defaultdict(list)
        inc, pos, stops = [], [], []
        resid_inc, resid_pos = [], []
        for r in rs:
            wins[order_of(r)[0]] += 1
            for d in r.drivers.values():
                per[d['driver']].append(d['pos'])
                by_grid[d['grid']].append(d['pos'])
                by_track[r.track].append(d['pos'])
        means = {k: statistics.mean(v) for k, v in per.items()}
        for r in rs:
            for d in r.drivers.values():
                i = d.get('contacts', 0) + d.get('spins', 0) + d.get('recoveries', 0) + d.get('walls', 0)
                inc.append(i)
                stops.append(d.get('stops', 0))
                pos.append(d['pos'])
                resid_inc.append(i)
                resid_pos.append(d['pos'] - means[d['driver']])
        top = wins.most_common(1)[0]
        e_driver, e_grid = eta_squared(per), eta_squared(by_grid)
        e_track = eta_squared(by_track)
        r_inc = r_squared(inc, pos)
        r_stop = r_squared(stops, pos)
        lines.append(f'| {profile} | {weather} | {n} | {top[1]} von {n} ({top[0]}, {f(top[1] / n * 100, 0)} %) | {f(min(means.values()), 2)} bis {f(max(means.values()), 2)} | {f(11 / (12 * n - 1) * 100, 1)} % | {f((e_driver or 0) * 100, 1)} % | {f((e_grid or 0) * 100, 1)} % | {f((e_track or 0) * 100, 1)} % | {f((r_inc or 0) * 100, 1)} % | {f((r_stop or 0) * 100, 1)} % |')
    return lines if len(lines) > 2 else ['NOT TESTED (keine Rennen)']


def binom_tail_low(k, n, p=1 / 12):
    """P(X <= k) for X ~ Binomial(n, p)."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def binom_tail_high(k, n, p=1 / 12):
    """P(X >= k) for X ~ Binomial(n, p)."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def driver_test_table(races, weather='dry'):
    """Is a driver's result different from the other eleven's by more than chance? Per profile (dry): wins against the 1 in 12 expectation (exact binomial tails) and the mean place against
    6.5 with the standard error of that profile's own places. A driver is flagged only when it passes the Bonferroni limit over all 12 drivers (alpha 0.05 / 12) in either test."""
    lines = ['| Profil | Rennen | Fahrer | Siege (Erwartung) | P(höchstens so viele Siege) | P(mindestens so viele Siege) | mittlerer Platz | Abstand zu 6,5 in Standardfehlern | Podien | auffällig (Bonferroni 0,05 / 12) |', '|---|---|---|---|---|---|---|---|---|---|']
    alpha = 0.05 / 12
    flagged = 0
    for (profile, wx), rs in sorted(group(ai_races(races)).items(), key=lambda kv: (dm.PROFILES.index(kv[0][0]), kv[0][1])):
        if wx != weather or len(rs) < 10:
            continue
        n = len(rs)
        per = defaultdict(list)
        for r in rs:
            for d in r.drivers.values():
                per[d['driver']].append(d['pos'])
        sd = statistics.pstdev([x for v in per.values() for x in v])
        for name, places in sorted(per.items(), key=lambda kv: statistics.mean(kv[1])):
            wins = sum(1 for x in places if x == 1)
            low, high = binom_tail_low(wins, n), binom_tail_high(wins, n)
            z = (statistics.mean(places) - 6.5) / (sd / math.sqrt(len(places)))
            bad = low < alpha or high < alpha or abs(z) > 3.0
            flagged += bad
            lines.append(f'| {profile} | {n} | {name} | {wins} ({n / 12:.1f}) | {low:.3f} | {high:.3f} | {statistics.mean(places):.2f} | {z:+.2f} | {sum(1 for x in places if x <= 3)} | {"JA" if bad else "nein"} |')
    return (lines, flagged) if len(lines) > 2 else (['NOT TESTED (zu wenige Rennen)'], 0)


def grid_table(races):
    """The start position against the finishing place: Spearman correlation of the two over all driver-races, the places gained per grid slot (least squares) and the mean place of the front
    four, middle four and back four on the grid. Chance level of a correlation over N driver-races: about 0 +- 1 / sqrt(N - 1)."""
    lines = ['| Profil | Wetter | Rennen | Rangkorrelation Startplatz zu Platz (Zufallsstreuung) | Plätze je Startplatz (Steigung) | mittlerer Platz: Startplätze 1-4 | 5-8 | 9-12 |', '|---|---|---|---|---|---|---|---|']
    for (profile, wx), rs in sorted(group(ai_races(races)).items(), key=lambda kv: (dm.PROFILES.index(kv[0][0]), kv[0][1])):
        if len(rs) < 6:
            continue
        grid, pos = [], []
        for r in rs:
            for d in r.drivers.values():
                grid.append(d['grid'])
                pos.append(d['pos'])
        n = len(grid)
        rho = spearman(grid, pos)
        mg, mp = sum(grid) / n, sum(pos) / n
        slope = sum((g - mg) * (q - mp) for g, q in zip(grid, pos)) / sum((g - mg) ** 2 for g in grid)
        thirds = []
        for lo, hi in ((1, 4), (5, 8), (9, 12)):
            part = [q for g, q in zip(grid, pos) if lo <= g <= hi]
            thirds.append(statistics.mean(part) if part else float('nan'))
        lines.append(f'| {profile} | {wx} | {len(rs)} | {rho:+.3f} (±{1 / math.sqrt(n - 1):.3f}) | {slope:+.3f} | {thirds[0]:.2f} | {thirds[1]:.2f} | {thirds[2]:.2f} |')
    return lines if len(lines) > 2 else ['NOT TESTED (keine Rennen)']


# ---- 4. strategy diversity ----------------------------------------------------------------------------------------------------------------------------------------
def strategy_table(races):
    lines = ['| Profil | Wetter | Fahrer-Rennen | ohne Stopp | ein Stopp | zwei und mehr | Stopprunden (Median, kleinste bis größte) | Rennen mit gleichem Stoppmuster aller zwölf wie ein anderes Rennen derselben Strecke | Rennen |', '|---|---|---|---|---|---|---|---|---|']
    for (profile, weather), rs in sorted(group(ai_races(races)).items(), key=lambda kv: (dm.PROFILES.index(kv[0][0]), kv[0][1])):
        counts, laps_list = Counter(), []
        patterns = defaultdict(list)
        for r in rs:
            pat = []
            for i in sorted(r.drivers):
                d = r.drivers[i]
                s = int(d.get('stops', 0))
                counts[min(s, 2)] += 1
                pat.append((s, d.get('stop_laps', '-')))
                if s and d.get('stop_laps', '-') != '-':
                    laps_list += [int(x) for x in str(d['stop_laps']).split(',') if x.isdigit()]
            patterns[r.track].append(tuple(pat))
        for r in rs:
            if r.tick:          # the stop protocol: `lap` is the number of completed laps when the stop was asked for
                laps_list += [int(e['lap']) + 1 for e in r.stops if not e.get('aborted') and isinstance(e.get('lap'), (int, float))]
        dup = sum(len(v) - len(set(v)) for v in patterns.values())
        total = sum(counts.values())
        lines.append(f'| {profile} | {weather} | {total} | {counts[0]} | {counts[1]} | {counts[2]} | {f"{f(median(laps_list), 0)} ({min(laps_list)} bis {max(laps_list)})" if laps_list else ("kein Stopp" if counts[1] + counts[2] == 0 else "NOT MEASURED")} | {dup} | {len(rs)} |')
    return lines


def stop_cause_table(races):
    """A stop needs a cause: every stop record carries the reason the AI planned it with and the numbers of that plan (`plan_advantage` over staying out against `plan_margin`)."""
    lines = ['| Profil | Wetter | Stopps (Rennen mit Protokoll) | Gründe (Anzahl) | mit Plan-Vorteil über dem Spielraum | Satzzustand beim Stopp (Median / kleinster) | Schaden beim Stopp > 0 | Wechsel auf Nass oder Schnee | Stopps ohne Grund |', '|---|---|---|---|---|---|---|---|---|']
    for (profile, weather), rs in sorted(group(ai_races(races)).items(), key=lambda kv: (dm.PROFILES.index(kv[0][0]), kv[0][1])):
        rs = [r for r in rs if r.tick]          # the stop protocol (STOP lines) and the step time line exist since S5-29: older raw files have neither
        stops = [e for r in rs for e in r.stops if not e.get('aborted')]
        if not rs:
            lines.append(f'| {profile} | {weather} | NOT MEASURED (kein Stopp-Protokoll in den Rohdaten) | | | | | | |')
            continue
        if not stops:
            lines.append(f'| {profile} | {weather} | 0 in {len(rs)} Rennen | | | | | | |')
            continue
        reasons = Counter(str(e.get('reason', '-')) for e in stops)
        planned = [e for e in stops if isinstance(e.get('plan_advantage'), float) and isinstance(e.get('plan_margin'), float)]
        good = sum(1 for e in planned if e['plan_advantage'] > e['plan_margin'])
        conds = [e['condition'] for e in stops if isinstance(e.get('condition'), float)]
        no_reason = sum(1 for e in stops if str(e.get('reason', '-')) in ('-', ''))
        lines.append(f'| {profile} | {weather} | {len(stops)} ({len(rs)}) | {", ".join(f"{k} {v}" for k, v in sorted(reasons.items(), key=lambda kv: -kv[1]))} | {good} von {len(planned)} | '
                     f'{f(median(conds), 3)} / {f(min(conds), 3)} | {sum(1 for e in stops if isinstance(e.get("damage"), float) and e["damage"] > 0)} | '
                     f'{sum(1 for e in stops if e.get("compound_to") in ("wet", "snow") and e.get("compound_from") != e.get("compound_to"))} | {no_reason} |')
    return lines


# ---- 5. identical results -----------------------------------------------------------------------------------------------------------------------------------------
def identical_table(races):
    out = []
    by_cell = defaultdict(list)
    for r in ai_races(races):
        by_cell[(r.profile, r.track, r.scenario, r.wseed)].append(r)
    flagged = 0
    for cell, rs in sorted(by_cell.items()):
        for a, b in combinations([r for r in rs if True], 2):
            if a.seed == b.seed:
                continue
            same_order = order_of(a) == order_of(b)
            same_time = abs(a.finishers[0]['finish'] - b.finishers[0]['finish']) < 0.001
            if same_order or same_time or (a.digest and a.digest == b.digest):
                flagged += 1
                out.append(f'| {cell[0]} | `{cell[1]}` | {cell[2]} | {a.seed} / {b.seed} | {"gleiche Zielreihenfolge" if same_order else ""} {"gleiche Siegerzeit" if same_time else ""} {"gleicher Fingerabdruck" if a.digest == b.digest else ""} |')
    head = ['| Profil | Strecke | Wetter | Saaten | Befund |', '|---|---|---|---|---|']
    pairs = sum(len(list(combinations([r for r in rs], 2))) for rs in by_cell.values())
    return pairs, flagged, head + out


# ---- 5b. the weather seed alone ------------------------------------------------------------------------------------------------------------------------------------
def weather_seed_table(races):
    """The same race seed with different weather seeds (the weather timeline changes, the grid and the drivers' dice do not)."""
    lines = ['| Profil | Strecke | Wetter | Rennsaat | Wettersaaten | Sieger je Wettersaat | Siegerzeit (s) | Rangkorrelation der Zielreihenfolgen (Paare, Median) |', '|---|---|---|---|---|---|---|---|']
    cells = defaultdict(list)
    for r in ai_races(races):
        if r.scenario != '-':
            cells[(r.profile, r.track, r.scenario, r.seed)].append(r)
    found = False
    for key, rs in sorted(cells.items()):
        by_w = {r.wseed: r for r in rs}
        if len(by_w) < 2:
            continue
        found = True
        rhos = []
        for a, b in combinations(by_w.values(), 2):
            da, db = order_of(a), order_of(b)
            rhos.append(spearman([da.index(x) for x in da], [db.index(x) for x in da]))
        lines.append(f'| {key[0]} | `{key[1]}` | {key[2]} | {key[3]} | {", ".join(str(w) for w in sorted(by_w))} | ' + ', '.join(order_of(by_w[w])[0] for w in sorted(by_w)) + ' | ' + ', '.join(f(by_w[w].finishers[0]['finish'], 1) for w in sorted(by_w)) + f' | {f(median(rhos), 2)} |')
    return lines if found else ['NOT TESTED (keine Rennen mit mehreren Wettersaaten)']


# ---- 6. weather change against dry --------------------------------------------------------------------------------------------------------------------------------
def weather_table(races):
    lines = ['| Profil | Strecke | Wetter | Rennen | verschiedene Sieger | Abstand 1.–2. (s, Median) | Siegerzeit gegen trocken (s, Median) | Fahrer mit Stopp | Anteil der Stopps vor der Hälfte der Runden | verschiedene Podien |', '|---|---|---|---|---|---|---|---|---|---|']
    rs = ai_races(races)
    dry = defaultdict(list)
    for r in rs:
        if r.scenario == '-':
            dry[(r.profile, r.track)].append(r)
    found = False
    for r_key, rr in sorted(group(rs).items(), key=lambda kv: (dm.PROFILES.index(kv[0][0]), kv[0][1])):
        profile, weather = r_key
        if weather == 'dry':
            continue
        for track in dm.TRACKS:
            ws = [r for r in rr if r.track == track]
            ds = dry.get((profile, track), [])
            if len(ws) < 3 or not ds:
                continue
            found = True
            winners = len({order_of(r)[0] for r in ws})
            gaps = median([r.finishers[1]['finish'] - r.finishers[0]['finish'] for r in ws])
            dt = median([r.finishers[0]['finish'] for r in ws]) - median([r.finishers[0]['finish'] for r in ds])
            stoppers = sum(1 for r in ws for d in r.drivers.values() if d.get('stops', 0))
            early = 0
            total = 0
            for r in ws:
                for d in r.drivers.values():
                    for x in str(d.get('stop_laps', '-')).split(','):
                        if x.isdigit():
                            total += 1
                            early += int(x) <= r.fields['laps'] / 2
            podiums = len({tuple(order_of(r)[:3]) for r in ws})
            lines.append(f'| {profile} | `{track}` | {weather} | {len(ws)} | {winners} | {f(gaps, 1)} | {f(dt, 1, True)} | {stoppers} von {12 * len(ws)} | {f(early / total * 100, 0) if total else "-"} % | {podiums} |')
    return lines if found else ['NOT TESTED (keine Wetterrennen)']


# ---- 7. where do the changes come from (VE) -----------------------------------------------------------------------------------------------------------------------
def cause_table(ev):
    lines = ['| Profil | Wetter | Rennen | Überholungen je Rennen (Median) | Start (erste 15 s; Summe, Anteil) | Boxengasse | Neustart | Kontakt | Hindernis/Reifenschaden | Abkürzung/Sprung | kein Ereignis in der Nähe (Tempo, Linie) | Rangwechsel je Fahrer zwischen Rundenenden (Median) |', '|---|---|---|---|---|---|---|---|---|---|---|---|']
    grouped = defaultdict(list)
    for r in ev.values():
        grouped[(r.key[0], 'dry' if r.key[4] == '-' else r.key[4])].append(r)
    for (profile, weather), rs in sorted(grouped.items(), key=lambda kv: (dm.PROFILES.index(kv[0][0]), kv[0][1])):
        causes = Counter(o.get('cause') for r in rs for o in r.ovt)
        total = sum(causes.values())
        changes = []
        for r in rs:
            for laps in r.lappos.values():
                changes += [abs(b - a) for a, b in zip(laps, laps[1:])]

        def share(*names):
            return f'{sum(causes[n] for n in names)} ({f(sum(causes[n] for n in names) / total * 100, 0) if total else "-"} %)'
        lines.append(f'| {profile} | {weather} | {len(rs)} | {f(median([r.fields.get("overtakes", 0) for r in rs]), 0)} | {share("start")} | {share("pit")} | {share("recovery")} | {share("contact")} | {share("hazard_or_damage")} | {share("route")} | {share("pace")} | {f(median(changes), 1)} |')
    return lines if len(lines) > 2 else ['NOT TESTED (keine Ereignisläufe)']


def near_table(ev):
    """Is an event near an overtake more often than chance? Observed: the share of the overtakes (outside the start) with such an event of either kart in the window before them;
    chance: the same share if the events lay anywhere in the race (rate per kart and second from the race's own event count, p = 1 - exp(-2 * rate * window))."""
    windows = {'contact': ('significant_collision', 5), 'hazard': (('hazard_hit', 'tyre_damage'), 8), 'route': (('special_route_enter', 'special_route_complete', 'special_route_failed'), 8), 'recovery': ('recovery', 8)}
    lines = ['| Profil | Wetter | Überholungen (ohne Start) | Kontakt (5 s): beobachtet / Zufall | Hindernis oder Reifenschaden (8 s) | Abkürzung oder Sprung (8 s) | Neustart (8 s) | Boxengasse |', '|---|---|---|---|---|---|---|---|']
    grouped = defaultdict(list)
    for r in ev.values():
        grouped[(r.key[0], 'dry' if r.key[4] == '-' else r.key[4])].append(r)
    for (profile, weather), rs in sorted(grouped.items(), key=lambda kv: (dm.PROFILES.index(kv[0][0]), kv[0][1])):
        n = 0
        seen = Counter()
        chance = defaultdict(float)
        for r in rs:
            ots = [o for o in r.ovt if o.get('cause') != 'start']
            if not ots or not r.fields.get('elapsed'):
                continue
            n += len(ots)
            for o in ots:
                for name in str(o.get('near', '-')).split('+'):
                    seen[name] += 1
            for name, (keys, window) in windows.items():
                keys = (keys,) if isinstance(keys, str) else keys
                rate = sum(r.evt.get(k, 0) for k in keys) / (12 * r.fields['elapsed'])
                chance[name] += len(ots) * (1 - math.exp(-2 * rate * window))
        if not n:
            continue
        cells = [f'{seen[name] / n * 100:.0f} % / {chance[name] / n * 100:.0f} %' for name in ('contact', 'hazard', 'route', 'recovery')]
        lines.append(f'| {profile} | {weather} | {n} | ' + ' | '.join(cells) + f' | {seen["pit"] / n * 100:.0f} % (Zufall nicht bestimmt) |')
    return lines if len(lines) > 2 else ['NOT TESTED (keine Ereignisläufe)']


def event_table(ev):
    names = ['significant_collision', 'recovery', 'hazard_hit', 'tyre_damage', 'special_route_enter', 'special_route_complete', 'special_route_failed', 'pit_stop_done', 'weather_change']
    lines = ['| Profil | Wetter | Rennen | ' + ' | '.join(names) + ' | Rivalität: Stufenwechsel | gelöst | Paare | Rennen mit Rivalitätsereignis |', '|---|---|---|' + '---|' * (len(names) + 4)]
    grouped = defaultdict(list)
    for r in ev.values():
        grouped[(r.key[0], 'dry' if r.key[4] == '-' else r.key[4])].append(r)
    for (profile, weather), rs in sorted(grouped.items(), key=lambda kv: (dm.PROFILES.index(kv[0][0]), kv[0][1])):
        cells = [f(median([r.evt.get(n, 0) for r in rs]), 0) for n in names]
        with_riv = sum(1 for r in rs if r.riv.get('change', 0) or r.riv.get('resolved', 0))
        lines.append(f'| {profile} | {weather} | {len(rs)} | ' + ' | '.join(cells) + f' | {f(median([r.riv.get("change", 0) for r in rs]), 0)} | {f(median([r.riv.get("resolved", 0) for r in rs]), 0)} | {f(median([r.riv.get("pairs", 0) for r in rs]), 0)} | {with_riv} von {len(rs)} |')
    return lines if len(lines) > 2 else ['NOT TESTED (keine Ereignisläufe)']


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    dm_paths = [p for p in argv if 'variation-events' not in p]
    ve_paths = [p for p in argv if 'variation-events' in p]
    races = dm.parse(dm_paths) if dm_paths else {}
    ev = parse_events(ve_paths) if ve_paths else {}
    print(f'## S5-31 Läufe\n\nDM-Rennen gelesen: {len(races)}, davon mit allen zwölf Karts gleich gefahren (`slot=ai`, Pack-Pace wie ausgeliefert): {len(ai_races(races))}; Ereignisläufe: {len(ev)}\n')
    repeated, differing = repeat_table(dm_paths)
    print('## Gleiche Saat\n')
    print(f'Rennen, die in mehr als einer Rohdatei stehen (dasselbe Rennen in einem anderen Paket noch einmal gefahren): {len(repeated)}; davon mit abweichendem Fingerabdruck: {len(differing)}.\n')
    print('## Fahrer gegen Zufall (trocken)\n')
    table, flagged = driver_test_table(races)
    print('\n'.join(table) + f'\n\nAuffällige Fahrer: {flagged}\n')
    for title, table in (('Streuung über die Saaten (je Strecke)', spread_table), ('Fahrer: Siege, Podien, Platz', dominance_table), ('Was die Plätze erklärt', dominance_summary),
                         ('Startplatz gegen Platz', grid_table),
                         ('Strategie: Stopps und ihre Vielfalt', strategy_table), ('Strategie: Gründe der Stopps', stop_cause_table), ('Wetterwechsel gegen trocken', weather_table), ('Die Wettersaat allein', weather_seed_table)):
        print(f'## {title}\n')
        print('\n'.join(table(races)))
        print()
    pairs, flagged, table = identical_table(races)
    print(f'## Gleiche Ergebnisse bei verschiedenen Saaten\n\nPaare verschiedener Saaten auf derselben Strecke: {pairs}; mit gleicher Zielreihenfolge, gleicher Siegerzeit oder gleichem Fingerabdruck: {flagged}\n')
    if flagged:
        print('\n'.join(table) + '\n')
    for title, table_fn in (('Woher die Überholungen kommen', cause_table), ('Ereignisse in der Nähe der Überholungen gegen Zufall', near_table), ('Ereignisse und Rivalitäten je Rennen (Median)', event_table)):
        print(f'## {title}\n')
        print('\n'.join(table_fn(ev)))
        print()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
