"""What a build leaves behind (tools/defold_output.py): loose files since Defold 1.14.2, and no archive of an earlier build beside them."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import defold_build
import defold_output


def message(*fields):
    """A protobuf message out of (number, int or bytes) pairs."""
    def varint(value):
        out = b''
        while value > 0x7f: out += bytes([value & 0x7f | 0x80]); value >>= 7
        return out + bytes([value])
    return b''.join(varint(n << 3) + varint(v) if isinstance(v, int) else varint(n << 3 | 2) + varint(len(v)) + v for n, v in fields)


class Output(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.out = self.root / 'build/default'
        (self.out / 'game').mkdir(parents=True)

    def loose(self, body=b'compiled'):
        (self.out / 'game/a.luac').write_bytes(body)
        (self.out / 'game.projectc').write_bytes(b'project')
        entry = lambda data: {'hash': hashlib.sha256(data).hexdigest(), 'size': len(data), 'flags': []}  # noqa: E731
        (self.out / 'game.graph.json').write_text(json.dumps({'version': 2, 'nodes': [{'path': '/game/a.luac', 'hexDigest': None, 'children': []}],
                                                              'outputs': {'/game/a.luac': entry(body), '/game.projectc': entry(b'project')}}))

    def archive(self):
        for name in defold_output.ARCHIVE: (self.out / name).write_bytes(b'old')

    def test_a_stale_archive_goes_and_the_loose_files_stay(self):
        self.loose(); self.archive()
        self.assertEqual(set(defold_output.drop_archive(self.root, self.out)), set(defold_output.ARCHIVE))
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ['game', 'game.graph.json', 'game.projectc'])
        self.assertEqual(defold_output.drop_archive(self.root, self.out), [])

    def test_only_a_build_output_is_ever_cleaned(self):
        for path in (self.root, self.root / 'build', self.root / 'dist/dev/1.0'):
            with self.assertRaises(ValueError): defold_output.drop_archive(self.root, path)

    def test_the_identity_of_a_loose_build_follows_its_files(self):
        self.loose(); first = defold_output.sha256(self.out)
        self.loose(); self.assertEqual(defold_output.sha256(self.out), first)
        self.loose(b'changed!'); self.assertNotEqual(defold_output.sha256(self.out), first)
        self.assertEqual(defold_output.size(self.out), len(b'changed!') + len(b'project'))
        self.assertEqual(defold_output.resources(self.out), {'/game/a.luac': (8, 8)})

    def test_an_archive_is_read_as_before(self):
        self.archive()
        entries = [message((1, b'digest'), (2, path), (4, size), (5, stored)) for path, size, stored in ((b'/a.goc', 900, 200), (b'/b.oggc', 50, 0xffffffff), (b'/c.oggc', 70, 0))]
        (self.out / 'game.dmanifest').write_bytes(message((1, message(*((3, e) for e in entries))), (2, b'signature')))
        self.assertEqual(defold_output.resources(self.out), {'/a.goc': (900, 200), '/b.oggc': (50, 50), '/c.oggc': (70, 70)})
        self.assertEqual(defold_output.sha256(self.out), hashlib.sha256(b'old').hexdigest())
        (self.out / 'game.graph.json').write_text(json.dumps([{'path': '/a.goc', 'hexDigest': 'x', 'children': []}]))      # the graph of 1.14.1: a list
        self.assertEqual(list(defold_output.nodes(self.out)), ['/a.goc'])
        self.assertIsNone(defold_output.files(self.out))

    def test_a_copy_holds_what_the_engine_loads(self):
        self.loose(); (self.out / 'digest_cache').write_bytes(b'bob only')
        defold_output.copy(self.out, self.root / 'snapshot')
        self.assertEqual(sorted(p.relative_to(self.root / 'snapshot').as_posix() for p in (self.root / 'snapshot').rglob('*') if p.is_file()),
                         ['game.graph.json', 'game.projectc', 'game/a.luac'])
        self.assertEqual(defold_output.sha256(self.root / 'snapshot'), defold_output.sha256(self.out))


class Build(unittest.TestCase):
    def test_every_bob_run_starts_without_an_old_archive_and_without_the_dead_option(self):
        for commands in ((), ('--bundle-output', '/tmp/x', 'resolve', 'build', 'bundle')):
            order = []
            with patch('defold_build.setup'), patch('release.versioning.settings'), patch('defold_build.engine'), \
                    patch('defold_output.drop_archive', side_effect=lambda *a: order.append('drop') or []) as drop, \
                    patch('defold_build.subprocess.run', side_effect=lambda *a, **k: order.append('bob')) as run:
                defold_build.build(Path('/tmp/cache'), commands=commands)
            self.assertEqual(order, ['drop', 'bob'])
            self.assertEqual(drop.call_args.args, (ROOT, ROOT / 'build/default'))
            self.assertNotIn('--archive', run.call_args.args[0])      # Defold 1.14.2 ignores it: `bundle` alone packs an archive


if __name__ == '__main__':
    unittest.main()
