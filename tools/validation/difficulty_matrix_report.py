#!/usr/bin/env python3
"""S5-27: the difficulty test matrix (5 tracks x 5 profiles) from the raw lines of tools/validation/difficulty_matrix_probe.lua.

    python3 tools/validation/difficulty_matrix_report.py <raw file> [<raw file> ...]
    python3 tools/validation/difficulty_matrix_report.py --rounds <raw file> [...]      (S5-28: the 3 / 5 / 7 lap profiles only)
    python3 tools/validation/difficulty_matrix_report.py --long <raw file> [...]        (S5-29: Encore / Legendary Set, stops, stints, end phase, weather)

A raw file holds `### <name>` headers (one per race) followed by the `DM ...` lines of that race; a bare probe output (no header) is one race.
Everything printed is computed from those lines; a cell with no race prints `NOT TESTED`, a number the data cannot give prints `-`. Nothing is estimated.
"""
import re
import statistics
import sys
from collections import defaultdict

TRACKS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']
PROFILES = ['warm_up', 'opening_act', 'headliner', 'encore', 'legendary_set']
LAPS = {'warm_up': 3, 'opening_act': 5, 'headliner': 7, 'encore': 9, 'legendary_set': 11}
KV = re.compile(r'(\w+)=(\S+)')
RACE = re.compile(r'^DM RACE (\w+) (\w+) (\d+) (\d+) (\S+) (.*)$')
DRV = re.compile(r'^DM D (\w+) (\w+) (\d+) (\d+) (\S+) #(\d+) (.*)$')
LAPL = re.compile(r'^DM LAPS (\w+) (\w+) (\d+) (\d+) (\S+) #(\d+) (\S*)$')
ROUTE = re.compile(r'^DM ROUTE (\w+) (\w+) (\d+) (\d+) (\S+) driver=(\d+) route=(\S+) lap=(\d+) t=([\d.]+)$')
COND = re.compile(r'^DM COND (\w+) (\w+) (\d+) (\d+) (\S+) #(\d+) (\S+)$')
STOP = re.compile(r'^DM STOP (\w+) (\w+) (\d+) (\d+) (\S+) (.*)$')
TICK = re.compile(r'^DM TICK (\w+) (\w+) (\d+) (\d+) (\S+) (.*)$')
DIG = re.compile(r'^DM DIGEST (\w+) (\w+) (\d+) (\d+) (\S+) (\w+)$')


def num(text):
    try:
        return float(text)
    except ValueError:
        return text


class Race:
    def __init__(self, profile, track, seed, wseed, scenario, fields):
        self.profile, self.track, self.seed, self.wseed, self.scenario = profile, track, int(seed), int(wseed), scenario
        self.fields = {k: num(v) for k, v in KV.findall(fields)}
        self.human = dict(KV.findall(fields)).get('human', '-')
        self.slot = dict(KV.findall(fields)).get('slot', 'autopilot')       # 'autopilot' (human slot, never stops) or 'ai' (measurement: slot 1 takes the AI pit decisions, O-115)
        self.pack = dict(KV.findall(fields)).get('pack', 'shipped')       # 'shipped' or '0' (measurement without the pack-pace coupling, O-02)
        self.drivers = {}
        self.laps = {}
        self.cond = {}            # driver -> condition of the set at the end of each lap (S5-29, COND lines)
        self.stops = []           # one dict per stop record (S5-29, STOP lines)
        self.tick = {}            # harness step time in ms (S5-29, TICK line)
        self.routes = []          # (driver, route id, lap of the race) per route entry, from the ROUTE lines (S5-28)
        self.digest = None

    @property
    def key(self):
        return (self.track, self.profile, self.seed, self.wseed, self.scenario, self.human, self.pack, self.slot)

    @property
    def finishers(self):
        return sorted((d for d in self.drivers.values() if d['finish'] > 0), key=lambda d: d['finish'])


def parse(paths):
    races = {}
    for path in paths:
        current = {}
        pending = []
        with open(path) as handle:
            for line in handle:
                line = line.rstrip('\n')
                if line.startswith('### '):
                    pending = []
                    current = {}          # one block per race: the DM lines of two blocks never meet (same profile/track/seed can come with another human or pack setting)
                    continue
                m = RACE.match(line)
                if m:
                    race = Race(m.group(1), m.group(2), m.group(3), m.group(4), m.group(5), m.group(6))
                    current[(race.profile, race.track, race.seed, race.wseed, race.scenario)] = race
                    races[race.key] = race
                    mine = [x for x in pending if x[:5] == (race.profile, race.track, race.seed, race.wseed, race.scenario)]
                    race.routes = [(x[5], x[6], x[7]) for x in mine]
                    pending = [x for x in pending if x not in mine]
                    continue
                m = DRV.match(line)
                if m:
                    race = current.get(tuple(x if i not in (2, 3) else int(x) for i, x in enumerate(m.groups()[:5])))
                    if race:
                        d = {k: num(v) for k, v in KV.findall(m.group(7))}
                        d['id'] = int(m.group(6))
                        d['driver'] = dict(KV.findall(m.group(7)))['driver']
                        d['tyre'] = dict(KV.findall(m.group(7)))['tyre']
                        race.drivers[d['id']] = d
                    continue
                m = LAPL.match(line)
                if m:
                    race = current.get((m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), m.group(5)))
                    if race and m.group(7):
                        race.laps[int(m.group(6))] = [float(x) for x in m.group(7).split(',')]
                    continue
                m = COND.match(line)
                if m:
                    race = current.get((m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), m.group(5)))
                    if race and m.group(7) != '-':
                        race.cond[int(m.group(6))] = [float(x) for x in m.group(7).split(',')]
                    continue
                m = STOP.match(line)
                if m:
                    race = current.get((m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), m.group(5)))
                    if race:
                        race.stops.append({k: num(v) for k, v in KV.findall(m.group(6))})
                    continue
                m = TICK.match(line)
                if m:
                    race = current.get((m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), m.group(5)))
                    if race:
                        race.tick = {k: num(v) for k, v in KV.findall(m.group(6))}
                    continue
                m = ROUTE.match(line)
                if m:
                    pending.append((m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), m.group(5), int(m.group(6)), m.group(7), int(m.group(8))))
                    continue
                m = DIG.match(line)
                if m:
                    race = current.get((m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), m.group(5)))
                    if race:
                        race.digest = m.group(6)
    return races


def median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def quartiles(values):
    values = sorted(v for v in values if v is not None)
    if len(values) < 2:
        return None, None
    q = statistics.quantiles(values, n=4, method='inclusive')
    return q[0], q[2]


def f(v, digits=1, plus=False):
    if v is None:
        return '-'
    return f'{v:+.{digits}f}' if plus else f'{v:.{digits}f}'


def base_races(races):
    """The matrix proper: dry clear weather, the default human driver."""
    return [r for r in races.values() if r.scenario == '-' and r.human == '-' and r.pack == 'shipped' and r.slot == 'autopilot']


