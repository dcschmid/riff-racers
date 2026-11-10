"""riff-capacity command line: scan | check | report | propose | apply | rollback | measure | verify-keys | classify."""
import argparse
import json
import sys
from pathlib import Path

from . import analysis, build, change, check, errors, report as reporting, runtime
from .project import GameProject, Limits, verify_keys

ROOT = Path(__file__).resolve().parents[2]
MEASUREMENTS = 'build/capacity/measurements.json'
NAMES = {'model.max_count': 'Model Components', 'collection.max_instances': 'Game Objects (collection.max_instances)', 'factory.max_count': 'Factory Components',
         'physics.max_collision_object_count': 'Collision Objects', 'particle_fx.max_count': 'Particle FX Components', 'sound.max_component_count': 'Sound Components',
         'collection_proxy.max_count': 'Collection Proxies', 'collectionfactory.max_count': 'Collection Factories'}


def load_measurements(root):
    path = Path(root) / MEASUREMENTS
    return json.loads(path.read_text()) if path.is_file() else []


def cmd_scan(args):
    r = analysis.analyse(ROOT, args.racers)
    for tid, w in r['worlds'].items():
        print('%-14s %s' % (tid, w['name']))
        for scenario, counts in w['scenarios'].items():
            print('   %-12s ' % scenario + ' '.join('%s=%s' % (k, v) for k, v in sorted(counts.items()) if v))
        if args.terms:
            for t in w['terms']:
                print('      %-44s %-5s %s' % (t['term'][:44], t['certainty'], t['source']))
    print('spawn-site drift:', r['drift'] or 'none')
    return 0


def print_check(r, only_problems=True):
    printed = 0
    for tid, w in r['worlds'].items():
        rows = [x for x in check.worst_by_key(r['rows']) if x['world'] == tid and (x['status'] != 'OK' or not only_problems)]
        if not rows:
            continue
        print('\nTrack: %s' % w['name'] if tid not in ('app', 'presentation') else '\nWorld: %s' % w['name'])
        if tid not in ('app', 'presentation'):
            print('Field: %d racers (all twelve driver/kart pairs; fixed pairs make the field independent of the player\'s driver)' % r['racers'])
        for x in rows:
            print('\n%s:' % NAMES.get(x['key'], x['key']))
            print('Required:   %s   (%s, %s)' % (x['required'], x['scenario'], x['certainty']))
            print('Configured: %s   (%s)' % (x['configured'], x['source']))
            if x['status'] in ('WARN', 'FAIL') and x['suggested']:
                print('Suggested:  %s' % x['suggested'])
            print('Status: %s' % x['status'] + ('  (%.1f %%)' % x['percent'] if x['percent'] is not None else ''))
            printed += 1
    return printed


def print_driver(r, driver):
    """The share of one driver (with the kart paired to it) in every race world: objects, models, bones, plus what the track needs in total."""
    for tid, w in r['worlds'].items():
        for t in w['terms']:
            if t['term'].startswith('racer %s on ' % driver):
                c, g, p = t['counts'], w['scenarios']['grid'], w['scenarios']['pit']
                print('Track: %-18s Driver: %s  = %d objects (%d bone objects), %d model components' % (w['name'], t['term'][6:], c['instances'], c['bones'], c['model']))
                print('       track total: %d objects (%d with pit crews), %d model components (%d with pit crews)' % (g['instances'], p['instances'], g['model'], p['model']))
                break


def cmd_check(args):
    r = analysis.analyse(ROOT, args.racers)
    if args.driver:
        print_driver(r, args.driver)
        return 0
    print('RIFF CAPACITY CHECK  (Defold %s, HEAD %s, game.project %s)' % (r['defold'], r['git']['head'], 'MODIFIED in working tree' if r['git']['game_project_dirty'] else 'unmodified'))
    print_check(r, only_problems=not args.all)
    rec = check.recommendation(r['rows'], r['limits'])
    notes = reporting.findings(r)
    if notes:
        print('\nFindings:')
        for n in notes:
            print(' - ' + n)
    verdict = check.verdict(r['rows'])
    unknown = sorted({x['key'] for x in check.worst_by_key(r['rows']) if x['status'] == 'UNKNOWN'})
    if rec:
        print('\nRecommended action (review only, configuration approval required):')
        for key, (value, why) in sorted(rec.items()):
            print('  %s -> %s   (%s)' % (key, value, why))
    if unknown:
        print('\nUNBEKANNT (no proof either way): ' + ', '.join(unknown))
    print('\nVERDICT: %s' % verdict)
    drift = bool(r['drift'])
    return 1 if verdict == 'FAIL' or (args.strict and (verdict == 'WARN' or drift)) else 0


def cmd_report(args):
    r = analysis.analyse(ROOT, args.racers)
    out = reporting.write(r, ROOT / args.out, load_measurements(ROOT))
    print('wrote %s/report.md and report.json' % out)
    return 0


def cmd_propose(args):
    r = analysis.analyse(ROOT, args.racers)
    rec = check.recommendation(r['rows'], r['limits'])
    project = GameProject(ROOT / 'game.project')
    result = change.plan(project, rec)
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / 'game.project.diff').write_text(result['diff'])
    (out / 'proposal.json').write_text(json.dumps(result['changes'], indent=2) + '\n')
    print(result['diff'] or 'No game.project change is recommended.')
    print('Proposal only: nothing was written to game.project. Approve with: riff-capacity apply --approve KEY=VALUE --approved-by "WHO/WHERE" [--write]')
    return 0


