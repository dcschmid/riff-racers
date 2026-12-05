#!/usr/bin/env python3
"""Sprint 5 S5-32: evaluates the `FI` lines of tools/validation/finish_integrity_probe.lua (whole races, real runtime and AI, no engine) against the finishing times themselves.

The classification is recomputed from the exact finishing times with the limits of core/rewind/config.lua (photo_seconds .05, close_finish_seconds .4, both strict), then compared with
  - the calls of the Riff Rewind detector (EMIT lines, every call including those the cooldown refused),
  - the clips Riff Rewind keeps at the end (CLIP lines),
  - the call of the result screen (CALL line, ui/championship/close_finish.lua),
  - the result rows (ROW lines, core/results/standings.lua) and the finishing order of the race manager (FIN lines).
A mismatch is listed by race. Usage: finish_integrity_report.py raw.txt [more raw.txt ...]   (a file name may contain several races)."""
import re
import sys
from collections import Counter, defaultdict

PHOTO, CLOSE = 0.05, 0.4
DT = 1 / 60
LINE = re.compile(r'^FI (RACE|FIN|EMIT|ROW|CALL|CLIP|CLIPS|EVT|DIGEST) (\S+ \S+ \d+ \d+ \S+ \S+) ?(.*)$')


def kv(text):
    return dict(re.findall(r'(\w+)=(\S+)', text))


class Race:
    def __init__(self, tag):
        self.tag = tag
        self.profile, self.track, seed, wseed, self.scenario, self.mode = tag.split()
        self.seed, self.wseed = int(seed), int(wseed)
        self.fin, self.emit, self.rows, self.clips, self.evt = {}, [], [], [], []
        self.call = None
        self.call_seen = False
        self.digest = None
        self.drivers = 0
        self.finished = 0
        self.total_clips = 0


def parse(paths):
    races, conflicts = {}, []
    for path in paths:
        for raw in open(path, encoding='utf-8', errors='replace'):
            m = LINE.match(raw.strip())
            if not m:
                continue
            kind, tag, rest = m.groups()
            r = races.setdefault(tag, Race(tag))
            if kind == 'RACE':
                f = kv(rest)
                r.drivers, r.finished = int(f['drivers']), int(f['finished'])
            elif kind == 'FIN':
                n, body = rest.split(' ', 1)
                r.fin[int(n.lstrip('#'))] = {k: v for k, v in kv(body).items()}
            elif kind == 'EMIT':
                r.emit.append(kv(rest))
            elif kind == 'ROW':
                name, body = rest.split(' ', 1)
                d = kv(body)
                d['driver'] = name
                r.rows.append(d)
            elif kind == 'CALL':
                r.call_seen = True
                r.call = None if rest.strip() == 'none' else kv(rest.replace('detail=', 'detail='))
            elif kind == 'CLIP':
                r.clips.append(kv(rest))
            elif kind == 'CLIPS':
                r.total_clips = int(kv(rest)['total'])
            elif kind == 'EVT':
                r.evt.append(kv(rest))
            elif kind == 'DIGEST':
                if r.digest and r.digest != rest.strip():
                    conflicts.append(tag)
                r.digest = rest.strip()
    return races, conflicts


def times(r):
    return {i: float(f['finish']) for i, f in r.fin.items() if f['finished'] == 'true'}


def cls(gap):
    return 'photo' if gap < PHOTO else 'finish' if gap < CLOSE else None


