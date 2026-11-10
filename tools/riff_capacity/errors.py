"""Map Defold 1.14.0 engine / Bob messages to the project limit that caused them.

The message texts are the ones found in the pinned engine binary (`strings dmengine`), so the table is a fact about
1.14.0, not a guess. `classify` never invents a limit: a line that mentions capacity but matches nothing is returned as
`unmapped`, and Lua errors that follow a failed spawn are reported as follow-ons of the real cause.
"""
import re

# (regex, limit key | None, note). The first pattern that matches wins; generic "%s ... Increase the 'key'" is read from the text.
_QUOTED_KEY = re.compile(r"(?:Increase the|Tweak|Change|Increase)\s+(?:the\s+)?(?:project setting\s+)?['\"`]([a-z_0-9]+\.[a-z_0-9]+)['\"`]")
_RULES = [
    (r'game object instance could not be created since the buffer is full|Gameobject buffer is full|Could not create script component, out of resources',
     'collection.max_instances', 'game objects per collection (one world per loaded collection)'),
    (r'Physics world buffer full', 'physics.world_count', 'concurrent physics worlds'),
    (r'Trigger overlap capacity', 'physics.trigger_overlap_capacity', 'trigger overlaps'),
    (r'Max number of emitters reached', 'particle_fx.max_emitter_count', 'concurrent particle emitters'),
    (r'Maximum number of particles \(\d+\) exceeded', 'particle_fx.max_particle_count', 'living particles (GPU vertex buffer)'),
    (r'Maximum number of GUI particles', 'gui.max_particle_count', 'living GUI particles'),
    (r'Particle FX gui component buffer is full', 'gui.max_particlefx_count', 'GUI particlefx nodes'),
    (r'gui world could not be created', 'gui.max_instance_count', 'GUI nodes per scene'),
    (r'Could not create the node since the buffer is full', 'gui.max_instance_count', 'GUI nodes per scene'),
    (r'Rig instance could not be created', 'rig.max_instance_count', 'skinned/animated model instances (rig); not in meta.properties'),
    (r'sounds instances are used|Out of sound data instance slots', 'sound.max_sound_instances', 'concurrent sound voices'),
    (r'Out of sound data slots', 'sound.max_sound_data', 'distinct loaded sounds'),
    (r'Max number of draw calls', 'graphics.max_draw_calls', 'draw calls per frame'),
    (r'Character buffer exceeded', 'graphics.max_characters', 'text characters per frame'),
    (r'Render object count reached limit', 'graphics.max_font_batches', 'text batches per frame'),
    (r'Bone matrix texture cache is too small', 'model.max_bone_matrix_texture_width', 'bone matrix texture (width x height)'),
]
_FOLLOW_ON = re.compile(r"could not find component '[a-z_]+' when resolving|attempt to (?:index|call) a nil value")
_CAPACITY_WORDS = re.compile(r'buffer is full|out of resources|Increase the|capacity|exceeded', re.I)


def classify(line):
    """-> dict(kind='limit'|'follow_on'|'unmapped', key, note) or None when the line is not a capacity problem."""
    for pattern, key, note in _RULES:
        if re.search(pattern, line):
            return {'kind': 'limit', 'key': key, 'note': note, 'line': line.strip()}
    if 'could not be created since the buffer is full' in line or 'Instance could not be created' in line:
        match = _QUOTED_KEY.search(line)
        if match:
            return {'kind': 'limit', 'key': match.group(1), 'note': 'component pool', 'line': line.strip()}
    if _FOLLOW_ON.search(line) and 'ERROR' in line:
        return {'kind': 'follow_on', 'key': None, 'note': 'Lua error after a failed spawn; fix the real limit first', 'line': line.strip()}
    if _CAPACITY_WORDS.search(line) and re.search(r'ERROR|WARNING', line):
        match = _QUOTED_KEY.search(line)
        return {'kind': 'limit' if match else 'unmapped', 'key': match.group(1) if match else None, 'note': 'see line', 'line': line.strip()}
    return None


def scan_log(text):
    """All capacity problems in an engine or Bob log, first occurrence per (kind, key) with a repeat count."""
    found, order = {}, []
    for line in text.splitlines():
        item = classify(line)
        if not item:
            continue
        ident = (item['kind'], item['key'] or item['line'][:80])
        if ident not in found:
            found[ident] = dict(item, count=0)
            order.append(ident)
        found[ident]['count'] += 1
    return [found[i] for i in order]