def cell_rows(races):
    """Per (track, profile): the numbers of every race in the cell and the cell summary."""
    cells = defaultdict(list)
    for r in base_races(races):
        cells[(r.track, r.profile)].append(r)
    rows = {}
    for key, rs in cells.items():
        rs.sort(key=lambda r: r.seed)
        fin = [r for r in rs]
        winners = [r.finishers[0]['finish'] for r in fin if r.finishers]
        medians = [median([d['finish'] for d in r.finishers]) for r in fin]
        laps_all = [t for r in fin for lap_times in r.laps.values() for t in lap_times[1:]]     # without the start lap
        bests = [d['best'] for r in fin for d in r.drivers.values() if d['id'] != 1 and d['best'] > 0]      # the AI drivers only: slot 1 is the (autopilot) human slot
        margins = [r.finishers[1]['finish'] - r.finishers[0]['finish'] for r in fin if len(r.finishers) > 1]
        spreads = [r.finishers[-1]['finish'] - r.finishers[0]['finish'] for r in fin if len(r.finishers) > 1]
        ai_spreads = [r_ai[-1]['finish'] - r_ai[0]['finish'] for r_ai in ([d for d in r.finishers if d['id'] != 1] for r in fin) if len(r_ai) > 1]      # the eleven AI drivers: slot 1 never requests a stop in this harness
        stops = [sum(int(d['stops']) for d in r.drivers.values()) for r in fin]
        stopped = [sum(1 for d in r.drivers.values() if d['stops'] > 0) for r in fin]
        enter = sum(int(d['enter']) for r in fin for d in r.drivers.values())
        done = sum(int(d['done']) for r in fin for d in r.drivers.values())
        failed = sum(int(d['failed']) for r in fin for d in r.drivers.values())
        drivers_n = sum(len(r.drivers) for r in fin)
        laps_ok = all(int(d['laps']) == LAPS[key[1]] and len(r.laps.get(d['id'], [])) == LAPS[key[1]] for r in fin for d in r.drivers.values())
        rows[key] = {
            'seeds': [r.seed for r in fin], 'races': fin, 'finished': [int(r.fields['finished']) for r in fin], 'drivers': [int(r.fields['drivers']) for r in fin],
            'laps_ok': laps_ok, 'laps_expected': LAPS[key[1]],
            'winner': winners, 'winner_median': median(winners), 'field_median': median(medians), 'lap_median': median(laps_all),
            'lap_q': quartiles(laps_all), 'best_median': median(bests), 'best_q': quartiles(bests), 'margin_median': median(margins), 'spread_median': median(spreads), 'ai_spread_median': median(ai_spreads),
            'stops': stops, 'stopped': stopped, 'enter': enter, 'done': done, 'failed': failed,
            'walls': sum(int(d['walls']) for r in fin for d in r.drivers.values()), 'recoveries': sum(int(d['recoveries']) for r in fin for d in r.drivers.values()),
            'mistakes': sum(int(d['mistakes']) for r in fin for d in r.drivers.values()), 'drivers_total': drivers_n,
            'spins': sum(int(d['spins']) for r in fin for d in r.drivers.values()),
        }
    return rows


def matrix_table(rows):
    lines = ['| Test-ID | Strecke | Profil | Runden (Soll / gezählt) | Saaten | beendet (je Rennen) | Sieger Median (s) | Spanne der Sieger (s) | Feld Median (s) | Runde Median (s) | Abstand 1.–2. Median (s) | Abstand 1.–12. Median (s) | Abstand 1.–letzte KI Median (s) |', '|' + '---|' * 13]
    n = 0
    for track in TRACKS:
        for profile in PROFILES:
            n += 1
            tid = f'DM-{n:02d}'
            row = rows.get((track, profile))
            if not row:
                lines.append(f'| {tid} | `{track}` | {profile} | {LAPS[profile]} / - | - | NOT TESTED | - | - | - | - | - | - | - |')
                continue
            win = row['winner']
            lines.append(f'| {tid} | `{track}` | {profile} | {row["laps_expected"]} / {row["laps_expected"] if row["laps_ok"] else "ABWEICHUNG"} | {",".join(str(s) for s in row["seeds"])} | '
                         f'{" ".join(str(x) + "/" + str(y) for x, y in zip(row["finished"], row["drivers"]))} | {f(row["winner_median"])} | {f(min(win))}..{f(max(win))} | {f(row["field_median"])} | '
                         f'{f(row["lap_median"], 2)} | {f(row["margin_median"], 2)} | {f(row["spread_median"])} | {f(row["ai_spread_median"])} |')
    return lines


def event_table(rows):
    lines = ['| Strecke | Profil | Fahrer-Rennen | Boxenbesuche (Rennen) | Fahrer mit Stopp | Routeneinfahrten | abgeschlossen | gescheitert | Wandkontakte | Wiedereinstiege | Fehler (mistakes) | Drehungen |', '|' + '---|' * 12]
    for track in TRACKS:
        for profile in PROFILES:
            row = rows.get((track, profile))
            if not row:
                continue
            lines.append(f'| `{track}` | {profile} | {row["drivers_total"]} | {"/".join(str(x) for x in row["stops"])} | {"/".join(str(x) for x in row["stopped"])} | {row["enter"]} | {row["done"]} | {row["failed"]} | '
                         f'{row["walls"]} | {row["recoveries"]} | {row["mistakes"]} | {row["spins"]} |')
    return lines


def pace_ladder(rows, key='lap_median', title='Median'):
    """Per track: the pace by profile (`lap_median`: every lap but the start lap, with stops and wear; `best_median`: the best lap of each AI driver) and whether it falls with the difficulty."""
    lines = ['| Strecke | ' + ' | '.join(PROFILES) + ' | nicht langsamer mit der Schwierigkeit |', '|' + '---|' * (len(PROFILES) + 2)]
    for track in TRACKS:
        values = [rows[(track, p)][key] if (track, p) in rows else None for p in PROFILES]
        known = [v for v in values if v is not None]
        mono = 'NOT TESTED' if len(known) < len(PROFILES) else ('ja' if all(a >= b for a, b in zip(known, known[1:])) else 'NEIN')
        lines.append(f'| `{track}` | ' + ' | '.join(f(v, 2) for v in values) + f' | {mono} |')
    return lines


def driver_table(races):
    """Per driver and profile: the median place over the matrix races (the grid slot is shuffled by the seed, the driver is the constant)."""
    lines = ['| Fahrer | ' + ' | '.join(PROFILES) + ' | Siege |', '|' + '---|' * (len(PROFILES) + 2)]
    places = defaultdict(lambda: defaultdict(list))
    wins = defaultdict(int)
    for r in base_races(races):
        for d in r.drivers.values():
            places[d['driver']][r.profile].append(int(d['pos']))
            wins[d['driver']] += 1 if int(d['pos']) == 1 else 0
    for driver in sorted(places, key=lambda x: median([p for ps in places[x].values() for p in ps]) or 99):
        lines.append(f'| {driver} | ' + ' | '.join(f(median(places[driver].get(p, [])), 1) for p in PROFILES) + f' | {wins[driver]} |')
    return lines


def stop_table(races):
    """The pit stops by profile over the matrix races: how many drivers stop, how many stops, in which laps (the lap a stop starts in, 1-based)."""
    lines = ['| Profil | Rennen | Fahrer-Rennen | Fahrer mit Stopp | Stopps gesamt | Stopp-Runden (Median) | frühester / spätester Stopp (Runde) | Stopps je Runde der Strecke |', '|' + '---|' * 8]
    for profile in PROFILES:
        rs = [r for r in base_races(races) if r.profile == profile]
        if not rs:
            lines.append(f'| {profile} | 0 | NOT TESTED | - | - | - | - | - |')
            continue
        laps_of = []
        total = stopped = drivers = 0
        for r in rs:
            for d in r.drivers.values():
                drivers += 1
                if d['stops'] > 0:
                    stopped += 1
                    total += int(d['stops'])
                    laps_of += [int(x) for x in str(d['stop_laps']).split(',') if x not in ('-', '')] if isinstance(d['stop_laps'], str) else [int(d['stop_laps'])]
        histogram = defaultdict(int)
        for lap in laps_of:
            histogram[lap] += 1
        spread = ' '.join(f'{lap}:{histogram[lap]}' for lap in sorted(histogram))
        lines.append(f'| {profile} | {len(rs)} | {drivers} | {stopped} | {total} | {f(median(laps_of))} | {min(laps_of) if laps_of else "-"} / {max(laps_of) if laps_of else "-"} | {spread or "-"} |')
    return lines