def check_race(r):
    """Returns a list of problems (strings) for one race."""
    bad = []
    t = times(r)
    if len(t) != r.drivers:
        return bad                                  # an unfinished race is not classified here
    order = sorted(t, key=lambda i: (t[i], i))
    for place, i in enumerate(order, 1):
        f = r.fin[i]
        if int(f['place']) != place or int(f['order']) != place:
            bad.append(f'place of #{i}: place={f["place"]} order={f["order"]} but by time {place}')
    rows = sorted(r.rows, key=lambda d: int(d['place']))
    if [float(d['total']) for d in rows] != sorted(float(d['total']) for d in rows):
        bad.append('result rows are not in time order')
    if [round(float(d['total']), 9) for d in rows] != [round(t[i], 9) for i in order]:
        bad.append('result row times differ from the finishing times')
    # the expected calls of the Riff Rewind detector: every pair, strict limits
    expected = {}
    for a in order:
        for b in order:
            if a < b:
                gap = abs(t[a] - t[b])
                k = cls(gap)
                if k:
                    expected[frozenset((a, b))] = k
    seen = defaultdict(list)
    for e in r.emit:
        seen[frozenset((int(e['focus']), int(e['other'])))].append(e)
    for pair, k in expected.items():
        calls = seen.get(pair)
        if not calls:
            bad.append(f'pair {sorted(pair)} gap {abs(t[min(pair)]-t[max(pair)]):.4f} s: no {k} call')
        elif any(e['kind'] != k for e in calls):
            bad.append(f'pair {sorted(pair)}: wrong kind {[e["kind"] for e in calls]} expected {k}')
    for pair in seen:
        if pair not in expected:
            bad.append(f'pair {sorted(pair)}: a call for a gap of {abs(t[min(pair)]-t[max(pair)]):.4f} s')
    # clips: only for pairs that exist
    photo_pairs = [p for p, k in expected.items() if k == 'photo']
    for c in r.clips:
        if c['kind'] == 'photo' and not photo_pairs:
            bad.append('a photo clip without a photo finish')
        if c['kind'] == 'finish' and not expected:
            bad.append('a finish clip without a close finish')
    # the call of the result screen
    best = None
    for place in (1, 2):
        a, b = order[place - 1], order[place]
        k = {'photo': 'photo', 'finish': 'close', None: None}[cls(t[b] - t[a])]
        if k and (best is None or (k == 'photo' and best[0] == 'close')):
            best = (k, place, a, b)
    got = r.call
    if best is None and got is not None:
        bad.append(f'result screen calls a {got["kind"]} finish for ordinary podium gaps')
    if best is not None:
        if got is None:
            bad.append(f'result screen names no {best[0]} finish (gap {t[best[3]]-t[best[2]]:.4f})')
        elif got['kind'] != best[0] or int(got['place']) != best[1] or abs(float(got['gap']) - (t[best[3]] - t[best[2]])) > 1e-6:
            bad.append(f'result screen call differs: {got["kind"]} place {got["place"]} gap {got["gap"]}, expected {best[0]} place {best[1]}')
    return bad


