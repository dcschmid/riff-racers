#!/usr/bin/env python3
"""UI sprint 2, package 19: contact sheets of the FINAL state and before | after pairs against the committed baseline pictures.

    make_visual.py SINCE_EPOCH STATUS.jsonl   only pictures written after this time are used (older files in build/evidence belong to earlier packages), and only
                                              for a (group, size) whose probe step has a CLEAN last status row (an invalid run's pictures are never used)

Reads build/evidence/<group>/<size>/*.png (the shots probes), writes screenshots/package-19/<group>-<size>.jpg (one labelled contact sheet per group and size, the
same layout as screenshots/baseline-9c41263/) and, for the six single screens the baseline kept at full size, screenshots/package-19/compare-<screen>-<size>.jpg
(left: baseline picture of main @ 9c41263, right: the same state in the final code). Needs ImageMagick (montage, convert)."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
EVIDENCE = ROOT / 'build/evidence'
OUT = ROOT / 'docs/engineering/ui-ux-sprint-2/screenshots/package-19'
BASE = ROOT / 'docs/engineering/ui-ux-sprint-2/screenshots/baseline-9c41263'
SIZES = ['1280x800', '1280x720', '1920x1080']
GROUPS = {'title': 'title-menu', 'main-menu': 'main-menu', 'select': 'select', 'setup': 'setup', 'shell': 'shell-pause-credits', 'settings': 'settings', 'results': 'results',
          'hud': 'hud-live', 'coop': 'coop', 'ui-kit': 'ui-kit'}
# (screen, picture group, tile file stem in the final run, baseline file)
SINGLES = [('main-menu', 'main-menu', 'main-menu', 'single-main-menu-main-menu-%s.jpg'), ('results', 'results', 'gold-p1-final', 'single-results-gold-p1-final-%s.jpg'),
           ('select', 'select', 'fresh-track-1-unlocked', 'single-select-fresh-track-1-unlocked-%s.jpg'), ('setup', 'setup', 'difficulty-default', 'single-setup-difficulty-default-%s.jpg'),
           ('pause', 'shell', 'pause-menu', 'single-shell-pause-menu-%s.jpg'), ('hud', 'hud', 'live-racing-a', 'single-hud-live-racing-a-%s.jpg')]


STEP = {'title': 'title-shots', 'main-menu': 'menu-shots', 'select': 'select-shots', 'setup': 'setup-shots', 'shell': 'shell-shots', 'settings': 'shell-shots', 'results': 'results-shots',
        'hud': 'hud-live', 'coop': 'coop-shots', 'ui-kit': 'ui-kit-shots'}


def clean_steps(path):
    last = {}
    for line in Path(path).read_text().splitlines():
        row = json.loads(line)
        last[row['name']] = row
    return {n for n, r in last.items() if r['exit'] == 0 and r['display_bad_samples'] == 0}


def run(*args):
    subprocess.run([str(a) for a in args], check=True, timeout=300)


def main():
    since = float(sys.argv[1])
    clean = clean_steps(sys.argv[2])
    base_tiles = {n: v['tiles'] for n, v in json.loads((BASE / 'index.json').read_text())['sheets'].items()}
    OUT.mkdir(parents=True, exist_ok=True)
    for old in list(OUT.glob('*.jpg')) + list(OUT.glob('index.json')):
        old.unlink()
    index = {'since_epoch': since, 'sheets': {}, 'compare': [], 'missing': []}
    for group in GROUPS:
        for size in SIZES:
            folder = EVIDENCE / group / size
            if group == 'ui-kit':
                folder = EVIDENCE / 'ui-kit' / 'run' / size         # the kit probe writes below its label (RIFF_KIT_LABEL, default run)
            if '%s-%s' % (STEP[group], size) not in clean:
                index['missing'].append('%s/%s (no clean run)' % (group, size))
                continue
            tiles = sorted(p for p in folder.glob('*.png') if p.stat().st_mtime >= since and '__' not in p.name) if folder.is_dir() else []
            if not tiles:
                index['missing'].append('%s/%s' % (group, size))
                continue
            target = OUT / ('%s-%s.jpg' % (GROUPS[group], size))
            wanted = base_tiles.get(target.name)            # the sheet of the baseline names its tiles: use the same ones so that the two sheets can be compared
            if wanted:
                by_stem = {p.stem: p for p in tiles}
                tiles = [by_stem[t] for t in wanted if t in by_stem] or tiles
            run('montage', '-label', '%t', '-pointsize', '11', *tiles, '-tile', '4x', '-geometry', '320x+4+4', '-background', '#202020', '-fill', 'white', '-quality', '70', target)
            index['sheets'][target.name] = {'tiles': [p.stem for p in tiles], 'bytes': target.stat().st_size}
    for size in SIZES:                                        # the two HUD scenario sheets of the baseline (17 scenarios), same tiles
        if 'hud-preview-%s' % size not in clean:
            index['missing'].append('hud preview sheets %s (no clean run)' % size)
            continue
        folder = EVIDENCE / 'hud' / size
        for part in (1, 2):
            target = OUT / ('hud-preview-%d-%s.jpg' % (part, size))
            wanted = base_tiles.get(target.name, [])
            tiles = [folder / (t + '.png') for t in wanted if (folder / (t + '.png')).is_file() and (folder / (t + '.png')).stat().st_mtime >= since]
            if not tiles:
                index['missing'].append(target.name)
                continue
            run('montage', '-label', '%t', '-pointsize', '11', *tiles, '-tile', '4x', '-geometry', '320x+4+4', '-background', '#202020', '-fill', 'white', '-quality', '70', target)
            index['sheets'][target.name] = {'tiles': [p.stem for p in tiles], 'bytes': target.stat().st_size}
    if 'pit-shots-rain' in clean:                              # the seven moments of a real race with a pit stop (heavy rain, seed 731): build/evidence/pit holds the last run
        tiles = sorted((EVIDENCE / 'pit').glob('0[1-7]-*.png'))
        if len(tiles) == 7 and all(p.stat().st_mtime >= since for p in tiles):
            target = OUT / 'pit-shots-rain-1280x800.jpg'
            run('montage', '-label', '%t', '-pointsize', '12', *tiles, '-tile', '4x', '-geometry', '480x+4+4', '-background', '#202020', '-fill', 'white', '-quality', '72', target)
            index['sheets'][target.name] = {'tiles': [p.stem for p in tiles], 'bytes': target.stat().st_size}
    for screen, group, stem, baseline in SINGLES:
        for size in SIZES:
            if '%s-%s' % (STEP[group], size) not in clean:
                index['missing'].append('compare %s %s (no clean run)' % (screen, size))
                continue
            after = EVIDENCE / group / size / (stem + '.png')
            before = BASE / (baseline % size)
            if not (after.is_file() and after.stat().st_mtime >= since and before.is_file()):
                index['missing'].append('compare %s %s' % (screen, size))
                continue
            target = OUT / ('compare-%s-%s.jpg' % (screen, size))
            run('magick', '(', before, '-resize', '960x', '-gravity', 'NorthWest', '-fill', 'white', '-undercolor', 'black', '-pointsize', '16', '-annotate', '+6+6', ' BASELINE 9c41263 ', ')',
                '(', after, '-resize', '960x', '-gravity', 'NorthWest', '-fill', 'white', '-undercolor', 'black', '-pointsize', '16', '-annotate', '+6+6', ' FINAL ', ')', '+append', '-quality', '72', target)
            index['compare'].append(target.name)
    (OUT / 'index.json').write_text(json.dumps(index, indent=1))
    print('sheets', len(index['sheets']), 'compare', len(index['compare']), 'missing', len(index['missing']))


if __name__ == '__main__':
    main()
