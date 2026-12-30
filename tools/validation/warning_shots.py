#!/usr/bin/env python3
"""Sprint 6 G05: can a hazard's warning be seen at night? One pair of engine pictures per distinct warning build and track, from the road about 30 m before
it: the quiet moment before the telegraph and the last moment before the hazard can hurt. The race clock is held (racing.review_clock), no sound is played.

  python3 tools/validation/warning_shots.py --out DIR [--tracks a,b] [--size 1280x720] [--all] [--weather heavy_snow]      needs ./tools/defold build; runs under Xvfb, private network

Writes DIR/warnings.csv (how many pixels of the warning object's screen window change by more than THRESHOLD in brightness, and the brightest part of the
window before and during the warning), DIR/sheet.png (quiet left, warning right) and the full pictures. It measures a difference, not a judgement: look at
the sheet. Hazard data and timing come from the game's own modules.
"""
import argparse
import csv
import json
import math
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tools/render_audit')]
TRACKS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']
CAMERA, LOOK, FOV, THRESHOLD, AHEAD = (0, 3.2, -6), (0, 1.6, 24), 55, 32, 30.0

# One line of JSON per distinct warning build (the set of animated parts) of each track, with `all` per hazard. A free swing (the Cathedral's bell, no telegraph; Sprint 6 C03-T09) is in when it has a beacon or a patch:
# its quiet moment is the bell at the end of its arc, its warning the last frame before it can hurt.
LUA = r"""
package.path="./?.lua;"..package.path
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local gimmicks=require 'game.core.track.gimmicks'
local query=require 'game.core.track.query'
local prefix=({iron_chorus='game.worlds.metal.'})[arg[1]] or 'game.worlds.metal.'..arg[1]..'.'
local track,life=require(prefix..'track'),require(prefix..'life')
query.prepare(track)
local seen={}
for _,h in ipairs(track.timed_hazards or {}) do
    local parts,names,marker={},{}
    for _,e in ipairs(life) do
        local c=e.environment_animation
        if c and c.hazard==h.id then
            names[#names+1]=e.asset;parts[#parts+1]=e
            if c.glow and (not marker or not marker.environment_animation.glow) then marker=e          -- a hot grate (I01-T10): its warning is the glow on the road, its beacon may stand behind the camera
            elseif c.lamp and not (marker and marker.environment_animation.glow) then marker=e elseif c.shadow and not marker then marker=e end
        end
    end
    table.sort(names)
    local build=table.concat(names,'+')
    if marker and (arg[2]=='all' or not seen[build]) then
        seen[build]=true
        local free=h.kind=='swing' and not h.telegraph
        local start=free and (h.offset or 0)+h.period/4+.05 or h.period-h.telegraph-h.strike-h.extended-h.retract+(h.offset or 0)
        local warning=0
        while warning<h.period and gimmicks.extent(h,start+warning+1/60)<=0 do warning=warning+1/60 end
        local node=h.node
        while (track.points[h.node].distance-track.points[node].distance)%track.length<%AHEAD% do node=(node-2)%#track.points+1 end
        local p=track.points[node]
        print(string.format('{"hazard":"%s","marker":"%s","node":%d,"quiet":%.3f,"warn":%.3f,"kart":[%f,%f,%f,%f],"at":[%f,%f,%f]}',h.id,marker.asset,node,
            (start-.05)%h.period,(start+warning)%h.period,p.x,p.y or 0,p.z,p.yaw,marker.position[1],marker.position[2],marker.position[3]))
    end
end
"""


def camera(case):
    """Eye and target in world metres, from the road node. A fixed camera (game/main/photo.lua without rel): a kart that rolls onto a boost pad must not carry it along."""
    x, y, z, yaw = case['kart']
    return [(x + o[0] * math.cos(yaw) + o[2] * math.sin(yaw), y + o[1], z - o[0] * math.sin(yaw) + o[2] * math.cos(yaw)) for o in (CAMERA, LOOK)]


def project(case, point, width, height):
    """World point -> pixel for that camera."""
    def unit(v):
        length = math.sqrt(sum(c * c for c in v))
        return [c / length for c in v]

    eye, target = camera(case)
    f = unit([b - a for a, b in zip(eye, target)])
    r = unit([-f[2], 0, f[0]])
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    v = [b - a for a, b in zip(eye, point)]
    depth, tangent = sum(a * b for a, b in zip(v, f)), math.tan(math.radians(FOV) / 2)
    return (width / 2 * (1 + sum(a * b for a, b in zip(v, r)) / (depth * tangent * width / height)),
            height / 2 * (1 - sum(a * b for a, b in zip(v, u)) / (depth * tangent)))


def window(case, width, height):
    """The screen rectangle of the warning object: a flat 7 x 7 m patch for a shadow or a grate's glow on the road, a 2 m wide and 3 m high post for a lamp, plus a margin."""
    half, top = (3.5, .3) if 'shadow' in case['marker'] or 'glow' in case['marker'] else (1.0, 3.0)      # a grate's glow layer is a flat patch on the road too
    x, y, z = case['at']
    pixels = [project(case, (x + dx, y + dy, z + dz), width, height) for dx in (-half, half) for dz in (-half, half) for dy in (0, top)]
    across, down = [p[0] for p in pixels], [p[1] for p in pixels]
    left, upper, right, lower = (int(max(0, min(v, width if i % 2 == 0 else height))) for i, v in enumerate((min(across) - 8, min(down) - 8, max(across) + 8, max(down) + 8)))
    return left, upper, right, lower