def human_slot(races):
    """The default human slot (entry 1, `human=-`) against the field, by profile: the place it finishes in and its lap median relative to the field."""
    lines = ['| Profil | Rennen | Platz des Menschen-Slots (je Rennen) | Median Platz | Runde Slot gegen Feld (s) |', '|' + '---|' * 5]
    for profile in PROFILES:
        rs = [r for r in base_races(races) if r.profile == profile and 1 in r.drivers]
        if not rs:
            lines.append(f'| {profile} | 0 | NOT TESTED | - | - |')
            continue
        places = [int(r.drivers[1]['pos']) for r in rs]
        deltas = []
        for r in rs:
            own = [t for t in r.laps.get(1, [])[1:]]
            field = [t for lap_times in r.laps.values() for t in lap_times[1:]]
            if own and field:
                deltas.append(statistics.median(own) - statistics.median(field))
        lines.append(f'| {profile} | {len(rs)} | {",".join(str(p) for p in places)} | {f(median(places))} | {f(median(deltas), 2, True)} |')
    return lines


def variants(races):
    """Rain / snow and the rotated human kart against the dry default race of the same track, profile and seed."""
    lines = ['| Strecke | Profil | Variante | Saat | Sieger (s) | Feld Median (s) | gegen trocken Standard (Feld Median, s) | Platz Slot 1 (Standard trocken) | beendet | Boxenbesuche | Stürze (Routen) | Wandkontakte |', '|' + '---|' * 12]
    base = {(r.track, r.profile, r.seed): r for r in base_races(races)}
    for r in sorted((r for r in races.values() if (r.scenario != '-' or r.human != '-') and r.pack == 'shipped' and r.slot == 'autopilot'), key=lambda r: (TRACKS.index(r.track), PROFILES.index(r.profile), r.scenario, r.human)):
        ref = base.get((r.track, r.profile, r.seed))
        fm = median([d['finish'] for d in r.finishers])
        rm = median([d['finish'] for d in ref.finishers]) if ref else None
        name = (r.scenario if r.scenario != '-' else '') + (('Mensch ' + r.human) if r.human != '-' else '')
        lines.append(f'| `{r.track}` | {r.profile} | {name} | {r.seed} | {f(r.finishers[0]["finish"]) if r.finishers else "-"} | {f(fm)} | {f(fm - rm, 1, True) if fm is not None and rm is not None else "NOT MEASURED"} | {r.drivers[1]["driver"]} {int(r.drivers[1]["pos"])}. ({ref.drivers[1]["driver"] + " " + str(int(ref.drivers[1]["pos"])) + "." if ref else "-"}) | '
                     f'{int(r.fields["finished"])}/{int(r.fields["drivers"])} | {sum(int(d["stops"]) for d in r.drivers.values())} | {sum(int(d["failed"]) for d in r.drivers.values())} | {sum(int(d["walls"]) for d in r.drivers.values())} |')
    return lines


def pack_table(races):
    """O-02 as a measurement: the same race (track, profile, seed) with the shipped pack-pace coupling and with `rubber_band` 0 (probe argument pack0). Nothing in the data changes."""
    lines = ['| Strecke | Profil | Saat | Sieger ausgeliefert / ohne (s) | Feld Median ausgeliefert / ohne (s) | Abstand 1.-12. ausgeliefert / ohne (s) | Abstand 1.-2. ausgeliefert / ohne (s) | Stopps ausgeliefert / ohne | Sieger ausgeliefert / ohne |', '|' + '---|' * 9]
    base = {(r.track, r.profile, r.seed): r for r in base_races(races)}
    spreads = []
    for r in sorted((r for r in races.values() if r.pack == '0' and r.slot == 'autopilot'), key=lambda r: (TRACKS.index(r.track), PROFILES.index(r.profile), r.seed)):
        ref = base.get((r.track, r.profile, r.seed))
        if not ref:
            lines.append(f'| `{r.track}` | {r.profile} | {r.seed} | NOT MEASURED (kein ausgelieferter Vergleichslauf) | | | | | |')
            continue
        def stat(x):
            t = [d['finish'] for d in x.finishers]
            return t[0], median(t), t[-1] - t[0], t[1] - t[0], sum(int(d['stops']) for d in x.drivers.values()), x.finishers[0]['driver']
        a, b = stat(ref), stat(r)
        spreads.append((r.profile, a[2], b[2]))
        lines.append(f'| `{r.track}` | {r.profile} | {r.seed} | {f(a[0])} / {f(b[0])} | {f(a[1])} / {f(b[1])} | {f(a[2])} / {f(b[2])} | {f(a[3], 2)} / {f(b[3], 2)} | {a[4]} / {b[4]} | {a[5]} / {b[5]} |')
    by = defaultdict(list)
    for profile, a, b in spreads:
        by[profile].append((a, b))
    for profile in PROFILES:
        if by[profile]:
            lines.append(f'| **Median {profile}** | | {len(by[profile])} Rennen | | | {f(median([a for a, _ in by[profile]]))} / {f(median([b for _, b in by[profile]]))} | | | |')
    return lines


def slot_table(races):
    """O-115 as a measurement: the same race (track, profile, seed) once with the autopilot slot (never stops) and once with slot 1 on the AI's pit and tyre decisions (probe argument slotai)."""
    lines = ['| Profil | Rennen | Platz Slot 1 Autopilot (Median) | Platz Slot 1 als KI (Median) | Stopps Slot 1 Autopilot / als KI (Rennen mit Stopp) | Abstand 1.-12. Autopilot / als KI (Median, s) | Abstand 1.-letzte KI Autopilot / als KI (Median, s) | Sieger gleich |', '|' + '---|' * 8]
    base = {(r.track, r.profile, r.seed): r for r in base_races(races)}
    for profile in PROFILES:
        rs = [r for r in races.values() if r.slot == 'ai' and r.profile == profile and r.scenario == '-' and r.human == '-' and r.pack == 'shipped']
        pairs = [(base[(r.track, r.profile, r.seed)], r) for r in rs if (r.track, r.profile, r.seed) in base]
        if not pairs:
            lines.append(f'| {profile} | 0 | NOT TESTED | | | | | |')
            continue
        def spread(x):
            return x.finishers[-1]['finish'] - x.finishers[0]['finish']
        def ai_spread(x):
            ai = [d for d in x.finishers if d['id'] != 1]
            return ai[-1]['finish'] - ai[0]['finish']
        lines.append(f'| {profile} | {len(pairs)} | {f(median([int(a.drivers[1]["pos"]) for a, _ in pairs]), 1)} | {f(median([int(b.drivers[1]["pos"]) for _, b in pairs]), 1)} | '
                     f'{sum(1 for a, _ in pairs if a.drivers[1]["stops"] > 0)} / {sum(1 for _, b in pairs if b.drivers[1]["stops"] > 0)} | {f(median([spread(a) for a, _ in pairs]))} / {f(median([spread(b) for _, b in pairs]))} | '
                     f'{f(median([ai_spread(a) for a, _ in pairs]))} / {f(median([ai_spread(b) for _, b in pairs]))} | {sum(1 for a, b in pairs if a.finishers[0]["driver"] == b.finishers[0]["driver"])} von {len(pairs)} |')
    return lines


