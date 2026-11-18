-- Controller-first focus and input rules (UI sprint 2, package 02), pure Lua:
--   1. the focus model (common/focus.lua): initial focus, neighbours, disabled/hidden items, modal focus restore, input guard;
--   2. the navigation repeat (common/navigation.lua): one repeating direction, rollover, diagonal stick, device changes;
--   3. menu hint words derived from the navigation roles (common/hints.lua) against game/main/controls.input_binding.
-- Native behaviour (restored main-menu row, the pause dialog, rapid double presses) is checked by ./tools/defold focus-gamepad-smoke.
hash=hash or function(v) return v end
local focus=require "game.ui.common.focus"
local navigation=require "game.ui.common.navigation"
local hints=require "game.ui.common.hints"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function read(path) local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s end
local function items(spec)
    local out={}
    for i,s in ipairs(spec) do
        local item={id=s:gsub("[%-%~%.]",""):gsub("^%s+","")}
        if s:find("%-") then item.disabled=true end            -- "-x": disabled (inert, skipped)
        if s:find("%~") then item.disabled=true;item.explain=true end   -- "~x": disabled but focusable to explain itself
        if s:find("%.") then item.hidden=true end              -- ".x": hidden
        out[i]=item
    end
    return out
end

-- 1. Which items can take focus.
check(focus.focusable({id="a"}),"a plain item is focusable")
check(not focus.focusable({id="a",disabled=true}),"a disabled item is skipped by default")
check(focus.focusable({id="a",disabled=true,explain=true}),"a disabled item that explains itself stays focusable")
check(not focus.focusable({id="a",hidden=true}) and not focus.focusable({id="a",hidden=true,explain=true}),"a hidden item is never focusable")
check(not focus.focusable({id="a",disabled=true,hidden=true,explain=true}) and not focus.focusable(nil),"hidden wins over explain; nil is not an item")

-- 2. Initial focus: the wanted item when it can take focus, else the first one that can.
local list=items{"play","-career",".coop","settings","quit"}
check(focus.resolve(list)==1,"no wish: first focusable")
check(focus.resolve(list,"settings")==4 and focus.resolve(list,4)==4,"wish by id and by index")
check(focus.resolve(list,"career")==1,"a disabled wish falls back to the first focusable item")
check(focus.resolve(list,"coop")==1 and focus.resolve(list,"gone")==1 and focus.resolve(list,99)==1,"hidden, unknown and out-of-range wishes fall back")
check(focus.resolve(items{"-a","-b"})==nil and focus.resolve({})==nil,"nothing focusable: no focus, never an invalid index")
check(focus.resolve(items{"-a","b"})==2,"a disabled first item does not take the default focus")
check(focus.resolve(items{"~a","b"})==1,"an explaining disabled first item may take the default focus")

-- 3. Neighbours: up/down wrap and skip what cannot take focus.
check(focus.step(list,1,1)==4 and focus.step(list,4,1)==5 and focus.step(list,5,1)==1,"down skips disabled and hidden and wraps")
check(focus.step(list,1,-1)==5 and focus.step(list,5,-1)==4 and focus.step(list,4,-1)==1,"up skips disabled and hidden and wraps")
check(focus.step(items{"only"},1,1)==1 and focus.step(items{"only"},1,-1)==1,"a single item keeps the focus")
check(focus.step(items{"a","-b"},1,1)==1,"the only focusable item keeps the focus")
check(focus.step(items{"-a","-b"},1,1)==nil,"nothing focusable: no move")
check(focus.step(list,2,1)==4 and focus.step(list,3,-1)==1,"a focus that sits on a skipped item moves to its neighbour")
local explained=items{"a","~b","c"}
check(focus.step(explained,1,1)==2 and focus.step(explained,2,1)==3,"an explaining disabled item is reachable")
-- Row (left/right inside buttons [first,last], no wrap).
local row=items{"a","b","-c","d","e"}
check(focus.row(row,2,1,2,5)==4 and focus.row(row,4,-1,2,5)==2,"a row skips a disabled button")
check(focus.row(row,5,1,2,5)==5 and focus.row(row,2,-1,2,5)==2,"a row does not wrap, it stops at its edge")
check(focus.row(row,1,1,2,5)==nil,"outside the row the key does not belong to it")

