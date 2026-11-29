"""What the Lua scripts spawn at run time, as a Python port of each spawn site.

Every term names the Lua file it mirrors. `SPAWN_SITES` registers how many `factory.create` / `collectionfactory.create`
calls each file holds: `drift()` compares it with the source tree, so a new spawn site that this model does not know
turns into a visible UNBEKANNT instead of a silently low number.
"""
import json
import re
from collections import Counter
from pathlib import Path

EMITTER_BUDGET = (52, 12)       # game/core/environment/fx.lua EMITTER_BUDGET, and the twelve slots start_fx.lua leaves free
SPAWN_SITES = {                 # file -> number of factory.create / collectionfactory.create calls (modelled)
    'game/core/racers/view.lua': 9, 'game/core/environment/life.lua': 3, 'game/core/environment/fx.lua': 3,
    'game/core/racers/start_fx.lua': 1, 'game/core/feedback/effects.lua': 1, 'game/core/racers/pit_service.lua': 3,
    'game/main/cameras.lua': 1,
    # not part of a race world (own worlds or the always-loaded app world), counted by their own scenarios
    'game/main/devcap.lua': 1,          # development only: the depth probe of the particle pass (racing.cap_mote_probe), never in normal play
    'game/core/audio/music_banks.lua': 1, 'game/ui/presentation/select_scene.lua': 2, 'game/ui/presentation/podium_scene.lua': 2,
    'game/ui/presentation/kart_preview.lua': 2, 'game/ui/presentation/driver_preview.lua': 2, 'game/ui/presentation/scene.script': 1,
}
FX_RULES = {'flame-big': ('embers', 'smoke'), 'flame-riot': ('embers', 'smoke'), 'flame-nave': ('embers', 'smoke'),
            'ember-riot': ('embers',), 'smoke-plume': ('smoke',), 'ambient-sparks': ('sparks',)}     # fx.lua RULES


class Term:
    def __init__(self, label, source, counts, certainty='data', times=1):
        self.label, self.source, self.certainty, self.times = label, source, certainty, times
        self.counts = Counter({k: v * times for k, v in counts.items()})

    def row(self):
        return {'term': self.label, 'source': self.source, 'certainty': self.certainty, 'times': self.times, 'counts': dict(self.counts)}


def of(comp, extra=None):
    """Counter of a prototype composition: components by type, plus 'instances' (the object itself) and its bone objects."""
    c = Counter(comp.counts)
    c['instances'] += comp.instances + comp.bones
    c['bones'] += comp.bones
    c['rigs'] += comp.skinned_models
    c.update(extra or {})
    return c


class World:
    """The factories a world offers (id -> prototype composition), read from its static composition."""

    def __init__(self, project, static):
        self.project, self.static = project, static
        self.factory = {f['id']: f['prototype'] for f in static.factories if f['kind'] == 'factory'}

    def spawn(self, ident):
        proto = self.factory.get(ident.lstrip('#'))
        if proto is None:
            raise KeyError('no factory component %r in this world' % ident)
        return of(self.project.go_file(proto))


def racer_ids(kart, driver_factory):
    """Factory ids game/core/racers/view.lua creates for one racer (in the order of that file)."""
    ids = [kart['factory'], driver_factory]
    if kart.get('body_factory'):
        ids.append(kart['body_factory'])
    ids += [kart['front_wheel_factory'] if j < 2 and kart.get('front_wheel_factory') else kart['wheel_factory'] for j in range(len(kart['wheels']))]
    ids += [kart['steering_wheel']['factory']] if kart.get('steering_wheel') else []
    ids += [kart['handbrake_lever']['factory']] if kart.get('handbrake_lever') else []
    pedals = kart.get('pedals')
    if pedals:
        ids += [pedals['factory']] * sum(1 for n in ('brake', 'gas') if pedals.get(n))
        ids += [f['factory'] for f in pedals.get('followers', [])]
    ids += [c['factory'] for c in kart.get('front_calipers', [])]
    return ids


def field(racers, count=12):
    """The race field for `count` starters (game/core/racers/roster.lua: the starter grid for a small field, the race grid above it).
    With count == roster size every driver races once on the paired kart, whoever the human is."""
    source = racers['race_entries'] if count > len(racers['entries']) else racers['entries']
    return [(e['driver'], e['kart']) for e in source][:count]


def racer_terms(world, racers, count=12):
    out = []
    for driver_id, kart_id in field(racers, count):
        driver = racers['driver_assets'][racers['drivers'][driver_id].get('driver_asset') or driver_id]
        total = Counter()
        for ident in racer_ids(racers['karts'][kart_id], driver['factory']):
            total.update(world.spawn(ident))
        out.append(Term('racer %s on %s' % (driver_id, kart_id), 'game/core/racers/view.lua', total))
    return out


def life_terms(world, life, catalog, native_animation=True):
    total, pivots, dust = Counter(), 0, 0
    for entry in life:
        total.update(world.spawn('#' + catalog[entry['asset']]['factory']))
        anim = entry.get('environment_animation') or {}
        if native_animation and anim.get('type') in ('rotate', 'sweep'):
            pivots += 1
        if anim.get('fall'):
            dust += 2
    terms = [Term('life entries (%d)' % len(life), 'game/core/environment/life.lua:33', total)]
    if pivots:
        terms.append(Term('animation pivots', 'game/core/environment/life.lua:44', world.spawn('#animation_pivot_factory'), times=pivots))
    if dust:
        terms.append(Term('falling-block dust emitters', 'game/core/environment/life.lua:51', world.spawn('#fx_dust'), times=dust))
    return terms


