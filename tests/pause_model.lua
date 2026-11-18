-- Pause menu rules: item order, which items confirm, the pure key reducer, the pause-stack lifetime and the shared
-- click-sound / transition tables. Pure Lua; the engine probes (menu-smoke, menu-gamepad-smoke, shell-shots) prove the GUI.
hash=hash or function(v) return v end
local model=require "game.ui.pause.model"
local commands=require "game.ui.common.commands"
local transition=require "game.ui.common.transition"
local pause_flow=require "game.app.pause_flow"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end

-- Item order is the user-facing contract: only the three destructive items ask first.
local order={}
for i,item in ipairs(model.ITEMS) do order[i]=item.command end
check(table.concat(order,",")=="resume,pause_settings,retry,track_select,help,main_menu","pause item order")
check(model.INDEX.resume==1 and model.INDEX.retry==3 and model.INDEX.track_select==4 and model.INDEX.help==5
    and model.INDEX.pause_settings==2 and model.INDEX.main_menu==6,"pause item indexes")
for _,item in ipairs(model.ITEMS) do
    local asks=item.command=="retry" or item.command=="track_select" or item.command=="main_menu"
    check((item.confirm==true)==asks,item.command.." confirmation flag")
    check((model.CONFIRM[item.command]~=nil)==asks,item.command.." confirmation copy")
    check(#item.label<=14,"label fits the button: "..item.label)
end
check(model.ITEMS[1].label=="RESUME RACE","the primary action says what it does");check(model.ITEMS[1].command=="resume","the first row resumes")
check(model.NO==1 and model.YES==2,"NO is the default dialog focus")
for command,c in pairs(model.CONFIRM) do
    check(#c.title<=26 and #c.lines[1]<=40 and #c.lines[2]<=40 and #c.yes<=14,"confirmation copy fits: "..command)
    check(#model.confirm_copy(command,false).lines==2 and #model.confirm_copy(command,true).lines==3,"tour note only for tours")
end
check(model.confirm_copy("resume")==nil,"resume never asks")

-- Reducer.
local function act(c,name,command) local a,b=model.act(c,name,command);return a,b end
local c={}
check(act(c,"confirm","resume")=="leave","resume starts the fade")
check(act(c,"back")=="leave" and act(c,"resume")=="leave","back and start also resume from the list")
check(act(c,"up")==nil and act(c,"left")==nil,"movement is not an action")
check(select(1,act(c,"confirm","help"))=="send" and select(2,act(c,"confirm","help"))=="help","controls opens directly")
check(select(2,act(c,"confirm","pause_settings"))=="pause_settings","settings opens directly")
for _,command in ipairs({"retry","track_select","main_menu"}) do
    local a,arg=act(c,"confirm",command)
    check(a=="open" and arg==command,command.." opens its confirmation first")
end
check(act(c,"confirm","bogus")==nil,"unknown command is ignored")
local d={confirm="retry"}
check(act(d,"back")=="cancel" and act(d,"resume")=="cancel","back or start cancels the dialog, it never resumes")
check(act(d,"confirm","confirm_no")=="cancel","NO cancels")
local a,arg=act(d,"confirm","confirm_yes")
check(a=="send" and arg=="retry","YES sends the confirmed command")
check(act(d,"confirm","retry")=="cancel","a click outside the buttons cannot confirm")
local leaving={leave_at=1}
check(act(leaving,"confirm","resume")==nil and act(leaving,"back")==nil,"input is ignored while the resume fade runs")

-- Paused-race card.
local info=model.info({mode="coop",difficulty="headliner",assists={auto_recovery=true,track_guidance=false},tour={leg=2}},
    {name="Iron Chorus",laps=3},{config={name="Heavy Metal"}})
check(info.mode=="CO-OP" and info.tour=="TOUR LEG 2" and info.track=="IRON CHORUS" and info.world=="HEAVY METAL" and info.laps==7,"info card fields")
check(info.assists:find("OFF",1,true) and #info.difficulty>0,"info card assists and difficulty")
check(model.info(nil,nil,nil).mode=="SOLO","info card tolerates a missing launch")

-- Pause stack lifetime.
check(pause_flow.keeps(true,"PAUSE") and pause_flow.keeps(true,"SETTINGS") and pause_flow.keeps(true,"ASSISTS")
    and pause_flow.keeps(true,"HELP") and pause_flow.keeps(true,"RECONNECT"),"stack screens keep the pause")
check(not pause_flow.keeps(true,"MAIN_MENU") and not pause_flow.keeps(true,"TRACK_SELECT") and not pause_flow.keeps(true,"RACE"),"leaving screens clear it")
check(not pause_flow.keeps(false,"SETTINGS") and not pause_flow.keeps(nil,"PAUSE"),"without a pause nothing is kept")
check(pause_flow.preview_for("sfx",false)=="cue" and pause_flow.preview_for("music",true)=="pulse" and pause_flow.preview_for("music",false)=="navigate"
    and pause_flow.preview_for("master",false)=="navigate" and pause_flow.preview_for("ui",true)=="navigate" and pause_flow.preview_for("ambience",true)=="navigate","preview sounds")
-- Commands handled by the stack (flow stubbed): settings from Pause returns to Pause, never to the race.
local state=require "game.app.state"
local entered
local flow={enter=function(_,name) entered=name end,command=function(_,c) entered="cmd:"..c end}
local owner={pause_owner="keyboard"}
state.pause_ui=true
check(pause_flow.command(owner,"pause_settings",flow) and entered=="SETTINGS" and state.settings_return=="PAUSE","pause_settings enters Settings")
check(pause_flow.command(owner,"settings_back",flow) and entered=="PAUSE" and state.settings_return==nil,"settings_back returns to Pause")
state.pause_ui=false
check(pause_flow.command(owner,"settings_back",flow) and entered=="cmd:main_menu","without a pause settings_back falls back to the main menu")
entered=nil;check(pause_flow.command(owner,"pause_settings",flow) and entered==nil,"pause_settings is ignored outside a pause")
check(not pause_flow.command(owner,"resume",flow) and not pause_flow.command(owner,"retry",flow),"other commands are not the stack's")
state.pause_ui=true;state.settings_return="PAUSE";state.pause_focus=3
pause_flow.clear(owner)
check(not state.pause_ui and state.settings_return==nil and state.pause_focus==nil and owner.pause_owner==nil,"clear wipes the stack state")

-- Click sounds.
for _,c in ipairs({"back","main_menu","resume","setup_back","assists_back","help_back","settings_back","confirm_no"}) do check(commands.sound(c)=="back",c.." sounds like back") end
check(commands.sound("save_settings")=="navigate" and commands.sound("retry")=="confirm" and commands.sound("pause_settings")=="confirm","other click sounds")

-- Motion constants stay inside the 150-300 ms window.
local longest=transition.ENTER+transition.PANEL_DELAY
check(longest<=.3 and transition.LEAVE>=.15 and transition.LEAVE<=.3 and transition.SWAP>=.15 and transition.PAGE<=.3,"transition timings")
check(transition.enter(0)==0 and transition.enter(1)==1 and transition.enter(.12,0)>0 and transition.enter(.02,.05)==0,"enter curve")
check(transition.leave(5,nil)==0 and transition.leave(5,5)==0 and transition.leave(5.15,5)==1 and transition.leave(6,5)==1,"leave curve")
check(transition.shake(0,6)==0 and transition.shake(transition.SHAKE,6)==0 and transition.shake(-1,6)==0,"shake settles")
local peak=0;for i=1,40 do peak=math.max(peak,math.abs(transition.shake(i*.008,6))) end
check(peak>1 and peak<=6,"shake wobbles within its amplitude")
print("PAUSE MODEL PASS: "..count.." assertions")
