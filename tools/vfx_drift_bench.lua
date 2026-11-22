-- Sprint 3 / AP-07: what the drift smoke costs the CPU per frame, old tyre logic against the current one (pure Lua, no engine: Lua 5.4 of the test runner, NOT LuaJIT of the game, so the
-- absolute numbers are an upper bound and only the ratio and the worst case mean something). Twelve karts, every one stepped once per frame like game/core/racers/view.lua does, in four
-- states: all rolling (nothing smokes), six drifting, all twelve drifting, all twelve drifted and let go (the trail runs out).
--   python3 tools/validation/run_lua.py tools/vfx_drift_bench.lua [BASE_REF] [FRAMES]
local args=ARGS or {}
local base_ref=args[1] or "cd2cbc5"
local FRAMES=tonumber(args[2]) or 20000
local pipe=assert(io.popen("git show "..base_ref..":game/core/racers/tyres.lua 2>/dev/null"))
local source=pipe:read("a");pipe:close()
local old=assert(load(source,"old_tyres"))()
local new=require "game.core.racers.tyres"
local DT=1/60
local function fleet(module,drifting,tier)
    local karts={}
    for i=1,12 do
        local k={speed=25,vx=25*.1,vz=25*math.sqrt(.99),yaw=0,grounded=true,surface="road",brake=0,drifting=i<=drifting,drift_tier=tier,x=i*5,z=0}
        karts[i]={t=module.new(),k=k}
    end
    return karts
end
local function run(module,karts,frames,cycle)
    local clock=os.clock()
    for f=1,frames do
        if cycle and f%cycle==0 then for i=1,12 do karts[i].k.drifting=not karts[i].k.drifting end end      -- the button goes on and off: the trail never runs dry
        for i=1,12 do
            local e=karts[i]
            e.k.x=e.k.x+e.k.vx*DT;e.k.z=e.k.z+e.k.vz*DT
            module.step(e.t,e.k,DT,1)
        end
    end
    return (os.clock()-clock)/frames*1e6       -- microseconds per frame for all twelve karts
end
local function median(module,build,frames,release)
    local runs={}
    for r=1,5 do local karts=build();runs[r]=run(module,karts,frames,release) end
    table.sort(runs)
    return runs[3]
end
print(string.format("%-34s %12s %12s %8s","state (12 karts, per frame)","old us","new us","ratio"))
for _,case in ipairs({
    {"all rolling",0,3,nil},
    {"six drifting (tier 2)",6,2,nil},
    {"twelve drifting (tier 3)",12,3,nil},
    {"twelve drifting 1 s on / 1 s off",12,3,60},
}) do
    local name,drifting,tier,release=case[1],case[2],case[3],case[4]
    local o=median(old,function() return fleet(old,drifting,tier) end,FRAMES,release)
    local n=median(new,function() return fleet(new,drifting,tier) end,FRAMES,release)
    print(string.format("%-34s %12.2f %12.2f %7.2fx",name,o,n,n/o))
end
print(string.format("frame budget at 60 Hz: 16667 us; Lua 5.4 runner, %d frames per run, median of 5 runs",FRAMES))
