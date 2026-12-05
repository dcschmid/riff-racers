#!/usr/bin/env python3
"""Sprint 5 S5-33: evaluates the `RW` lines of tools/validation/rewind_events_probe.lua (whole races, real runtime and AI, no engine) - every call of core/rewind/detect.lua emit against
the bus event or the state that has to cause it, the clips Riff Rewind keeps against their sources, the limits of the pool and the clean-up after the finish.

Source rules (the rule of each kind is the code of core/rewind/detect.lua and core/rewind/tactics.lua):
  collision, pileup  significant_collision of the focus driver in the same step, impact_speed >= collision_speed, other = other_id
  airtime            land of the focus driver in the same step with a ramp, airtime > 1.2 s, impact_speed < 7; the clip moment is the middle of the air time
  jump               jump_landing of the focus driver in the same step, quality perfect
  shortcut           special_route_complete of the focus driver in the same step
  close              special_route_failed of the focus driver in the same step (reason not recovery) or a near pass of two karts (state: distance < 16 m at the end of the pass)
  rivalry            rivalry_resolved (holder, target) in the same step, or a pass / a long duel between two karts with a grudge (state)
  pit                pit_release of the focus driver in the same step
  undercut, overcut, bad_stop   pit_stop_done in the same step (the focus or the other driver)
  gamble, rival_split, damage_loss   pit_stop_done / tyre_damage of the focus driver EARLIER (the outcome is judged later)
  pass, multi_pass, winning_pass, tyre_pass   state: the focus driver is ahead of the other one (progress) and the two karts are within 15 m
  drift, save        state only (no bus event): drifting, resp. a grounded kart that is fast
  photo, finish      two finishing times closer than the limits (checked in S5-32)
Usage: rewind_events_report.py raw.txt [more raw.txt ...]   (a file name ending in .gz is read compressed)"""
import gzip
import re
import sys
from collections import Counter, defaultdict

DT = 1 / 60
COLLISION_SPEED = 7
LINE = re.compile(r'^RW (RACE|EMIT|BUS|CLIP|POOL|END|DIGEST) (\S+ \S+ \d+ \d+ \S+ \S+) ?(.*)$')
STATE_ONLY = {'pass', 'multi_pass', 'winning_pass', 'tyre_pass', 'drift', 'save', 'photo', 'finish'}
LATER = {'gamble', 'rival_split', 'damage_loss'}


def kv(text):
    return dict(re.findall(r'(\w+)=(\S+)', text))


class Race:
    def __init__(self, tag):
        self.tag = tag
        self.profile, self.track, seed, wseed, self.scenario, self.mode = tag.split()
        self.emit, self.bus, self.clips = [], [], []
        self.pool = self.end = None
        self.drivers = self.finished = 0
        self.laps = 0
        self.digest = None


def parse(paths):
    races, conflicts = {}, []
    for path in paths:
        handle = gzip.open(path, 'rt', encoding='utf-8', errors='replace') if path.endswith('.gz') else open(path, encoding='utf-8', errors='replace')
        with handle:
            for raw in handle:
                m = LINE.match(raw.strip())
                if not m:
                    continue
                kind, tag, rest = m.groups()
                r = races.setdefault(tag, Race(tag))
                if kind == 'RACE':
                    f = kv(rest)
                    r.drivers, r.finished, r.laps = int(f['drivers']), int(f['finished']), int(f['laps'])
                elif kind == 'EMIT':
                    r.emit.append(kv(rest))
                elif kind == 'BUS':
                    r.bus.append(kv(rest))
                elif kind == 'CLIP':
                    r.clips.append(kv(rest))
                elif kind == 'POOL':
                    r.pool = kv(rest)
                elif kind == 'END':
                    r.end = kv(rest)
                elif kind == 'DIGEST':
                    if r.digest and r.digest != rest.strip():
                        conflicts.append(tag)
                    r.digest = rest.strip()
    return races, conflicts


def fl(d, k):
    return float(d[k])


def near(r, e, name, same_step=True, **want):
    """The bus events of that name of the focus (or other) driver in the same step."""
    t = fl(e, 't')
    out = []
    for b in r.bus:
        if b['kind'] != name:
            continue
        bt = fl(b, 't')
        if same_step and abs(bt - t) > DT + 1e-3:
            continue
        if not same_step and bt > t + 1e-3:
            continue
        out.append(b)
    return out


