#!/usr/bin/env python3
"""S4-11: an engine-only reference of the player's engine, rendered offline from a recorded real-engine lap (tests/fixtures/audio_drive_state_engine_iron_chorus.csv).

What it does: replays the recorded kart state (20 Hz rows, interpolated to the engine's 60 Hz step) through the REAL game/core/audio/engine.lua (any version: --engine takes a file,
e.g. an older one from `git show`), collects the per-frame gain and pitch of the two layers, and renders the two loop assets with exactly those controls into a WAV.

What it is NOT: it is not a recording of the game. Defold/OpenAL mixing, the sfx/master group gains and the other sounds are not in it; the model plays each loop at the commanded speed
(`pitch`) with the commanded gain, gains interpolated linearly between the 60 Hz frames. The point is a clean, reproducible engine-only file for a listening comparison (before/after) and
numbers about the control curves. The listening verdict is the owner's.

usage: engine_reference.py OUTPUT_DIR [--engine PATH] [--fixture CSV] [--intro 1.5] [--name before|after]
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402

LOOPS = {'low': ('assets/audio/processed/kart/engine/engine_low.ogg', .6), 'high': ('assets/audio/processed/kart/engine/engine_high.ogg', .55)}
SAMPLE_RATE = 44100
STEP = 60                      # the engine step the game runs at
PITCH_SCALE = {'low': 1.0, 'high': .96}
MEAN_VARIATION = .98           # registry gain_min .96 .. gain_max 1.0

LUA = r'''
package.path='./?.lua;'..package.path
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local active,serial={},0
package.loaded["game.core.audio.service"]={voices={active=active},
    start_loop=function() serial=serial+1;local h={serial=serial};active[serial]=h;return h end,stop_loop=function(h) if h then active[h.serial]=nil end end,
    set_loop_gain=function() end,set_loop_pitch=function() end,set_loop_pan=function() end}
local engine=assert(loadfile(ENGINE_FILE))()
local profile=assert(require("game.content.audio.engines")[PROFILE],"unknown engine profile "..PROFILE)
local kart={speed=0,throttle=0,boost_time=0,grounded=true,x=0,z=0,yaw=0}
local session={karts={kart},profiles={{tuning={maximum_speed=25},handling={speed_multiplier=1}}},entries={},mode="race"}
local state={id=1,profile=profile,speed=0,throttle=0,low=0,high=0,pitch=1,opponents={},candidates={},candidate_cache={},selected={},frame=0,starts=0,lost=0,failed=0,wait=0}
local DT=1/60
local function emit(t) engine.step(state,session,DT);print(string.format("C %.5f %.6f %.6f %.6f %.5f",t,state.low,state.high,state.pitch,state.rev or 0)) end
local t=0
if INTRO>0 then                       -- the intro of game/core/race/intro.lua: the karts idle, the rev rises on a quarter sine and is cut when the intro ends
    local frames=math.floor(INTRO*60)
    session.intro={rev=0,finished=false}
    for i=1,frames do session.intro.rev=math.sin((i/frames)*math.pi*.5);emit(t);t=t+DT end
    session.intro={rev=0,finished=true}
end
local rows={}
for line in io.lines(FIXTURE) do
    if line:sub(1,1)~="#" and not line:match("^t,") then local f={};for v in line:gmatch("[^,]+") do f[#f+1]=v end;rows[#rows+1]=f end
end
for i=1,#rows do
    local a,b=rows[i],rows[math.min(i+1,#rows)]
    for j=0,2 do
        local w=j/3
        kart.speed=tonumber(a[9])+(tonumber(b[9])-tonumber(a[9]))*w
        kart.throttle=tonumber(a[10])+(tonumber(b[10])-tonumber(a[10]))*w
        kart.boost_time=tonumber(a[18])
        kart.grounded=a[12]=="1"
        emit(t);t=t+DT
    end
end
'''


def control_curves(engine_file, fixture, intro, profile='standard'):
    source = (lua_suite.PRELUDE + f"ENGINE_FILE={json.dumps(str(engine_file))}\nFIXTURE={json.dumps(str(fixture))}\nINTRO={intro}\nPROFILE={json.dumps(profile)}\n" + LUA)
    code, output, _ = lua_suite.run_source(source)
    if code != 0:
        raise RuntimeError('control curves failed: ' + output[-1500:])
    rows = [line.split()[1:] for line in output.splitlines() if line.startswith('C ')]
    return np.array(rows, dtype=float)


def render(curves, chunk=1 << 19):
    """Render in blocks (the play position of each loop is carried over): a 262 s lap would otherwise need several GB of temporaries."""
    t, low, high, pitch = curves[:, 0], curves[:, 1], curves[:, 2], curves[:, 3]
    frames = len(t)
    n = int(frames / STEP * SAMPLE_RATE)
    out = np.zeros(n)
    index = np.arange(frames)
    for name, gains in (('low', low), ('high', high)):
        path, base = LOOPS[name]
        loop, rate = sf.read(ROOT / path)
        if loop.ndim > 1:
            loop = loop.mean(axis=1)
        if rate != SAMPLE_RATE:
            raise RuntimeError(f'{path}: unexpected sample rate {rate}')
        position = 0.0
        for start in range(0, n, chunk):
            stop = min(n, start + chunk)
            clock = np.arange(start, stop) / SAMPLE_RATE * STEP
            speed = np.interp(clock, index, pitch) * PITCH_SCALE[name]
            gain = np.interp(clock, index, gains) * base * MEAN_VARIATION
            phase = position + np.cumsum(speed)
            position = float(phase[-1] % len(loop))
            phase %= len(loop)
            i0 = phase.astype(np.int64)
            frac = phase - i0
            out[start:stop] += (loop[i0] * (1 - frac) + loop[(i0 + 1) % len(loop)] * frac) * gain
    return out


def stats(curves, audio):
    steps = np.abs(np.diff(curves[:, 1:4], axis=0))
    peak = float(np.abs(audio).max())
    rms = float(np.sqrt((audio ** 2).mean()))
    return {
        'frames': int(len(curves)), 'seconds': round(len(curves) / STEP, 2),
        'pitch_min': round(float(curves[:, 3].min()), 4), 'pitch_max': round(float(curves[:, 3].max()), 4),
        'low_max': round(float(curves[:, 1].max()), 4), 'high_max': round(float(curves[:, 2].max()), 4),
        'max_step_per_frame': {'low': round(float(steps[:, 0].max()), 4), 'high': round(float(steps[:, 1].max()), 4), 'pitch': round(float(steps[:, 2].max()), 4)},
        'frames_with_pitch_step_over_0.04': int((steps[:, 2] > .04).sum()),
        'frames_with_gain_step_over_0.06': int(((steps[:, 0] > .06) | (steps[:, 1] > .06)).sum()),
        'peak_dbfs': round(20 * np.log10(max(peak, 1e-12)), 2), 'rms_dbfs': round(20 * np.log10(max(rms, 1e-12)), 2),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('output')
    parser.add_argument('--engine', default=str(ROOT / 'game/core/audio/engine.lua'))
    parser.add_argument('--fixture', default=str(ROOT / 'tests/fixtures/audio_drive_state_engine_iron_chorus.csv'))
    parser.add_argument('--intro', type=float, default=1.5, help='seconds of the synthetic grid rev before the countdown (0 = none)')
    parser.add_argument('--name', default='after')
    parser.add_argument('--profile', default='standard', help='engine profile of game/content/audio/engines.json')
    parser.add_argument('--seconds', type=float, default=0, help='render only the first N seconds of the controls (0 = all)')
    args = parser.parse_args(argv)
    curves = control_curves(Path(args.engine), Path(args.fixture), args.intro, args.profile)
    if args.seconds > 0:
        curves = curves[:int(args.seconds * STEP)]
    audio = render(curves)
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    wav = out / f'engine-reference-{args.name}.wav'
    sf.write(wav, audio, SAMPLE_RATE, subtype='PCM_16')
    info = stats(curves, audio)
    info.update({'name': args.name, 'engine': str(Path(args.engine).relative_to(ROOT)) if Path(args.engine).is_relative_to(ROOT) else args.engine, 'fixture': Path(args.fixture).name, 'profile': args.profile,
                 'intro_seconds': args.intro, 'wav_sha256': hashlib.sha256(wav.read_bytes()).hexdigest()})
    (out / f'engine-reference-{args.name}.json').write_text(json.dumps(info, indent=2) + '\n')
    np.savetxt(out / f'engine-reference-{args.name}-controls.csv', curves, delimiter=',', header='t,low,high,pitch,rev', comments='', fmt='%.6f')
    print(json.dumps(info))
    return info


if __name__ == '__main__':
    main()
