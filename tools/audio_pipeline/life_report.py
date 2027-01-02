#!/usr/bin/env python3
"""S4-37: the lifecycle log and its checks, from the engine logs of tools/audio_pipeline/life_journey.py.

    .cache/ui-qa/bin/python tools/audio_pipeline/life_report.py fixtures         # build/s437/<journey>.log (the engine logs)  ->  tests/fixtures/audio_lifecycle/<journey>.log (the AUDIO_LIFE lines)
    .cache/ui-qa/bin/python tools/audio_pipeline/life_report.py build            # the fixtures  ->  docs/engineering/audio-sprint-4/audio-lifecycle-log.csv + audio-lifecycle-report.json
    .cache/ui-qa/bin/python tools/audio_pipeline/life_report.py show             # the quiet, flood, begin and end rows on the terminal

One row per `AUDIO_LIFE` snapshot (game/core/audio/life.lua): what the voice registry holds, its lifecycle counters, the soundtrack coordinator, the memory, and, at the flood points, what the ENGINE says about
its 48 sound instances. The checks are the rules of docs/engineering/audio-sprint-4/13-qa-results.md; every limit has its reason next to it (LIMITS).
"""
import argparse
import csv
import json
import re
import statistics
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / 'docs/engineering/audio-sprint-4'
ENGINE_LOGS = ROOT / 'build/s437'                  # what life_journey.py wrote
LOGS = ROOT / 'tests/fixtures/audio_lifecycle'     # the AUDIO_LIFE lines of those runs, kept (without the 10-second ticks): the CSV and the report are made from these
CSV_PATH = DOCS / 'audio-lifecycle-log.csv'
REPORT_PATH = DOCS / 'audio-lifecycle-report.json'
INSTANCES = 48               # sound.max_sound_instances (game.project)
MENU = {'INTRO', 'TITLE', 'MAIN_MENU', 'TRACK_SELECT', 'DIFFICULTY', 'SETTINGS', 'CREDITS', 'HELP', 'ASSISTS', 'COOP_LOBBY', 'COOP_SELECT', 'CHAMPIONSHIP_SETUP', 'CHAMPIONSHIP_STANDINGS', 'CAREER'}
RACE_LIVE = {'RACE', 'RACE_INTRO'}
CRITERIA = {
    'teardown_clean': 'at every end of a race session (the `end` snapshots, one per race: start, retry, leave) the registry holds nothing of the race: no effect, no ambience voice, no engine, only the music and the UI sounds of the screen it goes to',
    'entries_flat_at_teardown': 'the table entries the audio modules hold, at the end of each race: slope per race below 1 (a leaked bank, voice or handle record is 10 entries or more)',
    'voices_floor_constant': 'voices of the same moment (the first pause of a cycle) vary with the ambience (they differ by up to 2 within a track); the FLOOR of the last third of the cycles is the floor of the first third (a leaked voice never goes away: the floor would rise)',
    'rss_plateau': 'process memory at the same moment (the first pause of a cycle), after a warm-up of 4 cycles: the least-squares slope below 0.57 MB per cycle, and the mean of the last 5 cycles not more than 0.57 MB per cycle of distance above the mean of the first 5 (a race brings 2.6 MB of audio data, S4-36: a leak of a fifth of it would show; the allocator and the driver move the number by +-10 MB without a trend)',
    'sound_resources_exact': 'the sound resources the ENGINE has loaded are the same every time a state comes round (screen, banks, music banks): count and bytes of the sound data and the sound components; and the main menu holds the same after any number of races as after the cold start',
    'unmanaged_zero': 'the engine holds no sound instance that neither the registry nor a stop in flight accounts for, at every flood of every journey',
}
LIMITS = {
    'unmanaged_growth': ('0 instances', 'an instance that no registry entry accounts for and that stays is a leak; the baseline of the journey (what the shell itself holds, e.g. a direct `sound.play` of the intro) is subtracted'),
    'engine_loops_race': ('player 1/1, rivals <= 11', 'one low and one high layer per human kart; at most one opponent loop per rival (11 rivals); never two of a layer'),
}
COLUMNS = ['journey', 'seq', 'tag', 'seconds', 'shell', 'voices', 'loops', 'sfx', 'ambience', 'ui', 'music_voices', 'by_bank', 'banks', 'engines_low_high_opp', 'components', 'without_id', 'dups',
           'started', 'ended', 'stopping', 'unconfirmed', 'stale', 'play_failures', 'stop_failures', 'denied', 'evictions', 'denied_kinds', 'denied_by', 'pending', 'lost', 'music_mode', 'music_current', 'music_outgoing', 'music_menu', 'music_sting',
           'music_destination', 'music_fade', 'music_loaded', 'music_retiring', 'music_loading', 'lua_kb', 'audio_entries', 'audio_top', 'rss_kb', 'hwm_kb', 'engine_free', 'engine_held', 'unmanaged', 'pending_stops', 'sound_data', 'sound_data_bytes', 'sound_components', 'findings', 'notes']


