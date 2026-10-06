"""Markdown (ASSETS.md / AUDIO_ASSETS.md) -> credits blocks: headings, reflowed paragraphs, bullet lists, pipe-table rows and
`Key: value` runs as entry cards. Pure Python; see credits_parse.py for the block schema. Text that matches no rule always
becomes a paragraph, so nothing is dropped (credits_audit.audit checks that)."""
import re

SECONDARY = {'acquired', 'original name', 'obtained file', 'sha256', 'zip members used', 'runtime outputs',
             'modifications', 'license file'}
HEADING = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')
DATE = re.compile(r'\s*\((\d{4}-\d{2}-\d{2})\)\s*$')
SEPARATOR = re.compile(r'^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$')
KV = re.compile(r'^([A-Z][A-Za-z0-9]*(?: [A-Za-z0-9/]+){0,3}):(?:\s+(\S.*))?$')
PAIR = re.compile(r'^(.+?) — (\S+)$')
SHA = re.compile(r'^SHA256:\s*(\S.*)$')
BULLET = re.compile(r'^\s*[-*+]\s+(\S.*)$')


def normalize(text):
    return '\n'.join(line.rstrip() for line in text.replace('\r\n', '\n').replace('\r', '\n').replace('\t', ' ').replace(' ', ' ').split('\n'))


def inline(text):
    """Strips Markdown decoration, keeps every word. [a](u) keeps its URL as 'a (u)'."""
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1 (\2)', text)
    text = re.sub(r'`([^`]*)`', r'\1', text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'(?<![\w])__([^_]+)__(?![\w])', r'\1', text)
    return ' '.join(text.replace('\\|', '|').split())


def path_heavy(value):
    words = value.split()
    if not words or any(w.startswith(('http://', 'https://')) for w in words): return False
    return sum('/' in w for w in words) * 2 >= len(words)


def field(label, value, secondary=False):
    f = {'l': label, 'v': value}
    if secondary or label.casefold() in SECONDARY or path_heavy(value): f['s'] = 1
    return f


def split_cells(line):
    cells, cur, tick = [], '', False
    for ch in line.strip():
        if ch == '`': tick = not tick
        if ch == '|' and not tick: cells.append(cur); cur = ''
        else: cur += ch
    cells.append(cur)
    if line.strip().startswith('|'): cells = cells[1:]
    if line.strip().endswith('|') and cells: cells = cells[:-1]
    return [inline(c) for c in cells]


def table_cards(header, rows):
    out = []
    for cells in rows:
        if len(cells) != len(header) or not cells[0]:
            out.append({'k': 'para', 't': inline(' '.join(cells))}); continue
        out.append({'k': 'card', 'kick': header[0], 't': cells[0],
                    'f': [field(h, c) for h, c in zip(header[1:], cells[1:]) if c]})
    return out


def kv_card(lines):
    fields, current = [], None
    for line in lines:
        m, b = KV.match(line), BULLET.match(line)
        if m and not m.group(2): current = {'l': m.group(1), 'items': [], 's': 1}; fields.append(current)
        elif m: current = None; fields.append(field(m.group(1), inline(m.group(2))))
        elif b and current is not None: current['items'].append(inline(b.group(1)))
        else: current = None; fields.append({'n': inline(line)})
    return fields


def chunk_blocks(chunk):
    """One blank-line-delimited chunk of Markdown -> blocks (unrecognized text always becomes a paragraph)."""
    lines = [l.strip() for l in chunk]
    if len(lines) >= 2 and PAIR.match(lines[0]) and SHA.match(lines[1]) and len(lines) == 2:
        title, path = PAIR.match(lines[0]).groups()
        return [{'k': 'card', 't': inline(title), 'f': [field('File', path), field('SHA256', inline(SHA.match(lines[1]).group(1)))]}]
    if sum(1 for l in lines if KV.match(l)) >= 2:
        return [{'k': 'card', 'f': kv_card(lines)}]
    if all(BULLET.match(l) for l in lines):
        return [{'k': 'list', 'items': [inline(BULLET.match(l).group(1)) for l in lines]}]
    return [{'k': 'para', 't': inline(' '.join(lines))}]


def parse_markdown(text, chapter_title=''):
    blocks, chunk, lines = [], [], normalize(text).split('\n')
    def flush():
        if chunk: blocks.extend(chunk_blocks(chunk)); chunk.clear()
    i = 0
    while i < len(lines):
        line = lines[i]
        m = HEADING.match(line)
        if not line.strip(): flush()
        elif m:
            flush()
            title, date = inline(m.group(2)), None
            d = DATE.search(title)
            if d: title, date = title[:d.start()], d.group(1)
            if not (len(m.group(1)) == 1 and title.casefold() == chapter_title.casefold()):
                head = {'k': 'head', 'l': min(len(m.group(1)), 3), 't': title}
                if date: head['d'] = date
                blocks.append(head)
        elif line.lstrip().startswith('|') and i + 1 < len(lines) and SEPARATOR.match(lines[i + 1].strip()):
            flush()
            header, rows, i = split_cells(line), [], i + 2
            while i < len(lines) and lines[i].lstrip().startswith('|'): rows.append(split_cells(lines[i])); i += 1
            blocks.extend(table_cards(header, rows)); continue
        else: chunk.append(line)
        i += 1
    flush()
    # A kv card directly under a level-2 heading takes that heading as its title.
    out = []
    for b in blocks:
        if b['k'] == 'card' and 't' not in b and out and out[-1]['k'] == 'head' and out[-1]['l'] == 2 and 'd' not in out[-1]:
            b = {'k': 'card', 't': out.pop()['t'], 'f': b['f']}
        out.append(b)
    return out
