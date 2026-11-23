-- Development-only protocol of the native voice API in the REAL engine (Sprint 4, S4-14). It runs instead of the fixture show when racing.voice_probe=1 (RIFF_VOICE_PROBE=1 for
-- tools/validation/audio_probe.py, mode fixture) and writes `VOICE_API ...` lines that docs/engineering/audio-sprint-4/voice-lifecycle-test-results.md quotes.
-- Everything else is quiet while it runs (the banks are paused, music is off), two loops play on two components, one hard left and one hard right, so that the stereo recording tells their
-- levels apart: what a per-voice call, a component property or a stop-by-id really does is read off the channels (tools/audio_pipeline/voice_protocol.py).
local audio=require "game.core.audio.service"
local sounds=require "game.content.audio.sounds"
local M={}
local function log(fmt,...) print("VOICE_API "..string.format(fmt,...)) end
local function mark(self,name) print(string.format("VOICE_MARK name=%s t=%.3f",name,self.time)) end

function M.new() return {time=0,step=0,ids={},calls={},done={},failures=0,flood={}} end

local function check(self,ok,what) if not ok then self.failures=self.failures+1;log("FAIL %s",what) end end
local function try(self,label,fn,...)
    local ok,result=pcall(fn,...)
    log("%s ok=%s result=%s",label,tostring(ok),tostring(result))
    return ok,result
