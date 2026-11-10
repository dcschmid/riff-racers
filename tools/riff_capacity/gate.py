"""Build and validation gate: proven overruns are errors, warnings are printed, unknowns are named. It never replaces the Bob build."""
from . import analysis, check, errors


def evaluate(root, project_text=None):
    """-> (errors, warnings, unknown): lists of printable lines. FAIL rows (modelled/measured demand above the configured capacity) are errors."""
    report = analysis.analyse(root, project_text=project_text)
    errs, warns = [], []
    rec = check.recommendation(report['rows'], report['limits'])
    for r in check.worst_by_key(report['rows']):
        if r['status'] == 'FAIL':
            errs.append('capacity: %s needs %s %s (%s, %s) but %s=%s (%s). Suggested %s; game.project changes need the owner\'s approval (./tools/riff-capacity propose).'
                        % (r['label'], r['required'], r['unit'], r['scenario'], r['certainty'], r['key'], r['configured'], r['source'], r['suggested']))
        elif r['status'] == 'WARN':
            warns.append('capacity: %s uses %.0f %% of %s=%s on %s (needs %s, suggested %s)' % (r['label'], r['percent'], r['key'], r['configured'], r['scenario'], r['required'], r['suggested']))
    for rel, registered, found in report['drift']:
        warns.append('capacity: UNBEKANNT - %s has %d factory.create calls, spawn.py models %d: the demand of that site is not counted' % (rel, found, registered))
    count, newest = report['source_changes']
    if count:
        warns.append('capacity: %d race inputs are newer than build/default (e.g. %s): engine runs use the older build' % (count, ', '.join(newest[:2])))
    for key, source, compiled in report['stale']:
        warns.append('capacity: stale build - %s is %s in game.project but %s in build/: rebuild before trusting engine runs' % (key, source, compiled))
    unknown = sorted({r['key'] for r in check.worst_by_key(report['rows']) if r['status'] == 'UNKNOWN'})
    return errs, warns, unknown


def explain_log(text):
    """Printable capacity diagnosis of an engine or Bob log ([] when it holds none)."""
    out = []
    for item in errors.scan_log(text):
        if item['kind'] == 'limit':
            out.append('capacity: %s - %s (x%d). Run ./tools/riff-capacity check.' % (item['key'], item['note'], item['count']))
        elif item['kind'] == 'follow_on':
            out.append('capacity: follow-on Lua error after a failed spawn (x%d): fix the limit first' % item['count'])
        else:
            out.append('capacity: unmapped capacity message (x%d): %s' % (item['count'], item['line'][:120]))
    return out
