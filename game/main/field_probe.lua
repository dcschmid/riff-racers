-- Development-only stress test of a full field of twelve drivers in the REAL engine (Sprint 4, S4-15). It runs inside the audible fixture race (racing.audio_probe=fixture,
-- racing.field_probe=stress; RIFF_FIELD_PROBE=1 for tools/validation/audio_probe.py) and takes over the eleven rivals after the start: they are parked and moved by a script around the
-- player (who drives by the AI as in any autoplay race). Only the PLACES of the rivals are scripted, so the sound sees what a dense field really gives it: a grid block, streams of rivals that
-- pass the player at different speeds, a pair that weaves, a burst of all eleven arriving in one frame, and an empty road. The audio code is untouched, it reads the karts as always.
--
-- It writes one `FIELD_PROBE phase=... ` line per phase (what the audio did in it: rivals in earshot, rival voices, starts, swaps, the cost of the audio update per physics step; no frame times: it runs in fixed_update, see tools/audio_pipeline/field_cost.py for those) and
-- FIELD_PROBE_PASS when the budgets held: managed voices <= 33, sfx <= 20, rival voices <= the model's maximum, the registry consistent, no refused start, nothing left after the unload.
local audio=require "game.core.audio.service"
local sounds=require "game.content.audio.sounds"
local M={}
local function log(fmt,...) print("FIELD_PROBE "..string.format(fmt,...)) end

-- the phases, in seconds after the start of the race
local PHASES={
    {name="grid",length=8},        -- all eleven rivals in a block around the player (2 columns, rows 8 m apart), moving with it
    {name="streams",length=15},    -- three lanes of rivals that pass the player at -3, +4 and +8 m/s relative speed, wrapping round at +-45 m: continuous changes of rank
    {name="weave",length=8},       -- a pair that weaves around 20 m ahead (+-1.5 m at 0.7 Hz), the others far away
    {name="burst",length=8},       -- all eleven arrive within 6 to 12 m in ONE frame, stay 3 s, and are gone in one frame
    {name="empty",length=5},       -- nobody in earshot
}
local TOTAL=0;for _,p in ipairs(PHASES) do TOTAL=TOTAL+p.length end

function M.new()
    return {time=0,phase=0,racing_at=nil,steps=0,start={},results={},done=false,bad=0}
end

-- a place `along` metres ahead of the player and `side` metres to its left, with a velocity relative to the player's
local function place(player,rival,along,side,relative)
    local fx,fz=math.sin(player.yaw),math.cos(player.yaw)
    rival.x=player.x+fx*along+fz*side
    rival.z=player.z+fz*along-fx*side
    rival.vx=(player.vx or 0)+fx*(relative or 0)
    rival.vz=(player.vz or 0)+fz*(relative or 0)
    rival.speed=math.sqrt(rival.vx^2+rival.vz^2)
    rival.yaw=player.yaw
end
local function far(player,rival,n) place(player,rival,300+n*10,200,0) end

