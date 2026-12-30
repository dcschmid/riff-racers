-- Opt-in measurement of the Lua side of a race (development only, like render_benchmark.lua): what the JIT compiler does in the engine and which Lua functions the frame time goes to.
--   --config=racing.lua_profile=1            prints LUA_PROFILE lines once, `racing.lua_profile_seconds` (20) after GO + `racing.lua_profile_after` (30), then leaves the game
--   --config=racing.lua_jit=off|on|default   the JIT compiler for the whole run
--   --config=racing.lua_jitopt=maxtrace:4000,maxmcode:16384   limits of the JIT compiler (LuaJIT `jit.opt.start`), instead of the game's own
--   --config=racing.lua_gc=100:400           pause and step multiplier of the garbage collector, instead of the game's own
--   --config=racing.lua_profile_traces=1     also counts what the compiler does (start / stop / abort / flush), over the whole session, with one line per race start (LUA_SESSION)
--   --config=racing.lua_profile_flush=8      with the counts: at the start of race 8 all compiled code is thrown away once (its share of the Lua heap)
--   --config=racing.lua_profile_spikes=22    prints every frame longer than that many ms with the time of the big steps in it (LUA_SPIKE), and where frames go on average (LUA_SPIKE_MEAN)
--   --config=racing.lua_profile_alloc=1      with the spike list: the garbage collector stands still for the window and the mean list also says how many KiB each step allocates per frame
--   --config=racing.lua_profile_atomic=1     at the end of the window: how long the longest step of a garbage collection is, and what makes it longer (LUA_ATOMIC)
-- The sampling profiler is LuaJIT's own (`jit.profile`, 1 ms); nothing here runs in normal play.
local M={}
-- The steps a frame is made of, wrapped with a clock while the spike list is on. Nested ones (">") are part of the one above them.
local STEPS={{"game.main.runtime","step","runtime"},{"game.core.ai.driver","step",">ai"},{"game.core.kart.controller","step",">kart"},{"game.core.audio.events","emit",">events"},{"game.core.pit.manager","step",">pit"},
    {"game.core.audio.session","step","audio"},{"game.main.shell","step","shell"},{"game.core.environment.life","step","life"},{"game.main.cameras","step","cameras"},{"game.core.audio.presentation","step","presentation"},
    {"game.render.weather_marks","step","marks"},{"game.core.weather.manager","step",">weather"},{"game.core.rewind.recorder","step",">rewind"},{"game.core.race.telemetry","step",">telemetry"},{"game.core.scoring.score","step",">score"},
    {"game.core.feedback.effects","step","effects"},{"game.core.racers.view","step","racers"},{"game.core.audio.presentation","values",">values"},{"game.core.environment.crowd","step",">crowd"},{"game.core.environment.native_animation","step",">native"},{"game.core.environment.fx","step",">fx"},{"game.render.weather_fx","apply","weather_fx"},{"game.render.lighting","apply","lighting"},{"game.render.shadow","draw","shadow"},{"game.ui.hud.hud","step","hud"},{"game.ui.hud.model","step",">hud_model"},{"game.render.marks_pass","draw","marks_pass"},{"game.render.look","step","look"},{"game.core.camera.chase","step",">chase"},{"game.core.track.query","nearest",">nearest"},{"game.core.track.query","surface",">surface"},{"game.core.audio.service","set_loop_gain",">gain"},{"go","set",">go.set"},{"go","set_position",">go.pos"},{"go","set_scale",">go.scale"},{"go","set_rotation",">go.rot"},{"go","get",">go.get"},{"msg","post",">msg.post"},{"msg","url",">msg.url"},{"_G","hash",">hash"},{"physics","raycast",">raycast"},{"vmath","vector3",">v3"},{"vmath","vector4",">v4"},{"render","draw",">draw"},{"game.render.atmosphere","apply",">atm"},{"game.render.weather_look","apply",">wlook"},{"game.render.tyre_smoke","apply",">smoke"},{"game.core.racers.driver_motion","step",">dmotion"},{"vmath","inv",">inv"},{"game.render.constants","send",">send"},{"camera","get_view",">getview"},{"sound","set_gain",">sgain"},{"gui","set_position",">guipos"},{"gui","set_color",">guicol"},{"gui","set_text",">guitext"},{"gui","set_scale",">guiscale"},{"gui","set_rotation",">guirot"},{"gui","set_size",">guisize"},{"game.core.environment.motion","sample",">motion"},{"game.core.environment.cheer","boost",">cheer"},{"game.core.track.gimmicks","stage",">stage"},{"game.core.track.gimmicks","piston",">piston"},{"game.render.world_pass","draw","world_pass"},{"game.render.pipeline","finish","pipeline"}}
