-- Plants one fault in memory (arg: double | ai_bonus | leak | compound) and runs the grip contract against it. Run from the repository root.
package.path="./?.lua;"..package.path
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local fault=arg[1]
local weather=require 'game.core.weather.gameplay'
local zones=require 'game.core.track.zones'
local tyres=require 'game.core.pit.tyres'
local apply,grip=weather.apply,zones.grip
if fault=='double' then weather.apply=function(k,g) apply(k,g);if not g.dry then k.grip_scale=k.grip_scale*g.grip end end end
if fault=='ai_bonus' then zones.grip=function(s,id) grip(s,id);if id>1 then s.karts[id].grip_scale=(s.karts[id].grip_scale or 1)*1.01 end end end
if fault=='leak' then weather.apply=function(k,g) apply(k,g);if g.dry then k.brake_scale=.99 end end end
if fault=='compound' then tyres.fit=function() return 1 end end
dofile 'tests/grip_contract.lua'
