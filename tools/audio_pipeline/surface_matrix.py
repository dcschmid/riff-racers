#!/usr/bin/env python3
"""Surface and weather audio matrix (Sprint 4, S4-16). Reads files only; starts no engine, writes one CSV.

`docs/engineering/audio-sprint-4/surface-audio-matrix.csv` answers one question per row: WHICH REAL STATE OF THE GAME does a sound belong to, and on WHICH of the five tracks does that state exist?
Nothing in it is typed by hand that the project can tell:

  * the grounds a kart can be on are the classes of game/core/track/material.lua (Sprint 3, AP-08); which of them occur on a track is measured with the REAL classifier over the real track
    geometry (the same sampling as tests/track_material.lua), the metal routes come from the audio worlds, the shortcut routes and the pit lane from the track files;
  * the road coverage (dry, damp/wet, snow/packed, ice) is the taxonomy of the HUD words (game/core/weather/lines.lua); which track can have it comes from the weather profile of the track
    (game/content/foundation/weather.json: ladder, allowed states with their wet and snow caps, thaw, puddles, shelter) and from the frost zones of the track file;
  * the sound of a class, its level and pitch come from game/content/audio/surfaces.lua, its timing from game/core/audio/ground.lua (both read through the Lua runner).

    surface_matrix.py write   [--csv PATH]     regenerate the CSV
    surface_matrix.py check   [--csv PATH]     the CSV is the generated one, every evidence token holds, every sound the code uses has a row, no covered state is without a track
    surface_matrix.py facts                    the derived facts as JSON
"""
import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402

CSV_DEFAULT = ROOT / 'docs/engineering/audio-sprint-4/surface-audio-matrix.csv'
IDS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']
COLUMNS = ['row_id', 'family', 'real_state', 'source', 'tracks', 'sound_ids', 'emitter', 'level', 'transition', 'fallback', 'status', 'owner_pkg', 'evidence']
STATUS = {'COVERED', 'RESERVED', 'NO_STATE', 'NO_SOUND'}
OWNERS = {'S4-16', 'S4-17', 'S4-18', 'S4-19', 'S4-26'}
# the sounds this package is about: the rolling beds, the weather layers on the road, the splash, the rain. `drift_loop` is here for its level by ground and by wet (S4-17 gave it the slide model: slide.lua).
DOMAIN_SOUNDS = ['surface_road', 'surface_metal', 'surface_kerb', 'surface_offroad', 'wx_tire_wet', 'wx_snow_swish', 'wx_splash', 'wx_rain_light', 'wx_rain_heavy', 'drift_loop']
# source files whose string literals that are registry ids must all have a row (feedback.lua carries many unrelated cues: it is read only for `drift_loop`)
SCANNED = ['game/core/audio/weather.lua', 'game/content/audio/surfaces.lua']