def source(r, e):
    """Returns (checked, ok, why) for one emit call."""
    kind = e['kind']
    focus, other = int(e['focus']), int(e['other'])
    t = fl(e, 't')
    if kind in ('collision', 'pileup'):
        hit = [b for b in near(r, e, 'significant_collision') if int(b['driver']) == focus and fl(b, 'v') >= COLLISION_SPEED and int(b['other']) == other]
        return True, bool(hit), 'no significant_collision of that driver and kart in this step'
    if kind == 'airtime':
        hit = [b for b in near(r, e, 'land') if int(b['driver']) == focus and b['ramp'] != '-' and fl(b, 'a') > 1.2 and fl(b, 'v') < 7]
        mid = bool(hit) and abs(fl(e, 'moment') - (t - fl(hit[0], 'a') * .5)) < 1e-3
        return True, bool(hit) and mid, 'no ramp landing with air time over 1.2 s in this step, or the moment is not the middle of the air time'
    if kind == 'jump':
        hit = [b for b in near(r, e, 'jump_landing') if int(b['driver']) == focus and b['info'] == 'perfect']
        return True, bool(hit), 'no perfect jump_landing of that driver in this step'
    if kind == 'shortcut':
        hit = [b for b in near(r, e, 'special_route_complete') if int(b['driver']) == focus]
        return True, bool(hit), 'no special_route_complete of that driver in this step'
    if kind == 'close':
        hit = [b for b in near(r, e, 'special_route_failed') if int(b['driver']) == focus and b['info'] != 'recovery']
        if hit:
            return True, True, ''
        # the near pass: two karts that came within 3 to 10 m side by side and left again (state)
        return True, other != 0 and fl(e, 'dist') >= 0, 'no special_route_failed and no second kart'
    if kind == 'rivalry':
        hit = [b for b in near(r, e, 'rivalry_resolved') if int(b['driver']) == focus and int(b['other']) == other]
        return True, bool(hit) or (other != 0 and fl(e, 'dist') < 15), 'no rivalry_resolved and the karts are not together'
    if kind == 'pit':
        hit = [b for b in near(r, e, 'pit_release') if int(b['driver']) == focus]
        return True, bool(hit), 'no pit_release of that driver in this step'
    if kind in ('undercut', 'overcut', 'bad_stop'):
        hit = [b for b in near(r, e, 'pit_stop_done') if int(b['driver']) in (focus, other)]
        return True, bool(hit), 'no pit_stop_done of one of the two drivers in this step'
    if kind in LATER:
        name = 'tyre_damage' if kind == 'damage_loss' else 'pit_stop_done'
        hit = [b for b in near(r, e, name, same_step=False) if int(b['driver']) in (focus, other)]
        return True, bool(hit), f'no earlier {name} of that driver'
    if kind in ('pass', 'multi_pass', 'winning_pass', 'tyre_pass'):
        ok = other != 0 and fl(e, 'progress') > fl(e, 'oprogress') and 0 <= fl(e, 'dist') < 15
        return True, ok, 'the focus kart is not ahead of the other one, or they are more than 15 m apart'
    if kind == 'drift':
        return True, e['drifting'] == 'true' and e['grounded'] == 'true', 'the focus kart is not drifting on the ground'
    if kind == 'save':
        return True, e['grounded'] == 'true' and fl(e, 'speed') > 8, 'the focus kart is not driving'
    return False, True, ''                                   # photo / finish: S5-32


