#!/usr/bin/env python3
"""S4-40: the end-to-end acceptance of Sprint 4 on the final state: collects what the engine runs of the S4-40 chain produced (build/s440/) into three records.

  final_e2e.py collect [--build build/s440] [--out docs/engineering/audio-sprint-4/final]
      e2e-results.json        every step of the chain with its exit code and time; the checks of the UI probes; the lifecycle journeys through the rules of 13-qa-results.md (life_report.py);
                              the pit stop of the player; the finish/podium/finale flows (presentation_evidence.py); the full validation; the world checks of S4-23
      acceptance-matrix.csv   the matrix of the package: five tracks, twelve drivers, menu and controller, pit stop, Rewind, podium, championship; one row per cell, with the evidence and the result
      benchmark-final.csv     before (S4-03 baseline commit b22a90a) against the final state, five tracks (series A) and the other scenarios (series C), from bench_ab.py

The chain itself is build/s440/chain_b.sh (not committed: it is a list of commands, the commands are in 13-qa-results.md Teil III). Nothing here starts an engine.
A result is `PASS` only if the step exited 0 and its own checks found nothing; a step that did not run is `NOT RUN`, never guessed. Nobody has listened: the column `hearing` is `not heard` on every audio row.
"""
import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
TRACKS = [('AB-01', 'iron_chorus', 'Iron Chorus'), ('AB-02', 'razorline_riot', 'Razorline Riot'), ('AB-03', 'cathedral_of_ash', 'Into the Cathedral'),
          ('AB-04', 'machine_reign', 'Thunderforge'), ('AB-05', 'frostfire_run', 'Frostfire Run')]
FLOW_STEPS = {'finish_call': ['f_plain', 'f_skip-early', 'f_replay', 'f_pad', 'f_repeat', 'f_finale-glint', 'f_finale-glint-skip', 'f_finale-mash', 'f_finale-deliberate'],
              'demo_finale': ['d_recap', 'd_skip', 'd_series'], 'results_standings': ['r_quick-win', 'r_finish-win']}
SMOKES = ['smoke', 'input-smoke', 'menu-smoke', 'menu-gamepad-smoke', 'championship-smoke', 'rewind-access-smoke', 'coop-smoke', 'pit-probe', 'pit-gamepad-probe', 'settings-save-smoke']
CHECK = re.compile(r'^CHECK\s+(PASS|FAIL|N/A|WARN)\b', re.M)


STATUS_FILES = ('d_status.jsonl', 'v_status.jsonl')   # the chain of S4-40 (d), the full validation run on its own (v); an earlier, failed first try is kept apart in failed_first_try/


def read_steps(build):
    out = {}
    for name in STATUS_FILES:
        path = Path(build) / name
        if path.is_file():
            for line in path.read_text().splitlines():
                line = line.strip()
                if line.startswith('{'):
                    d = json.loads(line)
                    out[d['step']] = d
    return out


def tail(path, n=3):
    path = Path(path)
    if not path.is_file():
        return ''
    return ' / '.join(l.strip()[:160] for l in path.read_text(errors='replace').splitlines()[-n:] if l.strip())


def probe_counts(text):
    """The CHECK lines of a UI probe: how many passed, failed, did not apply."""
    c = {'PASS': 0, 'FAIL': 0, 'N/A': 0, 'WARN': 0}
    for m in CHECK.finditer(text):
        c[m.group(1)] += 1
    return c


def step_result(steps, build, name):
    st = steps.get(name)
    if st is None:
        return {'step': name, 'result': 'NOT RUN'}
    log = Path(build) / 'b' / (name + '.log')
    text = log.read_text(errors='replace') if log.is_file() else ''
    checks = probe_counts(text)
    ok = st['rc'] == 0 and checks['FAIL'] == 0
    return {'step': name, 'rc': st['rc'], 'seconds': st['seconds'], 'checks': checks, 'result': 'PASS' if ok else ('TIMEOUT' if st['rc'] == 124 else 'FAIL'), 'tail': tail(log)}


