#!/usr/bin/env python3
"""S4-36: the audio formats and the resident cost of the runtime set, in the REAL engine of the project (Defold 1.14.1 debug build), in a scratch project.

Two questions the files alone cannot answer:
  1. DECODER TEST. Which formats does this engine really decode (WAV PCM16, WAV IMA ADPCM, Ogg Vorbis, Ogg Opus)? One mono effect and one stereo piece of music are written in every format, played
     through the engine's mixer, and the level the mixer reports (`sound.get_peak` on the master group) is compared with the level of the reference WAV: a decoder that works gives the same peak (codec error
     of a few tenths of a dB), a decoder that is missing gives an error in the log or silence.
  2. THE RUNTIME SET. Every sound resource the game bundles (the files of audio-runtime-manifest.csv) is put into a collection of its own, loaded through a collection proxy (the time and the
     resident memory of the load are logged), initialised, and played once: the engine must decode every file to the level the file has offline. Run twice: with `sound.stream_enabled = 0` (the project's
     choice) and with 1 (what streaming would change), each built as its own archive, because Defold builds audio differently for streaming.

    .cache/ui-qa/bin/python tools/audio_pipeline/format_bench.py run --out build/s436/bench       # builds both archives, runs both modes, writes <out>/result.json
    .cache/ui-qa/bin/python tools/audio_pipeline/format_bench.py fixture --out build/s436/bench --to tests/fixtures/audio_formats_engine_1_14_1.json

The scratch project lives under build/ and shares nothing with the game: no game file is read for running, no game.project is changed. The engine binary is the game's own debug engine.
"""
import argparse
import csv
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import defold_output  # noqa: E402
BOB = ROOT / '.cache/defold/bob.jar'
ENGINE = ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'
MANIFEST = ROOT / 'docs/engineering/audio-sprint-4/audio-runtime-manifest.csv'
WINDOW_S = 0.5           # the first half second of every file is what the meter must see (the meter looks 0.6 s back from 0.5 s after the start: it includes 0.1 s of the silence before)
MODES = {
    'stream0': {'stream': 0, 'preload': 262144, 'chunk': 262144, 'cache': 4194304, 'pairs': False},      # the project's choice: the runtime set only (memory, load time, every file plays)
    'stream0_pairs': {'stream': 0, 'preload': 262144, 'chunk': 262144, 'cache': 4194304, 'pairs': True},  # every file next to a WAV of its own decode: the engine's decoder against a reference decoder
    'stream0_isolated': {'stream': 0, 'preload': 262144, 'chunk': 262144, 'cache': 4194304, 'pairs': True, 'isolated': True},      # every file in a collection of its own, loaded, played, unloaded: nothing else can sound
    'stream1_project_cache': {'stream': 1, 'preload': 262144, 'chunk': 262144, 'cache': 4194304, 'pairs': False},   # streaming with the project's cache, chunk and preload
}
SFX_SOURCE = 'assets/audio/processed/kart/collision/collision_heavy_1.wav'
MUSIC_SOURCE = 'assets/audio/processed/music/gaf/w01_02_razorline_riot.ogg'
LADDER = [  # name, extension, ffmpeg arguments
    ('wav16', 'wav', ['-c:a', 'pcm_s16le']),
    ('wav_adpcm', 'wav', ['-c:a', 'adpcm_ima_wav']),
    ('vorbis_q4', 'ogg', ['-c:a', 'libvorbis', '-q:a', '4']),
    ('vorbis_q6', 'ogg', ['-c:a', 'libvorbis', '-q:a', '6']),
    ('vorbis_q8', 'ogg', ['-c:a', 'libvorbis', '-q:a', '8']),
    ('opus_64k', 'opus', ['-c:a', 'libopus', '-b:a', '64k']),
    ('opus_96k', 'opus', ['-c:a', 'libopus', '-b:a', '96k']),
]


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


def peak_db(x):
    import numpy as np
    return 20 * math.log10(float(np.abs(x).max()) + 1e-9)


def window_peak(path, seconds=WINDOW_S):
    import soundfile as sf
    x, rate = sf.read(str(path), dtype='float64', always_2d=True)
    return peak_db(x[:int(seconds * rate)])