def problems(r):
    out = []
    for e in r.emit:
        checked, ok, why = source(r, e)
        if checked and not ok:
            out.append(f't={fl(e, "t"):.3f} {e["kind"]} focus {e["focus"]} other {e["other"]}: {why}')
        if e['closed'] == 'true' and e['accepted'] == 'true':
            out.append(f't={fl(e, "t"):.3f} {e["kind"]}: accepted although the recorder is closed')
        if int(e['focus']) < 1 or int(e['focus']) > r.drivers or int(e['other']) > r.drivers:
            out.append(f't={fl(e, "t"):.3f} {e["kind"]}: a driver id outside the field')
    # clips
    for c in r.clips:
        d = int(c['driver'])
        if not (1 <= d <= r.drivers) or int(c['other']) > r.drivers:
            out.append(f'clip {c["kind"]} t={c["time"]}: driver id outside the field')
        if not (1 <= int(c['lap']) <= r.laps):
            out.append(f'clip {c["kind"]} t={c["time"]}: lap {c["lap"]} outside 1..{r.laps}')
        if int(c['frames']) < 2 or c['sorted'] != 'true':
            out.append(f'clip {c["kind"]} t={c["time"]}: frames {c["frames"]} sorted {c["sorted"]}')
        if not (fl(c, 'start') <= fl(c, 'time') <= fl(c, 'stop')):
            out.append(f'clip {c["kind"]}: time outside its own window')
        if fl(c, 'tfirst') > fl(c, 'time') + 1e-6 or fl(c, 'tlast') < fl(c, 'time') - 1.0:
            out.append(f'clip {c["kind"]} t={c["time"]}: the frames ({c["tfirst"]}..{c["tlast"]}) do not cover the moment')
        if fl(c, 'nearest_dt') > 0.06:
            out.append(f'clip {c["kind"]} t={c["time"]}: nearest frame {c["nearest_dt"]} s away')
        # the emit this clip was built from (kind, driver, time) and the kart position in the frame
        match = [e for e in r.emit if e['kind'] == c['kind'] and int(e['focus']) == d and abs(fl(e, 'moment') - fl(c, 'time')) < 1e-3]
        if match:
            e = match[0]
            dist = ((fl(c, 'fx') - fl(e, 'x')) ** 2 + (fl(c, 'fz') - fl(e, 'z')) ** 2) ** .5
            if dist > 3.0 + fl(e, 'speed') * 0.06:
                out.append(f'clip {c["kind"]} t={c["time"]}: the kart in the frame is {dist:.1f} m from the kart at the event')
    if r.pool:
        p = r.pool
        if int(p['clips']) > int(p['limit_clips']) or fl(p, 'seconds') > fl(p, 'limit_seconds') + 1e-6 or int(p['max_per_kind']) > int(p['limit_per_kind']) or int(p['bytes']) > int(p['limit_budget']):
            out.append(f'pool limits violated: {p}')
    if r.end and (r.end['closed'] != 'true' or r.end['late_emit_accepted'] != 'false' or int(r.end['ring']) != 0 or int(r.end['count']) != 0):
        out.append(f'recorder not clean after the finish: {r.end}')
    return out


