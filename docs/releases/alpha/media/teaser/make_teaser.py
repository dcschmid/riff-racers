#!/usr/bin/env python3
"""Cut the Alpha teaser from real in-game recordings (tools/release/media_capture.py) with ffmpeg. Nothing is uploaded.

    python3 docs/releases/alpha/media/teaser/make_teaser.py [--url TEXT] [--out build/alpha09/teaser]

Inputs: build/alpha09/dev-<track>-731/{video-raw.mkv,game-audio.wav,start.json,video-start.json} (the five tracks, development engine with the AI driving the player's kart,
no developer overlay), the logo `assets/processed/ui/riff-racers-logo.png` and the font `game/ui/fonts/Lato-Bold.ttf` (OFL-1.1).
Sound is the game's own audio of each recording (music, engines, ambience, crowd): the OpenAL wave file is aligned to the video by the two start times, cross-faded and
normalised. The end card shows a link only when `--url` is given (insert it after the owner confirms the page); the default teaser carries no URL.
"""
import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
BUILD = ROOT / 'build/alpha09'
FONT = ROOT / 'game/ui/fonts/Lato-Bold.ttf'
LOGO = ROOT / 'assets/processed/ui/riff-racers-logo.png'
W, H, FPS = 1920, 1080, 60
FADE = 0.35
# (run, label, start in engine seconds, length): picked from the contact sheets of the runs (see shotlist.md)
CLIPS = [
    ('dev-iron_chorus-731', 'IRON CHORUS', 8.0, 6.5),
    ('dev-razorline_riot-731', 'RAZORLINE RIOT', 24.0, 6.5),
    ('dev-cathedral_of_ash-731', 'CATHEDRAL CIRCUIT', 48.0, 6.5),
    ('dev-machine_reign-731', 'THUNDERFORGE', 36.0, 6.5),
    ('dev-frostfire_run-731', 'FROSTFIRE RUN', 36.0, 6.5),
    ('dev-iron_chorus-731', 'IRON CHORUS', 44.0, 6.5),
]


def run(cmd):
    subprocess.run([str(c) for c in cmd], check=True, stderr=subprocess.DEVNULL)


def text(label, size, x, y, color='white', alpha=1.0, box=False):
    safe = label.replace(':', r'\:').replace("'", r"\'")
    frame = ':box=1:boxcolor=black@0.5:boxborderw=14' if box else ':shadowcolor=black@0.7:shadowx=2:shadowy=2'
    return "drawtext=fontfile=%s:text='%s':fontsize=%d:fontcolor=%s@%.2f:x=%s:y=%s%s" % (FONT, safe, size, color, alpha, x, y, frame)


def clip(out, name, label, start, length):
    d = BUILD / name
    v0 = json.loads((d / 'video-start.json').read_text())['video_started']
    e0 = json.loads((d / 'start.json').read_text())['engine_started']
    offset = e0 - v0                                   # the engine started this many seconds after the video recording: video time = engine time + offset
    vt = start + offset
    vf = ','.join(['fps=%d' % FPS, 'scale=%d:%d' % (W, H), 'format=yuv420p', text(label, 50, '(w-tw)/2', '38', box=True), text('ALPHA FOOTAGE  /  EARLY BUILD', 26, '(w-tw)/2', 'h-th-26', alpha=0.9, box=True)])
    run(['ffmpeg', '-y', '-ss', '%.3f' % vt, '-t', '%.3f' % length, '-i', d / 'video-raw.mkv', '-ss', '%.3f' % start, '-t', '%.3f' % length, '-i', d / 'game-audio.wav',
         '-vf', vf, '-af', 'aformat=sample_rates=48000:channel_layouts=stereo', '-c:v', 'mjpeg', '-q:v', '2', '-c:a', 'pcm_s16le', out])


def card(out, lines, length):
    chain = '[1:v]scale=1100:-1[l];[0:v][l]overlay=(W-w)/2:200,format=yuv420p,' + ','.join(text(*ln) for ln in lines) + '[v]'
    run(['ffmpeg', '-y', '-f', 'lavfi', '-i', 'color=c=0x05060f:s=%dx%d:r=%d:d=%.2f' % (W, H, FPS, length), '-i', LOGO, '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
         '-filter_complex', chain, '-map', '[v]', '-map', '2:a', '-t', '%.2f' % length, '-c:v', 'mjpeg', '-q:v', '2', '-c:a', 'pcm_s16le', out])


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', default=str(BUILD / 'teaser'))
    p.add_argument('--url', default='')
    args = p.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    parts = []
    title = out / 'p00-title.mkv'
    card(title, [('PUBLIC ALPHA', 76, '(w-tw)/2', '620', 'white', 1.0), ('Free early build for Linux and Windows', 36, '(w-tw)/2', '730', 'white', 0.85)], 3.5)
    parts.append(title)
    for i, (name, label, start, length) in enumerate(CLIPS, 1):
        path = out / ('p%02d.mkv' % i)
        clip(path, name, label, start, length)
        parts.append(path)
    end_lines = [('FREE ALPHA FOR LINUX AND WINDOWS', 54, '(w-tw)/2', '600', 'white', 1.0), ('BrimFrame', 36, '(w-tw)/2', '690', 'white', 0.85)]
    if args.url: end_lines.append((args.url, 36, '(w-tw)/2', '760', '0x6ee7ff', 1.0))
    end = out / 'p99-end.mkv'
    card(end, end_lines, 4.5)
    parts.append(end)
    # cross-fade the pieces: video xfade, audio acrossfade
    inputs = []
    for part in parts: inputs += ['-i', part]
    lengths = [3.5] + [c[3] for c in CLIPS] + [4.5]
    vgraph, agraph, vlast, alast, acc = [], [], '[0:v]', '[0:a]', lengths[0]
    for i in range(1, len(parts)):
        v, a = '[v%d]' % i, '[a%d]' % i
        vgraph.append('%s[%d:v]xfade=transition=fade:duration=%.2f:offset=%.3f%s' % (vlast, i, FADE, acc - FADE, v))
        agraph.append('%s[%d:a]acrossfade=d=%.2f%s' % (alast, i, FADE, a))
        vlast, alast, acc = v, a, acc + lengths[i] - FADE
    graph = ';'.join(vgraph + agraph) + ';%sloudnorm=I=-16:TP=-1.5:LRA=11[aout]' % alast
    final = out / 'riff-racers-alpha-teaser.mp4'
    run(['ffmpeg', '-y', *inputs, '-filter_complex', graph, '-map', vlast, '-map', '[aout]', '-c:v', 'libopenh264', '-b:v', '14M', '-pix_fmt', 'yuv420p', '-r', str(FPS),
         '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', final])
    info = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,size:stream=codec_name,width,height,r_frame_rate', '-of', 'json', str(final)], capture_output=True, text=True).stdout
    print(info)


if __name__ == '__main__':
    main()
