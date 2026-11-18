-- Controls ("FIND YOUR RHYTHM"): one row per action with keyboard and controller columns side by side. The column for
-- the device last used leads and is shown at full strength; the other is dimmed, and the two crossfade into place when
-- the player switches device. Reached from Pause (the only focusable control is BACK, which returns to Pause).
-- Data and bindings live in controls/model.lua (cross-checked against controls.input_binding by tests/controls_model.lua).
-- Pilot of the shared UI kit (UI sprint 2, package 01): BACK is the kit's back button, panel fills come from the Core tokens, and an
-- unmapped controller is shown as the kit's warning banner instead of a plain text line (docs/engineering/ui-ux-sprint-2/02-design-system.md).
local view=require "game.ui.common.view"
local chrome=require "game.ui.common.chrome"
local buttons=require "game.ui.common.buttons"
local banner=require "game.ui.common.banner"
local status=require "game.ui.common.status"
local motion=require "game.ui.common.motion"
local transition=require "game.ui.common.transition"
local state=require "game.app.state"
local content=require "game.content.catalog"
local model=require "game.ui.controls.model"
local table_=require "game.ui.controls.table"
local M={}
local BACK={x=1116,w=120}
local STATUS={y=60,w=1020}      -- under the tip strip, left of BACK: the same width as the strip
function M.enter(self)
    local c=self.carry
    self.core_style=true
    local launch=state.launch or {}
    local world=launch.world_id and content.world(launch.world_id) or content.worlds[state.world_index]
    c.kind=c.kind or view.input_kind(self)
    local theme=require("game.ui.common.theme").resolve(world,nil,self.theme_definitions)
    chrome.begin(self,{theme=theme,opacity=.9,
        kicker="FIND YOUR RHYTHM",title="CONTROLS",context=model.context(c.kind)})
    local body=chrome.layer(self,"body",{dx=transition.OFFSET.x,dy=transition.OFFSET.y})
    self.into=body.node
    table_.frame(self);table_.tips(self)
    buttons.back(self,BACK.x,chrome.bar_y,BACK.w,"BACK","help_back")
    self.into=nil
    self.cols={keyboard=table_.column(self,"keyboard"),gamepad=table_.column(self,"gamepad")}
    local unmapped=state.controller_error
    if unmapped then self.status=banner.build(self,chrome.col,STATUS.y,STATUS.w,"warning",status.device_error(unmapped)) end
    chrome.finish(self,model.HELP,nil,{error=false})
end
function M.update(self,dt)
    local c=self.carry
    local kind=view.input_kind(self)
    if kind~=c.kind then c.kind_from=c.kind;c.kind=kind;c.kind_at=self.time;gui.set_text(self.context[1],model.context(kind)[1]) end
    -- A device change crossfades: alpha dips to zero, the columns swap places at the midpoint, alpha returns.
    local use,mul=model.layout(kind),1
    if c.kind_at then
        local p=motion.seg(self.time-c.kind_at,0,transition.SWAP*1.6)
        local a,flipped=model.swap(p)
        mul=a
        if not flipped then use=model.layout(c.kind_from) end
        if p>=1 then c.kind_at=nil end
    end
    for device,layer in pairs(self.cols) do
        local built=device=="gamepad" and 1 or 0
        local slot=use.first==device and 0 or 1
        layer.x=(slot-built)*table_.pitch
        layer.a=use.alpha[device]*mul
        local on=use.active==device
        gui.set_enabled(layer.chip.box,on);gui.set_enabled(layer.chip.text,on)
    end
    if self.status then banner.update(self.status,self.time) end
    chrome.update(self,dt)
end
function M.action(self,name,action)
    if view.move(self,name) then return end
    if name=="confirm" then view.send(view.target(self,action))
    elseif name=="back" then view.send("help_back") end
end
return M
