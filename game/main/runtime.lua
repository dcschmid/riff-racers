local controller=require "game.core.kart.controller"
local tuning=require "game.core.kart.tuning"
local query=require "game.core.track.query"
local race_manager=require "game.core.race.manager"
local ai_driver=require "game.core.ai.driver"
local events=require "game.core.audio.events"
local clock=require "game.core.audio.clock"
local groove=require "game.core.groove.rewards"
local remix=require "game.core.remix.interface"
local routes=require "game.core.track.routes"
local gimmicks=require "game.core.track.gimmicks"
local zones=require "game.core.track.zones"
local landings=require "game.core.track.landings"
local definitions=require "game.core.racers.definitions"
local difficulty=require "game.core.race.difficulty"
local roster=require "game.core.racers.roster"
local quality=require "game.core.ai.quality"
local scoring=require "game.core.scoring.events"
local score=require "game.core.scoring.score"
local racecraft=require "game.core.scoring.racecraft"
local participants=require "game.core.race.participants"
local offtrack=require "game.core.track.offtrack"
local telemetry=require "game.core.race.telemetry"
local ai_path=require "game.core.ai.path"
local ai_special=require "game.core.ai.special"
local contacts=require "game.core.race.contact"
local incidents=require "game.core.race.incidents"
local rivalry=require "game.core.ai.rivalry"
local rivalry_config=require "game.content.foundation.rivalry"
local weather=require "game.core.weather.manager"
local weather_gameplay=require "game.core.weather.gameplay"
local puddles=require "game.core.weather.puddles"
local shelter=require "game.core.weather.shelter"
local pit=require "game.core.pit.manager"
local tyres=require "game.core.pit.tyres"
local lines=require "game.core.weather.lines"
local damage=require "game.core.pit.damage"
local tyre_choice=require "game.core.pit.choice"
local M={}
local idle={throttle=0,brake=0,steer=0,drift=false,jump=false}
function M.new(world,track,environment,options)
    options=options or {}
    if options.difficulty then track=difficulty.track(track,options.difficulty) end
    local count=options.difficulty and difficulty.grid(track,options.difficulty,options.mode) or #definitions.data.entries
    local humans=options.humans or (options.mode=="coop" and {{player_slot=1},{player_slot=2}} or nil)
    local entries=participants.entries(count,humans,options.seed)
    query.prepare(track)
    routes.prepare(track)
    ai_path.prepare(track);ai_special.prepare(track)
    local session={world=world,track=track,env=environment,race=race_manager.new(track,count),
        karts={},ai={},profiles={},bus=events.new(),clock=clock.new(world.music),section="intro",
        debug=false,pad_cooldowns={},trigger_cooldowns={},routes={},
        lane_cooldowns={},hazard_hits={},hazard_breaks={},claims={},zone={},chain={},zone_state={},fall={},offtrack={},
        feedback={text="",time=0}}
    session.entries=entries;session.difficulty=difficulty.get(options.difficulty);session.mode=options.mode or "solo"
    session.seed=options.seed       -- the race seed: track, difficulty and seed identify (and reproduce) a race
    -- One weather for the whole race (options.weather asks for it; a race without it is dry and clear): the same state for the
    -- player, every AI driver and the visuals. Timeline = f(track profile, weather seed, laps); the difficulty plays no part.
    session.weather=options.weather and weather.new(track.id,{seed=options.weather.seed,race_seed=options.weather.race_seed or options.seed,laps=options.weather.laps or track.laps,
        lap_seconds=weather.lap_seconds(track),atmosphere=options.weather.atmosphere,force_atmosphere=options.weather.force_atmosphere,override=options.weather.override,scenario=options.weather.scenario,peak=options.weather.peak,log=options.weather.log,profile=options.weather.profile,
        on_change=function(from,to,w)
            events.emit(session.bus,"weather_change",{from=from,to=to})
            local text=weather.announcement(w,from,to)
            if not text then return end
            for i,p in ipairs(session.participants or {}) do      -- the human players are told; the AI simply drives on
                if p.type=="human" then
                    session.banners[i]={text=text,time=2.4}
                    if i==1 then session.banner=session.banners[i] end
                end
            end
        end,
        on_surface=function(text)                              -- the road itself changed: it is wet, it is white (said once)
            for i,p in ipairs(session.participants or {}) do
                if p.type=="human" then
                    session.banners[i]={text=text,time=2.4}
                    if i==1 then session.banner=session.banners[i] end
                end
            end
        end}) or weather.disabled()
    if session.weather.enabled then require("game.core.weather.atmosphere").bind(session.weather.atmosphere,track) end
    session.puddles=session.weather.enabled and puddles.build(track) or {}        -- standing water at planned places (needs the node headings of query.prepare)
    session.puddle_state={}
    session.pit=pit.session(track)                                                -- pit lane bays and the decision clock (nil without a lane)
    session.shelter=session.weather.enabled and shelter.build(track.id) or {}      -- roofed places (rain and snow do not fall there)
    -- Local road state (weather/lines.lua): the racing line and the side keep their own water, snow and ice. Nil without weather.
    session.surface=lines.build(track,session.weather,session.shelter)
    session.road_scratch={}
    session.pit_log={}                                                             -- the stops of this race (pit/manager.lua open_log): strategy and highlights read it
    session.grid_tyres={}                                                          -- the compound each racer starts on (pit/choice.lua)
    session.feedbacks,session.banners={},{}
    session.assists=options.assists or {auto_recovery=true,track_guidance=true}
    session.debug_scoring=options.debug_scoring
    session.ai_config=options.difficulty and quality.config(world.ai,session.difficulty,entries,options.seed,track) or world.ai
    if session.debug_scoring then
        local requested=session.difficulty.racer_count
        print("RIFF_GRID selected="..count.." requested="..requested.." difficulty="..session.difficulty.id)
        for i,p in ipairs(session.ai_config.personalities or {}) do
            if type(p)=="table" then print("RIFF_AI entrant="..i.." precision="..tostring(p.precision).." consistency="..tostring(p.consistency).." aggression="..tostring(p.aggression).." mistakes="..tostring(p.mistake_rate)) end
        end
    end
    for i=1,count do
        local spawn=track.spawns[entries[i].grid_slot]
        session.race.drivers[i].grid_slot=entries[i].grid_slot
        session.karts[i]=controller.new(query.spawn(track,spawn.node,spawn.lane))
        session.ai[i]=ai_driver.new(i)
        session.ai[i].weather=session.weather.gameplay        -- shared, read only: drivers see the road the karts feel
        session.ai[i].puddles=session.puddles                 -- the standing water a driver can see on the road (read only)
        session.road_scratch[i]=lines.scratch()
        session.profiles[i]=definitions.profile(entries[i],tuning,world.handling,not (humans or {{}})[i])        -- a human keeps the chosen kart; the AI performs like the starter kart
        session.pad_cooldowns[i],session.trigger_cooldowns[i]={},{}
        session.routes[i],session.zone_state[i]={},{}
        session.lane_cooldowns[i],session.hazard_hits[i]={},{}
        session.fall[i],session.offtrack[i]=0,offtrack.new()
          session.chain[i]={count=0,time=-100}
          session.feedbacks[i]=i==1 and session.feedback or {text="",time=0}
    end
    participants.bind(session,humans)
    damage.bind(session)                                                           -- tyre damage from events with a cause (pit/damage.lua)
    tyre_choice.init(session,options)                                              -- the grid tyres: AI by temperament and its own forecast, humans by the panel
    events.on(session.bus,"music_section",function(data) session.section=data.section end)
    groove.bind(session)
    routes.bind(session)
    remix.bind(session)
    scoring.bind(session)
    race_manager.rank(session.race,session.karts)
    telemetry.new(session,options.telemetry)
    ai_driver.bind(session)
    -- Dynamic rivalry (docs/rivalry.md): contacts become blamed incidents, incidents become directed grudges, grudges bias existing racecraft decisions.
    -- Only the layered AI of the difficulty ladder uses it; the numeric calibration probes keep their old behaviour.
    if session.ai_config.quality and rivalry_config.enabled>0 then
        incidents.new(session);rivalry.new(session)
        if options.rivalry_preset and options.rivalry_preset~="" then rivalry.preset(session,session.rivalry,options.rivalry_preset) end
        for i=1,count do session.ai[i].rivals=session.rivalry end
    end
    if options.intro=="show" then
        session.intro=require("game.core.race.intro").new(session)
        session.race.intro=session.intro
    end
    session.rewind=require("game.core.rewind.recorder").new()
    require("game.core.rewind.detect").bind(session)
    require("game.main.rewind_probe").bind(session)       -- development fixture only (racing.rewind_fixture), a no-op otherwise
    return session
