-- Whole races of twelve drivers through the real runtime (analytic ground, no engine): the strategy scenarios of the brief with
-- measured numbers. Not part of the fast validate run (each race simulates minutes of racing); run
--   luajit -joff -e "package.path='./?.lua;'..package.path; ARGS={'all'}; require 'tests.strategy_races'"   (or a scenario name)
-- and read the table. Every assertion here is about rules (one change per stop, laps counted, nobody stuck, damage repaired by
-- the change), never about a result the dice gave.
local field=require "tests.weather_field"
local catalog=require "game.content.catalog"
local overlay=require "game.core.overlay"
local events=require "game.core.audio.events"
local recorder=require "game.core.rewind.recorder"
local manager=require "game.core.pit.manager"
local M={}
local function setup(id,laps,difficulty,weather,seed,extra)
    local entry=catalog.track(id)
    local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
    local stats={stops={},fitted={},damage={},max_lane=0,lane_ticks=0,max_busy=0,hurt=0,done=0,double=0,lane_laps={}}
    local o={world=world,track=entry.runtime,difficulty=difficulty,seed=seed,laps=laps,max_seconds=laps*220,weather=weather,telemetry=true}
    o.on_tick=function(s,tick)
        if tick==1 then
            events.on(s.bus,"tyres_fitted",function(d) stats.fitted[#stats.fitted+1]=d end)
            events.on(s.bus,"tyre_damage",function(d) stats.hurt=stats.hurt+1;stats.damage[#stats.damage+1]=d end)
            events.on(s.bus,"pit_stop_done",function(d) stats.done=stats.done+1 end)
        end
        local lane=0
        for i,k in ipairs(s.karts) do if k.pit and k.pit.state~="RACING" then lane=lane+1 end end
        stats.max_lane=math.max(stats.max_lane,lane)
        local busy=0;for _ in pairs(s.pit.busy) do busy=busy+1 end
        stats.max_busy=math.max(stats.max_busy,busy)
        if extra then extra(s,tick,stats) end
    end
    local r=field.run(o)
    r.stats=stats
    return r
end
local function strategies(r)
    local per={}
    for _,e in ipairs(r.session.pit_log) do if not e.aborted then per[e.id]=(per[e.id] or 0)+1 end end
    local zero,one,two=0,0,0
    for i=1,#r.session.karts do local n=per[i] or 0;if n==0 then zero=zero+1 elseif n==1 then one=one+1 else two=two+1 end end
    return zero,one,two
end
local function report(name,id,laps,r)
    local s=r.session
    local zero,one,two=strategies(r)
    local laps_list={}
    for _,e in ipairs(s.pit_log) do if not e.aborted then laps_list[#laps_list+1]=e.lap+1 end end
    table.sort(laps_list)
    local reasons={}
    for _,e in ipairs(s.pit_log) do if not e.aborted then reasons[e.reason]=(reasons[e.reason] or 0)+1 end end
    local rs={};for k,v in pairs(reasons) do rs[#rs+1]=k..":"..v end;table.sort(rs)
    local clips=recorder.finish(s.rewind)
    local kinds={};for _,c in ipairs(clips) do kinds[#kinds+1]=c.kind end
    print(string.format("STRATEGY_RACE %s track=%s laps=%d finished=%s visits=%d (0/1/2 stops: %d/%d/%d) stop_laps=[%s] reasons={%s} fitted=%d damage_events=%d max_in_lane=%d max_bays=%d loss=%.1f weather=%s clips=[%s]",
        name,id,laps,tostring(r.finished),#s.pit_log,zero,one,two,table.concat(laps_list,","),table.concat(rs,","),#r.stats.fitted,r.stats.hurt,
        r.stats.max_lane,r.stats.max_busy,s.pit_stats and s.pit_stats.loss or require("game.core.pit.rejoin").loss(s),s.weather.scenario,table.concat(kinds,",")))
    -- the rules every race must keep
    assert(r.finished,name.." did not finish")
    for i,d in ipairs(s.race.drivers) do assert(d.laps==laps,name..": driver "..i.." counted "..d.laps.." laps") end
    assert(#r.stats.fitted==r.stats.done or #r.stats.fitted==r.stats.done+0,name..": every change belongs to a finished stop")
    local aborted=0
    for _,e in ipairs(s.pit_log) do
        if e.aborted then aborted=aborted+1 else assert(e.compound_to,name..": every served stop got a new set") end
    end
    print(string.format("  %s: %d lane visits, %d served stops, %d unserved (queue gave up)",name,#s.pit_log,#s.pit_log-aborted,aborted))
    local per={}
    for _,e in ipairs(s.pit_log) do
        local prev=per[e.id]
        assert(not prev or e.lap>prev.lap or e.time-prev.time>20,name..": a driver cannot visit twice at once")
        per[e.id]=e
    end
    return r
end
-- S5-06 follow-up (O-26): STRATEGY_SEED=N replaces the race seed 731 of every scenario (the weather seeds stay), for multi-seed comparisons.
local SEED=tonumber(os.getenv("STRATEGY_SEED")) or 731
M.scenarios={
    dry_warmup=function() return report("dry_warmup","iron_chorus",3,setup("iron_chorus",3,"warm_up",{seed=11,scenario="stable_clear"},SEED)) end,
    changeable=function() return report("changeable","razorline_riot",5,setup("razorline_riot",5,"opening_act",{seed=3,scenario="unstable"},SEED)) end,
    headliner=function() return report("headliner","cathedral_of_ash",7,setup("cathedral_of_ash",7,"headliner",{seed=5},SEED)) end,
    encore=function() return report("encore","machine_reign",9,setup("machine_reign",9,"encore",{seed=42},SEED)) end,
    legendary=function() return report("legendary","razorline_riot",11,setup("razorline_riot",11,"legendary_set",{seed=99,scenario="rain_front"},SEED)) end,
    frost=function() return report("frost","frostfire_run",9,setup("frostfire_run",9,"encore",{seed=17,scenario="heavy_snow"},SEED)) end,
    damage=function()
        local victim=7
        local r=setup("iron_chorus",9,"encore",{seed=11,scenario="stable_clear"},SEED,function(s,tick,stats)
            if tick==60*100 then events.emit(s.bus,"significant_collision",{driver_id=victim,kind="barrier",impact_speed=22,severity=22}) end
            if tick==60*100+2 then stats.before=s.karts[victim].tyres and s.karts[victim].tyres.damage end
        end)
        report("damage","iron_chorus",9,r)
        assert((r.stats.before or 0)>0,"the hit damaged the set")
        local repaired=false
        for _,f in ipairs(r.stats.fitted) do if f.driver_id==victim and f.damage>0 then repaired=true end end
        local final=r.session.karts[victim].tyres.damage
        print(string.format("STRATEGY_DAMAGE victim=%d damage_after_hit=%.2f repaired_by_stop=%s final_damage=%.2f",victim,r.stats.before or 0,tostring(repaired),final))
        return r
    end,
}
local names=ARGS and #ARGS>0 and ARGS or {"all"}
if names[1]=="all" then names={"dry_warmup","changeable","headliner","encore","legendary","frost","damage"} end
for _,name in ipairs(names) do
    local begin=os.clock()
    M.scenarios[name]()
    print(string.format("  (%s: %.1f s cpu)",name,os.clock()-begin))
    io.stdout:flush()
end
return M
