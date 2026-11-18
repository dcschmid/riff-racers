-- Shared art direction for championship selection and the personal trophy room.
-- All scoring, profile state and input ownership stay with their existing modules.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local surface=require "game.ui.common.setup.surface"
local glow=require "game.ui.common.glow"
local frame=require "game.ui.common.frame"
local hud=require "game.ui.title.hud"
local M={white={.96,.97,1},muted={.64,.70,.83},cyan={.15,.88,1},gold={1,.79,.39},ink={.018,.024,.061}}
M.text=skin.text;M.display=skin.display
function M.art(self,x,y,w,h,id,alpha)
    local head=id:match("^(.-)_head$")
    local driver=head or id
    if head and not require("game.content.racers").drivers[head] then
        -- A driver who is saved in a series but no longer in the game (a roster change): there is no portrait to play (play_flipbook would raise
        -- "Animation ... invalid"), so the neutral tile with a dash stands in. It claims nothing about the driver (unlike "3D PENDING").
        local n=view.box(self,x,y,w,h,{.06,.09,.16,alpha or 1})
        surface.apply(n,"panel");gui.set_color(n,vmath.vector4(1,1,1,alpha or 1))
        local label=M.text(self,x,y,"—",w>=70 and 24 or 18,M.muted)
        gui.set_pivot(label,gui.PIVOT_CENTER)
        return n
    end
    if require("game.content.racers").drivers[driver] and not require("game.ui.presentation.catalog")[driver] then
        if require("game.ui.presentation.concept")[driver] then
            local n=view.box(self,x,y,w,h,{1,1,1,alpha or 1});gui.set_texture(n,"concept_art");gui.play_flipbook(n,id);return n
        end
        local n=view.box(self,x,y,w,h,{.06,.09,.16,alpha or 1})
        surface.apply(n,"panel");gui.set_color(n,vmath.vector4(1,1,1,alpha or 1))
        local label=M.text(self,x,y,w>=70 and "3D PENDING" or "—",w>=70 and 11 or 14,M.muted)
        gui.set_pivot(label,gui.PIVOT_CENTER)
        return n
    end
    local n=view.box(self,x,y,w,h,{1,1,1,alpha or 1})
    gui.set_texture(n,"career_art");gui.play_flipbook(n,id);return n
end
function M.panel(self,x,y,w,h,kind)
    local n=view.box(self,x+w/2,y,w,h,{1,1,1,1});surface.apply(n,kind or "panel");return n
end
function M.shade(self,x,y,w,h,vertical)
    local n=glow.node(self,"ramp",x,y,vertical and h or w,vertical and w or h,{.012,.016,.042,.97})
    if vertical then gui.set_rotation(n,vmath.vector3(0,0,90)) end
    return n
end
function M.preview(self,x,y,w,h,texture,atlas)
    local clip=view.box(self,x+w/2,y,w,h,{1,1,1,1})
    gui.set_clipping_mode(clip,gui.CLIPPING_MODE_STENCIL);gui.set_clipping_visible(clip,false)
    local into=self.into;self.into=clip
    local image=view.box(self,640,360,math.max(w,h*16/9),math.max(h,w*9/16),{1,1,1,1})
    gui.set_texture(image,atlas or "previews");gui.play_flipbook(image,texture)
    self.into=into
    return image
end
function M.world(self,w,x,y,width,height)
    if w.presentation_art then return M.preview(self,x,y,width,height,w.presentation_art,"career_art") end
    return M.preview(self,x,y,width,height,require("game.content.catalog").track(w.track_ids[1]).texture)
end
function M.button(self,x,y,w,label,command,primary,o)
    o=o or {};o.primary=primary;o.h=o.h or 48;o.size=o.size or 23;o.nudge=false
    return skin.button(self,x,y,w,label,command,o)
end
function M.begin(self,kicker,title,world)
    glow.ensure();surface.ensure();self.f=frame.get()
    self.carry.keep_clock=true;self.animated=true;self.no_pop=true;self.custom_footer=true
    self.ui_theme=require("game.ui.common.theme").resolve(world,nil,self.theme_definitions);self.accent=self.ui_theme.accent_text or M.cyan
    local state=require "game.app.state"
    self.live_preview=state.current=="CHAMPIONSHIP_SETUP" and state.champ_step=="setup" or state.current=="CAREER" and state.career_trophy
    view.background(self,self.live_preview and 0 or .98,{.035,.043,.086},nil,true)
    if self.live_preview then
        if state.current=="CAREER" then view.box(self,817,360,846,720,{.018,.025,.061,.98})
        else view.box(self,357,360,774,720,{.018,.025,.061,.97}) end
        view.box(self,640,639,1280,162,{.018,.025,.061,.98})
        view.box(self,640,115,1280,230,{.018,.025,.061,.98})
    end
    local world_data=world and require("game.core.championship.worlds").get(world)
    if world_data and world_data.presentation_art and not self.live_preview then
        self.background_art=M.art(self,640,360,math.max(self.f.vw,self.f.vh*16/9),math.max(self.f.vh,self.f.vw*9/16),world_data.presentation_art,.20)
    end
    self.haze={glow.node(self,"glow",1110,470,860,750,{.25,.14,.68,self.live_preview and .07 or .45},true),
        glow.node(self,"glow",210,230,720,570,{.03,.43,.65,.24},true)}
    for i=1,3 do
        local n=view.box(self,870+i*110,360,1,930,{.29,.39,.68,.09});gui.set_rotation(n,vmath.vector3(0,0,-26))
    end
    skin.text(self,60,676,kicker,18,M.cyan)
    skin.display(self,57,624,title,53,M.white,1120)
    view.box(self,100,585,80,3,M.cyan);view.box(self,162,585,36,3,{1,.32,.46,1})
end
function M.finish(self,words)
    self.footer_extra=words or "ARROWS / D-PAD   BROWSE     ENTER / A   SELECT     ESC / B   BACK"
    self.footer=M.text(self,60,30,self.footer_extra,18,M.muted)
    local state=require "game.app.state"
    if state.controller_error then
        local notice=M.text(self,1220,52,"Controller setup needed / Settings > Controls",18,M.gold)
        gui.set_pivot(notice,gui.PIVOT_E)
    end
    if state.error then skin.text(self,60,704,state.error,18,{1,.56,.37},1150) end
    view.finish(self,self.device);skin.update(self,0)
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        local actions={};for _,b in ipairs(self.buttons) do actions[#actions+1]=b.command end
        print("SHELL_CHAMP_ACTIONS "..table.concat(actions,"|"))
    end
end
function M.update(self,dt)
    local f=frame.get();if f.rev~=self.f.rev then
        self.f=f;view.layout_background(self,f)
        if self.background_art then gui.set_size(self.background_art,vmath.vector3(math.max(f.vw,f.vh*16/9),math.max(f.vh,f.vw*9/16),0)) end
    end
    skin.update(self,dt or 0)
    local reduced=require("game.ui.common.calm")()
    local t=reduced and 0 or self.time or 0
    for i,n in ipairs(self.haze or {}) do
        local p=gui.get_position(n);p.y=(i==1 and 110 or -130)+math.sin(t*.25+i)*5;gui.set_position(n,p)
    end
end
return M
