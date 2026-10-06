-- Prints solo lap times for skill profiles. Not an assertion test; see tests/lap_budget.lua.
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.track'
local base=world.ai
local function profile(p)
    local c={}; for k,v in pairs(base) do c[k]=v end
    c.personalities={p,p,p,p,p}
    return c
end
local cases={}
for _,f in ipairs(ARGS and (function() local t={} for i,v in ipairs(ARGS) do t[i]=tonumber(v) end return t end)() or {1.0}) do
    cases[#cases+1]={string.format('main  x%.2f ',f),{speed=f}}
    cases[#cases+1]={string.format('solo  x%.2f ',f),{speed=f,routes={solo_bridge=1}}}
    cases[#cases+1]={string.format('maint x%.2f ',f),{speed=f,routes={maintenance_corridor=1}}}
end
for _,case in ipairs(cases) do
    local r=harness.run{world=world,track=track,ai=profile(case[2]),laps=3}
    local laps={}
    for _,t in ipairs(r.lap_times) do laps[#laps+1]=string.format('%.2f',t) end
    for _,n in ipairs(r.notes or {}) do print('   note',n) end
    print(string.format('%s length %.0f m  laps [%s]  flying %.2f s  fin=%s boosts=%d jumps=%d drift=%d groove=%d hits=%d lanes=%d landings=%d recov=%d routes=%s',
        case[1],r.length,table.concat(laps,' '),harness.flying(r),tostring(r.finished),r.events.boost_pad,r.events.jump,r.events.drift_boost,r.groove,r.events.hazard_hit,r.events.boost_lane,r.events.jump_landing,r.events.recovery,
        (function() local t={} for id,e in pairs(r.route_events) do t[#t+1]=id..':'..(e.special_route_complete or 0)..'/'..(e.special_route_failed or 0) end return table.concat(t,',') end)()))
end
