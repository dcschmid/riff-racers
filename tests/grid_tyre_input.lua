-- The grid's tyre choice reaches the person at the controls (UI sprint 2, package 07). The real input router, the real device layer and the real
-- choice rules, a session in the countdown. Measured on the unchanged build: the countdown cleared every device on each event before the choice could read
-- the steering, so no key, D-pad or stick could change the compound the panel offers.
hash=hash or function(v) return v end
sys=sys or {get_config_string=function(_,default) return default end,get_sys_info=function() return {system_name="Linux"} end,get_engine_info=function() return {is_debug=false} end}
local checks=0
local function check(ok,message) checks=checks+1;assert(ok,message) end
local devices=require "game.core.input.devices"
local router=require "game.app.input_router"
local state=require "game.app.state"
local bridge=require "game.core.session"
local choice=require "game.core.pit.choice"
local kart_input=require "game.core.kart.input"
devices.clock=function() return 100 end

local function session(phase,mode)
    local s={mode=mode or "solo",participants={{type="human",player_slot=1},{type="ai"}},grid_tyres={},tyre_edge={},
        tyre_pick={[1]="wet"},race={phase=phase},weather={profile={ladder="rain"}}}
    s.grid_tyres[1]="wet"
    return s
end
local self={nav=require("game.ui.common.navigation").new()}
local flow={command=function() end,enter=function() end,pause=function() end,resume=function() end,showcase=function() end}
local function dispatch() end
local function send(id,action) return router.handle(self,id,action,flow,dispatch) end
local function fresh(phase,mode)
    devices.reset();devices.solo(devices.devices.keyboard)
    state.current="RACE";self.boot=nil
    bridge.current=session(phase,mode)
    return bridge.current
end
local function pick() return bridge.current.tyre_pick[1] end

-- 1. keyboard: one press, one step, whichever steering key is bound; the key must come back before the next step counts
local s=fresh("countdown")
send("key_right",{pressed=true});send("key_right",{released=true})
check(pick()=="dry" and s.grid_tyres[1]=="dry","a push to the right on the keyboard changes the compound during the countdown")
send("key_left",{pressed=true});send("key_left",{released=true})
check(pick()=="wet","a push to the left changes it back")
send("key_d",{pressed=true});send("key_d",{released=true})
check(pick()=="dry","the second bound key (D) steers the choice too")
-- a held key is one step, not a repeat
s=fresh("countdown")
send("key_right",{pressed=true});send("key_up",{pressed=true});send("key_up",{released=true})
check(pick()=="dry","a held steering key makes exactly one step while other keys are pressed")
send("key_right",{released=true})

-- 2. the pad: the D-pad (menu_left / menu_right) and the left stick (pad_left / pad_right) step the choice
devices.handle("pad_connected",{gamepad=0})
local pad=devices.pads[0]
s=fresh("countdown")
devices.slots={};devices.join(pad);devices.slots[1].ready=true
send("menu_right",{gamepad=0,pressed=true,value=1});send("menu_right",{gamepad=0,released=true,value=0})
check(pick()=="dry","the D-pad steps the choice")
send("pad_right",{gamepad=0,value=1});send("pad_right",{gamepad=0,value=0})
check(pick()=="wet","the left stick pushed to the right steps the choice")
send("pad_right",{gamepad=0,value=.4});send("pad_right",{gamepad=0,value=0})
check(pick()=="wet","a stick pushed only a little (inside the dead zone and below the push threshold) does nothing")

-- 3. what the choice must not do: other keys, other phases, the start itself
s=fresh("countdown")
send("key_w",{pressed=true});send("key_w",{released=true});send("key_space",{pressed=true});send("key_space",{released=true})
check(pick()=="wet","throttle and drift do not touch the choice")
send("start",{pressed=true});send("start",{released=true})
check(pick()=="wet","Confirm during the countdown is swallowed as before and does not touch the choice")
s=fresh("racing")
send("key_right",{pressed=true});send("key_right",{released=true})
check(pick()=="wet","once the race runs the choice is locked (and the router does not read it)")
-- co-op: each device steers the choice of the human on its own slot (the keyboard is P1; the pad claims P2) and never the other one
s=fresh("countdown","coop")
s.participants={{type="human",player_slot=1},{type="human",player_slot=2},{type="ai"}}
s.tyre_pick[2]="wet";s.grid_tyres[2]="wet"
send("key_right",{pressed=true});send("key_right",{released=true})
check(s.tyre_pick[1]=="dry" and s.tyre_pick[2]=="wet","co-op: the keyboard (P1) steers P1's choice and leaves P2's alone")
devices.handle("pad_connected",{gamepad=0})
devices.join(devices.pads[0]);devices.slots[2].ready=true
send("menu_right",{gamepad=0,pressed=true,value=1});send("menu_right",{gamepad=0,released=true,value=0})
check(s.tyre_pick[2]=="dry" and s.tyre_pick[1]=="dry","co-op: the pad (P2) steers P2's choice")

-- 4. everything the kart reads at GO is as before: the countdown still clears every device, held inputs stay blocked
s=fresh("countdown")
send("key_right",{pressed=true})
local read=kart_input.read(devices.devices.keyboard.input,false)
check(read.steer==0,"the device is cleared after the event: nothing the player holds is queued up for GO")
local controls=devices.read()[1]
check(controls.steer==0 and controls.throttle==0 and not controls.drift,"the controls the race step reads in the countdown are idle")
send("key_right",{released=true})

-- 5. the choice reaches the race: the selection is what grid_tyres holds, which is what the first racing step fits
s=fresh("countdown")
send("key_right",{pressed=true});send("key_right",{released=true})
check(s.grid_tyres[1]==s.tyre_pick[1] and s.grid_tyres[1]=="dry","the selection and the compound the kart is fitted with are the same value")
print(string.format("GRID TYRE INPUT PASS: %d assertions",checks))
