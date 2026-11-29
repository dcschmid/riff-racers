#!/usr/bin/env python3
"""S4-33: the bus map - where every runtime sound of the game is routed (bus -> mixer group -> slider), generated from the files that decide it. Reads files only; starts no engine; writes one CSV.

`docs/engineering/audio-sprint-4/audio-bus-map.csv` has one row per runtime sound: the 98 registry entries (`sounds.json`), the 33 music cues (`music.json`) and the three components outside the banks. Nothing in it is
typed by hand that a file can tell:

  * the bus of a registry sound is its `bus` field (sounds.json), the group follows from the bus table (`buses.py`) and is what `content.py` wrote into the `.sound` components and `sounds.lua`;
  * every component of the sound is read: its `group:` must be the group of the row (a different one is an error, `check` finds it);
  * the level of the file comes from the processed-audio manifest (`assets/audio/processed/manifest.json`: the plain RMS and the sample peak of the exported master, always current); `level_db` = RMS + 20 log10(registry gain):
    the static level of the sound at full group gain, BEFORE the dynamic gains of the modules (engine: gas and speed, tyres: smoke, ambience: zone fade, ...). It orders the sounds of a bus; the buses against each other are
    measured in the engine (`bus_levels.py`);
  * every Ogg file the game can play (every `.sound` component of the project) belongs to a row, and every Ogg under `assets/audio/processed` is played by some component or is a named orphan (it has no routing because nothing plays it).

    bus_map.py write [--csv PATH]      regenerate the CSV
    bus_map.py check [--csv PATH]      the CSV is the generated one; the routing is complete and consistent (exit 1 otherwise)
    bus_map.py summary                 the per-bus table as JSON (counts, level range, voices, priority range)
"""
import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import buses  # noqa: E402

DOCS = ROOT / 'docs/engineering/audio-sprint-4'
CSV_PATH = DOCS / 'audio-bus-map.csv'
COLUMNS = ['kind', 'id', 'bus', 'group', 'slider', 'category', 'bank', 'loop', 'priority', 'max_voices', 'registry_gain', 'asset', 'rms_db', 'peak_db', 'level_db', 'components', 'component_groups', 'note']
# The three `.sound` components outside the banks. The bus is the one of the thing they are used for; the group is read from the file and must be the one the contract names.
# Runtime files of the inventory that no registry entry, cue or component plays. They have no routing because nothing plays them; the files stay (no deletion of a master or a runtime asset without the owner's word).
ORPHANS = {
    'assets/audio/processed/worlds/metal_world_1/factory_hum.ogg': 'mw_factory_hum was taken out of the registry in S4-25 (a masked layer); the Ogg stays in the repository',
    **{'assets/audio/processed/music/metal/%s/continuous.ogg' % name: 'legacy Metal-world soundtrack master of the first prototype (S4-02 finding: orphan); no cue plays it, the Ogg stays (no deletion without the owner)'
       for name in ('cathedral_of_ash', 'frostfire_run', 'iron_chorus', 'machine_reign', 'menu', 'razorline_riot', 'results')},
}
DIRECT = (
    ('game/ui/common/pulse.sound', 'music', 'music', 'Menüpuls (Titel, Pausenvorschau der Musiklautstärke): Gruppe music, damit der Music-Regler ihn trägt'),
    ('game/ui/common/cue.sound', 'cues', 'sfx', 'Vorschau des SFX-Reglers (pause_flow.lua `#cue`): bewusst in der Gruppe sfx, damit der Regler hörbar ist, den er vorführt'),
    ('game/main/music.sound', 'music', 'music', 'Prüfmusik des Entwicklers (`racing.test_music`): nur in Entwicklungsläufen'),
)


def read_json(path):
    return json.loads((ROOT / path).read_text())


SOUNDS_JSON = read_json('game/content/audio/sounds.json')


def sound_group(path):
    m = re.search(r'^group:\s*"(\w+)"', (ROOT / path).read_text(), re.M)
    return m[1] if m else None


def manifest():
    """WAV master path -> {rms_db, peak_db, ...}: the processed-audio manifest, regenerated with every export."""
    return read_json('assets/audio/processed/manifest.json')


def runtime_path(asset):
    """sounds.json names the processed WAV; the runtime file is the Ogg (`vorbis.runtime_path`)."""
    return asset.lstrip('/').rsplit('.', 1)[0] + '.ogg'


