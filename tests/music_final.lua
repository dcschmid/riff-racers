-- S4-29: the final lap's transition in the REAL soundtrack coordinator (music.lua, music_player.lua, the voice service) on stand-ins for the Defold natives, on the real registry (music.json: the markers, the
-- entry, the trim, the way back) of the four tracks that have a final-lap cue, and the fallback of the fifth.
--   python3 tools/validation/run_lua.py tests/music_final.lua
hash=function(value) return value end
msg={url=function(_,object,component) return object..'#'..component end}
local controls,callbacks,created,paused,plays={},{},0,{},{}
local scope='race'
local function shell_only() assert(scope=='shell','native shell object accessed from race collection') end
go={set=function(url,key,value) shell_only();controls[url]=controls[url] or {};controls[url][key]=value end,delete=shell_only}
local play_id=0
sound={set_group_gain=function() end,play=function(url,options) play_id=play_id+1;controls[url]={options=options};plays[#plays+1]={url=url,options=options};return play_id end,stop=function() end,pause=function(url,value) paused[url]=value end}
collectionfactory={load=function(url,callback) callbacks[#callbacks+1]={url,callback} end,create=function() shell_only();created=created+1;return {['/music']='object'..created} end,unload=function() end}
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number" and math.abs(a-b)<=(eps or 1e-9),(why or "").." ("..tostring(a).." / "..tostring(b)..")") end

local audio=require 'game.core.audio.service'
local music=require 'game.core.audio.music'
local player=require 'game.core.audio.music_player'
local registry=require 'game.content.audio.music'
local TRACKS={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}      -- all five have a final-lap cue (Iron Chorus: provisional, S4-29 round 4)
local DT=.01
-- one step of the coordinator; every bank the loader asks for is answered at once (a fast disk), unless `hold` is set (a slow one)
local hold=false
local function step(dt)
    scope='shell';audio.update(dt);music.update(dt);scope='race'
    if not hold then local request=table.remove(callbacks,1);if request then scope='shell';request[2](nil,request[1],true);scope='race' end end
end
local function run(seconds) for _=1,math.floor(seconds/DT+.5) do step(DT) end end
local function start(id) music.start_race_music(id,true);run(1.5) end
local function advance_to(time)          -- the race song's own clock (the loop-local clock the markers are on)
    while music.state.current.time<time do step(math.min(DT,time-music.state.current.time+1e-6)) end
end
-- run until the final-lap cue is the current one; returns the clock of the race song at the moment of the switch and the seconds it took
local function until_switch(id,limit)
    local final=registry.tracks[id].final_lap
    local song=music.state.current
    local waited=0
    while waited<limit do
        local before=song.time
        step(DT);waited=waited+DT
        if music.state.current.id==final then return before,waited end
    end
end
music.init('app:/app#','metal')

-- 1. the rule: the first MARKER at least 1 s after the hook, with the bank resident; the cue is entered at once ------------------------------------------------------------------------------------------------
for _,id in ipairs(TRACKS) do
    local t=registry.tracks[id]
    start(id)
    local markers=t.transition_markers
    check(#markers>10,id..": the registry has markers ("..#markers..")")
    -- hook a little before a marker that is far enough from the one before it to be unambiguous
    local target=markers[math.floor(#markers/2)]
    local previous=markers[math.floor(#markers/2)-1]
    advance_to(previous+.3)
    music.enter_final_lap();step(DT)
    local hooked=music.state.current.time
    local expect                                                                            -- the first marker after the hook + the earliest moment (1 s)
    for _,m in ipairs(markers) do if m>hooked+music.FINAL_MIN_WAIT then expect=m;break end end
    local at,waited=until_switch(id,music.FINAL_MAX_WAIT+3)
    check(at~=nil,id..": the cue starts")
    check(waited>=music.FINAL_MIN_WAIT-.02,id..": not before the earliest moment ("..waited..")")
    close(at,expect,.05,id..": the switch happens ON the marker "..expect)
    check(waited<=music.FINAL_MAX_WAIT+.1,id..": within the latest moment")
    -- the cue starts where music.json says: the entry, the trim
    local cue=music.state.current
    local entry=t.final_lap_entry or 0
    close(cue.time,entry,.1,id..": the cue's own clock starts at its entry")
    local started=plays[#plays]
    check(started.options.start_time==(entry>0 and entry or nil),id..": the engine is asked for start_time = the entry ("..tostring(started.options.start_time)..")")
    close(cue.gain,music.FINAL_GAIN*10^((t.final_lap_trim_db or 0)/20),1e-9,id..": the cue's gain is the base gain with the trim")
    -- equal power all through the fade
    local worst=0
    while music.state.fade do
        local c,o=music.state.current,music.state.outgoing
        if c and o then worst=math.max(worst,math.abs(c.weight^2+o.weight^2-1)) end
        step(.02)
    end
    check(worst<.02,id..": the squared weights of the fade add up to 1 ("..worst..")")
    check(audio.voices.count("music")==1,id..": one music voice after the fade")
    music.stop_music();run(.5)
end

-- 1b. a marker closer than the earliest moment is not taken: the next one is -----------------------------------------------------------------------------------------------------------------------------------------------
do
    local id="razorline_riot";local t=registry.tracks[id];local markers=t.transition_markers
    start(id);local k=math.floor(#markers/2)
    advance_to(markers[k]-.4)                                        -- the hook comes .4 s before a marker
    music.enter_final_lap();step(DT)
    local hooked=music.state.current.time
    local expect;for _,m in ipairs(markers) do if m>hooked+music.FINAL_MIN_WAIT then expect=m;break end end
    check(expect>markers[k]+.5,"(a later marker exists)")
    local at,waited=until_switch(id,music.FINAL_MAX_WAIT+3)
    close(at,expect,.05,"a marker .4 s after the hook is too early: the switch is on the next one, "..expect)
    check(waited>=music.FINAL_MIN_WAIT-.02,"... not before the earliest moment")
    music.stop_music();run(.5)
end

-- 1c. the race song's clock wraps (it is a loop): a marker just after the wrap is crossed ------------------------------------------------------------------------------------------------------------------------
do
    local id="razorline_riot";local t=registry.tracks[id];local saved=t.transition_markers
    t.transition_markers={0}                                                 -- a marker AT the loop point
    start(id);local song=music.state.current
    while song.time<song.duration-3 do step(.25) end                       -- the song's own clock to 3 s before its loop point
    music.enter_final_lap();step(DT)
    local at,waited=until_switch(id,music.FINAL_MAX_WAIT+3)
    check(at~=nil and waited>2.5 and waited<3.5,"a marker at the loop point is crossed in the wrap: the switch comes at "..tostring(waited).." s (3 s to the loop point), not at the latest moment")
    t.transition_markers=saved
    music.stop_music();run(.5)
end

-- 1d. one long update across the loop point: a marker just before it was passed ------------------------------------------------------------------------------------------------------------------------------------
do
    local id="razorline_riot";local t=registry.tracks[id];local saved=t.transition_markers
    t.transition_markers={}
    start(id);local song=music.state.current
    while song.time<song.duration-1.3 do step(.05) end
    music.enter_final_lap();step(DT);run(1.0)                              -- the earliest moment is over; the song is 0.3 s before its loop point
    t.transition_markers={song.duration-.1}
    local before=song.time
    step(.45)                                                            -- one update of 0.45 s: the clock wraps and the marker was passed on the way
    check(song.time<before,"(the clock wrapped)")
    for _=1,5 do step(DT) end
    check(music.state.current.id==t.final_lap,"a marker passed inside one update that also wraps the loop is not missed")
    t.transition_markers=saved
    music.stop_music();run(.5)
end

-- 2. no marker in sight: the latest moment ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local id="razorline_riot";local t=registry.tracks[id];local saved=t.transition_markers
    t.transition_markers={}
    start(id);advance_to(30);music.enter_final_lap();step(DT)
    local at,waited=until_switch(id,10)
    check(at and math.abs(waited-music.FINAL_MAX_WAIT)<.2,"without a marker the cue starts at the latest moment, "..music.FINAL_MAX_WAIT.." s ("..tostring(waited)..")")
    t.transition_markers=saved
    music.stop_music();run(.5)
end

-- 3. a bank that is not there yet is waited for, never switched without it (that would start a load late) -------------------------------------------------------------------------------------------------------
do
    local id="razorline_riot";local t=registry.tracks[id]
    start(id);local markers=t.transition_markers
    advance_to(markers[10]-2.5)
    hold=true
    music.enter_final_lap();run(3.5)
    check(music.state.current.id==t.continuous,"a marker passes while the cue's bank is not resident: no switch")
    check(music.final_pending~=nil and music.state.destination==nil,"... the request is still waiting, nothing was asked of the player")
    hold=false
    local at=until_switch(id,music.FINAL_MAX_WAIT+3)
    check(at~=nil,"... and it switches once the bank is there")
    music.stop_music();run(.5)
end

-- 4. a track WITHOUT a cue (the generated registry gives it its own `main` as `final_lap`; Iron Chorus was one until S4-29 round 4, here it is emptied): the song goes on, no bank is asked for ------------------------------------------------------------------------------------------------------------------------------------------------
do
    local t=registry.tracks.iron_chorus;local saved=t.final_lap;t.final_lap=t.main
    start("iron_chorus");local song=music.state.current
    local n=#callbacks
    music.enter_final_lap();run(8)
    check(music.state.current==song and music.final_pending==nil and music.route_gap=="final_lap" and #callbacks==n,"Iron Chorus: the same phrase, nothing pending, the gap named")
    check(audio.voices.count("music")==1,"one music voice")
    t.final_lap=saved
    music.stop_music();run(.5)
end

-- 5. the hook twice is one switch; a pause stands still; a restart in the wait leaves nothing pending --------------------------------------------------------------------------------------------------------------
do
    local id="razorline_riot";local t=registry.tracks[id]
    start(id);advance_to(t.transition_markers[20]-2.0)
    music.enter_final_lap();music.enter_final_lap();step(DT)
    local pending=music.final_pending
    check(pending~=nil,"pending after the hook")
    run(.3)
    local age=music.final_pending.age
    music.pause(true);run(30)
    check(music.final_pending and math.abs(music.final_pending.age-age)<1e-9 and music.state.current.id==t.continuous,"a paused race: the wait stands still, the song stays")
    music.pause(false);local at=until_switch(id,music.FINAL_MAX_WAIT+3)
    check(at~=nil,"... and the switch comes after the resume")
    check(audio.voices.count("music")<=2,"at most two music voices while the fade runs")
    music.stop_music();run(.5)
    -- the restart in the wait
    start(id);advance_to(t.transition_markers[20]-2.0);music.enter_final_lap();step(DT);run(.5)
    music.start_race_music(id,true);run(.3)
    check(music.final_pending==nil and music.mode=="race","a restart in the wait: nothing pending, back in the race")
    run(10)
    check(music.state.current.id==t.continuous,"... and the final-lap cue never starts")
    music.stop_music();run(.5)
end

-- 6. pause and restart in the FADE: the fade stands still; a restart fades both voices out, nothing is cut at once and nothing doubles ------------------------------------------------------------------------------
do
    local id="razorline_riot";local t=registry.tracks[id]
    start(id);advance_to(t.transition_markers[20]-1.5);music.enter_final_lap();step(DT)
    local at=nil
    while not music.state.fade do step(DT) end
    run(.2)
    local c,o=music.state.current,music.state.outgoing
    check(c and o,"in the fade: two voices")
    local weight=c.weight
    music.pause(true);run(5)
    check(math.abs(c.weight-weight)<1e-9 and paused[c.handle.url] and paused[o.handle.url],"a paused fade: the weights stand, both voices are paused")
    music.pause(false);run(.1)
    -- a restart in the middle of the fade
    music.start_race_music(id,true);step(DT)
    check(audio.voices.active[c.handle.serial] and audio.voices.active[o.handle.serial],"a restart in the fade cuts neither voice at once")
    music.pause(true);run(1)
    check(paused[c.handle.url] and paused[o.handle.url] and audio.voices.active[c.handle.serial],"a pause in the retire fade pauses the voices that are fading out, and the fade waits")
    music.pause(false)
    check(audio.voices.count("music")<=3,"within the voice budget")
    run(.1);local half=(o.weight or 0)
    run(.3)
    check(not audio.voices.active[c.handle.serial] and not audio.voices.active[o.handle.serial],"after the retire time both are gone")
    run(1.5)
    check(music.state.current and music.state.current.id==t.continuous and music.state.current.weight==1 and audio.voices.count("music")==1,"the race song is back: one voice, full level")
    music.stop_music();run(.5)
end

-- 7. the way back: the cue ends before the lap does: back to the race song at its return marker, in equal power, not at its start ----------------------------------------------------------------------------------
for _,id in ipairs(TRACKS) do
    local t=registry.tracks[id]
    start(id);advance_to(t.transition_markers[8]-1.5);music.enter_final_lap()
    until_switch(id,music.FINAL_MAX_WAIT+3);run(1)
    local cue=music.state.current
    -- run the cue to 2 s before its end in two big steps, the loader answering
    local n=0
    while music.state.current==cue and n<2000 do
        step(math.min(2,math.max(DT,cue.duration-1.9-cue.time)));n=n+1
        if cue.time>=cue.duration-1.9 then step(DT) end
    end
    local back=t.final_lap_return
    check(back~=nil,id..": a way back is in the registry")
    run(.2)
    local song=music.state.current
    check(song.id==t.main,id..": the cue ended: back to the race song")
    check(song.time>=back-.1 and song.time<back+2,id..": ... at its return marker, not at its start ("..song.time.." / "..back..")")
    check(plays[#plays].options.start_time==back,id..": the engine is asked for start_time = the return marker")
    run(2)
    check(audio.voices.count("music")==1,id..": one voice again")
    music.stop_music();run(.5)
end

-- 7b. the cue is LEFT where its own loudness falls away (`final_lap_leave`), not two seconds before its end: files that fade out in their last seconds (F-19) are not played into the fade --------------------------------
do
    local early=0
    for _,id in ipairs(TRACKS) do
        local t=registry.tracks[id]
        start(id);advance_to(t.transition_markers[8]-1.5);music.enter_final_lap()
        until_switch(id,music.FINAL_MAX_WAIT+3);run(1)
        local cue=music.state.current
        local leave=math.min(cue.duration-2,t.final_lap_leave)
        local n=0
        while music.state.current==cue and not music.state.destination and cue.time<cue.duration and n<6000 do step(.05);n=n+1 end
        check(cue.time>=leave-.001 and cue.time<leave+.2,id..": the cue is left at final_lap_leave "..leave.." (cue clock "..cue.time..")")
        if t.final_lap_leave<=cue.duration-2+.001 then early=early+1 end
        music.stop_music();run(.5)
    end
    check(early==5,"all five cues are left on a bar line at least 2 s before their end: "..early)
    -- the legacy rule ignores it
    local id="iron_chorus";local t=registry.tracks[id];local saved=t.final_lap_leave
    music.legacy=true;player.RETIRE=0
    start(id);advance_to(40);music.enter_final_lap();step(DT);until_switch(id,5);run(1)
    local cue=music.state.current;local n=0
    t.final_lap_leave=cue.duration-12                                            -- far from the end, so that the two rules cannot be mistaken for each other
    while music.state.current==cue and not music.state.destination and cue.time<cue.duration and n<6000 do step(.05);n=n+1 end
    check(cue.time>=cue.duration-2-.001,"old rule: the cue is left 2 s before its end, final_lap_leave unused ("..cue.time.." / "..t.final_lap_leave..")")
    t.final_lap_leave=saved
    music.legacy=false;player.RETIRE=.2
    music.stop_music();run(.5)
end

-- 8. the old behaviour on a switch (racing.music_final=old): a fixed 2 s, the cue from its start at its own gain, a cosine fade, a restart that cuts at once -----------------------------------------------------------
do
    local id="frostfire_run";local t=registry.tracks[id]
    music.legacy=true;player.RETIRE=0
    start(id);advance_to(40);music.enter_final_lap();step(DT)
    local at,waited=until_switch(id,5)
    check(at and math.abs(waited-2.0)<.1,"old rule: the cue starts after 2 s ("..tostring(waited)..")")
    check(music.state.current.time<.5 and music.state.current.gain==music.FINAL_GAIN and plays[#plays].options.start_time==nil,"old rule: from its start, at the base gain, no start_time")
    step(.4);local c,o=music.state.current,music.state.outgoing
    close(c.weight+o.weight,1,1e-6,"old rule: the weights of the fade add up to 1 (amplitude)")
    music.restart_music();step(DT)
    check(not audio.voices.active[o.handle.serial],"old rule: a restart cuts the voice of the same sound at once")
    music.legacy=false;player.RETIRE=.2
    music.stop_music();run(.5)
end

scope='shell';music.finalize();assert(audio.voices.count()==0)
print("MUSIC FINAL PASS: "..checks.." checks")
