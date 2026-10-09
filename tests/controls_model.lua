-- Controls screen data: every documented binding must exist in game/main/controls.input_binding, device ordering,
-- the verbatim gameplay tips and the README table. Pure Lua; reads two repository files from the working directory.
hash=hash or function(v) return v end
local model=require "game.ui.controls.model"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function read(path) local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s end

-- Parse the engine binding file into {INPUT=action,...} per device family.
local bound={keyboard={},gamepad={}}
for kind,input,action in read("game/main/controls.input_binding"):gmatch('(%a+)_trigger%s*{%s*input:%s*(%S+)%s+action:%s*"([^"]+)"') do
    local list=bound[kind=="key" and "keyboard" or "gamepad"];list[input]=list[input] or {};list[input][action]=true
end
local ids={}
for i,row in ipairs(model.ROWS) do
    ids[i]=row.id
    for device,list in pairs(row.bind) do
        for input,action in pairs(list) do
            check(bound[device][input] and bound[device][input][action],string.format("%s %s -> %s is bound in controls.input_binding",row.id,input,action))
        end
    end
    check(#row.label<=11,"row label fits the label column: "..row.label)
    check(#row.keyboard>0 and #row.gamepad>0,"both devices have a cell: "..row.id)
end
check(table.concat(ids,",")=="steer,accelerate,brake,drift,amplify,recover,restart,pause","row order")
-- The race itself must read what the screen documents (kart/input.lua action names).
local source=read("game/core/kart/input.lua")
for _,name in ipairs({"remix","pad_confirm","pad_remix","recover","pad_recover","drift","pad_drift","pad_back","pad_throttle","pad_brake"}) do
    check(source:find(name,1,true),"kart input still reads "..name)
end
-- Restart has no controller binding; the screen says so instead of inventing one.
local restart=model.ROWS[7]
check(next(restart.bind.gamepad)==nil and restart.gamepad[1].note=="KEYBOARD ONLY","restart is keyboard only")
check(not read("game/main/controls.input_binding"):find('pad_restart',1,true),"no controller restart binding exists")
-- Controller cells use positions and generic words, never one vendor's letters.
for _,row in ipairs(model.ROWS) do
    for _,token in ipairs(row.gamepad) do
        if token.face then check(token.face=="south" or token.face=="east" or token.face=="west" or token.face=="north","face position: "..row.id) end
        for _,text in ipairs({token.word or "",token.text or ""}) do
            check(not text:find("XBOX") and not text:find("CROSS") and text~="A" and text~="B" and text~="X" and text~="Y","portable controller wording: "..text)
        end
    end
end
-- Tips are the two existing explanations, verbatim.
check(model.TIPS[1]=="Build Groove with drifts, jumps and special routes." and model.TIPS[2]=="Spend Groove on Amplify for a burst of speed.","gameplay tips kept verbatim")
-- Device ordering.
local kb,pad,both=model.layout("keyboard"),model.layout("gamepad"),model.layout("both")
check(kb.first=="keyboard" and kb.alpha.keyboard==1 and kb.alpha.gamepad<1 and kb.active=="keyboard","keyboard leads when it is active")
check(pad.first=="gamepad" and pad.alpha.gamepad==1 and pad.alpha.keyboard<1 and pad.active=="gamepad","controller leads when it is active")
check(both.first=="keyboard" and both.alpha.keyboard==1 and both.alpha.gamepad==1 and both.active==nil,"unknown device shows both equally")
check(model.layout(nil).first=="keyboard","default is the keyboard")
local a0,f0=model.swap(0);local a5,f5=model.swap(.5);local a1,f1=model.swap(1)
check(a0==1 and not f0 and a5==0 and f5 and a1==1 and f1,"crossfade dips at the midpoint and flips once")
check(model.context("gamepad")[1]=="CONTROLLER" and model.context("both")[1]=="KEYBOARD / CONTROLLER" and model.context("keyboard")[2]=="LAST USED DEVICE","context lines")
check(#model.HELP.keyboard==1 and #model.HELP.gamepad==1 and #model.HELP.both==1,"controls footer is a single back cell")
-- README must describe the same controls (the old table said D-pad down/up for restart/recover).
local readme=read("README.md")
check(not readme:find("D%-pad down") and not readme:find("D%-pad up"),"README no longer documents the removed D-pad restart/recover")
for _,needle in ipairs({"Backspace","Space","Amplify","Recover","Restart"}) do check(readme:find(needle,1,true),"README documents "..needle) end
print("CONTROLS MODEL PASS: "..count.." assertions")
