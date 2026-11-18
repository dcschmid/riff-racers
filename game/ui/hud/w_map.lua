-- The mini-map (cluster MM, right edge, vertical middle; left edge until UI sprint 2, package 09, when the line audit found it under the road ahead in 8 % of the frames): the track as a continuous ribbon (a dark under-stroke with a light core, so
-- it reads over any sky), the start line, every rival as a round dot and the player as a ring with a pulsing halo in the world
-- accent. North-up and static: the map never rotates, so it never competes with the chase view. The outline is sampled once per
-- track (game.ui.hud.present `map`); only the kart dots move. Local origin: the cluster anchor (right edge, vertical middle), y up.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local present=require "game.ui.hud.present"
local calm=require "game.ui.common.calm"
local M={}
local CX=-86                                   -- map centre inside the cluster (left of the anchor at the right edge)
local atan2=math.atan2 or function(y,x) return math.atan(y,x) end
function M.build(scene,g)
    local w={last={},under={},core={},rivals={},rival_rims={}}
    w.pool=ui.shape(scene,g,"soft",CX,0,180,166,{pivot=gui.PIVOT_CENTER});ui.tint(w.pool,tokens.scrim,.3)
    for i=1,present.MAP.dots do w.under[i]=ui.box(scene,g,CX,0,6,7.5,{pivot=gui.PIVOT_CENTER});ui.tint(w.under[i],tokens.scrim,.82) end
    for i=1,present.MAP.dots do w.core[i]=ui.box(scene,g,CX,0,6,3.6,{pivot=gui.PIVOT_CENTER});ui.tint(w.core[i],tokens.white,.95) end
    w.start=ui.box(scene,g,CX,0,4,16,{pivot=gui.PIVOT_CENTER})
    for i=1,12 do
        w.rival_rims[i]=ui.shape(scene,g,"disc",CX,0,14,14,{pivot=gui.PIVOT_CENTER});ui.tint(w.rival_rims[i],tokens.scrim,.9)
        w.rivals[i]=ui.shape(scene,g,"disc",CX,0,9,9,{pivot=gui.PIVOT_CENTER});ui.tint(w.rivals[i],tokens.warm)
    end
    w.halo=ui.shape(scene,g,"halo",CX,0,52,52,{pivot=gui.PIVOT_CENTER,add=true})
    w.rim=ui.shape(scene,g,"disc",CX,0,22,22,{pivot=gui.PIVOT_CENTER});ui.tint(w.rim,tokens.scrim,.92)
    w.ring=ui.shape(scene,g,"ring",CX,0,26,26,{pivot=gui.PIVOT_CENTER})
    w.me=ui.shape(scene,g,"disc",CX,0,11,11,{pivot=gui.PIVOT_CENTER});ui.tint(w.me,tokens.white)
    M.hide(w)
    return w
end
local function singles(w) return {w.pool,w.start,w.halo,w.rim,w.ring,w.me} end
function M.hide(w)
    for _,n in ipairs(singles(w)) do ui.show(n,false) end
    for _,list in ipairs({w.under,w.core,w.rivals,w.rival_rims}) do for _,n in ipairs(list) do ui.show(n,false) end end
end
function M.apply(w,v,t)
    local map,last=v.map,w.last
    if not map or not map.show then if last.shown then last.shown=false;last.key=nil;M.hide(w) end return end
    if not last.shown then
        last.shown=true
        for _,n in ipairs(singles(w)) do ui.show(n,true) end
    end
    ui.tint(w.start,v.accent);ui.tint(w.ring,v.accent)
    ui.tint(w.halo,v.accent,.5+(calm.flashes() and 0 or .25*math.sin((t or 0)*5)))
    if last.key~=map.key then
        last.key=map.key
        local n=#map.points
        for i=1,#w.core do
            local p,q=map.points[i],map.points[i%n+1]
            ui.show(w.under[i],p~=nil);ui.show(w.core[i],p~=nil)
            if p and q then
                local dx,dy=q.x-p.x,q.y-p.y
                local len=math.sqrt(dx*dx+dy*dy)
                local angle=math.deg(atan2(dy,dx))
                for _,list in ipairs({w.under,w.core}) do
                    local seg=list[i]
                    ui.at(seg,CX+(p.x+q.x)/2,(p.y+q.y)/2)
                    ui.size(seg,len+(list==w.under and 3 or 1.6),list==w.under and 7.5 or 3.6)
                    ui.rotate(seg,angle)
                end
            end
        end
        local s,s2=map.points[1],map.points[2]
        if s and s2 then
            ui.at(w.start,CX+s.x,s.y)
            ui.rotate(w.start,math.deg(atan2(s2.y-s.y,s2.x-s.x)))      -- the bar lies across the road: it is 4 wide along it
        end
    end
    local used=0
    for _,d in ipairs(map.dots) do
        if d.me then
            for _,n in ipairs({w.halo,w.rim,w.ring,w.me}) do ui.at(n,CX+d.x,d.y) end
        else
            used=used+1
            local n,rim=w.rivals[used],w.rival_rims[used]
            if n then ui.show(n,true);ui.show(rim,true);ui.at(n,CX+d.x,d.y);ui.at(rim,CX+d.x,d.y) end
        end
    end
    for i=used+1,#w.rivals do ui.show(w.rivals[i],false);ui.show(w.rival_rims[i],false) end
end
return M