def profile_motes(root, track_id):
    """How many extra ember sources the track's atmosphere profile asks for (vfx.json `tracks.<id>.atmosphere.motes.sources`, game/core/environment/depth.lua -> fx.lua `extras`; Sprint 3, AP-14)."""
    data = json.loads((Path(root) / 'game/content/foundation/vfx.json').read_text())
    motes = (data.get('tracks', {}).get(track_id, {}).get('atmosphere') or {}).get('motes') or {}
    return len(motes.get('sources') or [])


def profile_puffs(root, track_id):
    """How many steam / ash puffs the track's atmosphere profile asks for (vfx.json `tracks.<id>.atmosphere.steam` and `.ash`, `hazards`, game/core/environment/steam.lua -> fx.lua `extras` of kind `puff`;
    Sprint 3, AP-15, AP-16): one dust one-shot per hazard that has a stack of the part's landmark beside its node on its own side of the road, so only the hazards that do (the runtime resolver skips the
    others) are counted."""
    import math
    root = Path(root)
    data = json.loads((root / 'game/content/foundation/vfx.json').read_text())
    atmosphere = data.get('tracks', {}).get(track_id, {}).get('atmosphere') or {}
    parts = [atmosphere[name] for name in ('steam', 'ash') if atmosphere.get(name, {}).get('hazards')]
    if not parts:
        return 0
    world_dir = next((root / 'game/worlds').glob('*/%s' % track_id), None)
    if world_dir is None:
        return sum(len(part['hazards']) for part in parts)
    track = json.loads((world_dir / 'track.json').read_text())
    points = track['points']
    count = 0
    for part in parts:
        stacks = [l for l in track.get('landmarks', []) if part.get('landmark', '') in l.get('asset', '')]
        for hazard in track.get('timed_hazards', []):
            if hazard['id'] not in part['hazards'] or hazard.get('kind') != part.get('kind', 'burst'):
                continue
            node = hazard['node']
            p = points[node - 1]
            n = points[node] if node < len(points) else points[0]
            yaw = math.atan2(n['x'] - p['x'], n['z'] - p['z'])
            for l in stacks:
                dx, dz = l['position']['x'] - p['x'], l['position']['z'] - p['z']
                lateral = dx * math.cos(yaw) - dz * math.sin(yaw)
                if (dx * dx + dz * dz) ** .5 <= part.get('within', 16) and lateral * hazard.get('side', 1) > 0:
                    count += 1
                    break
    return count


def fx_terms(world, life, extra_embers=0, extra_puffs=0):
    kinds = Counter()
    kinds.update({'embers': extra_embers} if extra_embers else {})
    kinds.update({'dust': extra_puffs} if extra_puffs else {})
    for entry in life:
        anim = entry.get('environment_animation') or {}
        if entry['asset'] in FX_RULES and entry.get('position') and anim.get('type') != 'timed':
            kinds.update(FX_RULES[entry['asset']])
    return [Term('fx sources: %s' % kind, 'game/core/environment/fx.lua:52', world.spawn('#fx_' + kind), times=n) for kind, n in sorted(kinds.items())]


def misc_terms(world, count, coop=False):
    terms = [Term('start smoke', 'game/core/racers/start_fx.lua:9', world.spawn('#fx_smoke'), times=min(3, count)),
             Term('feedback shard pool', 'game/core/feedback/effects.lua:7', world.spawn('#spark_factory'), times=18)]
    for label, ident, n in (('pit technicians (2 services x 4)', '#pit_technician', 8), ('pit chiefs (2 services)', '#pit_chief', 2)):
        terms.append(Term(label, 'game/core/racers/pit_service.lua:34', world.spawn(ident), 'pit', times=n))
    if coop:
        terms.append(Term('second camera (co-op)', 'game/main/cameras.lua:8', world.spawn('#camera_factory'), 'coop'))
    return terms


def pit_wheels(world, racers, count):
    """Spare wheels of the two services (four each): priced with the most expensive wheel prototype of the field."""
    worst = max((world.spawn(racers['karts'][k]['wheel_factory']) for _, k in field(racers, count)), key=lambda c: c['instances'])
    return Term('pit spare wheels (2 services x 4)', 'game/core/racers/pit_service.lua:35', worst, 'pit', times=8)


def drift(root):
    """Spawn sites in the source tree that SPAWN_SITES does not list, or whose number changed: [(file, registered, found)]."""
    root, problems = Path(root), []
    pattern = re.compile(r'\b(?:collection)?factory\.create\(')
    for path in sorted(list((root / 'game').rglob('*.lua')) + list((root / 'game').rglob('*.script')) + list((root / 'game').rglob('*.gui_script'))):
        found = len(pattern.findall(path.read_text(errors='replace')))
        rel = str(path.relative_to(root))
        if found != SPAWN_SITES.get(rel, 0):
            problems.append((rel, SPAWN_SITES.get(rel, 0), found))
    return problems