def write_sound(path, resource):
    path.write_text('sound: "%s"\nlooping: 0\ngroup: "master"\ngain: 1.0\npan: 0.0\nspeed: 1.0\n' % resource)


def prepare(out, mode, skip=(), only=None):
    """The scratch project for one mode: the 132 runtime files, the format ladder, the script, the plan with the offline levels."""
    import soundfile as sf
    if out.exists():
        shutil.rmtree(out)
    (out / 'bench/snd').mkdir(parents=True)
    (out / 'assets/rt').mkdir(parents=True)
    (out / 'assets/ladder').mkdir(parents=True)
    rows = list(csv.DictReader(open(MANIFEST, encoding='utf-8')))
    if only:
        rows = [r for r in rows if any(o in r['source_path'] for o in only)]
    rt_plan = []
    for i, r in enumerate(rows):
        name = '%03d' % i
        shutil.copyfile(ROOT / r['source_path'], out / 'assets/rt' / (name + '.ogg'))
        write_sound(out / ('bench/snd/rt_%s.sound' % name), '/assets/rt/%s.ogg' % name)
        rt_plan.append({'id': 'r' + name, 'kind': 'ogg', 'path': r['source_path'], 'expected_db': round(window_peak(ROOT / r['source_path']), 2), 'bytes': int(r['archive_bytes']), 'class': r['class']})
        if mode.get('pairs'):             # the same audio decoded by the reference decoder (libsndfile), PCM16, the first 4 s: the mixer looks at most a second or two ahead
            x, rate = sf.read(str(ROOT / r['source_path']), dtype='float64', always_2d=True)
            sf.write(str(out / 'assets/rt' / (name + '_ref.wav')), x[:int(4 * rate)], rate, subtype='PCM_16')
            write_sound(out / ('bench/snd/rw_%s.sound' % name), '/assets/rt/%s_ref.wav' % name)
            rt_plan.append({'id': 'w' + name, 'kind': 'wav', 'path': r['source_path'], 'expected_db': None, 'bytes': 0, 'class': r['class']})
    # the ladder: one mono effect, one stereo piece of music (8 s of a real cue), the same audio in every format
    sources = {} if mode.get('no_ladder') else {'sfx': ROOT / SFX_SOURCE, 'music': ROOT / MUSIC_SOURCE}
    ladder_plan = []
    for kind, source in sources.items():
        reference = out / 'assets/ladder' / ('%s_wav16.wav' % kind)
        run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(source), '-t', '8', '-ar', '44100', '-c:a', 'pcm_s16le', str(reference)])
        expected = round(window_peak(reference), 2)
        for name, ext, args in LADDER:
            if name in skip:
                continue
            target = out / 'assets/ladder' / ('%s_%s.%s' % (kind, name, ext))
            if name != 'wav16':
                run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(reference), *args, str(target)])
            item = '%s_%s' % (kind, name)
            write_sound(out / ('bench/snd/l_%s.sound' % item), '/assets/ladder/%s' % target.name)
            ladder_plan.append({'id': 'l_' + item, 'kind': kind, 'format': name, 'bytes': target.stat().st_size, 'expected_db': expected})
    (out / 'plan_rt.json').write_text(json.dumps(rt_plan, indent=1))
    (out / 'plan_ladder.json').write_text(json.dumps(ladder_plan, indent=1))

    iso = mode.get('isolated')
    def lua_list(plan, extra=''):
        return 'return {\n' + ''.join('  {id="%s"%s},\n' % (p['id'], extra % p['id'] if extra else '') for p in plan) + '}\n'
    lua_ladder = ladder_plan + (rt_plan if iso else [])
    (out / 'bench/plan_rt.lua').write_text(lua_list([] if iso else rt_plan))
    (out / 'bench/plan_ladder.lua').write_text(lua_list(lua_ladder, ', proxy="p_%s"'))
    # the runtime set: one collection of 132 sound components; the ladder: one collection per format, so a format the engine cannot create does not take the others down
    components = '' if iso else ''.join('components {\n  id: "%s"\n  component: "/bench/snd/%s_%s.sound"\n}\n' % (p['id'], 'rt' if p['kind'] == 'ogg' else 'rw', p['id'][1:]) for p in rt_plan)
    (out / 'bench/rt.go').write_text(components)
    (out / 'bench/rt.collection').write_text('name: "audio"\nscale_along_z: 0\ninstances {\n  id: "rt"\n  prototype: "/bench/rt.go"\n}\n')
    (out / 'bench/rt.collectionproxy').write_text('collection: "/bench/rt.collection"\nexclude: false\n')
    proxies = 'components {\n  id: "script"\n  component: "/bench/bench.script"\n}\ncomponents {\n  id: "audio"\n  component: "/bench/rt.collectionproxy"\n}\n'
    for p in lua_ladder:
        sound_file = p['id'] if p['id'].startswith('l_') else ('rt_%s' if p['kind'] == 'ogg' else 'rw_%s') % p['id'][1:]
        (out / ('bench/lad_%s.go' % p['id'])).write_text('components {\n  id: "%s"\n  component: "/bench/snd/%s.sound"\n}\n' % (p['id'], sound_file))
        (out / ('bench/lad_%s.collection' % p['id'])).write_text('name: "%s"\nscale_along_z: 0\ninstances {\n  id: "rt"\n  prototype: "/bench/lad_%s.go"\n}\n' % (p['id'], p['id']))
        (out / ('bench/lad_%s.collectionproxy' % p['id'])).write_text('collection: "/bench/lad_%s.collection"\nexclude: false\n' % p['id'])
        proxies += 'components {\n  id: "p_%s"\n  component: "/bench/lad_%s.collectionproxy"\n}\n' % (p['id'], p['id'])
    (out / 'bench/main.go').write_text(proxies)
    (out / 'bench/main.collection').write_text('name: "main"\nscale_along_z: 0\ninstances {\n  id: "main"\n  prototype: "/bench/main.go"\n}\n')
    (out / 'bench/bench.script').write_text(SCRIPT)
    (out / 'game.project').write_text('[project]\ntitle = audio bench\n\n[bootstrap]\nmain_collection = /bench/main.collectionc\n\n[display]\nwidth = 320\nheight = 180\n\n[input]\ngame_binding = /builtins/input/all.input_bindingc\ngamepads = /builtins/input/default.gamepadsc\n\n'
                                      '[sound]\nstream_enabled = %d\nstream_cache_size = %d\nstream_preload_size = %d\nstream_chunk_size = %d\nuse_linear_gain = 1\n'
                                      'max_component_count = 512\nmax_sound_instances = 48\nmax_sound_data = 300\n\n[collection_proxy]\nmax_count = 400\n' % (mode['stream'], mode['cache'], mode['preload'], mode['chunk']))


