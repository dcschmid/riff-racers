-- Lifecycle of the world's particle effects (game/core/environment/fx.lua, game/core/racers/start_fx.lua): no ghost emitters after a restart, no second emitter beside a dying one,
-- no starvation at a cut of the focus, a natural fade-out where nothing hard happens. The Defold API is mocked with the semantics MEASURED in the pinned 1.14.1 engine
-- (tools/vfx_lifecycle_probe.py, docs/engineering/vfx-sprint-3/02-defold-particle-optimizations.md): particlefx.play always makes a NEW instance, even over a dying one; stop() without
-- clear leaves the particles of every instance to die (the instance keeps its emitters until the last one is gone); stop{clear=true} removes them at once.
-- `python3 tools/validation/run_lua.py tests/fx_lifecycle.lua`
local now=0
local LIFE={embers=3.25,smoke=5.65,sparks=1.13}
local objects,stats={},{}
local function new_stats() return {plays=0,over_dying=0,creates=0,clears=0,natural_stops=0} end
vmath={vector3=function(x,y,z) return {x=x,y=y,z=z} end,quat_rotation_y=function(a) return {a=a} end}
msg={url=function(_,id) return id end}
go={set_position=function() end,set_parent=function() end}
factory={create=function(url,pos)
    stats.creates=stats.creates+1
    local o={kind=url:match("fx_(%a+)"),inst={{playing=true}},x=pos and pos.x or 0,z=pos and pos.z or 0};objects[#objects+1]=o;return o end}
local function live(o) local n=0 for i=#o.inst,1,-1 do local x=o.inst[i] if x.playing or (x.dies and x.dies>now) then n=n+1 else table.remove(o.inst,i) end end return n end
particlefx={
    play=function(o)
        stats.plays=stats.plays+1
        for _,x in ipairs(o.inst) do if not x.playing and x.dies and x.dies>now then stats.over_dying=stats.over_dying+1;break end end
        o.inst[#o.inst+1]={playing=true}
    end,
    stop=function(o,opt)
        for i=#o.inst,1,-1 do
            local x=o.inst[i]
            if opt and opt.clear then table.remove(o.inst,i);stats.clears=stats.clears+1
            elseif x.playing then x.playing=false;x.dies=now+(o.created and LIFE[o.kind] or 0);stats.natural_stops=stats.natural_stops+1 end
        end
        o.created=true
    end,
}
local function emitters() local n=0 for _,o in ipairs(objects) do n=n+2*live(o) end return n end
local function instances_near(x,z,r) local n=0 for _,o in ipairs(objects) do if (o.x-x)^2+(o.z-z)^2<r*r then n=n+live(o) end end return n end
local function reset_world() objects,stats={},new_stats();now=0 end
package.loaded["game.render.quality"]={current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1} end}
local fx=require "game.core.environment.fx"
local function flames(x0,count) local c={} for i=1,count do c[#c+1]={asset="flame-big",position={x0+i*2.5,0,0},scale=1} end return c end
local function run(state,session,seconds,dt) for _=1,math.floor(seconds/dt) do now=now+dt;fx.step(state,session,dt) end end

-- 1. Restart: fx.new makes the instances once; every restart only stops and clears them. Twenty restarts create nothing and leave nothing playing or dying.
reset_world()
local state=fx.new(flames(0,40))
local created=stats.creates
local session={karts={{x=0,z=0}}}
for round=1,20 do
    run(state,session,4,.1)
    assert(emitters()>=40,'the effects play before the restart (round '..round..')')
    fx.reset(state)
    assert(emitters()==0,'after a restart no emitter plays or dies out (round '..round..', '..emitters()..')')
    for _,s in ipairs(state.sources) do assert(not s.playing and not s.tail,'a restart leaves no source marked') end
end
assert(stats.creates==created,'restarts create no new instances ('..stats.creates..' against '..created..')')
-- the intro/pause/restart order of game/main/bootstrap.script: reset, then the first evaluation starts the nearest sources again
fx.reset(state);run(state,session,.4,.1)
assert(emitters()>0,'after a restart the nearest sources start again at once')

-- 2. A cut of the focus (Riff Rewind clip, playback start or end): 40 flames at A, 40 at B, 3 km apart. The old place is cleared, the new place plays at once.
reset_world()
local both={}
for _,e in ipairs(flames(0,40)) do both[#both+1]=e end
for _,e in ipairs(flames(3000,40)) do both[#both+1]=e end
local cut=fx.new(both)
local at_a={karts={{x=0,z=0}}}
run(cut,at_a,10,.1)
assert(instances_near(50,0,200)>=20,'the budget is used at A')
local playing_b=0
at_a.karts[1].x=3050
run(cut,at_a,.4,.1)
assert(instances_near(50,0,200)==0,'the effects of the place left behind are cleared, not left to die out for seven seconds')
assert(instances_near(3050,0,200)>=20,'the new place plays within one evaluation ('..instances_near(3050,0,200)..' instances)')
assert(emitters()<=52,'the budget holds after the cut ('..emitters()..')')
-- a normal drive is no cut: nothing is cleared while the kart moves 40 m per evaluation
local clears=stats.clears
for step=1,100 do at_a.karts[1].x=3050+step*4;run(cut,at_a,.35,.35) end
assert(stats.clears==clears,'driving fast along the line clears nothing')

-- 3. No second emitter beside a dying one: a kart that leaves the range of a flame and comes back within the tail does not start a second instance.
reset_world()
local edge=fx.new(flames(0,1))                      -- two sources (embers, smoke) near x = 2.5
local lane={karts={{x=100,z=0}}}
run(edge,lane,2,.1)
assert(emitters()==4,'embers and smoke play')
lane.karts[1].x=260;run(edge,lane,1.4,.1)             -- out of range (110 m): both stop and die out
lane.karts[1].x=100;run(edge,lane,2.5,.1)             -- back in range while they still die out
assert(stats.over_dying==0,'play() is never called over a dying instance ('..stats.over_dying..')')
for _,o in ipairs(objects) do assert(live(o)<=1,'at most one instance per effect') end
run(edge,lane,8,.1)                                   -- the tail is over: the sources play again, one instance each
assert(emitters()==4,'after the tail the sources play again ('..emitters()..')')
assert(stats.over_dying==0)

-- 4. The real tracks: three laps along the racing line at the target speed, the generated life data of every track. No second instance over a dying one, never more
-- emitters than the budget (52) lets the effects have of the engine's 64.
local TRACKS={{"iron_chorus","game.worlds.metal.life","game.worlds.metal.track"},
    {"razorline_riot","game.worlds.metal.razorline_riot.life","game.worlds.metal.razorline_riot.track"},
    {"cathedral_of_ash","game.worlds.metal.cathedral_of_ash.life","game.worlds.metal.cathedral_of_ash.track"},
    {"machine_reign","game.worlds.metal.machine_reign.life","game.worlds.metal.machine_reign.track"},
    {"frostfire_run","game.worlds.metal.frostfire_run.life","game.worlds.metal.frostfire_run.track"}}
local summary={}
for _,t in ipairs(TRACKS) do
    reset_world()
    local life,pts=require(t[2]),require(t[3]).points
    local drive=fx.new(life)
    local ride={karts={{x=0,z=0}}}
    local n,idx,s,peak,dt=#pts,1,0,0,.1
    local total=3*n
    while idx<=total do
        local a,b=pts[(idx-1)%n+1],pts[idx%n+1]
        local seg=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2)
        s=s+math.min(a.speed or 30,45)*dt
        while s>=seg and idx<=total do s=s-seg;idx=idx+1;a,b=pts[(idx-1)%n+1],pts[idx%n+1];seg=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2) end
        if idx>total then break end
        local u=seg>0 and s/seg or 0
        ride.karts[1].x,ride.karts[1].z=a.x+(b.x-a.x)*u,a.z+(b.z-a.z)*u
        now=now+dt;fx.step(drive,ride,dt)
        peak=math.max(peak,emitters())
    end
    assert(stats.over_dying==0,t[1]..': play() over a dying instance '..stats.over_dying..' times')
    assert(peak<=52,t[1]..': '..peak..' emitters, budget 52')
    assert(stats.plays>0,t[1]..': the effects played')
    summary[#summary+1]=t[1]..' '..peak
end

-- 5. The start smoke (start_fx, unchanged): every stop clears it (a pause, the end of the revving), so there is never a dying instance that a later play() could double, and a restart leaves none.
reset_world()
local start_fx=require "game.core.racers.start_fx"
local view={entries={{anchors={{},{},{0,0,-1.2}}},{anchors={{},{},{0,0,-1.2}}},{anchors={{},{},{0,0,-1.2}}}},objects={1,2,3}}
local smoke=start_fx.new(view)
local intro={phase="rev",rev=0,finished=false}
local ses={intro=intro,race={paused=false}}
local function smoke_instances() local n=0 for _,o in ipairs(objects) do n=n+live(o) end return n end
start_fx.step(smoke,ses);assert(smoke_instances()==0,'no smoke before the revving')
intro.rev=.6;start_fx.step(smoke,ses);assert(smoke_instances()==3,'three sources smoke while the engines rev')
now=now+1;ses.race.paused=true;start_fx.step(smoke,ses)
assert(smoke_instances()==0,'a pause clears the puffs (a hard stop: nothing is left to be doubled)')
now=now+1;ses.race.paused=false;start_fx.step(smoke,ses)
assert(smoke_instances()==3,'leaving the pause starts one emitter per source')
assert(stats.over_dying==0,'play() is never called over a dying instance')
intro.finished=true;intro.rev=0;start_fx.step(smoke,ses)
assert(smoke_instances()==0,'the end of the revving clears the smoke')
intro.finished=false;intro.rev=.8;start_fx.step(smoke,ses);assert(smoke_instances()==3)
start_fx.reset(smoke);assert(smoke_instances()==0,'a restart clears the start smoke at once')
assert(stats.over_dying==0)
print("FX LIFECYCLE PASS: restarts create nothing and leave nothing, a cut clears the old place, no second emitter over a dying one, start smoke cleared at every stop; peaks per track: "..table.concat(summary,", "))