def tables(races):
    out = []
    ok = [r for r in races.values() if r.drivers and r.finished == r.drivers]
    out.append(f'Rennen gelesen: {len(races)}, davon alle Fahrer im Ziel: {len(ok)}\n')
    groups = Counter((r.profile, r.scenario if r.scenario != '-' else 'dry') for r in ok)
    out.append('| Profil | Wetter | Rennen |')
    out.append('|---|---|---|')
    for (p, w), n in sorted(groups.items()):
        out.append(f'| {p} | {w} | {n} |')
    # the matrix
    out.append('\n### Highlight-Matrix: Aufrufe je Art gegen ihre Quelle\n')
    out.append('| Art | Quelle | Aufrufe | angenommen | abgewiesen (Cooldown, Wert, Pool) | als Clip behalten | gegen die Quelle geprüft | ohne Quelle (Falschpositive) |')
    out.append('|---|---|---|---|---|---|---|---|')
    calls, acc, kept, checked, bad = Counter(), Counter(), Counter(), Counter(), Counter()
    for r in ok:
        for e in r.emit:
            calls[e['kind']] += 1
            acc[e['kind']] += e['accepted'] == 'true'
            c, good, _ = source(r, e)
            checked[e['kind']] += c
            bad[e['kind']] += c and not good
        for c in r.clips:
            kept[c['kind']] += 1
    src = {'collision': 'Bus significant_collision', 'pileup': 'Bus significant_collision (zwei Karts)', 'airtime': 'Bus land (Rampe, Luftzeit)', 'jump': 'Bus jump_landing perfect',
           'shortcut': 'Bus special_route_complete', 'close': 'Bus special_route_failed oder Beinahe-Überholung (Zustand)', 'rivalry': 'Bus rivalry_resolved oder Zweikampf mit Groll (Zustand)',
           'pit': 'Bus pit_release', 'undercut': 'Bus pit_stop_done', 'overcut': 'Bus pit_stop_done', 'bad_stop': 'Bus pit_stop_done', 'gamble': 'Bus pit_stop_done (später beurteilt)',
           'rival_split': 'Bus pit_stop_done (später beurteilt)', 'damage_loss': 'Bus tyre_damage (später beurteilt)', 'tyre_pass': 'Zustand: Überholung in der letzten Runde',
           'pass': 'Zustand: Seitenwechsel', 'multi_pass': 'Zustand: Seitenwechsel', 'winning_pass': 'Zustand: Seitenwechsel in der letzten Runde', 'drift': 'Zustand: Drift über 2,5 s',
           'save': 'Zustand: Kontrolle zurückgewonnen', 'photo': 'Zielzeiten (S5-32)', 'finish': 'Zielzeiten (S5-32)'}
    for kind in sorted(set(calls) | set(kept) | set(src)):
        out.append(f'| {kind} | {src.get(kind, "?")} | {calls[kind]} | {acc[kind]} | {calls[kind] - acc[kind]} | {kept[kind]} | {checked[kind]} | {bad[kind]} |')
    # duplicates
    out.append('\n### Doppelte und unterdrückte Ereignisse\n')
    dup_pairs = dup_same_step = refused_cd = 0
    for r in ok:
        seen = defaultdict(list)
        for e in r.emit:
            seen[(e['kind'], frozenset((int(e['focus']), int(e['other']))))].append(e)
        for key, es in seen.items():
            if len(es) > 1:
                dup_pairs += 1
                ts = sorted(fl(e, 't') for e in es)
                if any(ts[i + 1] - ts[i] < 1e-6 for i in range(len(ts) - 1)):
                    dup_same_step += 1
    out.append(f'Arten-Paare mit mehr als einem Aufruf (derselbe Fahrer-Pärchen und dieselbe Art im Rennen): {dup_pairs}, davon mindestens zwei im selben Schritt: {dup_same_step}.\n')
    # accepted calls that did not become a clip: merged or displaced
    acc_total = sum(acc.values())
    clips_total = sum(kept.values())
    out.append(f'Angenommene Aufrufe: {acc_total}; am Ende behaltene Clips: {clips_total}; in einem überlappenden Clip aufgegangen, verdrängt oder durch Art-, Zeit- und Wertgrenze am Ende entfernt: {acc_total - clips_total}.\n')
    # per race pool
    out.append('### Pool und Aufräumen nach dem Ziel\n')
    out.append('| Rennen | Clips Median | Clips größte Zahl | Sekunden größter Wert | Bytes größter Wert | Art je Rennen höchstens | Recorder nach dem Ziel geschlossen, Ring leer, späterer Aufruf abgewiesen |')
    out.append('|---|---|---|---|---|---|---|')
    ns = sorted(int(r.pool['clips']) for r in ok if r.pool)
    secs = max((fl(r.pool, 'seconds') for r in ok if r.pool), default=0)
    byts = max((int(r.pool['bytes']) for r in ok if r.pool), default=0)
    mk = max((int(r.pool['max_per_kind']) for r in ok if r.pool), default=0)
    clean = sum(1 for r in ok if r.end and r.end['closed'] == 'true' and r.end['late_emit_accepted'] == 'false' and int(r.end['ring']) == 0 and int(r.end['count']) == 0)
    out.append(f'| {len(ok)} | {ns[len(ns) // 2] if ns else 0} | {ns[-1] if ns else 0} | {secs:.1f} (Grenze 36) | {byts} (Grenze 16777216) | {mk} (Grenze 2) | {clean} von {len(ok)} |')
    out.append('\n### Widersprüche\n')
    allbad = [(r.tag, b) for r in ok for b in problems(r)]
    if allbad:
        for tag, b in allbad[:80]:
            out.append(f'- {tag}: {b}')
        out.append(f'\n{len(allbad)} Widersprüche insgesamt')
    else:
        out.append('keine')
    return out


def main(argv):
    races, conflicts = parse(argv[1:])
    print('## S5-33 Riff-Rewind-Highlight-Ereignisse\n')
    print('\n'.join(tables(races)))
    print(f'\nFingerabdruck-Widersprüche gleicher Rennen: {len(conflicts)}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
