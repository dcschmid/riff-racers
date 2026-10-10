"""Guard external coverage, source fidelity, exact legal resources and shipped font glyphs."""
import hashlib
import json
import re
from pathlib import Path
import credits_parse as cp

def strings(v):
    if isinstance(v, str): yield v
    elif isinstance(v, dict):
        for x in v.values(): yield from strings(x)
    elif isinstance(v, list):
        for x in v: yield from strings(x)

def font_glyphs(root):
    text = (root / 'game/ui/fonts/hud_label.font').read_text()
    match = re.search(r'^characters:\s*"(.*)"\s*$', text, re.M)
    return set(match.group(1).replace('\\"', '"').replace('\\\\', '\\')) if match else set()

def audit(root, data=None):
    root, errors = Path(root), []
    data = data if data is not None else cp.content(root)
    pin = json.loads((root / 'tools/defold-version.json').read_text())
    engine = json.loads((root / 'assets/licenses/defold/sources.json').read_text())
    if engine['engine_version'] != pin['version']: errors.append('engine notices must match the pinned Defold version')
    if data != cp.content(root): errors.append('credits metadata differs from its source of truth')
    ids = [s['id'] for s in data['sections']]
    if ids != ['development', 'art', 'music', 'tools', 'licenses', 'thanks']: errors.append('unexpected section list')
    packs = json.loads((root / 'assets/licenses/registry.json').read_text())['packs']
    external = {p['id'] for p in packs if p['license'] not in cp.ORIGINAL_LICENSES}
    covered = [key for e in data['third_party'] for key in e.get('packs', [])]
    if set(covered) != external: errors.append('external registry coverage mismatch')
    if len(covered) != len(set(covered)): errors.append('duplicate third-party pack')
    platform = json.loads((root / 'assets/licenses/runtime/sources.json').read_text())
    for f in platform['files']:
        path = root / f['path']
        if not path.is_file(): errors.append('missing platform license: ' + f['path']); continue
        if hashlib.sha256(path.read_bytes()).hexdigest() != f['sha256']:
            errors.append('platform license bytes changed: ' + f['path'])
    glyphs = font_glyphs(root)
    resources = (root / 'game.project').read_text()
    for entry in data['third_party']:
        for f in entry['files']:
            path = root / f['path']
            if not path.is_file(): errors.append('missing license: ' + f['path']); continue
            if hashlib.sha256(path.read_bytes()).hexdigest() != f['sha256']: errors.append('license bytes changed: ' + f['path'])
            if f['path'] not in resources: errors.append('unbundled legal resource: ' + f['path'])
            bad = {c for c in path.read_text() if not c.isspace()} - glyphs
            if bad: errors.append('license glyphs missing: ' + f['path'] + ': ' + ''.join(sorted(bad)))
    for text in strings(data):
        if not text.strip(): errors.append('empty credit value')
        bad = set(text) - glyphs
        if bad: errors.append('credits glyphs missing: ' + ''.join(sorted(bad)))
    return errors
