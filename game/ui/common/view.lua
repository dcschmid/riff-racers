-- Small native GUI construction helpers, all coordinates in a 1280 x 720 canvas.
local motion=require "game.ui.common.motion"
local M={white={.95,.96,1,1},muted={.7,.74,.85,1},accent={.49,.85,1,1},ink={.035,.045,.09,1}}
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
function M.text(self,x,y,text,size,c,center)
    local node=attach(self,gui.new_text_node(vmath.vector3(),text),x,y)
    gui.set_font(node,size and size>30 and "display" or "label")
    local base=size and size>30 and 56 or 22
    gui.set_scale(node,vmath.vector3((size or 22)/base,(size or 22)/base,1))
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
    if error then M.text(self,70,52,error,16,M.accent) end
end
function M.device(self,device)
    self.device=device
    if self.footer and not self.footer_extra then gui.set_text(self.footer,prompt(device)) end
    if self.on_device then self.on_device(self,device) end
end
-- opts.disabled: shown dimmed, focusable, never returns a command. Optional look: h (54), size (28), pad (24),
-- dy label y offset, marker=false (no ">" prefix), nudge=false (no focus shift), palette={box,label={idle,focus},bar};
-- nodes that must follow a nudge (a card's dot, caption, value) are registered with M.extra(button,node,x,y).
function M.button(self,x,y,w,label,command,opts)
    opts=opts or {}
    local h,pad,dy=opts.h or 54,opts.pad or 24,opts.dy or 0
    local button={box=M.box(self,x+w/2,y,w,h,{.1,.13,.21,.9}),bar=M.box(self,x+3,y,6,h,opts.palette and opts.palette.bar or self.accent),
        label=M.text(self,x+pad,y+dy,label,opts.size or 28),command=command,bx=x,by=y,bw=w,bh=h,pad=pad,dy=dy,k=0,
        disabled=opts.disabled or nil,marker=opts.marker,nudge=opts.nudge,palette=opts.palette,extra={}}
    self.buttons[#self.buttons+1]=button
    return button
end
function M.extra(button,node,x,y) button.extra[#button.extra+1]={node=node,x=x,y=y};return node end
local function lerp_color(a,b,k) return vmath.vector4(a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k,a[3]+(b[3]-a[3])*k,(a[4] or 1)+((b[4] or 1)-(a[4] or 1))*k) end
local STYLE={box={{.07,.09,.15,.86},{.2,.29,.43,1}},label={M.muted,M.white},
    off_box={{.06,.07,.11,.8},{.11,.13,.19,.95}},off_label={{.4,.44,.54,1},{.5,.54,.64,1}},off_bar={.4,.44,.54,1}}
-- Applies the look for each button's easing value b.k (0 = idle, 1 = focused); animate_buttons moves it.
local function style(self)
    for _,b in ipairs(self.buttons) do
        local off,pal=b.disabled,b.palette
        local box=off and STYLE.off_box or pal and pal.box or STYLE.box
        local label=off and STYLE.off_label or pal and pal.label or STYLE.label
        gui.set_color(b.box,lerp_color(box[1],box[2],b.k))
        gui.set_color(b.label,not off and require("game.core.preferences.runtime").get("accessibility.high_contrast") and color(M.white) or lerp_color(label[1],label[2],b.k))
        gui.set_enabled(b.bar,b.k>.02)
        if off then gui.set_color(b.bar,color(STYLE.off_bar)) end
        if self.animated then
            local nudge=b.nudge==false and 0 or 8*b.k
            gui.set_size(b.bar,vmath.vector3(6*b.k,b.bh,0))
            gui.set_position(b.box,vmath.vector3(b.bx+b.bw/2+nudge-640,b.by-360,0))
            gui.set_position(b.bar,vmath.vector3(b.bx+3+nudge-640,b.by-360,0))
            gui.set_position(b.label,vmath.vector3(b.bx+b.pad+nudge-640,b.by+b.dy-360,0))
            for _,e in ipairs(b.extra) do gui.set_position(e.node,vmath.vector3(e.x+nudge-640,e.y-360,0)) end
        end
    end
end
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
    for i,b in ipairs(self.buttons) do b.k=motion.damp(b.k,i==self.focus and 1 or 0,dt,tau or .07) end
    style(self)
end
-- custom_footer: the screen draws its own help bar. no_pop: skip the 0.2 s entrance scale.
function M.finish(self,device)
    for _,b in ipairs(self.buttons) do b.text=gui.get_text(b.label) end
    M.focus(self,self.focus)
    if self.animated then for i,b in ipairs(self.buttons) do b.k=i==self.focus and 1 or 0 end;style(self) end
    if not self.custom_footer then M.footer(self,device) end
    if not self.no_pop then
        gui.set_scale(self.root,vmath.vector3(.988,.988,1))
        gui.animate(self.root,"scale",vmath.vector3(1,1,1),gui.EASING_OUTCUBIC,.2)
    end
end
function M.move(self,name)
    if name=="up" or name=="down" then
        M.focus(self,self.focus+(name=="up" and -1 or 1));return true
    end
end
-- Left/right inside buttons [first,last] (no wrap); true when the key belongs to the run, even at its edge.
function M.move_row(self,name,first,last)
    if (name~="left" and name~="right") or self.focus<first or self.focus>last then return end
    local to=self.focus+(name=="left" and -1 or 1);if to>=first and to<=last then M.focus(self,to) end
    return true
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
    if action and action.x then return M.hit(self,action.x,action.y) end
    return M.command(self)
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
        if not silent then require("game.ui.common.audio").play(require("game.ui.common.commands").sound(command)) end
        msg.post("app:/app#controller","ui_command",{command=command})
    end
end
return M
