-- Sprint 3 / AP-09: what the contact sparks make of a real race without an engine (analytic harness, twelve AI karts): how many contacts and landings there are, how hard, and how many of them throw sparks,
-- how many sparks are alive at once (the pool of 18), and how the first seconds of a mass start look. Kart contacts and landings are real; the Bullet walls do not exist here (no roadside barrier hits),
-- so wall sparks are NOT measured by this tool.
--   python3 tools/validation/run_lua.py tools/vfx_sparks_census.lua [SECONDS] [TRACK,TRACK] [DIFFICULTY] [SEED]
-- Read-only: the race is the same with or without the sparks (tests/vfx_sparks.lua proves it).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end}
msg={url=function(_,id) return id end}
go={set_position=function() end,set=function() end,set_rotation=function() end,set_scale=function() end}
local made=0
factory={create=function() made=made+1;return "go"..made end}
package.loaded["game.render.quality"]={current=function() return {sparks=1,particles=1} end}
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local events=require "game.core.audio.events"
local hits=require "game.core.feedback.hits"
local effects=require "game.core.feedback.effects"
local audio_contact=require "game.core.audio.contact"
local args=ARGS or {}
local SECONDS=tonumber(args[1]) or 100
local wanted={};for name in tostring(args[2] or "iron_chorus,razorline_riot,cathedral_of_ash,machine_reign,frostfire_run"):gmatch("[^,]+") do wanted[#wanted+1]=name end
local level,seed=args[3] or "headliner",tonumber(args[4]) or 731
local DT=1/60
local function q(a,f) table.sort(a) return a[math.max(1,math.min(#a,math.floor(#a*f+.5)))] or 0 end
print(string.format("%-18s %5s %7s %6s %8s %8s %8s %9s | %-26s | %s","track","s","contact","kart>=5","land","land>=7","requests","peak live","requests by kind","refused by reason"))
for _,id in ipairs(wanted) do
    local item=catalog.track(id)
    local world=catalog.world(item.world_id).config
    local track=require(item.runtime_module)
    local session=runtime.new(world,track,harness.environment(track),{difficulty=level,seed=seed})
    manager.start(session.race)
    local pool=effects.new(18)
    local by_kind,spawned={}, 0
    local state=hits.bind(session,function(r) by_kind[r.kind]=(by_kind[r.kind] or 0)+1;spawned=spawned+r.count;effects.burst(pool,r) end)
    local episodes,last,landings,hard,medium_plus={}, {},0,0,0
    local start_requests=0
    events.on(session.bus,"significant_collision",function(d)
        if d.kind~="kart" then return end
        local now=session.race.elapsed
        local key=math.min(d.driver_id,d.other_id)*64+math.max(d.driver_id,d.other_id)
        if not last[key] or now-last[key]>.12 then
            episodes[#episodes+1]=d.impact_speed or 0
            if (d.impact_speed or 0)>=5 then medium_plus=medium_plus+1 end
        end
        last[key]=now
    end)
    events.on(session.bus,"land",function(d)
        if audio_contact.landing_class(d) then landings=landings+1 end
        if (d.impact_speed or 0)>=7 then hard=hard+1 end
    end)
    local peak,ticks=0,0
    while session.race.phase~="finished" and session.race.elapsed<SECONDS and ticks<(SECONDS+30)*60 do
        runtime.step(session,nil,DT,true)
        for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
        effects.advance(pool,DT)
        ticks=ticks+1
        local live=0;for _,p in ipairs(pool.pool) do if p.time>0 then live=live+1 end end
        if live>peak then peak=live end
        if session.race.elapsed<10 then start_requests=state.requests end
    end
    local kinds={};for k,n in pairs(by_kind) do kinds[#kinds+1]=k.."="..n end;table.sort(kinds)
    local why={};for k,n in pairs(state.refused) do why[#why+1]=k.."="..n end;table.sort(why)
    print(string.format("%-18s %5.0f %7d %6d %8d %8d %8d %9d | %-26s | %s",id,session.race.elapsed,#episodes,medium_plus,landings,hard,state.requests,peak,table.concat(kinds," "),table.concat(why," ")))
    print(string.format("   contact impact speeds m/s: median %.1f  p90 %.1f  max %.1f   first 10 s (mass start): %d spark requests   objects created beyond the pool: %d",q(episodes,.5),q(episodes,.9),q(episodes,1),start_requests,made-18))
    made=18
end
