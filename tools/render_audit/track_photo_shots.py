#!/usr/bin/env python3
"""Shot list and runner of the World 01 (Metal) track screenshots. Every picture is a real frame of the game (track_photos.py / game/main/photo.lua).

  python3 tools/render_audit/track_photo_shots.py --track iron_chorus [--only birdseye,isometric] [--size 1920x1080] [--out DIR] [--list]

Shot kinds: overview (orthographic, straight down), isometric (orthographic, 35-55 degrees), highlight (perspective cameras placed relative to the
racing line, a shortcut or the pit lane). The shots, their camera, weather and the section they show are data in SHOTS below (the README is generated from it).
"""
import argparse, json, math, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import track_frames as tf

WORLD_DIR = Path('/home/danielschmid/Pictures/AI-Generated/Riff-Racers/World-01-Metal')
FOLDERS = {
    'iron_chorus': ('01-Iron-Chorus', 'iron-chorus', 'Iron Chorus'),
    'razorline_riot': ('02-Razorline-Riot', 'razorline-riot', 'Razorline Riot'),
    'cathedral_of_ash': ('03-Into-the-Cathedral', 'into-the-cathedral', 'Into the Cathedral (Cathedral Circuit)'),
    'machine_reign': ('04-Thunderforge', 'thunderforge', 'Thunderforge'),
    'frostfire_run': ('05-Frostfire-Run', 'frostfire-run', 'Frostfire Run'),
}
CATEGORY_DIR = {'overview': '01-Overview', 'isometric': '02-Isometric', 'highlight': '03-Highlights', 'bonus': '03-Highlights'}

# Overview / isometric framing per track: (overview yaw, isometric yaw, isometric pitch). The overview yaw is the direction the picture's top points to.
FRAMING = {
    'iron_chorus': dict(top_yaw=90, iso_yaw=225, iso_pitch=42),
    'razorline_riot': dict(top_yaw=90, iso_yaw=225, iso_pitch=42),
    'cathedral_of_ash': dict(top_yaw=90, iso_yaw=225, iso_pitch=42),
    'machine_reign': dict(top_yaw=90, iso_yaw=225, iso_pitch=42, iso_fixed=(250, 42)),       # the best-scoring diagonal leaves a black corner beyond the ground plate
    'frostfire_run': dict(top_yaw=90, iso_yaw=225, iso_pitch=42),
}


def base_shots(track_id, scale=1.0):
    """Bird's-eye and isometric overviews: the canvas follows the shape of the track (4:3, 3:2 or 16:9 at about one 4K frame of pixels)."""
    data = tf.load(track_id)
    pts = tf.track_points(data)
    fr = FRAMING[track_id]
    shots = []
    size = tf.choose_canvas(pts, fr['top_yaw'], 90, scale)
    spec, quality, info = tf.ortho_frame(pts, size, fr['top_yaw'], 90, margin=0.06)
    shots.append(dict(id='birdseye', category='overview', photo=spec, quality=quality, weather='clear', info=info, size=size,
                      title='Bird\'s-eye overview', section='Complete circuit', perspective='Orthographic, straight down'))
    if fr.get('iso_fixed'):
        yaw, pitch = fr['iso_fixed']
        size = tf.choose_canvas(pts, yaw, pitch, scale)
        spec, quality, info = tf.ortho_frame(pts, size, yaw, pitch, margin=0.04)
    else:
        _, yaw, pitch, size, spec, quality, info, void = tf.best_isometric(data, pts, scale, preferred_yaw=fr['iso_yaw'], preferred_pitch=fr['iso_pitch'])
    shots.append(dict(id='isometric', category='isometric', photo=spec, quality=quality, weather='clear', info=info, size=size,
                      title='Isometric overview', section='Complete circuit', perspective='Orthographic, %d degrees pitch, diagonal (view heading %d degrees)' % (pitch, yaw)))
    # the same circuit from the opposite side: shows what the first view hides behind raised roads, walls and buildings
    rev = tf.best_isometric(data, pts, scale, yaws=range(yaw + 150, yaw + 211, 5), pitches=(pitch,), preferred_yaw=yaw + 180, preferred_pitch=pitch)
    if rev[7] <= 0.05:
        _, ryaw, rpitch, rsize, rspec, rquality, rinfo, _ = rev
        shots.append(dict(id='isometric_reverse', category='isometric', photo=rspec, quality=rquality, weather='clear', info=rinfo, size=rsize,
                          title='Isometric overview, opposite side', section='Complete circuit',
                          perspective='Orthographic, %d degrees pitch, diagonal from the opposite side (view heading %d degrees)' % (rpitch, ryaw % 360)))
    return shots


