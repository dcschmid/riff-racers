#!/usr/bin/env python3
"""Curate the real in-game captures of ALPHA-09 into docs/releases/alpha/media/screenshots (JPEG) and write shots.json and shotlist.md.

The originals are the 1920x1080 PNG files that `tools/release/media_capture.py` wrote under build/alpha09/ (not in Git); their SHA-256 is recorded here.
Every picture records which engine took it: `release` = the release engine of the Alpha candidate bundle, started through its own launcher with a fresh save
profile and driven by real key presses; `dev` = the debug engine of the same game content with developer switches (track, seed, AI drives the player's kart), used
for the tracks that a fresh profile has not unlocked and for the finish flow. No developer overlay is switched on in any picture.

    python3 docs/releases/alpha/media/curate.py
"""
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BUILD = ROOT / 'build/alpha09'
OUT = Path(__file__).resolve().parent / 'screenshots'
TRACK = {'iron_chorus': 'Iron Chorus', 'razorline_riot': 'Razorline Riot', 'cathedral_of_ash': 'Cathedral Circuit', 'machine_reign': 'Thunderforge', 'frostfire_run': 'Frostfire Run'}

# (public file name, run folder, source file, what it shows, alt text)
GAMEPLAY = [
    ('gameplay-iron-chorus-start-grid', 'iron_chorus', 731, 9, 'Iron Chorus: the field leaves the grid under the Riff Racers stage.', 'A kart racing game scene: twelve karts leave the starting grid on Iron Chorus in front of a stage with a Riff Racers sign.'),
    ('gameplay-iron-chorus-speaker-walls', 'iron_chorus', 731, 36, 'Iron Chorus: speaker walls and a boost pad on the amp canyon straight.', 'A kart drives between walls of speakers on Iron Chorus, with boost trails behind it.'),
    ('gameplay-iron-chorus-forge-gate', 'iron_chorus', 731, 51, 'Iron Chorus: the Forge gate.', 'A kart approaches a large illuminated FORGE gate on Iron Chorus.'),
    ('gameplay-razorline-riot-boost-pad', 'razorline_riot', 731, 15, 'Razorline Riot: a boost pad at sunset.', 'A kart crosses a blue boost pad on a city track under a purple sunset sky.'),
    ('gameplay-razorline-riot-bridge', 'razorline_riot', 731, 33, 'Razorline Riot: the suspension bridge.', 'A kart approaches a suspension bridge on Razorline Riot with chevron signs beside the road.'),
    ('gameplay-razorline-riot-jump', 'razorline_riot', 731, 57, 'Razorline Riot: a ramp over a gap.', 'A kart approaches an orange ramp and gap on Razorline Riot.'),
    ('gameplay-razorline-riot-pack', 'razorline_riot', 909, 21, 'Razorline Riot: racing in the pack.', 'Karts race close together beside neon signs on Razorline Riot.'),
    ('gameplay-cathedral-circuit-nave', 'cathedral_of_ash', 731, 9, 'Cathedral Circuit: the start in the vaulted nave.', 'Karts start in front of a long vaulted stone nave on Cathedral Circuit.'),
    ('gameplay-cathedral-circuit-moon', 'cathedral_of_ash', 731, 57, 'Cathedral Circuit: moonlit ruins.', 'A kart drives along a curved road under a full moon with gothic ruins in the distance.'),
    ('gameplay-cathedral-circuit-arch', 'cathedral_of_ash', 909, 45, 'Cathedral Circuit: a stone arch beside the road.', 'A kart passes a ruined stone arch beside the road on Cathedral Circuit.'),
    ('gameplay-thunderforge-rain', 'machine_reign', 731, 27, 'Thunderforge in the rain: a hazard on the road.', 'Karts race through rain on Thunderforge towards a yellow hazard marking.'),
    ('gameplay-thunderforge-gears', 'machine_reign', 731, 45, 'Thunderforge: gears and furnace lights.', 'A kart races through an industrial area with large gears and glowing furnace lights on Thunderforge.'),
    ('gameplay-thunderforge-tunnel', 'machine_reign', 731, 69, 'Thunderforge: the tunnel entrance in the rain.', 'A kart approaches a tunnel entrance on Thunderforge in the rain.'),
    ('gameplay-thunderforge-pack', 'machine_reign', 909, 45, 'Thunderforge: the pack on a wet road.', 'Karts race together on a wet road beside industrial towers on Thunderforge.'),
    ('gameplay-frostfire-run-crystals', 'frostfire_run', 731, 21, 'Frostfire Run: crystals and snow.', 'A kart drives past violet crystals and falling snow on Frostfire Run.'),
    ('gameplay-frostfire-run-ice-tunnel', 'frostfire_run', 731, 45, 'Frostfire Run: the ice tunnel.', 'A kart drives into a tunnel of glowing blue rings on Frostfire Run.'),
    ('gameplay-frostfire-run-lava-ramp', 'frostfire_run', 731, 57, 'Frostfire Run: a ramp over lava.', 'A kart approaches a ramp over a lava gap on Frostfire Run.'),
    ('gameplay-frostfire-run-blue-ridge', 'frostfire_run', 731, 69, 'Frostfire Run: the blue ridge.', 'A kart drives along a road between large blue ice formations on Frostfire Run.'),
    ('gameplay-frostfire-run-ramps', 'frostfire_run', 909, 39, 'Frostfire Run: ramps and a high road.', 'Karts approach yellow ramps under a bridge on Frostfire Run.'),
]
# (public file name, run folder, source file, what it shows, alt text, engine)
OTHER = [
    ('ui-title-screen', 'rel-explore', 'r01-title', 'Title screen of the Alpha build (version line bottom right).', 'The Riff Racers title screen with the logo and the prompt "Press any key / button".', 'release'),
    ('ui-main-menu', 'rel-explore', 'r02-main-menu', 'Main menu.', 'The main menu: Quick Race, World Championship, My Racing Career, Co-op, Settings, Credits, Quit.', 'release'),
    ('ui-track-select', 'rel-explore', 'r03-track-select', 'Track select: Iron Chorus is unlocked, the other four tracks are locked in a fresh profile.', 'The track select screen with Iron Chorus selected and four locked tracks.', 'release'),
    ('ui-choose-your-set', 'rel-explore', 'r04-step2', 'Difficulty ("Choose your set"): five levels with lap counts.', 'The race setup screen with five difficulty levels from Warm-Up to Legendary Set.', 'release'),
    ('ui-race-intro', 'rel-explore', 'r05-step3', 'The race intro flyover.', 'An aerial view of the Iron Chorus circuit with the text "The grid is set, 12 drivers".', 'release'),
    ('ui-pre-race-grid', 'rel-explore', 'r06-step4', 'Pre-race grid with the weather forecast and tyre choice.', 'The starting grid with a weather forecast panel and a tyre choice panel.', 'release'),
    ('gameplay-release-go', 'rel-drive', 'g00-grid', 'The start of a race: "GO!" (release engine).', 'The word GO over the starting grid on Iron Chorus.', 'release'),
    ('gameplay-release-driving', 'rel-drive', 'g02-drive', 'Driving on Iron Chorus with the race HUD (release engine).', 'A kart on Iron Chorus with position, lap, timer, speed and track map on screen.', 'release'),
    ('gameplay-release-pit-advised', 'rel-drive', 'g06-drive', 'HUD: tyre damage with a pit advice (release engine).', 'The race HUD showing a tyre damage notice and the advice to pit with the T key.', 'release'),
    ('ui-pause', 'rel-explore', 'r10-pre-race', 'Pause menu.', 'The pause menu over a race: Resume, Settings, Retry, Track Select, Controls, Main Menu.', 'release'),
    ('ui-championship-hub', 'rel-menus', 'm01-champ-a', 'World Championship hub: five races, twelve drivers, a 3D podium.', 'The Metal Championship screen with a driver card, difficulty, a start button and five race tiles.', 'release'),
    ('ui-driver-select', 'rel-menus3', 'e01-driver-select', 'Driver select: twelve drivers with a 3D preview of driver and kart.', 'A grid of twelve driver portraits with a 3D stage showing the selected driver and kart.', 'release'),
    ('ui-driver-select-jax-monroe', 'rel-menus3', 'e03', 'Driver select: Jax Monroe and the Punk Rock Kart.', 'A 3D preview of Jax Monroe and the Punk Rock Kart on the driver select stage.', 'release'),
    ('ui-racing-career', 'rel-menus3', 'e06-career', 'My Racing Career: points, titles and trophies per difficulty.', 'The career screen with total career points, titles, wins, podiums and trophy slots.', 'release'),
    ('ui-settings-audio', 'rel-menus', 'm08-settings', 'Settings: audio sliders and presets.', 'The settings screen with six categories and audio volume sliders.', 'release'),
    ('ui-podium', 'dev-finish-iron3', 'a1', 'Podium after a finished race (3D stage).', 'A 3D podium with the three best drivers and the result line of the player.', 'dev'),
    ('ui-race-results', 'dev-finish-iron2', 'p1', 'Race results table.', 'The race results table with positions, drivers, karts, times and best laps.', 'dev'),
    ('ui-riff-rewind-offer', 'dev-finish-iron2', 'q7', 'Riff Rewind: the offer to watch race highlights.', 'A panel offering to watch the race highlights with a list of five moments.', 'dev'),
    ('gameplay-riff-rewind-replay', 'dev-finish-iron3', 'a5', 'Riff Rewind: a highlight replay ("Epic overtake").', 'A replay of an overtake with the title Riff Rewind and the highlight name.', 'dev'),
    ('ui-riff-rewind-save', 'dev-finish-iron3', 'a9', 'Riff Rewind: "Save these highlights?".', 'A dialog asking whether to save the highlights, with discard and save options.', 'dev'),
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_line(folder):
    log = BUILD / folder / 'engine.log'
    text = log.read_text(errors='replace') if log.is_file() else ''
    match = re.search(r'RIFF_BUILD version=(\S+) channel=(\S+) .*?build=(\S+) dirty=(\S+)( rc=(\S+))? commit=(\S+)', text)
    return {'version': match[1], 'channel': match[2], 'build_id': match[3], 'dirty': match[4], 'rc': match[6], 'commit': match[7]} if match else None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    shots = []
    for name, track, seed, second, caption, alt in GAMEPLAY:
        folder = 'dev-%s-%d' % (track, seed)
        shots.append(dict(file=name, folder=folder, source='shot-%03d.png' % second, caption=caption, alt=alt, engine='dev', track=TRACK[track], seed=seed, engine_second=second))
    for name, folder, source, caption, alt, engine in OTHER:
        shots.append(dict(file=name, folder=folder, source=source + ('' if source.endswith('.png') else '.png'), caption=caption, alt=alt, engine=engine))
    for item in shots:
        src = BUILD / item['folder'] / item['source']
        dst = OUT / (item['file'] + '.jpg')
        subprocess.run(['magick', str(src), '-resize', '1920x1080', '-quality', '86', '-sampling-factor', '4:2:0', str(dst)], check=True)
        item.update(png_sha256=sha(src), jpg_sha256=sha(dst), jpg_bytes=dst.stat().st_size, size='1920x1080', build=build_line(item['folder']) if item['engine'] == 'dev' else
                    {'bundle': 'dist/beta/0.1.0-alpha.1/linux/RiffRacers', 'version': '0.1.0-alpha.1', 'rc': '1', 'commit': 'dcc468cd0a37', 'dirty': 'false'})
    (OUT.parent / 'shots.json').write_text(json.dumps(shots, indent=1) + '\n')
    lines = ['# ALPHA-09 shotlist', '', 'Generated by `curate.py` from `shots.json`. Real in-game captures only. **release** = release engine of the Alpha candidate bundle (`0.1.0-alpha.1+rc.1`, commit `dcc468cd`, fresh profile, real key presses); **dev** = debug engine of the same game content with developer switches (AI drives the kart), used for the tracks a fresh profile has not unlocked and for the finish flow. No developer overlay is on in any picture.', '',
             '| File | Engine | What it shows | Source (not in Git) |', '|---|---|---|---|']
    for item in shots:
        where = '%s %s' % (item['folder'], item['source']) + (' (%s, seed %s, %ss)' % (item['track'], item['seed'], item['engine_second']) if 'track' in item else '')
        lines.append('| `screenshots/%s.jpg` | %s | %s | %s |' % (item['file'], item['engine'], item['caption'], where))
    (OUT.parent / 'shotlist.generated.md').write_text('\n'.join(lines) + '\n')
    print(len(shots), 'pictures,', sum(i['jpg_bytes'] for i in shots) // 1024, 'KiB')


if __name__ == '__main__':
    main()
