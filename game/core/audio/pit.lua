-- The sounds of a pit stop, as the VISIBLE service plays them (Sprint 4, S4-20). Presentation only: it reads the pit state of the karts and plays sounds; strategy, duration and every rule stay in game/core/pit.
--
-- What the player sees (game/core/racers/pit_service.lua): four technicians and four spare wheels move by ONE normalized clock, the service fraction `p.service` (0..1 over the stop's own duration,
-- 2 to 4 s, pitstop.json), through ONE function, `service_motion.sample(t)`: the wheels (old_out, old_back, new_out, new_ahead), the tools (`tool`), the crew (`working`) and the seat of the new tyres
-- (`fitted`); the technicians' clips are scrubbed by the same fraction (a clip of 4.03 s whose `tool` is visible from 0.149 to 0.289 and from 0.769 to 0.893 and whose hands move fastest at 0.281 and 0.760:
-- the same windows, measured in the GLB, docs/engineering/audio-sprint-4/pitstop-audio-event-contract.md). So the MARKERS of a stop are read off `service_motion.sample` itself: the sound has no
-- timer and no number of its own, and cannot drift from the picture if the picture is retimed. The four wheels move together (one curve for all four), so every marker is ONE sound, not four.
--
-- Before this package pit.lua knew three moments (the wrench at 0.14 and 0.76, the mount at 0.74) as numbers of its own; the wheels coming off, being laid down and arriving at the hub (the actions of
-- GM-PIT-05 and GM-PIT-06, the sounds were registered since S4-09) stayed silent, a service that began late (a restart, a hitch) played its past all at once, an AI service was heard linearly out to 32 m
-- without a pan and even when its crew was not shown (the picture shows the nearest two services only), and a request for a stop made no sound at all.
local audio=require "game.core.audio.service"
local motion=require "game.core.racers.service_motion"
local viewers=require "game.core.environment.viewers"
local listener_model=require "game.core.audio.listener"
local M={}
-- ---- the markers of the service, read off the visible motion -----------------------------------------------------------------------------------------------------------------------------------------
M.STEP=1/2000
local function round3(v) return math.floor(v*1000+.5)/1000 end
-- name -> the fraction of the service at which it happens. Scanned once, from the channels the picture moves by: `tool` (the nuts), `old_out` (the old wheels leave the hubs), `old_back` (they are carried
-- away), `new_ahead` (the new wheels are brought to the hub), `fitted` (they sit), `working` (the crew steps back).
function M.scan()
    local marks,tools={}, 0
    local p=motion.sample(0)
    local maximum=p.old_back
    for i=1,2000 do
        local t=i*M.STEP
        local s=motion.sample(t)
        if s.tool and not p.tool then tools=tools+1;marks["tool_on_"..tools]=round3(t) end
        if p.tool and not s.tool then marks["tool_off_"..tools]=round3(t) end
        if p.old_out==0 and s.old_out>0 and not marks.wheels_off then marks.wheels_off=round3(t-M.STEP) end
        if p.old_back==0 and s.old_back<0 and not marks.old_back then marks.old_back=round3(t-M.STEP) end
        if s.old_back==-.65 and p.old_back~=-.65 and not marks.old_down then marks.old_down=round3(t) end                 -- the old wheels have arrived where they are put down
        if p.new_ahead>0 and s.new_ahead==0 and not marks.new_at_hub then marks.new_at_hub=round3(t) end                  -- the new wheels have arrived at the hubs
        if s.fitted and not p.fitted and not marks.new_seated then marks.new_seated=round3(t) end                         -- they are on (the tyres are fresh from here, pit/manager.lua)
        if t>.5 and s.working<p.working and not marks.crew_back then marks.crew_back=round3(t-M.STEP) end                  -- the crew steps back from the car
        p=s
    end
    return marks
