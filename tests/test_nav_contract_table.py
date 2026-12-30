"""Sprint 6 R02-T15: the "graph today" table of docs/nav-contract.md states the node, gate, shortcut and pit numbers of the track files.
It had drifted (Iron Chorus and Razorline Riot rows still showed the numbers from before the Sprint 6 track packages)."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def table_rows():
    text = (ROOT / 'docs/nav-contract.md').read_text()
    rows = {}
    for line in text.split('\n'):
        match = re.match(r'\| `(\w+)` \| (\d+) / (\d+) \| (.+?) \| (.+?) \| (.+?) \| `(\w+)` (\d+)→(\d+), (\d+) \|$', line)
        if match: rows[match.group(1)] = match.groups()[1:]
    return rows


class NavContractTable(unittest.TestCase):
    def test_every_track_has_a_row_and_it_is_the_data(self):
        rows = table_rows()
        tracks = {}
        for path in sorted((ROOT / 'game/worlds/metal').glob('**/track.json')):
            track = json.loads(path.read_text())
            tracks[track['id']] = track
        self.assertEqual(sorted(rows), sorted(tracks))
        for track_id, track in tracks.items():
            nodes, gates, shortcuts, _jumps, _route_jumps, pit, entry, exit_, bays = rows[track_id]
            with self.subTest(track=track_id):
                self.assertEqual((int(nodes), int(gates)), (len(track['points']), len(track['checkpoints'])))
                self.assertEqual(sorted(re.findall(r'`(\w+)` (\d+)→(\d+) \((\d+)\)', shortcuts)),
                                 sorted((s['id'], str(s['node']), str(s['exit_node']), str(s['entry_gate'])) for s in track['shortcuts']))
                lane = track['pitlane']
                self.assertEqual((pit, int(entry), int(exit_), int(bays)), (lane['id'], lane['entry_node'], lane['exit_node'], len(lane['bays'])))

    def test_every_package_name_points_at_an_object_of_the_track(self):
        """Sprint 6 F01: the table "package name -> id" names two shortcuts, two jumps and four hazards per track, and each id exists in that kind of data."""
        rows = [[c.strip() for c in line.strip('|').split('|')] for line in (ROOT / 'docs/nav-contract.md').read_text().split('\n') if re.match(r'\| [A-Z][\w ]+ `\w+` \| ', line)]
        ids = [re.findall(r'`(\w+)`', cell) for row in rows for cell in row]
        tracks = {t['id']: t for t in (json.loads(p.read_text()) for p in (ROOT / 'game/worlds/metal').glob('**/track.json'))}
        self.assertEqual(sorted(re.findall(r'`(\w+)`', row[0])[0] for row in rows), sorted(tracks))
        self.assertEqual(len(ids), 5 * 9)
        for row in rows:
            name, *cells = (re.findall(r'`(\w+)`', cell) for cell in row)
            track = tracks[name[0]]
            known = [{x['id'] for x in track[key]} for key in ('shortcuts', 'ramps', 'timed_hazards')]
            for slot, cell in zip(('S1', 'S2', 'J1', 'J2', 'H1', 'H2', 'H3', 'H4'), cells):
                with self.subTest(track=name[0], slot=slot):
                    self.assertTrue(cell)
                    self.assertLessEqual(set(cell), known['SJH'.index(slot[0])])


if __name__ == '__main__':
    unittest.main()