def parse_line(line):
    fields = dict(re.findall(r'(\w+)=(\S*)', line.split('AUDIO_LIFE ', 1)[1]))
    flood = re.search(r'engine_free=(\d+) engine_held=(-?\d+) unmanaged=(-?\d+) pending_stops=(\d+)', line)
    return fields, flood


def rows_of(journey, path):
    text = Path(path).read_text(errors='replace')
    rows, t0 = [], None
    for line in text.splitlines():
        if 'AUDIO_LIFE ' not in line:
            continue
        f, flood = parse_line(line)
        if f['tag'] == 'tick':
            continue                                        # the 10-second ticks only make a mid-screen sample without a settled heap: the quiet points are the series
        t = float(f['t'])
        t0 = t if t0 is None else t0
        e = f.get('engines', '0/0/0')
        rows.append({
            'journey': journey, 'seq': int(f['seq']), 'tag': f['tag'], 'seconds': round(t - t0, 1), 'shell': f['shell'], 'voices': int(f['voices']), 'loops': int(f['loops']), 'sfx': int(f['sfx']),
            'ambience': int(f['ambience']), 'ui': int(f['ui']), 'music_voices': int(f['music_voices']), 'by_bank': f['by_bank'], 'banks': f['banks'], 'engines_low_high_opp': e,
            'components': int(f['components']), 'without_id': int(f['without_id']), 'dups': int(f['dups']), 'started': int(f['started']), 'ended': int(f['ended']), 'stopping': int(f['stopping']),
            'unconfirmed': int(f['unconfirmed']), 'stale': int(f['stale']), 'play_failures': int(f['play_failures']), 'stop_failures': int(f['stop_failures']), 'denied': int(f['denied']),
            'evictions': int(f['evictions']), 'denied_kinds': f.get('denied_kinds', '-'), 'denied_by': f.get('denied_by', '-'), 'pending': f.get('stops_pending', '-'), 'lost': f.get('stops_lost', '-'), 'music_mode': f['mode'], 'music_current': f['cur'], 'music_outgoing': f['out'], 'music_menu': f['menu'], 'music_sting': f['sting'],
            'music_destination': f['dest'], 'music_fade': int(f['fade']), 'music_loaded': f['loaded'], 'music_retiring': f['retiring'], 'music_loading': f['loading'], 'lua_kb': int(float(f['lua_kb'])), 'audio_entries': '' if f.get('audio_entries', '-') == '-' else int(f['audio_entries']), 'audio_top': f.get('audio_top', '-'),
            'rss_kb': int(f['rss_kb']), 'hwm_kb': int(f['hwm_kb']), 'engine_free': int(flood.group(1)) if flood else '', 'engine_held': int(flood.group(2)) if flood else '',
            'unmanaged': int(flood.group(3)) if flood else '', 'pending_stops': int(flood.group(4)) if flood else '', 'sound_data': '', 'sound_data_bytes': '', 'sound_components': '', 'findings': '', 'notes': ''})
    listing = Path(path).with_suffix('.res.jsonl')
    if listing.is_file():                                   # the engine's own resource registry at the quiet points (life_journey.py)
        engine = {r['seq']: r for r in (json.loads(l) for l in listing.read_text().splitlines() if l.strip())}
        for row in rows:
            if row['tag'] == 'quiet' and row['seq'] in engine:
                e = engine[row['seq']]
                row['sound_data'], row['sound_data_bytes'], row['sound_components'] = e['sound_data_count'], e['sound_data_bytes'], e['sound_count']
    return rows


