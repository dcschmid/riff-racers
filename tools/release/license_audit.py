#!/usr/bin/env python3
"""License inventory of what a release bundle really contains (ALPHA-06).

    python3 tools/release/license_audit.py --out docs/releases/alpha/artifacts/alpha06 \
        --bundle dist/beta/0.3.0-alpha.1/linux/RiffchargedRacing --bundle dist/beta/0.3.0-alpha.1/windows/RiffchargedRacing

It starts at the project's main collection and the bootstrap resources, follows every `/path` reference in the project's text resources
(collections, game objects, models, atlases, cubemaps, sounds, factories, materials, fonts ...) and collects the source files of the
non-code content that the game can load: models and textures (glb/png/jpg/svg), fonts (ttf), sounds (ogg/wav). Each of them has to be
covered by a row of assets/licenses/registry.json (its `output`/`source` fields, brace and glob patterns understood) or, for sounds, by
the audio rights inventory. The distribution duties are checked against the bundle directories: every license text a registry row names
has to be in the bundle, every Linux runtime library has notices and corresponding sources, the Windows Vulkan loader has its license.
It decides nothing legally: unresolved rows are listed, and the audio `REVIEW` rows stay blockers.
"""
import argparse
import csv
import fnmatch
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTENT = {'.glb', '.gltf', '.png', '.jpg', '.jpeg', '.svg', '.ttf', '.otf', '.ogg', '.wav', '.mp3', '.flac'}
TEXT = {'.collection', '.go', '.model', '.atlas', '.cubemap', '.sound', '.factory', '.collectionfactory', '.collectionproxy', '.material',
        '.particlefx', '.tilesource', '.gui', '.font', '.script', '.gui_script', '.render', '.render_script', '.input_binding', '.gamepads',
        '.display_profiles', '.texture_profiles', '.label', '.sprite', '.tilemap', '.buffer', '.light', '.lua', '.json', '.appmanifest', '.project'}
REF = re.compile(r'(/(?:assets|game)/[A-Za-z0-9_./+-]+)')


def expand(text):
    """'assets/processed/{a,b}/x.glb' -> two paths; splits a free text field into path patterns."""
    out, depth, current = [], 0, ''
    for char in text:
        if char == '{': depth += 1
        if char == '}': depth -= 1
        if depth == 0 and char in ',;\n ' and current:
            out.append(current);current = ''
        elif depth == 0 and char in ',;\n ': continue
        else: current += char
    if current: out.append(current)
    result = []
    for item in out:
        item = item.strip('`"\'()')
        match = re.search(r'\{([^{}]*)\}', item)
        queue = [item]
        while queue:
            value = queue.pop()
            match = re.search(r'\{([^{}]*)\}', value)
            if not match:
                result.append(value);continue
            for option in match.group(1).split(','):
                queue.append(value[:match.start()] + option.strip() + value[match.end():])
    return [p for p in result if '/' in p or '.' in p]


def registry_patterns(registry):
    rows = []
    for kind in ('packs', 'local_assets'):
        for row in registry[kind]:
            patterns = []
            for field in ('output', 'source', 'sources', 'outputs', 'runtime_outputs'):
                value = row.get(field)
                if isinstance(value, list): value = ' '.join(value)
                if value: patterns += expand(value)
            rows.append((row['id'], row['license'], patterns, row.get('license_file')))
    return rows


def covered_by(path, rows):
    stem = path.rsplit('.', 1)[0]
    for ident, license, patterns, _ in rows:
        for pattern in patterns:
            if pattern.endswith('/') and path.startswith(pattern): return ident
            if '*' in pattern and (fnmatch.fnmatch(path, pattern) or fnmatch.fnmatch(stem, pattern)): return ident
            if path == pattern or stem == pattern: return ident      # a row may name a model without its extension
            # a pattern naming a model without its folder part is never accepted: the registry rows spell their paths out
    return None


def crawl():
    """Every project file reachable from the bootstrap resources (text references, transitive)."""
    config = (ROOT / 'game.project').read_text()
    seeds = set(m.group(1)[1:].rsplit('.', 0)[0] for m in re.finditer(r'=\s*(/[A-Za-z0-9_./-]+)', config))
    queue, seen, found = [], set(), set()
    for seed in seeds:
        base = seed
        for suffix in ('c', ''):
            if (ROOT / (base[:-1] if suffix == 'c' and base.endswith('c') else base)).is_file():
                queue.append(base[:-1] if suffix == 'c' and base.endswith('c') else base);break
    while queue:
        relative = queue.pop()
        if relative in seen: continue
        seen.add(relative)
        path = ROOT / relative
        if not path.is_file(): continue
        suffix = path.suffix.lower()
        if suffix in CONTENT: found.add(relative)
        if suffix in TEXT:
            try: text = path.read_text(errors='replace')
            except OSError: continue
            for match in REF.finditer(text):
                reference = match.group(1)[1:]
                if (ROOT / reference).is_file(): queue.append(reference)
                elif reference.endswith('c') and (ROOT / reference[:-1]).is_file(): queue.append(reference[:-1])
    return sorted(found)


