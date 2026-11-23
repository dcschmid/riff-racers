#!/usr/bin/env python3
"""Sound-gap matrix check (Sprint 4, S4-05). Reads files only; starts no engine and no GPU job, writes one JSON report.

`docs/engineering/audio-sprint-4/audio-gap-matrix.csv` is the data: one row per runtime use case (event or state) with its trigger, the registry sounds
that already serve it, the coverage and, only for a verified use case, a production candidate. This tool proves the rows against the project:

  * every registry sound id named in a row exists in game/content/audio/sounds.json; every `music:<cue>` exists in music.json; `code:<path>` names an existing file
  * every registry id (inventory) is named by at least one row (the inventory-against-gap reconciliation, both ways)
  * every trigger a row names exists: `bus:<event>` has an emit site in game/ (outside the reaction/devtools/rewind buses),
    `src:<file>::<text>` finds the text in the file, `json:<glob>::<key>` finds the key (non-empty) in at least one file
  * every event emitted on the race bus either has an audio consumer, a matrix row, or a written reason in IGNORED_EVENTS
  * a candidate (`yes`) needs a use case (coverage GAP, a verified trigger), a target package, planned variants >= 1 and a licence-clean source:
    gaf_acestep (CLEAR) or gaf_sa3 (REVIEW: candidates outside the repository only, adoption after the Stability registration); never the legacy Dasheng chain
  * P0 rows carry a dependency and an integration status

    python3 -I tools/audio_pipeline/gap_matrix.py check [--csv PATH] [--out docs/engineering/audio-sprint-4/gap-matrix-check.json]
"""
import argparse, csv, glob, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV_DEFAULT = ROOT / 'docs/engineering/audio-sprint-4/audio-gap-matrix.csv'
OUT_DEFAULT = ROOT / 'docs/engineering/audio-sprint-4/gap-matrix-check.json'
COLUMNS = ['gap_id', 'priority', 'area', 'event', 'tracks', 'trigger_kind', 'trigger', 'trigger_check', 'payload', 'playback', 'relevance', 'existing_assets',
           'coverage', 'gap', 'planned_variants', 'source', 'candidate', 'integration', 'dependency', 'target_pkg', 'basis']
PRIORITIES = {'P0', 'P1', 'P2', '-'}
COVERAGE = {'COVERED', 'PARTIAL', 'GAP', 'BLOCKED', 'DEFERRED', 'UNUSED'}
KINDS = {'bus_event', 'state_edge', 'state_continuous', 'clock_timeline', 'data_zone', 'none'}
INTEGRATION = {'READY', 'NEEDS_ADAPTER', 'BLOCKED', 'n/a'}
SOURCES = {'existing_reuse', 'gaf_acestep', 'gaf_sa3', 'recorded_cc0', 'code_only', 'none'}
CANDIDATES = {'no', 'conditional', 'yes'}
GENERATED = {'gaf_acestep', 'gaf_sa3'}
CANDIDATE_SOURCES = GENERATED | {'recorded_cc0'}         # recorded_cc0 = cut from a CC0 recording (S4-07: tools/audio_pipeline/recorded_sources.py)


def source_parts(row):
    """`source` is one value or several joined by ';': the planned route first, then a fallback (e.g. recorded_cc0;gaf_sa3)."""
    return [p.strip() for p in row['source'].split(';')]
# Events the race bus carries that no sound needs, each with the reason (everything else must be consumed by audio or named by a row).
IGNORED_EVENTS = {
    'beat': 'clock tick for the shader pulse, consumed by presentation (no sound)',
    'music_section': 'clock tick for the shader pulse and music.pulse (no sound)',
    'section_enter': 'zone bookkeeping of the track sections (read by HUD/ambience zones), not a sound trigger',
    'race_incident': 'one classified episode after the evaluation time with blame (race/incidents.lua): the contact itself is heard through wall_contact / significant_collision',
    'weather_change': 'weather timeline notice for HUD and weather presentation; the weather loops follow session.weather continuously (audio/weather.lua)',
    'groove_gain': 'score bookkeeping of the groove system; the audible reward is groove_ready / groove_full from state (feedback.lua)',
    'remix_requested': 'request before activation; the audible moment is remix_activated (consumed)',
    'boost_lane': 'pulse-lane pass: sets boost_time, so boost_start/boost_loop (state) cover it',
    'rivalry_resolved': 'rivalry bookkeeping for the HUD; chase mix is S4-30 (row GM-MUS-03)',
    'pit_stop_done': 'bookkeeping record of a finished stop (log for highlights/HUD); the audible moments are the service clock (pit.lua)',
}
# Emitters outside the race bus: character reactions have their own controller, the recorder and the rewind playback are tools.
EXCLUDED_DIRS = ('game/core/reactions/', 'game/core/rewind/', 'game/app/devtools', 'game/ui/')
EMIT = re.compile(r'\bemit\(\s*(?:[\w.\[\]]+\s*,\s*)?"(\w+)"')


