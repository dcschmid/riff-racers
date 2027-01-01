-- Sprint 6.5, package 6.5.15: the wall correction of game/core/kart/body.script counts one PHYSICS STEP, not one picture. A slow picture carries several steps (physics.max_fixed_timesteps);
-- until 2026-12 the sum of the first step was taken off the second one too, so about every second contact was corrected too little (up to 14 cm deep in the wall for a picture at 30 Hz).
-- The engine calls: fixed_update of the scripts, then the contact messages of that step, and once a picture update (measured in Defold 1.14.1 and 1.14.2, docs/engineering/defold-1.14.2/physics.md).
package.path='./?.lua;'..package.path
local V={};V.__index=V
V.__add=function(a,b) return setmetatable({x=a.x+b.x,y=a.y+b.y,z=a.z+b.z},V) end
V.__mul=function(a,s) return setmetatable({x=a.x*s,y=a.y*s,z=a.z*s},V) end
local function vector3(x,y,z) return setmetatable({x=x or 0,y=y or 0,z=z or 0},V) end
local bridge=require 'game.core.session'
local events=require 'game.core.audio.events'
local function near(a,b,what) assert(math.abs(a-b)<1e-9,string.format('%s: %.6f instead of %.6f',what,a,b)) end

-- A fresh body script with the few engine functions it uses.
local function body()
    local env=setmetatable({hash=function(s) return s end,go={property=function() end,set_position=function() end},
        vmath={vector3=vector3,dot=function(a,b) return a.x*b.x+a.y*b.y+a.z*b.z end}},{__index=_G})
    assert(loadfile('game/core/kart/body.script','t',env))();return env
end
-- A kart that drives against the wall x=0 from the right. `pictures` lists how many physics steps each picture carries; `walls` are the wall pieces the sphere (radius .85) touches.
local function drive(pictures,walls)
    local script,self=body(),{driver_id=1}
    local kart={x=.95,y=0,z=0,vx=-9,vz=0}
    local bus=events.new();local hits,log=0,{}
    events.on(bus,'significant_collision',function() hits=hits+1 end)
    bridge.current={bus=bus,race={phase='racing'},karts={kart}}
    for _,steps in ipairs(pictures) do
        for _=1,steps do
            kart.vx=-9;kart.x=kart.x+kart.vx/60                     -- the driver keeps pushing: the worst case
            if script.fixed_update then script.fixed_update(self,1/60) end
            local depth=.85-kart.x                                  -- what the engine saw in this step, the same for every message of it
            if depth>0 then for _=1,walls do
                script.on_message(self,'contact_point_response',{other_group='wall',other_id='w',normal=vector3(1,0,0),distance=depth,position=vector3(0,0,0)})
            end end
            log[#log+1]=kart.x
        end
        if script.update then script.update(self,1/60) end
    end
    bridge.current=nil
    return log,hits
end

local reference,hits=drive({1,1,1,1,1,1,1,1,1,1,1,1},1)             -- 60 pictures a second: one step each
for step=2,#reference do near(reference[step],.85,'60 Hz, step '..step..': the kart stands at the wall') end
assert(hits>=11,'every step that pushed the kart out is reported')
for name,pictures in pairs({['30 Hz']={2,2,2,2,2,2},['20 Hz']={3,3,3,3},['uneven']={1,2,0,1,3,0,0,2,1,2},['one long picture']={12}}) do
    local log,count=drive(pictures,1)
    assert(#log==#reference,name)
    for step=1,#log do near(log[step],reference[step],name..', step '..step..': the same place as at 60 Hz') end
    assert(count==hits,name..': as many reported collisions as at 60 Hz')
end
-- Two wall pieces in one step tell the same depth twice: pushed out once, and reported once.
for _,pictures in ipairs({{1,1,1,1,1,1},{2,2,2},{6}}) do
    local log,count=drive(pictures,2)
    for step=2,#log do near(log[step],.85,'two wall pieces, step '..step) end
    local _,single=drive(pictures,1);assert(count==single,'the second message of a step adds no collision')
end
print('PASS the wall correction counts physics steps: same place and same events at 60, 30 and 20 pictures a second')