end
function M.respawn(session,id,reason)
    local kart,ai=session.karts[id],session.ai[id]
    local incident={driver_id=id,reason=reason or "manual",x=kart.x,y=kart.y,z=kart.z,speed=kart.speed,
        node=kart.track_node or session.race.drivers[id].node,ai_state=ai.state,ramp_id=kart.ramp,airtime=kart.airtime,
        route_id=ai.route and ai.route.id,surface=kart.surface}
    local active=session.routes[id].active
    if active then events.emit(session.bus,"special_route_failed",{driver_id=id,route_id=active.id,reason="recovery"}) end
    controller.reset(session.karts[id],race_manager.recovery_spawn(session.race,id,session.karts[id],session.karts,routes.recovery_limit(session.track,session.karts[id],session.routes[id])))
    offtrack.reset(session.offtrack[id])
    session.routes[id].active,session.routes[id].fell=nil,nil
    ai.route,ai.node=nil,nil
    ai.trouble,ai.recovery_elapsed,ai.recovery_clear=0,0,0
    ai.reverse_until,ai.hard_reset_requested=nil,nil
    if session.participants[id].type=="ai" and session.ai_config.quality then ai.reset_until=session.clock.time+quality.parameters.recover_reset_penalty end
    events.emit(session.bus,"recovery",incident)
