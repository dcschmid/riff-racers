-- Development-only recorder of the audio LIFECYCLE (Sprint 4, S4-37). Nothing here runs without the switch `racing.audio_life` (1 = snapshots, flood = snapshots and the engine-side instance count), and nothing here
-- writes a game state: it reads the voice registry, the soundtrack coordinator and the shell's screen name, and prints `AUDIO_LIFE` lines that tools/audio_pipeline/life_report.py turns into
-- docs/engineering/audio-sprint-4/audio-lifecycle-log.csv and the checks of 13-qa-results.md.
--
-- A snapshot is taken (a) when the shell's screen changes, (b) 2.5 s after it (the quiet point: the screen has had time to start and to stop what it ended), (c) every 10 s, (d) when the race session ends (`stop`).
-- Fields: what the REGISTRY holds (voices, loops, per bank, the handles without a play_id, the distinct components), the LIFECYCLE COUNTERS of the registry (every loop that starts must end exactly once:
-- started - ended = loops now), the stops still waiting for their answer, the soundtrack coordinator (current, outgoing, menu, sting, destination, banks loaded and retiring), the banks attached (and paused), the Lua
-- heap and the process memory (Linux: /proc/self/status).
--
-- With `flood` the ENGINE's own count is measured as well, by the method of docs/engineering/audio-sprint-4/voice-lifecycle-test-results.md: at the quiet point 60 voices at gain 0 are started on one component of
-- the shell's ui bank, 0.25 s later all are stopped by id, and the stops that are answered (`sound_stopped`) are the free instances of the engine's 48; (48 - free) - registry voices - stops in flight = the
-- instances that something holds without the registry knowing (`unmanaged`). The flood makes the engine log `ERROR:GAMESYS ... all sounds instances are used` for every voice that did not fit: expected, only with `flood`.
local M={}
-- the service requires this module (its update calls it), so this module must not require the service back (Bob refuses a circular dependency): it reads it from package.loaded
local audio=setmetatable({},{__index=function(_,key) return package.loaded["game.core.audio.service"][key] end})
local registry=require "game.content.audio.sounds"
local build=require "game.core.build_info"
local mode
local QUIET_AT,EVERY,FLOOD=2.5,10,60
local state={t=0,last_screen=nil,entered=0,quiet_done=false,tick=0,flood=nil,seq=0}
local function setting()
    if mode==nil then mode=build.dev_config("racing.audio_life","0") end
    return mode
end
function M.enabled() return setting()~="0" end
function M.set_mode(value) mode=value end          -- tests only: the switch is read once from the configuration, a test sets it
local function memory()
    local f=io.open("/proc/self/status","r")
    if not f then return 0,0 end
    local text=f:read("*a");f:close()
    return tonumber(text:match("VmRSS:%s*(%d+)")) or 0,tonumber(text:match("VmHWM:%s*(%d+)")) or 0
end
local function screen()
    local app=package.loaded["game.app.state"]
    return app and tostring(app.current) or "-",app and app.revision or 0
