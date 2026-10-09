local M={}
local white=vmath.vector4(.96,.96,1,1);local accent=vmath.vector4(.4,.85,1,1)
local function node(x,y,anchor,size,pivot)
    local n=gui.new_text_node(vmath.vector3(x,y,0),"");gui.set_font(n,"label")
    gui.set_scale(n,vmath.vector3(size/22,size/22,1));gui.set_color(n,white)
    gui.set_outline(n,vmath.vector4(.015,.02,.035,.9));gui.set_pivot(n,pivot or gui.PIVOT_W)
    gui.set_adjust_mode(n,gui.ADJUST_FIT);gui.set_yanchor(n,anchor)
    gui.set_xanchor(n,x<100 and gui.ANCHOR_LEFT or x>1180 and gui.ANCHOR_RIGHT or gui.ANCHOR_NONE)
    return n
end
function M.new()
    local h={players={},nodes={}}
    for i=1,2 do
        local top=i==1 and 696 or 336;local anchor=i==1 and gui.ANCHOR_TOP or gui.ANCHOR_NONE
        local p={stats=node(28,top,anchor,25),score=node(28,top-30,anchor,19),energy=node(28,top-56,anchor,18),
            feedback=node(28,top-81,anchor,17),speed=node(1252,top,anchor,27,gui.PIVOT_E),
            guidance=node(1252,top-30,anchor,18,gui.PIVOT_E),banner=node(640,top-135,anchor,30,gui.PIVOT_CENTER)}
        h.players[i]=p;for _,n in pairs(p) do h.nodes[#h.nodes+1]=n end
    end
    h.divider=gui.new_box_node(vmath.vector3(640,360,0),vmath.vector3(1280,2,0))
    gui.set_adjust_mode(h.divider,gui.ADJUST_STRETCH);gui.set_color(h.divider,vmath.vector4(.5,.75,.9,.7));h.nodes[#h.nodes+1]=h.divider
    h.shared=node(640,360,gui.ANCHOR_NONE,24,gui.PIVOT_CENTER);h.nodes[#h.nodes+1]=h.shared
    return h
end
function M.visible(h,value) for _,n in ipairs(h.nodes) do gui.set_enabled(n,value) end end
function M.step(h,session)
    local scale=require("game.core.preferences.runtime").get("accessibility.hud_scale")/100
    if h.scale~=scale then
        for _,n in ipairs(h.nodes) do
            local s=gui.get_scale(n);local ratio=scale/(h.scale or 1);gui.set_scale(n,vmath.vector3(s.x*ratio,s.y*ratio,1))
        end
        h.scale=scale
    end
    for slot,p in ipairs(h.players) do
        local id=session.humans[slot].entrant_id;local d=session.race.drivers[id];local k=session.karts[id];local s=session.scoring[id]
        gui.set_text(p.stats,string.format("P%d   %d / %d   LAP %d / %d",slot,d.position,#session.karts,math.min(d.laps+1,session.track.laps),session.track.laps))
        gui.set_color(p.stats,d.position==1 and vmath.vector4(1,.8,.35,1) or accent)
        gui.set_text(p.score,string.format("RIFF %d   STYLE x%.1f",s.total,s.multiplier))
        gui.set_text(p.speed,string.format("%d KM/H",math.max(0,k.speed)*3.6))
        local c=session.world.remix
        gui.set_text(p.energy,string.format("GROOVE %d / %d   %s",k.groove,session.world.groove.maximum,
            k.remix_time>0 and string.format("%s %.1fs",c.name,k.remix_time) or k.boost_time>0 and string.format("BOOST %.1fs",k.boost_time) or k.groove>=c.cost and "BOOST READY" or k.drifting and "DRIFT / TIER "..k.drift_tier or ""))
        local f=session.feedbacks[id]
        gui.set_text(p.feedback,f.time>0 and f.text or "")
        local route=session.routes[id].active;local gate=session.track.checkpoints[d.next_gate];local point=session.track.points[gate.node]
        local angle=require("game.core.math").angle(require("game.core.math").atan2(point.x-k.x,point.z-k.z)-k.yaw)
        gui.set_text(p.guidance,session.assists.track_guidance and not d.finished and (route and (route.label or "ROUTE") or (angle>.3 and "RIGHT >" or angle<-.3 and "< LEFT" or "AHEAD").." / CHECKPOINT") or "")
        local banner=session.banners[id]
        gui.set_text(p.banner,d.finished and string.format("P%d FINISHED / PLACE %d",slot,d.position) or banner and banner.time>0 and banner.text or "")
    end
    local race=session.race
    gui.set_text(h.shared,race.phase=="countdown" and tostring(math.max(1,math.ceil(race.countdown))) or race.phase=="ready" and "CONFIRM TO START" or "")
end
return M
