"""Read embedded GLB data without changing it or guessing artistic budgets."""
import json
import math
import struct
from pathlib import Path

COMPONENTS = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2),
              5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
WIDTHS = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class GLB:
    def __init__(self, path):
        self.path = Path(path)
        raw = self.path.read_bytes()
        if len(raw) < 20 or struct.unpack_from('<4sII', raw) != (b'glTF', 2, len(raw)):
            raise ValueError('Invalid GLB header')
        chunks = []; offset = 12
        while offset < len(raw):
            size, kind = struct.unpack_from('<I4s', raw, offset)
            offset += 8
            if size % 4 or offset + size > len(raw):
                raise ValueError('Invalid GLB chunk length')
            chunks.append((kind, raw[offset:offset+size])); offset += size
        if not chunks or chunks[0][0] != b'JSON':
            raise ValueError('GLB must start with JSON')
        self.doc = json.loads(chunks[0][1])
        self.binary = next((data for kind, data in chunks if kind == b'BIN\0'), b'')
        self.size = len(raw)
        buffers = self.doc.get('buffers', [])
        if len(buffers) > 1 or any('uri' in b for b in buffers):
            raise ValueError('Runtime GLB must embed its buffers')
        if buffers and not 0 <= buffers[0]['byteLength'] <= len(self.binary):
            raise ValueError('Invalid embedded buffer size')
        for view in self.doc.get('bufferViews', []):
            start, size = view.get('byteOffset', 0), view['byteLength']
            if view.get('buffer', 0) != 0 or start < 0 or size < 0 or start + size > len(self.binary):
                raise ValueError('Buffer view outside embedded data')

    def sparse_values(self, a):
        """Morph targets (docs/forma-racers.md) store only the vertices they move; every other row is zero. Defold's glTF importer reads them natively."""
        s = a['sparse']; width = WIDTHS[a['type']]
        if 'bufferView' in a: raise ValueError('Sparse accessor with a base buffer is not a morph target')
        if a['componentType'] != 5126 or not 0 < s['count'] <= a['count']: raise ValueError('Invalid sparse accessor')
        def read(part, fmt_width, component):
            fmt, size = COMPONENTS[component]; view = self.doc['bufferViews'][part['bufferView']]
            start, need = view.get('byteOffset', 0) + part.get('byteOffset', 0), s['count'] * size * fmt_width
            if part.get('byteOffset', 0) + need > view['byteLength']: raise ValueError('Accessor outside buffer view')
            flat = struct.unpack_from('<%d%s' % (s['count'] * fmt_width, fmt), self.binary, start)
            return [flat[i:i+fmt_width] for i in range(0, len(flat), fmt_width)]
        at = [row[0] for row in read(s['indices'], 1, s['indices']['componentType'])]
        if any(b <= a_ for a_, b in zip(at, at[1:])) or at[-1] >= a['count']: raise ValueError('Sparse indices must increase inside the accessor')
        rows = dict(zip(at, read(s['values'], width, 5126)))
        if not all(math.isfinite(x) for row in rows.values() for x in row): raise ValueError('Non-finite vertex or animation data')
        zero = (0.0,) * width
        for i in range(a['count']): yield rows.get(i, zero)

    def values(self, index, normalized=True):
        if not isinstance(index,int) or not 0 <= index < len(self.doc.get('accessors', [])):
            raise ValueError('Invalid accessor reference')
        a = self.doc['accessors'][index]
        if 'sparse' in a:
            yield from self.sparse_values(a); return
        if 'bufferView' not in a:         # glTF: an accessor without data is all zeros (a morph target that leaves the normals alone)
            yield from ((0.0,) * WIDTHS[a['type']] for _ in range(a['count'])); return
        if not 0 <= a['bufferView'] < len(self.doc.get('bufferViews', [])):
            raise ValueError('Invalid accessor buffer view')
        view = self.doc['bufferViews'][a['bufferView']]
        fmt, size = COMPONENTS[a['componentType']]; width = WIDTHS[a['type']]
        step = size * width; stride = view.get('byteStride', step)
        offset = a.get('byteOffset', 0); count = a['count']
        if count < 0 or offset < 0 or stride < step or (count and offset+(count-1)*stride+step > view['byteLength']):
            raise ValueError('Accessor outside buffer view')
        start = view.get('byteOffset', 0) + offset
        factor = {5121:255, 5123:65535, 5120:127, 5122:32767}.get(a['componentType'], 1)
        for i in range(count):
            row = struct.unpack_from('<'+fmt*width, self.binary, start+i*stride)
            if not all(math.isfinite(x) for x in row):
                raise ValueError('Non-finite vertex or animation data')
            yield tuple(max(-1, x/factor) for x in row) if normalized and a.get('normalized') else row

    def triangles(self):
        total = 0
        for mesh in self.doc.get('meshes', []):
            for p in mesh['primitives']:
                attrs = p['attributes']; a = self.doc['accessors']
                count = a[p['indices']]['count'] if 'indices' in p else a[attrs['POSITION']]['count']
                if p.get('mode', 4) != 4 or count <= 0 or count % 3:
                    raise ValueError('Runtime mesh must contain non-empty triangles')
                total += count // 3
        return total

    def texture_sizes(self):
        result = []
        for image in self.doc.get('images', []):
            if 'uri' in image or 'bufferView' not in image:
                raise ValueError('Texture must be embedded, with no source dependency')
            v = self.doc['bufferViews'][image['bufferView']]
            data = self.binary[v.get('byteOffset', 0):v.get('byteOffset', 0)+v['byteLength']]
            # Pillow is already used by the project's texture tooling.
            from PIL import Image
            from io import BytesIO
            with Image.open(BytesIO(data)) as im:
                result.append(dict(name=image.get('name', ''), width=im.width, height=im.height, bytes=len(data)))
        return result