def cmd_apply(args):
    approvals = dict(a.split('=', 1) for a in args.approve or [])
    try:
        diff = change.apply(GameProject(ROOT / 'game.project'), approvals, args.approved_by, args.why or '', ROOT, write=args.write)
    except change.NotApproved as exc:
        print('NOT APPLIED: %s' % exc)
        return 2
    print(diff or 'no change')
    print('written to game.project and logged in %s' % change.LOG if args.write else 'DRY RUN: add --write to apply')
    return 0


def cmd_rollback(args):
    old = change.rollback_values(ROOT, args.last)
    print('Previous values (newest change first): ' + json.dumps(old))
    print('Revert with: riff-capacity apply ' + ' '.join('--approve %s=%s' % (k, v) for k, v in old.items() if v is not None) + ' --approved-by "WHO" --write')
    return 0


def cmd_measure(args):
    """Predict-and-falsify: bisect one limit in the real engine and compare the smallest clean value with the model's demand."""
    keys = {'instances': 'collection.max_instances', 'model': 'model.max_count', 'factory': 'factory.max_count', 'proxies': 'collection_proxy.max_count',
            'collisions': 'physics.max_collision_object_count', 'sound': 'sound.max_component_count', 'particlefx': 'particle_fx.max_count'}
    key = keys.get(args.key, args.key)
    limits = Limits(GameProject(ROOT / 'game.project'))
    r = analysis.analyse(ROOT, args.racers)
    scenarios = r['worlds'][args.track]['scenarios']
    demand = (scenarios.get('grid') or next(iter(scenarios.values()))).get(limits.table[key]['demand'], 0)
    boot = 'iron_chorus' if args.track in ('app', 'presentation') else args.track
    base = dict(kv.split('=', 1) for kv in args.raise_key or [])
    build_dir = args.build or 'build/default'
    paths = {} if not args.build else {'engine': args.build + '/engine/x86_64-linux/dmengine', 'project': args.build + '/game.projectc'}
    sources_newer = build.source_changes(ROOT, build_dir, boot)[0]
    before = build.fingerprint(ROOT, boot)
    result = runtime.measure_peak(ROOT, boot, key, max(1, demand - args.window), demand + args.window, base=base, settle=args.settle, timeout=90, log_path=ROOT / 'build/capacity/measure.log', **paths)
    entry = {'build': build_dir, 'sources_newer': sources_newer, 'inputs_stable': build.fingerprint(ROOT, boot) == before, 'track': args.track, 'key': key, 'predicted': demand, 'measured': result['peak'], 'runs': result['runs'], 'scenario': 'grid (12 racers, race start + %gs)' % args.settle}
    path = ROOT / MEASUREMENTS
    all_ = [m for m in load_measurements(ROOT) if (m['track'], m['key']) != (args.track, key)] + [entry]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(all_, indent=2) + '\n')
    print(json.dumps({k: v for k, v in entry.items() if k != 'runs'}))
    return 0 if entry['measured'] == demand else 1


def cmd_verify(args):
    limits = Limits(GameProject(ROOT / 'game.project'))
    problems = verify_keys(limits, ROOT / '.cache/defold/bob.jar', ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine')
    for key, problem in problems:
        print('MISMATCH %s: %s' % (key, problem))
    print('limits.json matches bob.jar and the engine binary' if not problems else '%d mismatches' % len(problems))
    return 1 if problems else 0


def cmd_classify(args):
    for item in errors.scan_log(Path(args.log).read_text(errors='replace')):
        print('%-9s %-34s x%-3d %s' % (item['kind'], item['key'] or '-', item['count'], item['line'][:110]))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog='riff-capacity', description=__doc__)
    p.add_argument('--racers', type=int, default=12)
    sub = p.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('scan'); s.add_argument('--terms', action='store_true'); s.set_defaults(fn=cmd_scan)
    s = sub.add_parser('check'); s.add_argument('--all', action='store_true'); s.add_argument('--driver'); s.add_argument('--strict', action='store_true'); s.set_defaults(fn=cmd_check)
    s = sub.add_parser('report'); s.add_argument('--out', default='build/capacity'); s.set_defaults(fn=cmd_report)
    s = sub.add_parser('propose'); s.add_argument('--out', default='build/capacity'); s.set_defaults(fn=cmd_propose)
    s = sub.add_parser('apply'); s.add_argument('--approve', action='append'); s.add_argument('--approved-by'); s.add_argument('--why'); s.add_argument('--write', action='store_true'); s.set_defaults(fn=cmd_apply)
    s = sub.add_parser('rollback'); s.add_argument('--last', type=int); s.set_defaults(fn=cmd_rollback)
    s = sub.add_parser('measure'); s.add_argument('track'); s.add_argument('key'); s.add_argument('--settle', type=float, default=12); s.add_argument('--raise-key', action='append'); s.add_argument('--window', type=int, default=40); s.add_argument('--build', help='isolated build directory (./tools/defold build --output build/X) to run instead of build/default'); s.set_defaults(fn=cmd_measure)
    s = sub.add_parser('verify-keys'); s.set_defaults(fn=cmd_verify)
    s = sub.add_parser('classify'); s.add_argument('log'); s.set_defaults(fn=cmd_classify)
    args = p.parse_args(argv)
    try:
        return args.fn(args)
    except runtime.RuntimeUnavailable as exc:
        print('RUNTIME UNAVAILABLE: %s' % exc)
        return 3


if __name__ == '__main__':
    sys.exit(main())