end
local function callback(self,label)
    return function(_,message_id,message,sender)
        local entry={label=label,message=message_id==hash("sound_done") and "sound_done" or message_id==hash("sound_stopped") and "sound_stopped" or tostring(message_id),
            play_id=message and message.play_id,time=self.time,sender=tostring(sender)}
        self.calls[#self.calls+1]=entry
        log("CALLBACK label=%s message=%s play_id=%s t=%.3f sender=%s",label,entry.message,tostring(entry.play_id),self.time,entry.sender)
    end
end

-- The timeline (seconds of the probe). The audible phases are one second or longer so that the recording can be read per phase (tools/audio_pipeline/voice_protocol.py).
local ACTIONS={"start","a_pervoice_gain","b_pervoice_pan","a_component_properties","stop_a_by_id","stop_b_by_id","stale_after_stop",
    "ladder_start","ladder_v1","ladder_v2","ladder_v3","ladder_v4","ladder_c1","ladder_c2","ladder_c3","ladder_c4","ladder_stop",
    "immediate","immediate_stop","oneshot","flood","flood_stop","service_a","service_reload","service_b","service_end","flood2","flood2_stop","leak_a","check_a","check_a_stop","leak_b","check_b","check_b_stop","leak_c","check_c","check_c_stop","cost","finish"}
local AT={start=1.0,a_pervoice_gain=3.0,b_pervoice_pan=5.0,a_component_properties=7.0,stop_a_by_id=9.5,stop_b_by_id=11.5,stale_after_stop=12.5,
    ladder_start=14.0,ladder_v1=15.5,ladder_v2=16.75,ladder_v3=18.0,ladder_v4=19.25,ladder_c1=20.5,ladder_c2=21.75,ladder_c3=23.0,ladder_c4=24.25,ladder_stop=25.5,
    immediate=26.5,immediate_stop=28.5,oneshot=29.0,flood=31.0,flood_stop=32.5,service_a=34.0,service_reload=37.0,service_b=39.0,service_end=42.0,flood2=44.0,flood2_stop=45.5,
    leak_a=47.0,check_a=48.0,check_a_stop=49.5,leak_b=50.0,check_b=51.0,check_b_stop=52.5,leak_c=53.0,check_c=54.0,check_c_stop=55.5,cost=57.0,finish=60.0}
local LADDER={v1=.05,v2=.1,v3=.2,v4=.4,c1=.05,c2=.1,c3=.2,c4=.4}

function M.step(self,session,dt,state)
    self.time=self.time+dt
    local bank=audio.voices.banks.race
    if not self.quiet then
        self.quiet=true
        audio.pause_bank("race",true);audio.pause_bank((session.world.audio or {}).bank or "iron_chorus",true);session.race.paused=true
        mark(self,"quiet")
        return
    end
    if self.time<.6 then return end
    if not self.capabilities then
        self.capabilities=true
        local names={"play","stop","pause","set_gain","set_pan","set_group_gain","get_group_gain","get_group_rms","get_rms","is_music_playing"}
        local present={}
        for _,name in ipairs(names) do present[#present+1]=name.."="..type(sound[name]) end
        log("CAPABILITIES %s",table.concat(present," "))
        log("ENGINE version=%s",tostring(sys.get_engine_info and sys.get_engine_info().version))
        check(self,type(sound.play)=="function" and type(sound.stop)=="function" and type(sound.set_gain)=="function" and type(sound.set_pan)=="function","sound.play/stop/set_gain/set_pan exist")
    end
    local prefix=bank.prefix
    local url_a,url_b,url_c=prefix..sounds.engine_opponent.components[1],prefix..sounds.engine_opponent.components[2],prefix..sounds.engine_opponent.components[3]
    local action=ACTIONS[self.step+1]
    if not action or self.time<AT[action] then return end
    self.step=self.step+1
    mark(self,action)
    if action=="start" then
        log("COMPONENT_LEFTOVERS a gain=%s pan=%s | b gain=%s pan=%s (what earlier voices left on the components)",tostring(go.get(url_a,"gain")),tostring(go.get(url_a,"pan")),tostring(go.get(url_b,"gain")),tostring(go.get(url_b,"pan")))
        go.set(url_a,"gain",1);go.set(url_a,"pan",0);go.set(url_b,"gain",1);go.set(url_b,"pan",0)        -- the .sound resource's own values: a play option gain is multiplied with the component's
        self.ids.a=sound.play(url_a,{gain=.5,pan=-1,speed=1},callback(self,"A"))
        self.ids.b=sound.play(url_b,{gain=.5,pan=1,speed=1},callback(self,"B"))
        self.ids.a2=sound.play(url_a,{gain=0,pan=-1,speed=1},callback(self,"A2"))
        log("PLAY a=%s(%s) b=%s(%s) a2=%s(%s)",tostring(self.ids.a),type(self.ids.a),tostring(self.ids.b),type(self.ids.b),tostring(self.ids.a2),type(self.ids.a2))
        check(self,type(self.ids.a)=="number" and type(self.ids.b)=="number" and type(self.ids.a2)=="number","sound.play returns a numeric play_id")
        check(self,self.ids.a~=self.ids.b and self.ids.a~=self.ids.a2 and self.ids.b~=self.ids.a2,"play ids are unique, also for two voices on one component")
        log("COMPONENT_AFTER_PLAY a gain=%s pan=%s (play options must not have changed the component)",tostring(go.get(url_a,"gain")),tostring(go.get(url_a,"pan")))
    elseif action=="a_pervoice_gain" then
        local gain_before=go.get(url_a,"gain")
        local ok=try(self,"set_gain(A, .1, {play_id=A})",sound.set_gain,url_a,.1,{play_id=self.ids.a})
        check(self,ok,"per-voice set_gain is accepted")
        log("COMPONENT_AFTER_PERVOICE_GAIN a gain_before=%s gain_after=%s (a per-voice call must leave the component alone)",tostring(gain_before),tostring(go.get(url_a,"gain")))
        check(self,go.get(url_a,"gain")==gain_before,"a per-voice set_gain leaves the component gain unchanged")
    elseif action=="b_pervoice_pan" then
        local pan_before=go.get(url_b,"pan")
        local ok=try(self,"set_pan(B, -1, {play_id=B})",sound.set_pan,url_b,-1,{play_id=self.ids.b})
        check(self,ok,"per-voice set_pan is accepted")
        log("COMPONENT_AFTER_PERVOICE_PAN b pan_before=%s pan_after=%s",tostring(pan_before),tostring(go.get(url_b,"pan")))
        check(self,go.get(url_b,"pan")==pan_before,"a per-voice set_pan leaves the component pan unchanged")
    elseif action=="a_component_properties" then
        -- what the game itself has always done: write the component's properties while the voice runs
        local ok1=try(self,"go.set(A,gain,.5)",go.set,url_a,"gain",.5)
        local ok2=try(self,"go.set(A,pan,1)",go.set,url_a,"pan",1)
        log("COMPONENT_AFTER_PROPERTIES a gain=%s pan=%s",tostring(go.get(url_a,"gain")),tostring(go.get(url_a,"pan")))
        check(self,ok1 and ok2,"component properties can be written while a voice plays")
    elseif action=="stop_a_by_id" then
        local ok=try(self,"stop(A,{play_id=A})",sound.stop,url_a,{play_id=self.ids.a})
        check(self,ok,"stop by play_id is accepted")
    elseif action=="stop_b_by_id" then
        local ok=try(self,"stop(B,{play_id=B})",sound.stop,url_b,{play_id=self.ids.b})
        check(self,ok,"stop by play_id is accepted")
        try(self,"stop(A,{play_id=A2})",sound.stop,url_a,{play_id=self.ids.a2})
    elseif action=="stale_after_stop" then
        -- an id that is gone (stopped), one that never existed, and wrong types: none may raise or touch another voice
        local results={}
        results[#results+1]=select(1,try(self,"stale stop(A,{play_id=A})",sound.stop,url_a,{play_id=self.ids.a}))
        results[#results+1]=select(1,try(self,"stale set_gain(A,.3,{play_id=A})",sound.set_gain,url_a,.3,{play_id=self.ids.a}))
        results[#results+1]=select(1,try(self,"stale set_pan(A,.3,{play_id=A})",sound.set_pan,url_a,.3,{play_id=self.ids.a}))
        results[#results+1]=select(1,try(self,"unknown stop(A,{play_id=123456789})",sound.stop,url_a,{play_id=123456789}))
        results[#results+1]=select(1,try(self,"unknown set_gain(A,.3,{play_id=123456789})",sound.set_gain,url_a,.3,{play_id=123456789}))
        try(self,"bad type stop(A,{play_id='x'})",sound.stop,url_a,{play_id="x"})
        try(self,"bad type set_gain(A,'loud',{play_id=A})",sound.set_gain,url_a,"loud",{play_id=self.ids.a})
        try(self,"missing component stop('main:/main#no_such_component')",sound.stop,"main:/main#no_such_component",{play_id=1})
        try(self,"missing component set_gain('main:/main#no_such_component')",sound.set_gain,"main:/main#no_such_component",.5,{play_id=1})
        try(self,"missing component go.set('main:/main#no_such_component')",go.set,"main:/main#no_such_component","gain",.5)
        local all_ok=true;for _,r in ipairs(results) do all_ok=all_ok and r end
        check(self,all_ok,"stale and unknown play ids never raise")
    elseif action=="ladder_start" then
        -- one clean voice on a reset component (gain 1, pan 0 as the .sound resource has them), hard left: its level is the reference of the ladder
        go.set(url_a,"gain",1);go.set(url_a,"pan",0)
        self.ids.ladder=sound.play(url_a,{gain=1,pan=-1,speed=1},callback(self,"LADDER"))
        log("PLAY ladder id=%s component gain=%s pan=%s",tostring(self.ids.ladder),tostring(go.get(url_a,"gain")),tostring(go.get(url_a,"pan")))
    elseif action:sub(1,8)=="ladder_v" then
        local gain=LADDER[action:sub(8)]
        self.ids.ladder_step=gain
        try(self,"per-voice set_gain(ladder,"..gain..")",sound.set_gain,url_a,gain,{play_id=self.ids.ladder})
    elseif action:sub(1,8)=="ladder_c" then
        local gain=LADDER[action:sub(8)]
        try(self,"component go.set(gain,"..gain..")",go.set,url_a,"gain",gain)
    elseif action=="ladder_stop" then
        try(self,"stop(ladder)",sound.stop,url_a,{play_id=self.ids.ladder})
        go.set(url_a,"gain",1);go.set(url_a,"pan",0)
    elseif action=="immediate" then
        -- a voice that gets its gain and pan in the same frame it starts: it must start where it is told to (right, ladder level .2), not at the default
        go.set(url_b,"gain",1);go.set(url_b,"pan",0)
        self.ids.immediate=sound.play(url_b,{gain=1,pan=0,speed=1},callback(self,"IMMEDIATE"))
        try(self,"immediate set_gain(.2)",sound.set_gain,url_b,.2,{play_id=self.ids.immediate})
        try(self,"immediate set_pan(1)",sound.set_pan,url_b,1,{play_id=self.ids.immediate})
    elseif action=="immediate_stop" then
        try(self,"stop(immediate)",sound.stop,url_b,{play_id=self.ids.immediate})
        go.set(url_b,"gain",1);go.set(url_b,"pan",0)
    elseif action=="oneshot" then
        local url=prefix..sounds.go.components[1]
        self.ids.once=sound.play(url,{gain=.05},callback(self,"ONESHOT"))
        log("PLAY oneshot id=%s (%s)",tostring(self.ids.once),type(self.ids.once))
        self.oneshot_started=self.time
    elseif action=="leak_a" then
        -- six voices stopped WHILE THEIR COMPONENT IS PAUSED (what releasing a paused bank does)
        self.leak={}
        for i=1,6 do self.leak[i]=sound.play(url_b,{gain=0,pan=0,speed=1},callback(self,"LEAKA"..i)) end
        sound.pause(url_b,true)
        for _,id in ipairs(self.leak) do sound.stop(url_b,{play_id=id}) end
        log("LEAK_A six voices stopped while paused")
    elseif action=="leak_b" then
        sound.pause(url_b,false)
        log("LEAK_B the component is resumed (does that free the stopped voices?)")
    elseif action=="leak_c" then
        -- the same six, but resumed BEFORE the stop
        self.leak={}
        for i=1,6 do self.leak[i]=sound.play(url_b,{gain=0,pan=0,speed=1},callback(self,"LEAKC"..i)) end
        sound.pause(url_b,true);sound.pause(url_b,false)
        for _,id in ipairs(self.leak) do sound.stop(url_b,{play_id=id}) end
        log("LEAK_C six voices resumed before the stop")
    elseif action=="cost" then
        -- what one control call costs in the engine: a per-voice sound.set_gain (a table and a message) against a component property go.set, alternating in blocks so that machine load cancels
        local id=sound.play(url_a,{gain=0,pan=0,speed=1})
        local clock=socket.gettime
        local per_voice,component,blocks,calls_per_block=0,0,8,3000
        for b=1,blocks do
            local t=clock()
            for i=1,calls_per_block do sound.set_gain(url_a,(i%100)/1000,{play_id=id}) end
            per_voice=per_voice+(clock()-t)
            t=clock()
            for i=1,calls_per_block do go.set(url_a,"gain",(i%100)/1000) end
            component=component+(clock()-t)
        end
        local n=blocks*calls_per_block
        log("COST per_voice_set_gain_us=%.2f component_go_set_us=%.2f calls=%d",per_voice/n*1e6,component/n*1e6,n)
        local t=clock()
        for i=1,calls_per_block do sound.set_pan(url_a,((i%20)-10)/10,{play_id=id}) end
        log("COST per_voice_set_pan_us=%.2f",(clock()-t)/calls_per_block*1e6)
        sound.stop(url_a,{play_id=id})
    elseif action=="check_a" or action=="check_b" or action=="check_c" then
        local label="FLOOD"..action:sub(7):upper().."_"
        local list={}
        for i=1,60 do local ok,id=pcall(sound.play,url_c,{gain=0,pan=0,speed=1},callback(self,label..i));if ok and type(id)=="number" then list[#list+1]=id end end
        self[action]=list
    elseif action=="check_a_stop" or action=="check_b_stop" or action=="check_c_stop" then
        for _,id in ipairs(self[action:sub(1,7)]) do pcall(sound.stop,url_c,{play_id=id}) end
    elseif action=="flood" or action=="flood2" then
        -- more instances than the engine has (game.project max_sound_instances = 48): what does sound.play return for the ones that do not fit? The voices that DO fit answer their stop;
        -- the count of those answers is how many instances were free. The second flood, after the service phases, shows whether stopped voices gave their instance back.
        local label=action=="flood" and "FLOOD" or "FLOOD2_"
        local numbers,none=0,0
        local list={}
        for i=1,60 do
            local ok,id=pcall(sound.play,url_c,{gain=0,pan=0,speed=1},callback(self,label..i))
            if ok and type(id)=="number" then numbers=numbers+1;list[#list+1]=id
            else none=none+1;if none<=3 then log("FLOOD play %d returned ok=%s id=%s (%s)",i,tostring(ok),tostring(id),type(id)) end end
        end
        self[action]=list
        log("%s numeric=%d none=%d (first none after %d)",label,numbers,none,numbers)
        if action=="flood" then self.flood_numbers,self.flood_none=numbers,none end
    elseif action=="flood_stop" or action=="flood2_stop" then
        for _,id in ipairs(self[action=="flood_stop" and "flood" or "flood2"]) do pcall(sound.stop,url_c,{play_id=id}) end
    elseif action=="service_a" or action=="service_b" then
        -- four rival loops through the SERVICE: two hard left, two hard right, all at the same level. The reload between the two phases must leave neither a hanging nor a doubled loop.
        if action=="service_a" then
            -- the audio session pauses the race bank in every frame while the race is paused; for the service phases that is switched off (restored at the end)
            local released=0;for _,h in pairs(audio.voices.active) do if h.bank=="race" then released=released+1 end end
            self.released=released
            self.original_pause=audio.pause_bank
            audio.pause_bank=function(bank,paused) if bank=="race" then return end return self.original_pause(bank,paused) end
            log("SERVICE attach releases %d race-bank voices that were PAUSED (the game's own loops, paused at the start of the protocol)",released)
            audio.attach("race","main:/main#");self.service_start=audio.voices.loop_started
        end
        self.service_handles={}
        for owner=2,5 do
            local h=audio.start_loop("engine_opponent",owner)
            self.service_handles[owner]=h
            if h then audio.set_loop_gain(h,2);audio.set_loop_pan(h,owner<=3 and -1 or 1) end
        end
        local running=0;for _,h in pairs(audio.voices.active) do if h.id=="engine_opponent" then running=running+1 end end
        log("SERVICE %s rival loops=%d (expect 4)",action,running)
        check(self,running==4,"four rival loops run in "..action)
    elseif action=="service_reload" then
        -- a restarted race: the bank is attached again while its loops run
        local function race_voices() local n=0;for _,h in pairs(audio.voices.active) do if h.bank=="race" then n=n+1 end end return n end
        local before=race_voices()
        audio.attach("race","main:/main#")
        log("SERVICE reload: race voices before=%d after=%d (all voices before=%d)",before,race_voices(),audio.voices.count())
        check(self,race_voices()==0,"the reload empties the race bank in the registry")
    elseif action=="service_end" then
        audio.attach("race","main:/main#")
        local report=audio.voices.audit()
        local race_left=0;for _,h in pairs(audio.voices.active) do if h.bank=="race" then race_left=race_left+1 end end
        log("SERVICE end: race voices=%d all voices=%d stale_callbacks=%d stop_unconfirmed=%d play_failures=%d stop_failures=%d loops started=%d ended=%d duplicates(components=%d owners=%d)",
            race_left,audio.voices.count(),report.stale_callbacks,report.unconfirmed_stops,report.play_failures,report.stop_failures,audio.voices.loop_started,audio.voices.loop_ended,report.duplicate_components,report.duplicate_owners)
        check(self,race_left==0 and report.duplicate_components==0 and report.duplicate_owners==0 and report.play_failures==0 and report.stop_failures==0,"the registry is clean")
    elseif action=="finish" then
        audio.pause_bank=self.original_pause or audio.pause_bank
        local first,second=0,0
        for _,c in ipairs(self.calls) do
            if c.message=="sound_stopped" and c.label:sub(1,7)=="FLOOD2_" then second=second+1
            elseif c.message=="sound_stopped" and c.label:match("^FLOOD%d") then first=first+1 end
        end
        log("FLOOD_RESULT free_instances_before=%d free_instances_after=%d race_voices_released_while_paused=%d",first,second,self.released or -1)
        local function count(prefix) local n=0 for _,c in ipairs(self.calls) do if c.message=="sound_stopped" and c.label:sub(1,#prefix)==prefix then n=n+1 end end return n end
        local a,b,c=count("FLOODA_"),count("FLOODB_"),count("FLOODC_")
        log("LEAK_RESULT free_after_stop_while_paused=%d free_after_resume=%d free_after_resume_then_stop=%d answers_to_the_paused_stops=%d answers_to_the_resumed_stops=%d",a,b,c,count("LEAKA"),count("LEAKC"))
        check(self,second>=first,"stopping the paused loops did not use up instances")
        local done_ok=false
        for _,c in ipairs(self.calls) do if c.label=="ONESHOT" and c.message=="sound_done" and c.play_id==self.ids.once then done_ok=true end end
        check(self,done_ok,"a one-shot ends with sound_done and its own play_id")
        local stopped={}
        for _,c in ipairs(self.calls) do if c.message=="sound_stopped" then stopped[c.label]=c.play_id end end
        check(self,stopped.A==self.ids.a and stopped.B==self.ids.b,"stop by play_id is answered with sound_stopped and that play_id")
        log("SUMMARY failures=%d callbacks=%d flood_numeric=%s flood_none=%s",self.failures,#self.calls,tostring(self.flood_numbers),tostring(self.flood_none))
        print(self.failures==0 and "VOICE_API_PASS" or "VOICE_API_FAIL")
        print("AUDIO_FIXTURE_PASS voice_probe")
        sys.exit(self.failures==0 and 0 or 1)
    end
end
return M