# The list of the current release (regenerated for 0.1.0-alpha.1: 132 sounds, 122 CLEAR, 10 REVIEW). The alpha04 copy it replaces predated the ambience swap.
DEFAULT_RIGHTS = 'docs/releases/alpha/artifacts/final/audio-runtime-asset-list.csv'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    parser.add_argument('--bundle', action='append', default=[])
    parser.add_argument('--rights', default=DEFAULT_RIGHTS, help='audio rights list (tools/audio_pipeline/final_audit.py assets --out FILE); regenerate it before every release, a stale copy hides changed sounds')
    parser.add_argument('--bob-report', action='append', default=[], help='Bob build report JSON of the bundles (resource list)')
    args = parser.parse_args()
    out = Path(args.out);out.mkdir(parents=True, exist_ok=True)
    registry = json.loads((ROOT / 'assets/licenses/registry.json').read_text())
    rows = registry_patterns(registry)
    result = dict(findings=[], sections={})  # type: dict

    # 1. Non-audio content reachable from the main collection
    reached = crawl()
    by_kind = {}
    uncovered = []
    for path in reached:
        suffix = Path(path).suffix.lower()
        if suffix in ('.ogg', '.wav', '.mp3', '.flac'): continue
        row = covered_by(path, rows)
        by_kind.setdefault(suffix, [0, 0]);by_kind[suffix][0] += 1
        if row: by_kind[suffix][1] += 1
        else: uncovered.append(path)
    result['sections']['content'] = dict(reached_files=len(reached), covered_by_suffix=by_kind, uncovered=uncovered)

    # 2. Sounds: the bundle's .oggc set against the audio rights inventory
    rights = {}
    with (ROOT / args.rights).open() as handle:
        for row in csv.DictReader(handle): rights[row['bundle_path']] = row
    bundled = set()
    for report in args.bob_report:
        for item in json.loads(Path(report).read_text())['resources']:
            if item['file'].endswith('.oggc'): bundled.add(item['file'])
    audio = dict(inventory=len(rights), bundled=len(bundled), in_bundle_not_in_inventory=sorted(bundled - set(rights)) if bundled else None,
                 in_inventory_not_in_bundle=sorted(set(rights) - bundled) if bundled else None)
    stages = {}
    for row in rights.values(): stages[row['licence_stage']] = stages.get(row['licence_stage'], 0) + 1
    audio['stages'] = stages
    audio['review'] = sorted((r['bundle_path'], r['licence_row']) for r in rights.values() if r['licence_stage'] != 'CLEAR')
    result['sections']['audio'] = audio

    # 3. Distribution duties against the bundles
    import hashlib
    lock = json.loads((ROOT / 'tools/release/runtime-lock.json').read_text())
    duties = []
    for bundle in args.bundle:
        bundle = ROOT / bundle if not Path(bundle).is_absolute() else Path(bundle)
        item = dict(bundle=str(bundle.relative_to(ROOT)) if bundle.is_relative_to(ROOT) else bundle.name, missing=[], not_shipped_text=[], checked=0)
        for ident, license, patterns, license_file in rows:
            if not license_file: continue
            if license_file.startswith('assets/licenses/'): target = bundle / 'licenses/assets' / license_file[len('assets/licenses/'):]
            elif license_file.startswith('assets/audio/licenses/'): target = bundle / 'licenses/audio' / license_file[len('assets/audio/licenses/'):]
            else:
                item['not_shipped_text'].append(ident + ': ' + license_file);continue         # a document of the repository that is not part of the bundle
            item['checked'] += 1
            if not target.is_file(): item['missing'].append(ident + ': ' + license_file)
        for name in ('LICENSE.txt', 'FEEDBACK.txt', 'THIRD_PARTY_NOTICES.txt', 'build-info.txt', 'package-files.json', 'licenses/Defold-LICENSE.txt', 'README.txt'):
            if not (bundle / name).is_file(): item['missing'].append(name)
        for name in ('NOTICE.txt', 'Apache-2.0.txt', 'LGPL-2.0.txt'):
            if not (bundle / 'licenses/assets/defold' / name).is_file(): item['missing'].append('defold/' + name)
        if (bundle / 'lib').is_dir():
            for package in lock['linux']:
                if not (bundle / 'third_party/notices' / (package['name'] + '.txt')).is_file(): item['missing'].append('runtime notice ' + package['name'])
            for source in lock['linux_sources']:
                path = bundle / 'third_party/sources' / source['url'].rsplit('/', 1)[1]
                if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != source['sha256']: item['missing'].append('runtime source ' + path.name)
            item['linux_runtime_packages'] = len(lock['linux']);item['linux_source_files'] = len(lock['linux_sources'])
        if (bundle / 'vulkan-1.dll').is_file():
            item['vulkan_loader_sha256'] = hashlib.sha256((bundle / 'vulkan-1.dll').read_bytes()).hexdigest()
            if not (bundle / 'third_party/VulkanRT-License.txt').is_file(): item['missing'].append('VulkanRT-License.txt')
        duties.append(item)
    result['sections']['duties'] = duties

    # 4. Licence kinds of the registry (what the bundle's notices have to cover)
    kinds = {}
    for ident, license, patterns, license_file in rows: kinds[license] = kinds.get(license, 0) + 1
    result['sections']['registry_licenses'] = kinds
    (out / 'license-audit.json').write_text(json.dumps(result, indent=1, sort_keys=True) + '\n')
    print(json.dumps({k: (v if k != 'content' else dict(reached=v['reached_files'], uncovered=len(v['uncovered']))) for k, v in result['sections'].items() if k != 'duties'}, indent=1)[:3000])
    for item in duties: print(item['bundle'], 'missing:', item['missing'])


if __name__ == '__main__':
    main()
