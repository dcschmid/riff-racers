-- Main menu entry (UI sprint 2, package 04), pure Lua:
--   1. the action list: seven core rows, each with a handler in game/app; CONTINUE CHAMPIONSHIP first only for a series that can be resumed;
--   2. the resumable check against the real championship flow (continue()), run on the same series: they must always agree;
--   3. the pointer rule (focus.hover) and the router: pointer motion focuses a row on the main menu only, a click stays a Confirm;
--   4. a refused command gives the menu back (model.returns), reduced motion has no slides left in the menu files.
--   5. the QUIT question (QUIT asks first, NO focused) and the screens on which a pointer focuses buttons (ui/common/hover.lua).
-- Native behaviour (hover focus, refusal banner, QUIT question, leave timing, re-entry) is checked by ./tools/defold menu-entry-smoke / tools/validation/menu_entry_probe.py.
hash=hash or function(v) return v end
local model=require "game.ui.main_menu.model"
local focus=require "game.ui.common.focus"
local worlds=require "game.core.championship.worlds"
local definitions=require "game.core.racers.definitions"
local manager=require "game.core.championship.manager"
local profile_module=require "game.core.progression.profile"
local state=require "game.app.state"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function read(path) local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s end

-- 1. The list.
local plain=model.items(nil)
local commands={};for i,item in ipairs(plain) do commands[i]=item[2] end
check(table.concat(commands,"|")=="play|championship|career|coop_lobby|settings|credits|quit","without a series: the seven core rows in order")
check(plain[1][1]=="QUICK RACE" and plain[#plain][1]=="QUIT","labels as shipped")
local with=model.items("metal")
check(#with==#plain+1 and with[1][1]=="CONTINUE CHAMPIONSHIP" and with[1][2]=="champ_resume:metal" and with[2][2]=="play","a series comes first, the core rows follow unchanged")
-- Each core command has a handler (the menu offers no dead option).
local handler={play="game/app/flow.lua",championship="game/app/championship_flow.lua",career="game/app/championship_flow.lua",
    coop_lobby="game/app/coop_flow.lua",settings="game/app/flow.lua",credits="game/app/flow.lua",quit="game/app/flow.lua"}
for _,item in ipairs(model.CORE) do
    local file=handler[item[2]]
    check(file~=nil,"no handler file named for "..item[2])
    check(read(file):find('command=="'..item[2]..'"',1,true) or read(file):find('"'..item[2]..'"',1,true),item[2].." has no handler in "..file)
end
check(read("game/app/championship_flow.lua"):find('"^champ_resume:(.+)$"',1,true),"champ_resume:<world> has a handler")
-- The menu never names a mode the game does not have: the reserved, never entered states stay out of the list.
for _,word in ipairs({"TIME_TRIAL","DRIVER_SELECT","KART_SELECT"}) do
    for _,item in ipairs(plain) do check(item[2]:upper():find(word,1,true)==nil,"menu offers "..word) end
end

-- 2. Resumable, against continue().
local roster=definitions.available
local fresh=profile_module.sanitize({})
local metal=assert(worlds.get("metal"),"world metal is installed")
local function series(mutate)
    local settings=profile_module.sanitize({})
    local run=assert(manager.start(settings,"metal",require("game.core.championship.rules").grid()[1],settings.difficulty,true))
    if mutate then mutate(run) end
    return settings,run
end
check(model.resumable(nil,metal,roster)==false and select(2,model.resumable(nil,metal,roster))=="none","no series: not resumable")
local _,valid=series()
check(model.resumable(valid,metal,roster)==true,"a fresh series can be resumed")
local _,done=series(function(r) r.completed=true end)
check(select(2,model.resumable(done,metal,roster))=="none","a completed series is not offered (its finale lives in the hub)")
check(select(2,model.resumable(valid,nil,roster))=="world","world not installed")
local _,swapped=series(function(r) r.track_ids[1],r.track_ids[2]=r.track_ids[2],r.track_ids[1] end)
check(select(2,model.resumable(swapped,metal,roster))=="tracks","track list changed")
local _,short=series(function(r) r.track_ids[5]=nil end)
check(select(2,model.resumable(short,metal,roster))=="tracks","a shorter saved track list does not match")
local _,gone=series(function(r) r.driver_ids[12]="probe_removed_driver" end)
check(select(2,model.resumable(gone,metal,roster))=="roster","a driver left the roster")
-- The first resumable world wins, an unresumable one is skipped.
local settings_a=series()
local other={world_id="other",track_ids=metal.track_ids}
settings_a.championships.active.other=settings_a.championships.active.metal
check(model.resume_world(settings_a,{other,metal},roster)=="other","first installed world with a series comes first")
check(model.resume_world(settings_a,{other,metal},function() return false end)==nil,"no driver available: nothing to resume")
check(model.resume_world(fresh,{metal},roster)==nil,"empty profile: no Continue row")
local settings_b=series(function(r) r.driver_ids[1]="probe_removed_driver" end)
check(model.resume_world(settings_b,{metal},roster)==nil,"an unresumable series is not offered")

-- continue() stays the authority: for every case the menu check and the flow agree (launch happens exactly when the menu would offer the row).
local preferences=require "game.app.preferences"
local real_save=preferences.save
preferences.save=function() return true end
local flow_module=require "game.app.championship_flow"
local saved_state={};for k,v in pairs(state) do saved_state[k]=v end
local function resume(settings)
    local launched=0
    local flow={launch=function() launched=launched+1 end,showcase=function() end,enter=function() end}
    state.settings=settings;state.error=nil;state.revision=state.revision or 0;state.current="MAIN_MENU"
    flow_module.command({},"champ_resume:metal",flow)
    return launched,state.error
end
for name,mutate in pairs({valid=false,tracks=function(r) r.track_ids[1],r.track_ids[2]=r.track_ids[2],r.track_ids[1] end,
        roster=function(r) r.driver_ids[12]="probe_removed_driver" end,
        reroster=function(r) r.driver_ids[1]="probe_removed_driver" end}) do
    local settings,run=series(mutate or nil)
    local offered=model.resume_world(settings,{metal},roster)~=nil
    local launched,err=resume(settings)
    check((launched==1)==offered,name..": the menu offers CONTINUE exactly when the flow resumes ("..tostring(offered).." vs launched "..launched..")")
    check(offered==(err==nil),name..": a refused resume leaves the flow's message ("..tostring(err)..")")
end
preferences.save=real_save
for k in pairs(state) do state[k]=nil end;for k,v in pairs(saved_state) do state[k]=v end

-- 3. The pointer.
local items={{id="a"},{id="b",disabled=true},{id="c",disabled=true,explain=true},{id="d",hidden=true},{id="e"}}
check(focus.hover(items,1,5)==5,"pointer over another focusable row moves the focus")
check(focus.hover(items,1,1)==nil,"pointer over the focused row changes nothing")
check(focus.hover(items,1,nil)==nil,"pointer over empty space changes nothing")
check(focus.hover(items,1,2)==nil,"a disabled row that skips focus is not focused by the pointer")
check(focus.hover(items,1,3)==3,"a disabled row that explains itself can be focused")
check(focus.hover(items,1,4)==nil and focus.hover(items,1,99)==nil,"hidden and unknown rows are never focused")

local devices=require "game.core.input.devices"
local router=require "game.app.input_router"
local navigation=require "game.ui.common.navigation"
local self,dispatched={nav=navigation.new()},{}
local flow={enter=function() end,command=function() end,showcase=function() end,pause=function() end,resume=function() end}
local function dispatch(_,name) dispatched[#dispatched+1]=name end
local clock=100
devices.clock=function() return clock end
local function motion_event(current,dx,dy)
    devices.reset();dispatched={};state.current=current
    local handled=router.handle(self,nil,{x=300,y=300,dx=dx,dy=dy},flow,dispatch)
    return handled
end
check(motion_event("MAIN_MENU",3,0)==true and #dispatched==1 and dispatched[1]=="hover","moving over the main menu dispatches hover")
for _,screen in ipairs({"PAUSE","ASSISTS"}) do
    motion_event(screen,3,3);check(#dispatched==1 and dispatched[1]=="hover","moving over "..screen.." dispatches hover")
end
-- A pause that a controller opened takes no pointer, as it takes no click.
devices.reset();dispatched={};state.current="PAUSE";state.pause_ui=true;self.pause_owner="gamepad:0:1"
router.handle(self,nil,{x=300,y=300,dx=3,dy=3},flow,dispatch)
check(#dispatched==0,"pointer motion in a pause owned by a controller is ignored")
self.pause_owner=nil;state.pause_ui=nil
check(motion_event("MAIN_MENU",0,-2)==true and dispatched[1]=="hover","vertical motion counts")
motion_event("MAIN_MENU",0,0);check(#dispatched==0,"a pointer at rest dispatches nothing")
motion_event("SETTINGS",4,4);check(#dispatched==0,"other screens ignore pointer motion, as before")
motion_event("TRACK_SELECT",4,4);check(#dispatched==0,"Race Setup screens ignore pointer motion")
-- A click is still a Confirm, and keys still navigate.
devices.reset();dispatched={};state.current="MAIN_MENU";clock=clock+1
router.handle(self,hash("click"),{x=10,y=10,pressed=true},flow,dispatch)
check(dispatched[1]=="confirm","a click on the main menu is a Confirm")
router.handle(self,hash("click"),{x=10,y=10,released=true},flow,dispatch)
dispatched={};clock=clock+1
router.handle(self,hash("brake"),{pressed=true,value=1},flow,dispatch)
check(dispatched[1]=="down","Down still moves the focus (got "..tostring(dispatched[1])..", n="..#dispatched..")")
router.handle(self,hash("brake"),{released=true,value=0},flow,dispatch)

-- 4. A refused command gives the menu back; reduced motion leaves no slide in the menu.
check(model.returns(nil,true)==false and model.returns(nil,false)==false,"nothing sent: nothing to give back")
check(model.returns(.1,true)==false and model.returns(.2,true)==true,"with the flow's message the menu returns after 0.2 s")
check(model.returns(1.4,false)==false and model.returns(1.5,false)==true,"without a message it returns after 1.5 s")
check(model.RETURN_REFUSED<model.RETURN_SILENT,"a message returns the menu sooner than silence")
local function count_of(text,needle) local n=0;for _ in text:gmatch(needle) do n=n+1 end;return n end
local panels,hud,screen=read("game/ui/main_menu/panels.lua"),read("game/ui/main_menu/hud.lua"),read("game/ui/main_menu/screen.lua")
check(count_of(panels,"motion%.travel%(")==1 and count_of(hud,"motion%.travel%(")==3,"every slide of the menu goes through motion.travel (REDUCED MOTION: none)")
check(not panels:find("%*%(1%-enter%)%-18",1) and not hud:find("%*%(1%-enter%)%-14",1),"no raw slide offset left")
check(screen:find("motion.reduced and motion.REDUCED_FADE or LEAVE",1,true),"the leave waits only the short fade under REDUCED MOTION")
check(screen:find("model.returns(",1,true) and screen:find("banner.build(",1,true),"the screen gives the menu back through the model and tells the player why")

-- 5. The QUIT question and the hover list.
check(model.NO==1 and model.YES==2,"NO is the first button of the question (the default focus), YES the second")
check(model.act(nil,"confirm","quit")=="ask","Confirm on QUIT asks first, it does not leave")
local verb,arg=model.act(nil,"confirm","settings");check(verb=="leave" and arg=="settings","any other row still leaves with its command")
verb,arg=model.act(nil,"back",nil);check(verb=="leave" and arg=="title","Back on the list goes to the title as before")
check(model.act(nil,"confirm",nil)==nil and model.act(nil,"down","quit")==nil,"no command and no Confirm: nothing")
check(model.act("quit","back",nil)=="close","Back closes the question")
check(model.act("quit","confirm","quit_no")=="close","NO closes the question")
verb,arg=model.act("quit","confirm","quit_yes");check(verb=="leave" and arg=="quit","only YES quits")
check(model.act("quit","confirm","play")=="close" and model.act("quit","confirm",nil)=="close","anything else in the question closes it, never quits")
check(model.act("quit","down","quit_yes")==nil and model.act("quit","left",nil)==nil,"moving inside the question does nothing by itself")
-- The card fits: title and body in the card width, the two labels in their buttons (real Lato widths).
local fm=require "tests.font_metrics";local label=fm.measure("label");local layout=require "game.ui.main_menu.layout"
local copy=model.QUIT_COPY
local inner=layout.get({vw=1280,vh=720,x0=0,y0=0,x1=1280,y1=720,rev=1}).dialog_w-48
check(label(copy.title,34)<=inner,string.format("title %.0f units in a card of %d",label(copy.title,34),inner))
for _,line in ipairs(copy.lines) do check(label(line,18)<=inner,string.format("line %.0f units in a card of %d",label(line,18),inner)) end
check(label(copy.no,22)<=208-36 and label(copy.yes,22)<=202-36,"NO / YES labels fit their buttons")
check(#copy.lines<=3,"at most three body lines (ui/common/dialog.lua)")
local l=layout.get({vw=1280,vh=720,x0=0,y0=0,x1=1280,y1=720,rev=1})
check(l.dialog_top==l.first_y+20 and l.dialog_top-l.dialog_bottom>=215 and l.dialog_top<l.tagline_y,"the card starts at the first row and stays under the tagline")
local hover=require "game.ui.common.hover"
local names={};for k in pairs(hover.SCREENS) do names[#names+1]=k end;table.sort(names)
check(table.concat(names,",")=="ASSISTS,MAIN_MENU,PAUSE,REWIND_LIBRARY,REWIND_OFFER,REWIND_PLAY,REWIND_SAVE","the screens with pointer focus (the four Riff Rewind screens since package 14)")
for _,off in ipairs({"TRACK_SELECT","DIFFICULTY","SETTINGS","CREDITS","HELP","RESULTS","CHAMPIONSHIP_SETUP","CAREER","COOP_LOBBY","RACE","RACE_INTRO"}) do check(not hover.enabled(off),off.." has no pointer focus") end
for screen,file in pairs({MAIN_MENU="game/ui/main_menu/screen.lua",PAUSE="game/ui/pause/screen.lua",ASSISTS="game/ui/assists/screen.lua",REWIND_OFFER="game/ui/rewind/screen.lua"}) do
    check(read(file):find('name=="hover"',1,true),screen.." handles the hover action")
end
check(read("game/ui/main_menu/screen.lua"):find("model.act(",1,true) and read("game/ui/main_menu/panels.lua"):find("quit_no",1,true),"the screens use the reducer and the dialog")

print("UI MAIN MENU "..count)