def flag(row, code):
    row['findings'] = (row['findings'] + ' ' + code).strip()


def note(row, text):
    row['notes'] = (row['notes'] + ' ' + text).strip()


# the cues a menu screen may play: the world's menu bed, the garage and championship beds, the preview of a track
JOURNEYS = ('boot', 'tour', 'endurance', 'finish', 'abort', 'before_fix')
SOURCE = 'xr_'                  # the logs of the committed journeys: build/s437/xr_<journey>.log (the headless compositor on the Radeon)
SOURCE_NAME = {'endurance': 'endurance40'}      # the committed endurance run is the 40-cycle one (the 20-cycle run ended with a one-off step in its last cycle: the longer run shows it is not a trend)
MENU_CUES = {'menu_main', 'menu_continuous', 'global_garage', 'global_championship', 'global_main_menu', 'global_podium', 'global_champion', 'global_riff_rewind'}
RACE_SOUNDS = re.compile(r'^(engine_|ambient_|crowd_|wind_|rain_|pit_|tyre_|wall_|collision_|landing_|boost_|drift_|surface_|scrape|airtime|disc_|go|countdown|new_lap|final_lap|finish|structure_|steam_|spark_|mw_|wx_)')
SOUND_BANKS = {name: entry['bank'] for name, entry in json.loads((ROOT / 'game/content/audio/sounds.json').read_text()).items() if isinstance(entry, dict) and 'bank' in entry}


def race_sound(name):
    """A sound that belongs to a race: by its name (the logs of older builds too) or by its bank in the registry (sounds added later, such as `press_thud`, Sprint 6.5)."""
    return bool(RACE_SOUNDS.match(name)) or SOUND_BANKS.get(name, 'ui') != 'ui'


