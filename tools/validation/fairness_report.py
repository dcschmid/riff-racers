#!/usr/bin/env python3
"""Sprint 5 S5-30: fairness audit tables from the raw `FA` lines of tools/validation/fairness_probe.lua.

    python3 tools/validation/fairness_report.py <raw file> [...]

Raw files hold `### <name>` headers and `FA ...` lines. A race is identified by (profile, track, race seed, weather seed, scenario, mode); the later file wins on a repeat.
Nothing here decides anything: the tables are what the audit reads (integrity, respawns, pace coupling, the head of the race, the type of the participant, the weather).
Not measured means not in the raw lines; the report says NOT MEASURED where a table has no rows.
"""
import re
import sys
from collections import defaultdict
from statistics import median

DT = 1 / 60
KV = re.compile(r'(\w+)=(\S+)')
HEAD = re.compile(r'^FA (RACE|TIME|LAP|PACE|SPEED|RECOVERY|JUMP|SWAP|ORDER|DIGEST) (\w+) (\w+) (\d+) (\d+) (\S+) (\S+)(?: #(\d+))?(?: (.*))?$')


def num(text):
    try:
        return float(text)
    except ValueError:
        return text


class Race:
    def __init__(self, key):
        self.key = key
        self.profile, self.track, self.seed, self.wseed, self.scenario, self.mode = key
        self.fields = {}
        self.time = {}        # driver -> dict
        self.laps = {}        # driver -> [lap time]
        self.pace = {}        # driver -> (chased, lifted, [(chase, lift)])
        self.speed = {}       # driver -> dict
        self.recoveries = []
        self.jumps = []
        self.swaps = []
        self.order = {}
        self.digest = None


def parse(paths):
    races = {}
    for path in paths:
        with open(path) as handle:
            for line in handle:
                line = line.rstrip('\n')
                m = HEAD.match(line)
                if not m:
                    continue
                kind, profile, track, seed, wseed, scenario, mode, driver, rest = m.groups()
                key = (profile, track, int(seed), int(wseed), scenario, mode)
                race = races.setdefault(key, Race(key))          # JUMP, RECOVERY and SWAP lines come before the RACE line of their race (they are printed during the race)
                if kind == 'RACE':
                    race.fields = {k: num(v) for k, v in KV.findall(rest or '')}
                elif kind == 'TIME':
                    race.time[int(driver)] = {k: num(v) for k, v in KV.findall(rest)}
                elif kind == 'LAP':
                    race.laps[int(driver)] = [float(x) for x in rest.split(',')] if rest else []
                elif kind == 'PACE':
                    f = dict(KV.findall(rest))
                    laps = []
                    for piece in f['laps'].split(','):
                        laps.append(tuple(float(x) for x in piece.split('/')) if '/' in piece else (None, None))
                    race.pace[int(driver)] = (float(f['chased']), float(f['lifted']), laps)
                elif kind == 'SPEED':
                    race.speed[int(driver)] = {k: num(v) for k, v in KV.findall(rest)}
                elif kind == 'RECOVERY':
                    d = {k: num(v) for k, v in KV.findall(rest)}
                    d['id'] = int(driver)
                    race.recoveries.append(d)
                elif kind == 'JUMP':
                    d = {k: num(v) for k, v in KV.findall(rest)}
                    d['id'] = int(driver)
                    race.jumps.append(d)
                elif kind == 'SWAP':
                    # the SWAP line has no driver number: `lap=` is the first field, the regex took it as nothing; re-read
                    pass
                elif kind == 'ORDER':
                    race.order = {k: num(v) for k, v in KV.findall(rest or '')}
                elif kind == 'DIGEST':
                    race.digest = (rest or '').strip() or mode
    return races


SWAP = re.compile(r'^FA SWAP (\w+) (\w+) (\d+) (\d+) (\S+) (\S+) lap=(\d+) frac=(\S+) head=(\d+)->(\d+) second=(\d+)->(\d+) gap_m=(\S+) dist_m=(\S+)$')
DIG = re.compile(r'^FA DIGEST (\w+) (\w+) (\d+) (\d+) (\S+) (\S+) (\w+)$')


def parse_all(paths):
    races = parse(paths)
    for path in paths:
        with open(path) as handle:
            for line in handle:
                m = SWAP.match(line.rstrip('\n'))
                if m:
                    race = races.get((m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), m.group(5), m.group(6)))
                    if race:
                        race.swaps.append({'lap': int(m.group(7)), 'frac': float(m.group(8)), 'head_from': int(m.group(9)), 'head_to': int(m.group(10)),
                                           'gap_m': float(m.group(13)), 'dist_m': float(m.group(14))})
                    continue
                m = DIG.match(line.rstrip('\n'))
                if m:
                    race = races.get((m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), m.group(5), m.group(6)))
                    if race:
                        race.digest = m.group(7)
    return races


