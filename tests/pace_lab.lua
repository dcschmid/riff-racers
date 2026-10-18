-- Development pace lab (analytic harness, no engine). Decomposes where clean-air lap time goes and which capability the AI leaves unused.
-- Not part of validate; see docs/competitive-calibration.md.
--   python3 tools/validation/run_lua.py tests/pace_lab.lua TRACK DIFFICULTY SEED PROFILE(1..12) LAPS VARIANT [KART]
-- VARIANT is a comma list of toggles, applied to the solo driver only:
--   base            the shipped controller
--   drift_all       every node with a safe authored speed may be drifted (the AI normally drifts only on flagged nodes)
--   share1          the driver may use the full top speed of its kart (kart_speed_share = 1)
--   nomistakes      no seeded errors
--   set:KEY=VALUE   override one ai.json parameter (sensitivity sweep)
--   cap:KEY=VALUE   override one resolved capability of the solo driver (cap:drift=off, cap:boost_skill=0, cap:throttle=0.9 ...)
--   routes_all      every shortcut is planned on every lap (forced); routes_none  no shortcut is ever planned
-- Output: one PACELAB line (lap times, drift boosts by tier, boost time share, pads, Remix uses, mean speed) and per-lap SEG rows.
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local participants=require "game.core.race.participants"
local definitions=require "game.core.racers.definitions"
local events=require "game.core.audio.events"
local C=require "game.content.foundation.ai"
local args=ARGS or {}
local id,level,seed=args[1] or "iron_chorus",args[2] or "legendary_set",tonumber(args[3]) or 731
local index,laps,variant,kart_override=tonumber(args[4]) or 1,tonumber(args[5]) or 4,args[6] or "base",args[7]
local toggles={};for name in tostring(variant):gmatch("[^,]+") do toggles[name]=true end
local item=catalog.track(id)
local world=catalog.world(item.world_id).config
local track=require(item.runtime_module)
local source=definitions.data.race_entries[index]
local src={driver=source.driver,kart=kart_override or source.kart}
local original=participants.entries
participants.entries=function(count,humans,s)
    local entries=original(count,humans,s)
    local driver,kart=definitions.resolve(src)
    entries[1]={driver=src.driver,kart=src.kart,entrant_id="entrant_1",driver_name=driver.display_name,kart_name=kart.display_name,
        display_name=driver.display_name,grid_slot=entries[1].grid_slot}
    return entries
end
if toggles.share1 then C.kart_speed_share=1 end
-- set:key=value overrides one ai.json parameter for this run (sensitivity sweeps)
for name in pairs(toggles) do local key,value=name:match("^set:([%w_]+)=([%-%d%.]+)$");if key then C[key]=tonumber(value) end end
local session=runtime.new(world,track,harness.environment(track),{difficulty=level,seed=seed,telemetry=true})
session.track.laps=laps
if toggles.drift_all then for _,p in ipairs(session.track.points) do p.drift=true end end
if toggles.routes_all or toggles.routes_none then
    for lap=0,laps-1 do for _,r in ipairs(session.track.shortcuts or {}) do session.ai[1].plan[r.id..":"..lap]=toggles.routes_all==true end end
end
-- cap:KEY=VALUE overrides one resolved capability of the solo driver (difficulty x trait), e.g. cap:boost_skill=0 or cap:throttle=0.9
for name in pairs(toggles) do local key,value=name:match("^cap:([%w_]+)=([%-%d%.]+)$");if key then session.ai_config.personalities[1][key]=tonumber(value) end;if name=="cap:drift=off" then session.ai_config.personalities[1].drift=false end end
if toggles.nomistakes then local p=session.ai_config.personalities[1];p.mistake_rate=0;p.severe=0 end
-- The solo driver performs like the AI field (the starter kart) unless a kart is asked for explicitly.
if not kart_override then session.profiles[1]=definitions.profile(session.entries[1],require("game.core.kart.tuning"),world.handling,true) end
for i=2,#session.karts do session.race.drivers[i].finished=true;session.karts[i].x=2000+i*20;session.karts[i].z=2000 end
local k=session.karts[1]
local stats={route_failed=0,walls=0,hard_walls=0,resets=0,drift_boost={0,0,0},boost_pad=0,remix=0,boost_ticks=0,ticks=0,speed_sum=0,drift_ticks=0,brake_ticks=0}
events.on(session.bus,"drift_boost",function(d) if d.driver_id==1 then stats.drift_boost[d.tier]=stats.drift_boost[d.tier]+1 end end)
events.on(session.bus,"wall_contact",function(d) if d.driver_id==1 and (d.impact_speed or 0)>=2 then stats.walls=stats.walls+1;if d.impact_speed>=8 then stats.hard_walls=stats.hard_walls+1 end end end)
events.on(session.bus,"special_route_failed",function(d) if d.driver_id==1 then stats.route_failed=stats.route_failed+1 end end)
events.on(session.bus,"recovery",function(d) if d.driver_id==1 then stats.resets=stats.resets+1 end end)
events.on(session.bus,"boost_pad",function(d) if d.driver_id==1 then stats.boost_pad=stats.boost_pad+1 end end)
events.on(session.bus,"remix_activated",function(d) if d.driver_id==1 then stats.remix=stats.remix+1 end end)
manager.start(session.race)
local d=session.race.drivers[1]
for _=1,laps*140*60 do
    runtime.step(session,nil,1/60,true)
    harness.clamp_walls(session.track,k,session,1);harness.clamp_corridor(session,k,1)
    if session.race.phase=="racing" then
        stats.ticks=stats.ticks+1;stats.speed_sum=stats.speed_sum+k.speed
        if k.boost_time>0 then stats.boost_ticks=stats.boost_ticks+1 end
        if k.drifting then stats.drift_ticks=stats.drift_ticks+1 end
        if session.ai[1].brake>0.1 then stats.brake_ticks=stats.brake_ticks+1 end
    end
    if d.finished then break end
end
local values={};for _,v in ipairs(d.lap_times) do values[#values+1]=string.format("%.2f",v) end
local flying,n=0,0;for i=2,#d.lap_times do flying=flying+d.lap_times[i];n=n+1 end
local row=session.telemetry.rows[1]
print(string.format("PACELAB track=%s difficulty=%s seed=%d profile=%s kart=%s variant=%s laps=%s flying=%.2f best=%.2f drift_boost=%d/%d/%d pads=%d remix=%d boost_share=%.3f drift_share=%.3f brake_share=%.3f mean_speed=%.2f mistakes=%d shortcuts=%d/%d walls=%d hard_walls=%d resets=%d faults=%d declined_routes=%d",
    id,level,seed,src.driver,src.kart,variant,table.concat(values,","),n>0 and flying/n or d.lap_times[1] or 0,d.best_lap or 0,
    stats.drift_boost[1],stats.drift_boost[2],stats.drift_boost[3],stats.boost_pad,stats.remix,stats.boost_ticks/math.max(1,stats.ticks),
    stats.drift_ticks/math.max(1,stats.ticks),stats.brake_ticks/math.max(1,stats.ticks),stats.speed_sum/math.max(1,stats.ticks),
    session.ai[1].stats.mistakes or 0,row.shortcut_successes,row.shortcut_attempts,stats.walls,stats.hard_walls,stats.resets,session.ai[1].stats.launch_faults or 0,stats.route_failed))
