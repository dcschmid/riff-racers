-- Middle column: what the 3D kart is showing, plus the standing "rewards do not change performance" promise.
-- show(row) sets state.garage_preview (read by ui/showcase/garage_kart.lua while GARAGE is current), the caption under the kart
-- and, on the PROFILE tab, the Player Card: the title and badge as they will appear on the main menu.
local view=require "game.ui.common.view"
local icons=require "game.ui.common.icons"
local controls=require "game.ui.common.controls"
local glow=require "game.ui.common.glow"
local state=require "game.app.state"
local model=require "game.ui.garage.model"
local L=require "game.ui.garage.layout"
local M={}
local S=L.stage
local function centered(self,x,top,text,size,c,width)
    local node=view.text(self,x,top,text,size,c)
    gui.set_pivot(node,gui.PIVOT_N);gui.set_line_break(node,true);gui.set_size(node,vmath.vector3(width/(size/22),size*3,0))
    return node
end
function M.build(self,m)
    local x=S.cx
    -- A soft pool of light under the kart makes it the anchor of the screen (additive, so it only adds light to the stage).
    glow.ensure()
    local a=self.accent
    glow.node(self,"glow",x,S.name_y+16,460,110,{a[1],a[2],a[3],.16},true)
    self.cap={name=view.text(self,x,S.name_y,"",24,view.white,true),sub=view.text(self,x,S.sub_y,"",15,view.muted,true),
        swatch={border=view.box(self,x,S.name_y,26,26,{.9,.93,1,.9}),fill=view.box(self,x,S.name_y,20,20,{1,1,1,1})}}
    centered(self,x,S.note_y,m.helper,15,{.82,.85,.93,1},420)
    if m.fresh then centered(self,x,S.note_y-46,require("game.ui.garage.copy").FRESH,16,self.accent,420) end
    -- Player Card (PROFILE tab only): PLAYER / title / badge.
    local pc={nodes={}}
    local function add(node) pc.nodes[#pc.nodes+1]=node;return node end
    add(view.box(self,x,S.card_y,372,64,{.05,.065,.11,.92}));add(view.box(self,x-184,S.card_y,4,64,self.accent))
    add(view.text(self,x-166,S.card_y+18,"PLAYER",13,self.accent))
    pc.title=add(view.text(self,x-166,S.card_y-6,"",24,view.white))
    pc.badge_name=add(controls.text_right(self,x+172,S.card_y-20,"",15,view.muted))
    local g=view.group(self);gui.set_parent(g,self.into,false)
    local previous=self.into;self.into=g;icons.badge(self,x+151,S.card_y+8,26);self.into=previous
    pc.badge_icon=g
    self.card=pc;self.player_tab=m.tab=="profile"
    M.player(self,nil)
end
-- Player Card contents; pv = previewed look (nil = what is equipped).
function M.player(self,pv)
    local pc=self.card
    local p=model.player(state.settings,pv)
    gui.set_text(pc.title,p.title or "No title");gui.set_text(pc.badge_name,p.badge or "No badge")
    gui.set_color(pc.title,p.title and vmath.vector4(.95,.96,1,1) or vmath.vector4(.55,.6,.72,1))
    gui.set_enabled(pc.badge_icon,p.badge~=nil)
    for _,node in ipairs(pc.nodes) do gui.set_enabled(node,self.player_tab) end
    if not self.player_tab then gui.set_enabled(pc.badge_icon,false) end
end
function M.show(self,row)
    local pv=row.preview
    state.garage_preview={paint=pv.paint,trail=pv.trail,show=true}
    local profile=self.player_tab
    gui.set_enabled(self.cap.name,not profile);gui.set_enabled(self.cap.sub,not profile)
    local sw=self.cap.swatch
    gui.set_enabled(sw.border,false);gui.set_enabled(sw.fill,false)
    if profile then M.player(self,pv);return end
    if row.kind=="challenges" then
        gui.set_text(self.cap.name,"YOUR KART");gui.set_text(self.cap.sub,"AS EQUIPPED")
    else
        gui.set_text(self.cap.name,string.upper(row.name))
        local word=row.state=="locked" and "LOCKED PREVIEW" or row.state=="equipped" and "EQUIPPED" or "PREVIEW"
        gui.set_text(self.cap.sub,row.kind_label.."  -  "..word)
    end
    controls.fit(self.cap.name,380)
    -- Kart colors and trails show their color beside the name, so "what does it look like" is answered by the kart and the swatch.
    if row.color and row.kind~="challenges" then
        local c=row.color
        local sx=S.cx-view.text_width(self.cap.name)/2-24
        gui.set_enabled(sw.border,true);gui.set_enabled(sw.fill,true)
        gui.set_position(sw.border,vmath.vector3(sx-640,S.name_y-360,0));gui.set_position(sw.fill,vmath.vector3(sx-640,S.name_y-360,0))
        gui.set_color(sw.fill,vmath.vector4(c[1],c[2],c[3],1))
    end
end
return M