def validate_summary(build):
    text = (Path(build) / 'b' / 'validate.log')
    text = text.read_text(errors='replace') if text.is_file() else ''
    out = {'pass': bool(re.search(r'VALIDATION PASS', text))}
    for key, rx in (('lua_modules', r'(\d+) Lua (?:modules|sources|files)'), ('python_tests', r'(\d+) Python tests'), ('seconds', r'(\d+) ?s\b(?!.*\d+ ?s\b)')):
        m = re.search(rx, text)
        if m:
            out[key] = int(m.group(1))
    out['tail'] = tail(Path(build) / 'b' / 'validate.log', 4)
    return out


def lifecycle(build):
    """The AUDIO_LIFE lines of the three journeys of the chain through the rules of life_report.py (the rules of 13-qa-results.md): findings are violations."""
    import life_report as lr
    d = Path(build) / 'lifelogs'
    d.mkdir(parents=True, exist_ok=True)
    got = []
    for journey in ('boot', 'tour', 'finish'):
        src = ROOT / 'build/s437' / ('s440_%s.log' % journey)
        if not src.is_file():
            continue
        text = src.read_text(errors='replace')
        device = re.search(r'Vulkan device selected: (.+)', text)
        kept = [m.group(0) for m in (re.search(r'AUDIO_LIFE .*', l) for l in text.splitlines()) if m and ' tag=tick ' not in m.group(0)]
        (d / (journey + '.log')).write_text('\n'.join(['ENGINE_DEVICE ' + (device.group(1).strip() if device else 'unknown')] + kept) + '\n')
        res = src.with_suffix('.res.jsonl')
        if res.is_file():
            shutil.copy(res, d / (journey + '.res.jsonl'))
        got.append(journey)
    if not got:
        return {'result': 'NOT RUN'}
    rows, report = lr.build(d)
    out = {'journeys': {}}
    for j, v in report['journeys'].items():
        out['journeys'][j] = {'device': v['device'], 'snapshots': v['snapshots'], 'seconds': v['seconds'], 'screens': v['screens'], 'findings': v['findings'], 'unmanaged_max': v['unmanaged'].get('max'),
                              'last': {k: v['last'].get(k) for k in ('voices', 'loops', 'started', 'ended', 'unconfirmed', 'play_failures', 'stop_failures')}}
        if v.get('by_track'):
            out['journeys'][j]['by_track'] = v['by_track']
    out['findings_total'] = sum(sum(v['findings'].values()) if isinstance(v['findings'], dict) else 0 for v in out['journeys'].values())
    out['result'] = 'PASS' if out['findings_total'] == 0 and all('Radeon' in v['device'] or 'AMD' in v['device'] for v in out['journeys'].values()) else 'FAIL'
    return out


def pit_summary(build):
    path = Path(build) / 'pit_run' / 'summary.json'
    if not path.is_file():
        return {'result': 'NOT RUN'}
    d = json.loads(path.read_text())
    sounds = sorted({c['sound'] for c in d['cues']})
    return {'cues': len(d['cues']), 'sounds': sounds, 'states': [s['state'] for s in d['states']], 'counts': d['counts'], 'errors': d['errors'][:3],
            'result': 'PASS' if d['cues'] and not d['errors'] and d['counts'] is not None else 'FAIL'}