end
M.MARKS=M.scan()
-- The actions that make a sound: a marker, the sound, what it is. EVERY entry is a visible movement; there is no entry for a movement the picture does not show (the crew's step back, the entry and
-- exit of the lane, the halt: they make no sound of their own, see the contract).
M.ACTIONS={
    {marker="tool_on_1",sound="pit_wrench",what="the tools go on the nuts: loosening",wrench=true},
    {marker="wheels_off",sound="pit_wheel_off",what="the four old wheels leave the hubs"},
    {marker="old_down",sound="pit_wheel_laydown",what="the old wheels are put down"},
    {marker="new_at_hub",sound="pit_wheel_fit",what="the four new wheels arrive at the hubs"},
    {marker="new_seated",sound="pit_mount",what="the new wheels sit"},
    {marker="tool_on_2",sound="pit_wrench",what="the tools go on the nuts: tightening",wrench=true},
}
for _,a in ipairs(M.ACTIONS) do a.at=M.MARKS[a.marker];assert(a.at,"pit.lua: the visible service has no marker "..a.marker) end
-- ---- the rules of hearing ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
M.HUMAN_GAIN=.75                       -- the player's own crew (as before)
M.AI_GAIN=.45                          -- another racer's crew at the listener's feet, as before S4-20; it falls LINEARLY to zero at M.RANGE (the loudness these crews always had: a square law like the other world sounds
                                       -- would have made them quieter from 10 m on); only the pan is new (the listener model)