SCRIPT = r'''-- S4-36 audio bench (generated by tools/audio_pipeline/format_bench.py): the format ladder (one collection per format), then the runtime set, through the real mixer.
local ladder = require "bench.plan_ladder"
local rt = require "bench.plan_rt"
local WINDOW = 0.6
local READ_AT, GAP, LOAD_TIMEOUT = 0.5, 0.45, 4.0

local function memory()
    local f = io.open("/proc/self/status", "r")
    if not f then return 0, 0 end
    local text = f:read("*a")
    f:close()
    return tonumber(text:match("VmRSS:%s*(%d+)")) or 0, tonumber(text:match("VmHWM:%s*(%d+)")) or 0
end

local function say(fmt, ...) print("BENCH " .. string.format(fmt, ...)) end

function init(self)
    self.t, self.stream = 0, sys.get_config_int("sound.stream_enabled", -1)
    local rss, hwm = memory()
    say("START stream=%d rss_kb=%d hwm_kb=%d", self.stream, rss, hwm)
    self.phase, self.index, self.step, self.at = "ladder", 1, "load", 0.5
end

function on_message(self, message_id, message, sender)
    if message_id ~= hash("proxy_loaded") then return end
    msg.post(sender, "init")
    msg.post(sender, "enable")
    if self.phase == "ladder" and self.step == "wait_loaded" then
        self.step, self.at = "play", self.t + 0.2
    elseif self.phase == "rt_load" then
        local rss, hwm = memory()
        say("RT_LOADED seconds=%.4f rss_kb=%d hwm_kb=%d files=%d", socket.gettime() - self.mark, rss, hwm, #rt)
        self.rss_loaded = rss
        self.phase, self.index, self.step, self.at = "rt", 1, "start", self.t + 1.0
    end
end

local function read(self, kind)
    local pl, pr = sound.get_peak(hash("master"), WINDOW)
    local ml, mr = sound.get_rms(hash("master"), WINDOW)
    local rss = memory()
    say("%s id=%s peak_l=%.6f peak_r=%.6f rms_l=%.6f rms_r=%.6f rss_kb=%d", kind, self.item.id, pl or -1, pr or -1, ml or -1, mr or -1, rss)
end

function update(self, dt)
    self.t = self.t + dt
    if self.t < self.at then return end
    if self.phase == "ladder" then
        local item = ladder[self.index]
        if not item then
            self.phase, self.at = "rt_wait", self.t + 1.0
            return
        end
        self.item = item
        if self.step == "load" then
            msg.post("#" .. item.proxy, "load")
            self.step, self.at = "wait_loaded", self.t + LOAD_TIMEOUT
        elseif self.step == "wait_loaded" then          -- the proxy never reported: the engine could not create the collection (its log says why)
            say("LADDER_FAIL id=%s", item.id)
            self.step, self.at = "next", self.t + 0.2
        elseif self.step == "play" then
            self.url = item.id .. ":/rt#" .. item.id
            sound.play(self.url, {gain = 1})
            self.step, self.at = "read", self.t + READ_AT
        elseif self.step == "read" then
            read(self, "LADDER")
            sound.stop(self.url)
            msg.post("#" .. item.proxy, "disable")
            msg.post("#" .. item.proxy, "final")
            msg.post("#" .. item.proxy, "unload")
            self.step, self.at = "next", self.t + 0.4
        elseif self.step == "next" then
            self.index, self.step, self.at = self.index + 1, "load", self.t + 0.1
        end
    elseif self.phase == "rt_unloaded" then
        local rss, hwm = memory()
        say("RT_UNLOADED rss_kb=%d hwm_kb=%d", rss, hwm)
        say("DONE")
        sys.exit(0)
    elseif self.phase == "rt_wait" then
        local rss = memory()
        say("RT_BEGIN rss_kb=%d", rss)
        self.mark, self.phase = socket.gettime(), "rt_load"
        msg.post("#audio", "load")
    elseif self.phase == "rt" then
        if self.step == "start" then
            local item = rt[self.index]
            if not item then
                local rss, hwm = memory()
                say("RT_DONE rss_kb=%d hwm_kb=%d rss_after_load_kb=%d", rss, hwm, self.rss_loaded or 0)
                msg.post("#audio", "disable")
                msg.post("#audio", "final")
                msg.post("#audio", "unload")
                self.phase, self.at = "rt_unloaded", self.t + 2.0
                return
            end
            self.item, self.url = item, "audio:/rt#" .. item.id
            say("AT id=%s t=%.4f", item.id, socket.gettime())
            sound.play(self.url, {gain = 1})
            self.step, self.at = "read", self.t + READ_AT
        elseif self.step == "read" then
            read(self, "RT")
            sound.stop(self.url)
            self.index, self.step, self.at = self.index + 1, "start", self.t + GAP
        end
    end
end
'''


