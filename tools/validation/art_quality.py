"""Objective, read-only asset gate shared by CI, authoring and Blender review."""
import argparse
import json
from pathlib import Path
try:
    from .art_policy import guidance
    from .glb import GLB
except ImportError:
    from art_policy import guidance
    from glb import GLB

ROOT = Path(__file__).resolve().parents[2]
CODES = (0, .25, .375, .5, .625, .75, 1)
SLOTS = ('Surface', 'SurfaceFace')        # opaque material slots: the shared surface and the morphing face of a driver
GLASS = 'Glass'                           # the one see-through slot: spectacle lenses (game/render/driver_glass.material)


def inspect(path, category='environment', lod=0, require_rig=False, textured=False):
    asset = GLB(path); doc = asset.doc
    import math
    parents={}
    for i,node in enumerate(doc.get('nodes', [])):
        for child in node.get('children', []):
            if not 0 <= child < len(doc['nodes']) or child in parents:
                raise ValueError('Invalid node hierarchy')
            parents[child]=i
        for key in ('matrix','translation','rotation','scale'):
            if key in node and not all(math.isfinite(x) for x in node[key]):
                raise ValueError('Invalid node transform')
            if key in node and len(node[key])!={'matrix':16,'translation':3,'rotation':4,'scale':3}[key]:
                raise ValueError('Invalid node transform dimensions')
        if 'matrix' in node and any(key in node for key in ('translation','rotation','scale')):
            raise ValueError('Node mixes matrix and TRS transforms')
        if any(x==0 for x in node.get('scale', [])):raise ValueError('Singular node transform')
    for i in range(len(doc.get('nodes', []))):
        seen=set();node=i
        while node in parents:
            if node in seen:raise ValueError('Cyclic node hierarchy')
            seen.add(node);node=parents[node]
    # Read all accessors, including skeleton matrices and animation values.
    for i in range(len(doc.get('accessors', []))):
        for _ in asset.values(i): pass
    triangles = asset.triangles(); meshes = doc.get('meshes', [])
    clips = [a.get('name', '') for a in doc.get('animations', [])]
    if not meshes:
        if len(clips) != 1 or not doc.get('nodes'):
            raise ValueError('Empty GLB: animation-only export needs one clip and its hierarchy')
    for mesh in meshes:
        for p in mesh['primitives']:
            attrs = p['attributes']; accessors = doc['accessors']
            if clips and p.get('targets') and 'COLOR_0' not in attrs and 'material' not in p:
                continue                  # a clip's stand-in for the driver's face: it only names the mesh whose morph weights the clip animates
            if not {'POSITION', 'NORMAL', 'COLOR_0'} <= set(attrs):
                raise ValueError('Missing runtime position, normal or surface colors')
            count = accessors[attrs['POSITION']]['count']
            if accessors[attrs['POSITION']]['type']!='VEC3':raise ValueError('Position must be VEC3')
            for name, i in attrs.items():
                if accessors[i]['count'] != count:
                    raise ValueError('Vertex attribute count mismatch: '+name)
            for row in asset.values(attrs['NORMAL']):
                if len(row) != 3 or not .9 <= sum(x*x for x in row) <= 1.1:
                    raise ValueError('Invalid surface normal')
            for row in asset.values(attrs['COLOR_0']):
                if len(row) != 4 or min(abs(row[3]-c) for c in CODES) > .003:
                    raise ValueError('Invalid opaque surface response code')
            if 'indices' in p:
                for row in asset.values(p['indices'], normalized=False):
                    if not 0 <= row[0] < count:
                        raise ValueError('Triangle index outside vertex data')
            if not 0<=p.get('material',-1)<len(doc.get('materials',[])):
                raise ValueError('Missing runtime material')
            mat = doc['materials'][p['material']]
            if mat.get('name') != GLASS and (mat.get('name') not in SLOTS or mat.get('alphaMode', 'OPAQUE') != 'OPAQUE'):
                raise ValueError('Runtime Surface binding must be opaque')
            texture_use=any('Texture' in k for k in mat.get('pbrMetallicRoughness', {})) or any('Texture' in k for k in mat)
            if texture_use:
                if not textured:
                    raise ValueError('Textured material requires explicit Defold sampler bindings')
                if 'TEXCOORD_0' not in attrs or ('normalTexture' in mat and 'TANGENT' not in attrs):
                    raise ValueError('Texture UVs / normal-map tangents missing')
            for section in (mat,mat.get('pbrMetallicRoughness',{})):
                for key,value in section.items():
                    if key.endswith('Texture') and not 0<=value.get('index',-1)<len(doc.get('textures',[])):
                        raise ValueError('Missing material texture')
    for texture in doc.get('textures',[]):
        if not 0<=texture.get('source',-1)<len(doc.get('images',[])):
            raise ValueError('Missing texture image')
    if require_rig and not doc.get('skins'):
        raise ValueError('Animated production driver requires a rig')
    for node in doc.get('nodes', []):
        if 'skin' not in node: continue
        skin = doc['skins'][node['skin']]; joints = skin['joints']
        if not joints or len(set(joints))!=len(joints) or any(not 0 <= j < len(doc['nodes']) for j in joints):
            raise ValueError('Invalid skin hierarchy')
        if 'inverseBindMatrices' in skin and (doc['accessors'][skin['inverseBindMatrices']]['type']!='MAT4'
                or doc['accessors'][skin['inverseBindMatrices']]['count']!=len(joints)):
            raise ValueError('Invalid inverse bind matrices')
        if sum(parents.get(j) not in joints for j in joints)!=1:
            raise ValueError('Defold skin requires one root bone')
        for p in meshes[node['mesh']]['primitives']:
            attrs = p['attributes']
            if not {'JOINTS_0', 'WEIGHTS_0'} <= set(attrs):
                raise ValueError('Skinned mesh missing joints or weights')
            if any(doc['accessors'][attrs[name]]['type']!='VEC4' for name in ('JOINTS_0','WEIGHTS_0')):
                raise ValueError('Invalid skin influence dimensions')
            if 'JOINTS_1' in attrs or 'WEIGHTS_1' in attrs:
                raise ValueError('Current GPU skin binding supports four influences; review weight conversion explicitly')
            for ids, weights in zip(asset.values(attrs['JOINTS_0'], False), asset.values(attrs['WEIGHTS_0'])):
                if abs(sum(weights)-1) > .01 or any(w < 0 for w in weights) or any(w > 0 and j >= len(joints) for j,w in zip(ids,weights)):
                    raise ValueError('Invalid skin weights')
    for animation in doc.get('animations', []):
        if not animation.get('channels'): raise ValueError('Animation has no channels')
        for channel in animation['channels']:
            if not 0 <= channel['target']['node'] < len(doc['nodes']): raise ValueError('Invalid animation target')
        weights = {c['sampler']: len(meshes[doc['nodes'][c['target']['node']]['mesh']]['primitives'][0].get('targets', []))
                   for c in animation['channels'] if c['target']['path'] == 'weights'}
        for index, sampler in enumerate(animation['samplers']):
            times = [row[0] for row in asset.values(sampler['input'])]
            if len(times) < 2 or any(b <= a for a,b in zip(times,times[1:])):
                raise ValueError('Animation requires increasing times and nonzero duration')
            multiplier=(3 if sampler.get('interpolation')=='CUBICSPLINE' else 1)*weights.get(index, 1)
            if doc['accessors'][sampler['output']]['count']!=len(times)*multiplier:
                raise ValueError('Animation key/value count mismatch')
    report = guidance(category, triangles, lod) if meshes else dict(triangles=0, warnings=[])
    vertices=sum(doc['accessors'][p['attributes']['POSITION']]['count'] for m in meshes for p in m['primitives'])
    report.update(path=str(path), bytes=asset.size, vertices=vertices, meshes=len(meshes), nodes=len(doc.get('nodes',[])), materials=len(doc.get('materials', [])),
                  textures=asset.texture_sizes(), bones=max((len(s['joints']) for s in doc.get('skins', [])), default=0), animations=clips)
    return report


