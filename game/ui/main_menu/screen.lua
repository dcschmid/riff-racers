local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local audio=require "game.ui.common.audio"
local layout=require "game.ui.main_menu.layout"
local panels=require "game.ui.main_menu.panels"
local model=require "game.ui.main_menu.model"
local focus=require "game.ui.common.focus"
local hud=require "game.ui.main_menu.hud"
local ambience=require "game.ui.main_menu.ambience"
local title_hud=require "game.ui.title.hud"
local banner=require "game.ui.common.banner"
local updates=require "game.core.update_check"
local M={}
local LEAVE=.23
-- A command that was sent while this screen is still here was refused by the flow (it keeps the screen and writes state.error): the menu comes back
-- (model.returns) instead of staying faded out and deaf to input, and the flow's message shows in a banner (package 04).
local NOTICE_TTL,NOTICE_W=6,420
function M.layout(self,f)
    self.f=f;self.layout=layout.get(f)
    gui.set_size(self.back,vmath.vector3(f.vw+80,f.vh+80,0))
    gui.set_size(self.scrim,vmath.vector3(640, f.vh+80,0));title_hud.place(self.scrim,f.x0,360)
    gui.set_size(self.floor,vmath.vector3(f.vw+80,68,0));title_hud.place(self.floor,640,f.y0+20)
    hud.layout(self)
end
function M.enter(self,state)
    self.carry.keep_clock=true;self.custom_footer=true;self.no_pop=true;glow.ensure()
    self.ui_theme=require("game.ui.common.theme").resolve(nil,nil,self.theme_definitions)
    self.f=frame.get();self.layout=layout.get(self.f)
    self.back=view.box(self,640,360,1,1,{.012,.017,.05,.16})
    ambience.build(self)
    self.scrim=glow.node(self,"ramp",0,360,640,720,{.012,.018,.048,.7})
    gui.set_pivot(self.scrim,gui.PIVOT_W)
    self.floor=view.box(self,640,20,1,68,{.008,.014,.04,.73})
    -- ALPHA-14: one asynchronous update query per start (itch.io build, setting ON); never blocks the menu, never runs in a race. Development builds can fake a newer version.
    local mock=require("game.core.build_info").dev_config("racing.update_check_mock","")
    local delay=tonumber(require("game.core.build_info").dev_config("racing.update_check_mock_delay","0")) or 0
    if mock~="" and delay>0 and not updates.state.started then updates.mock_due=(updates.mock_due or os.time()+delay) end     -- development: the answer arrives `delay` s later, wherever the player is
    if mock~="" and not updates.mock_due then updates.mock(mock) elseif mock=="" then pcall(function() updates.begin(updates.system_env()) end) end
    panels.build(self,state);hud.build(self,state)
    M.layout(self,self.f);view.finish(self,self.device);M.update(self,0)
end
function M.update(self,dt)
    local f=frame.get()
    if f.rev~=self.f.rev then M.layout(self,f) end
    local c=self.carry
    local leave=c.leave_at and motion.seg(self.time-c.leave_at,0,LEAVE,motion.inquad) or 0
    panels.update(self,dt,leave);hud.update(self,leave)
    ambience.update(self,self.time,1-.45*leave)
    -- REDUCED MOTION shortens the leave to its short fade (motion.seg collapses every window to it), so the command is not held back 230 ms for a slide that is not drawn.
    if c.leave_at and self.time-c.leave_at>=(motion.reduced and motion.REDUCED_FADE or LEAVE) and not c.sent then
        -- Anything in state.error after this point was written by this command.
        local app=require "game.app.state"
        app.error=nil;c.sent=true;c.sent_at=self.time;view.send(c.command,true)
    end
    if c.sent then
        local text=require("game.app.state").error
        if model.returns(self.time-c.sent_at,text~=nil) then M.give_back(self,text) end
    end
    if self.notice then banner.update(self.notice,self.time) end
    if updates.mock_due and os.time()>=updates.mock_due then updates.mock_due=nil;updates.mock(require("game.core.build_info").dev_config("racing.update_check_mock","")) end
    if self.update_banner then banner.update(self.update_banner,self.time) end
    if self.protect_banner then banner.update(self.protect_banner,self.time) end
    -- The answer arrived while this menu is open: rebuild once so the notice appears (an error or "no update" changes nothing on screen, so it rebuilds nothing); the carried focus stays.
    if (updates.notice(updates.target())~=nil)~=(self.update_notice~=nil) and not c.leave_at and not c.confirm then
        local app=require "game.app.state";app.revision=app.revision+1
    end
end
-- The flow kept this screen: undo the leave, tell the player why (the flow's own message, in the shared warning banner) and play the refusal cue.
function M.give_back(self,text)
    local c=self.carry
    c.leave_at,c.sent,c.sent_at,c.command=nil,nil,nil,nil
    require("game.app.state").menu_return=nil
    require("game.core.audio.service").play_ui("disabled")
    if text then
        local l=self.layout
        -- A probe screenshot takes seconds in the nested display, so under racing.menu_probe the banner stays 40 s (development builds only; the log line is the evidence).
        local probing=require("game.core.build_info").dev_config("racing.menu_probe","0")=="1"
        if probing then print("SHELL_MENU_NOTICE "..text) end
        self.notice=banner.build(self,l.right-NOTICE_W-8,l.notice_y,NOTICE_W,"warning","CANNOT CONTINUE",text,{ttl=probing and 40 or NOTICE_TTL})
    end
end
-- Opens or closes the QUIT question: the screen is rebuilt with carry.confirm set (the pause menu swaps its dialog the same way); closing returns the
-- focus to the row that opened it (the opener id is on the focus model's modal stack).
local function ask(self,confirm,focus_to)
    local c=self.carry
    c.confirm,c.focus_to=confirm,focus_to
    local app=require "game.app.state"
    app.revision=app.revision+1
end
function M.action(self,name,action)
    local c=self.carry
    if c.leave_at then return end
    -- A pointer moving over a row focuses it (never activates: that is a click); keys and the pad keep the focus where they put it while the pointer rests.
    if name=="hover" then view.hover(self,action.x,action.y);return end
    if c.confirm then
        if view.move_row(self,name,model.NO,model.YES) or view.move(self,name) then return end
    elseif view.move(self,name) then return
    elseif self.update_first and view.move_row(self,name,self.update_first,self.update_first+1) then return end
    -- The second half of a double tap (YES in the Pause dialog, A on the title) must not choose a row of a menu that has only just appeared.
    if name=="confirm" and view.carried(action) then return end
    local command=name=="confirm" and view.target(self,action) or nil
    local act,arg=model.act(c.confirm,name,command)
    if act=="ask" then
        focus.open(view.context(self),command);audio.play("confirm");ask(self,"quit")
    elseif act=="update" then
        -- VISIT DOWNLOAD PAGE opens the fixed product page and counts as dismissed for this session; LATER dismisses. Either way the card goes and the focus returns to the first row.
        if arg==model.UPDATE_OPEN then audio.play("confirm");updates.open_page(updates.target(),sys.open_url)
        else audio.play("back");updates.dismiss() end
        ask(self,nil,self.first_command)
    elseif act=="close" then
        audio.play("back");ask(self,nil,focus.close(view.context(self)) or "quit")
    elseif act=="leave" then
        c.command=arg;c.leave_at=self.time
        -- Back (to the title) is no choice of a row; a chosen row is where focus returns to when the player comes back to this menu.
        if name=="confirm" then require("game.app.state").menu_return=arg end
        audio.play(require("game.ui.common.commands").sound(arg))
    end
end
return M
