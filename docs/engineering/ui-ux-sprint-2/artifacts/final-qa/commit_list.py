#!/usr/bin/env python3
"""UI sprint 2, package 19: the commit list of the whole sprint, grouped by package, read from git (nothing typed by hand).

    commit_list.py [FIRST..LAST]      default 406a0d0..HEAD (406a0d0 = the state the sprint started from)

A commit belongs to the package named in its subject ("package 07", "package 03 follow-up" ...). Commits without a package name are listed under their own
heading ("Sprint 2", "Sprint 2b", "Other"). Output: Markdown table (package, commits, files touched, lines added / removed, areas)."""
import re
import subprocess
import sys
from collections import OrderedDict

RANGE = sys.argv[1] if len(sys.argv) > 1 else '406a0d0..HEAD'


def git(*args):
    return subprocess.run(['git', *args], capture_output=True, text=True, check=True).stdout


def area(path):
    if path.startswith('game/core/'):
        return 'game/core'
    if path.startswith('game/ui/') or path.startswith('game/app/') or path.startswith('game/main/'):
        return 'game UI/app'
    if path.startswith('tests/'):
        return 'tests'
    if path.startswith('tools/'):
        return 'tools'
    if path.startswith('docs/engineering/ui-ux-sprint-2/screenshots') or '/artifacts/' in path:
        return 'evidence'
    if path.startswith('docs/') or path in ('CHANGELOG.md', 'README.md'):
        return 'docs'
    return 'other'


groups = OrderedDict()
for line in git('log', '--reverse', '--format=%H|%h|%s', RANGE).splitlines():
    full, short, subject = line.split('|', 2)
    match = re.search(r'package (\d+)', subject, re.I)
    if match and len(match.group(1)) == 1:      # the original sprint-2 packages 1..5 are written without a leading zero; the numbered work packages are 00, 01, ...
        key = 'Sprint 2'
    elif match:
        key = 'Package %s' % match.group(1)
    elif re.search(r'sprint 2b', subject, re.I):
        key = 'Sprint 2b'
    elif re.search(r'sprint 2', subject, re.I):
        key = 'Sprint 2'
    else:
        key = 'Other (not a UI package)'
    stats = git('show', '--numstat', '--format=', full).splitlines()
    files, added, removed, areas = 0, 0, 0, set()
    for stat in stats:
        parts = stat.split('\t')
        if len(parts) == 3:
            files += 1
            added += int(parts[0]) if parts[0].isdigit() else 0
            removed += int(parts[1]) if parts[1].isdigit() else 0
            areas.add(area(parts[2]))
    entry = groups.setdefault(key, {'hashes': [], 'files': 0, 'added': 0, 'removed': 0, 'areas': set()})
    entry['hashes'].append(short)
    entry['files'] += files
    entry['added'] += added
    entry['removed'] += removed
    entry['areas'] |= areas


def order(key):
    nums = re.findall(r'\d+', key)
    return (0, 0) if key == 'Sprint 2' else (1, 0) if key == 'Sprint 2b' else (2, int(nums[0])) if nums else (3, 0)


print('| Part | Commits | Files (sum over commits) | + / - lines | Areas touched |')
print('|---|---|---:|---:|---|')
total = 0
for key in sorted(groups, key=order):
    entry = groups[key]
    total += len(entry['hashes'])
    print('| %s | %d: %s | %d | +%d / -%d | %s |' % (key, len(entry['hashes']), ' '.join('`%s`' % h for h in entry['hashes']), entry['files'], entry['added'], entry['removed'],
                                                   ', '.join(sorted(entry['areas']))))
print('\nTotal: %d commits in %s.' % (total, RANGE))