def check_lods(manifest, root=ROOT):
    """Registered LODs carry a master checksum; aliases to LOD0 are forbidden."""
    import hashlib
    master = (root/manifest['master']).resolve(); entries = manifest['lods']
    if hashlib.sha256(master.read_bytes()).hexdigest() != manifest['master_sha256']:
        raise ValueError('LOD0 master changed since LOD generation; regenerate reviewed LODs')
    paths = [(root/e['path']).resolve() for e in entries]
    protected={master}
    if manifest.get('lod0'):
        lod0=(root/manifest['lod0']).resolve();protected.add(lod0)
        if hashlib.sha256(lod0.read_bytes()).hexdigest()!=manifest['lod0_sha256']:
            raise ValueError('LOD0 runtime changed since LOD generation')
    if protected.intersection(paths) or len(set(paths)) != len(paths): raise ValueError('LOD overwrites or aliases master')
    if len({e['level'] for e in entries})!=len(entries):raise ValueError('Duplicate LOD level')
    if any(type(e['level']) is not int or e['level']<1 for e in entries):raise ValueError('LOD0 cannot be a reduced variant')
    if {e['level'] for e in entries} != set(manifest['required_levels']): raise ValueError('Required LOD missing')
    return [inspect(p, e['category'], e['level'], require_rig=e.get('require_rig', False)) for p,e in zip(paths,entries)]


