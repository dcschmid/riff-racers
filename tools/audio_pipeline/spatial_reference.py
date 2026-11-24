#!/usr/bin/env python3
"""S4-13: a STEREO listening reference of the rival engines, for headphones. The real game/core/audio/engine.lua (any version, --engine) is stepped with a scripted or recorded scene on a real
session; what it commands for each rival loop (gain, pitch, pan per 60 Hz frame) is rendered with the `engine_opponent` loop asset through the sound system's constant-power pan law
(Defold 1.14.1 sound.cpp: left = cos, right = sin of (pan + 1) / 2 x 90 degrees).

It is a model, not a recording of the game: no Defold mixer, no other sounds, and the player's own engine is left out (it is centred and unchanged). The point is a clean file in which the
rivals move: before S4-13 (--engine of the older commit: the pan used the kart's x axis, which is the screen's LEFT) against after.

scenes
  overtake  a rival 6 m to the screen's right closes in from 30 m behind (8 m/s faster), passes, and cuts across to the screen's left 20 m ahead (the camera looks along the kart)
  spin      the camera turns all the way round in 6 s while a rival drives 15 m ahead and 6 m to the screen's right
  field     the twelve-driver stress test of S4-15 (game/main/field_probe.lua) with the kart standing: grid block, streams of passing rivals, a weaving pair, a burst, nobody
  real      the recorded real lap (tests/fixtures/audio_listener_engine_iron_chorus.csv): the real chase camera and the real rivals in earshot, 60 s

usage: spatial_reference.py OUTPUT_DIR --scene overtake|spin|real [--engine PATH] [--name before|after] [--gain-db N]
(The rivals are quiet by design; --gain-db lifts the whole file for listening, use the SAME value for before and after.)
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import lua_suite  # noqa: E402

RATE = 44100
STEP = 60
LOOP = ROOT / 'assets/audio/processed/kart/engine/engine_opponent.ogg'
BASE_GAIN = .112 * .98            # registry gain of engine_opponent x mean of gain_min/gain_max

LUA = r'''
package.path='./?.lua;'..package.path
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local stub={voices={active={}},serial=0}
function stub.start_loop(id,owner) stub.serial=stub.serial+1;local h={serial=stub.serial,id=id,owner=owner,gain=0,pitch=1,pan=0};stub.voices.active[h.serial]=h;return h end
function stub.stop_loop(h) if h then stub.voices.active[h.serial]=nil end end
function stub.set_loop_gain(h,v) if h then h.gain=v end end
function stub.set_loop_pitch(h,v) if h then h.pitch=v end end
function stub.set_loop_pan(h,v) if h then h.pan=v end end
package.loaded["game.core.audio.service"]=stub
local engine=assert(loadfile(ENGINE_FILE))()
local L=require "game.core.audio.listener"
local function orientation(heading)
    local fx,fz=math.sin(heading),math.cos(heading)
    local rx,rz=-fz,fx
    local m={{rx,0,-fx},{0,1,0},{rz,0,-fz}}
    local trace=m[1][1]+m[2][2]+m[3][3]
    if trace>0 then local s=math.sqrt(trace+1)*2;return {w=s/4,x=(m[3][2]-m[2][3])/s,y=(m[1][3]-m[3][1])/s,z=(m[2][1]-m[1][2])/s} end
    if m[1][1]>m[2][2] and m[1][1]>m[3][3] then local s=math.sqrt(1+m[1][1]-m[2][2]-m[3][3])*2;return {w=(m[3][2]-m[2][3])/s,x=s/4,y=(m[1][2]+m[2][1])/s,z=(m[1][3]+m[3][1])/s} end
    if m[2][2]>m[3][3] then local s=math.sqrt(1+m[2][2]-m[1][1]-m[3][3])*2;return {w=(m[1][3]-m[3][1])/s,x=(m[1][2]+m[2][1])/s,y=s/4,z=(m[2][3]+m[3][2])/s} end
    local s=math.sqrt(1+m[3][3]-m[1][1]-m[2][2])*2;return {w=(m[2][1]-m[1][2])/s,x=(m[1][3]+m[3][1])/s,y=(m[2][3]+m[3][2])/s,z=s/4}
end
local camera={x=0,y=5,z=-10,q={x=0,y=0,z=0,w=1}}
go={get_world_position=function() return {x=camera.x,y=camera.y,z=camera.z} end,get_world_rotation=function() return camera.q end}
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world';local track=require 'game.worlds.metal.track'
local session
harness.run{world=world,track=track,laps=1,max_time=2,on_tick=function(s,_k,tick) if not session and tick>=5 then session=s end end}
session.intro=nil;session.mode="race"
local k=session.karts[1]
local function park() for i=2,#session.karts do local o=session.karts[i];o.x,o.z,o.vx,o.vz,o.speed=1e5,1e5,0,0,0 end end
park()
local state=engine.new(session,1)
local DT=1/60
local function frame(t)
    L.sync(L.main,k,false)
    engine.step(state,session,DT)
    local line={}
    -- every live rival voice, also one that is fading out (S4-15: the engine keeps it while it goes; it is not in state.opponents any more)
    for _,h in pairs(stub.voices.active) do
        if h.id=="engine_opponent" then line[#line+1]=string.format("%d:%.6f:%.6f:%.6f",h.owner,h.gain,h.pitch,h.pan) end
    end
    print(string.format("F %.5f %s",t,table.concat(line," ")))
end
if SCENE=="overtake" then
    local kart_speed=25
    k.x,k.z,k.yaw,k.vx,k.vz,k.speed=0,0,0,0,kart_speed,kart_speed
    camera.x,camera.z,camera.q=0,-12,orientation(0)
    local rival=session.karts[2]
    for i=0,(10*60) do
        local t=i/60
        -- the rival closes 8 m/s per second on the kart: relative z from -30 at t=0 to +22 at 6.5 s; from 4.5 s it cuts across
        local rel_z=-30+8*t
        local rel_x=-6                                     -- the screen's right is -x for a kart heading +z
        if t>4.5 then rel_x=-6+12*math.min(1,(t-4.5)/2) end
        k.z=k.vz*t
        rival.x,rival.z=rel_x,k.z+rel_z
        rival.vx,rival.vz,rival.speed=0,kart_speed+8,kart_speed+8
        camera.z=k.z-12
        frame(t)
    end
elseif SCENE=="field" then
    -- the stress test of the real engine (game/main/field_probe.lua) with the kart standing still and the camera behind it: a block of eleven rivals, streams of rivals passing at -3, +4 and
    -- +8 m/s, a pair weaving 21 m ahead, a burst of all eleven within 6 to 12 m, nobody
    k.x,k.z,k.yaw,k.vx,k.vz,k.speed=0,0,0,0,0,0
    camera.x,camera.z,camera.q=0,-10,orientation(0)
    local have=#session.karts                                  -- the harness grid has five karts: the rest of the twelve are copies of them (only the engine profile matters here)
    for i=have+1,12 do
        local source=session.karts[(i-1)%have+1];local copy={};for key,v in pairs(source) do copy[key]=v end
        session.karts[i]=copy;session.entries[i]=session.entries[(i-1)%have+1];session.profiles[i]=session.profiles[(i-1)%have+1]
    end
    local function place(i,along,side,relative)
        local o=session.karts[i];o.x,o.z=side,along;o.vx,o.vz=0,relative or 0;o.speed=math.abs(relative or 0)
    end
    local function away(i) place(i,300+i*10,200,0) end
    local PHASES={{"grid",8},{"streams",15},{"weave",8},{"burst",8},{"empty",5}}
    local clock=0
    for _,phase in ipairs(PHASES) do
        for i=0,math.floor(phase[2]*60)-1 do
            local t=i/60
            if phase[1]=="grid" then
                for r=2,12 do local n=r-2;place(r,-20+8*math.floor(n/2),(n%2==0) and 2.5 or -2.5,0) end
            elseif phase[1]=="streams" then
                local speeds={-3,4,8}
                for r=2,12 do local lane=(r-2)%3;local n=math.floor((r-2)/3);place(r,((-45+n*24+speeds[lane+1]*t+45)%90)-45,(lane-1)*4.5,speeds[lane+1]) end
            elseif phase[1]=="weave" then
                for r=2,12 do away(r) end
                local w=1.5*math.sin(2*math.pi*.7*t)
                place(2,21+w,2,0);place(3,21-w,-2,0)
                for n=0,2 do place(4+n,6+n*3,-2.5+n*2.5,0) end
            elseif phase[1]=="burst" then
                if t>=2 and t<5 then for r=2,12 do local n=r-2;local a=n/11*2*math.pi;place(r,math.cos(a)*(6+n%3*3),math.sin(a)*(6+n%3*3),0) end
                else for r=2,12 do away(r) end end
            else
                for r=2,12 do away(r) end
            end
            frame(clock+t)
        end
        clock=clock+phase[2]
    end
elseif SCENE=="spin" then
    k.x,k.z,k.yaw,k.vx,k.vz,k.speed=0,0,0,0,0,0
    local rival=session.karts[2]
    rival.x,rival.z,rival.vx,rival.vz,rival.speed=-6,15,0,0,0
    for i=0,(6*60) do
        local t=i/60
        camera.q=orientation(2*math.pi*t/6)
        frame(t)
    end
else
    local rows={}
    for line in io.lines(FIXTURE) do
        if line:sub(1,1)~="#" then
            local f={};for v in line:gmatch("[^,]+") do f[#f+1]=v end
            local tick=tonumber(f[2])
            if f[1]=="L" then rows[#rows+1]={t=tick,kx=tonumber(f[3]),kz=tonumber(f[4]),yaw=tonumber(f[5]),cx=tonumber(f[6]),cy=tonumber(f[7]),cz=tonumber(f[8]),q={x=tonumber(f[9]),y=tonumber(f[10]),z=tonumber(f[11]),w=tonumber(f[12])},rivals={}}
            else local r=rows[#rows];r.rivals[#r.rivals+1]={id=tonumber(f[3]),x=tonumber(f[4]),z=tonumber(f[5]),vx=tonumber(f[6]),vz=tonumber(f[7])} end
        end
    end
    local t0=rows[1].t
    local prev_row
    for i,row in ipairs(rows) do
        park()
        k.x,k.z,k.yaw=row.kx,row.kz,row.yaw
        if prev_row then k.vx,k.vz=(row.kx-prev_row.kx)/.05,(row.kz-prev_row.kz)/.05 end
        camera.x,camera.y,camera.z,camera.q=row.cx,row.cy,row.cz,row.q
        for _,r in ipairs(row.rivals) do local o=session.karts[r.id];o.x,o.z,o.vx,o.vz,o.speed=r.x,r.z,r.vx,r.vz,math.sqrt(r.vx*r.vx+r.vz*r.vz) end
        for sub=0,2 do frame(row.t-t0+sub/60) end
        prev_row=row
    end
end
'''


def control_curves(engine_file, scene, fixture):
    source = lua_suite.PRELUDE + f"ENGINE_FILE={json.dumps(str(engine_file))}\nSCENE={json.dumps(scene)}\nFIXTURE={json.dumps(str(fixture))}\n" + LUA
    code, output, _ = lua_suite.run_source(source)
    if code != 0:
        raise RuntimeError('scene failed: ' + output[-1500:])
    frames = []
    for line in output.splitlines():
        if line.startswith('F '):
            parts = line.split()
            voices = {}
            for item in parts[2:]:
                rid, gain, pitch, pan = item.split(':')
                voices[int(rid)] = (float(gain), float(pitch), float(pan))
            frames.append((float(parts[1]), voices))
    return frames


def render(frames):
    n = int(len(frames) / STEP * RATE)
    left, right = np.zeros(n), np.zeros(n)
    loop, rate = sf.read(LOOP)
    loop = loop.mean(axis=1) if loop.ndim > 1 else loop
    if rate != RATE:
        raise RuntimeError('unexpected loop rate')
    clock = np.arange(n) / RATE * STEP
    index = np.arange(len(frames))
    for rival in sorted({rid for _, voices in frames for rid in voices}):
        gain = np.array([voices.get(rival, (0, 1, 0))[0] for _, voices in frames])
        pitch = np.array([voices.get(rival, (0, 1, 0))[1] for _, voices in frames])
        pan = np.array([voices.get(rival, (0, 1, 0))[2] for _, voices in frames])
        position = 0.0
        chunk = 1 << 19
        for start in range(0, n, chunk):
            stop = min(n, start + chunk)
            c = clock[start:stop]
            g = np.interp(c, index, gain) * BASE_GAIN
            p = np.interp(c, index, pitch)
            theta = (np.interp(c, index, pan) + 1) / 2 * np.pi / 2
            phase = position + np.cumsum(p)
            position = float(phase[-1] % len(loop))
            phase %= len(loop)
            i0 = phase.astype(np.int64)
            sample = loop[i0] * (1 - (phase - i0)) + loop[(i0 + 1) % len(loop)] * (phase - i0)
            left[start:stop] += sample * g * np.cos(theta)
            right[start:stop] += sample * g * np.sin(theta)
    return np.stack([left, right], axis=1)


def stats(frames, audio):
    pans = [voices[r][2] for _, voices in frames for r in voices]
    peak = float(np.abs(audio).max()) if audio.size else 0.0
    mono = audio.mean(axis=1)
    return {'frames': len(frames), 'seconds': round(len(frames) / STEP, 2), 'rival_samples': len(pans),
            'pan_min': round(min(pans), 3) if pans else None, 'pan_max': round(max(pans), 3) if pans else None,
            'peak_dbfs': round(20 * np.log10(max(peak, 1e-12)), 2),
            'rms_dbfs': round(20 * np.log10(max(float(np.sqrt((audio ** 2).mean())), 1e-12)), 2),
            'mono_rms_dbfs': round(20 * np.log10(max(float(np.sqrt((mono ** 2).mean())), 1e-12)), 2)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('output')
    parser.add_argument('--scene', default='overtake', choices=['overtake', 'spin', 'real', 'field'])
    parser.add_argument('--engine', default=str(ROOT / 'game/core/audio/engine.lua'))
    parser.add_argument('--fixture', default=str(ROOT / 'tests/fixtures/audio_listener_engine_iron_chorus.csv'))
    parser.add_argument('--name', default='after')
    parser.add_argument('--gain-db', type=float, default=0.0)
    args = parser.parse_args(argv)
    frames = control_curves(Path(args.engine), args.scene, Path(args.fixture))
    audio = render(frames) * 10 ** (args.gain_db / 20)
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    wav = out / f'spatial-{args.scene}-{args.name}.wav'
    sf.write(wav, audio, RATE, subtype='PCM_16')
    info = stats(frames, audio)
    info.update({'scene': args.scene, 'name': args.name, 'gain_db': args.gain_db})
    (out / f'spatial-{args.scene}-{args.name}.json').write_text(json.dumps(info, indent=2) + '\n')
    print(json.dumps(info))
    return info


if __name__ == '__main__':
    main()