def check_rows(rows):
    """The per-snapshot rules. A finding is written into the row, so the CSV says where; a lost stop that the engine's own count explains is a NOTE, not a finding.
    `alive` follows the race session: the audio session of a race begins (`begin`) and ends (`end`) once each; between them race voices, engines and the race bank belong to the screen (a race, its pause, the
    interim results while the field is still finishing, the Riff Rewind offer); outside them nothing of a race may sound or be attached."""
    seen_lost = 0
    alive = False
    journey = None
    for i, r in enumerate(rows):
        if r['journey'] != journey:
            journey, seen_lost, alive = r['journey'], 0, False          # every journey is its own engine run: its counters start at 0
        if r['tag'] == 'begin':
            if alive:
                flag(r, 'SESSION_OVERLAP')                  # a race session began while the last one had not ended: two races' audio at once
            alive = True
        elif r['tag'] == 'end':
            alive = False                                   # (the shell also stops a race session that does not exist when a load begins: a stop without a begin is how a clean start looks)
        if r['started'] - r['ended'] != r['loops']:
            flag(r, 'LOOP_ACCOUNT')                         # every loop that starts must end exactly once: started - ended = loops running
        if r['without_id'] or r['dups']:
            flag(r, 'HANDLES')                              # a voice without a play_id (a claim without proof) or two voices on one component or owner
        if r['tag'] in ('quiet', 'flood') and r['stopping'] and r['pending'] != '-':
            names = [n.rsplit('x', 1)[0].replace('(paused)', '') for n in r['pending'].split(',')]
            if not all(race_sound(n) for n in names):
                flag(r, 'STOP_PENDING')                     # a stop that is still on its way 2.5 s after the screen changed, and it is not a sound of a race that was torn down
        if r['unconfirmed'] > seen_lost:
            lost = [n.rsplit('x', 1)[0].replace('(paused)', '') for n in r['lost'].split(',') if n != '-']
            outside = [n for n in lost if not race_sound(n)]
            if outside:
                flag(r, 'STOP_UNCONFIRMED')
            else:
                note(r, 'STOP_LOST_WITH_COLLECTION(%d)' % (r['unconfirmed'] - seen_lost))   # the stops sent while a race collection is torn down are never answered: its instances go with it; the next flood decides
            seen_lost = r['unconfirmed']
        if r['unmanaged'] != '':
            if r['unmanaged'] > r['pending_stops']:
                flag(r, 'UNMANAGED_INSTANCES')              # the engine holds instances that neither a registry voice nor a stop in flight accounts for: a leak
        if r['tag'] in ('quiet', 'flood', 'end'):
            if r['music_outgoing'] != '-:-' or r['music_fade'] or r['music_loading'] != '-' or r['music_retiring'] != '-' or r['music_sting'] != '-:-':
                if r['tag'] != 'end':
                    flag(r, 'CROSSFADE_REST')               # an outgoing voice, a running fade, a loading or retiring bank or a stinger still alive 2.5 s after the screen changed
            low, high, opp = (int(x) for x in r['engines_low_high_opp'].split('/'))
            banks = {b.split('(')[0] for b in r['banks'].split(',') if b != '-'}
            voices = {b.split(':')[0] for b in r['by_bank'].split(',') if b != '-'}
            race_voices = voices & {'race'} or {v for v in voices if v.startswith('metal') or v in ('iron_chorus', 'cathedral_of_ash', 'frostfire_run', 'machine_reign', 'razorline_riot')}
            race_screen = r['shell'] in RACE_LIVE or r['shell'] == 'PAUSE'
            if race_screen and (low > 1 or high > 1):
                flag(r, 'ENGINE_DOUBLE')                    # two low or two high layers: an engine started twice
            if r['tag'] == 'end' or (not alive and not r['shell'].startswith('REWIND_')):
                if low or high or opp:
                    flag(r, 'ENGINE_LEFT')                  # an engine loop with no race session
                if 'race' in banks:
                    flag(r, 'RACE_BANK_LEFT')               # the race bank is attached with no race session
                if race_voices:
                    flag(r, 'RACE_VOICES_LEFT')
            elif alive and r['shell'] in MENU:
                flag(r, 'RACE_ALIVE_IN_MENU')               # a menu screen while a race session still lives
            if r['shell'] in MENU and r['tag'] in ('quiet', 'flood'):
                cue = r['music_current'].split(':')[0]
                menu_cues = r['music_mode'] in ('menu', 'preview') and (cue in MENU_CUES or cue.endswith('_preview'))
                if cue != '-' and not menu_cues:
                    flag(r, 'MUSIC_WRONG_BED')              # the music of another context plays on a menu screen (a race track's own cue as the menu music: the defect this package found)
    if rows and alive and rows[-1]['tag'] != 'begin' and rows[-1]['shell'] in MENU:
        flag(rows[-1], 'SESSION_NOT_ENDED')
    return rows


def parse_resources(data):
    """/resources_data of the engine service: strings with a uint16 length; first "RESS", then per loaded resource name, extension, uint32 memory size, uint32 disk size, uint32 reference count."""
    pos = 0

    def text():
        nonlocal pos
        length = struct.unpack_from('<H', data, pos)[0]
        value = data[pos + 2:pos + 2 + length].decode('utf-8', 'replace')
        pos += 2 + length
        return value

    if text() != 'RESS':
        raise ValueError('not a resource listing')
    rows = []
    while pos < len(data):
        name, ext = text(), text()
        size, disk, references = struct.unpack_from('<III', data, pos)
        pos += 12
        rows.append((name, ext, size, disk, references))
    return rows


def resource_summary(rows):
    out = {'resources': len(rows), 'bytes': sum(r[2] for r in rows)}
    for key, extensions in (('sound_data', ('.oggc', '.wavc', '.opusc')), ('sound', ('.soundc',)), ('collection', ('.collectionc',))):
        group = [r for r in rows if r[1].lstrip('.') in {e.lstrip('.') for e in extensions} or r[0].endswith(extensions)]
        out[key + '_count'], out[key + '_bytes'], out[key + '_refs'] = len(group), sum(r[2] for r in group), sum(r[4] for r in group)
    return out


def slope(values):
    """Least-squares slope of a series per step (0 for fewer than 3 points)."""
    n = len(values)
    if n < 3:
        return 0.0
    mx, my = (n - 1) / 2, sum(values) / n
    return sum((x - mx) * (y - my) for x, y in enumerate(values)) / sum((x - mx) ** 2 for x in range(n))


