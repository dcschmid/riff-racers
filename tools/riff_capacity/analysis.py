"""Assemble the full capacity picture of the project: every world, the global limits, the Bob cross-check."""
import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import defold_output  # noqa: E402

from . import build, check, spawn
from .demand import TrackDemand, tracks
from .graph import Project
from .project import GameProject, Limits

APP = '/game/app/app.collection'
SHOW = '/game/ui/presentation/show.collection'
BANKS_LIVE = 2                    # music_banks.lua loads one bank at a time and releases the others: current + incoming (assumption, see docs)


def _git(root, *args):
    try:
        return subprocess.run(['git', *args], cwd=root, capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ''


def app_world(P, root):
    static = P.collection(APP)
    counts = Counter(static.counts)
    counts['instances'] = static.instances
    banks = sorted((P.collection_factory_prototype(f['prototype']) for f in static.factories if f['kind'] == 'collectionfactory'),
                   key=lambda c: c.counts['sound'], reverse=True)[:BANKS_LIVE]
    for bank in banks:
        counts.update(bank.counts)
        counts['instances'] += bank.instances
    sounds = set(P.sound_files(static))
    for bank in banks:
        sounds |= P.sound_files(bank)
    return static, counts, sounds


def presentation_world(P):
    """Upper bound: every factory of the presentation world spawns once (podium, select and kart preview never exceed that per prototype)."""
    static = P.collection(SHOW)
    world = spawn.World(P, static)
    counts = Counter(static.counts)
    counts['instances'] = static.instances
    for ident in world.factory:
        counts.update(world.spawn(ident))
    return static, counts


def analyse(root, count=12, native_animation=True, build_dir='build/default', project_text=None):
    """project_text evaluates the same tree against another game.project (tests, or `git show <rev>:game.project` to replay history)."""
    root = Path(root)
    gp = GameProject(root / 'game.project', project_text)
    limits = Limits(gp)
    P = Project(root)
    rows, worlds, notes = [], {}, []
    for track_id, name, scene in tracks(root):
        d = TrackDemand(root, track_id, count=count, native_animation=native_animation)
        scenarios = d.scenarios()
        worlds[track_id] = {'name': name, 'scene': scene, 'scenarios': {k: dict(v) for k, v in scenarios.items()}, 'terms': [t.row() for t in d.terms]}
        worlds[track_id]['sound_files'] = len(P.sound_files(d.static))
        rows += check.rows_for_world(track_id, name, limits, scenarios)
    app_static, app_counts, app_sounds = app_world(P, root)
    rows += check.rows_for_world('app', 'App (persistent shell)', limits, {'banks': app_counts})
    show_static, show_counts = presentation_world(P)
    rows += check.rows_for_world('presentation', 'Podium / select scene', limits, {'upper bound': show_counts}, certainty='upper-bound')
    worlds['app'] = {'name': 'App (persistent shell)', 'scene': APP, 'scenarios': {'banks': dict(app_counts)}, 'terms': []}
    worlds['presentation'] = {'name': 'Podium / select scene', 'scene': SHOW, 'scenarios': {'upper bound': dict(show_counts)}, 'terms': []}
    rows += global_rows(root, P, limits, worlds, app_sounds)
    head = _git(root, 'show', 'HEAD:game.project')
    committed = {k: v for k, v in ((k, GameProject(root / 'game.project', head).explicit(k)) for k in limits.keys()) if v is not None} if head else {}
    bdir = root / build_dir
    bob_diff = []
    for track_id, name, scene in tracks(root):
        bob_diff += ['%s: %s' % (name, p) for p in build.compare_world(P.collection(scene), build.compiled_collection(bdir, scene)) if p != 'not built']
    return {'tool': 'riff-capacity', 'defold': limits.version, 'generated': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'racers': count,
            'git': {'head': _git(root, 'rev-parse', '--short', 'HEAD'), 'game_project_dirty': bool(_git(root, 'status', '--porcelain', 'game.project'))},
            'config': {k: dict(zip(('value', 'source'), limits.configured(k))) for k in limits.keys()},
            'worlds': worlds, 'rows': rows, 'drift': spawn.drift(root), 'limits': limits, 'notes': notes,
            'committed': committed, 'stale': build.stale(bdir, limits), 'source_changes': build.source_changes(root, build_dir), 'bob_diff': bob_diff, 'build_dir': build_dir}


def global_rows(root, P, limits, worlds, app_sounds):
    out = []

    def add(key, label, required, certainty, unit=None):
        configured, source = limits.configured(key)
        out.append({'world': 'global', 'label': label, 'scenario': '-', 'key': key, 'unit': unit or limits.table[key]['unit'], 'required': required,
                    'configured': configured, 'source': source, 'policy': limits.table[key]['policy'], 'certainty': certainty,
                    'percent': round(100.0 * required / configured, 1) if required is not None and configured else None,
                    'status': check.status(required, configured, certainty), 'suggested': check.suggest(required, limits.table[key]['policy'])})
    add('particle_fx.max_emitter_count', 'emitter budget (fx.lua 52 + start_fx.lua 12)', sum(spawn.EMITTER_BUDGET), 'budget')
    add('physics.world_count', 'app world + one race world (loader.lua: exactly one proxy loaded)', 2, 'modelled')
    sound_data = max(len(app_sounds | race_sounds(P, t[2])) for t in tracks(root))
    add('sound.max_sound_data', 'distinct sound files: app + two largest music banks + largest race world (scene and factory prototypes)', sound_data, 'modelled')
    rigs = max(w['scenarios'].get('pit', {}).get('rigs', 0) for w in worlds.values())
    add('rig.max_instance_count', 'skinned model instances (drivers + pit crews)', rigs, 'modelled')
    add('sound.max_sound_instances', 'concurrent voices (runtime only)', None, 'unknown')
    add('particle_fx.max_particle_count', 'living particles (runtime only)', None, 'unknown')
    add('resource.max_resources', 'resources of the last build (upper bound of what can be loaded)', built_resources(Path(root) / 'build/default'), 'upper-bound')
    return out


def race_sounds(P, scene):
    static = P.collection(scene)
    files = set(P.sound_files(static))
    for f in static.factories:
        if f['kind'] == 'factory':
            files |= P.sound_files(P.go_file(f['prototype']))
    return files


def built_resources(output):
    if not any((output / name).is_file() for name in ('game.dmanifest', 'game.graph.json')):
        return None
    return len(defold_output.resources(output))
