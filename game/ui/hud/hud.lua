-- In-race HUD scene controller (same shape as game.ui.coop.hud: new / visible / step). One FIT root holds seven
-- size-0 anchor groups; corner groups are re-placed on the real window edges whenever the window changes, so
-- the layout never drifts at other sizes or aspect ratios. All values come from the pure model (game.ui.hud.model);
-- the widgets only draw.
local ui=require "game.ui.hud.ui"
local layout=require "game.ui.hud.layout"
local tokens=require "game.ui.hud.tokens"
local model=require "game.ui.hud.model"
local frame=require "game.ui.common.frame"
local motion=require "game.ui.common.motion"
local M={}
-- group -> widget module; list order is draw order inside a group. Intro slide: fade slot and x offset.
local SPECS={
    {group="TL",mod=require "game.ui.hud.w_position"},
    {group="TL",mod=require "game.ui.hud.w_rivals"},
    {group="TL",mod=require "game.ui.hud.w_debug"},
    {group="TR",mod=require "game.ui.hud.w_times"},
    {group="TR",mod=require "game.ui.hud.w_weather"},
    {group="BL",mod=require "game.ui.hud.w_groove"},
    {group="BR",mod=require "game.ui.hud.w_speed"},
    {group="BR",mod=require "game.ui.hud.w_pit"},
    {group="TC",mod=require "game.ui.hud.w_callouts"},
    {group="BC",mod=require "game.ui.hud.w_guidance"},
    {group="MM",mod=require "game.ui.hud.w_map"},
    {group="GL",mod=require "game.ui.hud.w_tyres"},
    {group="C",mod=require "game.ui.hud.w_start"},
    {group="C",mod=require "game.ui.hud.w_finish"},
}
local INTRO={TL={1,-24},TR={2,24},BL={3,-24},BR={4,24},MM={3,24}}
local SCRIMS={"TL","TR","BL","BR"}
local POOL_PAD=46            -- how far the soft shadow reaches past the content of a corner: it fades out inside this margin
function M.new()
    local scene=ui.scene()
    local h={scene=scene,model=model.new(),groups={},widgets={},scrims={},rev=-1,on=false,resume=false,stepped=false}
    for _,name in ipairs(layout.GROUPS) do h.groups[name]=ui.group(scene,nil,0,0) end
    if tokens.pool_alpha>0 then   -- a soft pool of shadow (no plate, no hard edge) for contrast over bright skies; built first so it sits under the widgets
        for _,name in ipairs(SCRIMS) do
            local cx,cy,w,hh=layout.scrim(name,POOL_PAD)
            local pool=ui.shape(scene,h.groups[name],"soft",cx,cy,w,hh,{pivot=gui.PIVOT_CENTER})
            ui.tint(pool,tokens.scrim,tokens.pool_alpha)
            h.scrims[#h.scrims+1]={name=name,pad=POOL_PAD,item=pool}
        end
    end
    for _,spec in ipairs(SPECS) do
        h.widgets[#h.widgets+1]={mod=spec.mod,w=spec.mod.build(scene,h.groups[spec.group],h.groups)}
    end
    gui.set_enabled(scene.root,false)
    h.probe=require("game.core.build_info").dev_config("racing.menu_probe","0")=="1"
    h.audit=h.probe and require("game.core.build_info").dev_config("racing.layout_audit","0")=="1"     -- development only: common/layout_audit.lua
    -- development only (racing.menu_probe=1 racing.hud_line_audit=1): how often the corner clusters stand on the road ahead, hud/line_audit.lua
    h.line=h.probe and require("game.core.build_info").dev_config("racing.hud_line_audit","0")=="1" and require("game.ui.hud.line_audit").new() or nil
    -- Development only (captures, A/B): racing.hud_detail=FULL|COMPACT overrides the saved HUD DETAIL preference.
    local level=require("game.core.build_info").dev_config("racing.hud_detail","")
    if level=="FULL" or level=="COMPACT" then h.detail=level end
    return h
end
function M.visible(h,on)
    if h.on==on then return end
    h.on=on
    gui.set_enabled(h.scene.root,on)
    if not on and h.stepped then h.resume=true end   -- when shown again, the same session only re-fades
end
local function relayout(h,f,scale)
    h.rev=f.rev
    for name,at in pairs(layout.anchors(f,scale)) do ui.place(h.groups[name],at[1]-640,at[2]-360) end
    for _,e in ipairs(h.widgets) do if e.mod.layout then e.mod.layout(e.w,f) end end
end
-- ctx: see game.ui.hud.model. Returns true when a frame was drawn.
function M.step(h,session,ctx)
    local f=frame.get()
    local scale=layout.hud_scale()      -- the saved HUD SCALE; development: racing.hud_scale=90|100|110|120 overrides it (layout audit, A/B captures)
    if f.rev~=h.rev or h.scale~=scale then relayout(h,f,scale);h.scale=scale end
    for _,group in pairs(h.groups) do ui.gscale(group,scale) end
    ctx.resumed=h.resume
    ctx.compact=require("game.ui.hud.detail").compact(h.detail or require("game.core.preferences.runtime").get("accessibility.hud_detail"))
    local before=h.model.session
    local v=model.step(h.model,session,ctx)
    if not v then return false end
    for _,back in ipairs(h.scrims) do
        local x,y,w,hh=layout.scrim(back.name,back.pad,v)
        ui.at(back.item,x,y);ui.size(back.item,w,hh)
    end
    h.resume,h.stepped=false,true
    if h.probe and h.model.session~=before then
        print("HUD_RESET")
        require("game.ui.theme_probe").report({ui_theme=h.model.theme,
            race={racers=#session.race.drivers,laps=session.track.laps,difficulty=session.difficulty and session.difficulty.id}},"HUD")
        if not h.counted then h.counted=true;print("HUD_NODES "..(#h.scene.nodes+1)) end
    end
    if h.probe then M.mark(h,v) end
    if h.line then require("game.ui.hud.line_audit").step(h.line,h.model.session,h.model.id,f,scale,h.model.clock,v) end
    local dim=v.dim
    local on_grid=v.tyres and v.tyres.show
    local grid=on_grid and 0 or 1        -- the grid's tyre choice replaces the bottom corners until GO
    -- the mini-map dodges the tyre panel: it stands higher while the panel is up (layout.map_grid_dy), is hidden where that does not fit, and eases back down at GO
    if on_grid and (h.grid_rev~=f.rev or h.grid_scale~=scale) then h.grid_rev,h.grid_scale,h.grid_dy=f.rev,scale,layout.map_grid_dy(f,scale) end
    local map_dy,map_on=h.map_dy or 0,1
    if on_grid then
        if h.grid_dy then map_dy=motion.reduced and h.grid_dy or map_dy+(h.grid_dy-map_dy)*(1-math.exp(-(ctx.dt or 0)/.12)) else map_on=0 end
    else map_dy=motion.reduced and 0 or map_dy*math.exp(-(ctx.dt or 0)/.12) end
    if math.abs(map_dy)<.05 then map_dy=0 end
    h.map_dy=map_dy
    for name,slot in pairs(INTRO) do
        local k=v.fade[slot[1]]
        local factor=name=="MM" and map_on or ((name=="BL" or name=="BR") and grid or 1)
        ui.fade(h.groups[name],k*dim*factor,slot[2]*(1-k),name=="MM" and map_dy or 0)
    end
    ui.fade(h.groups.BC,dim,0,0)
    for _,e in ipairs(h.widgets) do e.mod.apply(e.w,v,h.model.clock) end
    -- Layout audit (racing.layout_audit=1): judged two frames after the marker that asked for it, so the widgets have drawn that state.
    if h.audit_due then
        h.audit_due.frames=h.audit_due.frames-1
        if h.audit_due.frames<=0 then
            require("game.ui.common.layout_audit").report(h.audit_due.ctx,h.scene.nodes,{margin=frame.MARGIN.hud,surfaces=false})
            h.audit_due=nil
        end
    end
    return true
end
local function audit(h,ctx) if h.audit and not h.audit_due then h.audit_due={ctx="HUD:"..ctx,frames=2} end end
-- Probe markers (racing.menu_probe=1): what the HUD is presenting, for the engine probes to wait on.
function M.mark(h,v)
    local wx=v.weather
    local words=wx.show and (wx.label.."|"..wx.road) or "OFF"
    if words~=h.m_weather then h.m_weather=words;print("HUD_WEATHER "..words) end
    -- the pit line and its second line as the model produced them (racing.menu_probe=1): what the engine probes check the assistant against
    local pit=v.pit
    local pit_words=pit.show and (pit.line.."|"..pit.sub) or "OFF"
    if pit_words~=h.m_pit then h.m_pit=pit_words;print("HUD_PIT "..pit_words) end
    -- the kicker row (OPTIONAL / ADVICE and the pit button's word) and the rubber gauge, UI sprint 2 package 10: "kicker|hint|lit/N|percent|gauge place"
    local row=pit.show and string.format("%s|%s|%s/%d|%s|%s",pit.kicker,pit.hint,tostring(pit.tyre.lit),require("game.ui.hud.present").GAUGE_N,tostring(pit.tyre.percent),tostring(pit.gauge)) or "OFF"
    if row~=h.m_pit_row then h.m_pit_row=row;print("HUD_PIT_ROW "..row) end
    local second=math.floor(h.model.clock)
    if second~=h.m_second then h.m_second=second;print("HUD_CLOCK "..second);if second==2 then audit(h,"clock2") elseif second==9 then audit(h,"racing") end end
    -- the grid's tyre panels as the HUD draws them (racing.menu_probe=1): one line per change, plus the compound the kart really starts on
    local tp,race=v.tyres,h.model.session.race
    local picked=h.model.session.tyre_pick and h.model.session.tyre_pick[h.model.id]
    local function words(text) return (string.gsub(tostring(text),"%s","_")) end
    local tyre_words,tyre_key="show=0","OFF"
    if tp.show then
        local cards,chips={},{}
        for _,card in ipairs(tp.cards or {}) do cards[#cards+1]=table.concat({card.label,card.suits or "",card.grip or "",card.tag or "",card.selected and "sel" or "-"},"~") end
        for _,chip in ipairs(tp.chips or {}) do chips[#chips+1]=chip.text end
        tyre_words=string.format("show=1 phase=%s cd=%.2f sel=%s cards=%d hint=%s now=%s road=%s sure=%s head=%s lock=%s detail=%s chips=%s who=%s start=%s",race.phase,race.countdown or 0,tostring(picked),#(tp.cards or {}),
            words(tp.hint),words(tp.now or tp.title),words(tp.road),words(tp.sure),words(tp.head),words(tp.lock),words(table.concat(cards,"|")),words(table.concat(chips,"|")),words(v.start.who),
            words(tp.hold and (tp.start.."/"..tp.start_key) or "-"))
        tyre_key=tostring(picked).."|"..tostring(tp.hint).."|"..tostring(tp.now or tp.title).."|"..tostring(tp.road).."|"..tostring(tp.lock).."|"..race.phase.."|"..table.concat(cards,"|")
    end
    if tyre_key~=h.m_tyres then h.m_tyres=tyre_key;print(string.format("HUD_TYRES t=%.2f %s",h.model.clock,tyre_words)) end
    local kart=h.model.session.karts[h.model.id]
    if race.phase=="racing" and kart and kart.tyres and not h.m_tyre_go then
        h.m_tyre_go=true
        print(string.format("HUD_TYRES_GO compound=%s grid=%s pick=%s",tostring(kart.tyres.compound),tostring(h.model.session.grid_tyres and h.model.session.grid_tyres[h.model.id]),tostring(picked)))
    end
    if race.phase~="racing" then h.m_tyre_go=false end
    if v.finish.show and not h.m_finish then h.m_finish=true;print("HUD_FINISH") end
    if v.finish.show and v.finish.age>=1.6 and not h.m_finish_hold then h.m_finish_hold=true;print("HUD_FINISH_HOLD");audit(h,"finish") end
    if not v.finish.show then h.m_finish,h.m_finish_hold=false,false end
    local st=v.start
    if st.counting and not h.m_start then h.m_start=true;print("HUD_START") end
    if not st.counting and h.m_start and not st.go then h.m_start=false end
    -- settled digit / GO peak: the moments worth a screenshot (the punch-in is over)
    if st.digit and st.digit_scale<1.2 and h.m_digit~=st.digit then h.m_digit=st.digit;print("HUD_DIGIT "..st.digit);audit(h,"digit"..st.digit) end
    if not st.digit then h.m_digit=nil end
    if st.go and st.go_scale>=1.95 and not h.m_go then h.m_go=true;print("HUD_GO");audit(h,"go") end
    if not st.go then h.m_go=false end
    for _,lane in ipairs({"main","info"}) do
        local slot=v.callouts[lane]
        local kind=slot and slot.kind
        if kind~=h["m_"..lane] then
            h["m_"..lane]=kind;h["h_"..lane]=false
            if kind then print("HUD_CALLOUT "..kind) end
        end
        -- fully in and settled: the moment a screenshot should be taken
        if slot and slot.age>=.35 and not h["h_"..lane] then h["h_"..lane]=true;print("HUD_HOLD "..kind);audit(h,kind) end
    end
end
function M.delete(h) ui.delete(h.scene) end
return M
