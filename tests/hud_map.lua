-- The HUD mini-map view-model (game/ui/hud/present.lua `map`): the outline is sampled once per track and cached, every kart
-- becomes one dot inside the plate, the player is flagged. Pure Lua, no engine (the hide branch for a track without points is unreachable through model.step: the wrong-way detection needs the points first).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local model=require "game.ui.hud.model"
local sample=require "game.ui.hud.sample"
local present=require "game.ui.hud.present"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local DT=.05
local function step(m,s) return model.step(m,s,{dt=DT,track_id="sample_ring"}) end

local s=sample.session({drivers=12})
local m=model.new()
local v=step(m,s)
local map=v.map
check(map.show and #map.points==present.MAP.dots,"the outline has "..present.MAP.dots.." dots: "..tostring(map.points and #map.points))
check(#map.dots==12,"one dot per kart: "..#map.dots)
local me=0
for _,d in ipairs(map.dots) do if d.me then me=me+1 end end
check(me==1 and map.dots[1].me,"exactly one dot is the player's (the first driver in this session)")
local half=present.MAP.size/2+1e-6
for i,p in ipairs(map.points) do check(math.abs(p.x)<=half and math.abs(p.y)<=half,"outline dot "..i.." stays inside the plate") end
check(map.start==map.points[1],"the start marker sits on the first outline dot")

-- the outline is built once: the same key and the same table on every later frame
local key,points=map.key,map.points
for _=1,40 do v=step(m,s) end
check(v.map.key==key and v.map.points==points,"the outline is cached while the track stays the same")

-- karts move, the outline does not
local before={x=v.map.dots[3].x,y=v.map.dots[3].y}
s.karts[3].x=s.karts[3].x+50;s.karts[3].z=s.karts[3].z-30
v=step(m,s)
check(v.map.dots[3].x>before.x and v.map.dots[3].y<before.y,"a kart that drives east and south moves right and down on the map")
check(v.map.key==key,"moving karts do not rebuild the outline")

-- fewer karts (a retirement, a co-op split) never leaves stale dots
for i=12,9,-1 do s.karts[i]=nil end
v=step(m,s)
check(#v.map.dots==8,"dots follow the kart list: "..#v.map.dots)

-- another track is another outline
local other=sample.session({drivers=4})
other.track.id="other_ring"
local rebuilt=step(m,other)
check(rebuilt.map.key~=key,"a different track rebuilds the outline")

print(string.format("HUD MAP PASS: %d outline, dot and cache assertions",count))
