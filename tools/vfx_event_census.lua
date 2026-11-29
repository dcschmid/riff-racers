-- Sprint 3 / AP-06: what the race bus really emits. A headless race (analytic harness, 12 AI karts, no engine) per track; every `events.emit` is recorded and summarised per event name:
-- how many, how dense (how often the same driver's same event follows itself within a tick / 0.1 s / 0.5 s), and for contacts how many emits make one episode. This is the evidence for
-- which events a visual effect may use directly and which need a debounce (docs/engineering/vfx-sprint-3/06-vfx-architecture.md). Read-only: it observes, nothing is changed.
--   python3 tools/validation/run_lua.py tools/vfx_event_census.lua [SECONDS] [TRACK,TRACK] [DIFFICULTY] [SEED]
-- Bullet-only events (wall_contact, the barrier part of significant_collision) cannot occur here: the analytic ground has no walls bodies; they are census'd from the source instead.
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local events=require "game.core.audio.events"
local args=ARGS or {}
local SECONDS=tonumber(args[1]) or 150
local wanted={};for name in tostring(args[2] or "iron_chorus,razorline_riot,cathedral_of_ash,machine_reign,frostfire_run"):gmatch("[^,]+") do wanted[#wanted+1]=name end
local level,seed=args[3] or "headliner",tonumber(args[4]) or 731
local emit=events.emit
local gate=require "game.core.feedback.gate"
local profiles=require("game.content.foundation.vfx").profiles
local by_event={}                                  -- event name -> the effect kinds whose bus source it is
for kind,p in pairs(profiles) do if p.source.type=="bus" then local list=by_event[p.source.event] or {};list[#list+1]=kind;by_event[p.source.event]=list end end
local log,cues
events.emit=function(bus,name,data)
    if log then
        log[#log+1]={name=name,t=log.session.race.elapsed,driver=data and data.driver_id,other=data and data.other_id,contact=data and data.contact_id,
            airtime=data and data.airtime,impact=data and data.impact_speed,kind=data and data.kind,tier=data and data.tier}
        -- every effect kind that listens to this event asks the gate (all twelve karts: the worst case, the game only shows the ones near a camera)
        for _,kind in ipairs(by_event[name] or {}) do
            local k=data and data.driver_id and log.session.karts[data.driver_id]
            gate.accept(cues,kind,data,log.session.race.elapsed,k and k.surface)
        end
    end
    return emit(bus,name,data)
end
local function pct(a,b) return b>0 and string.format("%.0f%%",100*a/b) or "-" end
for _,id in ipairs(wanted) do
    local item=catalog.track(id)
    local world=catalog.world(item.world_id).config
    local track=require(item.runtime_module)
    local session=runtime.new(world,track,harness.environment(track),{difficulty=level,seed=seed,telemetry=true})
    log={session=session}
    cues=gate.new{track=id,quality=function() return {} end,prefs=function() return false end}
    manager.start(session.race)
    local ticks=0
    while session.race.phase~="finished" and session.race.elapsed<SECONDS and ticks<(SECONDS+30)*60 do
        runtime.step(session,nil,1/60,true)
        for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
        ticks=ticks+1
    end
    local race=session.race
    -- polled state transitions the bus does not carry (overtakes, laps, finish), counted from the race state
    local by={};local names={}
    for _,e in ipairs(log) do
        local row=by[e.name];if not row then row={count=0,last={},near_tick=0,near_01=0,near_05=0,min_gap=1e9,drivers={}};by[e.name]=row;names[#names+1]=e.name end
        row.count=row.count+1;row.drivers[e.driver or 0]=true
        local key=e.driver or 0
        local prev=row.last[key]
        if prev then
            local gap=e.t-prev
            if gap<=1/60+1e-6 then row.near_tick=row.near_tick+1 end
            if gap<=.1 then row.near_01=row.near_01+1 end
            if gap<=.5 then row.near_05=row.near_05+1 end
            if gap<row.min_gap then row.min_gap=gap end
        end
        row.last[key]=e.t
    end
    table.sort(names)
    print(string.format("== %s: %.0f s of race time, %d racers, %d bus emits, finished=%s",id,race.elapsed,#session.karts,#log,tostring(race.phase=="finished")))
    print(string.format("%-24s %6s %7s %8s %9s %9s %9s %9s","event","count","/min","drivers","same tick","<=0.1 s","<=0.5 s","min gap s"))
    for _,name in ipairs(names) do
        local r=by[name];local n=0;for _ in pairs(r.drivers) do n=n+1 end
        print(string.format("%-24s %6d %7.1f %8d %9s %9s %9s %9s",name,r.count,r.count/(race.elapsed/60),n,pct(r.near_tick,r.count),pct(r.near_01,r.count),pct(r.near_05,r.count),r.min_gap<1e8 and string.format("%.3f",r.min_gap) or "-"))
    end
    -- kart contacts: emits per episode (an episode ends when the pair's contact_id is quiet for 0.12 s, the audio debounce gap)
    local episodes,emits,longest,open={}, {},0,{}
    local ep_n,ep_emits,ep_max=0,0,0
    for _,e in ipairs(log) do
        if e.name=="significant_collision" and e.kind=="kart" and e.contact then
            local cur=open[e.contact]
            if not cur or e.t-cur.last>.12 then
                if cur then ep_n=ep_n+1;ep_emits=ep_emits+cur.n;ep_max=math.max(ep_max,cur.n);longest=math.max(longest,cur.last-cur.first) end
                cur={n=0,first=e.t,last=e.t};open[e.contact]=cur
            end
            cur.n=cur.n+1;cur.last=e.t
        end
    end
    for _,cur in pairs(open) do ep_n=ep_n+1;ep_emits=ep_emits+cur.n;ep_max=math.max(ep_max,cur.n);longest=math.max(longest,cur.last-cur.first) end
    print(string.format("kart contact episodes (0.12 s gap): %d episodes from %d emits (mean %.1f, max %d emits per episode, longest %.2f s)",ep_n,ep_emits,ep_n>0 and ep_emits/ep_n or 0,ep_max,longest))
    -- landings: how many land events are tiny (the audio's own classifier drops them), and how many are followed by jump_landing at the same time
    local contact=require "game.core.audio.contact"
    local lands,tiny,paired=0,0,0
    local jl={};for _,e in ipairs(log) do if e.name=="jump_landing" then jl[#jl+1]=e end end
    for _,e in ipairs(log) do
        if e.name=="land" then
            lands=lands+1
            if not contact.landing_class({airtime=e.airtime,impact_speed=e.impact}) then tiny=tiny+1 end
            for _,j in ipairs(jl) do if j.driver==e.driver and math.abs(j.t-e.t)<1e-6 then paired=paired+1;break end end
        end
    end
    print(string.format("landings: %d land events, %d below the audio classifier (no sound), %d also emitted jump_landing in the same tick",lands,tiny,paired))
    -- polled state the bus does not carry
    local laps,finished=0,0
    for _,d in ipairs(race.drivers) do laps=laps+d.laps;if d.finished then finished=finished+1 end end
    print(string.format("state only (no bus event): completed laps %d, finished racers %d, race phase %s",laps,finished,race.phase))
    -- what the cue gate makes of it (data profiles of game/content/foundation/vfx.json, all twelve karts, no reduced effects, no quality thinning)
    local kinds={};for kind in pairs(cues.stats) do kinds[#kinds+1]=kind end
    table.sort(kinds)
    print(string.format("%-16s %7s %9s  %s","cue kind","raw","accepted","refused by reason"))
    for _,kind in ipairs(kinds) do
        local row=cues.stats[kind];local raw=0;for reason,n in pairs(row) do if reason~="other_kind" then raw=raw+n end end      -- a barrier profile asked about a kart contact (same event name) is not a raw event of its own
        local why={};for reason,n in pairs(row) do if reason~="accepted" then why[#why+1]=reason.."="..n end end
        table.sort(why)
        print(string.format("%-16s %7d %9d  %s",kind,raw,row.accepted or 0,table.concat(why," ")))
    end
    print()
    log=nil
end
