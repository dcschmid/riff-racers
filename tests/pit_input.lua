-- S5-34: the PIT button on the controller (pure Lua, no engine): default binding, one-shot, no repeat while held, the other buttons never ask for a stop, a button held through a pause
-- does not fire on resume, two controllers are independent, a double tap is request + cancel (the machine rule, game/core/pit/manager.lua). The engine side (virtual uinput pad, real
-- machine, bay, service) is tools/validation/pit_pad_stop_probe.py; the pause/focus paths of the menus are Sprint 2 (ui_focus, input_devices).
hash=hash or function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local bindings=require "game.core.preferences.bindings"
local devices=require "game.core.input.devices"
local manager=require "game.core.pit.manager"
local n=0
local function check(ok,message) n=n+1;assert(ok,message) end
local function read(file) local f=assert(io.open(file,"rb"));local s=f:read("*a");f:close();return s end

-- 1. The documented default: LEFT FACE (Linux button 307) = `pad_west` = PIT STOP; the engine binds that button.
check(bindings.defaults.gamepad.pit[1]=="pad_west" and #bindings.defaults.gamepad.pit==1,"the default controller binding of PIT STOP is pad_west")
check(bindings.buttons.pad_west=="LEFT FACE" and bindings.labels.pit=="PIT STOP","its words are LEFT FACE and PIT STOP")
check(read("game/main/controls.input_binding"):find('GAMEPAD_RPAD_LEFT action: "pad_west"',1,true),"the engine binds the left face button to pad_west")
local seen={}
for action,list in pairs(bindings.defaults.gamepad) do for _,source in ipairs(list) do check(not seen[source],"no button is bound twice: "..source);seen[source]=action end end
check(seen.pad_west=="pit" and seen.pad_drift=="drift" and seen.pad_confirm=="remix" and seen.pad_recover=="recover","the five controller buttons of the race are five different actions")

-- 2. One press = one request; holding does not repeat; a new press after the release is a new request.
devices.reset()
local function pad(index) return devices.handle("pad_connected",{gamepad=index}) end
local a,b=pad(0),pad(1)
devices.join(a);devices.join(b)
local function out(slot) return devices.read()[slot] end
devices.handle("pad_west",{gamepad=0,pressed=true,value=1})
check(out(1).pit==true,"a press of pad_west is a pit request of slot 1")
check(out(1).pit==false,"the request is consumed by the first read (one-shot)")
devices.handle("pad_west",{gamepad=0,value=1})
check(out(1).pit==false,"holding the button does not repeat the request")
devices.handle("pad_west",{gamepad=0,value=0,released=true})
check(out(1).pit==false,"the release is not a request")
devices.handle("pad_west",{gamepad=0,pressed=true,value=1})
check(out(1).pit==true,"a new press is a new request")
devices.handle("pad_west",{gamepad=0,value=0,released=true})

-- 3. The other buttons never ask for a stop, and the pit button never boosts, drifts or recovers.
for _,id in ipairs({"pad_confirm","pad_back","pad_drift","pad_remix","pad_recover"}) do
    devices.handle(id,{gamepad=0,pressed=true,value=1})
    local c=out(1)
    check(c.pit==false,id.." is not the pit button")
    devices.handle(id,{gamepad=0,value=0,released=true});out(1)
end
devices.handle("pad_west",{gamepad=0,pressed=true,value=1})
local c=out(1)
check(c.pit and not c.boost and not c.recover and not c.drift,"the pit button asks for a stop only")
devices.handle("pad_west",{gamepad=0,value=0,released=true});out(1)

-- 4. Two controllers are independent: the second pad's press is slot 2's request, not slot 1's.
devices.handle("pad_west",{gamepad=1,pressed=true,value=1})
local both=devices.read()
check(both[2].pit==true and both[1].pit==false,"a press on controller 2 requests for slot 2 only")
devices.handle("pad_west",{gamepad=1,value=0,released=true});devices.read()

-- 5. A pause clears the input; a button still held when the race resumes is blocked until it is released (no request on resume).
devices.handle("pad_west",{gamepad=0,pressed=true,value=1});out(1)
devices.clear()
devices.handle("pad_west",{gamepad=0,value=1})
check(out(1).pit==false,"a button held through a pause does not fire on resume")
devices.handle("pad_west",{gamepad=0,value=0,released=true});out(1)
devices.handle("pad_west",{gamepad=0,pressed=true,value=1})
check(out(1).pit==true,"after the release the button works again")
devices.handle("pad_west",{gamepad=0,value=0,released=true});out(1)
-- a request that was pressed but not yet read when the pause came is dropped, not carried into the resumed race
devices.handle("pad_west",{gamepad=0,pressed=true,value=1})
devices.clear()
check(out(1).pit==false,"a press that was cleared by a pause is not carried over")
devices.handle("pad_west",{gamepad=0,value=0,released=true});out(1)

-- 6. A controller that disconnects mid-press leaves no pending request, and the neutral reconnect does not ask for a stop.
devices.handle("pad_west",{gamepad=0,pressed=true,value=1})
devices.handle("pad_disconnected",{gamepad=0})
check(devices.missing()==1,"slot 1 is reported missing")
local c2=pad(0);devices.claim(1,c2)
check(out(1).pit==false,"a reconnected controller starts neutral: no request")

-- 7. The machine rule behind the button (game/core/pit/manager.lua): the first press requests, the second before the lane cancels, a third requests again.
do
    local pitlane=require "game.core.track.pitlane"
    local points={}
    for i=1,25 do points[i]={x=(i-1)*10,z=0,speed=19,left=7,right=7} end
    local track={points={},pitlane={path_length=240,entry_node=35,exit_node=2,width=8,points=points,
        markers={{kind="entry",s=0},{kind="speed_start",s=30},{kind="speed_end",s=180},{kind="merge",s=220},{kind="exit",s=236}},
        bays={{s=100,lane={x=100,z=0}},{s=110,lane={x=110,z=0}}}}}
    for i=1,40 do track.points[i]={x=0,z=0,width=10,yaw=0,length=10,speed=24} end
    pitlane.prepare(track)
    local s={track=track,pit=manager.session(track),clock={time=0},seed=7,weather={gameplay={dry=true}},participants={{type="human"}},ai={{}},
        karts={{x=-30,z=0,speed=15}},race={track={laps=5},drivers={{laps=1}}}}
    local k=s.karts[1]
    manager.request(s,1,k);check(k.pit.state=="PIT_REQUESTED","press 1 requests")
    manager.request(s,1,k);check(k.pit.state=="RACING","press 2 before the lane cancels")
    manager.request(s,1,k);check(k.pit.state=="PIT_REQUESTED","press 3 requests again")
    -- every state after the lane has the racer: a press never starts a second stop and never cancels it
    for _,state in ipairs({"PIT_STOPPED","PIT_SERVICING","PIT_RELEASE","PIT_EXIT","PIT_MERGE"}) do
        k.pit.state=state;local pick=k.pit.pick
        manager.request(s,1,k)
        check(k.pit.state==state and k.pit.pick==pick,"a press in "..state.." changes nothing")
    end
    for _,state in ipairs({"PIT_ENTRY","PIT_SPEED_LIMITED","PIT_APPROACH","PIT_WAITING"}) do
        k.pit.state=state;k.pit.pick=nil;k.pit.pick_cache=nil
        manager.request(s,1,k)
        check(k.pit.state==state and k.pit.pick~=nil,"a press in "..state.." chooses the next set (no cancel, no second request)")
    end
end
print("PIT INPUT PASS: "..n.." assertions")
