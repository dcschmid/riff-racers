#!/usr/bin/env python3
"""UI sprint 2, package 19: how much of the pass the screen lock cost (numbers for 11-open-issues.md U4).

    lock_stats.py STATUS.jsonl DISPLAY-TRANSITIONS.log"""
import datetime
import json
import sys

rows = [json.loads(l) for l in open(sys.argv[1])]
invalid = [r for r in rows if r['display_bad_samples'] > 0]
wasted = sum(r['seconds'] for r in invalid)
steps = {r['name'] for r in rows}
clean = {}
for r in rows:
    clean[r['name']] = (r['exit'] == 0 and r['display_bad_samples'] == 0)
print('status rows: %d, steps touched: %d, steps with a clean last row: %d' % (len(rows), len(steps), sum(1 for v in clean.values() if v)))
print('attempts discarded because the display was off or locked: %d (%.1f h of engine time)' % (len(invalid), wasted / 3600))
failed = [r for r in rows if r['exit'] != 0 and r['display_bad_samples'] == 0]
print('attempts that failed on a good display: %d -> %s' % (len(failed), ', '.join('%s#%d' % (r['name'], r['attempt']) for r in failed)))
t, locked_since, total, events = None, None, 0.0, 0
for line in open(sys.argv[2]):
    stamp = datetime.datetime.strptime(line[:19], '%Y-%m-%d %H:%M:%S')
    locked = 'locker=1' in line
    if locked and locked_since is None:
        locked_since, events = stamp, events + 1
    if not locked and locked_since is not None:
        total += (stamp - locked_since).total_seconds()
        locked_since = None
print('lock events: %d, locked time between the first and the last logged transition: %.1f h' % (events, total / 3600))
