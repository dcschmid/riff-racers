#!/usr/bin/env python3
"""Read-only inventory of the project's 3D/texture/particle/font assets for the 1.14.1 feature review (D1-D4).

Usage: inventory-assets.py PROJECT_ROOT [BUILD_DIR]

Reports facts only: GLB sizes and glTF extensions in use, embedded image formats, material/skin counts,
texture profile settings, particle material usage, font definitions and (if BUILD_DIR is given) the size of the
compiled resources per type so source size and build output can be compared (D2 asks for these separately).
"""
import collections, json, re, struct, sys
from pathlib import Path


def glb_json(path):
    with path.open('rb') as f:
        header = f.read(12)
        if len(header) < 12 or header[:4] != b'glTF':
            return None
        length, kind = struct.unpack('<II', f.read(8))
        data = json.loads(f.read(length))
    return data


def main():
    root = Path(sys.argv[1]).resolve()
    build = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
    report = {}
    glbs = sorted(p for p in root.rglob('*.glb') if '/build/' not in str(p) and '/.cache/' not in str(p) and '/.git/' not in str(p))
    ext_used, ext_required, mime = collections.Counter(), collections.Counter(), collections.Counter()
    total, skins, anims, meshes, mats, images, compressed_files = 0, 0, 0, 0, 0, 0, []
    by_dir = collections.Counter()
    for p in glbs:
        size = p.stat().st_size
        total += size
        by_dir[str(p.relative_to(root).parts[0:3])] += size
        j = glb_json(p)
        if not j:
            continue
        for e in j.get('extensionsUsed', []):
            ext_used[e] += 1
        for e in j.get('extensionsRequired', []):
            ext_required[e] += 1
        for im in j.get('images', []):
            mime[im.get('mimeType', 'uri:' + str(im.get('uri', ''))[:20])] += 1
        skins += len(j.get('skins', []))
        anims += len(j.get('animations', []))
        meshes += len(j.get('meshes', []))
        mats += len(j.get('materials', []))
        images += len(j.get('images', []))
        if any(e in ('KHR_draco_mesh_compression', 'EXT_meshopt_compression', 'KHR_texture_basisu') for e in j.get('extensionsUsed', [])):
            compressed_files.append(str(p.relative_to(root)))
    report['glb'] = dict(files=len(glbs), total_mib=round(total / 2**20, 1), skins=skins, animations=anims, meshes=meshes,
                         materials=mats, images=images, extensions_used=dict(ext_used), extensions_required=dict(ext_required),
                         image_mime_types=dict(mime), already_compressed_glb=compressed_files,
                         largest=[(str(p.relative_to(root)), round(p.stat().st_size / 2**20, 2)) for p in sorted(glbs, key=lambda q: -q.stat().st_size)[:8]])
    report['texture_profiles'] = {}
    for p in root.rglob('*.texture_profiles'):
        if '/build/' in str(p) or '/.cache/' in str(p):
            continue
        text = p.read_text()
        report['texture_profiles'][str(p.relative_to(root))] = dict(
            formats=sorted(set(re.findall(r'format:\s*(TEXTURE_FORMAT_\w+)', text))),
            compression=sorted(set(re.findall(r'compression_level:\s*(\w+)', text))),
            compression_type=sorted(set(re.findall(r'compression_type:\s*(\w+)', text))),
            mipmaps=sorted(set(re.findall(r'mipmaps:\s*(\w+)', text))), bytes=len(text))
    # particle fx and their materials
    fx_mat = collections.Counter()
    fx_files = [p for p in root.rglob('*.particlefx') if '/build/' not in str(p) and '/.cache/' not in str(p)]
    for p in fx_files:
        for m in re.findall(r'material:\s*"([^"]+)"', p.read_text()):
            fx_mat[m] += 1
    report['particlefx'] = dict(files=len(fx_files), materials=dict(fx_mat))
    # fonts
    fonts = []
    for p in root.rglob('*.font'):
        if '/build/' in str(p) or '/.cache/' in str(p):
            continue
        t = p.read_text()
        fonts.append(dict(file=str(p.relative_to(root)), font=(re.search(r'font:\s*"([^"]+)"', t) or [None, None])[1],
                          size=(re.search(r'\bsize:\s*(\d+)', t) or [None, None])[1],
                          output_format=(re.search(r'output_format:\s*(\w+)', t) or [None, 'TYPE_BITMAP(default)'])[1],
                          material=(re.search(r'material:\s*"([^"]+)"', t) or [None, None])[1],
                          runtime=bool(re.search(r'runtime:\s*true', t))))
    report['fonts'] = fonts
    report['custom_materials'] = sorted(str(p.relative_to(root)) for p in root.rglob('*.material') if '/build/' not in str(p) and '/.cache/' not in str(p))
    report['render_scripts'] = sorted(str(p.relative_to(root)) for p in root.rglob('*.render_script') if '/build/' not in str(p))
    report['native_extensions'] = sorted(str(p.relative_to(root)) for p in root.rglob('ext.manifest') if '/build/' not in str(p) and '/.cache/' not in str(p))
    gp = (root / 'game.project').read_text()
    report['dependencies'] = re.findall(r'^dependencies\d*\s*=\s*(.+)$', gp, re.M)
    if build and build.is_dir():
        sizes = collections.Counter()
        counts = collections.Counter()
        for p in build.rglob('*'):
            if p.is_file():
                key = p.suffix or p.name
                sizes[key] += p.stat().st_size
                counts[key] += 1
        report['build_output'] = {k: dict(files=counts[k], mib=round(v / 2**20, 2)) for k, v in sizes.most_common(14)}
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
