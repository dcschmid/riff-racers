#!/usr/bin/env python3
"""Print what a runtime GLB really contains: node / mesh / material names, triangle and vertex counts, bounds and the distinct COLOR_0 values.

  python3 tools/render_audit/glb_info.py assets/processed/metal/guitar-monolith.glb [more.glb ...]

Use it after every export from the live Blender session: the contract is one `Surface` material, POSITION + NORMAL + COLOR_0 only, colours equal to the
authored values (alpha = surface code), the origin on the ground centre and no foreign objects (an export of a session that holds other scenes writes
all of their selected objects unless `use_active_scene=True`).
"""
import json
import struct
import sys


def read(path):
    data = open(path, 'rb').read()
    length = struct.unpack('<I', data[12:16])[0]
    return json.loads(data[20:20 + length]), data, 20 + length + 8


def colours(doc, data, base, accessor):
    view = doc['bufferViews'][doc['accessors'][accessor]['bufferView']]
    spec = doc['accessors'][accessor]
    offset, count = base + view.get('byteOffset', 0), spec['count']
    if spec['componentType'] == 5126:
        values = struct.unpack('<%df' % (count * 4), data[offset:offset + count * 16])
    elif spec['componentType'] == 5123:
        values = [v / 65535 for v in struct.unpack('<%dH' % (count * 4), data[offset:offset + count * 8])]
    else:
        values = [v / 255 for v in data[offset:offset + count * 4]]
    seen = {}
    for i in range(count):
        key = tuple(round(values[i * 4 + k], 2) for k in range(4))
        seen[key] = seen.get(key, 0) + 1
    return sorted(seen.items(), key=lambda item: -item[1])


def main(paths):
    for path in paths:
        doc, data, base = read(path)
        print(path.split('/')[-1], len(data), 'bytes')
        print('  nodes', [n.get('name') for n in doc['nodes']], 'meshes', len(doc['meshes']), 'materials', [m['name'] for m in doc['materials']])
        for mesh in doc['meshes']:
            for prim in mesh['primitives']:
                attrs = prim['attributes']
                pos = doc['accessors'][attrs['POSITION']]
                print('  prim', mesh['name'], 'tris', doc['accessors'][prim['indices']]['count'] // 3, 'verts', pos['count'],
                      'min', [round(v, 2) for v in pos['min']], 'max', [round(v, 2) for v in pos['max']], 'attrs', list(attrs))
                table = colours(doc, data, base, attrs['COLOR_0'])
                print('   COLOR_0', len(table), 'distinct, most frequent:', table[:12])


if __name__ == '__main__':
    main(sys.argv[1:])