LUA_FACTS = r"""
package.path='./?.lua;'..package.path
local ground=require 'game.core.audio.ground'
local surfaces=require 'game.content.audio.surfaces'
local material=require 'game.core.track.material'
local query=require 'game.core.track.query'
local catalog=require 'game.content.catalog'
local overlay=require 'game.core.overlay'
local pitlane=require 'game.core.track.pitlane'
local classes={};for m,c in pairs(ground.CLASS) do classes[#classes+1]=m..'='..c end;table.sort(classes)
print('CLASS|'..table.concat(classes,','))
print(string.format('TIMING|dwell=%.2f|linger=%.2f|fade=%.2f|silent=%.2f|fallback=%s',ground.DWELL,ground.LINGER,ground.FADE,ground.SILENT,ground.FALLBACK))
local names={};for class in pairs(surfaces) do names[#names+1]=class end;table.sort(names)
for _,class in ipairs(names) do local c=surfaces[class];print(string.format('SOUND|%s|%s|%.2f|%.2f',class,c.sound,c.gain,c.pitch)) end
local function kart_at(track,node,lateral)
    local p=track.points[node]
    local k={x=p.x+math.cos(p.yaw)*lateral,z=p.z-math.sin(p.yaw)*lateral,y=p.y or 0,grounded=true,track_node=node,track_lateral=lateral}
    k.surface=query.surface(track,k.x,k.z,k.y)
    return k
end
for _,id in ipairs({'iron_chorus','razorline_riot','cathedral_of_ash','machine_reign','frostfire_run'}) do
    local item=catalog.track(id)
    local track=require(item.runtime_module);query.prepare(track)
    local world=overlay.apply(catalog.world(item.world_id).config,item.overlay)
    local metal=material.metal_set(world)
    local seen={}
    for node=1,#track.points,3 do
        local p=track.points[node]
        local half=(p.width or track.width)/2
        local shoulder=p.shoulder or track.shoulder
        for _,lateral in ipairs({0,-half+.2,half-.1,half+.05,half+.3,half+.52,half+.7,half+shoulder*.5,half+shoulder-.2,-(half+.3),-(half+shoulder*.5)}) do
            local m=material.of(track,kart_at(track,node,lateral),nil,metal)
            seen[m]=(seen[m] or 0)+1
        end
    end
    local pit=0
    for _,sg in ipairs(track.pitlane and track.pitlane.segments or {}) do
        local x,z=sg.x+sg.dx*sg.length*.5,sg.z+sg.dz*sg.length*.5
        local node,_,distance=query.nearest(track,x,z)
        local k={x=x,z=z,y=track.points[node].y or 0,grounded=true,track_node=node,track_lateral=distance,surface=query.surface(track,x,z,track.points[node].y or 0)}
        if k.surface=='road' and distance>(track.points[node].width or track.width)/2 and pitlane.contains(track,x,z) and material.of(track,k,nil,metal)=='pit' then pit=pit+1 end
    end
    local routes,metals={}, {}
    for _,route in ipairs(track.shortcuts or {}) do
        local k=kart_at(track,10,0)
        local m=material.of(track,k,route.id,metal)
        if m=='metal' then metals[#metals+1]=route.id else routes[#routes+1]=route.id end
    end
    print(string.format('MATERIAL|%s|asphalt=%d|kerb=%d|deck=%d|ground=%d|pit=%d|routes=%s|metal=%s',id,seen.asphalt or 0,seen.kerb or 0,seen.deck or 0,seen.ground or 0,pit,table.concat(routes,','),table.concat(metals,',')))
end
"""


def read_json(path):
    return json.loads((ROOT / path).read_text())


def track_file(track_id):
    return 'game/worlds/metal/track.json' if track_id == 'iron_chorus' else 'game/worlds/metal/%s/track.json' % track_id


def lua_facts():
    code, output, _ = lua_suite.run_source(lua_suite.PRELUDE + LUA_FACTS)
    if code != 0:
        raise SystemExit('the Lua runner failed:\n' + output[-2000:])
    facts = {'class': {}, 'timing': {}, 'sound': {}, 'material': {}}
    for line in output.splitlines():
        parts = line.strip().split('|')
        if parts[0] == 'CLASS':
            facts['class'] = dict(item.split('=') for item in parts[1].split(','))
        elif parts[0] == 'TIMING':
            facts['timing'] = dict(item.split('=') for item in parts[1:])
        elif parts[0] == 'SOUND':
            facts['sound'][parts[1]] = {'sound': parts[2], 'gain': parts[3], 'pitch': parts[4]}
        elif parts[0] == 'MATERIAL':
            row = dict(item.split('=', 1) for item in parts[2:])
            facts['material'][parts[1]] = {key: ([x for x in value.split(',') if x] if key in ('routes', 'metal') else int(value)) for key, value in row.items()}
    if not facts['material']:
        raise SystemExit('the Lua runner printed no facts:\n' + output[-2000:])
    return facts


