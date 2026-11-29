-- Sprint 3 / AP-05: the world's particle effects (game/core/environment/fx.lua) driven by the REAL life data and racing lines of the five tracks, with the Defold API mocked by the
-- semantics measured in the pinned 1.14.1 engine (tools/vfx_lifecycle_probe.py): play() always makes a new instance, stop() lets the particles of every instance die out, stop{clear=true} removes
-- them. Prints (1) three laps per track: peak emitters of the engine and how often play() was called over a still-dying instance; (2) a cut of the focus between two dense places
-- (what a Riff Rewind clip change does): how many effects play at the new place after .4 / 3 / 8 s.
--   python3 tools/validation/run_lua.py tools/vfx_lifecycle_sim.lua
local now=0
local LIFE={embers=3.25,smoke=5.65,sparks=1.13}
local objects,stats={},{}
vmath={vector3=function(x,y,z) return {x=x,y=y,z=z} end,quat_rotation_y=function(a) return {a=a} end}
msg={url=function(_,id) return id end}
go={set_position=function() end}
factory={create=function(url,pos) local o={kind=url:match("fx_(%a+)"),inst={{playing=true}},x=pos.x,z=pos.z};objects[#objects+1]=o;return o end}
local function live(o) local n=0 for i=#o.inst,1,-1 do local x=o.inst[i] if x.playing or (x.dies and x.dies>now) then n=n+1 else table.remove(o.inst,i) end end return n end
particlefx={
    play=function(o) stats.plays=stats.plays+1
        for _,x in ipairs(o.inst) do if not x.playing and x.dies and x.dies>now then stats.over_dying=stats.over_dying+1;break end end
        o.inst[#o.inst+1]={playing=true} end,
    stop=function(o,opt) for i=#o.inst,1,-1 do local x=o.inst[i]
        if opt and opt.clear then table.remove(o.inst,i) elseif x.playing then x.playing=false;x.dies=now+(o.created and LIFE[o.kind] or 0) end end o.created=true end}
package.loaded["game.render.quality"]={current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1} end}
local fx=require "game.core.environment.fx"
local function emitters() local n=0 for _,o in ipairs(objects) do n=n+2*live(o) end return n end
local function reset() objects,stats={},{plays=0,over_dying=0};now=0 end
local TRACKS={{"iron_chorus","game.worlds.metal.life","game.worlds.metal.track"},{"razorline_riot","game.worlds.metal.razorline_riot.life","game.worlds.metal.razorline_riot.track"},
    {"cathedral_of_ash","game.worlds.metal.cathedral_of_ash.life","game.worlds.metal.cathedral_of_ash.track"},{"machine_reign","game.worlds.metal.machine_reign.life","game.worlds.metal.machine_reign.track"},
    {"frostfire_run","game.worlds.metal.frostfire_run.life","game.worlds.metal.frostfire_run.track"}}
print("== three laps along the racing line (at the node speed, at most 45 m/s) ==")
for _,t in ipairs(TRACKS) do
    reset()
    local life,pts=require(t[2]),require(t[3]).points
    local state=fx.new(life);local session={karts={{x=0,z=0}}}
    local n,idx,s,peak,dt=#pts,1,0,0,.1
    local total=3*n
    while idx<=total do
        local a,b=pts[(idx-1)%n+1],pts[idx%n+1]
        local seg=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2)
        s=s+math.min(a.speed or 30,45)*dt
        while s>=seg and idx<=total do s=s-seg;idx=idx+1;a,b=pts[(idx-1)%n+1],pts[idx%n+1];seg=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2) end
        if idx>total then break end
        local u=seg>0 and s/seg or 0
        session.karts[1].x,session.karts[1].z=a.x+(b.x-a.x)*u,a.z+(b.z-a.z)*u
        now=now+dt;fx.step(state,session,dt);peak=math.max(peak,emitters())
    end
    print(string.format("%-17s sources=%3d  peak emitters=%2d (budget 52, engine cap 64)  play() calls=%3d  of them over a dying instance=%2d",t[1],#state.sources,peak,stats.plays,stats.over_dying))
end
print("== cut of the focus between the two densest places that are 500 m apart (nobody drives there: the kart is put there) ==")
for _,t in ipairs(TRACKS) do
    reset()
    local life,pts=require(t[2]),require(t[3]).points
    local n=#pts
    local dens={}
    for i=1,n do local c=0 for _,e in ipairs(life) do
        if e.position and (e.asset=="flame-big" or e.asset=="flame-riot" or e.asset=="flame-nave" or e.asset=="ember-riot" or e.asset=="smoke-plume" or e.asset=="ambient-sparks")
            and (e.position[1]-pts[i].x)^2+(e.position[3]-pts[i].z)^2<110^2 then c=c+1 end end dens[i]={i=i,c=c} end
    table.sort(dens,function(a,b) return a.c>b.c end)
    local A,B=dens[1],nil
    for _,d in ipairs(dens) do if (pts[d.i].x-pts[A.i].x)^2+(pts[d.i].z-pts[A.i].z)^2>500^2 then B=d break end end
    if not B then print(string.format("%-17s no second dense place",t[1])) else
        local state=fx.new(life);local session={karts={{x=pts[A.i].x,z=pts[A.i].z}}}
        for _=1,600 do now=now+.1;fx.step(state,session,.1) end
        local function near(x,z) local c=0 for _,s2 in ipairs(state.sources) do if s2.playing and (s2.x-x)^2+(s2.z-z)^2<110^2 then c=c+1 end end return c end
        local at_a=near(pts[A.i].x,pts[A.i].z)
        session.karts[1].x,session.karts[1].z=pts[B.i].x,pts[B.i].z
        local row,t0={},state.time
        for _,wait in ipairs({.4,3,8}) do while state.time<t0+wait-1e-6 do now=now+.05;fx.step(state,session,.05) end row[#row+1]=string.format("+%.1fs:%2d",wait,near(pts[B.i].x,pts[B.i].z)) end
        print(string.format("%-17s node %3d (%2d playing) -> node %3d: effects playing at the new place %s",t[1],A.i,at_a,B.i,table.concat(row,"  ")))
    end
end
