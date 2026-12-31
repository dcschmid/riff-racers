"""What a build left in its output folder: loose compiled files and `game.graph.json` (Defold 1.14.2), or an archive.

Up to Defold 1.14.1 `bob --archive build` packed everything into `game.arcd`. Since 1.14.2 `build` writes loose files only and
`bundle` alone makes archives. Two things follow from that:
  * the engine prefers an archive to the loose files beside it, so an archive of an earlier build hides (and, across engine
    versions, breaks) the new one: `drop_archive` runs before every build;
  * a tool that wants to know WHICH build it measured asks `sha256` here, instead of hashing `game.arcd`.
"""
import hashlib
import json
import shutil
from pathlib import Path

ARCHIVE = ('game.dmanifest', 'game.arci', 'game.arcd', 'game.public.der')


def drop_archive(root, output):
    """Removes the archive of an earlier build from one build output folder; the loose files stay. Returns the names removed."""
    root, output = Path(root).resolve(), Path(output).resolve()
    if not output.is_relative_to(root / 'build') or output == root / 'build':
        raise ValueError('an archive is only removed from a specific build output')
    stale = [output / name for name in ARCHIVE if (output / name).is_file() and not (output / name).is_symlink()]
    for path in stale: path.unlink()
    return [path.name for path in stale]


def _graph(output):
    return json.loads((Path(output) / 'game.graph.json').read_text())


def nodes(output):
    """path -> node of the resource graph (1.14.2: an object with a list of nodes; before: the list itself)."""
    graph = _graph(output)
    return {n['path']: n for n in (graph['nodes'] if isinstance(graph, dict) else graph)}


def files(output):
    """path -> {hash (SHA-256), size, flags} of every compiled file; None for a graph of 1.14.1 or older, which does not have it."""
    graph = _graph(output)
    return graph['outputs'] if isinstance(graph, dict) else None


def _fields(data):
    i = 0
    def varint():
        nonlocal i
        value = shift = 0
        while True:
            byte = data[i]; i += 1
            value |= (byte & 0x7f) << shift; shift += 7
            if not byte & 0x80: return value
    while i < len(data):
        key = varint()
        if key & 7 == 0: value = varint()
        else:
            length = varint() if key & 7 == 2 else 8 if key & 7 == 1 else 4
            value = data[i:i + length]; i += length
        yield key >> 3, value


def resources(output):
    """path -> (bytes, bytes as stored) of every resource the engine can load: from the manifest of the archive when there is one, otherwise the loose files (stored as they are)."""
    manifest = Path(output) / 'game.dmanifest'
    if not manifest.is_file():
        return {path: (f['size'], f['size']) for path, f in files(output).items() if path != '/game.projectc'}
    found = {}
    for number, entry in _fields(dict(_fields(manifest.read_bytes()))[1]):
        if number == 3:
            value = dict(_fields(entry))              # 2 = path, 4 = size, 5 = compressed size (missing, 0 or 0xffffffff: not compressed)
            size, stored = value.get(4, 0), value.get(5, 0)
            found[value[2].decode()] = (size, size if stored in (0, 0xffffffff) else stored)
    return found


def sha256(output):
    """The identity of a build: the hash of its archive when it has one, otherwise a hash over the path and hash of every compiled file."""
    archive = Path(output) / 'game.arcd'
    digest = hashlib.sha256()
    if archive.is_file():
        with archive.open('rb') as stream:
            for block in iter(lambda: stream.read(1 << 20), b''): digest.update(block)
        return digest.hexdigest()
    compiled = files(output)
    if compiled is None: raise ValueError('no archive and no list of compiled files in ' + str(output))
    for path in sorted(compiled): digest.update((path + ' ' + compiled[path]['hash'] + '\n').encode())
    return digest.hexdigest()


def size(output):
    """Bytes of the archive when there is one, otherwise of the compiled files (uncompressed)."""
    archive = Path(output) / 'game.arcd'
    return archive.stat().st_size if archive.is_file() else sum(f['size'] for f in files(output).values())


def copy(output, target):
    """Everything the engine needs to run this build from another folder: the archive when there is one, otherwise the compiled files."""
    output, target = Path(output), Path(target)
    names = [name for name in ARCHIVE if (output / name).is_file()]
    if not names: names = [path.lstrip('/') for path in files(output)]
    for name in {*names, 'game.projectc', 'game.graph.json'}:
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(output / name, target / name)


def modified(output):
    """Time stamp (seconds) of the build."""
    archive = Path(output) / 'game.arcd'
    return (archive if archive.is_file() else Path(output) / 'game.graph.json').stat().st_mtime