def per_cycle(rows):
    """The series that is compared cycle against cycle: the FIRST pause of every cycle (the race is fully alive, the same moment each time) and the end of every race (the session is torn down).
    The first cycle is the warm-up (caches fill once) and is not part of the slope."""
    pause = [r for r in rows if r['shell'] == 'PAUSE' and r['tag'] == 'quiet'][0::3]
    end = [r for r in rows if r['tag'] == 'end']
    return pause, end


def growth(rows):
    pause, end = per_cycle(rows)
    out = {}
    for name, series, warm_up in (('pause_first', pause, 4), ('race_end', end, 12)):
        if len(series) < 5:
            continue
        warm = series[min(warm_up, len(series) - 3):]
        third = max(1, len(series) // 3)
        out[name] = {'cycles': len(series), 'voices': [min(r['voices'] for r in warm), max(r['voices'] for r in warm)], 'loops': [min(r['loops'] for r in warm), max(r['loops'] for r in warm)],
                     'voices_floor_first_last_third': [min(r['voices'] for r in series[:third]), min(r['voices'] for r in series[-third:])],
                     'lua_kb_slope_per_cycle': round(slope([r['lua_kb'] for r in warm]), 1), 'rss_mb_slope_per_cycle': round(slope([r['rss_kb'] / 1024 for r in warm]), 2),
                     'rss_mb_head_tail': [round(statistics.mean(r['rss_kb'] for r in warm[:5]) / 1024, 1), round(statistics.mean(r['rss_kb'] for r in warm[-5:]) / 1024, 1)], 'rss_mb_range_after_warmup': [round(min(r['rss_kb'] for r in warm) / 1024, 1), round(max(r['rss_kb'] for r in warm) / 1024, 1)], 'warm_cycles': len(warm),
                     'rss_mb_first_second_last': [round(series[0]['rss_kb'] / 1024, 1), round(series[1]['rss_kb'] / 1024, 1), round(series[-1]['rss_kb'] / 1024, 1)],
                     'lua_kb_first_last': [series[0]['lua_kb'], series[-1]['lua_kb']], 'hwm_mb_first_last': [round(series[0]['hwm_kb'] / 1024, 1), round(series[-1]['hwm_kb'] / 1024, 1)]}
        # without the module `presentation`: it remembers the last race by a WEAK reference, which the recorder follows all the same (about 60,000 entries of the race, gone with the next garbage collection;
        # Sprint 6.5), and that would hide what this number is for
        entries = [r['audio_entries'] - sum(int(n) for n in re.findall(r'presentation:(\d+)', r['audio_top'])) for r in series if r['audio_entries'] != '']
        if entries and name == 'race_end':
            out[name]['audio_entries'] = [min(entries), max(entries)]
            out[name]['audio_entries_slope_per_race'] = round(slope(entries), 2)
    return out


def by_track(rows):
    """The mixed journey: the first pause of every cycle, grouped by the track whose music plays: the same track must give the same voices and the same audio entries every time it comes round."""
    pause, _ = per_cycle(rows)
    groups = {}
    for r in pause:
        track = next((b.split(':')[0].replace('music_', '') for b in r['by_bank'].split(',') if b.startswith('music_')), '?')
        groups.setdefault(track, []).append(r)
    return {t: {'visits': len(v), 'voices': sorted({r['voices'] for r in v}), 'audio_entries': sorted({r['audio_entries'] for r in v if r['audio_entries'] != ''}),
                'rss_mb': [round(r['rss_kb'] / 1024, 1) for r in v]} for t, v in sorted(groups.items())}


def engine_resources(rows):
    """The engine's loaded sound resources (count of sound data files, their bytes, sound components) per STATE of the game: the screen, the banks attached and the music banks loaded. The same state must hold the
    same resources every time it comes round: anything that survives a scene change, of any size, would show as a difference."""
    states = {}
    for r in rows:
        if r['sound_data'] == '':
            continue
        key = (r['shell'], ','.join(b.replace('(p)', '') for b in r['banks'].split(',')), r['music_loaded'])
        states.setdefault(key, []).append((r['sound_data'], r['sound_data_bytes'], r['sound_components']))
    if not states:
        return {}
    repeated = {k: v for k, v in states.items() if len(v) > 1}
    differences = [{'state': list(k), 'seen': sorted(set(v))} for k, v in sorted(repeated.items()) if len(set(v)) > 1]
    menu = sorted({v for k, group in states.items() if k[0] == 'MAIN_MENU' and k[2] == 'music_menu' for v in group})
    return {'points': sum(len(v) for v in states.values()), 'states': len(states), 'repeated_states': len(repeated), 'repeated_points': sum(len(v) for v in repeated.values()),
            'differences': differences, 'main_menu': [list(v) for v in menu]}


def lost_stops(rows):
    """Where the stops that are never answered come from: each increase of the registry's counter is booked to the last end of a race session before it (the screen it ended into: RACE_INTRO is a retry from
    the pause menu, the race collection stays; every other screen is a race LEFT, the collection is unloaded), and the ends themselves are counted."""
    ends, lost, last, seen = {}, {}, 'no race ended yet', 0
    for r in rows:
        if r['tag'] == 'end' and r['started'] and r['shell'] != 'RACE_LOADING':          # (the stop a load makes before there is a race is not an end of one)
            last = r['shell']
            ends[last] = ends.get(last, 0) + 1
        if r['unconfirmed'] > seen:
            lost[last] = lost.get(last, 0) + r['unconfirmed'] - seen
            seen = r['unconfirmed']
    return {'race_ends_into': ends, 'lost_stops_after_end_into': lost}


def refused_starts(rows):
    """Why the registry refused a start, from its own counters at the last snapshot: kind and sound (same_sound = the sound's own voice cap, category_full = the budget, paused, no_bank, no_component)."""
    last = rows[-1]
    return {'total': last['denied'], 'kinds': last['denied_kinds'], 'sounds': last['denied_by']}


def unmanaged_series(rows):
    flood = [r for r in rows if r['tag'] == 'flood']
    if not flood:
        return {}
    base = flood[0]['unmanaged']
    by_shell = {}
    for r in flood:
        by_shell.setdefault(r['shell'], []).append(r['unmanaged'])
    return {'baseline': base, 'min': min(r['unmanaged'] for r in flood), 'max': max(r['unmanaged'] for r in flood), 'by_shell': {k: [min(v), max(v), len(v)] for k, v in by_shell.items()}, 'floods': len(flood),
            'engine_held_max': max(r['engine_held'] for r in flood), 'engine_free_min': min(r['engine_free'] for r in flood)}


def build(logs=LOGS):
    rows = []
    for journey in JOURNEYS:
        path = logs / (journey + '.log')
        if path.is_file():
            rows += rows_of(journey, path)
    check_rows(rows)
    report = {'limits': {k: list(v) for k, v in LIMITS.items()}, 'snapshots': len(rows), 'journeys': {}}
    for journey in JOURNEYS:
        jr = [r for r in rows if r['journey'] == journey]
        if not jr:
            continue
        codes, notes = {}, {}
        for r in jr:
            for c in r['findings'].split():
                codes[c] = codes.get(c, 0) + 1
            for c in re.findall(r'[A-Z_]+', r['notes']):
                notes[c] = notes.get(c, 0) + 1
        head = (logs / (journey + '.log')).read_text(errors='replace').split('\n', 1)[0]
        report['journeys'][journey] = {'device': head[len('ENGINE_DEVICE '):] if head.startswith('ENGINE_DEVICE ') else '', 'snapshots': len(jr), 'seconds': jr[-1]['seconds'], 'screens': sorted({r['shell'] for r in jr}), 'findings': codes, 'notes': notes,
                                       'unmanaged': unmanaged_series(jr), 'growth': growth(jr), 'by_track': by_track(jr) if journey in ('tour', 'before_fix') else {}, 'engine_resources': engine_resources(jr), 'lost_stops': lost_stops(jr), 'refused_starts': refused_starts(jr),
                                       'last': {k: jr[-1][k] for k in ('voices', 'loops', 'started', 'ended', 'stopping', 'unconfirmed', 'stale', 'play_failures', 'stop_failures', 'lua_kb', 'audio_entries', 'audio_top', 'rss_kb', 'hwm_kb')}}
    report['criteria'] = {k: {'rule': v} for k, v in CRITERIA.items()}
    end = report['journeys'].get('endurance')
    if end:
        g, e = end['growth'].get('pause_first', {}), end['growth'].get('race_end', {})
        ends = [r for r in rows if r['journey'] == 'endurance' and r['tag'] == 'end']
        checks = {'teardown_clean': bool(ends) and all(r['sfx'] == 0 and r['ambience'] == 0 and r['engines_low_high_opp'] == '0/0/0' and not re.search(r'(^|,)(race|iron_chorus):', r['by_bank']) for r in ends),
                  'entries_flat_at_teardown': bool(e) and abs(e.get('audio_entries_slope_per_race', 99)) < 1,
                  'voices_floor_constant': bool(g) and g['voices_floor_first_last_third'][1] <= g['voices_floor_first_last_third'][0],
                  'rss_plateau': bool(g) and g['rss_mb_slope_per_cycle'] < 0.57 and g['rss_mb_head_tail'][1] - g['rss_mb_head_tail'][0] < 0.57 * (g['warm_cycles'] - 5),
                  'unmanaged_zero': all(r['unmanaged'] <= r['pending_stops'] for r in rows if r['unmanaged'] != '')}
        listed = [j['engine_resources'] for n, j in report['journeys'].items() if n != 'before_fix' and j.get('engine_resources')]
        cold = report['journeys'].get('boot', {}).get('engine_resources', {}).get('main_menu', [])
        checks['sound_resources_exact'] = bool(listed) and bool(cold) and all(not x['differences'] and x['repeated_states'] >= 0 and (not x['main_menu'] or x['main_menu'] == cold) for x in listed)
        for k, v in checks.items():
            report['criteria'][k]['pass'] = v
    return rows, report


def write(rows, report, csv_path=CSV_PATH, report_path=REPORT_PATH):
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    report_path.write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('action', choices=('build', 'show', 'fixtures'))
    ap.add_argument('--logs', default=str(LOGS))
    ap.add_argument('--out')
    args = ap.parse_args()
    if args.action == 'fixtures':
        LOGS.mkdir(parents=True, exist_ok=True)
        for journey in JOURNEYS:
            source = ENGINE_LOGS / (SOURCE + SOURCE_NAME.get(journey, journey) + '.log')
            if source.is_file():
                text = source.read_text(errors='replace')
                device = re.search(r'Vulkan device selected: (.+)', text)
                kept = [m.group(0) for m in (re.search(r'AUDIO_LIFE .*', l) for l in text.splitlines()) if m and ' tag=tick ' not in m.group(0)]
                (LOGS / (journey + '.log')).write_text('\n'.join(['ENGINE_DEVICE ' + (device.group(1).strip() if device else 'unknown')] + kept) + '\n')
                listing = source.with_suffix('.res.jsonl')
                if listing.is_file():
                    (LOGS / (journey + '.res.jsonl')).write_text(listing.read_text())
                print('%s: %d snapshots, %s' % (journey, len(kept), device.group(1).strip() if device else 'device unknown'))
        return 0
    rows, report = build(Path(args.logs))
    if args.action == 'show':
        for r in rows:
            if r['tag'] in ('quiet', 'flood', 'end', 'begin'):
                print('%-6s %-5s %7.1f %-14s v=%-2d l=%-2d %-22s eng=%-7s %s%s' % (r['journey'], r['tag'], r['seconds'], r['shell'], r['voices'], r['loops'], r['by_bank'][:22], r['engines_low_high_opp'],
                      '' if r['unmanaged'] == '' else 'free=%s unm=%s ' % (r['engine_free'], r['unmanaged']), r['findings']))
        return 0
    out = Path(args.out) if args.out else DOCS
    out.mkdir(parents=True, exist_ok=True)
    write(rows, report, out / CSV_PATH.name, out / REPORT_PATH.name)
    print('%d snapshots; findings: %s' % (len(rows), {j: v['findings'] for j, v in report['journeys'].items()}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