def f(value, digits=1, sign=False):
    if value is None:
        return '-'
    return f'{value:+.{digits}f}' if sign else f'{value:.{digits}f}'


def med(values):
    values = [v for v in values if v is not None]
    return median(values) if values else None


def shipped(races, mode='-'):
    return [r for r in races.values() if r.mode == mode and r.scenario == '-']


def unexplained_jumps(race):
    """A move beyond what the kart could drive is explained when the same driver was respawned in the same step (a recovery is a move by design; its own table follows).
    The raw lines of the first probe version flagged these too (the respawn event was matched one step early), so the match is made here, by driver and time."""
    respawns = {}
    for d in race.recoveries:
        respawns.setdefault(d['id'], []).append(d['t'])
    return sum(1 for j in race.jumps if not any(abs(j['t'] - t) < 0.02 for t in respawns.get(j['id'], [])))


# ---- 1. integrity -------------------------------------------------------------------------------------------------------------------------------------------------
def integrity_table(races):
    lines = ['| Profil | Rennen | alle 12 im Ziel | Sprünge (unerklärte Bewegung) | Zeitschritt nicht genau 1/60 s | Rundensumme = Zielzeit | letzter Gate = Zielzeit | Zielzeit im Schritt des Zieleinlaufs | Platz = Reihenfolge der Zielzeiten | Höchsttempo gegen eigene Obergrenze | Ticks über der Obergrenze |', '|---|---|---|---|---|---|---|---|---|---|---|']
    groups = defaultdict(list)
    for r in races.values():
        groups[r.profile].append(r)          # every race, the ones with a scaled slot 1 and a pack pace of 0 too: the checks do not depend on the mode
    for profile in ('warm_up', 'opening_act', 'headliner', 'encore', 'legendary_set'):
        rs = groups.get(profile)
        if not rs:
            continue
        drivers = sum(len(r.time) for r in rs)
        ok_sum = ok_gate = ok_tick = ok_place = 0
        for r in rs:
            for t in r.time.values():
                if t['finished'] != 'true':
                    continue
                ok_sum += abs(t['lapsum'] - t['finish']) < 1e-6
                ok_gate += abs(t['lastgate'] - t['finish']) < 1e-9
                ok_tick += -1e-9 <= t['tick_minus_finish'] <= DT + 1e-9
                ok_place += t['order_place'] == t['expected_place'] == t['position']
        fin = sum(1 for r in rs if int(r.fields.get('finished', 0)) == int(r.fields.get('drivers', 12)))
        jumps = sum(unexplained_jumps(r) for r in rs)
        bad = sum(int(r.order.get('elapsed_bad', 0)) for r in rs)
        peak = max(s['peak_ratio'] for r in rs for s in r.speed.values())
        over = sum(int(s['ticks_over_ceiling']) for r in rs for s in r.speed.values())
        lines.append(f'| {profile} | {len(rs)} | {fin} von {len(rs)} | {jumps} | {bad} | {ok_sum} von {drivers} | {ok_gate} von {drivers} | {ok_tick} von {drivers} | {ok_place} von {drivers} | {peak:.3f} | {over} |')
    return lines


# ---- 2. respawns --------------------------------------------------------------------------------------------------------------------------------------------------
def recovery_table(races):
    lines = ['| Grund | Typ von Slot | Respawns | Gate-Zustand geändert | Rundenuhr verschoben | Gewinn der Rangzahl (m, Median) | größter Gewinn (m) | Respawns mit Gewinn über 0 |', '|---|---|---|---|---|---|---|---|']
    rows = defaultdict(list)
    for r in races.values():
        for d in r.recoveries:
            rows[(str(d['reason']), str(d['type']))].append(d)
    if not rows:
        return ['NOT MEASURED (keine Respawns in den Läufen)']
    for (reason, typ), ds in sorted(rows.items(), key=lambda kv: -len(kv[1])):
        changed = sum(1 for d in ds if d['dpassed'] or d['dlaps'] or d['dgates'])
        clock = sum(1 for d in ds if abs(d['dlapstart']) > 1e-9)
        gains = [d['gain_m'] for d in ds]
        lines.append(f'| {reason} | {typ} | {len(ds)} | {changed} | {clock} | {f(med(gains), 1, True)} | {f(max(gains), 1, True)} | {sum(1 for g in gains if g > 0)} |')
    return lines