def integrity(races):
    bad = []
    for r in races.values():
        if int(r.fields['finished']) != int(r.fields['drivers']) or int(r.fields['drivers']) != 12:
            bad.append((r.key, 'nicht alle zwölf im Ziel'))
        for d in r.drivers.values():
            if int(d['laps']) != LAPS[r.profile] or len(r.laps.get(d['id'], [])) != LAPS[r.profile]:
                bad.append((r.key, f'Fahrer {d["id"]}: Rundenzahl'))
            elif abs(sum(r.laps[d['id']]) - d['finish']) > 0.05:
                bad.append((r.key, f'Fahrer {d["id"]}: Rundenzeiten ergeben nicht die Zielzeit'))
        places = sorted(int(d['pos']) for d in r.drivers.values())
        if places != list(range(1, len(places) + 1)):
            bad.append((r.key, 'Platzvergabe keine Permutation'))
        if [d['id'] for d in r.finishers] != [d['id'] for d in sorted(r.drivers.values(), key=lambda d: d['pos'])]:
            bad.append((r.key, 'Platzfolge nicht nach Zielzeit'))
    return bad


# ---------------------------------------------------------------------------------------------------------------------------------------------------------
# S5-28 (balance for 3 / 5 / 7 laps): read-only views over the same raw lines. `--rounds` prints only these sections.
SHORT = ['warm_up', 'opening_act', 'headliner']


def short_races(races, pack='shipped', scenario='-'):
    return [r for r in races.values() if r.profile in SHORT and r.pack == pack and r.scenario == scenario and r.human == '-' and r.slot == 'autopilot']


def clean_laps(race):
    """Per lap index the lap times of the drivers that never stopped in this race (a stop lap and the laps on a new set are not the wear of one stint)."""
    n = LAPS[race.profile]
    out = [[] for _ in range(n)]
    for d in race.drivers.values():
        if d['stops'] == 0 and len(race.laps.get(d['id'], [])) == n:
            for i, t in enumerate(race.laps[d['id']]):
                out[i].append(t)
    return out


def ladder_of(races_, profile):
    per = [[] for _ in range(LAPS[profile])]
    for r in races_:
        for i, xs in enumerate(clean_laps(r)):
            per[i].extend(xs)
    return per


def lap_ladder(races, pack='shipped'):
    """Median lap time per lap index (non-stoppers), per profile and track, over the seeds present. Lap 1 is the standing start."""
    lines = ['| Profil | Strecke | Rennen | Fahrer ohne Stopp | ' + ' | '.join(f'Runde {i}' for i in range(1, 8)) + ' | letzte gegen vorletzte (s) |', '|---|---|---|---|' + '---|' * 8]
    for profile in SHORT:
        for track in TRACKS:
            rs = [r for r in short_races(races, pack) if r.profile == profile and r.track == track]
            if not rs:
                lines.append(f'| {profile} | `{track}` | 0 | NOT TESTED |' + ' |' * 8)
                continue
            per_lap = ladder_of(rs, profile)
            meds = [median(xs) for xs in per_lap]
            cells = [f(m) for m in meds] + ['-'] * (7 - len(meds))
            last = f(meds[-1] - meds[-2], 1, True) if len(meds) > 1 and meds[-1] is not None and meds[-2] is not None else '-'
            lines.append(f'| {profile} | `{track}` | {len(rs)} | {len(per_lap[0])} | ' + ' | '.join(cells) + f' | {last} |')
    return lines


def wear_table(races):
    """The condition of the set at the flag (tyre_end, read up to the finish) of the drivers that never stopped, and what share is past the grip breakpoints."""
    lines = ['| Profil | Fahrer-Rennen | ohne Stopp | Zustand am Ziel (Median) | schlechtester | unter 0,70 (Haftungsverlust beginnt) | unter 0,30 | mit Stopp |', '|---|---|---|---|---|---|---|---|']
    for profile in SHORT:
        rs = [r for r in short_races(races) if r.profile == profile]
        if not rs:
            lines.append(f'| {profile} | NOT TESTED | | | | | | |')
            continue
        drivers = [d for r in rs for d in r.drivers.values()]
        clean = [d['tyre_end'] for d in drivers if d['stops'] == 0 and d.get('tyre_end') is not None and d['tyre_end'] >= 0]
        if not clean:
            lines.append(f'| {profile} | {len(drivers)} | 0 | NOT MEASURED | | | | {sum(1 for d in drivers if d["stops"] > 0)} |')
            continue
        lines.append(f'| {profile} | {len(drivers)} | {len(clean)} | {f(median(clean), 3)} | {f(min(clean), 3)} | {sum(1 for c in clean if c < 0.70)} | {sum(1 for c in clean if c < 0.30)} | {sum(1 for d in drivers if d["stops"] > 0)} |')
    return lines


def stop_laps(d):
    """The laps in which the driver's stops begin: one stop reads as a number (2.0), several as a list text (2,4), none as '-'."""
    value = d.get('stop_laps', '-')
    if isinstance(value, float):
        return [int(value)]
    return [int(x) for x in str(value).split(',') if x.isdigit()]


def stop_cost_table(races):
    """Per profile and track: how many drivers stop, what the stop lap costs against the lap before it, and what the drivers that stay out lose to their own best lap
    (sum over the laps 2..N). A stop 'pays' where the second number exceeds the first; nothing here decides for the driver."""
    lines = ['| Profil | Strecke | Fahrer-Rennen | mit Stopp | Stopp-Runde gegen vorige (s, Median) | Verlust ohne Stopp gegen eigene beste Runde 2..N (s, Median) | davon über dem Stoppaufwand |', '|---|---|---|---|---|---|---|']
    for profile in SHORT:
        for track in TRACKS:
            rs = [r for r in short_races(races) if r.profile == profile and r.track == track]
            if not rs:
                lines.append(f'| {profile} | `{track}` | NOT TESTED | | | | |')
                continue
            stop_pen, stay_loss, total, stopped = [], [], 0, 0
            for r in rs:
                for d in r.drivers.values():
                    total += 1
                    times = r.laps.get(d['id'], [])
                    if d['stops'] > 0:
                        stopped += 1
                        for lap in stop_laps(d):
                            if 2 <= lap <= len(times):
                                stop_pen.append(times[lap - 1] - times[lap - 2])
                    elif len(times) > 2:
                        body = times[1:]
                        stay_loss.append(sum(t - min(body) for t in body))
            cost = median(stop_pen)
            over = f'{sum(1 for x in stay_loss if x > cost)} von {len(stay_loss)}' if cost is not None and stay_loss else '-'
            lines.append(f'| {profile} | `{track}` | {total} | {stopped} | {f(cost, 1, True)} | {f(median(stay_loss))} | {over} |')
    return lines