def face_targets(doc):
    """{mesh node name: number of morph targets}"""
    return {n.get('name'): len(p['targets']) for n in doc['nodes'] if 'mesh' in n for p in doc['meshes'][n['mesh']]['primitives'] if p.get('targets')}


def check_driver_clips(mesh, clips, required):
    asset=GLB(mesh);doc=asset.doc
    joints={doc['nodes'][i].get('name') for skin in doc.get('skins', []) for i in skin['joints']}
    if not joints:raise ValueError('Driver requires a skin')
    if not set(required)<=set(clips):raise ValueError('Missing required driver clips')
    def hierarchy(d):
        return {d['nodes'][c].get('name'):n.get('name') for n in d['nodes'] for c in n.get('children', [])}
    parent=hierarchy(doc);faces=face_targets(doc)
    for name,path in clips.items():
        report=inspect(path);clip=GLB(path).doc;nodes={n.get('name') for n in clip['nodes']}
        if len(report['animations'])!=1 or not joints<=nodes:raise ValueError('Clip is missing driver bones: '+name)
        if any(faces.get(n)!=count for n,count in face_targets(clip).items()):raise ValueError('Clip animates another face: '+name)
        cp=hierarchy(clip)
        if any(parent.get(n) in joints and cp.get(n)!=parent[n] for n in joints):
            raise ValueError('Clip hierarchy differs from driver: '+name)


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('paths', nargs='*', type=Path)
    parser.add_argument('--output', type=Path, default=ROOT/'build/evidence/art-quality.json')
    args = parser.parse_args(); reports = []; failures = []
    for p in args.paths or sorted((ROOT/'assets/processed').rglob('*.glb')):
        category = 'wheels' if 'wheel' in p.stem else next((c for c in ('drivers','karts') if c in p.parts), 'environment')
        try: reports.append(inspect(p, category))
        except (ValueError, KeyError, IndexError, OSError) as error: failures.append((p, error))
    if failures:
        for p, error in failures: print('ART QUALITY FAIL:', p, '-', error.__class__.__name__ + ':', error)
        raise SystemExit(1)
    for p in (ROOT/'assets/blender').rglob('*.lods.json'):
        check_lods(json.loads(p.read_text()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(reports, indent=2)+'\n')
    print('ART QUALITY PASS:', len(reports), 'exports; metrics and advisory warnings:', args.output)


if __name__ == '__main__': main()
