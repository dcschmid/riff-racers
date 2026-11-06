-- Short marker feedback and strictly bounded UI-cue options. Pure Lua, no timers or engine state.
local core=require "game.ui.common.tokens"
local M={events={navigate=true,confirm=true,back=true,disabled=true}}
local function finite(v) return type(v)=="number" and v==v and v>-math.huge and v<math.huge end
function M.valid(cues)
    if type(cues)~="table" then return false end
    for id,options in pairs(cues) do
        if not M.events[id] or type(options)~="table" then return false end
        for key,v in pairs(options) do
            if key~="gain" and key~="pitch" then return false end
            if not finite(v) or (key=="gain" and (v<0 or v>1)) or (key=="pitch" and (v<.9 or v>1.1)) then return false end
        end
    end
    return true
end
function M.cues(profile,base)
    local out={}
    for id in pairs(M.events) do
        local p,b=profile and profile[id],base and base[id]
        if p or b then
            p,b=p or {},b or {};out[id]={gain=p.gain or b.gain,pitch=p.pitch or b.pitch}
        end
    end
    return out
end
function M.pulse(age)
    if not finite(age) or age<0 or age>=core.motion.select then return 0 end
    return (1-age/core.motion.select)^2
end
function M.mark(self,command,kind)
    if not command or not self.carry then return end
    self.carry.response={command=command,kind=kind or "confirm",at=self.time or 0}
    if require("game.core.build_info").dev_config("racing.ui_feedback_probe","0")=="1" then
        print("UI_RESPONSE "..command.." "..(kind or "confirm"))
    end
end
function M.activate(self,command,why)
    local b=self.buttons[self.focus]
    if command or why=="disabled" then M.mark(self,command or b and b.command,why or "confirm") end
    return command,why
end
function M.value(self,command)
    local r=self.carry and self.carry.response
    return r and r.command==command and M.pulse((self.time or 0)-r.at) or 0
end
function M.sample(self,button,pulse,width)
    local r=self.carry and self.carry.response
    if not r or r.command~=button.command then return end
    if require("game.core.build_info").dev_config("racing.ui_feedback_probe","0")~="1" then return end
    local phase=pulse>0 and "active" or "settled"
    if r[phase] then return end
    r[phase]=true
    local box,marker=gui.get_size(button.box),gui.get_size(button.bar)
    print("UI_RESPONSE_FRAME "..json.encode({command=button.command,phase=phase,pulse=pulse,width=width,
        focus=button.k,applied_width=marker.x,box_w=box.x,box_h=box.y,
        x=button.bx,y=button.by,w=button.bw,h=button.bh}))
end
return M