def spearman(race):
    ai = [d for d in race.drivers.values() if d['id'] != 1 and d['best'] > 0]
    if len(ai) < 4:
        return None
    place = {d['id']: i for i, d in enumerate(sorted(ai, key=lambda d: d['pos']))}
    best = {d['id']: i for i, d in enumerate(sorted(ai, key=lambda d: d['best']))}
    n = len(ai)
    return 1 - 6 * sum((place[i] - best[i]) ** 2 for i in place) / (n * (n * n - 1))


def finish_table(races, pack='shipped'):
    """Close and clear finishes: the gap of first to second and of first to last over all races of the profile, and how much of the final order the pace explains
    (Spearman rank correlation of the finishing place with the rank of the driver's best lap, the AI drivers of that race)."""
    lines = ['| Profil | Rennen | Abstand 1.-2. Median (s) | unter 0,5 s | unter 1 s | 3 s und mehr | Abstand 1.-12. Median (s) | Rang Platz gegen beste Runde (Spearman, Median) |', '|---|---|---|---|---|---|---|---|']
    for profile in SHORT:
        rs = [r for r in short_races(races, pack) if r.profile == profile and len(r.finishers) > 1]
        if not rs:
            lines.append(f'| {profile} | NOT TESTED | | | | | | |')
            continue
        gaps = [r.finishers[1]['finish'] - r.finishers[0]['finish'] for r in rs]
        spreads = [r.finishers[-1]['finish'] - r.finishers[0]['finish'] for r in rs]
        rhos = [x for x in (spearman(r) for r in rs) if x is not None]
        lines.append(f'| {profile} | {len(rs)} | {f(median(gaps), 2)} | {sum(1 for g in gaps if g < 0.5)} | {sum(1 for g in gaps if g < 1.0)} | {sum(1 for g in gaps if g >= 3.0)} | {f(median(spreads))} | {f(median(rhos), 2)} |')
    return lines


def speed_table(races):
    """No hidden speed: the peak speed of the AI karts against the human slot (slot 1, same physics, the autopilot stands in for a driver) per profile."""
    lines = ['| Profil | Rennen | Höchsttempo KI (Median der Rennen, m/s) | Höchsttempo KI (größtes, m/s) | Höchsttempo Slot 1 (Median, m/s) | Slot 1 (größtes, m/s) |', '|---|---|---|---|---|---|']
    for profile in SHORT:
        rs = [r for r in short_races(races) if r.profile == profile]
        if not rs or not any('vmax' in d for r in rs for d in r.drivers.values()):
            lines.append(f'| {profile} | NOT MEASURED | | | | |')
            continue
        ai_peak = [max(d['vmax'] for d in r.drivers.values() if d['id'] != 1) for r in rs]
        ai_all = [d['vmax'] for r in rs for d in r.drivers.values() if d['id'] != 1]
        slot = [r.drivers[1]['vmax'] for r in rs if 1 in r.drivers]
        lines.append(f'| {profile} | {len(rs)} | {f(median(ai_peak), 2)} | {f(max(ai_all), 2)} | {f(median(slot), 2)} | {f(max(slot), 2)} |')
    return lines


def pack_ladder(races):
    """H-5: the lap ladder of the shipped race against the same race without the pack-pace coupling (measurement only), for the short profiles."""
    lines = ['| Profil | Strecke | Runde 2 ausgeliefert / ohne (s) | letzte Runde ausgeliefert / ohne (s) | letzte minus vorletzte ausgeliefert / ohne (s) | Routeneinfahrten je Fahrer-Rennen ausgeliefert / ohne |', '|---|---|---|---|---|---|']
    for profile in SHORT[:2]:
        for track in TRACKS:
            a = [r for r in short_races(races, 'shipped') if r.profile == profile and r.track == track]
            b = [r for r in short_races(races, '0') if r.profile == profile and r.track == track]
            if not a or not b:
                lines.append(f'| {profile} | `{track}` | NOT TESTED | | | |')
                continue
            la = [median(x) for x in ladder_of(a, profile)]
            lb = [median(x) for x in ladder_of(b, profile)]

            def enter(rs):
                ds = [d for r in rs for d in r.drivers.values()]
                return sum(int(d['enter']) for d in ds) / len(ds)
            lines.append(f'| {profile} | `{track}` | {f(la[1])} / {f(lb[1])} | {f(la[-1])} / {f(lb[-1])} | {f(la[-1] - la[-2], 1, True)} / {f(lb[-1] - lb[-2], 1, True)} | {enter(a):.2f} / {enter(b):.2f} |')
    return lines


def route_laps(races):
    """H-5: in which lap of the race the route entries happen (all seeds of the cell), shipped against the measurement without the pack-pace coupling."""
    lines = ['| Profil | Strecke | Pack-Pace | Rennen | Einfahrten Runde 1 | Runde 2 | Runde 3 | je Fahrer-Rennen |', '|---|---|---|---|---|---|---|---|']
    found = False
    for profile in SHORT[:1]:
        for track in TRACKS:
            for pack in ('shipped', '0'):
                rs_all = [r for r in short_races(races, pack) if r.profile == profile and r.track == track]
                entered = sum(int(d['enter']) for r in rs_all for d in r.drivers.values())
                if not rs_all or (entered and not any(r.routes for r in rs_all)):
                    continue                                 # no race, or entries without ROUTE lines (the S5-27 format): the lap of an entry is NOT MEASURED; no entry at all is a measured 0
                found = True
                counts = [sum(1 for r in rs_all for x in r.routes if x[2] == lap) for lap in (1, 2, 3)]
                n = sum(len(r.drivers) for r in rs_all)
                lines.append(f'| {profile} | `{track}` | {"ausgeliefert" if pack == "shipped" else "0 (Messung)"} | {len(rs_all)} | {counts[0]} | {counts[1]} | {counts[2]} | {sum(counts) / n:.2f} |')
    return lines if found else ['NOT MEASURED (die Rohdaten enthalten keine ROUTE-Zeilen)']


def weather_short(races):
    lines = ['| Profil | Strecke | Wetter (Wettersaat) | Rennen | Feld Median gegen trocken (s, gleiche Rennsaat) | Satz beim Start nass/Schnee | Fahrer mit Stopp | Stürze (Routen) | alle 12 im Ziel |', '|---|---|---|---|---|---|---|---|---|']
    for profile in SHORT:
        for track in TRACKS:
            wet = [r for r in races.values() if r.profile == profile and r.track == track and r.scenario != '-' and r.pack == 'shipped' and r.human == '-' and r.slot == 'autopilot']
            if not wet:
                lines.append(f'| {profile} | `{track}` | NOT TESTED | | | | | | |')
                continue
            deltas, start_wet, stops, falls, ok, n = [], 0, 0, 0, 0, 0
            for r in wet:
                dry = races.get((track, profile, r.seed, 11, '-', '-', 'shipped', 'autopilot'))
                if dry:
                    deltas.append(median([d['finish'] for d in r.finishers]) - median([d['finish'] for d in dry.finishers]))
                start_wet += sum(1 for d in r.drivers.values() if d['tyre'] in ('wet', 'snow'))
                n += len(r.drivers)
                stops += sum(1 for d in r.drivers.values() if d['stops'] > 0)
                falls += sum(int(d['failed']) for d in r.drivers.values())
                ok += int(r.fields['finished']) == int(r.fields['drivers'])
            lines.append(f'| {profile} | `{track}` | {wet[0].scenario} ({wet[0].wseed}) | {len(wet)} | {f(median(deltas), 1, True)} | {start_wet} von {n} | {stops} von {n} | {falls} | {ok} von {len(wet)} |')
    return lines


