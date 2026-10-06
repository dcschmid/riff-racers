"""Non-destructive authoring and export rules, independent of Blender UI state."""
import hashlib
import sys
from pathlib import Path
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from validation.art_policy import check_modifier


def output_path(path, publish=False):
    path = Path(path).resolve()
    if path.is_relative_to(ROOT/'assets/source'):
        raise ValueError('Downloaded source assets are immutable')
    if not publish and path.is_relative_to(ROOT/'assets'):
        raise ValueError('Candidate output must be outside assets; publication requires --publish')
    return path


def authoring_path(category, name):
    """Historical recipes write candidates unless the caller explicitly publishes."""
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    publish = '--publish' in args
    root = authoring_root(publish)
    path = output_path(root/f'assets/blender/{category}/{name}.blend', publish)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def authoring_root(publish=None):
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    publish = '--publish' in args if publish is None else publish
    return ROOT if publish else ROOT/'build/scratch/art-candidates'


def runtime_path(path, lod=0):
    path=Path(path).resolve()
    if path.suffix!='.glb' or path.is_relative_to(ROOT/'assets/blender') or path.is_relative_to(ROOT/'assets/source'):
        raise ValueError('Runtime export cannot overwrite master assets')
    if lod and not path.stem.endswith('-lod'+str(lod)):
        raise ValueError('Reduced LOD export must have a separate explicit LOD filename')
    return path


@contextmanager
def unchanged_files(paths):
    before = {Path(p):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}
    try:
        yield before
    finally:
        for p, digest in before.items():
            if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                raise RuntimeError('Source/LOD0 modified during export or validation: '+str(p))


def validate_export_objects(objects, skinned=False, posed=False):
    """Never silently convert arbitrary master materials or lose deformation."""
    meshes = [o for o in objects if o.type == 'MESH' and not o.name.startswith('COL_') and not o.hide_render]
    if not meshes: raise ValueError('No visible export mesh')
    for obj in meshes:
        for modifier in obj.modifiers:
            # Even a hidden reducer must be reviewed; renderer/export flags can differ.
            check_modifier(modifier.type, obj.get('lod_level', 0), obj.get('reduction_requested', False))
            if modifier.type == 'ARMATURE' and not (skinned or posed):
                raise ValueError('Rigged source needs skinned export or an explicit static pose')
        if not obj.data.color_attributes.get('Color'):
            raise ValueError('Missing authored Color surface data on '+obj.name)
        if not obj.data.polygons or not obj.data.materials or any(m is None for m in obj.data.materials):
            raise ValueError('Empty mesh or missing material on '+obj.name)
        for mat in obj.data.materials:
            if not mat.name.split('.')[0] == 'Surface':
                raise ValueError('Master material needs an explicit runtime mapping; refusing to discard '+mat.name)
            if mat.use_nodes and any(n.type == 'TEX_IMAGE' for n in mat.node_tree.nodes):
                raise ValueError('Textured master needs a sampler-aware exporter; refusing to bake/strip it')
    return meshes