def shoot(track, name, case, clock, size, out, weather=None):
    """One engine picture through the track photo runner, on the display this process already has."""
    code = ('import sys,os;sys.path.insert(0,%r);import track_photos as t\n'
            "class Here:\n    env={k:v for k,v in os.environ.items() if k!='WAYLAND_DISPLAY'}\n    def __init__(s,*a): pass\n    def close(s): pass\n"
            't.Nested=Here;sys.argv=sys.argv[1:];t.main()') % str(ROOT / 'tools/render_audit')
    eye, target = (','.join('%.3f' % v for v in point) for point in camera(case))
    photo = 'pos=%s;look=%s;fov=%d;freeze=1' % (eye, target, FOV)
    command = [sys.executable, '-B', '-c', code, 'track_photos', '--track', track, '--name', name, '--size', size, '--photo', photo,
               '--review-node', '%d:0:0' % case['node'], '--review-clock', '%.3f' % clock, '--config', 'racing.autoplay=0',
               '--config', 'racing.weather_preset=%s' % weather if weather else 'racing.weather=off',
               '--config', 'racing.graphics_quality=HIGH', '--out', str(out)]
    for _ in range(3):                # the debug engine sometimes aborts while starting
        done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=420)
        if done.returncode == 0:
            return out / (name + '.png')
    raise RuntimeError('%s: no picture after 3 tries\n%s' % (name, done.stderr[-800:]))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True)
    p.add_argument('--tracks', default=','.join(TRACKS))
    p.add_argument('--size', default='1280x720')
    p.add_argument('--all', action='store_true', help='every hazard, not only each warning build once')
    p.add_argument('--weather', help='a weather preset of the game, for example heavy_snow or heavy_rain (default: none)')
    a = p.parse_args()
    width, height = (int(v) for v in a.size.split('x'))
    from dev_lib.common import ensure_private_netns
    ensure_private_netns([sys.executable, '-B', str(Path(__file__).resolve()), *sys.argv[1:]])
    if os.environ.get('WARNING_SHOTS_XVFB') != '1':
        os.environ['WARNING_SHOTS_XVFB'] = '1'
        os.execvp('xvfb-run', ['xvfb-run', '-a', '-s', '-screen 0 %dx%dx24' % (width, height), sys.executable, '-B', str(Path(__file__).resolve()), *sys.argv[1:]])
    from PIL import Image, ImageChops, ImageDraw
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    rows, tiles = [], []
    for track in a.tracks.split(','):
        listing = subprocess.run(['luajit', '-', track, 'all' if a.all else 'builds'], input=LUA.replace('%AHEAD%', str(AHEAD)), cwd=ROOT, capture_output=True, text=True, check=True).stdout
        for case in map(json.loads, listing.splitlines()):
            box = window(case, width, height)
            pictures = [Image.open(shoot(track, '%s-%s-%s' % (track, case['hazard'], label), case, case[label], a.size, out, a.weather)).convert('L') for label in ('quiet', 'warn')]
            quiet, warn = (image.crop(box) for image in pictures)
            changed = sum(ImageChops.difference(quiet, warn).histogram()[THRESHOLD + 1:])

            def bright(image):
                seen, histogram = 0, image.histogram()
                for level in range(255, -1, -1):
                    seen += histogram[level]
                    if seen >= image.width * image.height * .02:
                        return level
            rows.append(dict(track=track, hazard=case['hazard'], marker=case['marker'], changed_pixels=changed,
                             window='%dx%d' % quiet.size, bright_quiet=bright(quiet), bright_warning=bright(warn)))
            print(rows[-1], flush=True)
            tile = Image.new('RGB', (600, 270), 'white')
            for i, label in enumerate(('quiet', 'warn')):
                crop = Image.open(out / ('%s-%s-%s.png' % (track, case['hazard'], label))).convert('RGB').crop(box)
                scale = min(298 / crop.width, 250 / crop.height)
                tile.paste(crop.resize((int(crop.width * scale), int(crop.height * scale)), Image.Resampling.NEAREST), (i * 302, 20))
            ImageDraw.Draw(tile).text((4, 4), '%s %s (%s): quiet | warning' % (track, case['hazard'], case['marker']), fill='black')
            tiles.append(tile)
    with (out / 'warnings.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    sheet = Image.new('RGB', (1204, 270 * ((len(tiles) + 1) // 2)), (128, 128, 128))
    for i, tile in enumerate(tiles):
        sheet.paste(tile, ((i % 2) * 604, (i // 2) * 270))
    sheet.save(out / 'sheet.png')
    print('WARNING SHOTS: %d warning builds, %s' % (len(rows), out))


if __name__ == '__main__':
    main()