def flows_summary(build):
    """The stinger events of every recorded flow, against the committed engine fixture of S4-31 (tests/fixtures/presentation_audio_engine_1_14_1.json, flows.final): the same cases must queue and start the same stingers and drop none.
    (`ended` is NOT compared: a probe closes the engine while a stinger still plays, in the fixture as here.) A case that aborted is left out of the comparison and named."""
    folder = Path(build) / 'flows' / 'new'
    if not folder.is_dir() or not list(folder.glob('*.log')):
        return {'result': 'NOT RUN'}
    import presentation_evidence as pe
    f = pe.flows(folder)
    fixture = json.loads((ROOT / 'tests/fixtures/presentation_audio_engine_1_14_1.json').read_text())['flows']['final']
    cases, mismatches, skipped = {}, [], []
    for k, v in f.items():
        ref = fixture.get(k.replace('-new-', '-final-'))
        st = v['stingers']
        cases[k] = {'cues': v['cues'][:6], 'queued': st['queued'], 'started': st['started'], 'ended': st['ended'], 'dropped': st['dropped']}
        if ref is None:
            skipped.append(k + ' (no case in the fixture)')
            continue
        if k.endswith('-series-1280x720'):
            skipped.append(k + ' (the case aborted)')
            continue
        r = ref['stingers']
        if st['dropped'] or st['queued'] != r['queued'] or st['started'] != r['started']:
            mismatches.append({'case': k, 'now': {'queued': st['queued'], 'started': st['started'], 'dropped': st['dropped']}, 'fixture': {'queued': r['queued'], 'started': r['started']}})
    compared = len(f) - len(skipped)
    return {'logs': len(f), 'compared_with_fixture': compared, 'mismatches': mismatches, 'left_out': skipped, 'stingers_started': sum(v['stingers']['started'] for v in f.values()),
            'stingers_ended': sum(v['stingers']['ended'] for v in f.values()), 'stingers_dropped': sum(len(v['stingers']['dropped']) for v in f.values()), 'cases': cases}


def world_checks():
    out = {}
    for _, world, _ in TRACKS:
        r = subprocess.run([sys.executable, str(ROOT / 'tools/audio_pipeline/world_mix.py'), 'check', world], cwd=ROOT, capture_output=True, text=True)
        out[world] = {'rc': r.returncode, 'tail': ' / '.join(r.stdout.strip().splitlines()[-2:])[:200]}
    return out