end
local PUSH_LIMIT=1.5    -- metres a contact may move a kart between two steps and still count as the same movement
function M.step(session,input,dt,autoplay,player_inputs)
    local race=session.race
    if race.paused then return end
    local previous=race.phase
    race_manager.step(race,dt)
    if previous~="racing" then
        -- the grid: the human's tyre choice (steer left/right) is open until GO; the recommendation is already selected
        if previous=="ready" or previous=="countdown" then
            for i,p in ipairs(session.participants or {}) do
                if p.type=="human" then tyre_choice.input(session,i,player_inputs and player_inputs[p.player_slot] or input) end
            end
        end
        return
    end
    if race.phase ~= "racing" then return end
    clock.step(session.clock,dt,session.bus)
    if session.weather.enabled then
        weather.step(session.weather,dt,weather.race_progress(race))
        lines.step(session.surface,session.weather,dt)
        puddles.update(session.puddles,session.weather,session.surface,session.track)
        shelter.step(session,dt)
    end
    if session.clock_freeze then session.clock.time=session.clock_freeze end      -- review aid (racing.review_clock): hazards hold one pose
    for _,feedback in ipairs(session.feedbacks) do feedback.time=math.max(0,feedback.time-dt) end
    for _,banner in pairs(session.banners) do banner.time=math.max(0,banner.time-dt) end
    for i,kart in ipairs(session.karts) do
        kart.boost_ready=kart.groove>=session.world.remix.cost and kart.remix_time<=0
        local p=session.participants[i];local human=p.type=="human" and not autoplay
        -- The pit machine advances before the driver decides (it hands the driver the lane's own line on the
        -- approach); its pace reaches the kart in the multiplier window below, like the road's.
        kart.pit_pace=pit.step(session,i,kart,dt)
        local controls=race.drivers[i].finished and idle or human and (player_inputs and player_inputs[p.player_slot] or input) or ai_driver.step(session.ai[i],kart,session.track,session.karts,session.ai_config,race.drivers[i].laps,session.clock.time,race.drivers[i],dt,session.profiles[i])
        controls=controls or idle
        if kart.pit_halt then controls=idle end      -- the bay holds the car: nobody drives it, player or AI
        if race.drivers[i].finished or (not human and session.ai[i].reset_until and session.clock.time<session.ai[i].reset_until) then controls=idle end
        if not race.drivers[i].finished then
            if human and controls.recover then M.respawn(session,i) end
            if human and controls.pit then pit.request(session,i,kart) end   -- request / cancel (one-shot)
            if human and controls.boost then remix.request(session.bus,kart,i,session.world.id) end
            if not human and session.ai_config.quality then
                if kart.groove>=session.world.remix.cost and kart.speed>quality.parameters.boost_min_speed and math.abs(controls.steer)<quality.parameters.boost_max_steer and controls.boost then
                    remix.request(session.bus,kart,i,session.world.id)
                end
            end
            remix.step(session,i,dt)
        end
        local ax,az=kart.x,kart.z
        -- A contact push (kart against kart, wall response, press) moves a kart between two steps, where no step looks. The segment of
        -- a step therefore starts where the previous one ended, so a gate plane inside the push is still crossed and a bump on the
        -- gate line cannot cost a whole lap. Moves beyond PUSH_LIMIT (respawn, placement) are never bridged: controller.reset clears the mark.
        if kart.end_x and (kart.end_x-ax)^2+(kart.end_z-az)^2<=PUSH_LIMIT*PUSH_LIMIT then ax,az=kart.end_x,kart.end_z end
        kart.visual_steer=controls.steer
        local profile=session.profiles[i]
        zones.grip(session,i)
        -- The road under THIS kart: its band of the local surface (the racing line or the side), by the weather's own formulas.
        local road=session.weather.gameplay
        if session.surface then
            lines.touch(session.surface,session.track,kart,dt)
            road=lines.gameplay(session.surface,session.weather,session.track,kart,session.road_scratch[i])
            kart.road_local=road~=session.weather.gameplay and session.road_scratch[i] or nil      -- wet/snow for the tyre marks (what is drawn is what grips)
        end
        kart.road_gameplay=road
        weather_gameplay.apply(kart,road)
        puddles.kart(session,i,kart,dt)
        zones.ice(session,i)                                             -- the ice floor of a shortcut (Frostfire Run's Glacier Cut)
        zones.grates(session,i,dt)                                       -- a live hot grate (Iron Chorus) is part of the road under this kart
        -- Pit pace (the lane's own speed) and the racer's rubber reach the kart through the same caller
        -- slots the road uses; a dry road and a racing racer leave both at 1 (nothing changed).
        if kart.pit_pace then
            local maximum=session.profiles[i].tuning.maximum_speed
            kart.speed_scale=(kart.speed_scale or 1)*math.min(1,kart.pit_pace/maximum)
        end
        if kart.tyres then
            local under=kart.on_ice and tyres.ICE or road                -- on a frost zone's ice the set is judged as on snow
            kart.grip_scale=(kart.grip_scale or 1)*tyres.scale(kart.tyres,under)
            local fast=tyres.pace(kart.tyres,road)                      -- what the set costs in pace (wear, damage, a compound that does not fit); the top speed
            local _,traction,stopping=tyres.pace(kart.tyres,under)      -- follows the road only, so that driving onto the ice does not brake the kart
            if fast<1 then kart.speed_scale=(kart.speed_scale or 1)*fast end
            if traction<1 then kart.traction_scale=(kart.traction_scale or 1)*traction end
            kart.tyre_brake=stopping
            local slide,steer=tyres.damage_scales(kart.tyres)           -- a damaged set slips earlier and steers a little less (1,1 when healthy)
            if slide<1 then kart.slide_scale,kart.yaw_scale=(kart.slide_scale or 1)*slide,(kart.yaw_scale or 1)*steer end
            damage.step(session,i,kart,dt)
        end
        controller.step(kart,controls,profile.tuning,profile.handling,session.env,dt,function(event,data)
            data.driver_id=i
            if event=="land" then data.ramp_id=kart.ramp end
            events.emit(session.bus,event,data)
            if event=="land" and data.ramp_id then landings.land(session,i,data) end
        end)
        zones.belts(session,i,dt)
        for _,pad in ipairs(session.track.boost_pads) do
            local inside=zones.pad_inside(session.track,pad,kart)
            if inside and not session.pad_cooldowns[i][pad.id] then
                controller.boost(kart,pad.strength,pad.duration)
                events.emit(session.bus,"boost_pad",{driver_id=i,pad_id=pad.id,kind=pad.kind})
            end
            session.pad_cooldowns[i][pad.id]=inside
        end
        for _,ramp in ipairs(session.track.ramps) do
            local p=ramp.frame
            local forward=(kart.x-p.x)*math.sin(p.yaw)+(kart.z-p.z)*math.cos(p.yaw)
            local side=(kart.x-p.x)*math.cos(p.yaw)-(kart.z-p.z)*math.sin(p.yaw)
            local end_zone=forward>ramp.length/2-1 and forward<ramp.length/2+1
                and math.abs(side-(ramp.offset or 0))<ramp.width/2 and kart.y>p.y+ramp.height*0.45
            if end_zone and kart.ramp~=ramp.id and kart.speed>5 then
                kart.vy,kart.grounded,kart.ramp=ramp.impulse,false,ramp.id
                events.emit(session.bus,"jump",{driver_id=i,ramp_id=ramp.id})
            elseif not end_zone and kart.grounded then kart.ramp=nil end
        end
        for _,trigger in ipairs(session.track.music_triggers) do
            local p=session.track.points[trigger.node]
            local inside=(kart.x-p.x)^2+(kart.z-p.z)^2<16
            if inside and not session.trigger_cooldowns[i][trigger.id] then
                events.emit(session.bus,trigger.event,{driver_id=i,trigger_id=trigger.id})
            end
            session.trigger_cooldowns[i][trigger.id]=inside
        end
        if not race.drivers[i].finished then
            gimmicks.lanes(session,i)
            gimmicks.collide(session,i)
            routes.step(session,i,ax,az,dt)
        end
        race_manager.progress(race,i,ax,az,kart.x,kart.z,kart.y)
        kart.end_x,kart.end_z=kart.x,kart.z
        if session.track.elevated and not race.drivers[i].finished then
            -- Grounded far below the road (terrain under an elevated run): recover after a short grace.
            local node,along=query.nearest(session.track,kart.x,kart.z,kart.y)
            local below=kart.grounded and kart.y<query.height(session.track,node,along)-4
                and not routes.grounded_on_deck(kart,session.routes[i])
            session.fall[i]=below and session.fall[i]+dt or 0
            if session.fall[i]>1.2 then session.fall[i]=0; M.respawn(session,i,"fell below road") end
        end
        if not race.drivers[i].finished and (kart.y < -8 or (not human and session.ai[i].hard_reset_requested) or (kart.stuck>(session.ai_config.quality and session.participants[i].type=="ai" and quality.parameters.recover_reset_after or tuning.recovery_timeout) and (session.participants[i].type=="ai" or session.assists.auto_recovery))) then
            M.respawn(session,i,kart.y < -8 and "fell out of world" or session.ai[i].hard_reset_requested and "AI stuck" or "stationary")
        end
        if not race.drivers[i].finished and offtrack.step(session.offtrack[i],session,i,dt) then offtrack.recover(session,i,M.respawn) end
    end
    contacts.step(session)
    race_manager.rank(race,session.karts,session.routes)
    if session.incidents then incidents.step(session,dt);rivalry.step(session,session.rivalry,dt) end
    telemetry.step(session,dt)
    racecraft.step(session)
    score.tick(session)
    require("game.core.rewind.recorder").step(session.rewind,session)
    require("game.core.rewind.detect").step(session,dt)
    if session.rewind_fixture then require("game.main.rewind_probe").step(session) end
    for i,d in ipairs(race.drivers) do
        session.karts[i].race_progress=d.progress;session.karts[i].race_finished=d.finished
        local zone=session.track.zone_of and session.track.zone_of[d.node]
        if zone and zone~=session.zone[i] then
            session.zone[i]=zone
            local z=session.track.art_zones[zone]
            events.emit(session.bus,"section_enter",{driver_id=i,zone_id=z.id,name=z.name})
            if session.participants[i].type=="human" and z.id~="pit" and not offtrack.notice(session,i) then
                session.banners[i]={text=z.name,time=2.4};if i==1 then session.banner=session.banners[i] end
            end
        end
    end
end
return M