-- 4. Modal stack: the opener is remembered by id, so a rebuilt or changed list still restores sensibly.
local ctx=focus.new()
check(focus.depth(ctx)==0 and focus.close(ctx)==nil,"closing without a modal is a no-op")
focus.open(ctx,"retry");check(focus.depth(ctx)==1,"opening a modal pushes the opener")
check(focus.close(ctx)=="retry" and focus.depth(ctx)==0,"closing returns the opener id")
focus.open(ctx,"retry");focus.open(ctx,"inner");check(focus.close(ctx)=="inner" and focus.close(ctx)=="retry","modals nest")
local menu=items{"resume","settings","retry","track","help","menu"}
check(focus.resolve(menu,"retry")==3,"the restored opener is focused again")
menu[3].disabled=true
check(focus.resolve(menu,"retry")==1,"an opener that became disabled falls back to the first focusable item")
check(focus.nearest(menu,3)==4,"nearest prefers the following focusable item")
check(focus.nearest(items{"a","b","-c"},3)==2,"nearest falls back to the previous one at the end")
check(focus.nearest(items{"-a","-b"},1)==nil,"nearest has nothing when nothing is focusable")
-- The dialog's default is its first button (NO): a stray Confirm can never take the destructive answer.
local dialog=items{"confirm_no","confirm_yes"}
check(focus.resolve(dialog,"confirm_no")==1 and focus.resolve(dialog)==1,"a dialog opens on its safe first button")

-- 5. Double tap: two Confirms closer than DOUBLE_TAP are one intention; the starting screens drop the second one while they are young.
check(not focus.double_tap(nil,5) and not focus.double_tap(5,nil),"no previous Confirm: no double tap")
check(focus.double_tap(5,5.1) and focus.double_tap(5,5+focus.DOUBLE_TAP-.001) and not focus.double_tap(5,5+focus.DOUBLE_TAP),"the double tap window ends at DOUBLE_TAP")
check(not focus.double_tap(5,4),"a clock that went backwards is not a double tap")
check(focus.DOUBLE_TAP>=.3 and focus.DOUBLE_TAP<=.5,"the window covers the 300 ms taps measured on the title, and no deliberate second Confirm")
check(focus.carried(true,10,10.2) and focus.carried(true,0,focus.CARRY_AGE-.001) and not focus.carried(true,0,focus.CARRY_AGE),"a double tap is carried over only while the screen is young")
check(not focus.carried(false,10,10.1) and not focus.carried(nil,10,10.1),"no double tap: nothing is carried over, however young the screen")
check(not focus.carried(true,nil,10) and not focus.carried(true,10,nil) and not focus.carried(true,10,9),"missing or inconsistent times are never carried over")
-- A mashed Confirm (the race finish, package 12): the double-tap verdict plus a young screen, or the window that follows the last swallowed press.
check(focus.mashed(true,true,nil,10) and focus.mashed(true,false,10,10.1),"a double tap on a young screen, or right after the last swallowed press, is a mash")
check(not focus.mashed(true,false,nil,10) and not focus.mashed(true,false,10,10+focus.DOUBLE_TAP),"a double tap with no swallowed press before it, or after the window, is deliberate")
check(not focus.mashed(false,true,10,10.1) and not focus.mashed(nil,true,10,10.1),"a single press is never a mash, however young the screen")
do
    -- Five taps 0.12 s apart: each is within the window of the one before, so the whole burst is swallowed; the first press after a pause is not.
    local last,swallowed=0,0
    for i=1,5 do local at=i*.12;if focus.mashed(true,false,last,at) then swallowed=swallowed+1;last=at end end
    check(swallowed==5,"a steady mash is swallowed whole")
    check(not focus.mashed(true,false,last,last+focus.DOUBLE_TAP+.01),"a press after a pause in the rhythm is not swallowed")
end
check(focus.CARRY_AGE>=focus.DOUBLE_TAP and focus.CARRY_AGE<=1,"the young-screen window is at least as long as the tap window and still short")

