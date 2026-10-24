#!/usr/bin/env python3
"""Contact sheets and README of the World 01 (Metal) track screenshots, generated from the shot list and the pictures that really exist.

  python3 tools/render_audit/track_photo_report.py [--out DIR]

Writes Contact-Sheets/*.png and README.md into the picture folder; nothing is rendered here (see track_photo_shots.py).
"""
import argparse, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import track_photo_shots as ps

WEATHER = {'clear': 'Clear', 'cloudy': 'Cloudy', 'rain': 'Rain', 'heavy_rain': 'Heavy rain', 'snow': 'Snow', 'heavy_snow': 'Heavy snow'}
SKY = {
    'iron_chorus': 'bright desert daylight, blue sky with low-poly clouds',
    'razorline_riot': 'dusk over the neon city: purple-magenta sky, moon, search lights',
    'cathedral_of_ash': 'moonlit night: starry sky, full moon, candle and torch light',
    'machine_reign': 'stormy dusk: dark cloud deck, orange neon and furnace glow',
    'frostfire_run': 'cold light over ice and lava',
}
HERO = {
    'iron_chorus': ['isometric', 'isometric_reverse', 'grid_hero', 'jump_front_low', 'bonus_jump_rain'],
    'razorline_riot': ['isometric', 'isometric_reverse', 'grid_hero', 'kicker_side', 'catwalk_jump_low', 'citadel'],
    'cathedral_of_ash': ['isometric', 'gap_front_low', 'statue_landmark', 'bell_tower_landmark_b', 'nave_chase'],
    'machine_reign': ['isometric', 'forge_portal', 'furnace_cut', 'hammer_side', 'grid_hero'],
    'frostfire_run': ['isometric', 'isometric_reverse', 'leap_side', 'dragon_maw_front', 'valhalla_side', 'glacier_cut'],
}
NOTES = {
    'iron_chorus': ['Amp canyon, guitar bridge, steelworks, backstage and speaker jump are covered; the stage fire jets (burst hazards) and the conveyor belt were scouted but not delivered (the jets are only briefly up and the frame never read as more than flames).',
                    'The opposite-side isometric has a thin light strip at the bottom edge where the modelled ground ends.',
                    'Only the player kart, the grid and a few AI karts are on the road in a highlight: the rest of the field is parked off the map by the review start, so the shots show no full field in action.'],
    'razorline_riot': ['The jets of Knife Alley and the Catwalk Cut entry were scouted; only the entry is delivered. No weather bonus: at dusk the rain look is almost indistinguishable from the dry picture, so it would have been misleading.'],
    'cathedral_of_ash': ['Broken Gallery kicker, Ruin Gap side-left view and the south transept gargoyle jets were scouted but are not delivered (camera under the deck / jets not readable). The Bell Leap is shown from a wide view: from low angles it is only sky.',
                         'No weather bonus: the night sky and the moon look the same in the rain state, only the road changes.'],
    'machine_reign': ['The lightning bolts of the storm are blink-timed with a 4.5 % duty cycle and were not caught in a frame; the Lightning Climb arc coil likewise. No weather bonus: Thunderforge is a storm track in its clear state already, the rain frame was nearly identical.',
                      'The isometric overview has a thin dark strip at the bottom edge where the modelled ground ends; the opposite-side isometric was not delivered because every opposite view shows more empty space beyond the ground.'],
    'frostfire_run': ['Lava vents, the Frozen Fang falling ice and the collapse section were scouted but are not delivered. The snow bonus pictures show the snow-covered road of the game\'s snow weather; flakes are thin and hardly visible in stills.'],
}
EXTRA = {
    'iron_chorus': 'Shows the revised Iron Chorus as it stands in the working tree of this repository (the Main Stage Titan arena, giant guitar bridge, steelworks, backstage compound, speaker jump).',
}


def label(path):
    return path.stem


def sheet(images, target, columns, tile='480x270', point=13):
    if not images:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['montage', '-label', '%t', '-geometry', tile + '+4+4', '-tile', '%dx' % columns, '-pointsize', str(point),
                    '-background', '#14141c', '-fill', 'white', *map(str, images), 'PNG24:' + str(target)], check=True)      # PNG24: a palette PNG would posterize the pictures