def rounds_main(races):
    print(f'## S5-28 Läufe\n\nRennen gelesen: {len(races)}; davon Profile 3/5/7 trocken ausgeliefert: {len(short_races(races))}; ohne Pack-Pace (Messung): {len(short_races(races, "0"))}\n')
    print('## Rundenleiter (Median je Runde, Fahrer ohne Stopp, s)\n')
    print('\n'.join(lap_ladder(races)))
    print('\n## Rundenleiter ohne Pack-Pace-Kopplung (nur Messung, `rubber_band` 0 im Speicher des Prozesses)\n')
    print('\n'.join(lap_ladder(races, '0')))
    print('\n## H-5: ausgeliefert gegen ohne Kopplung\n')
    print('\n'.join(pack_ladder(races)))
    print('\n## H-5: Routeneinfahrten je Runde (Warm-Up)\n')
    print('\n'.join(route_laps(races)))
    print('\n## Reifenzustand am Ziel (Fahrer ohne Stopp)\n')
    print('\n'.join(wear_table(races)))
    print('\n## Stoppaufwand gegen Bleiben (trockene Läufe)\n')
    print('\n'.join(stop_cost_table(races)))
    print('\n## Zieleinläufe\n')
    print('\n'.join(finish_table(races)))
    print('\n## Zieleinläufe ohne Pack-Pace-Kopplung (nur Messung)\n')
    print('\n'.join(finish_table(races, '0')))
    print('\n## Höchsttempo KI gegen Menschen-Slot\n')
    print('\n'.join(speed_table(races)))
    print('\n## Wetter (Regen/Schnee) in den kurzen Profilen\n')
    print('\n'.join(weather_short(races)))
    bad = integrity(races)
    print(f'\n## Integrität\n\nVerletzungen: {len(bad)}')
    for key, why in bad:
        print(f'- {key}: {why}')
    return 0


# ---------------------------------------------------------------------------------------------------------------------------------------------------------
# S5-29 (balance for 9 / 11 laps): read-only views over the same raw lines. `--long` prints only these sections.
LONG = ['encore', 'legendary_set']


def long_races(races, scenario=None, slot='ai'):
    """The long races of one weather scenario (None: dry, no scenario), slot 1 driven with the AI's pit and tyre decisions unless slot says otherwise."""
    want = '-' if scenario is None else scenario
    return [r for r in races.values() if r.profile in LONG and r.pack == 'shipped' and r.scenario == want and r.human == '-' and r.slot == slot]


def stop_laps_of(d):
    return stop_laps(d)


def stop_timing_table(races, scenario=None):
    """Where the stops fall: per profile, how many stops begin in each lap, how many drivers stop once / twice / never, and how much of all stops the busiest lap holds
    (a fixed best moment would show as one lap holding nearly everything)."""
    lines = ['| Profil | Rennen | Fahrer-Rennen | ohne Stopp | ein Stopp | zwei Stopps und mehr | Stopps je Runde (Runde:Anzahl) | stärkste Runde | Anteil der stärksten Runde |', '|---|---|---|---|---|---|---|---|---|']
    for profile in LONG:
        rs = [r for r in long_races(races, scenario) if r.profile == profile]
        if not rs:
            lines.append(f'| {profile} | 0 | NOT TESTED | | | | | | |')
            continue
        count, per = defaultdict(int), defaultdict(int)
        zero = one = many = total = 0
        for r in rs:
            for d in r.drivers.values():
                total += 1
                laps = stop_laps(d)
                zero += not laps
                one += len(laps) == 1
                many += len(laps) >= 2
                for lap in laps:
                    per[lap] += 1
        all_stops = sum(per.values())
        best = max(per, key=per.get) if per else None
        hist = ' '.join(f'{lap}:{per[lap]}' for lap in sorted(per))
        lines.append(f'| {profile} | {len(rs)} | {total} | {zero} | {one} | {many} | {hist or "-"} | {best if best else "-"} | {f(100 * per[best] / all_stops, 0) + " %" if best else "-"} |')
    return lines


def stop_by_track(races, scenario=None):
    lines = ['| Profil | Strecke | Rennen | Fahrer-Rennen mit Stopp | erster Stopp: Runde (Median, kleinste..größte) | Stopprunde gegen vorige (s, Median) | Verlust gegen eigene beste Runde ohne Stopp (s, Median) |', '|---|---|---|---|---|---|---|']
    for profile in LONG:
        for track in TRACKS:
            rs = [r for r in long_races(races, scenario) if r.profile == profile and r.track == track]
            if not rs:
                lines.append(f'| {profile} | `{track}` | NOT TESTED | | | | |')
                continue
            firsts, pen, stay = [], [], []
            total = 0
            for r in rs:
                for d in r.drivers.values():
                    total += 1
                    laps = stop_laps(d)
                    times = r.laps.get(d['id'], [])
                    if laps:
                        firsts.append(laps[0])
                        for lap in laps:
                            if 2 <= lap <= len(times):
                                pen.append(times[lap - 1] - times[lap - 2])
                    elif len(times) > 2:
                        body = times[1:]
                        stay.append(sum(t - min(body) for t in body))
            lines.append(f'| {profile} | `{track}` | {len(rs)} | {len(firsts)} von {total} | {f(median(firsts), 0)} ({min(firsts) if firsts else "-"}..{max(firsts) if firsts else "-"}) | {f(median(pen), 1, True)} | {f(median(stay)) if stay else "-"} |')
    return lines


def timing_matters(races, scenario=None):
    """Does the moment of the stop matter, and does one moment win? Per race the Spearman rank correlation between the lap of the first stop and the finishing place
    (positive: later stoppers finish worse), and the median finishing place of the drivers that stop earlier than, at, and later than the busiest lap of that race;
    drivers that never stop are listed apart."""
    lines = ['| Profil | Rennen | Spearman erster Stopp gegen Platz (Median) | Platz früher als die stärkste Runde | in der stärksten Runde | später | ohne Stopp | Siege: Fahrer mit Stopp in der stärksten Runde |', '|---|---|---|---|---|---|---|---|']
    for profile in LONG:
        rs = [r for r in long_races(races, scenario) if r.profile == profile]
        if not rs:
            lines.append(f'| {profile} | NOT TESTED | | | | | | |')
            continue
        rhos, early, at, late, never, wins_at = [], [], [], [], [], 0
        for r in rs:
            first = {d['id']: stop_laps(d)[0] for d in r.drivers.values() if stop_laps(d)}
            if not first:
                continue
            per = defaultdict(int)
            for lap in first.values():
                per[lap] += 1
            mode = max(per, key=per.get)
            if len(first) >= 4:
                order_t = sorted(first, key=lambda i: (first[i], i))
                rank_t = {i: n for n, i in enumerate(order_t)}
                order_p = sorted(first, key=lambda i: r.drivers[i]['pos'])
                rank_p = {i: n for n, i in enumerate(order_p)}
                n = len(first)
                rhos.append(1 - 6 * sum((rank_t[i] - rank_p[i]) ** 2 for i in first) / (n * (n * n - 1)))
            for d in r.drivers.values():
                lap = first.get(d['id'])
                (never if lap is None else early if lap < mode else at if lap == mode else late).append(int(d['pos']))
            winner = r.finishers[0]['id'] if r.finishers else None
            wins_at += winner in first and first[winner] == mode
        lines.append(f'| {profile} | {len(rs)} | {f(median(rhos), 2)} | {f(median(early), 1)} ({len(early)}) | {f(median(at), 1)} ({len(at)}) | {f(median(late), 1)} ({len(late)}) | {f(median(never), 1)} ({len(never)}) | {wins_at} von {len(rs)} |')
    return lines


