"""Optional content (Sprint 6.5, package 6.5.18, docs/engineering/defold-1.14.2/dlc-packages.md): the game ships in one piece and holds World 01 only; the tools of the
prototype keep the two rules that Bob does not enforce. The prototype itself runs with `python3 tools/dlc_prototype.py WORKDIR` (Bob and the engine, about 30 s)."""
import configparser, json, re, tempfile, unittest
from pathlib import Path
from tools import dlc_prototype
ROOT = Path(__file__).resolve().parents[1]


def message(*fields):
    def varint(n):
        out = bytearray()
        while True:
            out.append(n & 127 | (128 if n > 127 else 0)); n >>= 7
            if not n: return bytes(out)
    return b''.join(varint(k << 3)+varint(v) if isinstance(v, int) else varint(k << 3 | 2)+varint(len(v))+v for k, v in fields)


class TheGameInOnePiece(unittest.TestCase):
    def test_no_package_and_no_excluded_content(self):
        project = configparser.ConfigParser(); project.read(ROOT/'game.project')
        self.assertFalse(project.has_section('archive') or project.has_section('liveupdate'), 'the game is offline and complete; splitting it is a decision of its own')
        proxies = sorted((ROOT/'game').rglob('*.collectionproxy')); self.assertEqual(len(proxies), 7)
        for p in proxies: self.assertIn('exclude: false', p.read_text(), p.name)
        self.assertEqual(list(ROOT.glob('game/**/*.archivemanifest')), [])

    def test_only_world_01_is_in_the_game(self):
        worlds = json.loads((ROOT/'game/content/worlds.json').read_text()); tracks = json.loads((ROOT/'game/content/tracks.json').read_text())
        tracks = tracks['tracks'] if isinstance(tracks, dict) else tracks
        self.assertEqual([w['id'] for w in worlds], ['metal'])                     # World 01; the id stands in every save and never changes
        self.assertEqual([t['id'] for t in tracks], ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run'])
        self.assertEqual({t['world_id'] for t in tracks}, {'metal'})
        self.assertEqual(sorted(p.name for p in (ROOT/'game/worlds').iterdir() if p.is_dir()), ['metal'])


class ThePrototype(unittest.TestCase):
    def test_hash_is_the_one_of_the_engine(self):
        self.assertEqual(dlc_prototype.hash64(b'/base/catalog.json'), 14877900483646780128)     # out of a manifest written by Bob 1.14.2

    def test_a_file_moved_out_of_the_base_is_found(self):
        with tempfile.TemporaryDirectory() as folder:
            project, app = Path(folder)/'project', Path(folder)/'app'; (project/'build/default').mkdir(parents=True); app.mkdir()
            files = ['/main.collectionc', '/race.collectionproxyc', '/race.collectionc', '/kart.texturec']
            graph = {'bootstrap': files[:1], 'custom': ['/notes.txt'], 'outputs': {p: {} for p in [*files, '/notes.txt', '/extra.collectionc']},
                'nodes': [{'path': a, 'children': [b] if b else []} for a, b in zip(files, [*files[1:], None])]}      # the kart is reached through the proxy only
            (project/'build/default/game.graph.json').write_text(json.dumps(graph))
            def base(paths): (app/'game.dmanifest').write_bytes(message((1, message(*((3, message((3, dlc_prototype.hash64(p.encode())))) for p in paths)))))
            base([*files, '/notes.txt']); self.assertEqual(dlc_prototype.missing_from_base(project, app), [])
            base([*files[:3], '/notes.txt']); self.assertEqual(dlc_prototype.missing_from_base(project, app), ['/kart.texturec'])
            base(files); self.assertEqual(dlc_prototype.missing_from_base(project, app), ['/notes.txt'])

    def test_every_package_takes_away_what_the_game_itself_reaches(self):
        text = (ROOT/'tools/dlc_prototype/content.archivemanifest').read_text(); main = re.search(r'main_collection = (\S+)c', (ROOT/'tools/dlc_prototype/game.project').read_text())[1]
        for package in re.split(r'(?m)^packages ', text)[1:]:
            rules = re.findall(r'rules \{(.*)\}', package); self.assertTrue(rules)
            self.assertIn('REMOVE', rules[-1]); self.assertIn('"'+main.replace('.', '[.]')+'"', rules[-1])       # last, so that no later rule adds it again
            for rule in rules: self.assertIn('no_match: ERROR', rule); self.assertNotIn('.*"', rule)              # a whole folder also takes pictures in twice


if __name__ == '__main__': unittest.main()