def derive():
    """Everything the matrix claims about the tracks, from the data."""
    weather = read_json('game/content/foundation/weather.json')
    facts = lua_facts()
    tracks = {}
    for track_id in IDS:
        track = read_json(track_file(track_id))
        profile = weather['profiles'][track_id]
        states = [weather['states'][name] for name in profile['allowed_weather']]
        snow_ladder = profile['ladder'] == 'snow'
        thaw = weather['timing']['thaw_default']
        tracks[track_id] = {
            'material': facts['material'][track_id],
            'shortcuts': [route['id'] for route in track.get('shortcuts', [])],
            'frost_zones': [zone['id'] for zone in track.get('grip_zones', []) if zone.get('kind') == 'frost'],
            'ladder': profile['ladder'],
            'rain': any(state['wet_cap'] > 0 for state in states),
            'snow': any(state['snow_cap'] > 0 for state in states),
            'melt_water': snow_ladder and thaw['chance'] > 0,         # a snow track thaws (foundation/weather.json timing.thaw_default): melt water wets the road
            'puddles': len(weather['puddles'].get(track_id, [])),
            'shelter': len(weather['shelter'].get(track_id, [])),
            'audio_metal_routes': read_json('game/content/audio/worlds/%s.json' % track_id).get('metal_routes', []),
        }
    return {'class': facts['class'], 'timing': facts['timing'], 'sound': facts['sound'], 'tracks': tracks}


def where(tracks, predicate, detail=None):
    """The tracks where the state exists, as `id` or `id(detail)`."""
    out = []
    for track_id in IDS:
        if predicate(tracks[track_id]):
            extra = detail(tracks[track_id]) if detail else ''
            out.append(track_id + ('(%s)' % extra if extra else ''))
    return ';'.join(out)