def tables(races):
    out = []
    ok = [r for r in races.values() if r.drivers and r.finished == r.drivers]
    out.append(f'Rennen gelesen: {len(races)}, davon alle Fahrer im Ziel: {len(ok)}\n')
    groups = defaultdict(list)
    for r in ok:
        groups[(r.profile, r.scenario if r.scenario != '-' else 'dry')].append(r)
    out.append('| Profil | Wetter | Rennen | davon Slot 1 als KI | Fahrer-Rennen mit Zeit | Zeiten auf das Raster 1/60 s fallend | kleinster Abstand zweier Nachbarn (s) | Rennen mit Fotofinish irgendwo | Rennen mit knappem Einlauf irgendwo | Podiumskampf Foto | Podiumskampf knapp | Rennen mit Aufruf der Ergebnisseite | Platz/Zeit-Widersprüche |')
    out.append('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    total_bad = []
    for (p, w), rs in sorted(groups.items()):
        raster = n = 0
        smallest = 9e9
        anyp = anyc = podp = podc = called = viol = 0
        for r in rs:
            t = times(r)
            order = sorted(t, key=lambda i: (t[i], i))
            gaps = [t[order[i + 1]] - t[order[i]] for i in range(len(order) - 1)]
            smallest = min([smallest] + gaps)
            for v in t.values():
                n += 1
                raster += abs(v / DT - round(v / DT)) < 1e-6
            anyp += any(g < PHOTO for g in gaps)
            anyc += any(PHOTO <= g < CLOSE for g in gaps)
            podium = gaps[:2]
            podp += any(g < PHOTO for g in podium)
            podc += any(PHOTO <= g < CLOSE for g in podium)
            called += r.call is not None
            bad = check_race(r)
            viol += bool(bad)
            total_bad += [(r.tag, b) for b in bad]
        out.append(f'| {p} | {w} | {len(rs)} | {sum(1 for r in rs if r.mode == "slotai")} | {n} | {raster} | {smallest:.4f} | {anyp} | {anyc} | {podp} | {podc} | {called} | {viol} |')
    # detector calls
    dup = same_tick = calls = accepted = refused = pairs = 0
    kinds = Counter()
    for r in ok:
        seen = defaultdict(list)
        for e in r.emit:
            seen[frozenset((int(e['focus']), int(e['other'])))].append(e)
            calls += 1
            kinds[e['kind']] += 1
            if e['accepted'] == 'true':
                accepted += 1
            else:
                refused += 1
        for pair, es in seen.items():
            pairs += 1
            if len(es) > 1:
                dup += 1
                if max(float(e['t']) for e in es) - min(float(e['t']) for e in es) < 1e-6:
                    same_tick += 1
    out.append('\n### Aufrufe des Riff-Rewind-Detektors für Zieleinläufe\n')
    out.append('| Aufrufe | davon `photo` | davon `finish` | angenommen | vom Cooldown/Recorder abgewiesen | Paare mit mindestens einem Aufruf | Paare mit mehr als einem Aufruf | davon im selben Tick |')
    out.append('|---|---|---|---|---|---|---|---|')
    out.append(f'| {calls} | {kinds["photo"]} | {kinds["finish"]} | {accepted} | {refused} | {pairs} | {dup} | {same_tick} |')
    # clips
    out.append('\n### Behaltene Clips und Aufruf der Ergebnisseite\n')
    out.append('| Rennen mit Fotofinish-Paar | davon mit `photo`-Clip | Rennen mit knappem Paar | davon mit `finish`-Clip | Clips `photo`/`finish`, die ohne passendes Paar entstanden wären |')
    out.append('|---|---|---|---|---|')
    pr = pc = cr = cc = orphan = 0
    for r in ok:
        t = times(r)
        order = sorted(t, key=lambda i: (t[i], i))
        gaps = [t[order[i + 1]] - t[order[i]] for i in range(len(order) - 1)]
        allp = any(abs(t[a] - t[b]) < PHOTO for a in t for b in t if a < b)
        allc = any(PHOTO <= abs(t[a] - t[b]) < CLOSE for a in t for b in t if a < b)
        kinds_kept = {c['kind'] for c in r.clips}
        pr += allp
        pc += allp and 'photo' in kinds_kept
        cr += allc
        cc += allc and 'finish' in kinds_kept
        orphan += ('photo' in kinds_kept and not allp) + ('finish' in kinds_kept and not (allc or allp))
    out.append(f'| {pr} | {pc} | {cr} | {cc} | {orphan} |')
    # what became of each narrow pair in the Riff Rewind clip pool (an editorial step after the classification: at most 6 clips, 2 per kind, one scene per time window)
    out.append('\n### Verbleib der engen Einläufe im Riff-Rewind-Clip-Pool (Redaktion nach der Einordnung)\n')
    out.append('| Gruppe | Paare | davon eigener Clip der Art | in einem überlappenden anderen Clip aufgegangen | nicht aufgenommen (Pool voll, Art-Grenze oder Mindestwert) |')
    out.append('|---|---|---|---|---|')
    tally = defaultdict(lambda: [0, 0, 0, 0])
    lost = []
    for r in ok:
        t = times(r)
        order = sorted(t, key=lambda i: (t[i], i))
        podium_pairs = {frozenset((order[0], order[1])), frozenset((order[1], order[2]))}
        for a in order:
            for b in order:
                if a >= b:
                    continue
                gap = abs(t[a] - t[b])
                k = cls(gap)
                if not k:
                    continue
                pair = frozenset((a, b))
                group = ('Fotofinish' if k == 'photo' else 'knapp') + (', Podiumskampf' if pair in podium_pairs else ', übriges Feld')
                calls = [e for e in r.emit if frozenset((int(e['focus']), int(e['other']))) == pair]
                te = max(float(e['t']) for e in calls) if calls else None
                own = any(c['kind'] == k and frozenset((int(c['driver']), int(c['other']))) == pair for c in r.clips)
                merged = te is not None and any('start' in c and float(c['start']) <= te + 4 and float(c['stop']) >= te - 3 for c in r.clips)
                row = tally[group]
                row[0] += 1
                if own:
                    row[1] += 1
                elif merged:
                    row[2] += 1
                else:
                    row[3] += 1
                    lost.append((r.tag, group, sorted(pair), round(gap, 4), [e['accepted'] for e in calls]))
    for group in sorted(tally):
        v = tally[group]
        out.append(f'| {group} | {v[0]} | {v[1]} | {v[2]} | {v[3]} |')
    if lost:
        out.append('')
        for tag, group, pair, gap, acc in lost:
            if group.startswith('Fotofinish'):
                out.append(f'- nicht aufgenommen: {tag}, {group}, Paar {pair}, Abstand {gap} s, Aufrufe angenommen: {acc}')
    # collisions near the line
    near = 0
    near_ok = 0
    for r in ok:
        t = times(r)
        last = max(t.values())
        hit = [e for e in r.evt if float(e['t']) <= last]
        if hit:
            near += 1
            near_ok += not check_race(r)
    out.append('\n### Kontakt oder Neustart in den letzten 8 s vor dem ersten Einlauf bis zum letzten\n')
    out.append(f'Rennen mit mindestens einem `significant_collision` oder `recovery` in diesem Zeitraum: {near}; davon ohne Widerspruch von Platz, Zeit, Detektor und Ergebnisseite: {near_ok}.')
    out.append('\n### Widersprüche\n')
    if total_bad:
        for tag, b in total_bad[:60]:
            out.append(f'- {tag}: {b}')
    else:
        out.append('keine')
    return out


def main(argv):
    races, conflicts = parse(argv[1:])
    print('## S5-32 Foto-Finish und Ergebnisintegrität\n')
    print('\n'.join(tables(races)))
    print(f'\nFingerabdruck-Widersprüche gleicher Rennen: {len(conflicts)}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
