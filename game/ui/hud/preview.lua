-- Scripted synthetic sessions for racing.hud_preview=<scenario> (engine probes and art review). The HUD is fed one of
-- these instead of the live race, through the same model/widgets, so every callout fires from the real triggers.
-- Scenarios: race (steady racing), start (3-2-1-GO loop), callouts (every kind in turn), rivalry (an AI racer starts holding a grudge against the player), finish / finish_silver / finish_back
-- (finish card for 1st, 2nd and 5th place, with its trophy and chips), wrongway, stuck, groove (Amplify cycle).
local sample=require "game.ui.hud.sample"
local derive=require "game.ui.hud.derive"
local events=require "game.core.audio.events"
local difficulty=require "game.core.race.difficulty"
local M={}
M.records={sample_ring={overall={best_lap=41,totals={}}}}
for _,row in ipairs(difficulty.data) do M.records.sample_ring.overall.totals[tostring(row.lap_count)]=row.lap_count*41+2 end
M.profile={campaign={tracks={sample_ring={best_position=3}}}}   -- a stored Bronze: 1st or 2nd upgrades it, 5th earns no chip
-- Put driver i `meters` along the lap: gate state, nearest node and the kart pose, as the race manager would.
local function place(s,i,meters)
    local track,d,k=s.track,s.race.drivers[i],s.karts[i]
    local L=track.length
    local g=derive.gate_distances(track)
    local lap=math.floor(meters/L)
    local r=meters-lap*L
    local gate=1
    for n=1,#g do if g[n]<=r then gate=n end end
    local nxt=gate%#g+1
    local span=(g[nxt]-g[gate])%L
    if span<=0 then span=L end
    d.laps,d.last_gate,d.next_gate,d.passed=lap,gate,nxt,lap*#g+gate-1
    d.progress=d.passed+(r-g[gate])/span
    local node=1
    for n,p in ipairs(track.points) do if p.distance<=r then node=n end end
    local p=track.points[node]
    d.node,d.valid_progress=node,true
    k.x,k.z,k.yaw=p.x,p.z,p.yaw
    k.vx,k.vz=k.speed*math.sin(p.yaw),k.speed*math.cos(p.yaw)
end
-- The player (driver 1) runs third: drivers 3 and 2 are ahead, the rest trail in order.
local PLACES={3,2,1,4,5,6,7,8}
local OFFSETS={0,95,260,-70,-150,-260,-340,-420}
local function field(s,player_meters)
    for i=1,#s.race.drivers do
        place(s,i,player_meters+(OFFSETS[i] or -420))
        s.race.drivers[i].position=PLACES[i] or i
    end
end
local function fresh(phase,elapsed,countdown,difficulty_id)
    local s=sample.session({phase=phase,elapsed=elapsed,countdown=countdown,difficulty=difficulty_id})
    s.karts[1].speed=19
    field(s,1500)
    s.scoring[1].total,s.scoring[1].multiplier=1250,1.5
    return s
end
local function drive(p,dt)
    local s=p.s
    s.race.elapsed=s.race.elapsed+dt
    s.clock.time=s.clock.time+dt
    local k=s.karts[1]
    k.speed=17+6*math.sin(p.t*.7)
    for _,fb in ipairs(s.feedbacks) do fb.time=math.max(0,fb.time-dt) end
    for _,b in pairs(s.banners) do b.time=math.max(0,b.time-dt) end
end
local SCRIPTS={}
function SCRIPTS.race(p,dt)
    drive(p,dt)
    local k,d=p.s.karts[1],p.s.race.drivers[1]
    k.groove=(p.t*6)%100
    k.drifting=math.sin(p.t*.5)>.6
    k.drift_tier=k.drifting and math.min(3,math.floor((p.t*.5)%3)+1) or 0
    k.charge=k.drift_tier>0 and ({.7,1.6,2.6})[k.drift_tier] or 0
    place(p.s,1,1500+p.t*19)
