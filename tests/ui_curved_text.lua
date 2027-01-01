-- Text on an arc or a Bézier path with its straight fallback (common/curved_text.lua, Sprint 6.5 package 6.5.17). Pure Lua: widths come from the shipped
-- Lato files (tests/font_metrics.lua); the GUI calls run against a recording stand-in. The real engine is checked by ./tools/defold ui-kit-shots --cases curve.
hash=hash or function(v) return v end
sys=sys or {get_config_string=function(_,default) return default end,get_sys_info=function() return {system_name="Linux"} end,get_engine_info=function() return {is_debug=true} end}
if not string.unpack then print("UI CURVED TEXT skipped: needs string.unpack (Lua 5.3+)") return end
local curved=require "game.ui.common.curved_text"
local layout=require "game.ui.common.layout"
local fm=require "tests.font_metrics"
local width={label=fm.measure("label"),display=fm.measure("display")}
local checks=0
local function check(ok,message) checks=checks+1;assert(ok,message) end
local function near(a,b,e) return math.abs(a-b)<=e end

-- 1. The path is measured as the engine bakes it: a straight path, a quarter circle (the classic 0.5523 handles), a path of two segments.
local line=curved.measure({{position={-100,0}},{position={100,0}}})
check(near(line.length,200,1e-6) and line.tilt==0 and line.bend==math.huge and near(line.chord,200,1e-6),"straight path")
local K=.5522847
local quarter=curved.measure({{position={0,100},out_handle={100*K,0}},{position={100,0},in_handle={0,100*K}}})
check(near(quarter.length,math.pi*50,.1),"quarter circle: length "..quarter.length)
check(near(quarter.bend,100,3),"quarter circle: bend radius "..quarter.bend)
check(near(quarter.tilt,90,1),"quarter circle: steepest tangent "..quarter.tilt)
local wave=curved.measure({{position={-200,0},out_handle={80,40}},{position={0,0},in_handle={-60,20},out_handle={60,-20}},{position={200,0},in_handle={-80,-40}}})
check(#wave.samples==129,"64 steps per segment, the joint counted once")
check(near(wave.samples[65].x,0,1e-6) and near(wave.samples[65].d,wave.length/2,1e-6),"a symmetric path has its middle at the joint")
for _,bad in ipairs({{},{{position={0,0}}},{{position={5,5}},{position={5,5}}}}) do check(not pcall(curved.measure,bad),"a path without two points or without a length is refused") end

-- 2. When a line is curved, shrunk or straight.
local arc={radius=420}
local p=curved.plan(300,44,arc,nil,true)
check(p.mode=="arc" and p.k==1 and not p.reason,"a short title keeps its size on the arc")
local room=2*420*math.rad(50)
p=curved.plan(room/.8,44,arc,nil,true)
check(p.mode=="arc" and near(p.k,.8,1e-6),"a longer one shrinks until its first and last letter tilt 50 degrees")
p=curved.plan(room/.69,44,arc,nil,true);check(p.mode=="straight" and p.reason=="long","below 70 % of its size it is drawn straight")
p=curved.plan(room/.75,20,arc,nil,true);check(p.mode=="straight" and p.reason=="long","small text never shrinks below the smallest size of the shell")
p=curved.plan(40,44,{radius=100},nil,true);check(p.mode=="straight" and p.reason=="tight","a circle of 100 units is too tight for 44 unit letters")
p=curved.plan(40,44,{radius=-150},nil,true);check(p.mode=="arc" and near(p.k,150/176,1e-6),"a tight bowl shrinks the letters")
p=curved.plan(300,44,{knots=true},quarter,true);check(p.mode=="straight" and p.reason=="steep","a path steeper than 50 degrees is drawn straight")
p=curved.plan(300,24,{knots=true},wave,true);check(p.mode=="path" and p.k==1,"a flat wave carries the text")
p=curved.plan(wave.length/.9,24,{knots=true},wave,true);check(p.mode=="path" and near(p.k,.9,1e-6),"and shrinks it to the length of the path")
p=curved.plan(300,44,arc,nil,false,"engine");check(p.mode=="straight" and p.reason=="engine" and p.k==1,"an engine without curves draws the same size straight")
p=curved.plan(0,44,arc,nil,true);check(p.mode=="arc" and p.k==1,"an empty line is harmless")

-- 3. The names of the game on the title arc of the developer sheet: all curved, none below 70 %.
local names={"WORLD CHAMPIONSHIP"}
for _,driver in pairs(require("game.content.racers").drivers) do names[#names+1]=driver.display_name:upper() end
for _,track in ipairs(require("game.content.catalog").tracks) do names[#names+1]=(track.display_name or track.name):upper() end
check(#names>=18,"drivers and tracks were found ("..#names..")")
for _,name in ipairs(names) do
    local plan=curved.plan(width.display(name,44),44,arc,nil,true)
    check(plan.mode=="arc" and plan.k>=.7,name.." does not stay on the arc")
end

-- 4. The rectangle the layout audit judges: on a huge circle it is the rectangle of the straight line; a bow hangs down at its ends, a bowl rises.
local w=width.display("IRON CHORUS",44)
local flat=curved.bounds("arc",w,44,"display","IRON CHORUS",{radius=1e7})
local ink=layout.ink_rect(0,0,w,"display",44/56,1,"IRON CHORUS","C")
for i=1,4 do check(near(flat[i],ink[i],.05),"flat arc = straight line, side "..i) end
local bow,bowl=curved.bounds("arc",w,44,"display","IRON CHORUS",{radius=420}),curved.bounds("arc",w,44,"display","IRON CHORUS",{radius=-420})
check(bow[2]<flat[2]-5 and near(bow[4],flat[4],.1),"a bow hangs down at its ends")
check(bowl[4]>flat[4]+5 and near(bowl[2],flat[2],.1),"a bowl rises at its ends")
check(near(bow[1],-bow[3],1e-6) and near(bowl[1],-bowl[3],1e-6),"both are centred on the anchor")
local flatpath=curved.measure({{position={-300,0}},{position={300,0}}})
local onpath=curved.bounds("path",w,44,"display","IRON CHORUS",{},flatpath)
for i=1,4 do check(near(onpath[i],ink[i],.05),"flat path = straight line, side "..i) end

-- 5. The GUI side: one node for ever, straight <-> curved without leftovers, and nothing but plain text in an engine without the API.
local function stand_in(has_curves)
    local calls={nodes=0}
    package.loaded["game.ui.common.view"]={
        text=function(_,x,y,text,size) calls.nodes=calls.nodes+1;return {x=x,y=y,text=text,font=size>30 and "display" or "label",em=size>30 and 56 or 22,scale=1} end,
        text_width=function(node,scale) return width[node.font](curved.plain(node.text),node.em*(scale or node.scale)) end}      -- the engine measures without the tags
    vmath=vmath or {};vmath.vector3=function(x,y,z) return {x=x,y=y,z=z} end
    gui={set_text=function(n,t) n.text=t end,get_text=function(n) return n.text end,set_scale=function(n,s) n.scale=s.x end,get_scale=function(n) return {x=n.scale,y=n.scale,z=1} end,
        set_position=function(n,v) n.position=v end,get_position=function(n) return n.position end,get_font=function(n) return n.font end}
    if has_curves then gui.set=function(n,key,value) n[key]=value end;gui.set_curve=function(n,knots) n.curve=knots end end
    package.loaded["game.ui.common.controls"]=nil
    return calls
end
local saved=package.loaded["game.ui.common.view"]
local calls=stand_in(true)
local h=curved.arc({},850,520,"WORLD CHAMPIONSHIP",44,nil,{radius=420})
check(h.plan.mode=="arc" and near(h.node.arc_radius*h.node.scale,420,1e-6) and h.node.arc_angle==100,"the radius is given in the units of the scaled node")
check(h.node.position.x==210 and h.node.position.y<520-360-420,"the node stands in the centre of the circle, a little lower than the line")
local straight_y=520-360
h.set("THE EXTRAORDINARILY LONG NAME OF A GUEST DRIVER AND THE WHOLE BAND")
check(h.plan.mode=="straight" and h.plan.reason=="long" and h.node.arc_angle==0 and h.node.position.y==straight_y,"too long: straight, at the anchor")
check(h.node.text:sub(-3)=="..." and h.node.scale*56>=18-1e-6 and near(h.plan.k,18/44,1e-6),"and cut like every other line of the shell, never smaller than 18 units")
h.set("IRON CHORUS");check(h.plan.mode=="arc" and h.plan.k==1 and h.node.text=="IRON CHORUS" and h.node.arc_angle==100,"a short text returns to the arc at its full size")
curved.set_enabled(false);h.refresh()
check(h.plan.mode=="straight" and h.plan.reason=="off" and h.node.arc_angle==0 and h.node.position.y==straight_y and near(h.node.scale,44/56,1e-9),"switched off: the same text, size and place, straight")
check(curved.rect_of(h.node)==nil,"the audit then reads the plain node")
curved.set_enabled(true);h.refresh();check(h.plan.mode=="arc","and back")
local r=curved.rect_of(h.node)
check(near(r[1]+h.node.position.x+640,850-(r[3]-r[1])/2,1e-6) and near(r[4]+h.node.position.y+360,520+(ink[4]),.1),"the audited rectangle stands at the anchor")
check(curved.plain("<color=#FFC857>GOLD</color> TROPHY")=="GOLD TROPHY" and curved.plain("A < B > C <3")=="A < B > C <3","tags are taken out, single signs stay")
h.set("<color=#FFC857>GOLD</color> TROPHY");check(h.plan.mode=="arc" and h.plan.k==1 and h.node.text=="<color=#FFC857>GOLD</color> TROPHY","markup stays on the curve")
h.set("<color=#FFC857>"..("GOLD "):rep(30).."</color>");check(h.plan.mode=="straight" and h.node.text:sub(1,5)=="GOLD " and h.node.text:sub(-3)=="...","a line that is cut has no half tags")
h.set("IRON CHORUS")
local knots={{position={-330,-12},out_handle={110,50}},{position={330,12},in_handle={-110,-50}}}
local q=curved.path({},850,215,"IRON CHORUS",34,nil,{knots=knots})
check(q.plan.mode=="path" and #q.node.curve==2 and near(q.node.curve[1].position.x*q.node.scale,-330,1e-6) and q.node.arc_angle==0,"the knots are given in the units of the scaled node")
curved.set_enabled(false);q.refresh();check(q.node.curve==nil and q.plan.mode=="straight","switched off: no curve is left on the node");curved.set_enabled(true)
check(calls.nodes==2,"two lines are two nodes, whatever they show")
for _,bad in ipairs({{},{radius=0}}) do check(not pcall(curved.arc,{},0,0,"X",44,nil,bad),"an arc without a radius is refused") end
check(not pcall(curved.path,{},0,0,"X",44,nil,{}),"a path without knots is refused")
stand_in(false)
local old=curved.arc({},850,520,"WORLD CHAMPIONSHIP",44,nil,{radius=420})
check(old.plan.mode=="straight" and old.plan.reason=="engine" and old.node.position.y==straight_y,"an engine without the API (Defold 1.14.1) shows straight text")
package.loaded["game.ui.common.view"]=saved;gui=nil

-- 6. What has to be read while driving stays straight: the HUD does not know this module.
local pipe=assert(io.popen('grep -rl "curved_text" game --include=*.lua --include=*.gui_script'))
local users={}
for path in pipe:lines() do users[#users+1]=path end
pipe:close()
check(#users>=3,"the users of the module were found")
for _,path in ipairs(users) do check(not path:find("^game/ui/hud"),"curved text in the race display: "..path) end
print("UI CURVED TEXT PASS "..checks.." checks")
