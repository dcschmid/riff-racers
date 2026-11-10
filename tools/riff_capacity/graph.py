"""Resource graph of the Defold project: which components and game objects does a collection really hold?

The walk follows what Bob flattens at build time: `instances` (file prototype), `embedded_instances` (the go text is
inline), `collection_instances` (nested collections, recursive). It records factories and collection factories with
their prototype compositions, because those spawn objects at run time (see spawn.py for how many).
Counting is by component type taken from the file extension (or the `type` of an embedded component), never from file names.
"""
import json
import struct
from collections import Counter
from pathlib import Path

from . import textproto as tp

EXT_TYPE = {'model': 'model', 'mesh': 'mesh', 'sprite': 'sprite', 'label': 'label', 'factory': 'factory',
            'collectionfactory': 'collectionfactory', 'collectionproxy': 'collection_proxy', 'collisionobject': 'collisionobject',
            'gui': 'gui', 'particlefx': 'particlefx', 'sound': 'sound', 'script': 'script', 'camera': 'camera',
            'light': 'light', 'tilemap': 'tilemap', 'spinemodel': 'spinemodel', 'rivemodel': 'rivemodel'}
EMBEDDED_TYPE = {'collectionproxy': 'collection_proxy'}
LIGHT_TYPES = ('ambient_light', 'directional_light', 'point_light', 'spot_light')
# Defold 1.14.0 compiles a .model that does not mention create_go_bones with create_go_bones = 1 (verified in build/default/**.modelc), so
# every skinned model instance owns one game object per bone unless the .model says `create_go_bones: false`.
CREATE_GO_BONES_DEFAULT = True


def glb_joints(path):
    """Joints of the first skin of a GLB (the rig Bob imports as skeleton); 0 when the file has no skin."""
    data = Path(path).read_bytes()
    length = struct.unpack('<I', data[12:16])[0]
    skins = json.loads(data[20:20 + length]).get('skins', [])
    return len(skins[0]['joints']) if skins else 0


class Composition:
    """Components (by type), game-object instances and the spawning components of one resource tree."""

    def __init__(self):
        self.counts = Counter()
        self.instances = 0
        self.factories = []              # dicts: kind, id, prototype (project path), owner collection path
        self.proxies = []                # collection paths loaded through collectionproxy components
        self.refs = {}                   # component type -> set of resource files referenced by file components
        self.skinned_models = 0          # model components whose .model names a skeleton (rig instances)
        self.bones = 0                   # extra game objects: one per bone of every skinned model with create_go_bones

    def add(self, other, times=1):
        for key, n in other.counts.items():
            self.counts[key] += n * times
        self.instances += other.instances * times
        self.skinned_models += other.skinned_models * times
        self.bones += other.bones * times
        self.factories += other.factories
        self.proxies += other.proxies
        for kind, refs in other.refs.items():
            self.refs.setdefault(kind, set()).update(refs)


class Project:
    def __init__(self, root):
        self.root = Path(root)
        self._text = {}
        self._parsed = {}

    def path(self, ref):
        return self.root / ref.lstrip('/')

    def exists(self, ref):
        return self.path(ref).is_file()

    def parsed(self, ref):
        if ref not in self._parsed:
            self._parsed[ref] = tp.parse(self.path(ref).read_text())
        return self._parsed[ref]

    def skinned(self, model_ref):
        return bool(tp.one(self.parsed(model_ref), 'skeleton')) if self.exists(model_ref) else False

    def model_bones(self, model_ref):
        """Bone game objects one instance of this model creates (0 without skeleton or with create_go_bones: false)."""
        if not self.skinned(model_ref):
            return 0
        if not tp.one(self.parsed(model_ref), 'create_go_bones', CREATE_GO_BONES_DEFAULT):
            return 0
        skeleton = tp.one(self.parsed(model_ref), 'skeleton')
        return glb_joints(self.path(skeleton)) if self.exists(skeleton) else 0

    # -- components ---------------------------------------------------------------------------------------------------
    def go_composition(self, go, owner):
        """Components of a game object message (a .go file or an embedded instance's data)."""
        comp = Composition()
        comp.instances = 1
        for c in go.get('components', []):
            ref = tp.one(c, 'component', '')
            kind = EXT_TYPE.get(ref.rsplit('.', 1)[-1], ref.rsplit('.', 1)[-1])
            self._record(comp, kind, tp.one(c, 'id', ''), ref, owner)
        for c in go.get('embedded_components', []):
            kind = EMBEDDED_TYPE.get(tp.one(c, 'type', ''), tp.one(c, 'type', ''))
            data = tp.parse(tp.one(c, 'data', '')) if tp.one(c, 'data') else {}
            ref = tp.one(data, 'prototype') or tp.one(data, 'collection') or ''
            self._record(comp, kind, tp.one(c, 'id', ''), ref, owner)
        return comp

    def _record(self, comp, kind, ident, ref, owner):
        comp.counts[kind] += 1
        if ref and '.' in ref.rsplit('/', 1)[-1]:
            comp.refs.setdefault(kind, set()).add(ref)
        if kind == 'model' and self.skinned(ref):
            comp.skinned_models += 1
            comp.bones += self.model_bones(ref)
        if kind in LIGHT_TYPES:
            comp.counts['light'] += 1
        if kind in ('factory', 'collectionfactory'):
            proto = ref
            if ref.endswith('.factory') or ref.endswith('.collectionfactory'):
                proto = tp.one(self.parsed(ref), 'prototype', '')
            comp.factories.append({'kind': kind, 'id': ident, 'prototype': proto, 'owner': owner})
        if kind == 'collection_proxy':
            target = ref
            if ref.endswith('.collectionproxy'):
                target = tp.one(self.parsed(ref), 'collection', '')
            comp.proxies.append(target)

    def go_file(self, ref):
        return self.go_composition(self.parsed(ref), ref)

    # -- collections --------------------------------------------------------------------------------------------------
    def collection(self, ref, _seen=()):
        if ref in _seen:
            raise ValueError('collection cycle: ' + ref)
        data = self.parsed(ref)
        comp = Composition()
        for inst in data.get('instances', []):
            comp.add(self.go_file(tp.one(inst, 'prototype', '')))
        for inst in data.get('embedded_instances', []):
            comp.add(self.go_composition(tp.parse(tp.one(inst, 'data', '')), ref))
        for inst in data.get('collection_instances', []):
            comp.add(self.collection(tp.one(inst, 'collection', ''), _seen + (ref,)))
        return comp

    def factory_prototype(self, factory_ref):
        """Composition of what one `factory.create` on this factory component's resource produces."""
        proto = tp.one(self.parsed(factory_ref), 'prototype', '') if factory_ref.endswith('.factory') else factory_ref
        return self.go_file(proto) if proto.endswith('.go') else self.collection(proto)

    def collection_factory_prototype(self, ref):
        proto = tp.one(self.parsed(ref), 'prototype', '') if ref.endswith('.collectionfactory') else ref
        return self.collection(proto)

    def sound_files(self, comp):
        """Distinct sound data files (wav/ogg) behind the .sound components of a composition."""
        files = {tp.one(self.parsed(ref), 'sound', '') for ref in comp.refs.get('sound', ()) if self.exists(ref)}
        return {f for f in files if f}
