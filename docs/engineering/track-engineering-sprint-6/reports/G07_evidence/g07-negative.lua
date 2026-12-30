-- Plants a hidden move (arg: teleport | recovery) into a running race and shows what the step guard says. Run from the repository root.
package.path="./?.lua;"..package.path
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=hash or function(v) return v end
local guard=require 'tests.step_guard'
local runtime=require 'game.main.runtime'
local controller=require 'game.core.kart.controller'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.track'
local session=runtime.new(world,track,harness.environment(track),{seed=7})
require('game.core.race.manager').start(session.race)
for _=1,300 do runtime.step(session,nil,1/60,true) end
if arg[1]=='teleport' then
    local step,done=controller.step,false
    controller.step=function(k,...) step(k,...);if not done and k==session.karts[3] then done=true;k.x=k.x+3 end end
    print(pcall(runtime.step,session,nil,1/60,true))
else
    session.ai[3].hard_reset_requested=true          -- the game's own announced recovery
    local ok,why=pcall(function() for _=1,5 do runtime.step(session,nil,1/60,true) end end)
    print(ok,why,'recoveries seen: '..guard.recoveries)
end