local function spikes(limit)
    local state={limit=limit,cost={},sum={},heap={},calls={},order={},frames=0}
    for _,entry in ipairs(STEPS) do
        local module=package.loaded[entry[1]]
        local original=module and type(module)=="table" and module[entry[2]]
        if original then
            local name=entry[3];state.order[#state.order+1]=name;state.cost[name]=0;state.sum[name]=0;state.heap[name]=0;state.calls[name]=0
            local function done(t,kb,...)          -- (passes on exactly the values of the step: one more nil would be one more argument of an engine call)
                state.cost[name]=state.cost[name]+(socket.gettime()-t)*1000;state.heap[name]=state.heap[name]+collectgarbage("count")-kb;state.calls[name]=state.calls[name]+1
                return ...
            end
            module[entry[2]]=function(...)
                return done(socket.gettime(),collectgarbage("count"),original(...))
            end
        end
    end
    return state
end
local function spike_frame(state,race)
    local now=socket.gettime();local kb=collectgarbage("count")
    if state.last then
        local ms=(now-state.last)*1000
        state.frames=state.frames+1
        local parts={}
        for _,name in ipairs(state.order) do
            local cost=state.cost[name];state.sum[name]=state.sum[name]+cost
            if cost>=.4 then parts[#parts+1]=string.format("%s=%.1f",name,cost) end
        end
        if ms>state.limit then print(string.format("LUA_SPIKE t=%.2f ms=%.1f heap_kb=%.0f (%+.0f) %s",race.elapsed,ms,kb,kb-state.kb,table.concat(parts," "))) end
    end
    for name in pairs(state.cost) do state.cost[name]=0 end
    state.first=state.first or kb
    state.last,state.kb=now,kb
end
-- What the one step of a collection that cannot be split costs in this state of the game (LUA_ATOMIC): two whole collections in small steps, the longest step of them.
local function atomic(label)
    collectgarbage("restart");collectgarbage("collect");collectgarbage("collect")
    local function run(prepare)
        prepare()
        local longest,total,steps=0,0,0
        repeat
            local t=socket.gettime();local done=collectgarbage("step",0);local d=(socket.gettime()-t)*1000
            total,steps=total+d,steps+1;if d>longest then longest=d end
        until done
        return string.format("%.1f/%.1f ms (%d steps)",longest,total,steps)
    end
    local kept={}
    print("LUA_ATOMIC "..label.." heap="..math.floor(collectgarbage("count")).." KiB, longest step/whole collection: as it is "..run(function() end)
        .." | after 20000 lost vectors "..run(function() collectgarbage("stop");for i=1,20000 do vmath.vector4(i,0,0,0) end;collectgarbage("restart") end)
        .." | after 20000 lost tables "..run(function() collectgarbage("stop");for i=1,20000 do local t={i} end;collectgarbage("restart") end)
        .." | with 20000 kept vectors "..run(function() for i=1,20000 do kept[i]=vmath.vector4(i,0,0,0) end end))
    kept=nil
end
function M.new()
    local config=require("game.core.build_info").dev_config
    if config("racing.lua_profile","0")~="1" then return nil end
    local jit=rawget(_G,"jit")
    if not jit then print("LUA_PROFILE no jit library");return nil end
    local mode=config("racing.lua_jit","default")
    if mode=="off" then jit.off();jit.flush() elseif mode=="on" then jit.on() end
    local opt=config("racing.lua_jitopt","")
    if opt~="" then
        local load=package.preload["jit.opt"]
        local lib=package.loaded["jit.opt"] or load and load("jit.opt")
        local list={}
        for part in opt:gmatch("[^,]+") do list[#list+1]=part:gsub(":","=") end
        lib.start(unpack(list));print("LUA_PROFILE jitopt="..table.concat(list," "))
    end
    local pause,step=config("racing.lua_gc",""):match("^(%d+):(%d+)$")
    if pause then collectgarbage("setpause",tonumber(pause));collectgarbage("setstepmul",tonumber(step));print("LUA_PROFILE gc pause="..pause.." stepmul="..step) end
    local traces=M.traces
    if not traces and config("racing.lua_profile_traces","0")=="1" then          -- attached once: the counts run on over every race of the session (does the trace store ever fill up and get emptied?)
        traces={start=0,stop=0,abort=0,flush=0,why={}};M.traces=traces
        jit.attach(function(what,_,_,_,code)
            traces[what]=(traces[what] or 0)+1
            if what=="abort" then traces.why[tostring(code)]=(traces.why[tostring(code)] or 0)+1 end
        end,"trace")
    end
    if traces then          -- one line per race start: heap after a full collection, and at the race `racing.lua_profile_flush` the same after throwing all compiled code away (how much of the heap is compiled code?)
        M.races=(M.races or 0)+1
        local function heap(label) collectgarbage("collect");collectgarbage("collect");print(string.format("LUA_SESSION race=%d %s heap=%.0f KiB start=%d stop=%d abort=%d flush=%d",M.races,label,collectgarbage("count"),traces.start,traces.stop,traces.abort,traces.flush)) end
        heap("as it is")
        if M.races==tonumber(config("racing.lua_profile_flush","0")) then jit.flush();heap("compiled code thrown away") end
    end
    print("LUA_PROFILE jit="..tostring((jit.status())).." version="..tostring(jit.version).." flags="..table.concat({select(2,jit.status())}," ").." hook="..tostring(debug.gethook()))
    return {jit=jit,after=tonumber(config("racing.lua_profile_after","30")) or 30,seconds=tonumber(config("racing.lua_profile_seconds","20")) or 20,
        sampling=config("racing.lua_profile_sampling","1")=="1",spikes=tonumber(config("racing.lua_profile_spikes","0")) or 0,alloc=config("racing.lua_profile_alloc","0")=="1",atomic=config("racing.lua_profile_atomic","0")=="1",traces=traces,flat={},lines={},modes={},stacks={},n=0,frames=0}
end
local function sorted(counts,limit)
    local list={}
    for name,n in pairs(counts) do list[#list+1]={name=name,n=n} end
    table.sort(list,function(a,b) return a.n>b.n end)
    for i=#list,limit+1,-1 do list[i]=nil end
    return list
end
function M.step(state)
    if not state then return end
    local session=require("game.core.session").current
    local race=session and session.race
    if not race or race.phase~="racing" or race.elapsed<state.after then return end
    if not state.started then
        state.started=race.elapsed;state.wall=socket.gettime();state.cpu=os.clock()
        if state.traces then print(string.format("LUA_PROFILE_TRACES before start=%d stop=%d abort=%d flush=%d",state.traces.start,state.traces.stop,state.traces.abort,state.traces.flush)) end
        local load=package.preload["jit.profile"]
        state.profile=package.loaded["jit.profile"] or load and load("jit.profile")
        if state.sampling and state.profile then
            state.profile.start("li1",function(thread,samples,mode)
                state.n=state.n+samples
                state.modes[mode]=(state.modes[mode] or 0)+samples
                local top=state.profile.dumpstack(thread,"F",1)
                state.flat[top]=(state.flat[top] or 0)+samples
                local line=state.profile.dumpstack(thread,"pl",1)
                state.lines[line]=(state.lines[line] or 0)+samples
                local seen={}
                for name in state.profile.dumpstack(thread,"F;",40):gmatch("[^;]+") do        -- inclusive: every function on the stack counts once
                    if not seen[name] then seen[name]=true;state.stacks[name]=(state.stacks[name] or 0)+samples end
                end
            end)
        else print("LUA_PROFILE no sampling") end
        if state.spikes>0 then state.spike=spikes(state.spikes) end
        if state.alloc then collectgarbage("collect");collectgarbage("stop") end
        return
    end
    state.frames=state.frames+1
    if state.spike then spike_frame(state.spike,race) end
    if race.elapsed-state.started<state.seconds then return end
    if state.sampling and state.profile then state.profile.stop() end
    local wall=socket.gettime()-state.wall
    print(string.format("LUA_PROFILE_RESULT jit=%s frames=%d wall=%.2f fps=%.1f cpu=%.2f samples=%d lua_kb=%.0f",tostring((state.jit.status())),state.frames,wall,state.frames/wall,os.clock()-state.cpu,state.n,collectgarbage("count")))
    if state.traces then
        print(string.format("LUA_PROFILE_TRACES after start=%d stop=%d abort=%d flush=%d",state.traces.start,state.traces.stop,state.traces.abort,state.traces.flush))
        for _,e in ipairs(sorted(state.traces.why,12)) do print(string.format("LUA_PROFILE_ABORT %6d %s",e.n,e.name)) end
    end
    if state.atomic then atomic("with traces");if rawget(_G,"jit") then jit.flush() end;atomic("traces flushed") end
    if state.spike then
        local parts={}
        for _,name in ipairs(state.spike.order) do parts[#parts+1]=string.format("%s=%.2f",name,state.spike.sum[name]/math.max(1,state.spike.frames)) end
        print("LUA_SPIKE_MEAN ms per frame: "..table.concat(parts," "))
        if state.alloc then
            for i,name in ipairs(state.spike.order) do parts[i]=string.format("%s=%.2f(%.0fx%.0fB)",name,state.spike.heap[name]/math.max(1,state.spike.frames),state.spike.calls[name]/math.max(1,state.spike.frames),state.spike.heap[name]*1024/math.max(1,state.spike.calls[name])) end
            print(string.format("LUA_ALLOC_MEAN KiB per frame: all=%.1f %s",(state.spike.kb-state.spike.first)/math.max(1,state.spike.frames),table.concat(parts," ")))
        end
    end
    for mode,n in pairs(state.modes) do print(string.format("LUA_PROFILE_MODE %s %d",mode,n)) end       -- N compiled, I interpreted, C C code, G garbage collector, J compiler
    for _,e in ipairs(sorted(state.stacks,70)) do print(string.format("LUA_PROFILE_INCL %6d %s",e.n,e.name)) end
    for _,e in ipairs(sorted(state.flat,60)) do print(string.format("LUA_PROFILE_SELF %6d %s",e.n,e.name)) end
    for _,e in ipairs(sorted(state.lines,60)) do print(string.format("LUA_PROFILE_LINE %6d %s",e.n,e.name)) end
    sys.exit(0)
end
return M