def reason_table(races, scenario=None):
    lines = ['| Profil | Stopps | Gründe (Anzahl) | Satzzustand beim Stopp (Median / kleinster) | Schaden beim Stopp > 0 | Wechsel auf nass/Schnee |', '|---|---|---|---|---|---|']
    for profile in LONG:
        rs = [r for r in long_races(races, scenario) if r.profile == profile]
        stops = [e for r in rs for e in r.stops if not e.get('aborted')]
        if not rs or not stops:
            lines.append(f'| {profile} | {"NOT MEASURED" if rs else "NOT TESTED"} | | | | |')
            continue
        reasons = defaultdict(int)
        for e in stops:
            reasons[str(e.get('reason', '-'))] += 1
        conds = [e['condition'] for e in stops if isinstance(e.get('condition'), float)]
        lines.append(f'| {profile} | {len(stops)} | {", ".join(f"{k} {v}" for k, v in sorted(reasons.items(), key=lambda kv: -kv[1]))} | {f(median(conds), 3)} / {f(min(conds), 3)} | '
                     f'{sum(1 for e in stops if isinstance(e.get("damage"), float) and e["damage"] > 0)} | {sum(1 for e in stops if e.get("compound_to") in ("wet", "snow") and e.get("compound_from") != e.get("compound_to"))} |')
    return lines


def end_phase_table(races, scenario=None):
    """The last laps: the set at the flag, how many drivers run the last lap on a worn set (< 0.30) or at the plateau (< 0.15), the longest run of laps on a set below 0.15
    (a spiral would show as long runs), and the time the last lap loses against the best lap of the same driver."""
    lines = ['| Profil | Fahrer-Rennen | Satz am Ziel (Median) | unter 0,30 | unter 0,15 | längste Folge Rundenenden unter 0,15 (Fahrer) | Rennen mit Folge ab 3 | letzte Runde gegen beste eigene (s, Median) |', '|---|---|---|---|---|---|---|---|']
    for profile in LONG:
        rs = [r for r in long_races(races, scenario) if r.profile == profile]
        if not rs:
            lines.append(f'| {profile} | NOT TESTED | | | | | | |')
            continue
        ends = [d['tyre_end'] for r in rs for d in r.drivers.values() if d.get('tyre_end') is not None and d['tyre_end'] >= 0]
        if not ends:
            lines.append(f'| {profile} | {sum(len(r.drivers) for r in rs)} | NOT MEASURED | | | | | |')
            continue
        longest, long_races_n, lost = 0, 0, []
        for r in rs:
            run_here = 0
            for i, cs in r.cond.items():
                run = best = 0
                for c in cs + [r.drivers[i]['tyre_end']]:
                    run = run + 1 if 0 <= c < 0.15 else 0
                    best = max(best, run)
                longest = max(longest, best)
                run_here = max(run_here, best)
            long_races_n += run_here >= 3
            for d in r.drivers.values():
                times = r.laps.get(d['id'], [])
                if len(times) > 2:
                    lost.append(times[-1] - min(times[1:]))
        lines.append(f'| {profile} | {sum(len(r.drivers) for r in rs)} | {f(median(ends), 3)} | {sum(1 for c in ends if c < 0.30)} | {sum(1 for c in ends if c < 0.15)} | {longest} | {long_races_n} von {len(rs)} | {f(median(lost), 1, True)} |')
    return lines


def spiral_table(races, scenario=None):
    """Forced spirals and unavoidable damage: what a driver with a damage event or a bad start ends up with, and whether any driver is stuck at the back with no way out
    (the share of the same driver finishing last or in the last two places over the races of one track)."""
    lines = ['| Profil | Fahrer-Rennen | mit Schadensereignis | Platz mit Schaden (Median) | Platz ohne Schaden (Median) | Fahrer-Rennen letzter Platz | ein Fahrer 3-mal oder öfter letzter in einer Strecke | Ausfälle (nicht im Ziel) |', '|---|---|---|---|---|---|---|---|']
    for profile in LONG:
        rs = [r for r in long_races(races, scenario) if r.profile == profile]
        if not rs:
            lines.append(f'| {profile} | NOT TESTED | | | | | | |')
            continue
        dmg_places, ok_places, last = [], [], defaultdict(int)
        total = dnf = 0
        for r in rs:
            for d in r.drivers.values():
                total += 1
                (dmg_places if d.get('dmg', 0) and d['dmg'] > 0 else ok_places).append(int(d['pos']))
                if int(d['pos']) == len(r.drivers):
                    last[(r.track, d['driver'])] += 1
            dnf += int(r.fields['drivers']) - int(r.fields['finished'])
        stuck = sorted(k for k, v in last.items() if v >= 3)
        lines.append(f'| {profile} | {total} | {len(dmg_places)} | {f(median(dmg_places), 1) if dmg_places else "-"} | {f(median(ok_places), 1)} | {sum(last.values())} | {", ".join(f"{t}/{n}" for t, n in stuck) or "keiner"} | {dnf} |')
    return lines


def weather_long(races):
    scenarios = sorted({r.scenario for r in races.values() if r.profile in LONG and r.scenario != '-'})
    lines = ['| Profil | Wetter | Rennen | Feld Median gegen trocken (s, gleiche Rennsaat) | Spanne | Fahrer mit Stopp | Stopps | Start auf nass/Schnee | Wechsel auf nass/Schnee | Stürze (Routen) | alle 12 im Ziel |', '|---|---|---|---|---|---|---|---|---|---|---|']
    for profile in LONG:
        for sc in scenarios:
            rs = [r for r in long_races(races, sc) if r.profile == profile]
            if not rs:
                continue
            deltas, n, stopped, stops, start_wet, to_wet, falls, ok = [], 0, 0, 0, 0, 0, 0, 0
            for r in rs:
                dry = races.get((r.track, profile, r.seed, 11, '-', '-', 'shipped', 'ai'))
                if dry:
                    deltas.append(median([d['finish'] for d in r.finishers]) - median([d['finish'] for d in dry.finishers]))
                for d in r.drivers.values():
                    n += 1
                    stopped += bool(stop_laps(d))
                    stops += len(stop_laps(d))
                    start_wet += d['tyre'] in ('wet', 'snow')
                    falls += int(d['failed'])
                to_wet += sum(1 for e in r.stops if e.get('compound_to') in ('wet', 'snow') and e.get('compound_from') != e.get('compound_to'))
                ok += int(r.fields['finished']) == int(r.fields['drivers'])
            span = f'{f(min(deltas), 1, True)}..{f(max(deltas), 1, True)}' if deltas else '-'
            lines.append(f'| {profile} | {sc} | {len(rs)} | {f(median(deltas), 1, True)} | {span} | {stopped} von {n} | {stops} | {start_wet} von {n} | {to_wet} | {falls} | {ok} von {len(rs)} |')
    return lines


