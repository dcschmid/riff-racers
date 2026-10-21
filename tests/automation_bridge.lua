-- The riff_racers.* channel of the Automation Bridge (game/main/automation.lua, docs/automation-bridge.md): read-only, parameterless, JSON-clean, bounded,
-- silent without the bridge, and without any effect on the race. The extension itself is native and only exists in `./tools/defold build --bridge` engines
-- (tools/validation/automation_probe.py checks it natively); here a fake api records every call the module makes.
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local automation=require "game.main.automation"
local fixtures=require "tests.fixtures"
local world=require "game.worlds.metal.world"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end

-- A minimal strict JSON encoder: errors on anything the bridge could not carry (functions, cycles, NaN/inf, mixed keys); returns the byte length.
local function encode(value,depth,seen)
    depth=depth or 0;seen=seen or {}
    assert(depth<=16,"JSON deeper than 16 levels")
    local t=type(value)
    if t=="nil" then return "null" elseif t=="boolean" then return tostring(value)
    elseif t=="number" then assert(value==value and value~=math.huge and value~=-math.huge,"NaN or infinity in a published value");return string.format("%.14g",value)
    elseif t=="string" then return '"'..value:gsub('[%c"\\]',function(c) return string.format("\\u%04x",c:byte()) end)..'"'
    elseif t=="table" then
        assert(not seen[value],"cycle in a published value");seen[value]=true
        local n,keys=0,0;for _ in pairs(value) do keys=keys+1 end
        for i=1,#value do n=i end
        local out={}
        if keys==n then
            for i=1,n do out[i]=encode(value[i],depth+1,seen) end
            seen[value]=nil;return "["..table.concat(out,",").."]"
        end
        for k,v in pairs(value) do
            assert(type(k)=="string","non-string key in a published object: "..tostring(k))
            out[#out+1]=encode(k,depth+1,seen)..":"..encode(v,depth+1,seen)
        end
        seen[value]=nil;return "{"..table.concat(out,",").."}"
    end
    error("a "..t.." cannot be published")
end

local function fake()
    local api={commands={},described={},published={},events={},publishes=0}
    function api.command(name,fn) assert(not api.commands[name],"registered twice: "..name);api.commands[name]=fn end
    function api.describe(kind,name,meta) api.described[#api.described+1]={kind=kind,name=name,meta=meta} end
    function api.publish(name,value) api.published[name]=value;api.publishes=api.publishes+1 end
    function api.emit(name,value) api.events[#api.events+1]={name=name,data=value} end
    return api
end
local function new_session(laps)
    local track=fixtures.loop();track.laps=laps or 2
    local s=runtime.new(world,track,fixtures.flat(),{difficulty="headliner",seed=731,telemetry=true})
    manager.start(s.race)
    return s
end

-- Without the bridge nothing happens: no module, no cost.
check(automation.new(nil)==nil and rawget(_G,"automation_bridge")==nil,"no bridge, no channel")

-- Registration: only riff_racers.* names in the allowed alphabet, every one described, no evaluation or write verb, nothing with a parameter.
local api=fake()
local a=automation.new(api)
check(a~=nil,"the channel starts when the bridge is there")
local allowed={}
for _,group in pairs(automation.names) do for _,name in ipairs(group) do allowed[name]=true end end
local count=0
for name in pairs(api.commands) do
    count=count+1
    check(allowed[name],"unexpected command "..name)
    check(name:find("^riff_racers%.")~=nil and #name<=128 and name:find("^[%w_%-:]+%.?[%w_%-:%.]*$")~=nil,"legal bridge name "..name)
    check(not name:lower():find("eval") and not name:lower():find("exec") and not name:lower():find("lua") and not name:lower():find("set") and not name:lower():find("write")
        and not name:lower():find("reset") and not name:lower():find("start") and not name:lower():find("run"),"no verb that could run or change anything: "..name)
end
check(count==#automation.names.commands and count==5,"exactly the five documented commands")
local seen_kind={}
for _,d in ipairs(api.described) do
    check(allowed[d.name] and d.name:find("^riff_racers%.")~=nil,"described name belongs to the project: "..d.name)
    check(type(d.meta.description)=="string" and #d.meta.description>10 and #d.meta.description<=4096,"every contract has a description")
    seen_kind[d.kind.."/"..d.name]=true
end
for _,name in ipairs(automation.names.commands) do check(seen_kind["command/"..name],name.." is described") end
for _,name in ipairs(automation.names.states) do check(seen_kind["state/"..name],name.." is described") end
for _,name in ipairs(automation.names.events) do check(seen_kind["event/"..name],name.." is described") end

-- A bridge that refuses a registration must not stop the game.
do
    local bad=fake();function bad.command() error("name rejected") end
    local original=print;print=function() end
    local result=automation.new(bad)
    print=original
    check(result==nil,"a refused registration switches the channel off instead of raising")
end

-- Running it: states and events are JSON-clean and bounded by the bridge's 32 KiB, and every state is published.
local session=new_session(2)
local ticks=0
local function tick(n)
    for _=1,n do
        runtime.step(session,nil,1/60,true)
        automation.check(a,session,1/60)
        ticks=ticks+1
    end
end
tick(60*4)
check(not a.dead,"the channel survives four seconds of racing")
for _,name in ipairs(automation.names.states) do
    local value=api.published[name]
    check(value~=nil,name.." was published")
    local bytes=#encode(value)
    check(bytes<32*1024,name.." stays under the 32 KiB limit ("..bytes..")")
end
local race=api.published["riff_racers.race"]
check(race.phase=="racing" and race.racers==12 and #race.drivers==12 and race.track==session.track.id and race.seed==731 and race.difficulty=="headliner","race snapshot identifies track, difficulty, seed and grid")
check(#api.published["riff_racers.ai"].drivers==11 and race.drivers[1].human and api.published["riff_racers.telemetry"].enabled==true,"the 11 AI drivers are listed (slot 1 is the human); telemetry shows up when the session records it")
check(api.published["riff_racers.balance"].racers==12 and #api.published["riff_racers.balance"].order==12,"the balance state carries the order")
check(api.published["riff_racers.rivalry"].enabled==true and type(api.published["riff_racers.rivalry"].rivalries)=="table" and api.commands["riff_racers.rivalry.report"]().enabled==true,"the rivalry state and its report command are live and read-only")
check(api.publishes>=#automation.names.states*7 and api.publishes<=#automation.names.states*9,"states are published about twice a simulated second, not every tick ("..api.publishes..")")
local names={}
for _,e in ipairs(api.events) do names[e.name]=(names[e.name] or 0)+1 end
check(names["riff_racers.race.session"]==1 and names["riff_racers.race.phase"]>=2,"one session event and the phase changes were emitted")
for _,e in ipairs(api.events) do encode(e.data);check(allowed[e.name],"event "..e.name.." is a documented name") end
-- Every command answers with JSON-clean data and ignores whatever it is handed.
for name,fn in pairs(api.commands) do
    local plain=encode(fn())
    local hostile=encode(fn({slot=3,code="os.exit()",command="x",name="y"},"extra",42))
    check(#plain<32*1024 and plain==hostile,name.." answers the same whatever the payload says")
end
check(api.commands["riff_racers.balance.ladder"]().difficulties[5].id=="legendary_set" and #api.commands["riff_racers.balance.ladder"]().difficulties==5,"the ladder lists the five authored difficulties")
-- The ladder is a copy: writing into it cannot reach the data the game reads.
do
    local ladder=api.commands["riff_racers.balance.ladder"]()
    ladder.difficulties[5].ai.corner_execution=-1;ladder.difficulties[5].laps=1
    local difficulty=require "game.core.race.difficulty"
    check(difficulty.get("legendary_set").lap_count==11 and difficulty.get("legendary_set").ai.corner_execution>0,"the ladder command returns a copy")
end

-- Laps and finishes: once each.
tick(60*40)
local laps,finishes={}, {}
for _,e in ipairs(api.events) do
    if e.name=="riff_racers.race.lap" then laps[e.data.slot.."/"..e.data.lap]=(laps[e.data.slot.."/"..e.data.lap] or 0)+1 end
    if e.name=="riff_racers.race.finish" then finishes[e.data.slot]=(finishes[e.data.slot] or 0)+1 end
end
local anyLap=false;for key,n in pairs(laps) do anyLap=true;check(n==1,"lap event "..key.." was emitted once") end
check(anyLap,"lap events were emitted")
for slot,n in pairs(finishes) do check(n==1,"finish event for slot "..slot.." was emitted once") end

-- The channel changes nothing: the same race with and without it is the same race, frame for frame, and draws no AI random number.
do
    local with,without=new_session(2),new_session(2)
    local api2=fake();local b=automation.new(api2)
    for _=1,60*20 do
        runtime.step(with,nil,1/60,true);automation.check(b,with,1/60)
        for _,fn in pairs(api2.commands) do fn({slot=1}) end
        runtime.step(without,nil,1/60,true)
    end
    for i,k in ipairs(with.karts) do
        local o=without.karts[i]
        check(k.x==o.x and k.z==o.z and k.yaw==o.yaw and k.speed==o.speed and k.vx==o.vx and k.vz==o.vz,"kart "..i.." is where it would be without the channel")
        local sa,sb=with.ai[i].random and with.ai[i].random.state,without.ai[i].random and without.ai[i].random.state
        if sa then check(sa[1]==sb[1] and sa[2]==sb[2] and sa[3]==sb[3] and sa[4]==sb[4],"AI random stream "..i.." untouched") end
        check(with.ai[i].state==without.ai[i].state and with.race.drivers[i].passed==without.race.drivers[i].passed,"AI "..i.." decides the same")
    end
    check(not b.dead,"no error while it watched")
end

-- A restart (a new session object) is attached again and announced.
do
    local api3=fake();local c=automation.new(api3)
    local first,second=new_session(2),new_session(3)
    automation.check(c,first,1/60);automation.check(c,second,1/60)
    local sessions=0;for _,e in ipairs(api3.events) do if e.name=="riff_racers.race.session" then sessions=sessions+1 end end
    check(sessions==2 and api3.commands["riff_racers.race.snapshot"]().racers==#second.race.drivers and c.session==second,"a second session is announced and the commands follow it")
end

-- The source holds no door to arbitrary code and no path to a write: no load/loadstring/dofile/require of data, no setfenv, no os/io.
do
    local file=assert(io.open("game/main/automation.lua","r"));local text=file:read("a");file:close()
    for _,bad in ipairs({"loadstring","dofile","setfenv","%f[%w_]load%s*%(","%f[%w_]os%.","%f[%w_]io%.","debug%.","getfenv","rawset","%.random","math%.random"}) do
        check(not text:find(bad),"automation.lua contains no "..bad)
    end
    for _ in text:gmatch('require%s*"([^"]+)"') do end
    for module in text:gmatch('require%s*"([^"]+)"') do check(module=="game.core.race.difficulty" or module=="game.core.build_info" or module=="game.core.ai.rivalry","only fixed game modules are required: "..module) end
end
print("AUTOMATION BRIDGE PASS: "..checks.." registration, read-only, JSON, size, event-once, no-effect and no-eval assertions")