def rows(facts):
    tracks, timing, sound = facts['tracks'], facts['timing'], facts['sound']
    steady = 'DWELL %s s, FADE %s s, LINGER %s s' % (timing['dwell'], timing['fade'], timing['linger'])

    def bed(class_name):
        s = sound[class_name]
        return 'Pegel %s x min(1, v/35), Tonhöhe %s + min(0,25, v/160)' % (s['gain'], s['pitch'])
    emitter = 'game/core/audio/feedback.lua::step -> ground.lua'
    n = lambda key: (lambda t: t['material'][key] > 0)
    out = [
        dict(row_id='G-01', family='ground', real_state='asphalt: die Rennstrecke (query.surface = road, innerhalb der Fahrbahn)', source='src:game/core/track/material.lua::ASPHALT',
             tracks=where(tracks, n('asphalt')), sound_ids='surface_road', emitter=emitter, level=bed('road'), transition=steady, fallback='Rückfall der ganzen Matrix (Material fehlt oder unbekannt)',
             status='COVERED', owner_pkg='S4-16', evidence='test:tests/audio_surface_matrix.lua::a graze of the kerb is not heard'),
        dict(row_id='G-02', family='ground', real_state='pit: Boxengasse und Vorfeld (außerhalb der Fahrbahn, innerhalb pitlane)', source='src:game/core/track/material.lua::PIT',
             tracks=where(tracks, n('pit')), sound_ids='surface_road', emitter=emitter, level=bed('road'), transition='kein Wechsel zur Fahrbahn: gleiche Klangklasse', fallback='road', status='COVERED',
             owner_pkg='S4-16', evidence='test:tests/audio_surface_matrix.lua::the pit lane rolls like the road'),
        dict(row_id='G-03', family='ground', real_state='route: Abkürzung, die nicht in metal_routes steht', source='json:game/content/audio/worlds/*.json::metal_routes',
             tracks=where(tracks, lambda t: bool(t['material']['routes']), lambda t: ','.join(t['material']['routes'])), sound_ids='surface_road', emitter=emitter, level=bed('road'),
             transition='kein Wechsel zur Fahrbahn: gleiche Klangklasse', fallback='road', status='COVERED', owner_pkg='S4-16', evidence='test:tests/audio_surface_matrix.lua::is not metal: it rolls like the road'),
        dict(row_id='G-04', family='ground', real_state='metal: Abkürzung, die die Audiowelt in metal_routes führt', source='json:game/content/audio/worlds/*.json::metal_routes',
             tracks=where(tracks, lambda t: bool(t['material']['metal']), lambda t: ','.join(t['material']['metal'])), sound_ids='surface_metal', emitter=emitter, level=bed('metal'), transition=steady,
             fallback='road (die Strecke hat keine Metallroute: der Klang kann nie anspringen)', status='COVERED', owner_pkg='S4-16', evidence='test:tests/audio_surface_matrix.lua::a track without a metal route never plays the metal sound'),
        dict(row_id='G-05', family='ground', real_state='kerb: Kerb-Band, 0,45 m breit hinter dem Fahrbahnrand (die Fahrphysik nennt es off-road; eigener Rollklang seit dem Kerb-Klang)', source='src:game/core/track/material.lua::KERB',
             tracks=where(tracks, n('kerb')), sound_ids='surface_kerb', emitter=emitter, level=bed('kerb'), transition=steady + '; ein Streifen unter DWELL wird nicht gehört; Straße -> Kerb -> Boden: erst nach DWELL je Klasse',
             fallback='offroad (query.surface), wenn das Material fehlt; für Drift- und Wetterpegel gilt der Kerb als off-road (ground.is_offroad)', status='COVERED', owner_pkg='S4-16',
             evidence='test:tests/audio_surface_matrix.lua::three seconds on the kerb are one kerb voice at full level'),
        dict(row_id='G-06', family='ground', real_state='deck: Schulterdeck neben dem Kerb auf einem erhöhten Abschnitt', source='src:game/core/track/material.lua::DECK',
             tracks=where(tracks, n('deck')), sound_ids='surface_offroad', emitter=emitter, level=bed('offroad'), transition=steady, fallback='offroad (query.surface)', status='COVERED', owner_pkg='S4-16',
             evidence='test:tests/audio_surface_matrix.lua::beside the kerb on an elevated run is deck'),
        dict(row_id='G-07', family='ground', real_state='ground: Arenaboden neben dem Kerb auf einem flachen Abschnitt', source='src:game/core/track/material.lua::GROUND',
             tracks=where(tracks, n('ground')), sound_ids='surface_offroad', emitter=emitter, level=bed('offroad'), transition=steady, fallback='offroad (query.surface)', status='COVERED', owner_pkg='S4-16',
             evidence='test:tests/audio_surface_matrix.lua::beside the kerb on a flat run is ground'),
        dict(row_id='G-08', family='ground', real_state='Schotter, Sand, Gras: kommt in den Streckendaten nicht vor (material.lua: nichts unterscheidet sie vom Boden)', source='src:game/core/track/material.lua::Gras, gravel and sand do not exist',
             tracks='', sound_ids='', emitter='', level='', transition='', fallback='kein Klang; der Boden rollt als surface_offroad (G-06, G-07), der Kerb als surface_kerb (G-05)', status='NO_STATE', owner_pkg='S4-16',
             evidence='test:tests/audio_surface_matrix.lua::is not a ground of these tracks'),
        dict(row_id='G-09', family='ground', real_state='Kart nicht am Boden (Sprung, Flug)', source='src:game/core/audio/feedback.lua::k.grounded',
             tracks=where(tracks, lambda t: True), sound_ids='', emitter=emitter, level='Zielpegel 0, die Schleifen blenden mit FADE aus', transition='LINGER hält die Schleife, ein Sprung unter 1,15 s startet keine neue Stimme',
             fallback='-', status='NO_SOUND', owner_pkg='S4-18', evidence='test:tests/audio_surface_matrix.lua::a jump of 0.5 s every 3 s starts one voice'),
        dict(row_id='G-10', family='ground_modifier', real_state='Driften (Handbremse) auf road oder metal; die Fahrphysik driftet nur auf `road`, Kerb und Boden sind off-road', source='src:game/core/audio/feedback.lua::surface_gain', tracks=where(tracks, lambda t: True),
             sound_ids='drift_loop', emitter='game/core/audio/feedback.lua::step', level='(0,4 road, 0,65 metal, 0,25 offroad und kerb + 0,1 je Drift-Stufe) x Driftstärke aus slide.lua (Schlupf, Stufe, Tempo; 0 geradeaus) x Nässe/Schnee (bis -45 % / -35 %, nie unter 35 %)', transition='die Klasse kommt aus ground.lua (mit DWELL); die Stärke schwillt mit 0,12 s auf und klingt mit 0,16 s ab, eine Lücke unter 0,35 s ist derselbe Drift',
             fallback='road', status='COVERED', owner_pkg='S4-17', evidence='test:tests/audio_slide.lua::proportional: the harder the slide the louder'),
        dict(row_id='C-01', family='road_coverage', real_state='DRY: trocken (Wörter der HUD-Anzeige, weather/lines.lua)', source='src:game/core/weather/lines.lua::return "DRY"', tracks=where(tracks, lambda t: True),
             sound_ids='', emitter='game/core/audio/weather.lua::target_of', level='keine Wetterschicht, nur das Rollgeräusch der Klasse', transition='-', fallback='-', status='NO_SOUND', owner_pkg='S4-16',
             evidence='test:tests/audio_surface_matrix.lua::the global weather is wet, the road under the kart is dry'),
        dict(row_id='C-02', family='road_coverage', real_state='DAMP/WET: nasse Fahrbahn unter dem Kart (lokale Zahlen von Rennlinie und Rand, Dach trocknet; Regen oder Schmelzwasser)', source='src:game/core/weather/lines.lua::return "WET"',
             tracks=where(tracks, lambda t: t['rain'] or t['melt_water'], lambda t: 'Regen' if t['rain'] else 'nur Tauwasser'), sound_ids='wx_tire_wet',
             emitter='game/core/audio/weather.lua::target_of', level='step(Nässe, 0,12, 0,7) x Tempo x Straße (+35 % im Drift), Tonhöhe 0,85 + 0,45 x Tempo', transition='Zeitkonstante 0,5 s; nur auf einer Straße (Klasse road oder metal)',
             fallback='globale Nässe (road_wetness), wenn es keine lokale Oberfläche gibt', status='COVERED', owner_pkg='S4-16', evidence='test:tests/audio_surface_matrix.lua::a wet road under the kart hisses'),
        dict(row_id='C-03', family='road_coverage', real_state='SNOW/PACKED: Schnee oder Festschnee unter dem Kart', source='src:game/core/weather/lines.lua::return packed>.55 and "PACKED" or "SNOW"',
             tracks=where(tracks, lambda t: t['snow']), sound_ids='wx_snow_swish', emitter='game/core/audio/weather.lua::target_of', level='step(Schnee, 0,1, 0,6) x Tempo x Straße (+40 % im Drift); löst das Nassgeräusch ab',
             transition='Zeitkonstante 0,5 s', fallback='globaler Schnee (snow_amount)', status='COVERED', owner_pkg='S4-16', evidence='test:tests/audio_surface_matrix.lua::packed snow swishes'),
        dict(row_id='C-04', family='road_coverage', real_state='ICE: Eisfleck (lines.lua ice) und Frostzonen der Strecke', source='json:game/worlds/metal/frostfire_run/track.json::grip_zones',
             tracks=where(tracks, lambda t: bool(t['frost_zones']), lambda t: ','.join(t['frost_zones'])), sound_ids='wx_snow_swish', emitter='game/core/audio/weather.lua::road_under',
             level='Eisfleck (Wetter) und Frostzone: 1,0 x das Schneerauschen x Tempo x Straße, Tonhöhe 1 + 0,3 x Eis (S4-26, das vorhandene Asset umgepitcht; unter Schnee mindestens der Schneepegel); ein Eisfleck zählt beim Pegel weiter wie Schnee (wie beim Grip: snow + 0,9 x ice)',
             transition='Pegel Zeitkonstante 0,5 s, Tonhöhe 0,4 s', fallback='kein Eis: der Schneeklang wie in C-03', status='COVERED', owner_pkg='S4-26',
             evidence='test:tests/audio_frost.lua::inside a frost zone the swish runs, also without a weather system'),
        dict(row_id='C-05', family='road_coverage', real_state='Pfütze: stehendes Wasser (Pfützenliste der Strecke)', source='json:game/content/foundation/weather.json::puddles', tracks=where(tracks, lambda t: t['puddles'] > 0, lambda t: str(t['puddles'])),
             sound_ids='wx_splash', emitter='game/core/audio/weather.lua::new (Ereignis puddle_splash)', level='Spieler voll, andere nach Abstand und Seite (nicht über 42 m)', transition='Einmalklang, keine Schleife',
             fallback='-', status='COVERED', owner_pkg='S4-16', evidence='src:tests/weather_audio.lua::the player\'s own splash is full'),
        dict(row_id='C-06', family='road_coverage', real_state='Aquaplaning (Ereignis hydroplane)', source='src:game/core/audio/weather.lua::hydroplane', tracks=where(tracks, lambda t: t['puddles'] > 0), sound_ids='wx_splash',
             emitter='game/core/audio/weather.lua::new', level='volle Stärke', transition='Einmalklang', fallback='-', status='COVERED', owner_pkg='S4-16', evidence='src:game/core/audio/weather.lua::hydroplane'),
        dict(row_id='C-07', family='sky', real_state='Regen (rain_intensity der Strecken mit Regenleiter)', source='json:game/content/foundation/weather.json::profiles', tracks=where(tracks, lambda t: t['rain']),
             sound_ids='wx_rain_light;wx_rain_heavy', emitter='game/core/audio/weather.lua::target_of', level='leicht und stark blenden ineinander', transition='Ein- und Ausblenden über 1,6 s',
             fallback='-', status='RESERVED', owner_pkg='S4-26', evidence='src:tests/weather_audio.lua::light rain fades in'),
        dict(row_id='C-08', family='sky', real_state='Dach: Schutzboxen (shelter) der Strecke', source='json:game/content/foundation/weather.json::shelter', tracks=where(tracks, lambda t: t['shelter'] > 0, lambda t: str(t['shelter'])),
             sound_ids='wx_rain_light;wx_rain_heavy', emitter='game/core/audio/weather.lua::target_of', level='Regen unter dem Dach 65 % leiser', transition='mit dem Dachfaktor w.shelter (weich)', fallback='-', status='COVERED',
             owner_pkg='S4-16', evidence='src:tests/weather_audio.lua::under a roof the rain is quieter'),
        dict(row_id='C-09', family='road_coverage', real_state='neben der Straße (Klasse offroad oder kerb) oder in der Luft', source='src:game/core/audio/weather.lua::on_road', tracks=where(tracks, lambda t: True), sound_ids='',
             emitter='game/core/audio/weather.lua::target_of', level='Nass- und Schneeschicht Zielpegel 0', transition='Zeitkonstante 0,5 s; die Klasse kommt aus dem einen Emitter (feedback.lua)', fallback='k.surface, wenn keine Klasse übergeben wird',
             status='NO_SOUND', owner_pkg='S4-16', evidence='test:tests/audio_surface_matrix.lua::the committed ground says off-road: no swish'),
        dict(row_id='E-01', family='event', real_state='zone_enter kind=frost (Frostzone betreten)', source='src:game/core/track/zones.lua::frost', tracks=where(tracks, lambda t: bool(t['frost_zones']), lambda t: ','.join(t['frost_zones'])),
             sound_ids='wx_snow_swish', emitter='game/core/audio/weather.lua::frost_of (liest den Zustand zone_state der Zonen; das Ereignis zone_enter hat weiter keinen Verbraucher, es gibt kein Austrittsereignis)', level='siehe C-04', transition='Eintritt und Austritt folgen dem Zustand, die Tonhöhe gleitet in 0,4 s', fallback='siehe C-04', status='COVERED', owner_pkg='S4-26',
             evidence='test:tests/audio_frost.lua::the swish starts once in each of the three frost zones in a lap'),
    ]
    return out


