-- Behaviour contracts for short visual feedback, safe UI sound options and view-owned results cues.
local feedback=require "game.ui.common.feedback"
local theme=require "game.ui.common.theme"
local core=require "game.ui.common.tokens"
local cues=require "game.ui.results.cues"
local count=0
local function check(v,message) count=count+1;assert(v,message) end
local function near(a,b) return math.abs(a-b)<1e-6 end
local v={time=10,carry={},focus=1,buttons={{command="choose",disabled=false}}}
check(feedback.value(v,"choose")==0,"no entrance pulse")
local command,why=feedback.activate(v,"choose")
check(command=="choose" and why==nil,"command unchanged")
check(feedback.value(v,"choose")==1,"immediate response")
v.time=10+core.motion.select/2;check(near(feedback.value(v,"choose"),.25),"short monotonic response")
local rebuilt={carry=v.carry,time=v.time};check(near(feedback.value(rebuilt,"choose"),.25),"rebuild keeps response age")
v.time=10+core.motion.select+.001;check(feedback.value(v,"choose")==0,"response ends without callbacks")
local old=v.carry.response;feedback.activate(v,nil)
check(v.carry.response==old,"blank pointer click never pulses focused command")
command,why=feedback.activate(v,nil,"disabled")
check(command==nil and why=="disabled" and v.carry.response.kind=="disabled","disabled stays disabled")
feedback.mark(v,"other","selection");check(feedback.value(v,"choose")==0 and feedback.value(v,"other")==1,"rapid input replaces pending response")
check(feedback.value({carry={},time=v.time},"other")==0,"new view has no stale response")
for _,age in ipairs({-1,core.motion.select+1,math.huge,0/0}) do check(feedback.pulse(age)==0,"invalid or expired age is inert") end
local good={confirm={gain=.7,pitch=1.02},back={gain=0,pitch=.9}}
check(feedback.valid(good),"bounded cue options")
for _,bad in ipairs({{music={gain=1}},{confirm={id="engine_low"}},{confirm={bank="race"}},
    {confirm={pitch=1.11}},{confirm={pitch=.89}},{confirm={gain=1.01}},{confirm={gain=-1}},
    {confirm={gain=0/0}},{confirm={pitch=math.huge}},{confirm=false}}) do
    check(not feedback.valid(bad),"invalid options rejected")
    local data={themes={default={},bad={ui_cues=bad}},worlds={metal="bad"}}
    check(not theme.validate(data) and theme.resolve("metal",nil,data).id=="default","invalid audio profile falls back safely")
end
local source={themes={default={ui_cues={confirm={gain=.8,pitch=1}}},test={ui_cues={confirm={pitch=1.06}}}},worlds={metal="test"}}
local resolved=theme.resolve("metal",nil,source)
check(resolved.ui_cues.confirm.gain==.8 and resolved.ui_cues.confirm.pitch==1.06,"partial cue inheritance")
resolved.ui_cues.confirm.gain=0
check(source.themes.default.ui_cues.confirm.gain==.8,"resolved options cannot mutate definitions")
check(feedback.cues(good).back.gain==0,"zero gain stays zero")
-- Facade only supplies existing play_ui options; changing theme never touches mixer/music ownership.
local service=require "game.core.audio.service"
local audio=require "game.ui.common.audio"
local saved=service.play_ui;local calls={}
service.play_ui=function(id,options) calls[#calls+1]={id,options};return {id=id} end
audio.set_theme(theme.resolve("metal",nil,source));audio.cue();audio.play("confirm")
check(calls[1][1]=="navigate" and calls[1][2]==nil,"unconfigured cues keep native defaults")
check(calls[2][2].pitch==1.06 and calls[2][2].gain==.8,"foreground cue options reach existing UI service")
audio.set_theme(nil);audio.play("confirm");check(calls[3][2]==nil,"leaving shell clears theme options")
service.play_ui=saved
-- Multi-part UI sounds use the same view clock, never the audio service's global delay queue.
local list=cues.expand({{name="perfect",t=1},{name="record",t=2}})
check(#list==4 and near(list[2].t,1.28) and near(list[3].t,1.56),"authored cue delays retained")
local played,heard={},{}
local function emit(cue) heard[#heard+1]=cue.id end
cues.step(list,played,.99,false,emit);check(#heard==0,"not due yet")
cues.step(list,played,1,false,emit);check(#heard==1,"first cue immediate")
cues.step(list,played,1.4,false,emit);check(#heard==2,"delayed cue follows view clock")
cues.step(list,played,1.4,false,emit);check(#heard==2,"rebuild does not duplicate cues")
cues.step(list,played,10,true,emit);cues.step(list,played,10,false,emit)
check(#heard==2,"skipped tail cannot replay")
local play,schedule,hook=service.play_ui,service.schedule,service.music_hook
local hooks={};service.play_ui=function(id) heard[#heard+1]=id end
service.schedule=function() error("view cues must not enter global queue") end
service.music_hook=function(id) hooks[#hooks+1]=id end
cues.emit(list[4]);check(hooks[1]=="new_record","existing music hook kept once at its cue")
service.play_ui,service.schedule,service.music_hook=play,schedule,hook
-- Private styling adds marker width only. Button box and label geometry remain exactly the existing values.
local old_gui,old_vmath=gui,vmath;local sizes,positions={},{}
vmath={vector3=function(x,y,z)return {x=x,y=y,z=z} end,vector4=function(...)return {...} end}
gui={set_color=function()end,set_enabled=function()end,
    set_size=function(node,size)sizes[node]=size end,set_position=function(node,pos)positions[node]=pos end}
local b={command="choose",box="box",bar="bar",label="label",bx=52,by=112,bw=378,bh=56,pad=24,dy=0,k=1,nudge=false,extra={}}
local screen={time=0,carry={},animated=true,buttons={b},focus=1}
feedback.mark(screen,"choose");require("game.ui.common.button_style").apply(screen)
check(sizes.bar.x==8 and sizes.box==nil,"marker responds; hit box size unchanged")
check(positions.box.x==52+378/2-640 and positions.label.x==52+24-640,"positions unchanged")
screen.time=.13;require("game.ui.common.button_style").apply(screen)
check(sizes.bar.x==6,"marker settles to exact baseline")
gui,vmath=old_gui,old_vmath
print("UI_FEEDBACK "..count.." checks passed")
