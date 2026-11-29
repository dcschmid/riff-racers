-- S4-14: the native voice registry (game/core/audio/voices.lua, service.lua): every running voice is addressed by its own play_id, nothing is ever stopped blind, and a reload leaves neither a
-- hanging nor a doubled loop. The natives are stand-ins that record every call and behave as the real Defold 1.14.1 engine was MEASURED to behave
-- (docs/engineering/audio-sprint-4/voice-lifecycle-test-results.md): sound.play returns a numeric id; stop/set_gain/set_pan with {play_id} touch one voice, an unknown id is a silent no-op, a stop is
-- answered by one `sound_stopped` callback with the same id, a bare stop(url) would stop every voice of the component.
-- SKIP_REAL_LAP=true skips the part that needs a real session (second interpreter lane).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(v,m) checks=checks+1;assert(v,m) end

local calls,callbacks,next_id
local behaviour={}
local function install(options)
    options=options or {}
    calls={play=0,stop={},blind_stops=0,set_gain={},set_pan={},go={},pause=0,order={}}
    callbacks={};next_id=100;behaviour={}
    hash=function(s) return s end
    sound={set_group_gain=function() end,pause=function(url,paused) calls.pause=calls.pause+1;calls.order[#calls.order+1]="pause:"..tostring(paused) end,
        play=function(url,opts,callback)
            calls.play=calls.play+1
            if behaviour.play_returns~=nil then if behaviour.play_returns=="error" then error("play failed") end return behaviour.play_returns end
            next_id=next_id+1;callbacks[next_id]={url=url,callback=callback};return next_id
        end,
        stop=function(url,opts)
            if behaviour.stop_error then error("stop failed") end
            if not opts or opts.play_id==nil then calls.blind_stops=calls.blind_stops+1 end
            calls.stop[#calls.stop+1]={url=url,play_id=opts and opts.play_id}
            calls.order[#calls.order+1]="stop"
        end}
    if options.per_voice then
        sound.set_gain=function(url,gain,opts) calls.set_gain[#calls.set_gain+1]={url=url,gain=gain,play_id=opts and opts.play_id} end
        sound.set_pan=function(url,pan,opts) calls.set_pan[#calls.set_pan+1]={url=url,pan=pan,play_id=opts and opts.play_id} end
    end
    go={set=function(url,key,value) calls.go[#calls.go+1]={url=url,key=key,value=value} end}
end
-- the engine's answer to a stop or the natural end: callback(self, message_id, message, sender)
local function answer(id,name) local c=callbacks[id];assert(c,"no voice "..tostring(id));c.callback(nil,hash(name),{play_id=id},c.url) end
local function go_keys() local keys={};for _,c in ipairs(calls.go) do keys[c.key]=(keys[c.key] or 0)+1 end return keys end

install({per_voice=true})
local audio=require "game.core.audio.service"
local voices=audio.voices
local registry=require "game.content.audio.sounds"
audio.attach("race","main:/main#")

-- 1. controls go to the voice by its play_id -------------------------------------------------------------------------------------------------------------------------------------------
do
    local h=audio.start_loop("engine_opponent",7)
    check(h and type(h.play_id)=="number" and calls.play==1,"a loop starts with one native play and has a numeric play_id")
    check(#calls.set_gain==1 and calls.set_gain[1].play_id==h.play_id and calls.set_gain[1].url==h.url,"its start gain goes to the voice, by its play_id")
    check(#calls.set_pan==1 and calls.set_pan[1].play_id==h.play_id,"and so does its pan")
    local keys=go_keys()
    check(keys.speed==1 and not keys.gain and not keys.pan,"only the speed is a component property (it has no per-voice call)")
    audio.set_loop_gain(h,.3);audio.set_loop_pan(h,-.5);audio.set_loop_pitch(h,1.4)
    local last=calls.set_gain[#calls.set_gain]
    check(math.abs(last.gain-h.base_gain*.3)<1e-12 and last.play_id==h.play_id,"set_loop_gain: absolute value base_gain x gain, for this voice")
    check(calls.set_pan[#calls.set_pan].pan==-.5 and calls.set_pan[#calls.set_pan].play_id==h.play_id,"set_loop_pan: for this voice")
    local before=#calls.set_gain
    audio.set_loop_gain(h,0/0);audio.set_loop_pan(h,0/0)
    check(#calls.set_gain==before,"a NaN is not sent")
    audio.set_loop_gain(h,5);check(calls.set_gain[#calls.set_gain].gain==h.base_gain*2,"the gain is clamped to 2")
    audio.set_loop_pan(h,9);check(calls.set_pan[#calls.set_pan].pan==1,"the pan is clamped to 1")
    audio.stop_loop(h)
end

-- 2. without the per-voice functions the component properties are used, as before ----------------------------------------------------------------------------------------------
do
    install({per_voice=false})
    audio.attach("race","main:/main#")
    local h=audio.start_loop("engine_opponent",7)
    audio.set_loop_gain(h,.3);audio.set_loop_pan(h,.2)
    local keys=go_keys()
    check(keys.gain==2 and keys.pan==2 and keys.speed==1,"the fallback writes the component's gain and pan")
    audio.stop_loop(h)
    check(calls.stop[1].play_id==h.play_id,"and still stops by play_id")
    install({per_voice=true});audio.attach("race","main:/main#")
end

-- 3. stop: by id, never blind, answered once -------------------------------------------------------------------------------------------------------------------------------------------
do
    local stale_before=voices.stale_callbacks
    local h=audio.start_loop("engine_low","stop-test")
    local id=h.play_id
    audio.stop_loop(h)
    check(#calls.stop==1 and calls.stop[1].play_id==id and calls.stop[1].url==h.url,"stop is sent once, with the voice's own play_id")
    check(voices.active[h.serial]==nil and voices.owners["race:engine_low:stop-test"]==nil,"the registry is clean at once")
    check(voices.stopping[id]~=nil,"the stop waits for its answer")
    answer(id,"sound_stopped")
    check(voices.stopping[id]==nil and voices.stale_callbacks==stale_before,"the answer is the expected one: not counted as stale")
    answer(id,"sound_stopped")
    check(voices.stale_callbacks==stale_before+1,"a second answer for the same id is counted as stale")
    callbacks[999999]={url="x",callback=function() end}
    local c=callbacks[id];c.callback(nil,hash("sound_stopped"),{play_id=424242},c.url)
    check(voices.stale_callbacks==stale_before+2,"an answer for an id nobody knows is counted as stale")
    audio.stop_loop(h)
    check(#calls.stop==1,"stopping a voice that is already gone sends nothing")
    -- a voice with no id (cannot happen through start_loop any more; forced here) is not stopped blind
    local h2=audio.start_loop("engine_low","no-id")
    h2.play_id=nil
    local failures=voices.stop_failures
    audio.stop_loop(h2)
    check(calls.blind_stops==0 and #calls.stop==1 and voices.stop_failures==failures+1,"a voice without a play_id is removed from the registry and nothing is sent: no bare sound.stop(url)")
    -- an engine that raises on stop
    behaviour.stop_error=true
    local h3=audio.start_loop("engine_low","stop-raises")
    audio.stop_loop(h3)
    behaviour.stop_error=nil
    check(voices.active[h3.serial]==nil and voices.stop_failures==failures+2,"a stop that raises still leaves a clean registry and is counted")
    -- unanswered stops are counted after 3 s
    local pending=audio.start_loop("engine_low","unanswered")
    audio.stop_loop(pending)
    local unconfirmed=voices.stop_unconfirmed
    audio.update(3.5)
    check(voices.stop_unconfirmed==unconfirmed+1 and voices.stopping[pending.play_id]==nil,"a stop that is never answered is counted after 3 s")
end

-- 4. a play that gives no usable id registers nothing --------------------------------------------------------------------------------------------------------------------------------------
do
    local failures=voices.play_failures
    for _,bad in ipairs{"error",false,"x"} do
        behaviour.play_returns=bad
        local h=audio.start_loop("engine_low","bad-"..tostring(bad))
        check(h==nil and voices.count()==0 and next(voices.owners)==nil,"play result "..tostring(bad)..": no handle, no phantom voice, no owner left behind")
    end
    behaviour.play_returns=nil
    check(voices.play_failures==failures+3,"the three failures are counted")
    check(voices.loop_started==voices.loop_ended,"and the loop counters balance")
    check(audio.start_loop("engine_low","good-again")~=nil,"the next start works")
    audio.detach("race");audio.attach("race","main:/main#")
end

-- 5. the natural end, and recycling a component ------------------------------------------------------------------------------------------------------------------------------------------
do
    local h=audio.play_sfx("go")
    check(h and voices.active[h.serial]==h,"a one-shot is registered")
    local stops=#calls.stop
    answer(h.play_id,"sound_done")
    check(voices.active[h.serial]==nil and #calls.stop==stops,"its sound_done ends it in the registry (no stop is sent for a voice that ended on its own)")
    audio.stop_loop(h)
    check(#calls.stop==stops,"and stopping it afterwards sends nothing")
    -- recycling: the same component, a new voice, the old voice's answer arrives late
    local first=audio.start_loop("engine_opponent",1)
    local component=first.url
    audio.stop_loop(first)
    local second=audio.start_loop("engine_opponent",1)
    check(second and voices.active[second.serial]==second,"a new voice for the same owner starts right after the stop")
    local stale=voices.stale_callbacks
    answer(first.play_id,"sound_stopped")
    check(voices.active[second.serial]==second and voices.stale_callbacks==stale,"the late answer to the OLD voice's stop does not touch the new voice")
    answer(first.play_id,"sound_stopped")
    check(voices.active[second.serial]==second,"not even a duplicate of it")
    check(second.play_id~=first.play_id,"play ids are never reused")
    -- a callback that arrives on a LIVE voice's closure but names another id (it must not end the live voice)
    local stale_now=voices.stale_callbacks
    callbacks[second.play_id].callback(nil,hash("sound_done"),{play_id=first.play_id},second.url)
    check(voices.active[second.serial]==second and voices.stale_callbacks==stale_now+1,"a callback that names another play_id does not end a live voice, it is counted as stale")
    audio.stop_loop(second)
end

-- 6. a reload: nothing hangs, nothing doubles -------------------------------------------------------------------------------------------------------------------------------------------
do
    audio.detach("race");audio.attach("race","main:/main#")
    local ids={}
    for owner=2,5 do local h=audio.start_loop("engine_opponent",owner);ids[#ids+1]=h.play_id end
    local low,high=audio.start_loop("engine_low","player"),audio.start_loop("engine_high","player")
    local before_stops=#calls.stop
    local started,ended=voices.loop_started,voices.loop_ended
    check(voices.count()==6 and started-ended==6,"six loops run")
    audio.attach("race","main:/main#")            -- the reload (a restarted race)
    check(voices.count()==0 and next(voices.owners)==nil,"the reload empties the registry and the owners")
    check(#calls.stop==before_stops+6,"and stops each of the six by its own id ("..(#calls.stop-before_stops).." stops)")
    local by_id={};for _,s in ipairs(calls.stop) do by_id[s.play_id]=(by_id[s.play_id] or 0)+1 end
    local once=true;for _,id in ipairs(ids) do if by_id[id]~=1 then once=false end end
    check(once and calls.blind_stops==0,"every id exactly once, nothing blind")
    check(voices.loop_started-voices.loop_ended==0,"started and ended loops balance")
    for owner=2,5 do audio.start_loop("engine_opponent",owner) end
    local again_low,again_high=audio.start_loop("engine_low","player"),audio.start_loop("engine_high","player")
    local report=voices.audit()
    check(voices.count()==6 and report.duplicate_components==0 and report.duplicate_owners==0 and report.without_play_id==0,"after the reload there are six loops again: no doubles, no duplicate component")
    check(again_low.play_id~=low.play_id and again_high.url~=nil,"they are new voices")
    -- the answers of the old voices arrive after the reload: they are the expected ones, the new loops stay
    for _,id in ipairs(ids) do answer(id,"sound_stopped") end
    check(voices.count()==6 and voices.audit().duplicate_components==0,"the answers to the reload's stops leave the new loops alone")
    audio.detach("race");audio.attach("race","main:/main#")
end

-- 6b. a paused voice is resumed before it is stopped (a stop on a paused component waits for the resume and the voice keeps its instance: measured in the real engine) -----------------------------------------------
do
    local h=audio.start_loop("engine_opponent",2)
    audio.pause_bank("race",true)
    check(h.paused==true,"the bank pause marks the voice")
    calls.order={}
    audio.stop_loop(h)
    check(calls.order[1]=="pause:false" and calls.order[2]=="stop" and #calls.order==2,"stopping a paused voice sends 'resume' and then the stop: "..table.concat(calls.order,","))
    audio.pause_bank("race",false)
    local plain=audio.start_loop("engine_opponent",3)
    calls.order={}
    audio.stop_loop(plain)
    check(#calls.order==1 and calls.order[1]=="stop","a voice that is not paused gets only the stop")
    -- releasing a paused bank: every voice is resumed and stopped, none is left to wait for a resume
    audio.attach("race","main:/main#")
    for owner=2,5 do audio.start_loop("engine_opponent",owner) end
    audio.start_loop("engine_low","player");audio.start_loop("engine_high","player")
    audio.pause_bank("race",true)
    calls.order={}
    audio.attach("race","main:/main#")
    local resumes,stops=0,0
    for _,o in ipairs(calls.order) do if o=="pause:false" then resumes=resumes+1 elseif o=="stop" then stops=stops+1 end end
    check(resumes==6 and stops==6 and voices.count()==0,"releasing a paused bank resumes and stops each of its six voices ("..resumes.." resumes, "..stops.." stops)")
    audio.attach("race","main:/main#")
end

-- 6c. nothing is allocated for a loop that already runs (six modules ask for theirs in every frame); a refused emitter start waits ----------------------------------------------------------------------------------------
do
    audio.attach("race","main:/main#")
    local ambience=require "game.core.audio.ambience"
    local running=audio.start_loop("engine_low","grow")
    collectgarbage();collectgarbage("stop")
    local before=collectgarbage("count")
    for _=1,3000 do audio.start_loop("engine_low","grow") end
    local grown=collectgarbage("count")-before
    check(audio.start_loop("engine_low","grow")==running and grown<16,string.format("3000 calls for a running loop allocate %.1f KB (a copy of the registry entry and a key string each, about 1 MB, before)",grown))
    collectgarbage("restart")
    -- the emitters: the second of a one-voice sound is asked for about four times a second, not in every frame
    local single
    for id,def in pairs(registry) do if def.loop and def.bank=="race" and def.max_voices==1 and (not single or id<single) then single=id end end
    check(single~=nil,"the race bank has a looping sound with one voice ("..tostring(single)..")")
    local first,second={handle=nil},{handle=nil}
    local plays=calls.play
    local started=audio.start_loop(single,first)
    local refused=voices.denied.same_sound
    for _=1,60 do ambience.start_loop(second,single,1/60) end
    check(second.handle==nil and voices.denied.same_sound-refused<=6 and voices.denied.same_sound-refused>=1,"a refused emitter start is tried about four times a second, not 60 ("..(voices.denied.same_sound-refused).." refusals in one second)")
    audio.stop_loop(started)
    for _=1,30 do second.handle=ambience.start_loop(second,single,1/60) end
    check(second.handle~=nil and voices.active[second.handle.serial]==second.handle,"and starts as soon as the voice is free again")
    audio.attach("race","main:/main#")
end

-- 7. the instance budget: the managed voices stay below the engine's limit ----------------------------------------------------------------------------------------------------------------
do
    local project=assert(io.open("game.project","r")):read("*a")
    local instances=tonumber(project:match("max_sound_instances%s*=%s*(%d+)"))
    local managed=0;for _,limit in pairs(voices.limits) do managed=managed+limit end
    check(instances and instances>=48,"game.project allows "..tostring(instances).." sound instances")
    check(managed<instances,"the managed voices (category limits "..managed..", total cap 33) stay below it: sound.play never meets the limit it would not report")
    local worst
    for id,def in pairs(registry) do
        if #def.components<def.max_voices then worst=id end
    end
    check(worst==nil,"every sound has at least as many components as max_voices"..(worst and (" ("..worst..")") or ""))
end

-- 8. random churn: starts, stops, controls, answers in any order, reloads -----------------------------------------------------------------------------------------------------------------
do
    local seed=20241123
    local function rnd(n) seed=(seed*1103515245+12345)%2147483648;return math.floor(seed/2147483648*n)+1 end
    install({per_voice=true});audio.attach("race","main:/main#")
    local pending={}
    local loops={"engine_opponent","engine_low","engine_high","tyre_skid","disc_sizzle"}
    local handles={}
    for step=1,4000 do
        local op=rnd(10)
        if op<=3 then
            local id=loops[rnd(#loops)];local owner=rnd(8)
            local h=audio.start_loop(id,owner)
            if h then handles[#handles+1]=h end
        elseif op<=5 and #handles>0 then
            local i=rnd(#handles);local h=handles[i];table.remove(handles,i)
            pending[#pending+1]=h.play_id;audio.stop_loop(h)
        elseif op==6 and #handles>0 then
            local h=handles[rnd(#handles)];audio.set_loop_gain(h,rnd(100)/50);audio.set_loop_pan(h,rnd(21)/10-1.1);audio.set_loop_pitch(h,.5+rnd(20)/10)
        elseif op==7 and #pending>0 then
            local i=rnd(#pending);local id=pending[i];table.remove(pending,i);if callbacks[id] then answer(id,"sound_stopped") end
        elseif op==8 and rnd(40)==1 then
            for _,h in ipairs(handles) do pending[#pending+1]=h.play_id end
            handles={};audio.attach("race","main:/main#")
        elseif op==9 and #handles>0 then
            audio.pause_bank("race",rnd(2)==1)
        elseif op==10 then audio.update(.05) end
        if step%100==0 then
            local report=voices.audit()
            local n=0;for _,h in pairs(voices.active) do n=n+1 end
            check(report.duplicate_components==0 and report.duplicate_owners==0 and report.without_play_id==0 and voices.count()==n,"churn step "..step..": the registry is consistent")
            check(voices.loop_started-voices.loop_ended==report.loops,"churn step "..step..": every started loop has ended exactly once, except the "..report.loops.." that run")
        end
    end
    check(calls.blind_stops==0,"in 4000 random operations not one bare sound.stop(url)")
    audio.pause_bank("race",false)
    audio.detach("race");audio.attach("race","main:/main#")
    for _,id in ipairs(pending) do if callbacks[id] then answer(id,"sound_stopped") end end
    check(voices.count()==0,"and nothing is left at the end")
end

-- 9. the rival loops of the engine through a reload (a real session) ------------------------------------------------------------------------------------------------------------------
if not SKIP_REAL_LAP then
    install({per_voice=true})
    local harness=require 'tests.lap_harness'
    local world=require 'game.worlds.metal.world';local track=require 'game.worlds.metal.track'
    local session
    harness.run{world=world,track=track,laps=1,max_time=2,on_tick=function(s,_k,tick) if not session and tick>=5 then session=s end end}
    audio.attach("race","main:/main#")
    local engine=require "game.core.audio.engine"
    local listener=require "game.core.audio.listener"
    session.intro=nil;session.mode="race"
    local k=session.karts[1]
    k.x,k.z,k.yaw,k.vx,k.vz,k.speed=0,0,0,0,0,0
    for i=2,#session.karts do local o=session.karts[i];o.x,o.z,o.vx,o.vz,o.speed=-6+(i%3)*5,10+i*4,0,0,0 end
    for i=7,#session.karts do session.karts[i].x,session.karts[i].z=1e5,1e5 end              -- five rivals in earshot: only the nearest four may play
    go.get_world_position=nil
    local function rivals() local n=0;for _,h in pairs(voices.active) do if h.id=="engine_opponent" then n=n+1 end end return n end
    local function layers() local n=0;for _,h in pairs(voices.active) do if h.id=="engine_low" or h.id=="engine_high" then n=n+1 end end return n end
    local state=engine.new(session,1)
    for _=1,120 do listener.sync(listener.main,k,false);engine.step(state,session,1/60) end
    check(rivals()==4 and layers()==2,"four rival loops and the player's two layers run ("..rivals().."/"..layers()..")")
    local plays=calls.play
    for _=1,300 do listener.sync(listener.main,k,false);engine.step(state,session,1/60) end
    check(calls.play==plays,"300 more frames start nothing: the rival loops are started once")
    -- the reload while the SAME engine state keeps stepping (the race restarted under it)
    audio.attach("race","main:/main#")
    check(voices.count()==0,"the reload stopped every loop")
    plays=calls.play
    for _=1,120 do listener.sync(listener.main,k,false);engine.step(state,session,1/60) end
    check(rivals()==4 and layers()==2 and calls.play==plays+6,"the same engine state brings back exactly four rivals and two layers, no doubles ("..(calls.play-plays).." plays)")
    check(voices.audit().duplicate_owners==0 and voices.audit().duplicate_components==0,"and the registry is clean")
    -- a NEW engine state after a reload (a restart): the old state's handles are gone, the new one starts its own
    audio.attach("race","main:/main#")
    local fresh=engine.new(session,1)
    plays=calls.play
    for _=1,120 do listener.sync(listener.main,k,false);engine.step(fresh,session,1/60) end
    check(rivals()==4 and layers()==2 and calls.play==plays+6,"a new engine state after a reload does the same")
    -- the nearest four change: the rival that drops out lets go first, the newcomer starts in the SAME frame (the sound has only four voices)
    audio.attach("race","main:/main#")
    local sixth={};for key,v in pairs(session.karts[5]) do sixth[key]=v end
    session.karts[6]=sixth;session.entries[6]=session.entries[5]                 -- a fifth rival (the harness grid has four)
    for i=2,5 do local o=session.karts[i];o.x,o.z=-4+i,8+i*4 end                -- 12 to 28 m ahead
    sixth.x,sixth.z,sixth.vx,sixth.vz,sixth.speed=0,32,0,0,0                    -- the farthest, still in earshot
    local swap=engine.new(session,1)
    for _=1,60 do listener.sync(listener.main,k,false);engine.step(swap,session,1/60) end
    check(rivals()==4 and not swap.opponents[6],"five rivals in earshot, the four nearest play, the sixth kart does not")
    local denied=voices.denied.same_sound
    sixth.z=3                                                                   -- right next to the kart: now the nearest
    listener.sync(listener.main,k,false);engine.step(swap,session,1/60)
    check(voices.denied.same_sound==denied,"the swap is not refused for lack of a voice ("..(voices.denied.same_sound-denied).." refusals)")
    -- (S4-15) the rival that dropped out is not cut: it fades out on one of the two spare voices of the sound (six in all), so for a moment five rival voices are alive; the newcomer starts at once
    check(swap.opponents[6] and voices.active[swap.opponents[6].serial]==swap.opponents[6] and rivals()==5,"the newcomer's loop runs in the same frame, the one that dropped out fades on a spare voice ("..rivals().." rival voices)")
    for _=1,40 do listener.sync(listener.main,k,false);engine.step(swap,session,1/60) end
    check(rivals()==4 and swap.opponents[6]~=nil,"after the fade-out four rival voices are left, the newcomer among them")
    check(swap.failed==0,"and the engine counted no failed start")
    session.karts[6]=nil;session.entries[6]=nil
    -- a start that is refused is retried calmly
    audio.attach("race","main:/main#")
    behaviour.play_returns="error"
    local retry=engine.new(session,1)
    plays=calls.play
    for _=1,60 do listener.sync(listener.main,k,false);engine.step(retry,session,1/60) end
    local attempts=calls.play-plays
    check(attempts>0 and attempts<=24,"with every start refused, one second of frames makes "..attempts.." attempts (six loops), not one per frame")
    behaviour.play_returns=nil
    for _=1,30 do listener.sync(listener.main,k,false);engine.step(retry,session,1/60) end
    check(rivals()==4 and layers()==2,"and the loops come back when the engine accepts again")
    audio.detach("race")
end

print("AUDIO VOICE LIFECYCLE PASS: "..checks.." checks"..(SKIP_REAL_LAP and " (no real session)" or " incl. the rival loops through a reload on a real session"))
