-- Two viewport HUDs share the Solo drawing helpers and colour roles, without duplicating race models or listeners.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local frame=require "game.ui.common.frame"
local layout=require "game.ui.coop.hud_layout"
local derive=require "game.ui.hud.derive"
local weather=require "game.ui.hud.weather"
local M={}
local function text(scene,g,x,y,size,width,right,display)
    local item=ui.text(scene,g,x,y,{font=display and "display" or "label",scale=size/(display and 56 or 22),
        maxw=width,pivot=right and gui.PIVOT_E or gui.PIVOT_W})
    ui.tint(item,tokens.white)
    return item
end
local function panel(scene,g,x,y,w,h)
    local n=ui.box(scene,g,x,y,w,h,{pivot=gui.PIVOT_NW})
    ui.tint(n,tokens.scrim,.86)
    return n
end
function M.new()
    local scene=ui.scene()
    local root={node=scene.root}
    local h={scene=scene,players={},rev=-1,weather={},on=false}
    for slot=1,2 do
        local p={groups={}}
        for _,name in ipairs({"TL","TR","BL","BR","C","T"}) do p.groups[name]=ui.group(scene,nil,0,0) end
        local g=p.groups
        panel(scene,g.TL,-12,10,layout.left_w,layout.top_h)
        p.weather_back=panel(scene,g.TR,-layout.right_w+12,10,layout.right_w,86)
        p.score_back=panel(scene,g.BL,-12,56,layout.left_w,layout.bottom_h)
        panel(scene,g.BR,-layout.right_w+12,56,layout.right_w,layout.bottom_h)
        p.tag=text(scene,g.TL,0,-5,18,280)
        ui.put(p.tag,"PLAYER "..slot);ui.tint(p.tag,slot==1 and tokens.cyan or tokens.gold)
        p.stats=text(scene,g.TL,0,-39,32,144,false,true)
        p.lap=text(scene,g.TL,154,-39,22,148)
        p.energy=text(scene,g.TL,0,-79,18,292)
        p.time=text(scene,g.TR,0,-5,22,250,true)
        p.weather=text(scene,g.TR,0,-35,18,250,true)
        p.road=text(scene,g.TR,0,-60,18,250,true)
        p.score=text(scene,g.BL,0,8,18,292)
        p.feedback=text(scene,g.BL,0,38,18,292)
        p.speed=text(scene,g.BR,0,8,28,250,true,true)
        p.guidance=text(scene,g.BR,0,38,18,250,true)
        p.tyres=require("game.ui.coop.tyres").build(scene,g.T,slot)
        p.banner=text(scene,g.C,0,0,26,520,false,true)
        gui.set_pivot(p.banner.node,gui.PIVOT_CENTER)
        ui.tint(p.energy,tokens.cyan);ui.tint(p.score,tokens.muted);ui.tint(p.road,tokens.muted)
        h.players[slot]=p
    end
    h.divider=ui.box(scene,root,0,0,1280,2,{pivot=gui.PIVOT_CENTER})
    ui.tint(h.divider,tokens.cyan,.7)
    h.shared=text(scene,root,0,0,34,400,false,true)
    gui.set_pivot(h.shared.node,gui.PIVOT_CENTER)
    gui.set_enabled(scene.root,false)
    return h
end
function M.visible(h,on)
    if h.on==on then return end
    h.on=on;gui.set_enabled(h.scene.root,on)
end
local function relayout(h,f,scale)
    for slot,v in ipairs(layout.get(f)) do
        local g=h.players[slot].groups
        ui.place(g.TL,v.left-640,v.top-360);ui.place(g.TR,v.right-640,v.top-360)
        ui.place(g.BL,v.left-640,v.bottom-360);ui.place(g.BR,v.right-640,v.bottom-360)
        ui.place(g.C,0,v.mid-360)
        ui.place(g.T,0,v.bottom-360+layout.tyre_lift)
        for _,group in pairs(g) do ui.gscale(group,scale) end
    end
    ui.size(h.divider,f.vw,2)
    ui.scale(h.shared,(34/56)*scale)
    h.rev,h.scale=f.rev,scale
end
function M.step(h,session)
    local f=frame.get()
    local scale=require("game.core.preferences.runtime").get("accessibility.hud_scale")/100
    if h.rev~=f.rev or h.scale~=scale then relayout(h,f,scale) end
    local wx=weather.describe(h.weather,session.weather)
    for slot,p in ipairs(h.players) do
        local id=session.humans[slot].entrant_id
        local d,k,s=session.race.drivers[id],session.karts[id],session.scoring[id]
        ui.put(p.stats,string.format("%02d / %d",d.position,#session.karts))
        ui.tint(p.stats,d.position==1 and tokens.gold or tokens.white)
        ui.put(p.lap,string.format("LAP %d / %d",math.min(d.laps+1,session.track.laps),session.track.laps))
        ui.put(p.score,string.format("RIFF %d   STYLE x%.1f",s.total,s.multiplier))
        ui.put(p.speed,string.format("%d KM/H",math.max(0,k.speed)*3.6))
        ui.put(p.time,"TIME "..derive.clock(derive.race_time(session.race,d)))
        ui.put(p.weather,wx.show and wx.label or "");ui.put(p.road,wx.show and wx.road or "")
        ui.size(p.weather_back,layout.right_w,wx.show and (wx.road~="" and 86 or 62) or 40)
        local c=session.world.remix
        local status=k.remix_time>0 and string.format("%s %.1fs",c.name,k.remix_time) or k.boost_time>0 and string.format("BOOST %.1fs",k.boost_time)
            or k.groove>=c.cost and (string.upper(c.name).." READY") or k.drifting and "DRIFT / TIER "..k.drift_tier or ""
        ui.put(p.energy,string.format("GROOVE %d / %d  %s",k.groove,session.world.groove.maximum,status))
        local feedback=session.feedbacks[id]
        ui.put(p.feedback,feedback.time>0 and feedback.text or "")
        ui.at(p.score_back,-12,feedback.time>0 and 56 or 28)
        ui.size(p.score_back,layout.left_w,feedback.time>0 and layout.bottom_h or 40)
        local route=session.routes[id].active
        local angle=derive.guidance(session,id)
        ui.put(p.guidance,session.assists.track_guidance and not d.finished and
            (route and (route.label or "ROUTE") or derive.direction_label(angle).." / CHECKPOINT") or "")
        require("game.ui.coop.tyres").apply(p.tyres,session,id)
        local banner=session.banners[id]
        ui.put(p.banner,d.finished and string.format("P%d FINISHED / PLACE %d",slot,d.position) or banner and banner.time>0 and banner.text or "")
    end
    local race=session.race
    ui.put(h.shared,race.phase=="countdown" and tostring(math.max(1,math.ceil(race.countdown))) or race.phase=="ready" and "CONFIRM TO START" or "")
end
return M
