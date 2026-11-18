-- Small native GUI construction helpers, all coordinates in a 1280 x 720 canvas.
local motion=require "game.ui.common.motion"
local focus=require "game.ui.common.focus"
local palette=require("game.ui.common.tokens").view
local M={white=palette.white,muted=palette.muted,accent=palette.accent,ink=palette.ink}
local function color(c) return vmath.vector4(c[1],c[2],c[3],c[4] or 1) end
-- Nodes attach to the active group (self.into) when one is set, otherwise to the root.
local function attach(self,node,x,y)
    gui.set_parent(node,self.into or self.root,false);gui.set_position(node,vmath.vector3(x-640,y-360,0))
    if self.into then gui.set_inherit_alpha(node,true) end
    self.nodes[#self.nodes+1]=node
    return node
end
function M.new()
    local root=gui.new_box_node(vmath.vector3(640,360,0),vmath.vector3(0,0,0))
    gui.set_adjust_mode(root,gui.ADJUST_FIT)
    return {root=root,nodes={},buttons={},focus=1,accent=M.accent}
end
-- Size-0 container at the canvas centre so children keep canvas coordinates. Set self.into=group
-- while building, then clear it. Fading/sliding the group moves all its children; alpha is inherited.
function M.group(self)
    local g=gui.new_box_node(vmath.vector3(),vmath.vector3(0,0,0))
    gui.set_parent(g,self.root,false);gui.set_position(g,vmath.vector3(0,0,0))
    gui.set_inherit_alpha(g,true);gui.set_color(g,vmath.vector4(1,1,1,1))
    self.nodes[#self.nodes+1]=g
    return g
end
function M.box(self,x,y,w,h,c)
    local node=attach(self,gui.new_box_node(vmath.vector3(),vmath.vector3(w,h,0)),x,y)
    gui.set_color(node,color(c or M.ink));return node
end
-- Sizes are canvas units; anything below core.type.min is raised to it so no shell label is smaller than 18 px
-- at the 1280-wide reference (Steam Deck). Decorative-only exceptions do not exist.
local MIN_TEXT=require("game.ui.common.tokens").type.min
function M.text(self,x,y,text,size,c,center)
    local node=attach(self,gui.new_text_node(vmath.vector3(),text),x,y)
    size=math.max(size or 22,MIN_TEXT)
    gui.set_font(node,size>30 and "display" or "label")
    local base=size>30 and 56 or 22
    gui.set_scale(node,vmath.vector3(size/base,size/base,1))
    gui.set_pivot(node,center and gui.PIVOT_CENTER or gui.PIVOT_W)
    gui.set_color(node,color(c or M.white));gui.set_outline(node,vmath.vector4(.02,.025,.06,.65))
    return node
end
-- Width in canvas units of a text node's current string (distance-field font metrics are unscaled).
function M.text_width(node,scale)
    local metrics=resource.get_text_metrics(gui.get_font_resource(gui.get_font(node)),gui.get_text(node))
    return metrics.width*(scale or gui.get_scale(node).x)
end
function M.image(self,x,y,w,h,texture)
    local node=M.box(self,x,y,w,h,M.white)
    gui.set_texture(node,"previews");gui.play_flipbook(node,texture);return node
end
-- bleed: size the dim layer and bottom band to the real window (frame bounds) instead of the 1280 x 720
-- canvas; M.layout_background re-applies them when the window changes.
function M.background(self,opacity,tint,motif,bleed)
    tint=tint or {.024,.032,.07}
    local back=M.box(self,640,360,1280,720,{tint[1],tint[2],tint[3],opacity or .94})
    -- Quiet racing lines; neutral colors belong to the shell, accents belong to worlds.
    for i=1,4 do
        local n=M.box(self,960+i*70,390,2,850,{.22,.32,.5,.12})
        gui.set_rotation(n,vmath.vector3(0,0,-23))
    end
    local band=M.box(self,640,30,1280,60,{.022,.028,.055,.94})
    if bleed then self.backdrop={back=back,band=band};M.layout_background(self,require("game.ui.common.frame").get()) end
    if motif=="stage" or motif=="waveform" then
        self.eq={}   -- recorded so a screen may animate the bars (controls.eq_update)
        for i=1,22 do local c=self.accent;local h=8+math.abs(math.sin(i*.55))*42;self.eq[i]={node=M.box(self,795+i*18,638,3,h,{c[1],c[2],c[3],.18}),h=h} end
    end
    return back
end
function M.layout_background(self,f)
    local b=self.backdrop
    if not b then return end
    gui.set_size(b.back,vmath.vector3(f.vw+80,f.vh+80,0))
    gui.set_size(b.band,vmath.vector3(f.vw+80,60,0));gui.set_position(b.band,vmath.vector3(0,f.y0+30-360,0))
end
function M.header(self,kicker,title,subtitle)
    M.text(self,70,660,kicker,18,self.accent)
    M.text(self,68,609,title,48)
    M.box(self,145,566,150,3,self.accent)
    if subtitle then M.text(self,70,535,subtitle,22,M.muted) end
end
local function prompt(device)
    return device=="gamepad" and "D-PAD / STICK   NAVIGATE     CONFIRM     BACK" or "ARROWS / WASD   MOVE     ENTER   CONFIRM     ESC   BACK"
end
function M.footer(self,device,extra)
    self.footer_extra=extra;self.footer=M.text(self,70,30,extra or prompt(device),18,M.muted)
    local error=require("game.app.state").controller_error
    if error then M.text(self,70,52,require("game.ui.common.status").device_error(error),18,M.accent) end
end
function M.device(self,device)
    self.device=device
    if self.footer and not self.footer_extra then gui.set_text(self.footer,prompt(device)) end
    if self.on_device then self.on_device(self,device) end
end
-- opts.disabled: shown dimmed, focusable (so the player can read why), never returns a command; opts.skip=true makes a disabled button
-- unfocusable too, opts.hidden=true makes any button unfocusable (focus.lua owns the rules). Optional look: h (54), size (28), pad (24),
-- dy label y offset, marker=false (no ">" prefix), nudge=false (no focus shift), palette={box,label={idle,focus},bar};
-- nodes that must follow a nudge (a card's dot, caption, value) are registered with M.extra(button,node,x,y).
function M.button(self,x,y,w,label,command,opts)
    opts=opts or {}
    local h,pad,dy=opts.h or 54,opts.pad or 24,opts.dy or 0
    local button={box=M.box(self,x+w/2,y,w,h,{.1,.13,.21,.9}),bar=M.box(self,x+3,y,6,h,opts.palette and opts.palette.bar or self.accent),
        label=M.text(self,x+pad,y+dy,label,opts.size or 28),command=command,bx=x,by=y,bw=w,bh=h,pad=pad,dy=dy,k=0,
        disabled=opts.disabled or nil,hidden=opts.hidden or nil,skip=opts.skip or nil,
        marker=opts.marker,nudge=opts.nudge,palette=opts.palette,extra={},contrast_label=opts.contrast_label}
    self.buttons[#self.buttons+1]=button
    if button.hidden then for _,node in ipairs({button.box,button.bar,button.label}) do gui.set_enabled(node,false) end end
    return button
end
function M.extra(button,node,x,y) button.extra[#button.extra+1]={node=node,x=x,y=y};return node end
local style=require("game.ui.common.button_style").apply

function M.focus(self,index)
    self.focus=(index-1)%math.max(1,#self.buttons)+1
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_FOCUS "..require("game.app.state").current.." "..self.focus) end
    for i,b in ipairs(self.buttons) do
        local selected=i==self.focus
        if not self.animated then b.k=selected and 1 or 0 end
        gui.set_text(b.label,(selected and b.marker~=false and ">  " or "")..b.text)
    end
    style(self)
end
-- Eases the focus highlight and a small nudge; call from a screen's update (self.animated = true).
function M.animate_buttons(self,dt,tau)
    for i,b in ipairs(self.buttons) do b.k=motion.damp(b.k,i==self.focus and 1 or 0,dt,tau or require("game.ui.common.tokens").motion.focus) end
    style(self)
end
-- custom_footer: the screen draws its own help bar. no_pop: skip the 0.2 s entrance scale.
function M.finish(self,device)
    for _,b in ipairs(self.buttons) do b.text=gui.get_text(b.label) end
    -- A carried or default focus never rests on a button that cannot take it (hidden, or disabled and skipped).
    local items=M.items(self)
    local at=(self.focus-1)%math.max(1,#items)+1
    if items[at] and not focus.focusable(items[at]) then at=focus.nearest(items,at) or at end
    M.focus(self,at)
    if self.animated then for i,b in ipairs(self.buttons) do b.k=i==self.focus and 1 or 0 end;style(self) end
    if not self.custom_footer then M.footer(self,device) end
    if not self.no_pop and not motion.reduced then
        gui.set_scale(self.root,vmath.vector3(.988,.988,1))
        gui.animate(self.root,"scale",vmath.vector3(1,1,1),gui.EASING_OUTCUBIC,.2)
    end
end
-- The buttons as focus items (focus.lua): a disabled button explains itself (stays focusable) unless it was built with skip=true.
function M.items(self)
    local items={}
    for i,b in ipairs(self.buttons) do items[i]={id=b.command,disabled=b.disabled,hidden=b.hidden,explain=not b.skip} end
    return items
end
-- Up/down with wrap over the buttons that can take focus; true when the key was a vertical move.
function M.move(self,name)
    if name=="up" or name=="down" then
        local to=focus.step(M.items(self),self.focus,name=="up" and -1 or 1)
        if to then M.focus(self,to) end
        return true
    end
end
-- Left/right inside buttons [first,last] (no wrap); true when the key belongs to the run, even at its edge.
function M.move_row(self,name,first,last)
    if name~="left" and name~="right" then return end
    local to=focus.row(M.items(self),self.focus,name=="left" and -1 or 1,first,last)
    if not to then return end
    if to~=self.focus then M.focus(self,to) end
    return true
end
-- What outlives one build of a screen: the modal stack (focus.lua). It lives in carry, so a same-screen rebuild keeps it.
function M.context(self)
    local c=self.carry
    c.focus_ctx=c.focus_ctx or focus.new()
    return c.focus_ctx
end
-- True when this Confirm is the second half of a double tap (nav field `double`, set by the router) and the screen was entered a moment ago: the
-- tap that brought the player here must not also choose something on a screen they have not seen yet. Mouse clicks are never judged this way.
function M.carried(action)
    if not (action and action.double) then return false end
    return focus.carried(true,require("game.app.state").entered_at,require("game.core.input.devices").clock())
end
-- The pointer moved to (x,y): the focus follows it onto the button under it (focus.hover), without choosing. True when the focus moved.
function M.hover(self,x,y)
    if not x or not y then return end
    for i,b in ipairs(self.buttons) do
        if not b.hidden and gui.pick_node(b.box,x,y) then
            local to=focus.hover(M.items(self),self.focus,i)
            if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print(string.format("SHELL_HOVER %d %d row %d focus %d -> %s",x,y,i,self.focus,tostring(to))) end
            if to then M.focus(self,to);return true end
            return
        end
    end
end
-- Both return nil, "disabled" for a disabled button so a screen can give feedback instead of acting.
function M.hit(self,x,y)
    if not x or not y then return end
    for i,b in ipairs(self.buttons) do
        if gui.pick_node(b.box,x,y) then M.focus(self,i);if b.disabled then return nil,"disabled" end;return b.command end
    end
end
function M.command(self)
    local b=self.buttons[self.focus]
    if b and b.disabled then return nil,"disabled" end
    return b and b.command
end
-- Confirm target: a click counts only on a button (never falls back to the focused one); keys/pad use focus.
function M.target(self,action)
    local command,why
    if action and action.x then command,why=M.hit(self,action.x,action.y) else command,why=M.command(self) end
    return require("game.ui.common.feedback").activate(self,command,why)
end
function M.delete(self) gui.delete_node(self.root) end
-- Which input words a prompt should use: "keyboard", "gamepad", or "both" while the active device
-- is not known yet and a controller is connected. Re-reads devices.pads (keyed by 0-based index).
function M.input_kind(self)
    if self.device=="gamepad" then return "gamepad" end
    if self.device=="keyboard" then return "keyboard" end
    for _,pad in pairs(require("game.core.input.devices").pads) do
        if pad.connected and not pad.unknown then return "both" end
    end
    return "keyboard"
end
function M.send(command,silent)
    if command then
        if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_SEND "..command) end
        if not silent then require("game.ui.common.audio").play(require("game.ui.common.commands").sound(command)) end
        msg.post("app:/app#controller","ui_command",{command=command})
    end
end
return M