def read_csv(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def registry(root):
    return json.loads((root / 'game/content/audio/sounds.json').read_text(encoding='utf-8'))


def music_cues(root):
    return set(json.loads((root / 'game/content/audio/music.json').read_text(encoding='utf-8'))['cues'])


def emit_sites(root):
    sites = defaultdict(list)
    for pattern in ('game/**/*.lua', 'game/**/*.script'):
        for p in sorted(root.glob(pattern)):
            rel = p.relative_to(root).as_posix()
            if rel.startswith(EXCLUDED_DIRS):
                continue
            for number, line in enumerate(p.read_text(encoding='utf-8', errors='ignore').splitlines(), 1):
                for m in EMIT.finditer(line):
                    sites[m.group(1)].append('%s:%d' % (rel, number))
    return sites


def audio_text(root):
    parts = [p.read_text(encoding='utf-8', errors='ignore') for p in sorted((root / 'game/core/audio').glob('*.lua'))]
    parts.append((root / 'game/core/rewind/audio.lua').read_text(encoding='utf-8', errors='ignore'))
    return '\n'.join(parts)


def verify_trigger(token, root, sites):
    """(ok, detail) for one trigger token."""
    token = token.strip()
    if token == 'none':
        return True, 'none'
    kind, _, rest = token.partition(':')
    if kind == 'bus':
        found = sites.get(rest, [])
        return bool(found), '%d emit site(s), first %s' % (len(found), found[0]) if found else 'no emit site for "%s"' % rest
    if kind == 'src':
        path, _, text = rest.partition('::')
        p = root / path
        if not p.is_file():
            return False, 'file missing: ' + path
        if text in p.read_text(encoding='utf-8', errors='ignore'):
            return True, 'found in ' + path
        return False, '"%s" not in %s' % (text, path)
    if kind == 'json':
        pattern, _, key = rest.partition('::')
        files = sorted(glob.glob(str(root / pattern)))
        hits = []
        for f in files:
            try:
                data = json.loads(Path(f).read_text(encoding='utf-8'))
            except ValueError:
                continue
            if isinstance(data, dict) and data.get(key):
                hits.append(Path(f).relative_to(root).as_posix())
        return bool(hits), '%d of %d file(s) carry a non-empty "%s"' % (len(hits), len(files), key)
    return False, 'unknown token kind: ' + token


def check(rows, root=ROOT):
    """Returns (errors, report). Errors are strings; an empty list is a pass."""
    errors = []
    reg = registry(root)
    cues = music_cues(root)
    sites = emit_sites(root)
    audio = audio_text(root)
    seen_ids, row_report, mapped = set(), [], defaultdict(list)
    for index, row in enumerate(rows, 2):
        gid = row.get('gap_id', '?')
        where = '%s (line %d)' % (gid, index)
        if set(row) != set(COLUMNS):
            errors.append('%s: columns differ from the schema' % where)
            continue
        if gid in seen_ids:
            errors.append('%s: duplicate gap_id' % where)
        seen_ids.add(gid)
        if not re.fullmatch(r'GM-[A-Z]{2,3}-\d{2}', gid):
            errors.append('%s: gap_id format' % where)
        for column, allowed in (('priority', PRIORITIES), ('coverage', COVERAGE), ('trigger_kind', KINDS), ('integration', INTEGRATION), ('source', SOURCES), ('candidate', CANDIDATES)):
            for value in (source_parts(row) if column == 'source' else [row[column]]):
                if value not in allowed:
                    errors.append('%s: %s "%s" not in %s' % (where, column, value, sorted(allowed)))
        for column in ('area', 'event', 'tracks', 'trigger', 'playback', 'relevance', 'basis', 'target_pkg', 'trigger_check'):
            if not row[column].strip():
                errors.append('%s: %s is empty' % (where, column))
        if not row['planned_variants'].isdigit():
            errors.append('%s: planned_variants must be a number' % where)
        assets = [a for a in row['existing_assets'].split(';') if a]
        for a in assets:
            if a.startswith('music:'):
                if a[6:] not in cues:
                    errors.append('%s: music cue "%s" not in music.json' % (where, a[6:]))
            elif a.startswith('code:'):
                if not (root / a[5:]).is_file():
                    errors.append('%s: code file "%s" does not exist' % (where, a[5:]))
            elif a not in reg:
                errors.append('%s: sound id "%s" not in sounds.json' % (where, a))
            mapped[a].append(gid)
        verified, details = True, []
        for token in row['trigger_check'].split('|'):
            ok, detail = verify_trigger(token, root, sites)
            details.append('%s -> %s' % (token.strip(), detail))
            if not ok:
                verified = False
                errors.append('%s: trigger not verified: %s' % (where, details[-1]))
        if row['coverage'] == 'COVERED':
            if not assets:
                errors.append('%s: COVERED without an existing asset' % where)
            if row['priority'] != '-':
                errors.append('%s: COVERED rows carry priority "-"' % where)
            if row['candidate'] != 'no':
                errors.append('%s: COVERED rows produce no candidate' % where)
        elif row['coverage'] != 'UNUSED' and row['priority'] == '-':
            errors.append('%s: an open row (%s) needs P0, P1 or P2' % (where, row['coverage']))
        if row['coverage'] == 'UNUSED' and row['candidate'] != 'no':
            errors.append('%s: UNUSED rows produce no candidate' % where)
        if row['candidate'] in ('yes', 'conditional'):
            if row['coverage'] not in ('GAP', 'PARTIAL'):
                errors.append('%s: a candidate needs coverage GAP or PARTIAL (a use case without a sound)' % where)
            if row['trigger_check'].strip() == 'none' or not verified:
                errors.append('%s: a candidate needs a verified trigger (no candidate without a concrete use case)' % where)
            if not set(source_parts(row)) & CANDIDATE_SOURCES:
                errors.append('%s: a candidate needs a candidate source (%s)' % (where, sorted(CANDIDATE_SOURCES)))
            if row['candidate'] == 'yes' and (not row['planned_variants'].isdigit() or int(row['planned_variants'] or 0) < 1):
                errors.append('%s: a candidate needs planned_variants >= 1' % where)
            if 'gaf_sa3' in source_parts(row) and 'L13' not in row['dependency']:
                errors.append('%s: a Stable Audio 3 candidate names the licence gate L13 as dependency' % where)
            if row['integration'] == 'BLOCKED':
                errors.append('%s: a candidate for a blocked integration is premature' % where)
        elif set(source_parts(row)) & CANDIDATE_SOURCES:
            errors.append('%s: source %s without a candidate' % (where, row['source']))
        if row['priority'] == 'P0':
            if not row['dependency'].strip() or row['integration'] == 'n/a':
                errors.append('%s: a P0 row names its dependency and integration status' % where)
        if row['coverage'] == 'BLOCKED' and row['integration'] != 'BLOCKED':
            errors.append('%s: coverage BLOCKED needs integration BLOCKED' % where)
        row_report.append({'gap_id': gid, 'priority': row['priority'], 'coverage': row['coverage'], 'candidate': row['candidate'], 'trigger_verified': verified, 'trigger_detail': details})

    unmapped = sorted(set(reg) - set(mapped))
    for sound in unmapped:
        errors.append('registry id "%s" is named by no matrix row (inventory not reconciled)' % sound)

    row_events = set()
    for row in rows:
        for token in row.get('trigger_check', '').split('|'):
            if token.strip().startswith('bus:'):
                row_events.add(token.strip()[4:])
    events = []
    for name in sorted(sites):
        consumer = ('"%s"' % name) in audio
        status = 'audio' if consumer else ('row' if name in row_events else ('ignored' if name in IGNORED_EVENTS else 'MISSING'))
        events.append({'event': name, 'emit_sites': len(sites[name]), 'first_site': sites[name][0], 'audio_consumer': consumer, 'row': name in row_events,
                       'status': status, 'reason': IGNORED_EVENTS.get(name, '')})
        if status == 'MISSING':
            errors.append('bus event "%s" has no audio consumer, no matrix row and no ignore reason' % name)
    summary = {
        'rows': len(rows), 'by_priority': dict(Counter(r['priority'] for r in rows)), 'by_coverage': dict(Counter(r['coverage'] for r in rows)),
        'candidates_yes': [r['gap_id'] for r in rows if r['candidate'] == 'yes'],
        'candidates_conditional': [r['gap_id'] for r in rows if r['candidate'] == 'conditional'],
        'planned_candidate_pieces': sum(int(r['planned_variants']) for r in rows if r['candidate'] == 'yes' and r['planned_variants'].isdigit()),
        'blocked': [r['gap_id'] for r in rows if r['coverage'] == 'BLOCKED'],
        'p0_open': [r['gap_id'] for r in rows if r['priority'] == 'P0' and r['coverage'] != 'COVERED'],
        'registry_ids': len(reg), 'registry_ids_unmapped': unmapped, 'bus_events': len(events), 'bus_events_missing': [e['event'] for e in events if e['status'] == 'MISSING'],
    }
    return errors, {'summary': summary, 'rows': row_report, 'events': events, 'per_track': per_track(root)}


def per_track(root):
    """What each of the five tracks already has for sound (counted from the audio world files and the track data)."""
    tracks = {'iron_chorus': 'game/worlds/metal/track.json', 'razorline_riot': 'game/worlds/metal/razorline_riot/track.json', 'cathedral_of_ash': 'game/worlds/metal/cathedral_of_ash/track.json',
              'machine_reign': 'game/worlds/metal/machine_reign/track.json', 'frostfire_run': 'game/worlds/metal/frostfire_run/track.json'}
    music = json.loads((root / 'game/content/audio/music.json').read_text(encoding='utf-8'))
    out = {}
    for tid, track_path in tracks.items():
        world = json.loads((root / ('game/content/audio/worlds/%s.json' % tid)).read_text(encoding='utf-8'))
        track = json.loads((root / track_path).read_text(encoding='utf-8'))
        out[tid] = {
            'bank': world.get('bank'), 'global_layers': sorted(world.get('global_layers', {})), 'zones': len(world.get('zones', {})), 'emitters': len(world.get('emitters', [])),
            'accents': sum(len(v) if isinstance(v, list) else 1 for v in world.get('accents', {}).values()), 'metal_routes': len(world.get('metal_routes', [])),
            'timed_hazards': len(track.get('timed_hazards', [])), 'ramps': len(track.get('ramps', [])), 'landing_zones': len(track.get('landing_zones', [])),
            'boost_pads': len(track.get('boost_pads', [])), 'grip_zones': [z.get('kind') for z in track.get('grip_zones', [])], 'conveyors': len(track.get('conveyors', [])),
            'barrier_styles': sorted({z.get('style') for z in track.get('barrier_zones', [])}), 'pit_lane': bool(track.get('pitlane')),
            'final_lap_music': (music.get('tracks', {}).get(tid) or {}).get('final_lap'),
        }
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('command', choices=['check'])
    ap.add_argument('--csv', default=str(CSV_DEFAULT))
    ap.add_argument('--out', default=str(OUT_DEFAULT))
    ap.add_argument('--root', default=str(ROOT))
    args = ap.parse_args(argv)
    root = Path(args.root)
    errors, report = check(read_csv(args.csv), root)
    report['errors'] = errors
    report['tool'] = 'tools/audio_pipeline/gap_matrix.py'
    report['status'] = 'PASS' if not errors else 'FAIL'
    Path(args.out).write_text(json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'summary': report['summary'], 'errors': errors[:20]}, indent=1, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
