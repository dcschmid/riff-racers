-- Settings rules: 10 % stepping without float drift, edge detection, focus order and captions. Pure Lua.
hash=hash or function(v) return v end
local model=require "game.ui.settings.model"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end

check(model.COUNT==5 and model.SLIDERS[1].id=="master" and model.SLIDERS[2].id=="music" and model.SLIDERS[3].id=="sfx"
    and model.SLIDERS[4].id=="ambience" and model.SLIDERS[5].id=="ui","slider order matches the saved profile keys")
check(model.FOCUS.assists==6 and model.FOCUS.replay==7 and model.FOCUS.back==8,"focus order after the sliders is unchanged")
for _,s in ipairs(model.SLIDERS) do check(#s.label<=10 and #s.sub<=24,"row copy fits: "..s.label) end

-- Ten steps down from 100 % land exactly on 0 and back up on 1, with no accumulated error.
local v=1
for i=1,10 do local new,changed=model.step(v,-1);check(changed and new<v,"step down "..i);v=new end
check(v==0,"ten steps down reach exactly 0")
for i=1,10 do local new,changed=model.step(v,1);check(changed and new>v,"step up "..i);v=new end
check(v==1,"ten steps up reach exactly 1")
check(tostring(select(1,model.step(1,-1)))=="0.9","one step down from full prints 0.9 (probe contract)")
-- Limits report the edge and leave the value alone.
local at_max,changed,edge=model.step(1,1)
check(at_max==1 and changed==false and edge=="max","blocked at the maximum")
local at_min,changed2,edge2=model.step(0,-1)
check(at_min==0 and changed2==false and edge2=="min","blocked at the minimum")
local _,_,none=model.step(.5,1);check(none==nil,"no edge in the middle")
-- Off-grid saved values snap to the next grid point instead of drifting.
check(select(1,model.step(.95,-1))==.9 and select(1,model.step(.95,1))==1 and select(1,model.step(.04,-1))==0,"off-grid values snap")
check(select(1,model.step(.3,1))==.4 and select(1,model.step(.7,-1))==.6,"float-awkward values step cleanly")
check(select(1,model.step(nil,1))==.1 and select(1,model.step(5,-1))==.9,"missing and out-of-range values are clamped")
check(model.level(.9)==9 and model.level(0)==0 and model.level(1)==10 and model.percent(.35)==35 and model.percent(1)==100,"level and percent")
check(model.deadzone_text(.2)=="20%" and not model.deadzone_text(.2):lower():find("engine"),"deadzone is plain information")
check(not model.DEADZONE_NOTE:lower():find("engine"),"no engine wording in the note")
check(model.replay_enabled(false) and not model.replay_enabled(true),"replay intro is disabled while paused")
check(model.assists_caption(false,false)=="APPLIES TO EVERY RACE" and model.assists_caption(true,false)=="APPLIES FROM YOUR NEXT RACE"
    and model.assists_caption(true,true)=="THIS TOUR KEEPS ITS OWN ASSISTS","assist captions say when a change applies")
check(model.context(true,"Frostfire Run")[2]=="FROSTFIRE RUN" and model.context(false)[1]=="SAVED AUTOMATICALLY","context lines")
for kind,words in pairs(model.SLIDER_HELP) do check(#words==3,"help bar has three cells: "..kind) end
print("SETTINGS MODEL PASS: "..count.." assertions")
