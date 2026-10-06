-- Quick per-track tuning report:  python3 tools/validation/run_lua.py tests/track_report.lua <track_id> [laps]
-- Prints lap pace for the skill tiers, route savings and hazard/recovery counts (pure-Lua harness).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local content=require 'game.content.catalog'
local overlay=require 'game.core.overlay'
local harness=require 'tests.lap_harness'
local id=ARGS and ARGS[1] or 'iron_chorus'
local laps=tonumber(ARGS and ARGS[2] or 2)
local entry=content.track(id)
local track,world=entry.runtime,overlay.apply(content.world(entry.world_id).config,entry.overlay)
local function bots(p) local c={}; for k,v in pairs(world.ai) do c[k]=v end; c.personalities={p,p,p,p,p}; return c end
local function run(label,p,over)
    local ai=bots(p); for k,v in pairs(over or {}) do ai[k]=v end
    local r=harness.run{world=world,track=track,ai=ai,laps=laps,max_time=300}
    local zones=''
    if os.getenv('ZONES') then
        for lap_no,list in pairs(r.zone_entry) do if lap_no==2 then for zi,t in pairs(list) do zones=zones..string.format(' %s=%.1f',track.art_zones[zi].id,t) end end end
    end
    local routes=''
    for rid,v in pairs(r.route_events) do routes=routes..string.format(' %s=%d/%d/%d',rid,v.special_route_enter or 0,v.special_route_complete or 0,v.special_route_failed or 0) end
    print(string.format('%-14s flying %6.2fs laps %s finished=%s recov=%d hits=%d fails=%s top=%.1f',label,harness.flying(r),
        table.concat((function() local t={} for i,v in ipairs(r.lap_times) do t[i]=string.format('%.1f',v) end return t end)(),'/'),
        tostring(r.finished),r.events.recovery,r.events.hazard_hit,
        (function() local n=0 for _,v in pairs(r.route_events) do n=n+(v.special_route_failed or 0) end return n end)(),r.top_speed)..zones..routes)
    if r.notes and os.getenv('NOTES') then for _,note in ipairs(r.notes) do print('    '..note) end end
    return harness.flying(r),r
end
print(string.format('%s: length %.0f m, %d nodes, %d gates',id,track.length or 0,#track.points,#track.checkpoints))
local novice=run('novice',{speed=1.0})
local normal=run('normal',{speed=1.2})
local every={}; for _,r in ipairs(track.shortcuts or {}) do every[r.id]=1 end
local expert=run('expert',{speed=1.7,drift=true,routes=every})
for _,r in ipairs(track.shortcuts or {}) do
    local only={}; only[r.id]=1
    local t,res=run('route '..r.id,{speed=1.2,routes=only})
    print(string.format('   %s saves %.2fs vs normal',r.id,normal-t))
end
if os.getenv('QUICK') then return end
for i,p in ipairs(world.ai.personalities or {}) do run('persona '..i,p) end
local fast=run('fast-main',{speed=1.7})
local sloppy={steering=.9,look_ahead=3}
for _,r in ipairs(track.shortcuts or {}) do
    local only={}; only[r.id]=1
    local t=run('sloppy '..r.id,{speed=1.7,routes=only},sloppy)
    print(string.format('   sloppy %s costs %.2fs vs fast main',r.id,t-fast))
end
