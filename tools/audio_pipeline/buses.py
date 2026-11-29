#!/usr/bin/env python3
"""S4-33: the buses of the mix - ONE table, read by the content generator (`content.py`), the bus map (`bus_map.py`) and the tests.

Defold mixes in FLAT groups: every `.sound` component names one `group:` and the engine multiplies `master x group x the voice's own gain`. There is no sub-group. The game has five groups
(`master`, `music`, `sfx`, `ambience`, `ui`), set by the five sliders of the settings (`game/core/preferences/schema.lua`). A BUS is the name of a family of sounds in the mix (engines, tyres,
crowd, ...): it decides which of the five groups a sound goes to, and nothing else. No bus has a group, a gain or a switch of its own at run time; the registry (`sounds.json`) carries the bus of each
sound and `content.py` writes the group into the `.sound` components and into `sounds.lua` (`group`).

`category` of a registry entry stays what it always was: the VOICE BUDGET class of `voices.lua` (limits sfx 20 / ambience 11 / ui 3 / music 3, 33 in all). The mixer group normally equals it. The one
declared exception: the crowd's one-shots (the swells and the podium cheer) count against `sfx` (their budget, S4-27) but sound in the group `ambience`, because the Ambience slider is the one that is
promised to carry "crowd and environment" (`schema.lua`).
"""
BUSES = {
    # name: (native group, what it is, the slider that carries it)
    'master': ('master', 'Hauptgruppe: alles, nichts ist ihr direkt zugeordnet; 0 bei unfokussiertem Fenster, wenn `audio.mute_unfocused`', 'MASTER'),
    'music': ('music', 'Soundtrack, Stinger, Menüpuls', 'MUSIC'),
    'engines': ('sfx', 'Motor des Spielers und der Rivalen', 'SFX'),
    'tires': ('sfx', 'Reifen: Drift, Untergrund, Nässe und Schnee am Reifen, Quietschen, Blockieren, Bremsscheiben', 'SFX'),
    'collision': ('sfx', 'Aufprall: Kollision, Wand, Schleifen, Landung', 'SFX'),
    'kart': ('sfx', 'Kart-Effekte: Boost, Sprung, Flug', 'SFX'),
    'pit': ('sfx', 'Boxenstopp: Schlagschrauber, Räder, Montage', 'SFX'),
    'cues': ('sfx', 'Rennsignale: Zählung, Los, Runde, Ziel, Groove, Remix, Solo, Abkürzung', 'SFX'),
    'crowd': ('ambience', 'Publikum: das Bett der Tribünen, die Jubel-Schwälle, der Jubel am Podium', 'AMBIENCE'),
    'environment': ('ambience', 'Umgebung: Welt-Betten, Emitter, Gefahren, Wetter', 'AMBIENCE'),
    'ui': ('ui', 'Menü und Oberfläche', 'UI'),
}
# The buses that sounds of the registry may carry (master has none: it is the sum).
SOUND_BUSES = tuple(b for b in BUSES if b != 'master')
GROUPS = ('master', 'music', 'sfx', 'ambience', 'ui')
# Registry entries whose voice-budget category differs from their mixer group: the crowd's one-shots (see the module docstring). Nothing else may differ.
SPLIT = {('crowd', 'sfx'): 'ambience'}


def group_of(bus):
    return BUSES[bus][0]


def check_entry(sound_id, entry):
    """The errors of one registry entry: a known bus, and a group that equals the budget category unless it is the declared split."""
    bus = entry.get('bus')
    if bus not in SOUND_BUSES:
        return ['%s: bus %r is not one of %s' % (sound_id, bus, ', '.join(SOUND_BUSES))]
    group, category = group_of(bus), entry.get('category')
    if group == category or (SPLIT.get((bus, category)) == group and not entry.get('loop')):
        return []
    return ['%s: bus %s sounds in the group %s but the budget category is %s' % (sound_id, bus, group, category)]
