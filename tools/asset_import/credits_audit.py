"""Fidelity guard for the generated credits: no attribution or license word may be lost or Markdown-polluted.

audit(root) returns a list of error strings (empty = pass). It is part of ./tools/validate and of the asset build.
"""
import re
from collections import Counter
from pathlib import Path
import credits_parse as cp

MARKDOWN = [re.compile(p) for p in (r'^#{1,6}\s', r'\|\s*:?-{3,}', r'`', r'^\s*\|', r'\*\*', r'^[-*+]\s', r'<!--')]


def tokens(text):
    return Counter(re.findall(r'[^\W_]+', text.casefold()))


def strings(value, skip_body=False):
    if isinstance(value, str): yield value
    elif isinstance(value, dict):
        for k, v in value.items():
            if skip_body and k == 'body': continue
            yield from strings(v, skip_body)
    elif isinstance(value, list):
        for v in value: yield from strings(v, skip_body)


def font_glyphs(root):
    text = (root / 'game/ui/fonts/hud_label.font').read_text()
    m = re.search(r'^characters:\s*"(.*)"\s*$', text, re.M)
    return set(m.group(1).replace('\\"', '"').replace('\\\\', '\\')) if m else set()


def ws(text):
    return ' '.join(text.split())


def audit(root, chs=None):
    root, errors = Path(root), []
    chs = chs if chs is not None else cp.chapters(root)
    by_id = {c['id']: c for c in chs}
    if [c['id'] for c in chs] != ['people', 'provenance', 'audio', 'licenses']: errors.append('unexpected chapter list')
    # 1. Markdown sources: every word survives (superset: labels may be added).
    for cid, path in (('provenance', 'assets/licenses/ASSETS.md'), ('audio', 'assets/audio/licenses/AUDIO_ASSETS.md')):
        source = tokens((root / path).read_text(encoding='utf-8'))
        got = tokens(' '.join(strings(by_id[cid])))
        lost = source - got
        if lost: errors.append('%s lost words from %s: %s' % (cid, path, ', '.join(sorted(lost)[:12])))
    # 2. License files: verbatim apart from whitespace and rule lines.
    registry = __import__('json').loads((root / 'assets/licenses/registry.json').read_text())
    legal = {b['f'][1]['v']: b for b in by_id['licenses']['blocks'] if b['k'] == 'legal'}
    for path in sorted({p['license_file'] for p in registry['packs']}):
        block = legal.get(path)
        if block is None: errors.append('no legal block for ' + path); continue
        raw = [l for l in cp.normalize((root / path).read_text(encoding='utf-8')).split('\n') if not re.fullmatch(r'[-=_*~\s]{3,}', l)]
        got = ws(' '.join(i.get('t', '') for i in block['body']))
        if ws(' '.join(raw)) != got: errors.append('license text changed: ' + path)
        if tokens(' '.join(raw)) != tokens(got): errors.append('license words changed: ' + path)
    # 3. Registry creators / licenses and the hand-written first page.
    licensed = tokens(' '.join(strings(by_id['licenses'])))
    for pack in registry['packs']:
        for key in ('creator', 'license'):
            if tokens(pack[key]) - licensed: errors.append('registry %s missing from licenses: %s' % (key, pack[key]))
    if tokens(cp.LEGACY_PAGE1) - tokens(' '.join(strings(by_id['people']))): errors.append('people page lost words')
    # 4. No raw Markdown, only glyphs the label font can draw, no empty strings, sane structure.
    glyphs = font_glyphs(root)
    for c in chs:
        for s in strings(c, skip_body=True):
            if not s.strip(): errors.append('empty string in ' + c['id'])
            for pattern in MARKDOWN:
                if pattern.search(s): errors.append('raw markdown in %s: %r' % (c['id'], s[:60])); break
        for s in strings(c):
            bad = sorted({ch for ch in s if glyphs and ch not in glyphs})
            if bad: errors.append('glyphs missing from label font in %s: %s' % (c['id'], ''.join(bad)))
        for b in c['blocks']:
            if b['k'] == 'card' and 't' not in b and not b['f']: errors.append('empty card in ' + c['id'])
            for f in b.get('f', []):
                if not ('n' in f or ('l' in f and ('v' in f or f.get('items')))): errors.append('bad field in %s: %r' % (c['id'], f))
    # 5. Deterministic output.
    if cp.to_lua(chs) != cp.to_lua(cp.chapters(root)): errors.append('credits output is not deterministic')
    return errors
