-- Development-only probe of the contact sounds in the REAL engine (Sprint 4, S4-19). It runs inside the audible fixture race (racing.audio_probe=fixture, racing.contact_probe=<mode>, racing.audio_state=1
-- for the recorder lines AUDIO_CONTACT / AUDIO_CUE; tools/audio_pipeline/contact_probe_run.py starts it) and, like the field probe, only scripts the PLACES of the karts: everything the sound sees is
-- what the game itself sends (race/contact.lua with the real kart response, gimmicks.lua for the hazards). The audio code is untouched.
--   karts    a rival rams the player at 6, 11 and 3 m/s (the player drives by the AI); two rivals ram each other near the player; a rival rubs the player at 0.7 m/s for two seconds
--   coop     the next race is a co-op race (the shell's own retry); then the SECOND human rams a rival at 11 m/s and a first-human ram of 6 m/s follows
--   hazard   the player stands in the footprint of the first press of the track for ten seconds: the hazard strikes it again and again (hazard_hit), the ambience plays its own cues
--   crew     (S4-20, pit_queue fixture) the player stands 7 m beside the bay in which kart 3 is serviced: the crew of ANOTHER racer, heard from a few metres
--   crews / coop_near / coop_far (S4-20) the services of other racers or of the second human are STAGED the way the QA fixture pit_queue stages one (a kart in PIT_SERVICING in a bay, the real manager and the
--            real crew run it); the player is put beside or far from them. The audio counters (heard, unseen, far) and AUDIO_PIT lines say what the sound did
--   race     (S4-20) nothing scripted for 500 s: a natural race with its own AI stops
--   stops / abort (S4-21) stops: kart 3 is serviced three times in a row in one bay (stage() again after each release); abort: the PLAYER's kart is serviced, the race is paused in the
--            middle (the audio side of the pause as the app flow does it), resumed, and then restarted in the middle of the service (the shell's own retry): the audio state, the music duck and the
--            voices after the restart are printed (ABORT_CHECK)
--   PIT_SYNC (S4-21, every mode with a service of the watched kart) one line per rendered frame of a service: the race clock, the service fraction, and the positions the OBJECTS of the crew really have
--            (old wheel, spare wheel, the clip cursor of a technician); the analysis (tools/audio_pipeline/pit_sync.py) sets them beside the AUDIO_PIT lines of the same run
--   race_full / menu / coop_drive (S4-21 follow-up) race_full: nothing scripted, the whole race (racing.foundation_laps=N makes it longer), the AI stops where it wants to; menu: the player's kart is serviced and
--            in the middle of the service the shell is sent the command of the pause menu's "main menu" (the race is unloaded: AUDIO_STOP and MUSIC_RESET lines of the audio code say what was left); coop_drive: a real
--            co-op race in which the SECOND human drives into the pit lane itself (the QA fixture's pilot, fed to its slot), requests the stop and is serviced while the first human stands near the bay
--   watch    (S4-20) nothing is scripted; 75 s of the race, then the counters (with racing.qa_scenario=ai_pitstop: an AI kart stops in a bay while the player drives by)
--   pit      (S4-20, with racing.qa_scenario=pitstop: the player on worn tyres at the pit entry, the pit probe's pilot drives the lane) the player's request for a stop, the very call the T binding makes
--            (pit/manager.lua M.request); the real stop follows (state machine, service motion, crew); the probe ends when the stop is merged back into the race
-- Writes `CONTACT_PROBE ...` lines and `CONTACT_PROBE_DONE mode=... hits=... karts=... ...` with the counters of the audio session at the end (the debug line AUDIO_HITS only prints every 5 s).
local events=require "game.core.audio.events"
local motion=require "game.core.racers.service_motion"
local M={}
local function log(fmt,...) print("CONTACT_PROBE "..string.format(fmt,...)) end
local PLANS={
    karts={{3,"ram",1,2,6},{6,"ram",1,2,11},{9,"ram",1,2,3},{12,"pair",3,4,8},{15,"rub",1,5,.7,2},{20,"done"}},
    coop={{3,"ram",2,3,11},{6,"ram",1,4,6},{10,"done"}},
    hazard={{1,"hazard"},{13,"done"}},
    pit={{.5,"pit_request"}},
    crew={{.2,"crew"},{9,"done"}},       -- (S4-20, with racing.qa_scenario=pit_queue: kart 3 stands in the last bay, serviced by a real crew) the player is put 7 m beside that bay and stays there
    crews={{.3,"stage_crews"},{11,"done"}},         -- (S4-20) four other racers are serviced in four bays at once, the player stands 8 m beside the first: the picture shows the nearest two
    coop_near={{.3,"stage_coop",12},{9,"done"}},     -- (S4-20, a co-op race) the SECOND human is serviced in the last bay, the first human stands 12 m away: the crew is in the picture
    coop_far={{.3,"stage_coop",150},{9,"done"}},     -- the same, the first human 150 m away: no crew in the picture (pit_service.lua creates crews near the first kart only)
    race={{500,"done"}},                -- (S4-20) nothing is scripted: a natural headliner race (7 laps, the player is driven by the AI, about 540 s), the AI stops where it wants to; the counters after 500 s
    race_full={},
    menu={{.3,"stage_menu"},{80,"done"}},
    coop_drive={{.3,"stage_coop_drive"},{120,"done"}},
    stops={{.3,"stage_stops"},{60,"done"}},
    abort={{.3,"stage_abort"},{80,"done"}},
    watch={{75,"done"}},                -- (S4-20) nothing is scripted: the race runs for 75 s (an AI stop of the QA scenario near the player) and the counters are printed
}
-- The objects of the crew as the picture sets them, read after every pit_service.step of a rendered frame (pit_service.step is called from update(), after the fixed steps of the audio):
-- the old wheel (local to the kart), the spare wheel (world, turned into the kart's frame) and the clip cursor of the first technician. `dev` is how far they are from what service_motion.sample says
-- for the same fraction: 0 means that the objects do what the function the markers are read off says.
local WATCH={pit=1,crew=3,stops=3,abort=1,menu=1,crews=3,coop_near=2,coop_drive=2}
local function sample(self,view,session)
    local id=self.sync_kart
    local k=session.karts[id]
    local v=view.entries[id]
    local p=k and k.pit
    if not (p and v and v.service and p.state=="PIT_SERVICING") then return end
    local anchor=v.anchors[1]
    local side=anchor[1]<0 and -1 or 1
    local wheel=go.get_position(v.wheels[1])
    local old_out,old_back=side*(wheel.x-anchor[1]),wheel.z-anchor[3]
    local spare=go.get_position(v.service.spares[1])                  -- a spare wheel is a top-level object: its local position is its world position, and unlike get_world_position it is not one transform update behind
    local c,sn=math.cos(k.yaw),math.sin(k.yaw)
    local dx,dz=spare.x-k.x,spare.z-k.z
    local x,z=dx*c-dz*sn,dx*sn+dz*c
    local new_out,new_ahead=side*(x-anchor[1]),z-anchor[3]
    local cursor=go.get(msg.url(nil,v.service.crew[1],"model"),"cursor")
    local m=motion.sample(cursor)
    local dev=math.max(math.abs(old_out-m.old_out),math.abs(old_back-m.old_back),math.abs(new_out-m.new_out),math.abs(new_ahead-m.new_ahead))
    print(string.format("PIT_SYNC %.4f,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f",session.race.elapsed,id,p.service,cursor,old_out,old_back,new_out,new_ahead,dev))
end
local function install_sync(self)
    local service=require "game.core.racers.pit_service"
    if service.__s421_probe then service.__s421_probe.self=self;return end
    local real=service.step
    local hook={self=self}
    service.__s421_probe=hook
    service.step=function(view,session)
        real(view,session)
        local probe=hook.self
        if probe and probe.sync_kart then local ok,err=pcall(sample,probe,view,session);if not ok and not probe.sync_error then probe.sync_error=true;print("CONTACT_PROBE sync sampler: "..tostring(err)) end end
    end
end
function M.new(mode)
    if not PLANS[mode] then error("racing.contact_probe: karts, coop, hazard, pit, crew, crews, coop_near, coop_far, race, race_full, stops, abort, menu, coop_drive or watch (got "..tostring(mode)..")") end
    local self={mode=mode,plan=PLANS[mode],index=1,racing_at=nil,coop_asked=false,rub_until=-1,done=false,wall=0,sync_kart=WATCH[mode]}
    if self.sync_kart then install_sync(self) end
    return self
end
local function ahead(a,gap)
    local fx,fz=math.sin(a.yaw),math.cos(a.yaw)
    return a.x+fx*gap,a.z+fz*gap,fx,fz
end
-- `b` is put `gap` metres ahead of `a`, with `a`'s velocity less `closing` along the heading: `a` runs into `b` at `closing` m/s
local function ram(a,b,gap,closing)
    local x,z,fx,fz=ahead(a,gap)
    b.x,b.z,b.y,b.yaw=x,z,a.y,a.yaw
    b.vx,b.vz=(a.vx or 0)-fx*closing,(a.vz or 0)-fz*closing
    b.speed=math.sqrt(b.vx*b.vx+b.vz*b.vz)
    b.grounded,b.airtime=true,0
end
-- A kart in PIT_SERVICING in bay `bay` (the QA fixture pit_queue's own staging: the manager, the crew and the audio take it from there)
local function stage(session,id,bay,duration)
    local manager=require "game.core.pit.manager"
    local station=session.pit.anchors.bays[bay].s
    local k=session.karts[id]
    for _,seg in ipairs(session.track.pitlane.segments) do
        if station>=seg.s and station<=seg.s+seg.length then
            k.x,k.y,k.z,k.yaw=seg.x+seg.dx*(station-seg.s),.28,seg.z+seg.dz*(station-seg.s),seg.yaw
            break
        end
    end
    k.vx,k.vz,k.vy,k.speed=0,0,0,0
    k.pit=manager.new()
    k.pit.state,k.pit.bay,k.pit.s,k.pit.stop="PIT_SERVICING",bay,station,station
    k.pit.duration,k.pit.due,k.pit.service=duration,session.clock.time+duration,0
    session.pit.busy[bay]=id
    return k
end
-- the road point farthest from `at` that is still nearer than `reach` metres to it
local function far_point(session,at,reach)
    local best
    for _,p in ipairs(session.track.points) do
        local d=math.sqrt((p.x-at.x)^2+(p.z-at.z)^2)
        if d<=reach and (not best or d>best.d) then best={x=p.x,z=p.z,y=(p.y or 0)+.28,yaw=p.yaw,d=d} end
    end
    return best
end
-- the pit sounds that sound right now (the voice service's own list)
local function pit_voices()
    local n=0
    for _,h in pairs(require("game.core.audio.service").voices.active) do if h.id:find("^pit_") then n=n+1 end end
    return n
end
local function counts_text(state)
    local c=state.pit_audio and state.pit_audio.counts
    if not c then return "no pit audio state" end
    return string.format("services=%d cues=%d heard=%d refused=%d masked=%d taken=%d late=%d unseen=%d far=%d",c.services,c.cues,c.heard,c.refused,c.masked,c.taken,c.late,c.unseen,c.far)
end
local function music_text()
    local music=require "game.core.audio.music"
    local ducks={};for reason in pairs(music.ducks or {}) do ducks[#ducks+1]=reason end
    return string.format("music=%s duck=%.3f ducks=[%s]",tostring(music.state~=nil),music.state and music.state.duck or -1,table.concat(ducks,","))
end
-- several stops in a row: kart 3 is staged in the same bay three times, each time after the last one has merged back
local function stops_logic(self,session,state,t,wall)
    local st=self.stops
    if not st then return end
    local k=session.karts[3]
    local idle=not k.pit or k.pit.state=="RACING"
    if st.active and idle then
        st.active=false
        log("t=%.2f STOP %d of 3 is over: %s; %s; pit voices %d",t,st.n,counts_text(state),music_text(),pit_voices())
        if st.n==3 then self.stops_done_at=wall end
    end
    if not st.active and st.n<3 and not st.finished then
        st.n=st.n+1;st.active=true
        stage(session,3,#session.pit.anchors.bays,st.duration[st.n])
        log("t=%.2f STOP %d of 3 begins (duration %.1f s)",t,st.n,st.duration[st.n])
    end
    if st.n==3 and not st.active then st.finished=true end
end
-- pause in the middle of the player's service, resume, and an abort (the shell's retry) in the middle of it
local function abort_logic(self,session,state,t,wall)
    local ab=self.ab
    if not ab then return end
    local k=session.karts[1]
    local p=k.pit
    if ab.phase=="serving" and p and p.state=="PIT_SERVICING" and (p.service or 0)>=.30 then
        ab.phase="paused";ab.at=wall;ab.service=p.service;ab.cues=state.pit_audio.counts.cues
        log("t=%.2f PAUSE at service %.3f; %s; %s; pit voices %d",t,p.service,counts_text(state),music_text(),pit_voices())
        msg.post("#","shell_control",{command="pause"})
        require("game.core.audio.session").pause(true)                       -- what the app flow does next to the shell's pause
    elseif ab.phase=="paused" and wall-ab.at>=2 then
        ab.phase="resumed";ab.resumed=wall
        log("t=%.2f RESUME after 2 s: service %.3f (was %.3f), %s, %s, pit voices %d",t,p.service or -1,ab.service,counts_text(state),music_text(),pit_voices())
        msg.post("#","shell_control",{command="resume"})
        require("game.core.audio.session").pause(false)
    elseif ab.phase=="resumed" and p and p.state=="PIT_SERVICING" and (p.service or 0)>=.55 then
        ab.phase="aborted";ab.at=wall;ab.session=session
        log("t=%.2f ABORT in the middle of the service (%.3f): %s; %s; pit voices %d; the shell's retry follows",t,p.service,counts_text(state),music_text(),pit_voices())
        msg.post("#","shell_control",{command="retry"})
    elseif ab.phase=="aborted" and session~=ab.session and session.race.phase=="racing" then
        ab.phase="checked";ab.at=wall
    elseif ab.phase=="checked" and wall-ab.at>=1.5 then
        ab.phase="done"
        local pit_state=session.karts[1].pit and session.karts[1].pit.state or "no pit table"
        log("ABORT_CHECK 1.5 s into the next race: new session=%s; kart 1 pit state %s; %s; %s; pit voices %d",tostring(session~=ab.session),pit_state,counts_text(state),music_text(),pit_voices())
        if not self.finishing then self.finishing=true;table.insert(self.plan,self.index,{t,"done"}) end
    end
end
-- the counters of the audio session at the end of a run (CONTACT_PROBE_PIT, CONTACT_PROBE_DONE)
local function finish(self,session,state)
    self.done=true
    local h=state.feedback.contacts.counts
    local c=state.crash
    local rk={events=0,hits=0}
    for _,s in pairs(c.karts) do rk.events=rk.events+s.counts.events;rk.hits=rk.hits+s.counts.hits end
    local pc=state.pit_audio and state.pit_audio.counts
    if pc then print(string.format("CONTACT_PROBE_PIT services=%d cues=%d late=%d unseen=%d far=%d requests=%d cancels=%d picks=%d",pc.services,pc.cues,pc.late,pc.unseen,pc.far,pc.requests,pc.cancels,pc.picks)) end
    local h2=state.feedback2 and state.feedback2.contacts.counts
    print(string.format("CONTACT_PROBE_DONE mode=%s session=%s player_events=%d player_hits=%d player_karts=%d player_walls=%d player_held=%d player_deduped=%d player_escalated=%d player_episodes=%d player2_events=%d player2_hits=%d player2_karts=%d rival_events=%d rival_hits=%d rival_heard=%d rival_far=%d rival_budget_held=%d",
        self.mode,tostring(session.mode),h.events,h.hits,h.karts,h.walls,h.held,h.deduped,h.escalated,h.episodes,h2 and h2.events or -1,h2 and h2.hits or -1,h2 and h2.karts or -1,rk.events,rk.hits,c.heard.heard,c.heard.far,c.heard.held))
end
-- The second human drives itself: runtime.step is wrapped so that, in a co-op race with this probe, the two humans get their OWN inputs (the first idle, the second the pit pilot of the QA fixture, fed through
-- the same `player_inputs` table the devices fill) and are no longer driven by the autoplay AI.
local function install_runtime_hook(self)
    local runtime=require "game.main.runtime"
    if runtime.__s421_drive then runtime.__s421_drive.self=self;return end
    local real=runtime.step
    local hook={self=self}
    runtime.__s421_drive=hook
    runtime.step=function(session,input,dt,autoplay,player_inputs)
        local probe=hook.self
        if probe and probe.drive and session.mode=="coop" then
            local k=session.karts[probe.drive.kart]
            local p=k.pit
            local pilot=probe.drive.pilot
            pilot.time=pilot.time+dt
            if p and p.bay>0 then pilot.line=require("game.core.pit.bay_path").route(session.track,p.bay).points end
            local result=require("game.main.pit_probe").controls(pilot,{karts={k}},dt)
            if p and p.state=="PIT_APPROACH" and p.stop-p.s<7 then
                local bay=session.pit.anchors.bays[p.bay]
                result.steer=math.max(-1,math.min(1,require("game.core.math").angle(math.atan2(bay.x-k.x,bay.z-k.z)-k.yaw)*2))
            end
            result.pit=nil
            local idle={throttle=0,brake=0,steer=0,drift=false,jump=false}
            return real(session,input,dt,false,{[1]=idle,[probe.drive.kart]=result})
        end
        return real(session,input,dt,autoplay,player_inputs)
    end
end
local function menu_logic(self,session,state,t)
    local m=self.menu
    if not m then return end
    local k=session.karts[1]
    local p=k.pit
    if m.phase=="serving" and p and p.state=="PIT_SERVICING" and (p.service or 0)>=.5 then
        m.phase="sent"
        log("t=%.2f MENU in the middle of the service (%.3f): %s; %s; pit voices %d; the command follows",t,p.service,counts_text(state),music_text(),pit_voices())
        msg.post("app:/app#controller","ui_command",{command="main_menu"})
    end
end
function M.step(self,session,dt,state)
    self.wall=(self.wall or 0)+dt
    if self.done then return end
    -- a co-op race waits on its grid for a START RACE press (the grid panel of the shell): the probe presses it, once, as a player would
    if session.race.phase=="ready" and session.mode=="coop" and not self.released then
        self.released=true;log("RELEASE the grid of the co-op race");msg.post("#","shell_control",{command="release_grid"})
    end
    if session.race.phase~="racing" then
        if self.mode=="race_full" and self.racing_at and not self.done then finish(self,session,state) end       -- a natural race: ends with the race
        return
    end
    local app=require "game.app.state"
    local coop=self.mode=="coop" or self.mode=="coop_near" or self.mode=="coop_far" or self.mode=="coop_drive"
    if coop and session.mode~="coop" then
        -- the shell's own retry, the path the pause menu takes (voice_probe.lua does the same): the next race is co-op
        if not self.coop_asked then
            self.coop_asked=true
            app.launch=app.launch or {track_id=session.track.id,difficulty="headliner",assists={},mode="solo"}
            app.launch.mode="coop"
            app.launch.humans={{player_slot=1},{player_slot=2}}            -- two local players, the drivers by the roster (a co-op launch of the shell lists both)
            log("RETRY as co-op")
            msg.post("#","shell_control",{command="retry"})
        end
        return
    end
    local now=session.race.elapsed
    if not self.racing_at then self.racing_at=now;log("START mode=%s session=%s karts=%d",self.mode,tostring(session.mode),#session.karts) end
    local t=now-self.racing_at
    local karts=session.karts
    if self.rub then
        if t<self.rub.until_t then
            local a,b=karts[self.rub.a],karts[self.rub.b]
            -- alongside, 1.55 m to the left, drifting toward the player at the rub speed
            local fx,fz=math.sin(a.yaw),math.cos(a.yaw)
            b.x,b.z,b.y,b.yaw=a.x+fz*1.55,a.z-fx*1.55,a.y,a.yaw
            b.vx,b.vz=(a.vx or 0)-fz*self.rub.closing,(a.vz or 0)+fx*self.rub.closing
            b.speed=math.sqrt(b.vx*b.vx+b.vz*b.vz)
        else self.rub=nil end
    end
    if self.stand then
        local k=karts[1]
        k.x,k.z,k.y,k.yaw,k.vx,k.vz,k.vy,k.speed=self.stand.x,self.stand.z,self.stand.y,self.stand.yaw,0,0,0,0
        k.grounded,k.airtime=true,0
    end
    if self.hazard then
        local k=karts[1]
        k.x,k.z,k.y,k.yaw,k.vx,k.vz,k.vy,k.speed=self.hazard.x,self.hazard.z,self.hazard.y,self.hazard.yaw,0,0,0,0
        k.grounded,k.airtime=true,0
    end
    if self.mode=="pit" and self.stop_done_at and now>=self.stop_done_at+2 and not self.done and not self.finishing then self.finishing=true;table.insert(self.plan,self.index,{t,"done"}) end
    stops_logic(self,session,state,t,self.wall)
    if self.stops_done_at and self.wall-self.stops_done_at>=2 and not self.done and not self.finishing then self.finishing=true;table.insert(self.plan,self.index,{t,"done"}) end
    abort_logic(self,session,state,t,self.wall)
    menu_logic(self,session,state,t)
    if self.mode=="coop_drive" and self.stop_done_at and now>=self.stop_done_at+2 and not self.done and not self.finishing then self.finishing=true;table.insert(self.plan,self.index,{t,"done"}) end
    while self.plan[self.index] and t>=self.plan[self.index][1] do
        local step=self.plan[self.index]
        self.index=self.index+1
        local what=step[2]
        if what=="ram" then
            local a,b=karts[step[3]],karts[step[4]]
            ram(a,b,1.55,step[5])
            log("t=%.2f RAM kart %d rams kart %d at %.1f m/s (player speed %.1f)",t,step[3],step[4],step[5],a.speed or 0)
        elseif what=="pair" then
            local anchor=karts[1]
            local x,z=ahead(anchor,12)
            local a,b=karts[step[3]],karts[step[4]]
            a.x,a.z,a.y,a.yaw,a.vx,a.vz,a.grounded,a.airtime=x,z,anchor.y,anchor.yaw,anchor.vx or 0,anchor.vz or 0,true,0
            a.speed=anchor.speed
            ram(a,b,1.55,step[5])
            log("t=%.2f PAIR kart %d rams kart %d at %.1f m/s, 12 m ahead of the player",t,step[3],step[4],step[5])
        elseif what=="rub" then
            self.rub={a=step[3],b=step[4],closing=step[5],until_t=t+step[6]}
            log("t=%.2f RUB kart %d rubs kart %d at %.1f m/s for %.1f s",t,step[3],step[4],step[5],step[6])
        elseif what=="hazard" then
            local track=session.track
            local h
            for _,candidate in ipairs(track.timed_hazards or {}) do if candidate.kind=="press" then h=candidate;break end end
            if not h then log("NO press hazard on %s",tostring(track.id));self.index=#self.plan else
                local p=track.points[h.node]
                local wall=(p.width or track.width)/2+(p.shoulder or track.shoulder)-.25
                local lateral=h.side*(wall-1.2)
                self.hazard={x=p.x+math.cos(p.yaw)*lateral,z=p.z-math.sin(p.yaw)*lateral,y=(p.y or 0)+.28,yaw=p.yaw}
                for i=2,#karts do karts[i].x,karts[i].z=3000+i*30,3000;session.race.drivers[i].finished=true end        -- nobody else near
                log("t=%.2f HAZARD the player stands in the footprint of %s (node %d, side %d, period %.2f s)",t,h.id,h.node,h.side,h.period or 0)
            end
        elseif what=="crew" then
            local target=karts[3]
            local fx,fz=math.cos(target.yaw),-math.sin(target.yaw)
            self.stand={x=target.x+fx*7,z=target.z+fz*7,y=target.y,yaw=target.yaw}
            log("t=%.2f CREW kart 3 is serviced in bay %s at (%.1f, %.1f); the player stands 7 m beside it",t,tostring(target.pit and target.pit.bay),target.x,target.z)
        elseif what=="stage_crews" then
            local bays=session.pit.anchors.bays
            local last=#bays
            local duration=4.0
            local first
            for n=0,3 do
                local k=stage(session,3+n,last-n,duration)
                first=first or k
            end
            local fx,fz=math.cos(first.yaw),-math.sin(first.yaw)
            self.stand={x=first.x+fx*8,z=first.z+fz*8,y=first.y,yaw=first.yaw}
            local spread={}
            for n=0,3 do local k=karts[3+n];spread[#spread+1]=string.format("kart %d bay %d %.1f m",3+n,last-n,math.sqrt((k.x-self.stand.x)^2+(k.z-self.stand.z)^2)) end
            log("t=%.2f CREWS four services at once, the player 8 m beside the first: %s",t,table.concat(spread,", "))
        elseif what=="stage_stops" then
            local bays=session.pit.anchors.bays
            local first=stage(session,3,#bays,2.2)
            local fx,fz=math.cos(first.yaw),-math.sin(first.yaw)
            self.stand={x=first.x+fx*8,z=first.z+fz*8,y=first.y,yaw=first.yaw}
            self.stops={n=1,active=true,duration={2.2,3.0,2.6}}
            log("t=%.2f STOP 1 of 3 begins (duration 2.2 s); the player stands 8 m beside the bay",t)
        elseif what=="stage_abort" then
            local k=stage(session,1,#session.pit.anchors.bays,4.0)
            self.ab={phase="serving"}
            log("t=%.2f ABORT the player's kart is serviced in the last bay (duration 4.0 s); pause at 0.30, abort at 0.55",t)
        elseif what=="stage_menu" then
            stage(session,1,#session.pit.anchors.bays,4.0)
            self.menu={phase="serving"}
            log("t=%.2f MENU the player's kart is serviced in the last bay (4.0 s); at service 0.50 the pause menu's main menu command follows",t)
        elseif what=="stage_coop_drive" then
            install_runtime_hook(self)
            local controller=require "game.core.kart.controller"
            local query=require "game.core.track.query"
            local track=session.track
            local node=track.pitlane.entry_node
            controller.reset(karts[2],query.spawn(track,node,0))
            local k=karts[2]
            local point=track.points[node]
            k.vx,k.vz,k.speed=math.sin(point.yaw)*12,math.cos(point.yaw)*12,12
            local gate=1
            for i,g in ipairs(track.checkpoints) do if g.node<=node then gate=i end end
            local d=session.race.drivers[2]
            d.last_gate,d.next_gate,d.passed=gate,gate%#track.checkpoints+1,gate-1
            local p=track.pitlane.points[1]
            k.x,k.z,k.yaw=p.x,p.z,track.pitlane.segments[1].yaw
            k.y=.28;k.vx,k.vz=math.sin(k.yaw)*12,math.cos(k.yaw)*12
            k.tyres=require("game.core.pit.tyres").new("dry");k.tyres.condition=.2
            local line={};for i,q in ipairs(track.pitlane.points) do line[i]=q end
            for i=1,8 do line[#line+1]=track.points[(track.pitlane.exit_node+i-1)%#track.points+1] end
            self.drive={pilot={line=line,o={},mode="lane",speed=19,pace=1,time=0},kart=2}
            -- the first human stands 10 m beside the first bay: its crew is in the picture (pit_service.lua makes crews near the FIRST kart)
            local bay=session.pit.anchors.bays[1]
            self.stand={x=bay.x+math.cos(bay.yaw)*10,z=bay.z-math.sin(bay.yaw)*10,y=.28,yaw=bay.yaw}
            require("game.core.pit.manager").request(session,2,k)
            events.on(session.bus,"pit_stop_done",function(d) if d.driver_id==2 then self.stop_done_at=session.race.elapsed;log("pit_stop_done of the second human at race time %.2f",session.race.elapsed) end end)
            log("t=%.2f COOPDRIVE the second human is at the pit entry on worn tyres and has asked for a stop; the first human stands 10 m beside bay 1",t)
        elseif what=="stage_coop" then
            local bays=session.pit.anchors.bays
            local k=stage(session,2,#bays,4.0)
            local distance=step[3]
            if distance<=40 then
                local fx,fz=math.cos(k.yaw),-math.sin(k.yaw)
                self.stand={x=k.x+fx*distance,z=k.z+fz*distance,y=k.y,yaw=k.yaw}
            else
                local p=far_point(session,k,distance+30)
                self.stand={x=p.x,z=p.z,y=p.y,yaw=p.yaw}
            end
            log("t=%.2f COOP the second human is serviced in bay %d, the first human stands %.0f m away (session %s)",t,#bays,math.sqrt((k.x-self.stand.x)^2+(k.z-self.stand.z)^2),tostring(session.mode))
        elseif what=="pit_request" then
            require("game.core.pit.manager").request(session,1,karts[1])                        -- the request of the player's button
            events.on(session.bus,"pit_stop_done",function() self.stop_done_at=session.race.elapsed;log("pit_stop_done at race time %.2f",session.race.elapsed) end)
            log("t=%.2f REQUEST the player asks for a stop (pit state %s)",t,tostring(karts[1].pit and karts[1].pit.state))
        elseif what=="done" then
            finish(self,session,state)
        end
    end
end
return M
