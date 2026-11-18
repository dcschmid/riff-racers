-- Experiment behind finding F2 (03-navigation-flow.md B1): two directions held at once on the real navigation module.
-- Run:  python3 tools/validation/run_lua.py docs/engineering/ui-ux-sprint-2/artifacts/focus/nav_probe.lua
-- Before package 02 the output alternated (up/down in turn, or up/right); with the newest-direction repeat only one direction repeats.
hash=function(v) return v end
package.path='./?.lua;'..package.path
local navigation=require "game.ui.common.navigation"
local function trace(label,steps)
    local nav=navigation.new();local out={}
    for _,s in ipairs(steps) do
        if s.ev then local r=navigation.event(nav,s.ev[1],s.ev[2]);if r then out[#out+1]=string.format("%.2f:%s",s.t or 0,r) end
        else local r=navigation.update(nav,s.dt);if r then out[#out+1]=string.format("tick:%s",r) end end
    end
    print(label,table.concat(out," "))
end
-- keyboard rollover: hold W (up), then press S (down) while W still held, advance 1 s in 50 ms frames
local steps={{ev={"throttle",{pressed=true,value=1}}},{ev={"brake",{pressed=true,value=1}}}}
for i=1,20 do steps[#steps+1]={dt=.05} end
trace("rollover up+down:",steps)
-- diagonal stick: pad_up and pad_right both >= .55 on one pad
steps={{ev={"pad_up",{gamepad=0,value=.8}}},{ev={"pad_right",{gamepad=0,value=.8}}}}
for i=1,20 do steps[#steps+1]={dt=.05} end
trace("diagonal stick:",steps)
-- direction change: hold up, release up, press down at once
steps={{ev={"menu_up",{gamepad=0,pressed=true,value=1}}}}
for i=1,8 do steps[#steps+1]={dt=.05} end
steps[#steps+1]={ev={"menu_up",{gamepad=0,released=true,value=0}}}
steps[#steps+1]={ev={"menu_down",{gamepad=0,pressed=true,value=1}}}
for i=1,10 do steps[#steps+1]={dt=.05} end
trace("up then down (release first):",steps)