local function snapshot(state,session)
    local f=state.engine.field
    local d=audio.debug()
    -- refused starts of the engine sounds (the rivals and the player's layers): what the field is about. The throttled refusals of the crowd (one voice, two sources) are not counted.
    local engine_denied=0
    for key,count in pairs(d.denied_by) do if key:find(":engine_",1,true) then engine_denied=engine_denied+count end end
    return {starts=f.starts,swaps=f.swaps,leaves=f.leaves,near_frames=f.near_frames,near_covered=f.near_covered,crowded=f.crowded_frames,level_voiced=f.level_voiced,level_total=f.level_total,
        update_sum=state.update_sum,updates=state.updates,failed=state.engine.failed,loop_started=d.loop_started,loop_ended=d.loop_ended,denied=engine_denied}
end

-- who is near the player (within 20 m) and whether the audio has given it a voice (V), is fading it out (L) or has none (-): the picture behind the counters
local function who(self,session,state,tag)
    local listener=require "game.core.audio.listener"
    local parts={}
    for i=2,#session.karts do
        local o=session.karts[i]
        local d=listener.locate(listener.main,o.x,o.z)
        if d<20 then
            local rec=state.engine.rivals[i]
            parts[#parts+1]=string.format("%d:%.1f%s%s",i,d,rec and rec.h and "V" or "-",rec and rec.leaving and "L" or "")
        end
    end
    log("WHO %s t=%.2f near=%s",tag,self.time,table.concat(parts," "))
end

local function count_rival_voices() local n=0;for _,h in pairs(audio.voices.active) do if h.id=="engine_opponent" then n=n+1 end end;return n end

function M.step(self,session,dt,state)
    if self.done then return end
    if session.race.phase~="racing" then return end
    local player=session.karts[1]
    if not self.racing_at then
        assert(#session.karts==12,"the field probe needs the twelve-driver field ("..#session.karts..")")
        self.racing_at=true
        for i=2,#session.karts do session.race.drivers[i].finished=true end        -- parked: they no longer drive, the script places them
        log("START racers=%d w=%.3f",#session.karts,socket.gettime())
        self.start=snapshot(state,session);self.phase=1;self.phase_time=0;self.phase_start=self.start
        self.steps=0;self.max_rivals=0;self.max_in_range=0;self.rival_peak=0
    end
    self.time=self.time+dt;self.phase_time=self.phase_time+dt
    local phase=PHASES[self.phase]
    local t=self.phase_time
    local karts=session.karts
    if phase.name=="grid" then
        for i=2,12 do local n=i-2;place(player,karts[i],-20+8*math.floor(n/2),(n%2==0) and 2.5 or -2.5,0) end
    elseif phase.name=="streams" then
        local speeds={-3,4,8}
        for i=2,12 do
            local lane=(i-2)%3;local n=math.floor((i-2)/3)
            local along=((-45+n*24+speeds[lane+1]*t+45)%90)-45
            place(player,karts[i],along,(lane-1)*4.5,speeds[lane+1])
        end
    elseif phase.name=="weave" then
        for i=2,12 do far(player,karts[i],i) end
        local w=1.5*math.sin(2*math.pi*.7*t)
        place(player,karts[2],21+w,2,0);place(player,karts[3],21-w,-2,0)
        for n=0,2 do place(player,karts[4+n],6+n*3,-2.5+n*2.5,0) end             -- three steady rivals close by, as in the unit test
    elseif phase.name=="burst" then
        if t>=2 and t<5 then
            for i=2,12 do local n=i-2;local a=n/11*2*math.pi;place(player,karts[i],math.cos(a)*(6+n%3*3),math.sin(a)*(6+n%3*3),0) end
        else for i=2,12 do far(player,karts[i],i) end end
    else
        for i=2,12 do far(player,karts[i],i) end
    end
    -- what the sound makes of it: the number of rival voices in every step. (This runs in fixed_update: dt is the constant physics step, so there is no frame time here; the real frame times of a run come from RR_PERF.)
    local rivals=count_rival_voices()
    if rivals>self.rival_peak then self.rival_peak=rivals end
    local maximum=sounds.engine_opponent.max_voices
    if rivals>maximum then self.bad=self.bad+1;log("FAIL %d rival voices alive (maximum %d)",rivals,maximum) end
    self.steps=self.steps+1
    if not self.last_who or self.time-self.last_who>=2 then self.last_who=self.time;who(self,session,state,phase.name) end
    if state.engine.field.in_range>self.max_in_range then self.max_in_range=state.engine.field.in_range end
    if t>=phase.length then
        local now=snapshot(state,session);local a=self.phase_start
        local audio_ms=(now.updates>a.updates) and (now.update_sum-a.update_sum)/(now.updates-a.updates) or 0
        local carried=(now.level_total>a.level_total) and (now.level_voiced-a.level_voiced)/(now.level_total-a.level_total) or 1
        log("phase=%s seconds=%.1f steps=%d audio_ms_mean=%.3f in_range_peak=%d rival_voices_peak=%d starts=%d swaps=%d leaves=%d near=%d/%d crowded=%d level_carried=%.3f refused=%d w=%.3f",
            phase.name,t,self.steps,audio_ms,self.max_in_range,self.rival_peak,now.starts-a.starts,now.swaps-a.swaps,now.leaves-a.leaves,
            now.near_covered-a.near_covered,now.near_frames-a.near_frames,now.crowded-a.crowded,carried,now.failed-a.failed+now.denied-a.denied,socket.gettime())
        self.results[#self.results+1]={name=phase.name,starts=now.starts-a.starts,swaps=now.swaps-a.swaps,leaves=now.leaves-a.leaves,rival_peak=self.rival_peak,in_range=self.max_in_range,
            near_covered=now.near_covered-a.near_covered,near_frames=now.near_frames-a.near_frames,crowded=now.crowded-a.crowded,failed=now.failed-a.failed,denied=now.denied-a.denied}
        self.phase_start=now;self.phase=self.phase+1;self.phase_time=0;self.steps=0;self.rival_peak=0;self.max_in_range=0
        if self.phase>#PHASES then
            self.done=true
            local summary=audio.debug();local report=audio.voices.audit()
            local ok=summary.peak<=33 and audio.voices.count("sfx")<=20 and audio.voices.peak_by_category.sfx<=20 and self.bad==0
            local consistent=report.without_play_id+report.duplicate_components+report.duplicate_owners==0
            log("TOTAL seconds=%.1f managed_peak=%d peak_sfx=%d peak_ambience=%d starts=%d swaps=%d leaves=%d refused=%d engine_failed=%d stale=%d unconfirmed=%d audit=%s",
                self.time,summary.peak,summary.peak_by_category.sfx,summary.peak_by_category.ambience,now.starts-self.start.starts,now.swaps-self.start.swaps,now.leaves-self.start.leaves,
                now.failed-self.start.failed+now.denied-self.start.denied,state.engine.failed,summary.stale_callbacks,summary.stop_unconfirmed,consistent and "ok" or "BAD")
            require("game.core.audio.session").stop()
            -- what survives the unload: the soundtrack is the music module's (it ends with the race scene, not with session.stop), so it is counted apart; every other voice is a leak
            local left,music,rest=0,0,{}
            for _,h in pairs(audio.voices.active) do
                if h.category=="music" then music=music+1 else left=left+1;rest[#rest+1]=h.id..":"..tostring(h.bank)..":"..tostring(h.category) end
            end
            table.sort(rest)
            log("UNLOAD voices_left=%d music_voices=%d left_ids=%s",left,music,#rest>0 and table.concat(rest,",") or "-")
            if ok and consistent and left==0 then print("FIELD_PROBE_PASS");sys.exit(0) else log("FAIL budgets: ok=%s consistent=%s left=%d",tostring(ok),tostring(consistent),left);sys.exit(1) end
        end
    end
end
return M
