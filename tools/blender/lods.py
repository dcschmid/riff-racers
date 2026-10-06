"""Explicit reduced variants on independent meshes; LOD0 is never modified."""
import bpy
import json
from pathlib import Path
from asset_safety import ROOT, output_path, unchanged_files


def create_lod(master, level, ratio=None):
    if type(level) is not int or level<1: raise ValueError('Only separate reduced LODs can be generated')
    if ratio is not None and not 0 < ratio < 1: raise ValueError('Explicit reduction ratio must be between zero and one')
    scene = bpy.data.scenes.new(master.name+' LOD'+str(level)); mapping = {}
    for obj in master.objects:
        copy = obj.copy()
        if obj.data: copy.data = obj.data.copy()
        scene.collection.objects.link(copy); mapping[obj] = copy
    for obj, copy in mapping.items():
        if obj.parent in mapping: copy.parent = mapping[obj.parent]
        for modifier in copy.modifiers:
            if modifier.type == 'ARMATURE': modifier.object = mapping.get(modifier.object, modifier.object)
        copy['lod_level'] = level
        if copy.type == 'MESH' and ratio is not None and not copy.name.startswith('COL_'):
            copy['reduction_requested'] = True
            modifier = copy.modifiers.new('Explicit LOD reduction', 'DECIMATE'); modifier.ratio = ratio
    for key in master.keys(): scene[key] = master[key]
    scene['lod_level'] = level; scene['lod_master'] = master.name
    scene['quality_status'] = 'LOD candidate: silhouette and deformation review required'
    return scene


def write_variants(master, source, variants, destination):
    """variants = [(level, ratio)], with no implicit ratios or required LODs."""
    destination = output_path(destination)
    if not variants: raise ValueError('Supply explicit LOD variants')
    if len({level for level,_ in variants}) != len(variants): raise ValueError('Duplicate LOD level')
    source=Path(source).resolve()
    category = next((c for c in ('drivers','karts','metal') if c in source.parts), 'environment')
    destination.mkdir(parents=True, exist_ok=True); entries = []
    from anime_polish import export
    lod0=ROOT/f'assets/processed/{category}/{source.stem}.glb'
    if not lod0.exists():
        result=export(master,category,source.stem,root=destination)
        lod0=result['mesh'] if isinstance(result,dict) else result
    with unchanged_files([source,lod0]) as hashes:
        for level, ratio in variants:
            scene = create_lod(master, level, ratio)
            path = destination/(Path(source).stem+'-lod'+str(level)+'.blend')
            if path.resolve() == Path(source).resolve(): raise ValueError('LOD would overwrite master')
            bpy.context.window.scene=scene;bpy.context.view_layer.update()
            bpy.data.libraries.write(str(path), {scene}, fake_user=True)
            # The skinned exporter bakes only on detached weighted copies,
            # retaining the armature and restoring the master's action state.
            result = export(scene, category, Path(path).stem, root=destination)
            glb = result['mesh'] if isinstance(result, dict) else result
            bpy.context.window.scene=master
            entries.append(dict(level=level, path=str(glb.relative_to(ROOT)), category='wheels' if 'wheel' in source.stem else category,
                                require_rig=any(o.type=='ARMATURE' for o in master.objects)))
        manifest = dict(master=str(Path(source).resolve().relative_to(ROOT)),
                        master_sha256=hashes[Path(source)],lod0=str(lod0.relative_to(ROOT)),lod0_sha256=hashes[lod0],
                        required_levels=[v[0] for v in variants], lods=entries)
        (destination/(Path(source).stem+'.lods.json')).write_text(json.dumps(manifest, indent=2)+'\n')
    return manifest


def main():
    import argparse, sys
    parser=argparse.ArgumentParser(); parser.add_argument('source', type=Path)
    parser.add_argument('--level', type=int, required=True); parser.add_argument('--ratio', type=float)
    parser.add_argument('--output', type=Path, required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert bpy.app.background, 'Generate LODs in an isolated process'
    source=(ROOT/args.source).resolve(); bpy.ops.wm.open_mainfile(filepath=str(source))
    write_variants(bpy.context.scene, source, [(args.level,args.ratio)], (ROOT/args.output).resolve())


if __name__=='__main__': main()