def tick_table(races):
    """Harness step time (plain Lua, the whole step of the 12 racers; NOT the engine): median, 99th and 99.9th percentile and the largest step over the races of the profile."""
    lines = ['| Profil | Rennen | Schritt Median (ms) | p99 (ms, Median der Rennen) | p99.9 (ms, Median) | größter Schritt (ms) | größter / Median |', '|---|---|---|---|---|---|---|']
    for profile in LONG:
        rs = [r for r in races.values() if r.profile == profile and r.tick and r.pack == 'shipped' and r.slot == 'ai']
        if not rs:
            lines.append(f'| {profile} | NOT MEASURED | | | | | |')
            continue
        med = median([r.tick['p50_ms'] for r in rs])
        worst = max(r.tick['max_ms'] for r in rs)
        lines.append(f'| {profile} | {len(rs)} | {f(med, 2)} | {f(median([r.tick["p99_ms"] for r in rs]), 2)} | {f(median([r.tick["p999_ms"] for r in rs]), 2)} | {f(worst, 1)} | {f(worst / med, 1)}-fach |')
    return lines


def sweep_table(races):
    """Does one stop lap dominate? Slot 1 (the autopilot of the matrix, which never stops) asks for exactly one stop in lap k (`stoplap=k`; its own strategy is off in that
    process). Per profile and track, per requested lap: the time of slot 1 against the same race (track, seed) without a stop and its place, the lap the stop really began in,
    and the set it replaced. A flat column means no stop lap is forced; one deep minimum means one moment dominates."""
    lines = ['| Profil | Strecke | Stopp bestellt ab Runde | Rennen | Stopp begann in Runde | Satz beim Stopp (Median) | Zeit gegen ohne Stopp (s, Median) | Spanne (s) | Platz (Median) | Platz ohne Stopp (Median) |', '|---|---|---|---|---|---|---|---|---|---|']
    found = False
    for profile in LONG:
        for track in TRACKS:
            sweeps = [r for r in races.values() if r.profile == profile and r.track == track and r.slot.startswith('stop') and r.scenario == '-']
            if not sweeps:
                continue
            found = True
            refs = {r.seed: r for r in races.values() if r.profile == profile and r.track == track and r.slot == 'autopilot' and r.scenario == '-' and r.human == '-' and r.pack == 'shipped'}
            for k in sorted({int(r.slot[4:]) for r in sweeps}):
                rs = [r for r in sweeps if int(r.slot[4:]) == k]
                deltas = [r.drivers[1]['finish'] - refs[r.seed].drivers[1]['finish'] for r in rs if r.seed in refs and 1 in r.drivers]
                actual = sorted({n for r in rs for n in stop_laps(r.drivers[1])})
                conds = [e['condition'] for r in rs for e in r.stops if e.get('id') == 1 and isinstance(e.get('condition'), float) and not e.get('aborted')]
                span = f'{f(min(deltas), 1, True)}..{f(max(deltas), 1, True)}' if deltas else '-'
                lines.append(f'| {profile} | `{track}` | {k} | {len(rs)} | {",".join(map(str, actual)) or "kein Stopp"} | {f(median(conds), 3)} | {f(median(deltas), 1, True)} | {span} | {f(median([int(r.drivers[1]["pos"]) for r in rs]), 1)} | {f(median([int(refs[r.seed].drivers[1]["pos"]) for r in rs if r.seed in refs]), 1)} |')
    return lines if found else ['NOT TESTED (keine Rennen mit `stoplap=`)']


def long_main(races):
    dry = long_races(races)
    print(f'## S5-29 Läufe\n\nRennen gelesen: {len(races)}; Encore und Legendary Set trocken (Slot 1 als KI): {len(dry)}; mit Wetter: {sum(len(long_races(races, sc)) for sc in {r.scenario for r in races.values() if r.scenario != "-"})}\n')
    print('## Stoppzeitpunkte (trocken)\n')
    print('\n'.join(stop_timing_table(races)))
    print('\n## Stints und Zeitkosten je Strecke (trocken)\n')
    print('\n'.join(stop_by_track(races)))
    print('\n## Zählt der Zeitpunkt? (trocken)\n')
    print('\n'.join(timing_matters(races)))
    print('\n## Gründe der Stopps (trocken)\n')
    print('\n'.join(reason_table(races)))
    print('\n## Endphase und Restreifen (trocken)\n')
    print('\n'.join(end_phase_table(races)))
    print('\n## Zwangsspiralen und Schäden (trocken)\n')
    print('\n'.join(spiral_table(races)))
    for sc in sorted({r.scenario for r in races.values() if r.profile in LONG and r.scenario != '-'}):
        print(f'\n## Wetter {sc}: Stoppzeitpunkte\n')
        print('\n'.join(stop_timing_table(races, sc)))
        print(f'\n## Wetter {sc}: Endphase\n')
        print('\n'.join(end_phase_table(races, sc)))
    print('\n## Wetter gegen trocken\n')
    print('\n'.join(weather_long(races)))
    print('\n## Gegenversuch: ein bestellter Stopp in Runde k (Slot 1)\n')
    print('\n'.join(sweep_table(races)))
    print('\n## Schrittzeit des Harness (kein Engine-Wert)\n')
    print('\n'.join(tick_table(races)))
    bad = integrity(races)
    print(f'\n## Integrität\n\nVerletzungen: {len(bad)}')
    for key, why in bad:
        print(f'- {key}: {why}')
    return 0


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    mode = argv[0] if argv[0] in ('--rounds', '--long') else None
    if mode:
        argv = argv[1:]
    races = parse(argv)
    if mode == '--rounds':
        return rounds_main(races)
    if mode == '--long':
        return long_main(races)
    rows = cell_rows(races)
    print(f'## Läufe\n\nRennen gelesen: {len(races)}; Matrixrennen (trocken, Standard-Mensch): {len(base_races(races))}; Varianten: {sum(1 for r in races.values() if r.pack == 'shipped' and r.slot == 'autopilot') - len(base_races(races))}; ohne Pack-Pace (Messung): {sum(1 for r in races.values() if r.pack != 'shipped')}; Slot 1 als KI (Messung): {sum(1 for r in races.values() if r.slot == 'ai')}\n')
    print('## Matrix 5 Strecken x 5 Profile\n')
    print('\n'.join(matrix_table(rows)))
    print('\n## Ereignisse je Zelle (Summe über die Saaten)\n')
    print('\n'.join(event_table(rows)))
    print('\n## Rundentempo (Median aller Runden ohne Startrunde, s) je Profil\n')
    print('\n'.join(pace_ladder(rows)))
    print('\n## Beste Runde (Median der besten Runden der KI-Fahrer ohne Slot 1, s) je Profil\n')
    print('\n'.join(pace_ladder(rows, 'best_median')))
    print('\n## Fahrer: Median Platz je Profil (alle Matrixrennen)\n')
    print('\n'.join(driver_table(races)))
    print('\n## Boxenstopps je Profil\n')
    print('\n'.join(stop_table(races)))
    print('\n## Menschen-Slot gegen das Feld\n')
    print('\n'.join(human_slot(races)))
    print('\n## Varianten (Regen/Schnee, gedrehte Menschen-Karts)\n')
    print('\n'.join(variants(races)))
    print('\n## Messung ohne Pack-Pace-Kopplung (O-02, nur Messung, `rubber_band` 0 im Speicher dieses Prozesses)\n')
    print('\n'.join(pack_table(races)))
    print('\n## Slot 1 als KI (O-115, nur Messung: Boxen- und Reifenentscheidungen der KI im Menschen-Slot)\n')
    print('\n'.join(slot_table(races)))
    bad = integrity(races)
    print(f'\n## Integrität\n\nVerletzungen: {len(bad)}')
    for key, why in bad:
        print(f'- {key}: {why}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