# ---- 3. pace coupling ---------------------------------------------------------------------------------------------------------------------------------------------
def lap_effect(races, key, low, high, profiles=('headliner',), exclude_slot1=True):
    """Lap time of the laps with a mean coupling value >= high against the laps < low, as a ratio to the driver's own median lap of that race (lap 1 and the stop laps are
    outliers of their own and move the median little; the ratio is of the median over many laps)."""
    hi, lo = [], []
    for r in races.values():
        if r.profile not in profiles or r.mode != '-' or r.scenario != '-':
            continue
        for i, (_, _, laps) in r.pace.items():
            if exclude_slot1 and i == 1:
                continue
            times = r.laps.get(i, [])
            if len(times) < 4:
                continue
            base = median(times[1:])
            for lap, (c, l) in enumerate(laps):
                if lap == 0 or c is None or lap >= len(times):
                    continue
                v = c if key == 'chase' else l
                (hi if v >= high else lo if v < low else []).append(times[lap] / base)
    return med(hi), len(hi), med(lo), len(lo)


def pace_table(races):
    lines = ['| Profil | Rennen | Fahrer-Rennen | Sekunden in Verfolgung (Median je Fahrer) | Sekunden im Gas-Heben (Median) | größter Verfolgungsgrad einer Runde | größtes Heben einer Runde |', '|---|---|---|---|---|---|---|']
    for profile in ('warm_up', 'headliner', 'legendary_set'):
        rs = [r for r in shipped(races) if r.profile == profile]
        if not rs:
            continue
        chased = [c for r in rs for i, (c, _, _) in r.pace.items() if i != 1]
        lifted = [l for r in rs for i, (_, l, _) in r.pace.items() if i != 1]
        maxc = max((c for r in rs for _, _, laps in r.pace.values() for c, _ in laps if c is not None), default=None)
        maxl = max((l for r in rs for _, _, laps in r.pace.values() for _, l in laps if l is not None), default=None)
        lines.append(f'| {profile} | {len(rs)} | {len(chased)} | {f(med(chased))} | {f(med(lifted))} | {f(maxc, 2)} | {f(maxl, 2)} |')
    return lines


def effect_table(races):
    lines = ['| Wirkung | Runden mit Wert (Verhältnis zur eigenen Median-Runde, Median) | Runden ohne (Median) | Unterschied |', '|---|---|---|---|']
    for key, low, high, label in (('chase', 0.1, 0.5, 'Verfolgung (Grad ab 0,5 gegen unter 0,1)'), ('lift', 0.05, 0.5, 'Gas-Heben des Führenden (Grad ab 0,5 gegen unter 0,05)')):
        hi, nh, lo, nl = lap_effect(races, key, low, high)
        diff = None if hi is None or lo is None else (hi - lo) * 100
        lines.append(f'| {label} | {f(hi, 4)} ({nh}) | {f(lo, 4)} ({nl}) | {f(diff, 2, True)} % |')
    return lines


# ---- 4. a player far behind / far ahead ----------------------------------------------------------------------------------------------------------------------------
def field_laps(r):
    return [t for i, ts in r.laps.items() if i != 1 for t in ts[1:]]


def slot_table(races):
    lines = ['| Strecke | Slot 1 | Platz Slot 1 | Rückstand/Vorsprung Slot 1 am Ziel (s) | KI-Feld Median-Runde (s) | gegen Grundrennen (s) | KI-Feld Median Verfolgungsgrad | KI-Feld Median Heben | KI-Feld Rennzeit Median (s) | gegen Grundrennen (s) |', '|---|---|---|---|---|---|---|---|---|---|']
    found = False
    for track in sorted({r.track for r in races.values()}):
        base = races.get(('headliner', track, 731, 11, '-', '-'))
        if not base:
            continue
        for mode, label in (('-', 'Grundrennen'), ('slow1=0.85', '15 % langsamer'), ('fast1=1.08', '8 % schneller')):
            r = races.get(('headliner', track, 731, 11, '-', mode))
            if not r:
                continue
            found = True
            ai = median([t['finish'] for i, t in r.time.items() if i != 1])
            ai_base = median([t['finish'] for i, t in base.time.items() if i != 1])
            slot = r.time[1]
            lap_now, lap_base = median(field_laps(r)), median(field_laps(base))
            lines.append(f'| `{track}` | {label} | {int(slot["position"])} | {f(slot["finish"] - ai, 1, True)} | {f(lap_now, 2)} | {f(lap_now - lap_base, 2, True)} | '
                         f'{f(med([c / r.fields["laps"] for i, (c, _, _) in r.pace.items() if i != 1]), 1)} | {f(med([l / r.fields["laps"] for i, (_, l, _) in r.pace.items() if i != 1]), 1)} | {f(ai, 1)} | {f(ai - ai_base, 1, True)} |')
    return lines if found else ['NOT MEASURED (keine Läufe mit slow1/fast1)']