def shots_for(track_id, scale):
    shots = base_shots(track_id, scale)
    try:
        import track_photo_highlights as hl
        shots += hl.highlights(track_id, tf.load(track_id))
    except ImportError:
        pass
    return shots


def run_shot(track_id, shot, size, out, preview):
    folder, stem, _ = FOLDERS[track_id]
    sub = out / folder / CATEGORY_DIR[shot['category']] if not preview else out
    sub.mkdir(parents=True, exist_ok=True)
    name = '%s-%s' % (stem, shot['id'].replace('_', '-'))
    size = '%dx%d' % shot['size'] if shot.get('size') else size
    cmd = [sys.executable, str(HERE / 'track_photos.py'), '--track', track_id, '--name', name, '--size', size,
           '--photo', shot['photo'], '--out', str(sub)]
    if shot.get('quality'):
        cmd += ['--quality-override', shot['quality']]
    if shot.get('weather'):
        cmd += ['--weather', shot['weather']]
    if shot.get('review_node'):
        cmd += ['--review-node', '%s:%s:%s' % (shot['review_node'], shot.get('review_speed', 20), shot.get('review_lane', 0))]
    for key, flag in (('review_route', '--review-route'), ('review_pit', '--review-pit'), ('review_clock', '--review-clock')):
        if shot.get(key):
            cmd += [flag, str(shot[key])]
    if shot.get('review_speed') and not shot.get('review_node'):
        cmd += ['--review-speed', str(shot['review_speed'])]
    for item in shot.get('config', []):
        cmd += ['--config', item]
    if shot.get('settle'):
        cmd += ['--settle', str(shot['settle'])]
    started = time.monotonic()
    for attempt in range(3):            # the engine now and then dies while it starts in the nested display; a second try is a fresh process
        result = subprocess.run(cmd, cwd=ROOT)
        if result.returncode == 0:
            break
        print('retry %s (attempt %d failed)' % (name, attempt + 1), flush=True)
    print('%s %s (%.0fs)' % ('OK  ' if result.returncode == 0 else 'FAIL', name, time.monotonic() - started), flush=True)
    return result.returncode == 0, sub / (name + '.png')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--track', required=True)
    p.add_argument('--only', default='')
    p.add_argument('--size', default='3840x2160')
    p.add_argument('--out', default=str(WORLD_DIR))
    p.add_argument('--preview', action='store_true', help='write all pictures flat into --out (scratch iterations)')
    p.add_argument('--list', action='store_true')
    p.add_argument('--survey', type=int, default=0, help='scouting: one chase view every N racing-line nodes (with --preview)')
    p.add_argument('--survey-from', type=int, default=1)
    p.add_argument('--candidates', action='store_true', help='also render the scouting candidates, not only the final shots')
    p.add_argument('--contact', default='', help='write a labelled contact sheet of the rendered pictures to this file (with --preview)')
    a = p.parse_args()
    width, height = (int(v) for v in a.size.split('x'))
    shots = shots_for(a.track, width / 3840.0)
    wanted = [s for s in a.only.split(',') if s]
    if a.list:
        for s in shots:
            print(s['id'], s['category'], s['photo'][:140])
        return
    if a.survey:
        import track_photo_highlights as hl
        total = len(tf.load(a.track)['points'])
        shots = [dict(id='survey_n%03d' % n, category='highlight', title='node %d' % n, photo=hl.spec((4, 3.6, -9), (0, 1.0, 12), fov=62, rel=1, freeze=0.4),
                      quality=hl.HIGHLIGHT_QUALITY, weather='clear', review_node=n, review_speed=18, final=True)
                 for n in range(a.survey_from, total, a.survey)]
        wanted = []
    failed, made = [], []
    for shot in shots:
        if wanted and shot['id'] not in wanted:
            continue
        if not wanted and not a.candidates and shot.get('final') is False:
            continue
        ok, path = run_shot(a.track, shot, a.size, Path(a.out), a.preview)
        if not ok:
            failed.append(shot['id'])
        else:
            made.append(path)
    if a.contact and made:
        subprocess.run(['montage', '-label', '%t', '-geometry', '640x360+4+4', '-tile', '3x', '-pointsize', '14', *map(str, made), a.contact], check=False)
    if failed:
        sys.exit('failed: ' + ', '.join(failed))


if __name__ == '__main__':
    main()
