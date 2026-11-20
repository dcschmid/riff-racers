"""Per-track demand: what one race world needs, term by term, and where the numbers come from."""
import json
import sys
from collections import Counter
from pathlib import Path

from . import spawn
from .graph import Project


def _track_paths(root):
    """The project's own track layout resolver (tools/asset_import/track_paths.py): where each track keeps its life.json."""
    sys.path.insert(0, str(Path(root) / 'tools/asset_import'))
    try:
        import track_paths
    finally:
        sys.path.pop(0)
    return track_paths


def tracks(root):
    """Registry tracks in order: [(id, name, scene collection)] from game/content/tracks.json."""
    return [(t['id'], t['name'], t['scene']) for t in json.loads((Path(root) / 'game/content/tracks.json').read_text())]


class TrackDemand:
    def __init__(self, root, track_id, project_file=None, count=12, native_animation=True):
        root = Path(root)
        self.root, self.track_id, self.count = root, track_id, count
        self.project = Project(root)
        entry = next(t for t in json.loads((root / 'game/content/tracks.json').read_text()) if t['id'] == track_id)
        self.name, self.scene = entry['name'], entry['scene']
        self.static = self.project.collection(self.scene)
        self.world = spawn.World(self.project, self.static)
        racers = json.loads((root / 'game/content/racers.json').read_text())
        catalog = json.loads((root / 'assets/presentation.json').read_text())
        life = json.loads((root / _track_paths(root).for_id(track_id, root).life_json).read_text())
        base = Counter(self.static.counts)
        base['instances'] += self.static.instances + self.static.bones
        base['bones'] += self.static.bones
        base['rigs'] += self.static.skinned_models
        self.terms = [spawn.Term('static scene (%s)' % self.scene.rsplit('/', 1)[-1], 'resource graph', base, 'static')]
        self.terms += spawn.racer_terms(self.world, racers, count)
        self.terms += spawn.life_terms(self.world, life, catalog, native_animation)
        self.terms += spawn.fx_terms(self.world, life, spawn.profile_motes(root, track_id), spawn.profile_puffs(root, track_id))
        self.terms += spawn.misc_terms(self.world, count)
        self.terms.append(spawn.pit_wheels(self.world, racers, count))

    def total(self, include=('static', 'data')):
        out = Counter()
        for t in self.terms:
            if t.certainty in include:
                out.update(t.counts)
        return out

    def scenarios(self):
        return {'grid': self.total(('static', 'data')), 'pit': self.total(('static', 'data', 'pit'))}
