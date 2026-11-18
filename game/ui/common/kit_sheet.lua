-- QA sheet of the shared UI kit (UI sprint 2, package 01). Development builds only: the shell registers it as UI_KIT when
-- build_info.is_development(), and the only way in is the probe fixture racing.boot_mode=ui_kit (game/app/ui_kit_probe.lua).
-- It is not a game screen and shows no game content: every component drawn by the real builders, in every state, so focus, disabled,
-- dialog and status looks can be photographed next to each other at any window size and under any world theme.
--   components page: PRIMARY, SECONDARY, SELECTED, DANGER and a DISABLED button (focus walks over all five, the disabled one too),
--                    four banners with the product's own status copy. Confirm on PRIMARY rebuilds the sheet in place (the leak check).
--   dialog page (racing.ui_kit_page=dialog): the confirmation card, NO focused by default.
--   type page (racing.ui_kit_page=type, package 03): the five text sizes as rows of capital H, measured on screenshots.
--   focus page (racing.ui_kit_page=focus, package 02): NORMAL, EXPLAINS (disabled, still focusable so its reason can be read), SKIPPED
--                    (disabled and unfocusable), HIDDEN (not drawn, unfocusable), LAST. The game has no screen with a skipped or hidden
--                    button, so this page is where focus-gamepad-smoke proves on the real engine that focus never rests on them.
local view=require "game.ui.common.view"
local chrome=require "game.ui.common.chrome"
local buttons=require "game.ui.common.buttons"
local banner=require "game.ui.common.banner"
local dialog=require "game.ui.common.dialog"
local status=require "game.ui.common.status"
local theme=require "game.ui.common.theme"
local transition=require "game.ui.common.transition"
local core=require "game.ui.common.tokens"
local state=require "game.app.state"
local content=require "game.content.catalog"
local M={}
local COLUMN={x=70,w=330,y=490,pitch=54}
-- type page: the five shell text sizes (common/tokens.lua type) as rows of capital H, so the rendered glyph height can be measured on a
-- screenshot (tools/validation/layout_probe.py, case `type`). A string of H has no descenders and no overshoot: its ink height is the cap height.
local TYPE_ROWS={{"caption",core.type.caption},{"body",core.type.body},{"button",core.type.button},{"heading",core.type.heading},{"title",core.type.title}}
local GRID={left=70,right=650,w=560,top=205,pitch=74}
local DIALOG={kicker="CONFIRM",title="SAMPLE QUESTION?",lines={"The same card Pause uses.","NO is focused first; Esc, B and Start mean NO."},no="NO",yes="YES"}
local function page() return require("game.core.build_info").dev_config("racing.ui_kit_page","components") end
-- Four banners with the product's own status copy (status.lua, flow.lua): kind, title, optional second line.
local function banners(self)
    local save=status.save
    local rows={
        {"info",save({},false)},{"success",save({},true)},
        {"warning",save({pending=true},false)},{"danger","Settings apply now; saving is unavailable."},
    }
    self.banners={}
    for i,row in ipairs(rows) do
        local x=i%2==1 and GRID.left or GRID.right
        local y=GRID.top-(i>2 and GRID.pitch or 0)
        self.banners[i]=banner.build(self,x,y,GRID.w,row[1],row[2],row[3])
    end
end
-- The hierarchy tokens side by side: the three text roles and the action roles on each of the three surfaces.
local function roles(self)
    for i,name in ipairs({"base","panel","raised"}) do
        local x=440+(i-1)*250
        view.box(self,x+115,380,230,200,core.surface[name])
        view.text(self,x+14,468,name:upper().." SURFACE",18,core.text.disabled)
        view.text(self,x+14,430,"PRIMARY TEXT",22,core.text.primary)
        view.text(self,x+14,396,"SECONDARY TEXT",22,core.text.secondary)
        view.text(self,x+14,362,"DISABLED TEXT",22,core.text.disabled)
        view.text(self,x+14,322,"ACTION",18,core.action.primary)
        view.text(self,x+14,298,"FOCUS",18,core.action.focus)
    end
end
function M.enter(self)
    self.core_style=true
    local world=content.worlds[state.world_index]
    local resolved=theme.resolve(world,nil,self.theme_definitions)
    chrome.begin(self,{theme=resolved,opacity=.9,kicker="DESIGN SYSTEM",title="UI KIT",
        subtitle="QA sheet / development builds only / theme: "..resolved.id})
    local body=chrome.layer(self,"body",{dx=transition.OFFSET.x,dy=transition.OFFSET.y})
    self.into=body.node
    if page()=="dialog" then
        dialog.build(self,DIALOG,"kit_no","kit_yes")
    elseif page()=="type" then
        for i,row in ipairs(TYPE_ROWS) do
            local y=468-(i-1)*64
            view.text(self,70,y,"HHHHHHHH",row[2],core.text.primary)
            view.text(self,520,y,string.format("%s  %d UNITS",row[1]:upper(),row[2]),core.type.caption,core.text.secondary)
        end
        buttons.build(self,COLUMN.x,118,COLUMN.w,"BACK","kit_back",{})
    elseif page()=="focus" then
        local list={{"NORMAL","kit_f1",{primary=true}},{"EXPLAINS","kit_f2",{disabled=true}},{"SKIPPED","kit_f3",{disabled=true,skip=true}},
            {"HIDDEN","kit_f4",{hidden=true}},{"LAST","kit_f5"}}
        for i,item in ipairs(list) do
            buttons.build(self,COLUMN.x,COLUMN.y-(i-1)*COLUMN.pitch,COLUMN.w,item[1],item[2],item[3] or {})
        end
        roles(self)
    else
        local list={{"PRIMARY","kit_primary",{primary=true}},{"SECONDARY","kit_secondary"},{"SELECTED","kit_selected",{selected=true}},
            {"DANGER","kit_danger",{danger=true}},{"DISABLED","kit_disabled",{disabled=true}}}
        for i,item in ipairs(list) do
            buttons.build(self,COLUMN.x,COLUMN.y-(i-1)*COLUMN.pitch,COLUMN.w,item[1],item[2],item[3] or {})
        end
        roles(self)
    end
    if page()=="type" then self.banners={} else banners(self) end
    self.into=nil
    chrome.finish(self)
end
function M.update(self,dt)
    for _,b in ipairs(self.banners) do banner.update(b,self.time) end
    chrome.update(self,dt)
end
function M.action(self,name,action)
    if page()=="dialog" and view.move_row(self,name,1,2) then return end
    if view.move(self,name) then return end
    if name=="confirm" then
        local command=view.target(self,action)
        if command=="kit_primary" then
            -- Rebuild in place: the node count of every rebuild must be the same (tools/validation/ui_kit_probe.py, case leak).
            state.revision=state.revision+1
            require("game.ui.common.audio").play("confirm")
        else view.send(command) end
    end
end
return M