def level(lufs, gain):
    if lufs in (None, '') or not gain:
        return ''
    return '%.1f' % (float(lufs) + 20 * math.log10(gain))


def components_of(prefix):
    return sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / 'game/content/audio/banks').glob(prefix + '*.sound'))


def rows():
    levels = manifest()
    out = []
    sounds = read_json('game/content/audio/sounds.json')
    for sid, s in sounds.items():
        bus = s.get('bus', '')
        group = buses.group_of(bus) if bus in buses.BUSES else ''
        names = []
        for variant, _ in enumerate(s.get('variants', [s['asset']])):
            for voice in range(s['max_voices']):
                names.append('game/content/audio/banks/a_%s_%d_%d.sound' % (sid, variant, voice))
        found = [sound_group(n) if (ROOT / n).is_file() else 'missing' for n in names]
        groups = sorted(set(found))
        assets = [runtime_path(a) for a in s.get('variants', [s['asset']])]
        measured = levels.get(s.get('variants', [s['asset']])[0].lstrip('/'), {})
        note = ''
        if group and group != s['category']:
            note = 'Stimmenbudget %s, Mischgruppe %s (Jubel-Einzelklänge, S4-33)' % (s['category'], group)
        out.append({'kind': 'registry', 'id': sid, 'bus': bus, 'group': group, 'slider': buses.BUSES[bus][2] if bus in buses.BUSES else '', 'category': s['category'], 'bank': s['bank'], 'loop': 'yes' if s['loop'] else 'no',
                    'priority': s['priority'], 'max_voices': s['max_voices'], 'registry_gain': s['gain'], 'asset': ';'.join(assets), 'rms_db': round(measured['rms_db'], 1) if 'rms_db' in measured else '', 'peak_db': round(measured['peak_db'], 1) if 'peak_db' in measured else '',
                    'level_db': level(measured.get('rms_db'), s['gain']), 'components': len(names), 'component_groups': '+'.join(groups), 'note': note})
    music = read_json('game/content/audio/music.json')
    for cue, c in music['cues'].items():
        asset = runtime_path(c['asset'])
        names = ['game/content/audio/banks/m_%s.sound' % cue]
        found = [sound_group(n) if (ROOT / n).is_file() else 'missing' for n in names]
        out.append({'kind': 'music_cue', 'id': cue, 'bus': 'music', 'group': 'music', 'slider': 'MUSIC', 'category': 'music', 'bank': c['bank'], 'loop': 'yes' if c['loop'] else 'no', 'priority': '', 'max_voices': '',
                    'registry_gain': '', 'asset': asset, 'rms_db': '', 'peak_db': '', 'level_db': '', 'components': 1, 'component_groups': '+'.join(sorted(set(found))),
                    'note': 'Der Pegel des Cues kommt aus music_player.lua (Cue-Gain x Gewicht x Mix x Energie x Duck), nicht aus der Registry'})
    for path, bus, group, note in DIRECT:
        asset = ''
        m = re.search(r'^sound:\s*"([^"]+)"', (ROOT / path).read_text(), re.M)
        if m:
            asset = runtime_path(m[1])
        out.append({'kind': 'component', 'id': path, 'bus': bus, 'group': group, 'slider': buses.BUSES[bus][2] if bus in buses.BUSES else '', 'category': group, 'bank': '', 'loop': 'no', 'priority': '', 'max_voices': '', 'registry_gain': '',
                    'asset': asset, 'rms_db': '', 'peak_db': '', 'level_db': '', 'components': 1, 'component_groups': sound_group(path) or 'missing', 'note': note})
    return out


def text(data):
    import io
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator='\n')
    w.writeheader()
    for r in data:
        w.writerow({k: r[k] for k in COLUMNS})
    return buf.getvalue()


def lua_entry(lua, sid):
    """The text of one entry of the generated registry: from `["id"]={` to its closing brace (braces never occur inside the generated strings)."""
    start = lua.find('["%s"]={' % sid)
    if start < 0:
        return None
    i = lua.index('{', start)
    depth = 0
    for j in range(i, len(lua)):
        depth += (lua[j] == '{') - (lua[j] == '}')
        if depth == 0:
            return lua[i:j + 1]
    return None