def runaway_table(races):
    """The player far ahead (slot 1 at 1.08 x its top speed) over several seeds: how much faster is the field of eleven, with the shipped pack pace and, as a control, with it off.
    Not a prediction for a human: the stand-in for "far ahead" is a faster autopilot (documented in the probe)."""
    lines = ['| Strecke | Saat | Feld Median-Rennzeit Grundrennen (s) | mit Slot 1 8 % schneller (s) | Unterschied (s) | ohne Pack-Pace: Grundrennen (s) | ohne Pack-Pace, Slot 1 8 % schneller (s) | Unterschied (s) | Platz Slot 1 (mit / ohne) |', '|---|---|---|---|---|---|---|---|---|']
    found, with_pack, without, matched = False, [], [], []

    def field(r):
        return median([t['finish'] for i, t in r.time.items() if i != 1])

    for key in sorted(races):
        profile, track, seed, wseed, scenario, mode = key
        if mode != 'fast1=1.08' or scenario != '-':
            continue
        base, fast = races.get((profile, track, seed, wseed, '-', '-')), races[key]
        if not base:
            continue
        found = True
        d = field(fast) - field(base)
        with_pack.append(d)
        control = races.get((profile, track, seed, wseed, '-', 'pack0')), races.get((profile, track, seed, wseed, '-', 'pack0+fast1=1.08'))
        if control[0] and control[1]:
            d0 = field(control[1]) - field(control[0])
            without.append(d0)
            matched.append(d)
            extra = f'{f(field(control[0]), 1)} | {f(field(control[1]), 1)} | {f(d0, 1, True)} | {int(fast.time[1]["position"])} / {int(control[1].time[1]["position"])}'
        else:
            extra = '- | - | - | ' + str(int(fast.time[1]['position'])) + ' / -'
        lines.append(f'| `{track}` | {seed} | {f(field(base), 1)} | {f(field(fast), 1)} | {f(d, 1, True)} | {extra} |')
    if not found:
        return ['NOT MEASURED (keine Läufe mit fast1)']
    lines.append('')
    lines.append(f'Alle {len(with_pack)} Rennen mit Pack-Pace: Median {f(median(with_pack), 1, True)} s, Spanne {f(min(with_pack), 1, True)} bis {f(max(with_pack), 1, True)} s. '
                 f'Die {len(without)} Rennen mit Gegenprobe: mit Pack-Pace Median {f(median(matched), 1, True) if matched else "NOT MEASURED"} s, ohne Pack-Pace Median {f(median(without), 1, True) if without else "NOT MEASURED"} s')
    return lines


# ---- 5. the head of the race --------------------------------------------------------------------------------------------------------------------------------------
def head_table(races):
    lines = ['| Profil | Rennen | Sieger war Führender zu Beginn der letzten Runde | Sieger unter den ersten drei zu Beginn der letzten Runde | Abstand 1.–2. zu Beginn der letzten Runde (m, Median) | Wechsel an der Spitze im ganzen Rennen | Wechsel an der Spitze in der letzten Runde | davon innerhalb der letzten 5 % der Runde | davon mit den zwei Karts weiter als 8 m auseinander | Wechsel im ganzen Rennen mit den zwei Karts weiter als 8 m auseinander | davon mit Rangzahl-Abstand höchstens 2 m |', '|---|---|---|---|---|---|---|---|---|---|---|']
    for profile in ('warm_up', 'headliner', 'legendary_set'):
        rs = [r for r in shipped(races) if r.profile == profile and r.order.get('lead_at_last_lap', '-') != '-']
        if not rs:
            continue
        same = top3 = 0
        gaps, last_swaps, near_line, far = [], 0, 0, 0
        head_all = head_far = head_far_tie = 0
        for r in rs:
            lead = [int(x) for x in str(r.order['lead_at_last_lap']).split(',')]
            winner = int(r.order['winner'])
            same += lead[0] == winner
            top3 += winner in lead
            gaps.append(r.order['gap_m'])
            for s in r.swaps:
                if s['head_from'] == s['head_to']:
                    continue          # only the second place changed: not a change at the head
                head_all += 1
                if s['dist_m'] > 8:
                    head_far += 1
                    head_far_tie += s['gap_m'] <= 2
                if s['lap'] == int(r.fields['laps']):
                    last_swaps += 1
                    near_line += s['frac'] >= 0.95
                    far += s['dist_m'] > 8
        lines.append(f'| {profile} | {len(rs)} | {same} von {len(rs)} | {top3} von {len(rs)} | {f(med(gaps))} | {head_all} | {last_swaps} | {near_line} | {far} | {head_far} | {head_far_tie} |')
    return lines


