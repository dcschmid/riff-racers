-- Development-only probe of the contact sounds in the REAL engine (Sprint 4, S4-19). It runs inside the audible fixture race (racing.audio_probe=fixture, racing.contact_probe=<mode>, racing.audio_state=1
-- for the recorder lines AUDIO_CONTACT / AUDIO_CUE; tools/audio_pipeline/contact_probe_run.py starts it) and, like the field probe, only scripts the PLACES of the karts: everything the sound sees is
-- what the game itself sends (race/contact.lua with the real kart response, gimmicks.lua for the hazards). The audio code is untouched.
--   karts    a rival rams the player at 6, 11 and 3 m/s (the player drives by the AI); two rivals ram each other near the player; a rival rubs the player at 0.7 m/s for two seconds
--   coop     the next race is a co-op race (the shell's own retry); then the SECOND human rams a rival at 11 m/s and a first-human ram of 6 m/s follows
--   hazard   the player stands in the footprint of the first press of the track for ten seconds: the hazard strikes it again and again (hazard_hit), the ambience plays its own cues
--   crew     (S4-20, pit_queue fixture) the player stands 7 m beside the bay in which kart 3 is serviced: the crew of ANOTHER racer, heard from a few metres
--   watch    (S4-20) nothing is scripted; 75 s of the race, then the counters (with racing.qa_scenario=ai_pitstop: an AI kart stops in a bay while the player drives by)
--   pit      (S4-20, with racing.qa_scenario=pitstop: the player on worn tyres at the pit entry, the pit probe's pilot drives the lane) the player's request for a stop, the very call the T binding makes
--            (pit/manager.lua M.request); the real stop follows (state machine, service motion, crew); the probe ends when the stop is merged back into the race
-- Writes `CONTACT_PROBE ...` lines and `CONTACT_PROBE_DONE mode=... hits=... karts=... ...` with the counters of the audio session at the end (the debug line AUDIO_HITS only prints every 5 s).
local events=require "game.core.audio.events"
local M={}
local function log(fmt,...) print("CONTACT_PROBE "..string.format(fmt,...)) end
local PLANS={
    karts={{3,"ram",1,2,6},{6,"ram",1,2,11},{9,"ram",1,2,3},{12,"pair",3,4,8},{15,"rub",1,5,.7,2},{20,"done"}},
    coop={{3,"ram",2,3,11},{6,"ram",1,4,6},{10,"done"}},
    hazard={{1,"hazard"},{13,"done"}},
    pit={{.5,"pit_request"}},
    crew={{.2,"crew"},{9,"done"}},       -- (S4-20, with racing.qa_scenario=pit_queue: kart 3 stands in the last bay, serviced by a real crew) the player is put 7 m beside that bay and stays there
    watch={{75,"done"}},                -- (S4-20) nothing is scripted: the race runs for 75 s (an AI stop of the QA scenario near the player) and the counters are printed
}
function M.new(mode)
    if not PLANS[mode] then error("racing.contact_probe: karts, coop, hazard, pit, crew or watch (got "..tostring(mode)..")") end
    return {mode=mode,plan=PLANS[mode],index=1,racing_at=nil,coop_asked=false,rub_until=-1,done=false}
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
function M.step(self,session,dt,state)
    if self.done then return end
    -- a co-op race waits on its grid for a START RACE press (the grid panel of the shell): the probe presses it, once, as a player would
    if session.race.phase=="ready" and session.mode=="coop" and not self.released then
        self.released=true;log("RELEASE the grid of the co-op race");msg.post("#","shell_control",{command="release_grid"})
    end
    if session.race.phase~="racing" then return end
    local app=require "game.app.state"
    if self.mode=="coop" and session.mode~="coop" then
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
    if self.mode=="pit" and self.stop_done_at and now>=self.stop_done_at+2 and not self.done then self.plan[#self.plan+1]={t,"done"} end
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
        elseif what=="pit_request" then
            require("game.core.pit.manager").request(session,1,karts[1])                        -- the request of the player's button
            events.on(session.bus,"pit_stop_done",function() self.stop_done_at=session.race.elapsed;log("pit_stop_done at race time %.2f",session.race.elapsed) end)
            log("t=%.2f REQUEST the player asks for a stop (pit state %s)",t,tostring(karts[1].pit and karts[1].pit.state))
        elseif what=="done" then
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
    end
end
return M
