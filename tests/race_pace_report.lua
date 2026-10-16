-- Development pace tools for the competitive AI (analytic harness, no engine). Not part of validate; see docs/final-race-polish-2.md.
--   python3 tools/validation/run_lua.py tests/race_pace_report.lua solo  TRACK DIFFICULTY SEED PROFILE(1..12) [LAPS] [KART]
--       One roster profile driving alone: isolates pace from traffic. KART overrides the roster kart (kart ladder, pairing search).
--   python3 tools/validation/run_lua.py tests/race_pace_report.lua bench TRACK DIFFICULTY SEED VARIANT [KART]
--       Entrant 1 is a benchmark driver (mistake-free Legendary-quality Miles profile, aggression 0.7) inside the difficulty's field.
--       VARIANT: clean | stall30 (one forced 4 s loss of control at 30% of the race). KART: riff_runner (default) or road_howler;
--       SHARE (optional 7th argument) overrides ai.json kart_speed_share for the field to test how much of a fast kart's top speed the AI may use;
--       the Road Howler benchmark may use the kart's full top-speed margin, as a human can (the AI paces to the baseline top speed).
-- The benchmark is an AI controller on the shared kart controller, not a human: it brackets what the field allows, nothing more.
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local participants=require "game.core.race.participants"
local definitions=require "game.core.racers.definitions"
local quality=require "game.core.ai.quality"
local difficulty=require "game.core.race.difficulty"
local tuning=require "game.core.kart.tuning"
local args=ARGS or {}
local mode,id,level,seed=args[1] or "solo",args[2] or "iron_chorus",args[3] or "headliner",tonumber(args[4]) or 1
local item=catalog.track(id)
local world=catalog.world(item.world_id).config
local track=require(item.runtime_module)

local function solo()
    local index,laps,kart_override=tonumber(args[5]) or 1,tonumber(args[6]) or 3,args[7]
    local source=definitions.data.race_entries[index]
    local src={driver=source.driver,kart=kart_override or source.kart,personality_variant=source.personality_variant}
    local original=participants.entries
    participants.entries=function(count,humans,s)
        local entries=original(count,humans,s)
        local driver,kart=definitions.resolve(src)
        entries[1]={driver=src.driver,kart=src.kart,entrant_id="entrant_1",driver_name=driver.display_name,kart_name=kart.display_name,
            duplicate=1,personality_variant=src.personality_variant,display_name=driver.display_name,grid_slot=entries[1].grid_slot}
        return entries
    end
    local session=runtime.new(world,track,harness.environment(track),{difficulty=level,seed=seed,telemetry=true})
    session.track.laps=laps
    for i=2,#session.karts do session.race.drivers[i].finished=true;session.karts[i].x=2000+i*20;session.karts[i].z=2000 end
    manager.start(session.race)
    for _=1,laps*140*60 do
        runtime.step(session,nil,1/60,true)
        harness.clamp_walls(session.track,session.karts[1],session,1);harness.clamp_corridor(session,session.karts[1],1)
        if session.race.drivers[1].finished then break end
    end
    local d=session.race.drivers[1];local row=session.telemetry.rows[1]
    local values={};for _,v in ipairs(d.lap_times) do values[#values+1]=string.format("%.2f",v) end
    print(string.format("SOLO track=%s difficulty=%s seed=%d profile=%s:%s kart=%s laps=%s mistakes=%d shortcuts=%d/%d jumps=%d/%d finished=%s",
        id,level,seed,src.driver,src.personality_variant or "default",src.kart,table.concat(values,","),session.ai[1].stats.mistakes or 0,
        row.shortcut_successes,row.shortcut_attempts,row.risky_jump_successes,row.risky_jump_attempts,tostring(d.finished)))
end

local function bench()
    local variant,kart_id=args[5] or "clean",args[6] or "riff_runner"
    if args[7] then require("game.content.foundation.ai").kart_speed_share=tonumber(args[7]) end
    local session=runtime.new(world,track,harness.environment(track),{difficulty=level,seed=seed,telemetry=true})
    local reference=quality.config(world.ai,difficulty.get("legendary_set"),{{driver="miles_groove"}},seed,session.track).personalities[1]
    reference.mistake_rate=0;reference.severe=0;reference.identity="benchmark:reference";reference.aggression=.7
    session.ai_config.personalities[1]=reference
    session.entries[1].driver="benchmark";session.entries[1].kart=kart_id
    session.profiles[1]=definitions.profile({driver="miles_groove",kart=kart_id},tuning,world.handling)
    if kart_id~="riff_runner" then
        local speed=require "game.core.ai.speed"
        local C=require "game.content.foundation.ai"
        local plan=speed.plan
        speed.plan=function(ai,kart,t,node,u,p,profile)
            if ai.id~=1 then return plan(ai,kart,t,node,u,p,profile) end
            local share=C.kart_speed_share;C.kart_speed_share=1
            local result=plan(ai,kart,t,node,u,p,profile)
            C.kart_speed_share=share;return result
        end
    end
    manager.start(session.race)
    local laps,stalled=session.track.laps,false
    for _=1,laps*130*60 do
        runtime.step(session,nil,1/60,true)
        for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
        local me=session.race.drivers[1]
        if variant=="stall30" and not stalled and me.passed>=.3*laps*(#session.track.checkpoints-1) then
            stalled=true;session.ai[1].reset_until=session.clock.time+4
            local k=session.karts[1];k.speed,k.vx,k.vz=k.speed*.35,k.vx*.35,k.vz*.35
        end
        if session.race.phase=="finished" then break end
    end
    local first,second;for _,d in ipairs(session.race.drivers) do if d.position==1 then first=d elseif d.position==2 then second=d end end
    local me=session.race.drivers[1]
    -- Margin to the next finisher when the benchmark wins; negative gap_to_winner otherwise is reported as `gap`.
    local lead=me.position==1 and ((second.finish_time or 0)-(me.finish_time or 0)) or 0
    print(string.format("BENCH track=%s difficulty=%s seed=%d variant=%s kart=%s share=%s position=%d time=%.2f winner_time=%.2f gap=%.2f lead=%.2f finished=%s",
        id,level,seed,variant,kart_id,tostring(require("game.content.foundation.ai").kart_speed_share),me.position,me.finish_time or session.race.elapsed,first.finish_time or 0,
        (me.finish_time or session.race.elapsed)-(first.finish_time or 0),lead,tostring(session.race.phase=="finished")))
end

if mode=="solo" then solo() elseif mode=="bench" then bench() else error("mode must be solo or bench") end