# ---- 6. the type of the participant ------------------------------------------------------------------------------------------------------------------------------
def type_table(races):
    lines = ['| Profil | Strecke | Saat | Wetter | Fingerabdruck Slot 1 als Mensch | Slot 1 als KI | gleich | Zielzeiten aller zwölf gleich |', '|---|---|---|---|---|---|---|---|']
    found = False
    for r in sorted(races.values(), key=lambda race: race.key):
        if r.mode != 'slotai':
            continue
        h = races.get((r.profile, r.track, r.seed, r.wseed, r.scenario, '-'))
        if not h:
            continue
        found = True
        same_times = all(h.time[i]['finish'] == r.time[i]['finish'] for i in h.time if i in r.time)
        lines.append(f'| {r.profile} | `{r.track}` | {r.seed} | {r.scenario} | {h.digest} | {r.digest} | {"ja" if h.digest == r.digest else "NEIN"} | {"ja" if same_times else "NEIN"} |')
    return lines if found else ['NOT MEASURED (keine Läufe mit slotai)']


# ---- 7. weather -----------------------------------------------------------------------------------------------------------------------------------------------------
def weather_table(races):
    """What the weather costs: the field of eleven AI drivers against the same race dry, and slot 1 against the same race dry. With slot 1 typed "ai" it picks its tyres by the same
    forecast as the field (`slotai`), with the autopilot of the human slot it starts on the dry set and never changes it (the harness has no human to choose): the rows say which."""
    lines = ['| Strecke | Wetter | Slot 1 | Feld Median gegen trocken (s) | Slot 1 gegen trocken (s) | Slot 1 gegen Feld (s) | Spanne der KI (s) | Slot 1 Platz trocken / Wetter | Höchsttempo gegen Obergrenze |', '|---|---|---|---|---|---|---|---|---|']
    found = False
    for r in sorted(races.values(), key=lambda race: race.key):
        if r.scenario == '-' or r.mode not in ('-', 'slotai'):
            continue
        dry = races.get((r.profile, r.track, r.seed, 11, '-', r.mode))
        if not dry:
            continue
        found = True
        ai = [t['finish'] - dry.time[i]['finish'] for i, t in r.time.items() if i != 1]
        slot = r.time[1]['finish'] - dry.time[1]['finish']
        peak = max(s['peak_ratio'] for s in r.speed.values())
        label = 'Autopilot (Mensch-Slot)' if r.mode == '-' else 'KI-Entscheidungen'
        lines.append(f'| `{r.track}` | {r.scenario} | {label} | {f(median(ai), 1, True)} | {f(slot, 1, True)} | {f(slot - median(ai), 1, True)} | {f(min(ai), 1, True)}..{f(max(ai), 1, True)} | '
                     f'{int(dry.time[1]["position"])} / {int(r.time[1]["position"])} | {peak:.3f} |')
    return lines if found else ['NOT MEASURED (keine Wetterläufe)']


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    races = parse_all(argv)
    print(f'## S5-30 Läufe\n\nRennen gelesen: {len(races)}\n')
    for title, table in (('Integrität (Zeit, Reihenfolge, Bewegung, Obergrenze)', integrity_table), ('Respawns', recovery_table), ('Pack-Pace: Umfang', pace_table),
                         ('Pack-Pace: Wirkung auf die Rundenzeit', effect_table), ('Spieler weit hinten / weit vorn (Slot 1 skaliert)', slot_table), ('Spieler weit vorn über mehrere Saaten, mit und ohne Pack-Pace', runaway_table),
                         ('Die Spitze und die letzte Runde', head_table), ('Typ des Teilnehmers (Slot 1 als Mensch gegen als KI)', type_table), ('Wetter', weather_table)):
        print(f'## {title}\n')
        print('\n'.join(table(races)))
        print()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
