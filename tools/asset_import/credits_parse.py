"""License sources -> structured in-game credits (presentation only; credits_audit proves nothing is lost).

Output is a list of chapters {id,title,blocks}. Block kinds:
  head  {l:1|2|3, t, d?}                  section heading (d = date)
  para  {t}                               reflowed paragraph
  list  {items}                           bullet list
  card  {kick?, t, f:[field...]}          one asset / pack / track entry
  legal {t, f:[field...], body:[item...]} full license text, verbatim apart from whitespace
Fields: {l,v,s?} label/value, {l,items,s?} label/list, {n} free note. s=1 marks a technical (secondary) value.
Body items: {k:'p'|'h'|'line'|'rule'|'gap', t?}.
Sources are read from the same files the repository already maintains; nothing is duplicated by hand.
Markdown parsing lives in credits_md.py; this module adds the license texts, the chapters and the Lua serializer.
"""
import json, re
from credits_md import SECONDARY, field, inline, normalize, parse_markdown

PEOPLE_INTRO = 'External creators and full asset licenses follow.'
# The original single hand-written page; credits_audit checks every word of it is still present.
LEGACY_PAGE1 = ('Project contributors\n\nDefold 1.13.2 / Lua / Bullet 3D\nBlender / Python\n\n'
                'Original music, world art and starter roster by project contributors.\n\n' + PEOPLE_INTRO)
PEOPLE = [
    {'k': 'head', 'l': 2, 't': 'Development'},
    {'k': 'para', 't': 'Project contributors'},
    {'k': 'head', 'l': 2, 't': 'Tools'},
    {'k': 'list', 'items': ['Defold 1.13.2 / Lua / Bullet 3D', 'Blender / Python']},
    {'k': 'head', 'l': 2, 't': 'Music and art'},
    {'k': 'para', 't': 'Original music, world art and starter roster by project contributors.'},
    {'k': 'para', 't': PEOPLE_INTRO},
]
CAPS = re.compile(r'^[A-Z][A-Z &/-]{2,39}$')
LABELLED = re.compile(r'^[A-Za-z ]{2,24}:\s')


def legal_body(text):
    """License text -> body items. Tab-indented notices keep their lines; prose is reflowed into paragraphs."""
    lines = [l for l in normalize(text).split('\n')]
    nonblank = [l for l in lines if l.strip()]
    raw = [l for l in text.replace('\r\n', '\n').split('\n') if l.strip()]
    kept = sum(1 for l in raw if l.startswith('\t') or l.startswith('  ')) * 2 >= max(1, len(raw))
    body = []
    def gap():
        if body and body[-1]['k'] != 'gap': body.append({'k': 'gap'})
    if kept:
        for l in lines:
            s = ' '.join(l.split())
            if not s: gap()
            elif re.fullmatch(r'[-=_*~\s]{3,}', s): body.append({'k': 'rule'})
            else: body.append({'k': 'line', 't': s})
        return trim(body)
    block = []
    def emit():
        if not block: return
        words = [' '.join(l.split()) for l in block]
        if any(LABELLED.match(w) for w in words): body.extend({'k': 'line', 't': w} for w in words)
        else: body.append({'k': 'p', 't': ' '.join(words)})
        block.clear()
    for l in lines:
        s = ' '.join(l.split())
        if not s: emit(); gap()
        elif re.fullmatch(r'[-=_*~\s]{3,}', s): emit(); body.append({'k': 'rule'})
        elif CAPS.match(s) and len(s.split()) <= 4: emit(); body.append({'k': 'h', 't': s})
        else: block.append(s)
    emit()
    return trim(body)


def trim(body):
    while body and body[0]['k'] == 'gap': body.pop(0)
    while body and body[-1]['k'] == 'gap': body.pop()
    return body


def license_blocks(root, registry):
    order, groups = [], {}
    for pack in registry['packs']:
        path = pack['license_file']
        if path not in groups: groups[path] = {'license': pack['license'], 'creators': []}; order.append(path)
        g = groups[path]
        if pack['license'] != g['license']: raise ValueError('license ids differ for ' + path)
        if pack['creator'] not in g['creators']: g['creators'].append(pack['creator'])
    return [{'k': 'legal', 't': groups[p]['license'],
             'f': [field('Applies to', ', '.join(groups[p]['creators'])), field('License file', p, True)],
             'body': legal_body((root / p).read_text(encoding='utf-8'))} for p in order]


def chapters(root):
    registry = json.loads((root / 'assets/licenses/registry.json').read_text())
    return [
        {'id': 'people', 'title': 'PEOPLE & TOOLS', 'blocks': PEOPLE},
        {'id': 'provenance', 'title': 'ASSET PROVENANCE',
         'blocks': parse_markdown((root / 'assets/licenses/ASSETS.md').read_text(encoding='utf-8'), 'ASSET PROVENANCE')},
        {'id': 'audio', 'title': 'AUDIO PROVENANCE',
         'blocks': parse_markdown((root / 'assets/audio/licenses/AUDIO_ASSETS.md').read_text(encoding='utf-8'), 'AUDIO PROVENANCE')},
        {'id': 'licenses', 'title': 'LICENSES', 'blocks': license_blocks(root, registry)},
    ]


def lua_value(v):
    if isinstance(v, dict): return '{' + ','.join(k + '=' + lua_value(x) for k, x in v.items()) + '}'
    if isinstance(v, list): return '{' + ','.join(lua_value(x) for x in v) + '}'
    if isinstance(v, str):
        if any(ord(c) < 32 for c in v): raise ValueError('control character in credits text: %r' % v)
        return json.dumps(v, ensure_ascii=False)
    return str(v)


def to_lua(chs):
    """One block per line so a license edit yields a small, readable diff."""
    out = ['-- Generated from assets/licenses/ASSETS.md, assets/audio/licenses/AUDIO_ASSETS.md and registry license files.',
           '-- Structured by tools/asset_import/credits_parse.py; do not edit.', 'return {']
    for c in chs:
        out.append('{id=%s,title=%s,blocks={' % (json.dumps(c['id']), json.dumps(c['title'])))
        out.extend(lua_value(b) + ',' for b in c['blocks'])
        out.append('}},')
    out.append('}')
    return '\n'.join(out) + '\n'


def build(root):
    return to_lua(chapters(root))


def audit(root, chs=None):
    from credits_audit import audit as run
    return run(root, chs)
