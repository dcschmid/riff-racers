"""Cross-check against what Bob really compiled: per-collection component counts and the project settings baked into game.projectc.

Bob writes `component_types` (name hash + count) into every .collectionc; 0xFFFFFFFF means "use the game.project value" (the collection
holds factory prototypes of that type). Only the hashes verified by value correlation across all five race collections are named here.
"""
import re
from pathlib import Path

TYPE_HASH = {0x9dd29dd9065d89cd: 'factory', 0xacebc8caf9e9b21f: 'sound', 0x27797cf5318f29dc: 'light'}
DYNAMIC = 0xFFFFFFFF


def _varint(b, i):
    r = s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 0x7f) << s
        s += 7
        if not c & 0x80:
            return r, i


def _fields(b):
    i, out = 0, []
    while i < len(b):
        key, i = _varint(b, i)
        field, wire = key >> 3, key & 7
        if wire == 0:
            value, i = _varint(b, i)
        elif wire == 2:
            n, i = _varint(b, i)
            value, i = b[i:i + n], i + n
        elif wire == 1:
            value, i = b[i:i + 8], i + 8
        elif wire == 5:
            value, i = b[i:i + 4], i + 4
        else:
            raise ValueError('unsupported wire type %d' % wire)
        out.append((field, value))
    return out


def compiled_collection(build_dir, ref):
    """{'instances': n, 'types': {name|hex: count|'dynamic'}} of build/<dir>/<ref>c, or None when it is not built."""
    path = Path(build_dir) / (ref.lstrip('/') + 'c')
    if not path.is_file():
        return None
    fields = _fields(path.read_bytes())
    types = {}
    for field, value in fields:
        if field == 7:
            d = dict(_fields(value))
            name = TYPE_HASH.get(int.from_bytes(d[1], 'little') if isinstance(d.get(1), bytes) else d.get(1), None)
            if name is None:
                continue
            types[name] = 'dynamic' if d.get(2) == DYNAMIC else d.get(2)
    return {'instances': sum(1 for f, _ in fields if f == 2), 'types': types, 'mtime': path.stat().st_mtime}


def compiled_project(build_dir):
    """Capacity keys as compiled into game.projectc: {'section.key': int}."""
    path = Path(build_dir) / 'game.projectc'
    if not path.is_file():
        return {}
    section, out = None, {}
    for line in path.read_text().splitlines():
        m = re.match(r'\[(.+)\]', line)
        if m:
            section = m.group(1)
        elif section and re.match(r'[a-z_0-9]+ = -?\d+$', line):
            k, v = line.split(' = ')
            out['%s.%s' % (section, k)] = int(v)
    return out


def stale(build_dir, limits):
    """Capacity keys whose game.project value differs from the compiled one: [(key, source value, compiled value)]. A stale build runs old limits."""
    compiled = compiled_project(build_dir)
    out = []
    for key in limits.keys():
        value, source = limits.configured(key)
        if key in compiled and value is not None and compiled[key] != value:
            out.append((key, value, compiled[key]))
    return out


def compare_world(static, compiled):
    """Differences between the resource-graph scan and Bob's output for one collection: [text]. Empty = Bob agrees."""
    problems = []
    if compiled is None:
        return ['not built']
    if compiled['instances'] != static.instances:
        problems.append('instances: scan %d, Bob %d' % (static.instances, compiled['instances']))
    for name, count in compiled['types'].items():
        if count != 'dynamic' and name in ('factory', 'sound') and static.counts.get(name, 0) != count:
            problems.append('%s components: scan %d, Bob %d' % (name, static.counts.get(name, 0), count))
    return problems


SHARED_INPUTS = ('game.project', 'assets/presentation.json', 'game/content/racers.json', 'game/content/tracks.json', 'game/core/racers/view.lua', 'game/core/racers/start_fx.lua',
                 'game/core/racers/pit_service.lua', 'game/core/environment/life.lua', 'game/core/environment/fx.lua', 'game/core/feedback/effects.lua', 'game/main/cameras.lua')


def inputs(root, track=None):
    """The files the capacity of a race world is computed from: shared spawn code and rosters, plus the track's scene and data (every track when None)."""
    from .demand import _track_paths, tracks
    paths = _track_paths(root)
    out = list(SHARED_INPUTS)
    for track_id, _, scene in tracks(root):
        if track in (None, track_id):
            t = paths.for_id(track_id, Path(root))
            out += [scene.lstrip('/'), str(t.life_json), str(t.life_lua), str(t.track_json), str(t.collection)]
    return out


def source_changes(root, build_dir, track=None, limit=5):
    """Inputs of `track` (any track when None) that are newer than the build: (count, [paths]). Engine runs and the Bob cross-check describe the BUILD,
    so a changed input makes them incomparable with a scan of the current tree. The build time is that of game.projectc."""
    root = Path(root)
    marker = root / build_dir / 'game.projectc'
    if not marker.is_file():
        return 0, []
    built = marker.stat().st_mtime
    newer = sorted(((root / rel).stat().st_mtime, rel) for rel in inputs(root, track) if (root / rel).is_file() and (root / rel).stat().st_mtime > built)
    return len(newer), [rel for _, rel in reversed(newer)][:limit]


def fingerprint(root, track=None):
    """SHA-256 over the contents of the inputs: equal before and after a measurement means the tree did not change underneath it."""
    import hashlib
    digest = hashlib.sha256()
    for rel in inputs(root, track):
        path = Path(root) / rel
        digest.update(rel.encode() + (path.read_bytes() if path.is_file() else b'-'))
    return digest.hexdigest()[:16]
