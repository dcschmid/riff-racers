-- Local co-op lobby input contract, driven through the real input router with a recording flow: one device per racer,
-- Confirm joins/readies/continues, Back unreadies then leaves, lost controllers are claimed or released, and an
-- unjoined controller cannot drive Co-op Select. Pure Lua.
local devices=require "game.core.input.devices"
local router=require "game.app.input_router"
local coop=require "game.app.coop_flow"
local state=require "game.app.state"
local commands=require "game.ui.common.commands"
local select_model=require "game.ui.track_select.model"
local navigation=require "game.ui.common.navigation"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local clock=100
devices.clock=function() return clock end
local self,calls,dispatched={nav=navigation.new()},{},0
local flow={enter=function(_,name) calls[#calls+1]="enter:"..name end,command=function(_,c) calls[#calls+1]="command:"..c end,
    showcase=function(_,name) calls[#calls+1]="showcase:"..name end,pause=function() end,resume=function() end}
local function dispatch() dispatched=dispatched+1 end
local function send(id,gamepad,pressed) return router.handle(self,id,{gamepad=gamepad,pressed=pressed~=false},flow,dispatch) end
local function plug(index) router.handle(self,"pad_connected",{gamepad=index},flow,dispatch) end
local function unplug(index) router.handle(self,"pad_disconnected",{gamepad=index},flow,dispatch) end
local function release(name,gamepad) router.handle(self,name,{gamepad=gamepad,released=true},flow,dispatch) end
local function press(name,gamepad) clock=clock+.3;send(name,gamepad);release(name,gamepad) end
local function reset(current)
    devices.reset();devices.lobby();self.nav=navigation.new();calls={};dispatched=0;state.current=current or "COOP_LOBBY";state.lobby_notice=nil
end
local function last() return calls[#calls] end

-- Keyboard only: it joins slot 1, can ready and unready, and never satisfies slot 2.
reset()
press("start");check(devices.slots[1] and devices.slots[1].device=="keyboard" and not devices.slots[1].ready,"keyboard joins P1")
press("start");check(devices.slots[1].ready,"second Confirm readies")
press("start");check(not devices.slots[1].ready and not devices.ready() and not devices.slots[2],"one racer cannot complete the band")
check(#calls==0,"nothing continued")

-- Keyboard plus controller: independent ready, Continue only once everyone is ready, and only past the guard.
reset();plug(0)
press("start");press("pad_confirm",0)
check(devices.slots[1].device=="keyboard" and devices.slots[2].device:find("gamepad:0"),"keyboard P1, controller P2")
press("pad_confirm",0);check(devices.slots[2].ready and not devices.slots[1].ready,"the P2 controller readies only P2")
press("start");check(devices.ready() and #calls==0,"band ready waits for another Confirm")
clock=devices.ready_at+.05;send("pad_confirm",0);check(#calls==0,"a quick double-tap is held");release("pad_confirm",0)
clock=devices.ready_at+.3;send("pad_confirm",0);check(last()=="enter:COOP_SELECT","Confirm continues once ready")

-- Back: ready -> not ready -> left; with no slot it exits the lobby.
reset();plug(0)
press("start");press("start");press("back");check(devices.slots[1] and not devices.slots[1].ready,"Back unreadies")
press("back");check(devices.slots[1]==nil,"Back leaves the slot")
press("pad_back",0);check(last()=="command:main_menu","an unjoined device exits the lobby")

-- Controller first: the keyboard is refused with a reason, not silently.
reset();plug(0);plug(1);plug(2)
press("pad_confirm",0);press("start")
check(devices.slots[1].device:find("gamepad:0") and not devices.slots[2] and state.lobby_notice.reason=="keyboard_taken","keyboard refused behind a controller")
press("pad_confirm",1);press("pad_confirm",2)
check(state.lobby_notice.reason=="full" and devices.slots[2].device:find("gamepad:1"),"third device refused, second controller is P2")

-- Hot-plug in the lobby: lost slot, other racer unaffected, reclaim readies, an unassigned Back releases.
reset();plug(0);plug(1)
press("pad_confirm",0);press("pad_confirm",1);press("pad_confirm",0);press("pad_confirm",1)
check(devices.ready(),"two controllers ready")
unplug(1);check(devices.missing()==2 and not devices.ready() and devices.slots[1].ready,"P2 lost, P1 untouched")
press("pad_confirm",0);check(not devices.slots[1].ready and not devices.slots[2].ready,"P1 Confirm only toggles P1 while P2 is lost")
plug(1);check(devices.missing()==2,"a reconnected controller does not silently take the slot")
press("pad_confirm",1);check(devices.missing()==nil and devices.slots[2].ready,"Confirm on the new controller claims P2")
unplug(1);plug(2)
press("pad_back",2);check(devices.slots[2]==nil and last()~="command:main_menu","an unassigned Back releases the lost slot instead of exiting")
press("pad_back",2);check(last()=="command:main_menu","with nothing lost it exits")

-- Co-op Select is shared by joined devices; an unjoined controller cannot drive it but may reclaim a lost slot.
reset("COOP_SELECT");plug(0);plug(1)
devices.join(devices.devices.keyboard);devices.join(devices.pads[0])
send("pad_confirm",1);check(dispatched==0,"unjoined controller cannot navigate Co-op Select")
send("pad_confirm",0);check(dispatched==1,"joined controller can")
devices.lobby();devices.join(devices.pads[0]);send("start");check(dispatched==2,"an unjoined keyboard or mouse still can")
unplug(0);local before=dispatched;send("pad_confirm",1)
check(devices.missing()==nil and dispatched==before,"an unjoined controller reclaims a lost slot from Co-op Select")

-- Slot lifecycle: Back to Lobby keeps the band; entering from the main menu starts fresh.
reset("COOP_SELECT");plug(0);devices.join(devices.devices.keyboard);devices.toggle_ready(1)
state.mode="coop";coop.command(self,"coop_back",flow);check(last()=="showcase:COOP_LOBBY" and devices.slots[1].ready,"Back to Lobby keeps the joined racers")
state.current="MAIN_MENU";coop.command(self,"coop_lobby",flow);check(devices.slots[1]==nil,"the main menu entry resets the lobby")
state.current="TRACK_SELECT";devices.join(devices.devices.keyboard);coop.command(self,"coop_select",flow)
check(last()=="showcase:COOP_SELECT" and state.mode=="coop" and devices.slots[1]~=nil,"co-op track select Back keeps the band")

-- Back sounds and Track Select's co-op Back target.
check(commands.sound("coop_back")=="back" and commands.sound("coop_select")=="back" and commands.sound("coop_lobby")=="confirm","back sounds")
check(select_model.back_command({mode="coop"})=="coop_select" and select_model.back_command({mode="solo"})=="main_menu" and select_model.back_command({})=="main_menu","Back target by mode")

-- Duplicate pressed/repeat events and confirm aliases cannot turn one hold into Join + Ready.
reset();plug(0);send("start");send("start")
check(devices.slots[1] and not devices.slots[1].ready,"duplicate keyboard press joins once")
release("pad_confirm",0);send("start")
check(not devices.slots[1].ready,"another device cannot release keyboard Confirm")
release("start");send("start");check(devices.slots[1].ready,"release makes the next keyboard press immediate")
send("pad_confirm",0);send("pad_start",0);send("pad_confirm",0)
check(not devices.slots[2].ready,"controller aliases share one release gate")
release("pad_confirm",0);send("pad_confirm",0);check(not devices.slots[2].ready,"all held confirm aliases must release")
release("pad_confirm",0);release("pad_start",0);send("pad_confirm",0)
check(devices.slots[2].ready,"controller second physical press readies")
send("pad_back",0);send("pad_back",0)
check(devices.slots[2] and not devices.slots[2].ready,"one held Back only unreadies")
unplug(0);plug(0);send("pad_confirm",0)
check(devices.slots[2].ready and not devices.missing(),"disconnect clears the old device release gates")
reset("MAIN_MENU");send("start");state.current="COOP_LOBBY";send("start")
check(not devices.slots[1],"opening press cannot also join the lobby")
release("start");send("start");check(devices.slots[1] and not devices.slots[1].ready,"new press joins reopened lobby")
-- Reconnect exit is a modal request, never a direct Back-to-main command. Confirm aliases remain gated.
local bridge=require "game.core.session"
local prior_session,prior_pause=bridge.current,state.pause_ui
bridge.current={race={paused=true}}
reset("RECONNECT");state.reconnect_exit_confirm=nil;plug(0)
devices.join(devices.devices.keyboard);devices.join(devices.pads[0])
local p1=devices.slots[1].device
local lost=devices.slots[2].device
unplug(0)
send("back")
check(state.reconnect_exit_confirm==true and last()~="command:main_menu" and bridge.current.race.paused,"Reconnect Back asks while the session stays paused")
local dispatched_before=dispatched
send("back")
check(dispatched==dispatched_before,"held Back cannot immediately cancel or confirm the new modal")
release("back");send("start")
check(dispatched==dispatched_before+1 and devices.missing()==2 and devices.slots[1].device==p1,"modal Confirm is dispatched to its safe default, not used to claim a slot")
state.reconnect_exit_confirm=nil;release("start")
self.reconnect_return="RACE";self.reconnect_was_paused=false;self.reconnect_owner=lost
plug(1);send("pad_confirm",1)
check(devices.missing()==nil and devices.slots[1].device==p1 and self.reconnect_owner==devices.slots[2].device,"claiming the lost device preserves the other racer and replaces the pause owner")
local enter_count=#calls
send("pad_start",1)
check(#calls==enter_count,"another held confirm alias cannot also resume the race")
bridge.current=prior_session;state.pause_ui=prior_pause;state.reconnect_exit_confirm=nil
devices.clock=function() return socket and socket.gettime and socket.gettime() or os.clock() end
-- Footer warning about an unmapped controller (UI sprint 2, A-04): connecting alone is silent, a deliberate button press raises it,
-- axis jitter and releases do not, and using a mapped device (or the keyboard) clears it again.
reset("MAIN_MENU");state.controller_error=nil
router.handle(self,"pad_connected",{gamepad=3,gamepad_unknown=true,gamepad_name="Keyboard Module System Control"},flow,dispatch)
check(state.controller_error==nil,"connecting an unmapped HID raises no warning")
router.handle(self,"pad_up",{gamepad=3,gamepad_unknown=true,pressed=false,value=.9},flow,dispatch)
router.handle(self,"pad_confirm",{gamepad=3,gamepad_unknown=true,released=true},flow,dispatch)
check(state.controller_error==nil,"axis jitter and releases of an unmapped HID raise no warning")
router.handle(self,"pad_confirm",{gamepad=3,gamepad_unknown=true,pressed=true},flow,dispatch)
check(state.controller_error and state.controller_error:find("Keyboard Module System Control",1,true),"a deliberate press of the unmapped HID raises the warning")
local before=state.revision
router.handle(self,"menu_down",{pressed=true},flow,dispatch)
check(state.controller_error==nil and state.revision>before,"using the keyboard clears the warning and rebuilds the view once")
local after=state.revision
router.handle(self,"menu_down",{pressed=true},flow,dispatch)
check(state.revision==after,"a clean state does not rebuild on every keyboard press")
state.controller_error=nil
print("LOBBY ROUTER PASS: "..count.." lobby input assertions")