end
-- The core values at their widest (UI sprint 2, package 09; docs/engineering/ui-ux-sprint-2/08-hud-improvements.md Teil B): twelve racers, up to eleven laps, a race
-- that has run past ten minutes, a three-digit speed. `core_long`: last of twelve on lap 10 of 11, boosting at the kart's top boost speed, 10:47 into the race;
-- `core_final`: tenth of twelve on the final lap of eleven, off the road at 118 km/h; `core_first`: first of twelve early in a three-lap race (the narrow case).
-- The session is the sample one with a different field order, lap and clock; the model and the widgets are the live ones.
local CORE={
    core_long={position=12,laps=11,lap=10,elapsed=647.3,speed=38,boost=true},
    core_final={position=10,laps=11,lap=11,elapsed=712.4,speed=32.8,off=true},
    core_first={position=1,laps=3,lap=1,elapsed=64.2,speed=25},
}
local function core_session(def)
    local s=sample.session({phase="racing",elapsed=def.elapsed,laps=def.laps,drivers=12})
    local base=(def.lap-1)*s.track.length+900
    -- the player is driver 1; every other driver takes the next free place, 70 m apart, so the neighbours are real ones with a real gap
    for i=1,12 do
        local rank=i==1 and def.position or (i-1<def.position and i-1 or i)
        s.race.drivers[i].position=rank
        place(s,i,base+(def.position-rank)*70)
    end
    local d,k=s.race.drivers[1],s.karts[1]
    d.lap_start=def.elapsed-61.4
    k.speed=def.speed
    k.vx,k.vz=def.speed*math.sin(k.yaw),def.speed*math.cos(k.yaw)
    k.boost_time=def.boost and 2.4 or 0
    k.surface=def.off and "offroad" or "road"
    s.scoring[1].total,s.scoring[1].multiplier=1250,1.5
    return s
end
for name,def in pairs(CORE) do
    SCRIPTS[name]=function(p,dt)
        local s,k=p.s,p.s.karts[1]
        s.race.elapsed=s.race.elapsed+dt
        s.clock.time=s.clock.time+dt
        k.boost_time=def.boost and 2.4 or 0        -- held: the capture shows the same state whenever it is taken
        place(s,1,(def.lap-1)*s.track.length+900+p.t*def.speed)
        k.speed=def.speed
    end
end
function SCRIPTS.groove(p,dt)
    drive(p,dt)
    local k=p.s.karts[1]
    local phase=p.t%14
    k.groove=phase<8 and phase*13 or 100
    k.remix_time=phase>=10 and math.max(0,4.5-(phase-10)) or 0
    if phase>=10 and k.remix_time>0 then k.groove=0 end
    k.boost_time=k.remix_time>0 and k.remix_time or 0
end
function SCRIPTS.start(p,dt)
    local s,race=p.s,p.s.race
    p.s.clock.time=p.s.clock.time+dt
    if race.phase=="countdown" then
        race.countdown=race.countdown-dt
        if race.countdown<=0 then race.phase="racing" end
    elseif race.phase=="racing" then race.elapsed=race.elapsed+dt;p.s.karts[1].speed=math.min(22,race.elapsed*8) end
    if p.t>11 then p.restart=true end
end
-- The player crosses the line in `position` (1st: Gold upgrade, 2nd: Silver upgrade, 5th: no trophy against the stored Bronze).
local function finishing(position)
    return function(p,dt)
        drive(p,dt)
        local s,d=p.s,p.s.race.drivers[1]
        if p.t>1.5 and not d.finished then
            d.laps,d.finished,d.finish_time,d.lap_start,d.best_lap,d.position=s.track.laps,true,s.race.elapsed,s.race.elapsed,39.4,position
            s.race.finish_order[1]=1
            local rank=0
            for i=2,#s.race.drivers do
                rank=rank+1;if rank==position then rank=rank+1 end
                s.race.drivers[i].position=rank
            end
        end
        if p.t>14 then p.restart=true end
    end
end
SCRIPTS.finish=finishing(1)
SCRIPTS.finish_silver=finishing(2)
SCRIPTS.finish_back=finishing(5)
function SCRIPTS.wrongway(p,dt)
    drive(p,dt)
    local k=p.s.karts[1]
    if not p.flipped then p.flipped=true;k.vx,k.vz=-k.vx,-k.vz end   -- facing the wrong way along the track
    if p.t>9 then p.restart=true end
end
function SCRIPTS.stuck(p,dt)
    drive(p,dt)
    local s,k=p.s,p.s.karts[1]
    k.speed=0
    k.stuck=p.t>1 and math.min(2.9,1.2+(p.t-1)*.5) or 0
    if p.t>6 then events.emit(s.bus,"recovery",{driver_id=1});k.stuck=0 end
    if p.t>9 then p.restart=true end