M.RANGE=32                             -- m
M.AUDIBLE=.02                          -- a crew whose level is below this is not played (a voice for a sound nobody hears; the linear curve reaches it at 30.6 m)
M.AI_PRIORITY=50                       -- the voice priority of another racer's crew (the sounds' own is 70: the player's crew, collisions and the like are kept when the category is full)
M.LATE=.25                             -- s: a moment is played at most this late; a service that is first seen at 0.8 plays nothing of 0.14 to 0.76 (a restart, a hitch), never all at once
M.VISIBLE_RANGE,M.VISIBLE_SERVICES,M.VISIBLE_LANE=90,2,36          -- the rule of racers/pit_service.lua M.step: a crew is shown for the nearest two services within 90 m of a viewer (a camera's kart, viewers.lua) that are less than 36 m from their bay
local ACTIVE={PIT_APPROACH=true,PIT_STOPPED=true,PIT_SERVICING=true,PIT_RELEASE=true}
-- The services whose crew is on the screen: kart index -> distance (m) to the followed kart (the listener). An AI service whose crew is not shown is not heard (a sound would suggest a crew that is not there).
-- "Shown" follows pit_service.lua (S4-E5, A-18): the two nearest services within 90 m of the karts a camera looks at (viewers.lua: the capture target, else every human kart, else kart 1), by the distance to
-- the NEAREST of them; the distance that is returned (for the gain of another racer's crew) is the one to the listener.
local scratch={}
function M.visible(session)
    local list={}
    local focus=session.karts[session.devcap_target or 1]
    if not focus then return {} end
    local seen,n=viewers.list(session,scratch)
    for i,k in ipairs(session.karts) do
        local p=k.pit
        if p and ACTIVE[p.state] and (p.bay or 0)>0 and (p.stop or 0)-(p.s or 0)<M.VISIBLE_LANE then
            local d=viewers.d2(seen,n,k.x,k.z)
            if d<M.VISIBLE_RANGE^2 then list[#list+1]={i=i,d=d,listener=(k.x-focus.x)^2+(k.z-focus.z)^2} end
        end
    end
    table.sort(list,function(a,b) return a.d<b.d end)
    local keep={}
    for r=1,math.min(M.VISIBLE_SERVICES,#list) do keep[list[r].i]=math.sqrt(list[r].listener) end
    return keep
end
-- gain and pan of a crew for the listener (the followed kart). A crew is heard only where the picture shows it, the player's own included (a sound for a crew that is not there would suggest one). Since S4-E5
-- the picture shows the second human's crew on ITS screen wherever that kart is, so it is heard too: the player's own crew is at the player's level and not panned, whoever's it is.
local function placed(session,i,human,visible)
    if not visible[i] then return 0,0 end
    if human then return M.HUMAN_GAIN,0 end
    local focus=session.karts[session.devcap_target or 1]
    local l=listener_model.of(focus)
    local k=session.karts[i]
    return math.max(0,1-visible[i]/M.RANGE)*M.AI_GAIN,l and listener_model.pan(l,k.x,k.z) or 0
end
-- cues = asked of the voice service, heard = the service started a voice, refused = it did not (its limit of one voice for a sound, a full category), masked = not asked at all because a nearer or more
-- important crew holds the one voice the sound has, taken = the player's cue took the voice from another racer's crew
local function counts() return {services=0,cues=0,heard=0,refused=0,masked=0,taken=0,late=0,unseen=0,far=0,requests=0,cancels=0,picks=0} end
-- the state of one kart: when its service was last seen (service fraction, -1 outside a service), the markers it has played, the request state it was in
local function record() return {t=-1,fired={},state="RACING",pick=nil} end
-- How many voices of `sound` are sounding, and the voice of another racer's crew among them (the one a player's cue may take)
local function sounding(sound,owner)
    local n,other=0,nil
    for _,h in pairs(audio.voices and audio.voices.active or {}) do
        if h.id==sound then n=n+1;if h.owner~=owner and not other then other=h end end
    end
    return n,other
end
local registry=require "game.content.audio.sounds"
-- Play one moment: ask the voice service only when it can say yes (a sound has a limit of voices, the wheel sounds one: S4-20's own engine run asked for twelve sounds of four crews and the service refused
-- three, which the first counters did not show), the player's crew takes the voice of another racer's crew when they meet, another racer's crew waits for the one that holds it.
function M.play(state,c,cue)
    local a=cue.action
    local options={owner=cue.kart,gain=cue.gain,pan=cue.pan}
    if a.wrench then options.pitch=.45/math.max(.15,cue.duration*.13) end          -- the sound is as long as the window of the tool (the length of pit_wrench is 0.45 s)
    if not cue.human then options.priority=M.AI_PRIORITY end
    local limit=registry[a.sound] and registry[a.sound].max_voices or 1
    local n,other=sounding(a.sound,cue.kart)
    local taken=false
    if n>=limit then
        if cue.human and other and audio.voices then audio.voices.stop(other);taken=true;c.taken=c.taken+1
        else c.masked=c.masked+1;return end
    end
    local handle=audio.play_world(a.sound,options)
    c.cues=c.cues+1
    if handle then c.heard=c.heard+1 else c.refused=c.refused+1 end
    if state.on_pit_cue then state.on_pit_cue(cue.kart,a.marker,a.sound,cue.gain,cue.pan,cue.service,"PIT_SERVICING",cue.duration,handle~=nil,taken) end
end
-- ---- the pit limiter (A-19) --------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- The speed cap of the lane (pit/manager.lua M.cap) binds a kart from the speed limit marker (state PIT_SPEED_LIMITED) to the end of the lane (PIT_MERGE, the last 2 m, then RACING). The player's own kart
-- ENGAGES the limiter on the first step in a limited state and RELEASES it on the first step of PIT_MERGE. PIT_SPEED_LIMITED itself lasts ONE step in the real engine (PIT_APPROACH follows 0.01 s later), so the
-- edge is "the first limited state seen", whichever it is. A kart seen first in PIT_MERGE (a session that began there) engaged nothing and releases nothing; a stop that leaves the limited states by another
-- way than PIT_MERGE (the lane left for RACING) releases once. It is SILENT until the game has a registered sound `pit_limiter_on` / `pit_limiter_off` (S4-09 registers one after the owner's listening, A-19);
-- every edge is counted either way (`silent`), so an engine run shows the edges without the sounds. Presentation only: it reads the state of the pit, it changes nothing.
M.LIMITER={on="pit_limiter_on",off="pit_limiter_off"}
M.LIMITER_GAIN=M.HUMAN_GAIN
M.LIMITED={PIT_SPEED_LIMITED=true,PIT_APPROACH=true,PIT_WAITING=true,PIT_STOPPED=true,PIT_SERVICING=true,PIT_RELEASE=true,PIT_EXIT=true,PIT_MERGE=true}
-- the states a kart ENTERS the limit in; a kart first seen deeper in the lane (a staged probe, a restored state) is bound by the limit without having engaged it just now: it makes no engage sound but is released at the end
M.ENGAGING={PIT_SPEED_LIMITED=true,PIT_APPROACH=true,PIT_WAITING=true}
local function limiter_counts() return {on=0,off=0,silent=0,refused=0,joined=0} end
local function limiter_step(state,mine,i,rec,now)
    local phase,which=rec.limiter,nil
    if phase==nil then
        if M.ENGAGING[now] then rec.limiter="on";which="on"
        elseif M.LIMITED[now] and now~="PIT_MERGE" then rec.limiter="on";mine.limiter.joined=mine.limiter.joined+1 end
    elseif phase=="on" then
        if now=="PIT_MERGE" or not M.LIMITED[now] then rec.limiter="done";which="off" end
    elseif not M.LIMITED[now] then rec.limiter=nil end            -- released: back on the track, the next stop engages again
    if not which then return end
    local sound,lc=M.LIMITER[which],mine.limiter
    local registered=registry[sound]~=nil
    local handle
    if not registered then lc.silent=lc.silent+1
    else
        handle=audio.play_world(sound,{owner=i,gain=M.LIMITER_GAIN,pan=0})
        if handle then lc[which]=lc[which]+1 else lc.refused=lc.refused+1 end
    end
    if state.on_pit_limiter then state.on_pit_limiter(i,which,sound,now,registered,handle~=nil) end
end
-- the order of the moments of one frame (the player's crew first, then by distance, then by kart): a function of its own, so that a frame does not make a new one
local function by_priority(a,b) if a.human~=b.human then return a.human end if a.distance~=b.distance then return a.distance<b.distance end return a.kart<b.kart end
function M.step(state,session)
    local mine=state.pit_audio
    if not mine then mine={karts={},counts=counts(),limiter=limiter_counts()};state.pit_audio=mine end
    local c=mine.counts
    -- (S4-39) what the picture shows of the crews is worked out only in a frame in which a crew is at work (visible is only read for a kart in PIT_SERVICING): in most frames of a race nobody is
    local visible
    local duck=false
    local pending
    for i,k in ipairs(session.karts) do
        local p=k.pit
        local rec=mine.karts[i]
        if not rec then rec=record();mine.karts[i]=rec end
        local human=session.participants and session.participants[i] and session.participants[i].type=="human"
        local now=p and p.state or "RACING"
        -- the player's request: made (the way out of RACING is the request: a kart at the mouth of the lane is already in PIT_ENTRY when the audio sees it), taken back before the lane, and the next set chosen
        -- in the lane (pit/manager.lua M.request / cycle_pick)
        if human then
            if rec.state=="RACING" and now~="RACING" then c.requests=c.requests+1;if audio.play_ui then audio.play_ui("confirm",{gain=.6}) end;if state.on_pit_cue then state.on_pit_cue(i,"request","confirm",.6,0,0,now,0) end
            elseif rec.state=="PIT_REQUESTED" and now=="RACING" then c.cancels=c.cancels+1;if audio.play_ui then audio.play_ui("back",{gain=.6}) end;if state.on_pit_cue then state.on_pit_cue(i,"cancel","back",.6,0,0,now,0) end end
            local pick=p and p.pick
            if pick and rec.pick and pick~=rec.pick and now~="RACING" and now~="PIT_REQUESTED" then c.picks=c.picks+1;if audio.play_ui then audio.play_ui("navigate",{gain=.5}) end;if state.on_pit_cue then state.on_pit_cue(i,"pick","navigate",.5,0,0,now,0) end end
            rec.pick=pick
        end
        rec.state=now
        if human then limiter_step(state,mine,i,rec,now) end
        if p and now=="PIT_SERVICING" then
            local t=p.service or 0
            local duration=p.duration or 3
            duck=duck or human
            if rec.t<0 then c.services=c.services+1 end
            visible=visible or M.visible(session)
            local gain,pan=placed(session,i,human,visible)
            for _,a in ipairs(M.ACTIONS) do
                if not rec.fired[a.marker] and t>=a.at then
                    rec.fired[a.marker]=true
                    if (t-a.at)*duration>M.LATE then c.late=c.late+1                    -- the moment is past
                    elseif gain<M.AUDIBLE then if visible[i] then c.far=c.far+1 else c.unseen=c.unseen+1 end
                    else pending=pending or {};pending[#pending+1]={kart=i,action=a,gain=gain,pan=pan,human=human,service=t,duration=duration,distance=visible[i] or 0} end
                end
            end
            rec.t=t
        else rec.t=-1;if next(rec.fired)~=nil then rec.fired={} end end          -- (S4-39) an empty set stays the one it is
    end
    -- the moments of this frame, the player's crew first, then the others by distance: the voice service gives a sound with one voice to whoever asks first, so the order is the decision
    if pending then
        table.sort(pending,by_priority)
        for _,cue in ipairs(pending) do M.play(state,c,cue) end
    end
    if (state.pit_music_duck or false)~=duck then          -- (nil is "not ducked": the first frame of a race no longer sends a release for a duck that never began)
        state.pit_music_duck=duck;audio.music_hook("duck",{reason="pit_service",active=duck})
    end
end
return M