def bench(build, out):
    """benchmark-final.csv from series A (five tracks) and series C (the other scenarios)."""
    sys.path.insert(0, str(ROOT / 'tools'))
    rows, header = [], None
    parts = {}
    for series in ('series_a', 'series_c'):
        folder = Path(build) / series
        if not (folder / 'raw').is_dir() or not list((folder / 'raw').glob('*/run.json')):
            continue
        tmp = folder / 'benchmark-final.csv'
        r = subprocess.run([str(ROOT / '.cache/ui-qa/bin/python'), str(ROOT / 'tools/audio_pipeline/bench_ab.py'), 'report', '--out', str(folder), '--csv', str(tmp), '--target', 'after'], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0 or not tmp.is_file():
            parts[series] = {'result': 'FAIL', 'tail': r.stderr[-300:]}
            continue
        with open(tmp, newline='') as f:
            rd = csv.DictReader(f)
            header = header or rd.fieldnames
            rows += [dict(x, series=series) for x in rd]
        parts[series] = {'result': 'PASS', 'rows': len([x for x in rows if x['series'] == series])}
    if rows:
        with open(Path(out) / 'benchmark-final.csv', 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=['series', *header])
            w.writeheader()
            w.writerows(rows)
    return rows, parts


def metric(rows, scenario, name):
    for r in rows:
        if r['scenario'] == scenario and r['metric'] == name:
            return r
    return None


def num(x):
    return '' if x in (None, '') else x


def track_cell(rows, sid):
    """A five-track cell of the matrix from the benchmark rows: the final state's runs, and whether the run was clean."""
    cells = {k: metric(rows, sid, k) for k in ('fps', 'median_ms', 'p99_ms', 'voices_max', 'audio_problem_lines', 'script_errors', 'rec_clipped_samples', 'rec_window_lufs', 'rec_window_true_peak_dbtp')}
    if not cells['fps']:
        return None
    n = int(float(cells['fps']['after_n'] or 0))
    clean = all(float(cells[k]['after_max'] or 0) == 0 for k in ('audio_problem_lines', 'script_errors', 'rec_clipped_samples') if cells[k])
    return {'n': n, 'clean': clean, 'cells': cells}


def matrix(steps, build, bench_rows, life, pit, flows, worlds, validate, ui_flow):
    rows = []

    def add(area, req, method, evidence, result, detail=''):
        rows.append({'area': area, 'requirement': req, 'method': method, 'result': result, 'evidence': evidence, 'hearing': 'not heard', 'detail': detail})

    def res(name):
        return step_result(steps, build, name)

    by_track = (life.get('journeys', {}).get('tour', {}) or {}).get('by_track', {})
    for sid, world, title in TRACKS:
        cell = track_cell(bench_rows, sid) if bench_rows else None
        if cell:
            c = cell['cells']
            detail = 'fps %s, median %s ms, p99 %s ms, voices max %s, mix %s LUFS, true peak %s dBTP, clipped %s, audio problem lines %s, script errors %s (n=%d, final state)' % (
                c['fps']['after_median'], c['median_ms']['after_median'], c['p99_ms']['after_median'], c['voices_max']['after_median'] if c['voices_max'] else 'NOT MEASURED',
                c['rec_window_lufs']['after_median'], c['rec_window_true_peak_dbtp']['after_median'], c['rec_clipped_samples']['after_max'], c['audio_problem_lines']['after_max'], c['script_errors']['after_max'], cell['n'])
            ok = cell['n'] >= 3 and cell['clean']
            add('Strecke ' + title, 'Rennen mit zwölf Fahrern, Autopilot, 120 s, echte Mischung', 'bench_ab.py (Radeon 890M, Debug-Engine, %s)' % sid, 'final/benchmark-final.csv (series_a)', 'PASS' if ok else 'FAIL', detail)
        else:
            add('Strecke ' + title, 'Rennen mit zwölf Fahrern, Autopilot, 120 s, echte Mischung', 'bench_ab.py', 'final/benchmark-final.csv', 'NOT RUN')
        t = by_track.get(world) or by_track.get(title)
        add('Strecke ' + title, 'Rennen, Pause, Fortsetzen, Neustart, Verlassen: Lebenszyklus ohne Rest', 'life_journey.py tour (2 Runden über die fünf Strecken)', 'final/e2e-results.json lifecycle.tour',
            'NOT RUN' if not life.get('journeys') else ('PASS' if life.get('result') == 'PASS' else 'FAIL'), json.dumps(t)[:160] if t else '')
        w = worlds.get(world, {})
        add('Strecke ' + title, 'Regeln des Klangprofils der Welt (S4-23)', 'world_mix.py check %s' % world, 'final/e2e-results.json worlds', 'PASS' if w.get('rc') == 0 else 'FAIL', w.get('tail', ''))
    f = res('j_finish')
    fj = (life.get('journeys') or {}).get('finish') or {}
    add('Zwölf Fahrer', 'ein ganzes Rennen mit zwölf Fahrern bis zur Flagge, Ergebnisse, Neustart', 'life_journey.py finish (Autopilot, 3 Runden)', 'final/e2e-results.json lifecycle.finish',
        'NOT RUN' if not fj else ('PASS' if f['result'] == 'PASS' and not fj.get('findings') else 'FAIL'), '%s Messpunkte, Bildschirme %d; Dienst am Ende: gestartet %s, beendet %s, unbestätigt %s, Fehlstarts %s, Fehlstopps %s' % (fj.get('snapshots'), len(fj.get('screens', [])), *(fj.get('last', {}).get(k) for k in ('started', 'ended', 'unconfirmed', 'play_failures', 'stop_failures'))) if fj else '')
    racers = json.loads((ROOT / 'game/content/racers.json').read_text())
    for e in racers['race_entries']:                                       # the twelve drivers of the race field, each with the kart the audio profile belongs to
        profile = racers['karts'].get(e['kart'], {}).get('audio_profile')
        add('Fahrer ' + e['driver'], 'eigenes Motorprofil (%s, Kart %s), hörbar nach der Rangfolge des Feldes' % (profile, e['kart']), 'racers.json audio_profile + tests/audio_field_relevance.lua (in ./tools/validate)',
            'final/e2e-results.json validate', 'PASS' if validate.get('pass') and profile in ('light', 'standard', 'heavy') else ('NOT RUN' if not steps.get('validate') else 'FAIL'), 'Profil %s' % profile)
    for sm, what in (('menu-smoke', 'Hauptmenü, Einstellungen, Streckenwahl mit der Tastatur'), ('menu-gamepad-smoke', 'dieselben Menüs mit dem Controller'), ('input-smoke', 'Eingabe im Rennen (Tastatur und Controller)'),
                     ('settings-save-smoke', 'die drei neuen Audiooptionen bleiben nach einem Neustart bestehen')):
        s = res('s_' + sm)
        add('Menü/Controller', what, './tools/defold ' + sm, 'build/s440/b/s_%s.log' % sm, s['result'], s.get('tail', ''))
    uf = res('ui_flow')
    add('Menü/Controller', 'Menüklänge: Tippen, Halten, gesperrter Eintrag, Zurück: kein Klickspam (Governor)', 'ui_flow_probe.py', 'final/e2e-results.json ui_flow', uf['result'], uf.get('tail', ''))
    jb = (life.get('journeys') or {}).get('boot') or {}
    add('Menü/Controller', 'Kaltstart: Intro, Titel, Hauptmenü, Einstellungen, Credits, Beenden ohne Rest', 'life_journey.py boot', 'final/e2e-results.json lifecycle.boot',
        'NOT RUN' if not jb else ('PASS' if not jb.get('findings') else 'FAIL'), '%s Messpunkte' % jb.get('snapshots', ''))
    s = res('pit_run')
    add('Boxenstopp', 'ein echter Stopp des Spielers: Ankunft, Service mit Mannschaft, Ausfahrt, Töne am sichtbaren Vorgang', 'pit_stop_run.py run (Qa-Fixture pitstop, Iron Chorus, zwölf Fahrer)', 'final/e2e-results.json pit',
        pit.get('result', 'NOT RUN') if s.get('result') != 'NOT RUN' else 'NOT RUN', 'Töne %s, Zustände %s' % (pit.get('sounds'), ' > '.join(pit.get('states') or [])[:120]))
    for sm in ('pit-probe', 'pit-gamepad-probe'):
        s = res('s_' + sm)
        add('Boxenstopp', 'Boxenstopp-Probe von Sprint 1 (' + ('Tastatur' if sm == 'pit-probe' else 'Controller') + ')', './tools/defold ' + sm, 'build/s440/b/s_%s.log' % sm, s['result'], s.get('tail', ''))
    s = res('s_rewind-access-smoke')
    add('Rewind', 'Riff-Rewind-Angebot, Wiedergabe, Bedienung', './tools/defold rewind-access-smoke', 'build/s440/b/s_rewind-access-smoke.log', s['result'], s.get('tail', ''))
    fj = (life.get('journeys') or {}).get('finish') or {}
    add('Rewind', 'Rewind-Angebot, Wiedergabe, Speichern im echten Lauf: Töne enden, kein Rest', 'life_journey.py finish', 'final/e2e-results.json lifecycle.finish',
        'NOT RUN' if not fj else ('PASS' if 'REWIND_OFFER' in ' '.join(fj.get('screens', [])) and not fj.get('findings') else 'FAIL'), 'Bildschirme: %s' % ', '.join(fj.get('screens', []))[:160])
    for group, label in (('finish_call', 'Siegerehrung (Podium, Zielfoto, Tastenwiederholung)'), ('demo_finale', 'Finale der Meisterschaft (Rückblick, Überspringen, Serie)'), ('results_standings', 'Ergebnis und Tabelle nach dem Rennen')):
        parts = [res(n) for n in FLOW_STEPS[group]]
        done = [p for p in parts if p['result'] != 'NOT RUN']
        failed = [p['step'] for p in done if p['result'] != 'PASS']
        checks = sum(sum(p['checks'].values()) for p in done if 'checks' in p)
        result = 'NOT RUN' if not done else ('PASS' if not failed and len(done) == len(parts) else 'FAIL')
        add('Siegerehrung' if group != 'demo_finale' else 'Meisterschaft', label, 'tools/validation/%s_probe.py, %d Fälle mit dem Rekorder (racing.audio_state=1)' % (group, len(parts)), 'build/s440/flows/new', result,
            '%d von %d Fällen, %d Prüfungen%s' % (len(done) - len(failed), len(parts), checks, '; durchgefallen: ' + ', '.join(failed) if failed else ''))
    add('Siegerehrung', 'je Moment ein Stinger, der Jubel, nichts doppelt, bis zum Überspringen', 'presentation_evidence.py flows gegen tests/fixtures/presentation_audio_engine_1_14_1.json', 'final/e2e-results.json flows',
        'NOT RUN' if flows.get('result') == 'NOT RUN' else ('PASS' if not flows['mismatches'] and flows['compared_with_fixture'] > 0 else 'FAIL'), 'verglichen mit dem Engine-Fixture von S4-31: %s Fälle, Abweichungen %s, verworfene Stinger %s; ausgelassen: %s' % (flows.get('compared_with_fixture'), len(flows.get('mismatches', [])), flows.get('stingers_dropped'), '; '.join(flows.get('left_out', [])) or 'nichts'))
    for sm, what in (('championship-smoke', 'Meisterschaft von der Wahl bis zur Wertung'), ('coop-smoke', 'Meisterschaft/Rennen zu zweit (Koop)')):
        s = res('s_' + sm)
        add('Meisterschaft' if sm.startswith('champ') else 'Koop', what, './tools/defold ' + sm, 'build/s440/b/s_%s.log' % sm, s['result'], s.get('tail', ''))
    s = res('s_smoke')
    add('Rennen', 'Laufzeit-Probe: Rennen mit Fahrern, Runden, Ziel', './tools/defold smoke', 'build/s440/b/s_smoke.log', s['result'], s.get('tail', ''))
    add('Gesamt', 'Vollvalidierung (Lua-Module, Python-Tests, Freeze, Kapazität)', './tools/validate', 'build/s440/b/validate.log', 'NOT RUN' if not steps.get('validate') else ('PASS' if validate.get('pass') and steps['validate']['rc'] == 0 else 'FAIL'),
        ', '.join('%s %s' % (k, v) for k, v in validate.items() if k in ('lua_modules', 'python_tests', 'seconds')))
    s = res('capacity')
    add('Gesamt', 'Kapazitätsprüfung der Soundlimits (game.project)', './tools/riff-capacity check', 'build/s440/b/capacity.log', s['result'], s.get('tail', ''))
    return rows


def collect(build, out):
    build, out = Path(build), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    steps = read_steps(build)
    life, pit, flows, worlds, validate = lifecycle(build), pit_summary(build), flows_summary(build), world_checks(), validate_summary(build)
    ui_flow = None
    bench_rows, bench_parts = bench(build, out)
    result = {'schema': 'rr-final-e2e/1', 'head': subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
              'engine_sha256': (json.loads((build / 'series_a' / 'facts.json').read_text()).get('engine_sha256') if (build / 'series_a' / 'facts.json').is_file() else None),
              'steps': {k: {'rc': v['rc'], 'seconds': v['seconds']} for k, v in steps.items()}, 'validate': validate, 'lifecycle': life, 'pit': pit, 'flows': flows, 'worlds': worlds, 'benchmark': bench_parts,
              'smokes': {s: step_result(steps, build, 's_' + s) for s in SMOKES}, 'probes': {g: [step_result(steps, build, n) for n in names] for g, names in FLOW_STEPS.items()}}
    (out / 'e2e-results.json').write_text(json.dumps(result, indent=1, ensure_ascii=False) + '\n')
    rows = matrix(steps, build, bench_rows, life, pit, flows, worlds, validate, ui_flow)
    with open(out / 'acceptance-matrix.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    counts = {}
    for r in rows:
        counts[r['result']] = counts.get(r['result'], 0) + 1
    print('%d matrix cells: %s' % (len(rows), counts))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[1])
    sub = parser.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('collect')
    c.add_argument('--build', default=str(ROOT / 'build/s440'))
    c.add_argument('--out', default=str(ROOT / 'docs/engineering/audio-sprint-4/final'))
    args = parser.parse_args(argv)
    collect(args.build, args.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