def dims(path):
    out = subprocess.run(['identify', '-format', '%wx%h', str(path)], capture_output=True, text=True).stdout
    return out.strip()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', default=str(ps.WORLD_DIR))
    a = p.parse_args()
    root = Path(a.out)
    sheets = root / 'Contact-Sheets'
    sheets.mkdir(parents=True, exist_ok=True)
    all_images, rows = [], {}
    for track_id, (folder, stem, title) in ps.FOLDERS.items():
        shots = [s for s in ps.shots_for(track_id, 1.0) if s.get('final', True)]
        found = []
        for s in shots:
            path = root / folder / ps.CATEGORY_DIR[s['category']] / ('%s-%s.png' % (stem, s['id'].replace('_', '-')))
            if path.exists():
                found.append((s, path))
        rows[track_id] = found
        images = [path for _, path in found]
        all_images += images
        sheet(images, sheets / ('%s-contact-sheet.png' % folder), 4)
    sheet(all_images, sheets / 'World-01-Metal-all-tracks-contact-sheet.png', 8, tile='320x180', point=10)
    heroes = []
    for track_id, found in rows.items():
        ids = HERO.get(track_id, [])
        heroes += [path for s, path in found if s['id'] in ids]
    sheet(heroes, sheets / 'World-01-Metal-hero-candidates-contact-sheet.png', 4, tile='640x360', point=14)
    lines = ['# Riff Racers: World 01 "Metal", track screenshots', '',
             'Real frames of the game: Defold 1.14.0, the shipped race scene of each circuit with its own lighting, shadows, props and weather system, rendered at ULTRA quality '
             '(MSAA 4x, no dynamic resolution). No retouching, no composited or generated pixels, no HUD, no debug overlay. The pictures are lossless PNG.', '',
             '## How the pictures were made', '',
             '* Camera: an opt-in free camera for development builds (`game/main/photo.lua`, switched on only by the engine argument `racing.photo`). It places the camera and may pause the race for a frame; '
             'it never touches karts, AI, physics, track or race rules. Normal play does not load it.',
             '* Bird\'s-eye and isometric overviews use an orthographic camera (no perspective distortion): straight down for the overview, 35-55 degrees below the horizon and diagonal for the isometric view. '
             'The canvas follows the shape of the circuit (4:3, 3:2 or 16:9 at about one 4K frame of pixels) so that the whole track fills the picture. The sun shadow map is widened to cover the whole circuit.',
             '* Highlights use perspective cameras placed relative to real racing-line nodes, shortcuts and the pit lane of the track data; the karts are the real AI drivers (autoplay) started on the line with the speed '
             'the section needs, and the race is paused at the frame that shows the jump apex, the drift or the hazard in its extended pose.',
             '* Weather: every regular picture uses the track\'s clear state. Bonus pictures use the game\'s own weather system with a forced state (`racing.weather_state`) and the weather model advanced 14-18 s so rain or snow has built up; '
             'nothing is faked. Bonus pictures exist only where the weather is visible in a still: heavy rain on Iron Chorus (grey overcast sky, dark wet road with ripples; the thin streaks are hard to see) and snow on Frostfire Run (white road cover). '
             'On the night and storm tracks (Razorline Riot, Into the Cathedral, Thunderforge) the rain frames were nearly identical to the dry ones and were left out on purpose.',
             '* Reproduce: `./tools/defold build`, then `python3 tools/render_audit/track_photo_shots.py --track <id>` (ids: iron_chorus, razorline_riot, cathedral_of_ash, machine_reign, frostfire_run); '
             'then `python3 tools/render_audit/track_photo_report.py`. Each engine run happens in a private nested display, no key or window of the desktop is touched.',
             '* Track names: "Into the Cathedral" is the registry track **Cathedral Circuit** (`cathedral_of_ash`), "Thunderforge" is `machine_reign`.', '']
    total = sum(len(f) for f in rows.values())
    lines += ['## Overview', '', '| Track | Pictures | Folder |', '|---|---:|---|']
    for track_id, (folder, stem, title) in ps.FOLDERS.items():
        lines.append('| %s | %d | `%s/` |' % (title, len(rows[track_id]), folder))
    lines += ['| **Total** | **%d** | |' % total, '',
              'Contact sheets: `Contact-Sheets/` (one per track, one with every picture, one with the hero candidates).', '']
    for track_id, (folder, stem, title) in ps.FOLDERS.items():
        found = rows[track_id]
        lines += ['## %s' % title, '', 'Sky and light: %s.' % SKY[track_id], '']
        if EXTRA.get(track_id):
            lines += [EXTRA[track_id], '']
        lines += ['| File | Kind | Perspective | Section shown | Weather | Size | Hero |', '|---|---|---|---|---|---|---|']
        for s, path in found:
            rel = '%s/%s/%s' % (folder, ps.CATEGORY_DIR[s['category']], path.name)
            kind = {'overview': 'Bird\'s-eye', 'isometric': 'Isometric', 'highlight': 'Highlight'}[s['category']]
            if s['id'].startswith('bonus'):
                kind = 'Bonus weather'
            hero = 'yes' if s['id'] in HERO.get(track_id, []) else ''
            lines.append('| `%s` | %s | %s | %s | %s | %s | %s |' % (rel, kind, s['perspective'], s['section'], WEATHER.get(s.get('weather', 'clear'), s.get('weather')), dims(path), hero))
        lines.append('')
        notes = NOTES.get(track_id, [])
        if notes:
            lines += ['Not captured / limits:', ''] + ['* ' + n for n in notes] + ['']
    (root / 'README.md').write_text('\n'.join(lines))
    print('README and contact sheets written to', root)


if __name__ == '__main__':
    main()