end
-- one event every 3.2 s, the first after 0.8 s so the model has taken its first (silent) frame; in the order a race is likely to produce them
local EVENTS={
    function(s) local d=s.race.drivers[1];d.laps,d.lap_start,d.best_lap,d.passed=1,40,40,#s.track.checkpoints end,    -- NEW BEST LAP
    function(s) local d=s.race.drivers[1];d.passed,d.last_gate,d.next_gate=d.passed+1,2,3 end,                            -- CHECKPOINT
    function(s) s.race.drivers[1].position,s.race.drivers[2].position=2,3 end,                                           -- POSITION GAINED
    function(s) s.race.drivers[1].position,s.race.drivers[2].position=3,2 end,                                           -- POSITION LOST
    function(s) s.karts[1].groove=61 end,                                                                                -- AMPLIFY READY
    function(s) s.banners[1]={text="Smelter Gate",time=2.4};s.banner=s.banners[1] end,                                   -- section
    function(s) local d=s.race.drivers[1];d.laps,d.lap_start,d.best_lap,d.passed=s.track.laps-1,76,37.5,#s.track.checkpoints*(s.track.laps-1) end, -- FINAL LAP
    function(s) s.feedback.text,s.feedback.time="+14 GROOVE / DRIFT",1.5 end,                                            -- feed
}
function SCRIPTS.callouts(p,dt)
    drive(p,dt)
    local index=math.floor((p.t-.8)/3.2)+1
    if index>p.index then
        p.index=index
        if EVENTS[index] then EVENTS[index](p.s) end
    end
    if p.t>.8+3.2*(#EVENTS+1) then p.restart=true end
end
-- The escalation repeats every 3.4 s (longer than the callout's 3 s cooldown) so a slow capture still meets one on screen.
function SCRIPTS.rivalry(p,dt)
    drive(p,dt)
    local n=math.floor((p.t-.8)/3.4)+1
    if p.t>.8 and n>p.index then p.index=n;events.emit(p.s.bus,"rivalry_change",{holder=2,target=1,from=3,to=4}) end
    if p.t>40 then p.restart=true end
end
-- The tyre panel on a frozen grid (grid_rain / grid_dry / grid_snow): the race never leaves "ready", so a screenshot is deterministic.
-- `scores` are the grip fits the forecast computed for each compound (forecast.recommend), here sample values of the same kind.
local GRIDS={
    grid_rain={sky="HEAVY RAIN",road="WET",ladder="rain",pick="wet",confident=false,scores={dry=.89,wet=1,snow=.84},
        stretch={{"EARLY","RAIN",95},{"MID","RAIN",95},{"LATE","RAIN LIKELY",70}}},
    grid_dry={sky="CLEAR",road="DRY",ladder="rain",pick="dry",confident=false,scores={dry=1,wet=.93,snow=.9},
        stretch={{"EARLY","DRY",0},{"MID","RAIN POSSIBLE",25},{"LATE","RAIN LIKELY",60}}},
    grid_snow={sky="HEAVY SNOW",road="SNOW",ladder="snow",pick="snow",confident=true,scores={dry=.86,wet=.8,snow=1},
        stretch={{"EARLY","SNOW",95},{"MID","SNOW",95},{"LATE","SNOW LIKELY",65}}},
}
local function grid_session(def,difficulty_id)
    local s=fresh("ready",0,3,difficulty_id)
    s.pit={busy={}};s.weather={profile={ladder=def.ladder},enabled=true}
    local stretch={}
    for i,row in ipairs(def.stretch) do stretch[i]={name=row[1],text=row[2],percent=row[3]} end
    s.tyre_panel={[1]={now={sky=def.sky,road=def.road},stretch=stretch,pick=def.pick,confident=def.confident,reason="",scores=def.scores}}
    s.entries=s.entries or {}
    s.entries[1]=s.entries[1] or {display_name="Daniel Stormforge",kart_name="The Iron Valkyrie"}
    s.tyre_pick={[1]=def.pick};s.grid_tyres={[1]=def.pick}
    return s
end
for name in pairs(GRIDS) do SCRIPTS[name]=function() end end
-- The pit assistant on a racing session whose rubber is nearly spent (assist_dry / assist_rain / assist_snow): the scenario reloads every 3.5 s,
-- so the message (held for 5 s from its first frame) is always on screen and a screenshot is deterministic.
local ASSISTS={
    assist_dry={compound="dry",road={dry=true,term=0,snow_share=0}},
    assist_rain={compound="dry",road={dry=false,term=.8,snow_share=0}},
    assist_snow={compound="dry",road={dry=false,term=.8,snow_share=.9}},
}
local function assist_session(def,difficulty_id)
    local s=fresh("racing",52,nil,difficulty_id)
    s.pit={busy={},anchors={bays={{},{},{},{},{},{}}}};s.pit_log={}
    s.weather={gameplay=def.road,enabled=false}
    local k=s.karts[1]
    k.tyres={condition=.27,compound=def.compound,damage=0,set=1}
    s.race.drivers[1].laps=4
    s.race.track=s.race.track or s.track
    return s
end
for name in pairs(ASSISTS) do SCRIPTS[name]=function(p,dt) drive(p,dt);if p.t>3.5 then p.restart=true end end end
-- The tactical states of UI sprint 2, package 10 (docs/engineering/ui-ux-sprint-2/08-hud-improvements.md Teil C), on the same racing session as the assistant:
--   assist_requested  the stop was asked for, the lane mouth 180 m ahead: PIT ENTRY APPROACHING, the distance, the estimate, and the button that cancels
--   assist_pick       the racer is on the lane before the stop: the next set and the button that changes it
--   assist_damage     a healthy set, then a wall hit at 1.5 s that takes the set past SERIOUS: the callout (cause and level) and the corner's own advice, side by side
--   assist_final      worn rubber on the last lap: STAY OUT - FINAL LAP with the ADVICE kicker (no pit button named)
--   assist_steady / assist_steady_wide   no message: the plain rubber line with its gauge (a healthy set; the widest line, a damaged new set on the last lap)
-- Each one reloads on a timer, so a capture is deterministic.
local manager=require "game.core.pit.manager"
local TACTICS={}
function TACTICS.assist_requested(difficulty_id)
    local s=assist_session(ASSISTS.assist_dry,difficulty_id)
    local k=s.karts[1]
    s.track.pitlane={entry_node=6}
    k.track_distance=s.track.points[6].distance-180
    k.pit=manager.new();k.pit.state="PIT_REQUESTED"
    return s
end
function TACTICS.assist_pick(difficulty_id)
    local s=assist_session(ASSISTS.assist_rain,difficulty_id)
    local k=s.karts[1]
    s.participants={{type="human"}}
    s.entries[1]=s.entries[1] or {display_name="Daniel Stormforge"}
    s.entries[1].driver_name=s.entries[1].driver_name or "Daniel Stormforge"
    k.pit=manager.new();k.pit.state="PIT_APPROACH";k.pit.bay=1;k.pit.pick="wet"      -- the racer's own pick (the next set RAIN)
    return s
end
function TACTICS.assist_damage(difficulty_id)
    local s=assist_session(ASSISTS.assist_dry,difficulty_id)
    s.karts[1].tyres.condition=.82
    return s
end
function TACTICS.assist_steady(difficulty_id)            -- a healthy set mid-race: only the plain rubber line, with its gauge
    local s=assist_session(ASSISTS.assist_dry,difficulty_id)
    s.karts[1].tyres.condition=.84
    return s
end
function TACTICS.assist_steady_wide(difficulty_id)       -- the widest plain line: a damaged, otherwise new set on the final lap (the assistant has nothing to say then): "SPEED 100% / DAMAGED"
    local s=assist_session(ASSISTS.assist_dry,difficulty_id)
    s.karts[1].tyres.condition=1;s.karts[1].tyres.damage=.2
    s.race.drivers[1].laps=s.race.track.laps-1
    return s
end
function TACTICS.assist_final(difficulty_id)
    local s=assist_session(ASSISTS.assist_dry,difficulty_id)
    s.race.drivers[1].laps=s.race.track.laps-1
    return s
end
for name in pairs(TACTICS) do
    SCRIPTS[name]=function(p,dt)
        drive(p,dt)
        if name=="assist_damage" and p.t>1.5 and not p.sent then
            p.sent=true
            local t=p.s.karts[1].tyres
            t.damage,t.damage_cause=.46,"wall hit"
            events.emit(p.s.bus,"tyre_damage",{driver_id=1,amount=.46,total=.46,cause="wall hit",serious=true,lap=4,position=3})
        end
        if p.t>(name=="assist_damage" and 9 or 6.5) then p.restart=true end      -- a reload replays the HUD's intro fade: long enough for a quick grab after the state appeared
    end
end
function M.new(name,difficulty_id)
    local p={name=SCRIPTS[name] and name or "race",difficulty_id=difficulty_id,t=0,index=0}
    p.script=SCRIPTS[p.name]
    local function build()
        p.s=GRIDS[p.name] and grid_session(GRIDS[p.name],difficulty_id) or ASSISTS[p.name] and assist_session(ASSISTS[p.name],difficulty_id) or TACTICS[p.name] and TACTICS[p.name](difficulty_id) or CORE[p.name] and core_session(CORE[p.name]) or p.name=="start" and fresh("countdown",0,3,difficulty_id) or fresh("racing",52,nil,difficulty_id)
        p.t,p.index,p.restart,p.flipped,p.sent=0,0,false,false,false
        if p.name=="start" then p.s.race.drivers[1].position=1 end
    end
    p.build=build
    build()
    return p
end
-- Advance by wall seconds; returns the session to draw (a new table when the scenario loops, so the model resets).
function M.step(p,dt)
    p.t=p.t+dt
    p.script(p,dt)
    if p.restart then p.build() end
    return p.s
end
return M
