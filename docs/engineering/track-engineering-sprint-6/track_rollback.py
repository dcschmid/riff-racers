#!/usr/bin/env python3
"""Take ONE World 1 track back to its state before Sprint 6's track packages (T00 to T16) and leave the other four as they are (Sprint 6 F04).

  python3 docs/engineering/track-engineering-sprint-6/track_rollback.py <track id>      then: ./tools/assets data && ./tools/defold build

Changes the working tree and the index, never commits, and refuses to run on tracked changes. From the old commit it takes the track's data, its built road pieces, its generator files, its race
collection, its sound world and its own entries in weather.json, vfx.json and pitstop.json. Everything shared stays as today: code, kits, figures, songs, texts in tracks.json, tests.
Undo before a commit: git restore --source=HEAD --staged --worktree ."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
# Track id: (last commit before its packages, prefix of its generator files)
TRACKS = {
    'iron_chorus': ('23216452', 'iron_chorus'),
    'razorline_riot': ('27caad75', 'razorline'),
    'cathedral_of_ash': ('e50437e3', 'cathedral'),
    'machine_reign': ('1bdbfd26', 'machine_reign'),
    'frostfire_run': ('005e4499', 'frostfire_run'),
}
WORLDS, BUILT, GENERATORS = 'game/worlds/metal/', 'assets/processed/metal/', 'tools/asset_import/tracks/'


def git(*args):
    return subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, text=True, check=True).stdout


def names(commit, folder):
    return set(git('ls-tree', '--name-only', commit, folder).split())


def track_paths(track, base, prefix):
    if track == 'iron_chorus':          # the first track lives beside the folders of the other four
        paths = {p for c in (base, 'HEAD') for p in names(c, WORLDS) if Path(p).name not in TRACKS} | {BUILT + 'circuit'}
    else: paths = {WORLDS + track, BUILT + track, 'game/main/race_%s.collection' % track}
    paths |= {'game/content/audio/worlds/%s.lua' % track}
    paths |= {p for c in (base, 'HEAD') for p in names(c, GENERATORS) if Path(p).name.startswith(prefix)}
    return sorted(p for p in paths if names(base, p) or names('HEAD', p))


def take_entries(now, old, track):
    """Every entry whose key is the track id, at any depth, comes from the old file. Returns how many changed."""
    count = 0
    for key in set(now) | set(old):
        if key == track:
            if now.get(key) == old.get(key): continue
            count += 1
            if key in old: now[key] = old[key]
            else: del now[key]
        elif isinstance(now.get(key), dict) and isinstance(old.get(key), dict): count += take_entries(now[key], old[key], track)
    return count


def edit(path, base, change):
    file = ROOT / path
    text = file.read_text()
    now = json.loads(text)
    changed = change(now, json.loads(git('show', base + ':' + path)))
    if changed: file.write_text(json.dumps(now, indent=2 if '\n  "' in text else None, ensure_ascii=False) + '\n')
    print('%s: %d entries' % (path, changed))


def steam_model(now, old):
    now['tf-steam-jet'] = old['tf-steam-jet']
    return 1


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in TRACKS: sys.exit(__doc__ + '\n\nTracks: ' + ', '.join(TRACKS))
    track = sys.argv[1]
    base, prefix = TRACKS[track]
    if git('status', '--porcelain', '--untracked-files=no').strip(): sys.exit('Refused: the working tree has changes. Commit or put them aside first, this command would overwrite them.')
    git('restore', '--source=' + base, '--staged', '--worktree', '--', *track_paths(track, base, prefix))       # files the old commit does not know are removed
    for name in ('weather', 'vfx', 'pitstop'):
        edit('game/content/foundation/%s.json' % name, base, lambda now, old: take_entries(now, old, track))
    # T04-T10 gave the model of the old steam jets the new smoke material, which has no fog colour: with the old life.json the game stopped at the start of the race.
    if track == 'machine_reign': edit('assets/presentation.json', base, steam_model)
    print('%s is back at %s. Next: ./tools/assets data && ./tools/defold build' % (track, base))


if __name__ == '__main__': main()