def render(facts):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS, lineterminator='\n')
    writer.writeheader()
    for row in rows(facts):
        writer.writerow({key: row.get(key, '') for key in COLUMNS})
    return buffer.getvalue()


def check_token(token):
    """`src:<file>::<text>` the text is in the file; `json:<file or glob>::<key>` the key is in at least one file; `test:<file>::<text>` the text is in the test file."""
    kind, _, rest = token.partition(':')
    path, _, text = rest.partition('::')
    if kind in ('src', 'test'):
        file = ROOT / path
        return file.is_file() and text in file.read_text()
    if kind == 'json':
        files = sorted(ROOT.glob(path))
        return bool(files) and any(('"%s"' % text) in file.read_text() for file in files)
    return False


def check(csv_path):
    problems = []
    facts = derive()
    expected = render(facts)
    actual = Path(csv_path).read_text() if Path(csv_path).exists() else ''
    if actual != expected:
        problems.append('the CSV is not the generated one (run: surface_matrix.py write)')
    table = list(csv.DictReader(io.StringIO(actual)))
    registry = read_json('game/content/audio/sounds.json')
    registry_ids = {entry['id'] for entry in registry} if isinstance(registry, list) else set(registry)
    seen_ids = set()
    named = set()
    for row in table:
        if row['row_id'] in seen_ids:
            problems.append('duplicate row ' + row['row_id'])
        seen_ids.add(row['row_id'])
        if row['status'] not in STATUS or row['owner_pkg'] not in OWNERS:
            problems.append('%s: status %s / owner %s is not allowed' % (row['row_id'], row['status'], row['owner_pkg']))
        for sound_id in filter(None, row['sound_ids'].split(';')):
            named.add(sound_id)
            if sound_id not in registry_ids:
                problems.append('%s: %s is not a registered sound' % (row['row_id'], sound_id))
        if row['status'] in ('COVERED', 'RESERVED') and row['sound_ids'] and not row['tracks']:
            problems.append('%s: a sound is mapped to a state that exists on no track' % row['row_id'])
        if row['status'] == 'NO_STATE' and (row['tracks'] or row['sound_ids']):
            problems.append('%s: a state that does not exist must have no track and no sound' % row['row_id'])
        for field in ('source', 'evidence'):
            for token in filter(None, row[field].split(' + ')):
                if not check_token(token):
                    problems.append('%s: %s token does not hold: %s' % (row['row_id'], field, token))
    for sound_id in DOMAIN_SOUNDS:
        if sound_id not in named:
            problems.append('%s is a sound of this domain and has no row' % sound_id)
    # every registry id the weather module and the rolling content use must be a domain sound with a row
    for path in SCANNED:
        for literal in set(re.findall(r'"([a-z0-9_]+)"', (ROOT / path).read_text())):
            if literal in registry_ids and literal not in named:
                problems.append('%s uses the sound %s, which no row maps to a real state' % (path, literal))
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['write', 'check', 'facts'])
    parser.add_argument('--csv', default=str(CSV_DEFAULT))
    args = parser.parse_args(argv)
    if args.command == 'facts':
        print(json.dumps(derive(), indent=1, sort_keys=True))
        return 0
    if args.command == 'write':
        Path(args.csv).write_text(render(derive()))
        print('wrote', args.csv)
        return 0
    problems = check(args.csv)
    for problem in problems:
        print('PROBLEM:', problem)
    print('SURFACE MATRIX', 'FAIL' if problems else 'PASS')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