end
local function by_bank()
    local counts={}
    for _,h in pairs(audio.voices.active) do counts[h.bank]=(counts[h.bank] or 0)+1 end
    local names={};for name in pairs(counts) do names[#names+1]=name end
    table.sort(names)
    for i,name in ipairs(names) do names[i]=name..":"..counts[name] end
    return #names>0 and table.concat(names,",") or "-"
end
local function attached()
    local names={}
    for name,bank in pairs(audio.voices.banks) do names[#names+1]=name..(bank.paused and "(p)" or "") end
    table.sort(names)
    return #names>0 and table.concat(names,",") or "-"
end
local function names_of(set)
    local list={};for k in pairs(set or {}) do list[#list+1]=tostring(k) end
    table.sort(list);return #list>0 and table.concat(list,",") or "-"
end
-- What the audio modules THEMSELVES keep: the table entries reachable from every module `game.core.audio.*` (its fields and the upvalues of its functions), not following into other modules, the registries
-- (`game.content.*`) or the globals. A number that grows with every scene change is a leak in the audio; one that does not says the growth of the heap is somewhere else.
local function held()
    local seen={[_G]=true,[package.loaded]=true}
    local audio_modules={}
    for name,module in pairs(package.loaded) do
        if type(module)=="table" then
            if name:match("^game%.core%.audio%.") and name~="game.core.audio.life" then audio_modules[#audio_modules+1]={name:match("([^.]+)$"),module}
            else seen[module]=true end
        end
    end
    table.sort(audio_modules,function(a,b) return a[1]<b[1] end)
    local total,per=0,{}
    for _,entry in ipairs(audio_modules) do
        local name,module=entry[1],entry[2]
        local count,stack=0,{module}
        for _,value in pairs(module) do
            if type(value)=="function" and debug and debug.getupvalue then
                local i=1
                while true do
                    local upname,upvalue=debug.getupvalue(value,i)
                    if upname==nil then break end
                    if type(upvalue)=="table" and not seen[upvalue] then stack[#stack+1]=upvalue end
                    i=i+1
                end
            end
        end
        while #stack>0 and count<200000 do
            local t=table.remove(stack)
            if not seen[t] then
                seen[t]=true
                for k,v in pairs(t) do
                    count=count+1
                    if type(v)=="table" and not seen[v] then stack[#stack+1]=v end
                    if type(k)=="table" and not seen[k] then stack[#stack+1]=k end
                end
            end
        end
        if count>0 then total=total+count;per[#per+1]={name,count} end
    end
    table.sort(per,function(a,b) if a[2]~=b[2] then return a[2]>b[2] end return a[1]<b[1] end)
    local top={}
    for i=1,math.min(5,#per) do top[#top+1]=per[i][1]..":"..per[i][2] end
    return total,#top>0 and table.concat(top,",") or "-"
end
M.held=held
local function stop_names(list,key)
    local counts={}
    for _,entry in pairs(list) do local name=(type(entry)=="table" and entry[key] or tostring(entry))..(type(entry)=="table" and entry.paused and "(paused)" or "");counts[name]=(counts[name] or 0)+1 end
    local names={};for name,n in pairs(counts) do names[#names+1]=name.."x"..n end
    table.sort(names);return #names>0 and table.concat(names,",") or "-"
end
-- why starts were refused (the registry's own counters): by kind, and the ten sounds that were refused most with their reason
local function denied_detail()
    local kinds,sounds={},{}
    for kind,n in pairs(audio.voices.denied) do if n>0 then kinds[#kinds+1]=kind..":"..n end end
    for key,n in pairs(audio.voices.denied_by) do sounds[#sounds+1]=key.."="..n end
    table.sort(kinds);table.sort(sounds)
    while #sounds>10 do table.remove(sounds) end
    return #kinds>0 and table.concat(kinds,",") or "-",#sounds>0 and table.concat(sounds,",") or "-"
end
local function lost_names()
    local names={};for key,n in pairs(audio.voices.unconfirmed_by) do names[#names+1]=key.."x"..n end
    table.sort(names);return #names>0 and table.concat(names,",") or "-"
end
local function voice_id(voice) return voice and voice.handle and audio.voices.active[voice.handle.serial]==voice.handle and "yes" or (voice and "DEAD" or "-") end
local function music_fields()
    local music=package.loaded["game.core.audio.music"]
    local s=music and music.state
    if not s then return "mode=- cur=- out=- menu=- sting=- dest=- fade=0 sting_out=0 loaded=- retiring=- loading=- pending=-" end
    local banks=s.banks or {}
    local function id(voice) return voice and (voice.id or voice.cue or voice.bank) or "-" end
    return string.format("mode=%s cur=%s:%s out=%s:%s menu=%s:%s sting=%s:%s dest=%s fade=%d sting_out=%d loaded=%s retiring=%s loading=%s pending=%s",
        tostring(music.mode),id(s.current),voice_id(s.current),id(s.outgoing),voice_id(s.outgoing),id(s.menu),voice_id(s.menu),id(s.sting),voice_id(s.sting),s.destination and tostring(s.destination.bank) or "-",
        s.fade and 1 or 0,#(s.sting_out or {}),names_of(banks.loaded),names_of(banks.retiring),banks.loading and tostring(banks.loading.bank) or "-",banks.pending and tostring(banks.pending.bank) or "-")
end
function M.snapshot(tag,extra)
    if not M.enabled() then return end
    state.seq=state.seq+1
    local v=audio.voices
    local report=v.audit()
    local cat={sfx=0,ambience=0,ui=0,music=0}
    local urls,distinct,without_id={},0,0
    local engines={low=0,high=0,opponent=0}
    for _,h in pairs(v.active) do
        cat[h.category]=(cat[h.category] or 0)+1
        local kind=h.id:match("^engine_(%a+)")
        if kind and engines[kind]~=nil then engines[kind]=engines[kind]+1 end
        if not urls[h.url] then urls[h.url]=true;distinct=distinct+1 end
        if type(h.play_id)~="number" then without_id=without_id+1 end
    end
    local denied_kinds,denied_by=denied_detail()
    local shell,rev=screen()
    local rss,hwm=memory()
    local heap
    if tag=="quiet" or tag=="end" then collectgarbage();collectgarbage() end        -- a settled heap at the places the report compares; the other snapshots do not touch the collector
    heap=collectgarbage("count")
    local entries,top="-","-"
    if tag=="quiet" or tag=="end" then local n,list=held();entries,top=tostring(n),list end
    print(string.format("AUDIO_LIFE seq=%d tag=%s t=%.3f shell=%s rev=%d voices=%d loops=%d sfx=%d ambience=%d ui=%d music_voices=%d by_bank=%s components=%d without_id=%d dups=%d engines=%d/%d/%d started=%d ended=%d stopping=%d unconfirmed=%d stale=%d "..
        "play_failures=%d stop_failures=%d denied=%d evictions=%d peak=%d denied_kinds=%s denied_by=%s stops_pending=%s stops_lost=%s banks=%s %s lua_kb=%.0f audio_entries=%s audio_top=%s rss_kb=%d hwm_kb=%d%s",
        state.seq,tag,socket.gettime(),shell,rev,v.count(),report.loops,cat.sfx,cat.ambience,cat.ui,cat.music,by_bank(),distinct,without_id,report.duplicate_components+report.duplicate_owners,engines.low,engines.high,engines.opponent,v.loop_started,v.loop_ended,report.stopping,report.unconfirmed_stops,
        report.stale_callbacks,report.play_failures,report.stop_failures,(function() local n=0;for _,c in pairs(v.denied) do n=n+c end return n end)(),v.evictions,v.peak,denied_kinds,denied_by,stop_names(v.stopping,"sound"),lost_names(),attached(),music_fields(),heap,entries,top,rss,hwm,extra or ""))
end
-- the engine-side count of free instances (see the head of this file)
local function start_flood()
    local bank=audio.voices.banks.ui
    local def=registry.confirm or registry.navigate
    if not bank or not def or not bank.prefix then return false end
    local url=bank.prefix..def.components[1]
    local flood={url=url,ids={},answers=0,time=0,phase="start",registry_voices=audio.voices.count(),stopping=audio.voices.audit().stopping}
    for i=1,FLOOD do
        local ok,id=pcall(sound.play,url,{gain=0,pan=0,speed=1},function(_,message_id) if message_id==hash("sound_stopped") or message_id==hash("sound_done") then flood.answers=flood.answers+1 end end)
        if ok and type(id)=="number" then flood.ids[#flood.ids+1]=id end
    end
    state.flood=flood
    return true
end
local function step_flood(dt)
    local f=state.flood
    f.time=f.time+dt
    if f.phase=="start" and f.time>=.25 then
        for _,id in ipairs(f.ids) do pcall(sound.stop,f.url,{play_id=id}) end
        f.phase="stopped";f.time=0
    elseif f.phase=="stopped" and f.time>=.6 then
        -- the stops of the flood are answered one by one; a voice the engine refused never answers: the answers are the instances that were free
        local free=f.answers
        local max=48
        local held=max-free
        -- held - registry voices: the instances nothing in the registry accounts for. `pending` is the number of stops that were still on their way when the flood began (a stop that WILL be answered still holds its
        -- instance until it is; one that never is, because its collection was unloaded, holds none): the report reads `unmanaged` against it.
        M.snapshot("flood",string.format(" engine_free=%d engine_held=%d unmanaged=%d pending_stops=%d flood_plays=%d",free,held,held-f.registry_voices,f.stopping,#f.ids))
        state.flood=nil
    end
end
function M.update(dt)
    if not M.enabled() then return end
    state.t=state.t+dt
    local shell,rev=screen()
    if state.flood then step_flood(dt);return end
    if shell~=state.last_screen then
        state.last_screen=shell;state.entered=state.t;state.quiet_done=false
        M.snapshot("state")
    end
    if not state.quiet_done and state.t-state.entered>=QUIET_AT then
        state.quiet_done=true
        M.snapshot("quiet")
        if setting()=="flood" and shell~="RACE" and shell~="RACE_INTRO" and shell~="RACE_LOADING" and shell~="RACE_FINISH" then start_flood() end
    end
    state.tick=state.tick+dt
    if state.tick>=EVERY then state.tick=0;M.snapshot("tick") end
end
return M
