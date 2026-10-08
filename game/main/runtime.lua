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
local M={}
local idle={throttle=0,brake=0,steer=0,drift=false,jump=false}
function M.new(world,track,environment,options)
    options=options or {}
    local count=options.difficulty and difficulty.grid(track,options.difficulty,options.mode) or #definitions.data.entries
    local humans=options.humans or (options.mode=="coop" and {{player_slot=1},{player_slot=2}} or nil)
    local entries=participants.entries(count,humans)
    query.prepare(track)
    routes.prepare(track)
    local session={world=world,track=track,env=environment,race=race_manager.new(track,count),
        karts={},ai={},profiles={},bus=events.new(),clock=clock.new(world.music),section="intro",
        debug=false,pad_cooldowns={},trigger_cooldowns={},routes={},
        lane_cooldowns={},hazard_hits={},claims={},zone={},chain={},zone_state={},fall={},offtrack={},
        feedback={text="",time=0}}
    session.entries=entries;session.difficulty=difficulty.get(options.difficulty);session.mode=options.mode or "solo"
    session.feedbacks={};session.banners={}
    session.assists=options.assists or {auto_recovery=true,track_guidance=true}
    session.debug_scoring=options.debug_scoring
    session.ai_config=options.difficulty and quality.config(world.ai,session.difficulty,entries,options.seed,track) or world.ai
    if session.debug_scoring then
        local requested=session.difficulty.grid_size
        print("RIFF_GRID selected="..count.." requested="..requested.." difficulty="..session.difficulty.id)
        for i,p in ipairs(session.ai_config.personalities or {}) do
            if type(p)=="table" then print("RIFF_AI entrant="..i.." precision="..tostring(p.precision).." consistency="..tostring(p.consistency).." aggression="..tostring(p.aggression).." mistakes="..tostring(p.mistake_rate)) end
        end
    end
    for i=1,count do
        local spawn=track.spawns[i]
        session.karts[i]=controller.new(query.spawn(track,spawn.node,spawn.lane))
        session.ai[i]=ai_driver.new(i)
        session.profiles[i]=definitions.profile(entries[i],tuning,world.handling)
        session.pad_cooldowns[i]={}
        session.trigger_cooldowns[i]={}
        session.routes[i]={}
        session.lane_cooldowns[i]={}
        session.hazard_hits[i]={}
        session.zone_state[i]={}
        session.fall[i]=0
        session.offtrack[i]=offtrack.new()
          session.chain[i]={count=0,time=-100}
          session.feedbacks[i]=i==1 and session.feedback or {text="",time=0}
    end
    participants.bind(session,humans)
    events.on(session.bus,"music_section",function(data) session.section=data.section end)
    groove.bind(session)
    routes.bind(session)
    remix.bind(session)
    scoring.bind(session)
    race_manager.rank(session.race,session.karts)
    return session
end
function M.respawn(session,id)
    controller.reset(session.karts[id],race_manager.recovery_spawn(session.race,id,session.karts[id]))
    offtrack.reset(session.offtrack[id])
    session.routes[id].active=nil
    session.ai[id].route=nil
    events.emit(session.bus,"recovery",{driver_id=id})
end
local PUSH_LIMIT=1.5    -- metres a contact may move a kart between two steps and still count as the same movement
local function separate_karts(session)
    for i=1,#session.karts-1 do
        for j=i+1,#session.karts do
            local a,b=session.karts[i],session.karts[j]
            local dx,dz=a.x-b.x,a.z-b.z
            local distance=math.sqrt(dx*dx+dz*dz)
            if distance<tuning.radius*2 and math.abs(a.y-b.y)<1.2 then
                local nx,nz=1,0
                if distance>0.001 then nx,nz=dx/distance,dz/distance end
                local depth=tuning.radius*2-distance
                local closing=math.max(0,-(a.vx-b.vx)*nx-(a.vz-b.vz)*nz)
                local contact_id="kart:"..i..":"..j
                local wa,wb=session.profiles[i].weight,session.profiles[j].weight
                events.emit(session.bus,"significant_collision",{driver_id=i,kind="kart",contact_id=contact_id,impact_speed=closing,severity=math.max(0,-a.vx*nx-a.vz*nz)})
                events.emit(session.bus,"significant_collision",{driver_id=j,kind="kart",contact_id=contact_id,impact_speed=closing,severity=math.max(0,b.vx*nx+b.vz*nz)})
                controller.contact(a,nx,nz,depth*wb/(wa+wb),tuning)
                controller.contact(b,-nx,-nz,depth*wa/(wa+wb),tuning)
            end
        end
    end
end
function M.step(session,input,dt,autoplay,player_inputs)
    local race=session.race
    if race.paused then return end
    race_manager.step(race,dt)
    if race.phase ~= "racing" then return end
    clock.step(session.clock,dt,session.bus)
    for _,feedback in ipairs(session.feedbacks) do feedback.time=math.max(0,feedback.time-dt) end
    for _,banner in pairs(session.banners) do banner.time=math.max(0,banner.time-dt) end
    for i,kart in ipairs(session.karts) do
        local p=session.participants[i];local human=p.type=="human" and not autoplay
        local controls=human and (player_inputs and player_inputs[p.player_slot] or input) or ai_driver.step(session.ai[i],kart,session.track,session.karts,session.ai_config,race.drivers[i].laps,session.clock.time,race.drivers[i])
        controls=controls or idle
        if race.drivers[i].finished then controls=idle end
        if not race.drivers[i].finished then
            if human and controls.recover then M.respawn(session,i) end
            if human and controls.boost then remix.request(session.bus,kart,i,session.world.id) end
            if not human and session.ai_config.quality then
                local p=session.ai_config.personalities[i]
                if kart.groove>=session.world.remix.cost and kart.speed>quality.parameters.boost_min_speed and math.abs(controls.steer)<quality.parameters.boost_max_steer and p.boost_skill>.5 then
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
            session.fall[i]=below and session.fall[i]+dt or 0
            if session.fall[i]>1.2 then session.fall[i]=0; M.respawn(session,i) end
        end
        if not race.drivers[i].finished and (kart.y < -8 or (kart.stuck>tuning.recovery_timeout and (session.participants[i].type=="ai" or session.assists.auto_recovery))) then M.respawn(session,i) end
        if not race.drivers[i].finished and offtrack.step(session.offtrack[i],session,i,dt) then offtrack.recover(session,i,M.respawn) end
    end
    separate_karts(session)
    race_manager.rank(race,session.karts)
    racecraft.step(session)
    score.tick(session)
    for i,d in ipairs(race.drivers) do
        session.karts[i].race_progress=d.progress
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
