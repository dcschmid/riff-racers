-- Particle effects around fixed flame sources never exceed the engine's emitter budget, and the nearest sources win it.
local playing,created=0,{}
vmath={vector3=function(x,y,z) return {x=x,y=y,z=z} end,quat_rotation_y=function(a) return {a=a} end}
factory={create=function(url,pos) local id={url=url,pos=pos};created[#created+1]=id;return id end}
msg={url=function(_,id) return id end}
go={set_position=function() end}
local now,TAIL=0,7                                   -- the engine keeps a stopped effect's emitters until its last particle has died
particlefx={play=function(u) u.on=true;u.dies=nil;playing=playing+1 end,stop=function(u,o) if u.on then u.on=false;u.dies=not (o and o.clear) and now+TAIL or nil;playing=playing-1 end end}
package.loaded["game.render.quality"]={current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1} end}
local fx=require "game.core.environment.fx"
-- 40 flame towers along a line, a source of embers and one of smoke each: 80 sources, 160 emitters if all of them played.
-- The budget counts playing effects and stopped ones that are still dying out (a stopped effect keeps its emitters until its last particle is gone)
local config={}
for i=1,40 do config[#config+1]={asset="flame-big",position={i*2.5,0,0},scale=1} end
local state=fx.new(config)
assert(#state.sources==80,'embers and smoke per flame')
local session={karts={{x=0,z=0}}}
fx.step(state,session,1)
local emitters=playing*2
assert(emitters<=52,'at most 52 of the 64 emitters of the engine run ('..emitters..')')
assert(emitters>=48,'the budget is used ('..emitters..')')
-- the nearest sources run, the far ones do not
local near,far=0,0
for _,source in ipairs(state.sources) do
    if source.playing then near=math.max(near,source.x) else far=far+1 end
end
for _,source in ipairs(state.sources) do if source.playing then assert(source.x<=near) elseif source.x<near-1e-6 then error('a nearer source is off while a farther one runs') end end
assert(far>0)
-- a hazard's own flame (timed) makes no sources: the idle nozzle plate does not smoke
local timed=fx.new({{asset="flame-big",position={5,0,0},environment_animation={type="timed",hazard="x",grow=true,up=true}}})
assert(#timed.sources==0,'a timed flame spawns no embers or smoke')
-- weather keeps its share: the four snow copies count against the budget
local winter=fx.new(config,nil,{snow=1})
fx.step(winter,session,1)
local snow,flames=0,0
for _,copy in ipairs(winter.snow.copies) do if copy.playing then snow=snow+1 end end
for _,source in ipairs(winter.sources) do if source.playing then flames=flames+1 end end
assert(snow>=1,'the snow plays')
assert(snow+flames*2<=52,'weather and flames together stay inside the budget ('..snow..' + '..flames*2 ..')')
-- a kart driving along the line: the sources it leaves behind stop, but their emitters stay counted for the tail, so the engine never sees more than 64 at once
local drive=fx.new(config)
local engine=function() local n=0 for _,source in ipairs(drive.sources) do local id=source.url if id.on or (id.dies and id.dies>now) then n=n+1 end end return n end
local peak=0
local run={karts={{x=0,z=0}}}
for step=1,400 do
    run.karts[1].x=step*0.5
    now=now+0.25
    fx.step(drive,run,0.25)
    peak=math.max(peak,engine())
end
assert(peak<=26,'a moving kart never pushes the live and dying effects over the engine cap ('..peak*2 ..' emitters)')
assert(peak>=24,'the budget is used while driving ('..peak..')')
print("FX BUDGET PASS: 80 flame sources, at most 26 effects, the nearest first, dying effects counted, no idle hazard embers")