-- 6. Navigation repeat.
local function run(steps)
    local nav=navigation.new();local out={}
    for _,s in ipairs(steps) do
        local r
        if s.ev then r=navigation.event(nav,s.ev[1],s.ev[2]) elseif s.dt then r=navigation.update(nav,s.dt) end
        if r then out[#out+1]=r end
    end
    return table.concat(out," "),nav
end
local function ticks(n,dt) local t={} for i=1,n do t[i]={dt=dt or .05} end return t end
local function join(...) local out={} for _,t in ipairs({...}) do for _,s in ipairs(t) do out[#out+1]=s end end return out end
local function down(id,pad) return {ev={id,{gamepad=pad,pressed=true,value=1}}} end
local function up(id,pad) return {ev={id,{gamepad=pad,released=true,value=0}}} end
-- 6a. One held direction repeats after 0.32 s, then every 0.1 s.
local result=run(join({down("menu_down",0)},ticks(20)))
check(result:match("^down")~=nil and select(2,result:gsub("down","down"))>=8,"a held direction repeats")
local first=run(join({down("menu_down",0)},ticks(5)))
check(first=="down","no repeat inside the initial 0.32 s")
-- 6b. Keyboard rollover: pressing the opposite key while the first is held repeats ONE direction (the newest), never both in turn.
result=run(join({down("throttle")},{down("brake")},ticks(20)))
check(result:match("^up down[ down]*$")~=nil,"rollover: both presses act once, then only the newest repeats ("..result..")")
check(select(2,result:gsub("up","up"))==1,"rollover: the older direction stops repeating")
-- 6c. A diagonal stick (both axes past the threshold) repeats the newest axis only.
result=run(join({down("pad_up",0)},{down("pad_right",0)},ticks(20)))
local rights,ups=select(2,result:gsub("right","right")),select(2,result:gsub("up","up"))
check(ups==1 and rights>=2,"diagonal stick: the older axis acts once, the newer repeats ("..result..")")
-- 6d. Releasing the newest direction hands the repeat back to the one still held, after a fresh initial delay.
result=run(join({down("throttle")},{down("brake")},ticks(10),{up("brake")},ticks(3)))
check(result==run(join({down("throttle")},{down("brake")},ticks(10))),"released newest: no immediate burst from the older direction ("..result..")")
result=run(join({down("throttle")},{down("brake")},{up("brake")},ticks(10)))
check(select(2,result:gsub("up","up"))>=2,"released newest: the older held direction resumes repeating")
-- 6e. Release then press the other direction (D-pad direction change) acts at once and repeats the new one only.
result=run(join({down("menu_up",0)},ticks(8),{up("menu_up",0)},{down("menu_down",0)},ticks(10)))
check(result:match("down")~=nil and not result:match("down up") and result:match("up")~=nil,"direction change: new direction acts immediately")
local after=result:match("^.-down(.*)$")
check(not after:find("up"),"direction change: the released direction does not come back")
-- 6f. A device that disconnects stops repeating; another device's release does not cancel it.
result=run(join({down("menu_down",4)},{{ev={"pad_disconnected",{gamepad=4}}}},ticks(20)))
check(result=="down","disconnect stops the repeat")
result=run(join({down("menu_down",4)},{up("menu_down",7)},ticks(10)))
check(select(2,result:gsub("down","down"))>=2,"another device's release does not cancel the repeat")
-- 6g. Switching device: a press on the other device takes over, the old device stays silent.
result=run(join({down("throttle")},{down("menu_up",2)},ticks(20)))
check(not result:find("down down") and result:find("up"),"device switch: the newest device repeats, the old one is silent")
-- 6h. A clear (screen change) blocks a held direction until it is released and pressed again.
local nav=navigation.new()
check(navigation.event(nav,"menu_down",{gamepad=0,pressed=true,value=1})=="down","held direction acts")
navigation.clear(nav);check(navigation.update(nav,1)==nil,"clear stops the repeat")
check(navigation.event(nav,"menu_down",{gamepad=0,value=1})==nil,"clear: the still-held direction stays blocked")
navigation.event(nav,"menu_down",{gamepad=0,released=true,value=0})
check(navigation.event(nav,"menu_down",{gamepad=0,pressed=true,value=1})=="down","clear: released and pressed again acts")
-- 6i. Confirm aliases: A and Enter held together confirm once; a new press only after both are released.
nav=navigation.new()
check(navigation.press(nav,"pad_confirm",{gamepad=0,pressed=true},"confirm")==true,"first confirm is fresh")
check(navigation.press(nav,"pad_start",{gamepad=0,pressed=true},"confirm")==false,"an alias held with it is not a second confirm")
navigation.press(nav,"pad_confirm",{gamepad=0,released=true},"confirm")
check(navigation.press(nav,"pad_start",{gamepad=0,pressed=true},"confirm")==false,"still held: not fresh")
navigation.press(nav,"pad_start",{gamepad=0,released=true},"confirm")
check(navigation.press(nav,"pad_confirm",{gamepad=0,pressed=true},"confirm")==true,"fresh again after every alias was released")
check(navigation.press(nav,"start",{pressed=true},"confirm")==true,"the keyboard has its own release gate")
-- 6j. The analog threshold: jitter below 0.55 never moves.
nav=navigation.new()
check(navigation.event(nav,"pad_down",{gamepad=0,value=.5})==nil and navigation.event(nav,"pad_down",{gamepad=0,value=.54})==nil,"below the threshold nothing happens")
check(navigation.event(nav,"pad_down",{gamepad=0,value=.56})=="down","above the threshold it moves")
check(navigation.event(nav,"pad_down",{gamepad=0,value=.4})==nil and navigation.event(nav,"pad_down",{gamepad=0,value=.56})=="down","the stick re-arms once it fell below the threshold")

-- 7. Hints come from the navigation roles and name only inputs that exist.
local bound={keyboard={},gamepad={}}
for kind,input,action in read("game/main/controls.input_binding"):gmatch('(%a+)_trigger%s*{%s*input:%s*(%S+)%s+action:%s*"([^"]+)"') do
    local list=bound[kind=="key" and "keyboard" or "gamepad"];list[input]=list[input] or {};list[input][action]=true
end
for role,spec in pairs(hints.ROLES) do
    for device,inputs in pairs(spec.bind) do
        for input,action in pairs(inputs) do
            check(bound[device][input] and bound[device][input][action],string.format("hint role %s: %s -> %s is bound in controls.input_binding",role,input,action))
            if spec.nav=="direction" then check(navigation.direction(action)~=nil,string.format("hint role %s: %s is a direction in navigation.lua",role,action))
            elseif spec.nav then check(navigation.role(action)==spec.nav,string.format("hint role %s: %s is a %s action in navigation.lua",role,action,spec.nav)) end
        end
    end
    check(#spec.words.keyboard>0 or #spec.words.gamepad>0,"hint role "..role.." has words")
end
-- Every face-button word is the label of the position the binding really has (south = pad_confirm, east = pad_back).
check(hints.ROLES.confirm.bind.gamepad.GAMEPAD_RPAD_DOWN=="pad_confirm" and hints.FACE.south=="A","confirm is the bottom face button")
check(hints.ROLES.back.bind.gamepad.GAMEPAD_RPAD_RIGHT=="pad_back" and hints.FACE.east=="B","back is the right face button")
check(hints.ROLES.confirm.words.gamepad==hints.FACE.south and hints.ROLES.back.words.gamepad==hints.FACE.east,"the words use the face table")
-- The derived lists equal what the pilots showed before (so nothing changes visibly) and are well formed.
local function same(a,b)
    if type(a)~="table" or type(b)~="table" then return a==b end
    for k,v in pairs(a) do if not same(v,b[k]) then return false end end
    for k in pairs(b) do if a[k]==nil then return false end end
    return true
end
check(same(hints.words({{"move","MOVE"},{"confirm","CONFIRM"},{"back","BACK"}}),
    {keyboard={{"ARROWS / WASD","MOVE"},{"ENTER","CONFIRM"},{"ESC","BACK"}},
     gamepad={{"D-PAD / STICK","MOVE"},{"A","CONFIRM"},{"B","BACK"}},
     both={{"ARROWS / WASD / D-PAD","MOVE"},{"ENTER / A","CONFIRM"},{"ESC / B","BACK"}}}),"default menu hints are value-identical to the old literals")
check(same(hints.words({{"move","MOVE"},{"confirm","SELECT"},{"resume","RESUME"}}),
    {keyboard={{"ARROWS / WASD","MOVE"},{"ENTER","SELECT"},{"ESC","RESUME"}},
     gamepad={{"D-PAD / STICK","MOVE"},{"A","SELECT"},{"B / START","RESUME"}},
     both={{"ARROWS / WASD / D-PAD","MOVE"},{"ENTER / A","SELECT"},{"ESC / B / START","RESUME"}}}),"pause hints are value-identical to the old literals")
check(same(hints.words({{"move","MOVE"},{"confirm","CONFIRM"},{"back","CANCEL"}}),
    {keyboard={{"ARROWS / WASD","MOVE"},{"ENTER","CONFIRM"},{"ESC","CANCEL"}},
     gamepad={{"D-PAD / STICK","MOVE"},{"A","CONFIRM"},{"B","CANCEL"}},
     both={{"ARROWS / WASD / D-PAD","MOVE"},{"ENTER / A","CONFIRM"},{"ESC / B","CANCEL"}}}),"dialog hints are value-identical to the old literals")
check(not pcall(hints.words,{{"fly","FLY"}}),"an unknown role is an error, not a made-up hint")
-- The opening's skip hint (ui/race/intro.lua): its words are the confirm role's, and the plate stays inside the HUD safe area at every window shape.
local intro_ui=require "game.ui.race.intro"
check(same(intro_ui.words("keyboard"),{"ENTER","SKIP INTRO"}) and same(intro_ui.words("gamepad"),{"A","SKIP INTRO"}) and same(intro_ui.words("both"),{"ENTER / A","SKIP INTRO"}),
    "the skip hint names the confirm input of the device in use")
check(same(intro_ui.words("bogus"),intro_ui.words("keyboard")),"an unknown device kind falls back to the keyboard")
local frame=require "game.ui.common.frame"
for _,size in ipairs({{1280,720},{1280,800},{1920,1080},{2560,1600},{1024,768}}) do
    local f=frame.compute(size[1],size[2])
    local l=intro_ui.layout(f,70,110)
    check(l.x+l.w<=f.x1-frame.MARGIN.hud.r+1e-6 and l.x>f.x0,"skip hint inside the safe area horizontally at "..size[1].."x"..size[2])
    check(l.cy-intro_ui.PLATE.h/2>=f.y0+frame.MIN_MARGIN,"skip hint above the minimum bottom margin at "..size[1].."x"..size[2])
end

-- Enter does confirm and Esc does go back where the hints say so (the router's alias sets).
check(navigation.role("start")=="confirm" and navigation.role("pad_confirm")=="confirm" and navigation.role("pad_start")=="confirm","confirm actions")
check(navigation.role("back")=="back" and navigation.role("pad_back")=="back","back actions")
check(navigation.role("pad_left")==nil and navigation.role("menu_up")==nil and navigation.role("bogus")==nil,"directions and unknown actions have no button role")

-- 8. The real input router: it records the last two Confirms and sends the verdict "double tap" with the Confirm (nav message field `double`).
local devices=require "game.core.input.devices"
local router=require "game.app.input_router"
local state=require "game.app.state"
local clock=100
devices.clock=function() return clock end
devices.reset()
local rself={nav=navigation.new()}
local seen={}
local flow={command=function() end,enter=function() end,pause=function() end,resume=function() end,showcase=function() end}
local function dispatch(_,name) if name then seen[#seen+1]={name=name,double=state.confirm_double} end end   -- a release dispatches nothing
local function handle(id,at,action) clock=at;return router.handle(rself,id,action,flow,dispatch) end
local function tap(id,at) handle(id,at,{pressed=true});handle(id,at+.02,{released=true}) end
state.current,state.confirm_prev,state.confirm_at,state.confirm_double="MAIN_MENU",nil,nil,false
tap("start",100)
check(#seen==1 and seen[1].name=="confirm" and seen[1].double==false and state.confirm_at==100 and state.confirm_prev==nil,"the first Confirm is recorded and no double tap")
tap("start",100.1)
check(seen[2].double==true and state.confirm_prev==100 and state.confirm_at==100.1,"a second Confirm 100 ms later is a double tap")
tap("start",100.8)
check(seen[3].double==false,"a Confirm after the window is not")
tap("pad_start",100.9)
check(seen[4].double==true,"Start counts as a Confirm like Enter")
-- A pad's A counts the same (the record is per press, not per device).
devices.handle("pad_connected",{gamepad=0})
clock=300;router.handle(rself,"pad_confirm",{gamepad=0,pressed=true},flow,dispatch);router.handle(rself,"pad_confirm",{gamepad=0,released=true},flow,dispatch)
clock=300.15;router.handle(rself,"pad_confirm",{gamepad=0,pressed=true},flow,dispatch)
check(seen[#seen].name=="confirm" and seen[#seen].double==true,"a pad double tap is recognised")
-- Every event resets the verdict: Space is no recorded Confirm and is never judged by an older tap.
state.confirm_prev,state.confirm_at=nil,nil
tap("start",400);tap("start",400.2)
check(seen[#seen].double==true,"the double tap is set")
tap("drift",400.25)
check(seen[#seen].name=="confirm" and seen[#seen].double==false,"Space is judged on its own, not by the older Enter taps")
handle("click",400.3,{pressed=true,x=10,y=10})
check(seen[#seen].name=="confirm" and seen[#seen].double==true,"a mouse click is a recorded Confirm: a click right after Enter is a double tap")
handle("click",400.32,{released=true,x=10,y=10})
check(state.confirm_double==false,"a click release is no Confirm and resets the verdict")
handle("click",405,{pressed=true,x=10,y=10})
check(seen[#seen].double==false,"a click long after the last Confirm is not a double tap")
handle("click",405.1,{pressed=true,x=10,y=10})
check(seen[#seen].double==true,"two clicks 100 ms apart are a double click (the second half of a double click on YES must not reach the menu behind)")
-- The intro skip: the Confirm that started the race is often tapped twice and must not skip the intro; a later Confirm and Back still do.
state.current="RACE_INTRO";state.confirm_prev,state.confirm_at=nil,nil;local commands={}
flow.command=function(_,c) commands[#commands+1]=c end
tap("start",500)
check(#commands==1 and commands[1]=="skip_reveal","the first Confirm skips the intro")
tap("start",500.1)
check(#commands==1,"a second Confirm 100 ms later is a double tap and does not skip it again")
tap("start",500.8)
check(#commands==2,"a Confirm after the window skips (it is a deliberate one)")
tap("back",500.9)
check(#commands==3,"Back is never judged by the window")
-- Right after the Pause dialog's YES: the tap that sent RETRY is the first Confirm, the second must not skip the intro of the new race.
state.confirm_prev,state.confirm_at=nil,nil;commands={}
state.current="PAUSE";tap("start",600)      -- start resumes through the pause screen; only the record matters here
state.current="RACE_INTRO";tap("start",600.12)
check(#commands==0,"the second tap of a double tap that left the Pause dialog does not skip the new intro")

-- 9. Pause keys around the opening and the countdown (UI sprint 2, package 11). A click skips the opening like Enter / A; every skip is recorded and the
-- Esc / B / Start presses that follow it inside the double-tap window are the rest of a mashed skip, not Pause; the controller's Start pauses the countdown.
local bridge=require "game.core.session"
local paused,old_current=0,bridge.current
flow.pause=function() paused=paused+1 end
state.current,state.confirm_prev,state.confirm_at,state.skip_at="RACE_INTRO",nil,nil,nil;commands={}
handle("click",1000,{pressed=true,x=10,y=10});handle("click",1000.02,{released=true,x=10,y=10})
check(#commands==1 and commands[1]=="skip_reveal" and state.skip_at==1000,"a click skips the opening and the skip is recorded")
handle("click",1000.1,{pressed=true,x=10,y=10})
check(#commands==1,"the second click of a double click does not skip again")
handle("click",1002,{pressed=true,x=10,y=10})
check(#commands==2,"a later click is a deliberate one")
for _,device in ipairs({"pad","keyboard"}) do
    devices.reset()
    local pad_side=device=="pad"
    local id_confirm=pad_side and "pad_confirm" or "start"
    local id_skip=pad_side and "pad_back" or "back"           -- what skips the opening besides Confirm
    local id_pause=pad_side and "pad_start" or "back"         -- what pauses the countdown: Start on a pad (A / Enter are swallowed), Esc on the keyboard
    local rid
    if pad_side then
        devices.handle("pad_connected",{gamepad=0});devices.solo(devices.pads[0])
        rid=function(id,at) clock=at;router.handle(rself,id,{gamepad=0,pressed=true},flow,dispatch);clock=at+.02;router.handle(rself,id,{gamepad=0,released=true},flow,dispatch) end
    else
        devices.solo(devices.devices.keyboard);rid=tap
    end
    bridge.current={race={phase="countdown"}};state.current,state.skip_at,paused="RACE",nil,0
    local base=2000
    rid(id_confirm,base)
    check(paused==0,"Confirm in the countdown is swallowed: no pause, nothing queued ("..device..")")
    rid(id_pause,base+1)
    check(paused==1,(pad_side and "the controller's Start" or "Esc").." pauses the countdown")
    -- a mashed skip: the press that skipped the opening, then more of the pause key
    paused,state.current=0,"RACE_INTRO";rid(id_skip,base+10)
    check(state.skip_at==base+10,"the skip is recorded ("..device..")")
    state.current="RACE"
    rid(id_pause,base+10.2);rid(id_pause,base+10.45)
    check(paused==0 and state.skip_at==base+10.45,"presses right after the skip, each inside the window of the one before, never open Pause ("..device..")")
    rid(id_pause,base+11.3)
    check(paused==1,"a press after a pause in the rhythm is deliberate and opens Pause ("..device..")")
    -- no recent skip (opening off, an old race): Pause opens at once
    state.skip_at=nil;paused=0;rid(id_pause,base+20)
    check(paused==1,"without a recent skip Pause opens at once ("..device..")")
    -- from GO on nothing changes: the pause key opens Pause, a recent skip does not matter any more
    bridge.current={race={phase="racing"}};state.skip_at=nil;paused=0;rid(id_pause,base+30)
    check(paused==1,"Pause opens in the race ("..device..")")
    -- the grid's wait: Start still means START RACE, it does not pause
    bridge.current={race={phase="ready",hold=5}};paused,commands=0,{}
    if pad_side then rid(id_pause,base+40);check(paused==0 and commands[#commands]=="grid_start","Start on the waiting grid starts the race, it does not pause") end
end
bridge.current=old_current

-- The co-op lobby: the second half of a double tap on CO-OP in the main menu joins nobody; a Confirm later in the lobby's life joins.
devices.reset();devices.lobby();rself.nav=navigation.new()
state.current="MAIN_MENU";state.confirm_prev,state.confirm_at=nil,nil
tap("start",699.9)               -- the tap that opened the lobby (handled on the main menu)
state.current="COOP_LOBBY";state.entered_at=700
tap("start",700.2)               -- the second tap, 0.3 s later, 0.2 s after the lobby appeared: a double tap on a young screen
check(not devices.slots[1],"the second half of a double tap does not join a racer in the lobby that has just appeared")
tap("start",701.5)               -- a deliberate Confirm well after the screen change
check(devices.slots[1] and devices.slots[1].device=="keyboard","a later Confirm joins")
state.entered_at=nil


-- 9. Binding capture (package 16): Settings > Controls takes the next key as the new binding. W / A / S / D and the arrows are also menu directions, and
-- the key that ends the capture is still down when the conflict dialog (or the list) comes back: its OS repeats must not count as a new press, or the focus
-- of the SWAP dialog jumps from its safe default (KEEP BINDINGS) to SWAP BINDINGS (measured: settings-smoke, F-09).
state.current="SETTINGS";state.settings_binding={kind="keyboard",action="throttle"};rself.nav=navigation.new();seen={}
handle("brake",800,{pressed=true,value=1})            -- the action half of the S key: it is no physical source, so the capture ignores it
handle("key_s",800,{pressed=true,value=1})            -- the physical half is the new binding
check(#seen==1 and seen[1].name=="binding:key_s","the capture hands the physical key to Settings, nothing else")
state.settings_binding=nil                            -- Settings opened the swap dialog (settings/dialogs.lua) or closed the capture
handle("brake",800.7,{value=1,repeated=true});handle("key_s",800.7,{value=1,repeated=true})
check(#seen==1,"the OS repeat of the key that ended the capture is not a new direction")
handle("brake",800.8,{released=true});handle("key_s",800.8,{released=true})
handle("brake",801,{pressed=true,value=1});handle("brake",801.05,{released=true})   -- a key press carries value 1 in the engine
check(#seen==2 and seen[2].name=="down","after the key was released the same key navigates again")
state.settings_binding={kind="keyboard",action="throttle"}
handle("throttle",802,{pressed=true,value=1});handle("key_up",802,{pressed=true,value=1})   -- both halves, in the engine's order
check(seen[#seen].name=="binding:key_up","the arrow keys are captured as well")
state.settings_binding=nil;handle("throttle",802.5,{value=1,repeated=true})
check(#seen==3,"and a held arrow does not move the list when the capture is over")
state.current="MAIN_MENU"
print("UI FOCUS "..count)
