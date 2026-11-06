-- Presentation contracts, exercised in Lua; actual shader appearance is verified in GPU captures.
local saved_vmath=vmath
vmath=vmath or {vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end}
local quality=require "game.render.quality"
local prefs=require "game.core.preferences.runtime"
local old_quality,old_get=quality.current,prefs.get
local tier={fog_detail=2}
local reduced=false
quality.current=function() return tier end
prefs.get=function(id) if id=="accessibility.reduced_fog" then return reduced end;return old_get(id) end
local module=require "game.render.atmosphere"
local manager=require "game.core.weather.manager"
local core=require "game.core.weather.atmosphere"
local catalog=require "game.content.catalog"
local query=require "game.core.track.query"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local track=require(catalog.track("frostfire_run").runtime_module);query.prepare(track)
local w=manager.new("frostfire_run",{seed=483927,atmosphere="snow_with_fog",override={state="snow"}})
core.bind(w.atmosphere,track)
local s=module.new()
local session={weather=w}
module.sample(s,session)
local density,ground=s.fog.x,s.shape[1].y
check(density>0 and ground>0,"fog and soft banks reach the renderer together with snow")
local before=w.atmosphere.elapsed
local pos=s.zones[1].x
for _=1,200 do module.sample(s,session) end
check(w.atmosphere.elapsed==before and s.zones[1].x==pos,"render frames cannot advance a paused simulation's atmosphere")
reduced=true;module.sample(s,session)
check(math.abs(s.fog.x-density*.45)<1e-10 and math.abs(s.shape[1].y-ground*.45)<1e-10,"accessibility reduces distance and ground fog")
check(w.atmosphere.fog_density==density and w.atmosphere.elapsed==before,"accessibility never changes deterministic weather")
reduced=false;tier.fog_detail=0;module.sample(s,session)
check(s.fog.x==density and s.shape[1].y==0,"performance tier preserves distance fog and drops optional local detail")
tier.fog_detail=2;module.sample(s,session)
local left,right={},{}
local cam1,cam2=vmath.vector4(1,2,3,1),vmath.vector4(4,5,6,1)
module.apply(s,left,cam1);module.apply(s,right,cam2)
check(left.atm_camera==cam1 and right.atm_camera==cam2,"co-op views have independent camera positions")
check(left.atm_fog==right.atm_fog and left.atm_zone==right.atm_zone,"co-op views share one atmosphere")
check(left.atm_safety.y==100 and left.atm_safety.w<=.65 and left.atm_safety.x==18,"reaction-distance contrast and clear near-field reach every view")
check(left.atm_shape[1].z>0 and left.atm_shape[1].z<=.3,"local extinction is shared bounded profile data")
module.sample(s,nil)
check(s.fog.x==0 and s.height.z==0 and s.shape[1].y==0,"menu/unload clears every dynamic fog contribution")
quality.current,prefs.get=old_quality,old_get
vmath=saved_vmath
print("WEATHER ATMOSPHERE RENDER PASS: "..checks.." quality, comfort, pause and co-op contracts")
