#!/usr/bin/env python3
"""S5-27: the difficulty test matrix (5 tracks x 5 profiles) from the raw lines of tools/validation/difficulty_matrix_probe.lua.

    python3 tools/validation/difficulty_matrix_report.py <raw file> [<raw file> ...]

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
        with open(path) as handle:
            for line in handle:
                line = line.rstrip('\n')
                if line.startswith('### '):
                    current = {}          # one block per race: the DM lines of two blocks never meet (same profile/track/seed can come with another human or pack setting)
                    continue
                m = RACE.match(line)
                if m:
                    race = Race(m.group(1), m.group(2), m.group(3), m.group(4), m.group(5), m.group(6))
                    current[(race.profile, race.track, race.seed, race.wseed, race.scenario)] = race
                    races[race.key] = race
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


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    races = parse(argv)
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
