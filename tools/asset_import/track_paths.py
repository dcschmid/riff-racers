"""Single source of truth for per-track file locations.

Every generator, validator and probe resolves a registry track through here. Iron Chorus keeps its
legacy flat layout (game/worlds/metal/track.json, assets/processed/metal/circuit/...); every other
track lives in its own directory next to it (game/worlds/<world>/<id>/...). The track list comes from
the ordered registry game/content/tracks.json, so adding a registry entry is all a new track needs.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class TrackPaths:
    def __init__(self, entry, root=ROOT):
        self.root = root
        self.id = entry['id']
        self.world = entry['world_id']
        self.runtime_module = entry['runtime_module']
        self.dir = Path(*self.runtime_module.split('.')[:-1])          # game/worlds/metal[/<id>]
        self.legacy = self.dir == Path('game/worlds') / self.world     # flat Iron Chorus layout
        self.track_json = self.dir / 'track.json'
        self.life_json = self.dir / 'life.json'
        self.track_lua = self.dir / 'track.lua'
        self.life_lua = self.dir / 'life.lua'
        self.collection = self.dir / 'circuit.collection'
        if self.legacy:
            self.glb_dir = Path('assets/processed/metal/circuit')
            self.race_collection = Path('game/main/main.collection')
            self.report = Path('assets/processed/circuit-report.json')
            self.manifest = Path('assets/processed/build-manifest.json')
        else:
            self.glb_dir = Path('assets/processed') / self.world / self.id
            self.race_collection = Path('game/main') / f'race_{self.id}.collection'
            self.report = self.glb_dir / 'circuit-report.json'
            self.manifest = self.glb_dir / 'build-manifest.json'

    def model(self, cid):
        """Visual chunk .model resource path (relative); cid None means the single legacy model."""
        return self.dir / ('circuit.model' if cid is None else f'circuit_{cid}.model')

    def glb(self, cid):
        return self.glb_dir / f'metal-circuit-{cid}.glb'

    def defold(self, relative):
        return '/' + str(relative)

    def abs(self, relative):
        return self.root / relative

    @property
    def layout_spec(self):
        """tools/asset_import/tracks/<id>.py for generated tracks; None for the legacy circuit."""
        return None if self.legacy else f'tracks.{self.id}'


def registry(root=ROOT):
    return json.loads((root / 'game/content/tracks.json').read_text())


def tracks(root=ROOT, world=None):
    """TrackPaths for every registry track (optionally one world), in registry order."""
    return [TrackPaths(e, root) for e in registry(root) if world is None or e['world_id'] == world]


def for_id(track_id, root=ROOT, world='metal'):
    """Registry track, or (before its registry entry exists) the default location of a new generated track."""
    for t in tracks(root):
        if t.id == track_id:
            return t
    return TrackPaths(dict(id=track_id, world_id=world, runtime_module=f'game.worlds.{world}.{track_id}.track'), root)