def problems(data=None, csv_path=CSV_PATH):
    data = data if data is not None else rows()
    errors = []
    for r in data:
        where = '%s %s' % (r['kind'], r['id'])
        if r['bus'] not in buses.BUSES:
            errors.append('%s: no bus (%r)' % (where, r['bus']))
            continue
        if r['kind'] == 'registry':
            sounds = read_json('game/content/audio/sounds.json')
            errors.extend(buses.check_entry(r['id'], sounds[r['id']]))
        if r['component_groups'] != r['group']:
            errors.append('%s: the group is %s but its components say %s' % (where, r['group'], r['component_groups']))
        if r['kind'] == 'component' and r['group'] not in buses.GROUPS:
            errors.append('%s: unknown group %s' % (where, r['group']))
    # every `.sound` component of the project belongs to a row, and every Ogg under assets/audio/processed is played by a component or is a named orphan
    owned = set()
    for r in data:
        if r['kind'] == 'registry':
            owned.update('game/content/audio/banks/a_%s_%d_%d.sound' % (r['id'], v, voice) for v in range(len(SOUNDS_JSON[r['id']].get('variants', [1]))) for voice in range(SOUNDS_JSON[r['id']]['max_voices']))
        elif r['kind'] == 'music_cue':
            owned.add('game/content/audio/banks/m_%s.sound' % r['id'])
        else:
            owned.add(r['id'])
    for path in sorted((ROOT / 'game').rglob('*.sound')):
        rel = path.relative_to(ROOT).as_posix()
        if rel not in owned:
            errors.append('component without a routing row: ' + rel)
    played = set()
    for path in (ROOT / 'game').rglob('*.sound'):
        m = re.search(r'^sound:\s*"([^"]+)"', path.read_text(), re.M)
        if m:
            played.add(m[1].lstrip('/'))
    for path in sorted((ROOT / 'assets/audio/processed').rglob('*.ogg')):
        rel = path.relative_to(ROOT).as_posix()
        if rel not in played and rel not in ORPHANS:
            errors.append('runtime file without a routing row: ' + rel)
    for path in ORPHANS:
        if path in played:
            errors.append('listed as an orphan but a component plays it: ' + path)
    lua = (ROOT / 'game/content/audio/sounds.lua').read_text()
    for r in data:
        if r['kind'] == 'registry':
            entry = lua_entry(lua, r['id'])
            if entry is None:
                errors.append('registry %s: not in sounds.lua (run ./tools/audio generate)' % r['id'])
            elif '["group"]="%s"' % r['group'] not in entry or '["bus"]="%s"' % r['bus'] not in entry:
                errors.append('registry %s: sounds.lua carries another group or bus than the bus map says' % r['id'])
    if csv_path and Path(csv_path).is_file() and Path(csv_path).read_text() != text(data):
        errors.append('the CSV is not the generated one (run: bus_map.py write)')
    return errors


def summary(data=None):
    data = data if data is not None else rows()
    out = {}
    for bus in buses.BUSES:
        rs = [r for r in data if r['bus'] == bus]
        levels = [float(r['level_db']) for r in rs if r['level_db'] not in ('', None)]
        out[bus] = {'group': buses.group_of(bus), 'slider': buses.BUSES[bus][2], 'sounds': len(rs), 'registry': sum(r['kind'] == 'registry' for r in rs), 'loops': sum(r['loop'] == 'yes' for r in rs),
                    'components': sum(int(r['components']) for r in rs), 'level_db_min': min(levels) if levels else None, 'level_db_max': max(levels) if levels else None,
                    'priority_min': min((int(r['priority']) for r in rs if r['priority'] != ''), default=None), 'priority_max': max((int(r['priority']) for r in rs if r['priority'] != ''), default=None)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['write', 'check', 'summary'])
    ap.add_argument('--csv', default=str(CSV_PATH))
    args = ap.parse_args(argv)
    data = rows()
    if args.cmd == 'write':
        Path(args.csv).write_text(text(data))
        print('wrote %s (%d rows)' % (args.csv, len(data)))
        return 0
    if args.cmd == 'summary':
        print(json.dumps(summary(data), indent=1))
        return 0
    errors = problems(data, args.csv)
    for e in errors:
        print('PROBLEM:', e)
    print('BUS MAP: %s (%d rows)' % ('FAIL' if errors else 'PASS', len(data)))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