def build(out):
    result = subprocess.run(['java', '-jar', str(BOB), '--root', str(out), '--platform', 'x86_64-linux', '--variant', 'debug', 'build'], cwd=out, capture_output=True, text=True)
    (out / 'bob.log').write_text(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError('bob failed, see %s/bob.log:\n%s' % (out, '\n'.join((result.stdout + result.stderr).splitlines()[-15:])))


def launch(out, timeout=420, record=False):
    sys.path.insert(0, str(ROOT / 'tools'))
    env = {**os.environ, 'ALSOFT_DRIVERS': 'null', 'LP_NUM_THREADS': '2'}
    if record:
        conf = out / 'alsoft.conf'
        conf.write_text('[general]\ndrivers=wave\n[wave]\nfile=%s\n' % (out / 'output.wav'))
        env.update({'ALSOFT_DRIVERS': 'wave', 'ALSOFT_CONF': str(conf)})
    cmd = ['xvfb-run', '-a', '-s', '-screen 0 640x360x24', str(ENGINE), '--config=display.fullscreen=0', str(out / 'build/default/game.projectc')]
    log = out / 'engine.log'
    started = time.time()
    with log.open('w') as stream:
        proc = subprocess.Popen(cmd, stdout=stream, stderr=subprocess.STDOUT, env=env, cwd=ROOT, start_new_session=True)
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(os.getpgid(proc.pid), 15)
            proc.wait(timeout=10)
    return log.read_text(errors='replace'), time.time() - started


def parse(text):
    out = {'ladder': {}, 'rt': {}, 'errors': [l.strip() for l in text.splitlines() if re.search(r'ERROR|WARNING:.*(sound|audio|vorbis|opus|wav)|decoder', l, re.I) and 'BENCH' not in l]}
    for line in text.splitlines():
        m = re.search(r'BENCH (\w+) (.*)$', line)
        if not m:
            continue
        kind, rest = m.groups()
        fields = dict(re.findall(r'(\w+)=(\S+)', rest))
        if kind == 'AT':
            out.setdefault('at', {})[fields['id']] = float(fields['t'])
        elif kind == 'LADDER_FAIL':
            out.setdefault('ladder_fail', []).append(fields['id'])
        elif kind in ('LADDER', 'RT') and 'id' in fields:
            out['ladder' if kind == 'LADDER' else 'rt'][fields['id']] = {k: float(v) for k, v in fields.items() if k != 'id'}
        else:
            out[kind.lower()] = {k: float(v) for k, v in fields.items()}
    out['done'] = 'BENCH DONE' in text
    return out


def level_db(linear):
    return 20 * math.log10(linear) if linear > 0 else -200.0


def analyse(out, parsed):
    """Engine level against the offline level of the same excerpt. The unit of the meter is calibrated on the reference WAVs (linear -> dB offset), so only the decoder's output is judged."""
    ladder_plan = json.loads((out / 'plan_ladder.json').read_text())
    rt_plan = json.loads((out / 'plan_rt.json').read_text())
    refs = [level_db(max(parsed['ladder'][p['id']]['peak_l'], parsed['ladder'][p['id']]['peak_r'])) - p['expected_db'] for p in ladder_plan if p['format'] == 'wav16' and p['id'] in parsed['ladder']]
    offset = sum(refs) / len(refs) if refs else 0.0
    ladder = []
    for p in ladder_plan:
        got = parsed['ladder'].get(p['id'])
        level = level_db(max(got['peak_l'], got['peak_r'])) - offset if got else None
        ladder.append({**p, 'played': got is not None, 'engine_db': None if level is None else round(level, 2), 'error_db': None if level is None else round(level - p['expected_db'], 2)})
    rt = []
    source = parsed['ladder'] if any(k.startswith(('r0', 'w0')) for k in parsed['ladder']) else parsed['rt']
    for p in rt_plan:
        if p['kind'] == 'wav':
            continue
        got = source.get(p['id'])
        level = level_db(max(got['peak_l'], got['peak_r'])) - offset if got else None
        row = {'path': p['path'], 'class': p['class'], 'bytes': p['bytes'], 'expected_db': p['expected_db'], 'engine_db': None if level is None else round(level, 2)}
        reference = source.get('w' + p['id'][1:])
        if reference is not None and got is not None:
            ref_level = level_db(max(reference['peak_l'], reference['peak_r'])) - offset
            row['reference_db'] = round(ref_level, 2)
            row['vs_reference_db'] = round(level - ref_level, 2)
            row['rms_vs_reference_db'] = round(level_db(max(got['rms_l'], got['rms_r'])) - level_db(max(reference['rms_l'], reference['rms_r'])), 2)
        rt.append(row)
    return {'meter_offset_db': round(offset, 2), 'ladder': ladder, 'rt': rt}


def bench(out, only=None):
    results = json.loads((out / 'result.json').read_text()) if (out / 'result.json').exists() and only else {}
    for name, mode in MODES.items():
        if only and name not in only:
            continue
        folder = out / name
        skipped = []
        prepare(folder, mode)
        try:
            build(folder)
        except RuntimeError as error:                 # a format the builder of this Defold version refuses is a result, not a crash: rebuild without it
            if 'opus' not in str(error).lower() and 'opus' not in (folder / 'bob.log').read_text().lower():
                raise
            skipped = ['opus_64k', 'opus_96k']
            prepare(folder, mode, skip=skipped)
            build(folder)
        text, seconds = launch(folder, timeout=900 if mode.get('isolated') else 600 if mode.get('pairs') else (420 if mode['stream'] == 0 else 240))
        parsed = parse(text)
        analysis = analyse(folder, parsed) if parsed['done'] else None
        counts = {}
        for line in parsed['errors']:
            counts[re.sub(r'\d+', 'N', line)[:120]] = counts.get(re.sub(r'\d+', 'N', line)[:120], 0) + 1
        results[name] = {'mode': mode, 'skipped_formats': skipped, 'archive_bytes': defold_output.size(folder / 'build/default'), 'seconds': round(seconds, 1), 'done': parsed['done'],
                         'error_kinds': counts, 'rt_items_played': len(parsed['rt']), 'start': parsed.get('start'), 'rt_begin': parsed.get('rt_begin'), 'rt_loaded': parsed.get('rt_loaded'),
                         'rt_done': parsed.get('rt_done'), 'rt_unloaded': parsed.get('rt_unloaded'), 'ladder_fail': parsed.get('ladder_fail', []), 'analysis': analysis}
        print('%s: done=%s, %.0f s, %d runtime items played, error kinds %s' % (name, parsed['done'], seconds, len(parsed['rt']), list(counts.values())), flush=True)
    (out / 'result.json').write_text(json.dumps(results, indent=1))
    return results


def recorded_groups(rec, rate):
    """The sounds in a recording of the wave backend: runs of non-zero samples separated by 0.15 s or more of exact zeros (the engine writes exact zeros when nothing plays)."""
    import numpy as np
    idx = np.flatnonzero(np.abs(rec).max(axis=1) > 0)
    cuts = np.flatnonzero(np.diff(idx) > int(0.15 * rate))
    starts = [int(idx[0])] + [int(idx[c + 1]) for c in cuts]
    ends = [int(idx[c]) + 1 for c in cuts] + [int(idx[-1]) + 1]
    return list(zip(starts, ends))


def compare_recording(folder, seconds=0.4):
    """THE DECODER TEST OF THE RUNTIME SET, on samples. The script played every file as Ogg Vorbis and, right after it, a WAV of the reference decode (libsndfile) of the same file, through the same mixer,
    the same resampler (44.1 -> 48 kHz) and the same pan: the two recorded sounds differ only by the engine's decoder. Their signal-to-error ratio (best of +-2 ms of shift) is the number: a decoder that is
    right gives the codec's own precision (40 dB and more), a decoder that is wrong gives noise. The correlation with the offline decode is kept as information: it is low for noise-like files because the
    engine's resampler is not the offline one, and it is the same for the Ogg and for the WAV."""
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly, correlate
    rec, rate = sf.read(str(folder / 'output.wav'), dtype='float64', always_2d=True)
    plan = json.loads((folder / 'plan_rt.json').read_text())
    groups = recorded_groups(rec, rate)
    rows = []
    n = int(seconds * rate)
    for k in range(0, min(len(plan), len(groups)) - 1, 2):
        ogg, wav = plan[k], plan[k + 1]
        if ogg['kind'] != 'ogg' or wav['kind'] != 'wav':
            raise RuntimeError('the plan is not made of Ogg/WAV pairs')
        a, b = rec[groups[k][0]:groups[k][0] + n], rec[groups[k + 1][0]:groups[k + 1][0] + n]
        m = min(len(a), len(b))
        a, b = a[:m], b[:m]
        best = (-1e9, 0)
        for shift in range(-96, 97):
            x, y = (a[shift:], b[:m - shift]) if shift >= 0 else (a[:m + shift], b[-shift:])
            err = x - y
            snr = 10 * math.log10((np.sum(x ** 2) + 1e-18) / (np.sum(err ** 2) + 1e-18))
            if snr > best[0]:
                best = (snr, shift)
        x, r = sf.read(str(ROOT / ogg['path']), dtype='float64', always_2d=True)
        ref = resample_poly(x[:int(1.0 * r)], 160, 147, axis=0)[:n]
        window = rec[max(0, groups[k][0] - int(0.12 * rate)):groups[k][0] + int(0.12 * rate) + len(ref)]
        corr_best = 0.0
        for c in range(window.shape[1]):
            r_ch = ref[:, min(c, ref.shape[1] - 1)]
            if len(window) >= len(r_ch) and float(np.dot(r_ch, r_ch)) > 1e-12:
                lag = int(np.argmax(np.abs(correlate(window[:, c], r_ch, mode='valid'))))
                seg = window[lag:lag + len(r_ch), c]
                if np.std(seg) > 0:
                    corr_best = max(corr_best, abs(float(np.corrcoef(seg, r_ch)[0, 1])))
        rows.append({'path': ogg['path'], 'class': ogg['class'], 'pair_snr_db': round(best[0], 1), 'pair_shift_samples': best[1], 'offline_correlation': round(corr_best, 3)})
    return rows, len(groups), len(plan)


def record(out, only):
    folder = out
    mode = {**MODES['stream0_pairs'], 'no_ladder': True}
    prepare(folder, mode, only=only)
    build(folder)
    text, seconds = launch(folder, timeout=600, record=True)
    parsed = parse(text)
    if not parsed['done']:
        print('the recording run did not finish')
        return 1
    return summarize_recording(folder)


def summarize_recording(folder):
    rows, groups, items = compare_recording(folder)
    snrs = sorted(r['pair_snr_db'] for r in rows)
    summary = {'sounds_in_recording': groups, 'items_played': items, 'files_compared': len(rows), 'pair_snr_db_min': snrs[0], 'pair_snr_db_median': snrs[len(snrs) // 2], 'pair_snr_db_max': snrs[-1],
               'files_below_40_db': [r['path'] for r in rows if r['pair_snr_db'] < 40], 'worst': sorted(rows, key=lambda r: r['pair_snr_db'])[:8]}
    (folder / 'record.json').write_text(json.dumps({**summary, 'rows': rows}, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != 'worst'}))
    for r in summary['worst']:
        print('pair snr %5.1f dB  shift %4d  offline corr %.3f  %s' % (r['pair_snr_db'], r['pair_shift_samples'], r['offline_correlation'], r['path'][19:]))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('action', choices=('run', 'fixture', 'prepare', 'record', 'analyze-recording'))
    ap.add_argument('--out', default='build/s436/bench')
    ap.add_argument('--to')
    ap.add_argument('--recording', default='build/s436/rec3')
    ap.add_argument('--mode', action='append')
    ap.add_argument('--only', help='comma separated parts of source paths: a small run')
    ap.add_argument('--record', action='store_true', help='record the mix with the wave backend and compare it with the offline decode')
    args = ap.parse_args()
    out = (ROOT / args.out).resolve()
    if not out.is_relative_to(ROOT / 'build'):
        raise SystemExit('the scratch project must live beneath build/')
    if args.action == 'analyze-recording':
        return summarize_recording(out)
    if args.action == 'record':
        return record(out, args.only.split(',') if args.only else None)
    if args.action == 'prepare':
        prepare(out, MODES[(args.mode or ['stream0'])[0]])
        return 0
    if args.action == 'run':
        results = bench(out, args.mode)
        return 0 if results.get('stream0', {}).get('done') else 1
    results = json.loads((out / 'result.json').read_text())
    keep = {k: results[k] for k in ('stream0', 'stream1_project_cache')}
    for run in keep.values():          # the meter's per-file readings of the Ogg items are not a decoder test (they disagree with the samples for 17 files); only the ladder (clean, one format per collection) is kept
        if run.get('analysis'):
            run['analysis'].pop('rt', None)
    recording = json.loads((Path(args.recording) / 'record.json').read_text())
    Path(args.to).write_text(json.dumps({'schema': 'rr-audio-formats-engine/1', 'engine': 'Defold 1.14.1 (debug)', **keep, 'recording': recording}, indent=1, sort_keys=True) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
