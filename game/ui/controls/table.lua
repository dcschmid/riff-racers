-- Geometry and builders for the Controls table (1280 x 720 canvas): a label column and two device columns whose
-- contents live in their own animated layers, so the active device can lead without rebuilding anything.
local view=require "game.ui.common.view"
local chrome=require "game.ui.common.chrome"
local widgets=require "game.ui.common.widgets"
local glyphs=require "game.ui.common.glyphs"
local transition=require "game.ui.common.transition"
local core=require "game.ui.common.tokens"
local model=require "game.ui.controls.model"
local M={slot={keyboard=262,gamepad=756},w=480,pitch=494,top=546,bottom=152,head_y=528,row_y=484,row_pitch=40,label_x=94}
-- Static frame, stripes and row labels (the `body` layer).
function M.frame(self)
    local cy=(M.top+M.bottom)/2
    view.box(self,160,cy,180,M.top-M.bottom,core.fill.glass)
    for _,x in pairs(M.slot) do view.box(self,x+M.w/2,cy,M.w,M.top-M.bottom,core.fill.glass) end
    for i,row in ipairs(model.ROWS) do
        local y=M.row_y-(i-1)*M.row_pitch
        if i%2==1 then view.box(self,653,y,1166,36,{1,1,1,.035}) end
        view.text(self,M.label_x,y,row.label,22,view.white)
    end
end
-- One device column: header, "in use" chip, accent line and every row's cell. Built at the device's own slot.
function M.column(self,device)
    local layer=chrome.layer(self,device,{delay=transition.PANEL_DELAY,dx=transition.PANEL_DX})
    self.into=layer.node
    local x=M.slot[device]
    view.box(self,x+M.w/2,M.top-1.5,M.w,3,self.accent)
    local title=view.text(self,x+20,M.head_y,model.COLUMN_TITLE[device],18,self.accent)
    local chip=widgets.chip(self,x+32+view.text_width(title),M.head_y,"IN USE",self.accent)
    for i,row in ipairs(model.rows(require("game.app.state").settings)) do glyphs.row(self,x+20,M.row_y-(i-1)*M.row_pitch,row[device]) end
    if device=="gamepad" then view.text(self,x+20,M.bottom+14,model.LEGEND,18,view.muted) end
    self.into=nil
    layer.chip=chip
    return layer
end
-- Gameplay tip strip along the bottom, left of BACK (the `body` layer).
function M.tips(self)
    view.box(self,580,112,1020,54,core.fill.strip)
    view.box(self,70+core.line.edge/2,112,core.line.edge,54,self.accent)
    view.text(self,94,128,"GAMEPLAY TIP",18,self.accent)
    view.text(self,94,104,model.TIPS[1],18,view.muted)
    view.text(self,590,104,model.TIPS[2],18,view.muted)
end
return M
