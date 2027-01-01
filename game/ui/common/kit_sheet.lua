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
--   curve page (racing.ui_kit_page=curve, Sprint 6.5 package 6.5.17): one changing text on a bow, in a bowl, on a Bézier path and straight, and a ring
--                    (common/curved_text.lua). NEXT TEXT walks through CURVE_TEXTS in place, CURVES switches every line to straight text and back.
local view=require "game.ui.common.view"
local chrome=require "game.ui.common.chrome"
local buttons=require "game.ui.common.buttons"
local banner=require "game.ui.common.banner"
local dialog=require "game.ui.common.dialog"
local status=require "game.ui.common.status"
local theme=require "game.ui.common.theme"
local curved=require "game.ui.common.curved_text"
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
-- curve page: a title, the longest driver, track and kart names of the game, digits and every special character of the fonts, a name far too long for any
-- curve, a single letter, a line with markup.
local CURVE_TEXTS={"WORLD CHAMPIONSHIP","DANIEL STORMFORGE","CATHEDRAL CIRCUIT","DRUM & BASS KART","1:23.456  +0.789  ● ○ × Ł — •",
    "THE EXTRAORDINARILY LONG NAME OF A GUEST DRIVER AND THE WHOLE BAND","X","<color=#FFC857>GOLD</color> TROPHY"}
local CURVE_X=850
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
local function curve_report(self)
    for _,line in ipairs(self.curves) do
        local plan=line.h.plan
        if line.note then gui.set_text(line.note,string.format("%s: %s %d %%%s",line.name,plan.mode:upper(),math.floor(plan.k*100+.5),plan.reason and " / "..plan.reason or "")) end
        print(string.format("UI_CURVE %s mode=%s k=%.3f reason=%s",line.name,plan.mode,plan.k,plan.reason or "-"))
    end
end
local function curve_page(self)
    self.curve_index,self.curve_on=1,true
    curved.set_enabled(true)
    local text,white,c=CURVE_TEXTS[1],core.text.primary,core.action.primary
    self.curves={}
    local function add(name,h,note_y)
        self.curves[#self.curves+1]={name=name,h=h,note=note_y and view.text(self,CURVE_X,note_y,"",core.type.caption,core.text.secondary,true)}
    end
    add("BOW",curved.arc(self,CURVE_X,520,text,44,c,{radius=420,width=540}),408)
    add("BOWL",curved.arc(self,CURVE_X,310,text,34,white,{radius=-420,width=540}),272)
    add("PATH",curved.path(self,CURVE_X,215,text,34,white,{width=540,knots={{position={-330,-12},out_handle={110,50}},{position={0,0},in_handle={-90,20},out_handle={90,-20}},
        {position={330,12},in_handle={-110,-50}}}}),150)
    add("RING",curved.arc(self,235,318,"RIFFCHARGED RACING  •  METAL WORLD TOUR  •  ",22,c,{radius=88,max_tilt=180,width=330}))
    buttons.build(self,COLUMN.x,COLUMN.y,COLUMN.w,"NEXT TEXT","kit_curve_next",{primary=true})
    buttons.build(self,COLUMN.x,COLUMN.y-COLUMN.pitch,COLUMN.w,"CURVES: ON","kit_curve_switch")
    buttons.build(self,COLUMN.x,COLUMN.y-2*COLUMN.pitch,COLUMN.w,"BACK","kit_back",{})
    curve_report(self)
end
local function curve_action(self,command)
    if command=="kit_curve_next" then
        self.curve_index=self.curve_index%#CURVE_TEXTS+1
        for _,line in ipairs(self.curves) do if line.name~="RING" then line.h.set(CURVE_TEXTS[self.curve_index]) end end
    elseif command=="kit_curve_switch" then
        self.curve_on=not self.curve_on
        curved.set_enabled(self.curve_on)
        for _,line in ipairs(self.curves) do line.h.refresh() end
        gui.set_text(self.buttons[2].label,self.curve_on and "CURVES: ON" or "CURVES: OFF")
    else return false end
    require("game.ui.common.audio").play("confirm")
    curve_report(self)
    if require("game.core.build_info").dev_config("racing.layout_audit","0")=="1" then
        require("game.ui.common.layout_audit").report("UI_KIT:"..self.curve_index..(self.curve_on and "on" or "off"),self.nodes,{buttons=self.buttons})
    end
    return true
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
    elseif page()=="curve" then
        curve_page(self)
    else
        local list={{"PRIMARY","kit_primary",{primary=true}},{"SECONDARY","kit_secondary"},{"SELECTED","kit_selected",{selected=true}},
            {"DANGER","kit_danger",{danger=true}},{"DISABLED","kit_disabled",{disabled=true}}}
        for i,item in ipairs(list) do
            buttons.build(self,COLUMN.x,COLUMN.y-(i-1)*COLUMN.pitch,COLUMN.w,item[1],item[2],item[3] or {})
        end
        roles(self)
    end
    if page()=="type" or page()=="curve" then self.banners={} else banners(self) end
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
        elseif not (self.curves and curve_action(self,command)) then view.send(command) end
    end
end
return M
