-- In-race HUD scene controller (same shape as game.ui.coop.hud: new / visible / step). One FIT root holds seven
-- size-0 anchor groups; corner groups are re-placed on the real window edges whenever the window changes, so
-- the layout never drifts at other sizes or aspect ratios. All values come from the pure model (game.ui.hud.model);
-- the widgets only draw.
local ui=require "game.ui.hud.ui"
local layout=require "game.ui.hud.layout"
local tokens=require "game.ui.hud.tokens"
local model=require "game.ui.hud.model"
local frame=require "game.ui.common.frame"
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
    {group="GP",mod=require "game.ui.hud.w_tyres"},
    {group="C",mod=require "game.ui.hud.w_start"},
    {group="C",mod=require "game.ui.hud.w_finish"},
}
local INTRO={TL={1,-24},TR={2,24},BL={3,-24},BR={4,24},MM={3,-24}}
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
    local scale=require("game.core.preferences.runtime").get("accessibility.hud_scale")/100
    if f.rev~=h.rev or h.scale~=scale then relayout(h,f,scale);h.scale=scale end
    for _,group in pairs(h.groups) do ui.gscale(group,scale) end
    ctx.resumed=h.resume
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
    local dim=v.dim
    local grid=v.tyres and v.tyres.show and 0 or 1        -- the grid's tyre choice replaces the bottom corners until GO
    for name,slot in pairs(INTRO) do
        local k=v.fade[slot[1]]
        ui.fade(h.groups[name],k*dim*((name=="BL" or name=="BR") and grid or 1),slot[2]*(1-k),0)
    end
    ui.fade(h.groups.BC,dim,0,0)
    for _,e in ipairs(h.widgets) do e.mod.apply(e.w,v,h.model.clock) end
    return true
end
-- Probe markers (racing.menu_probe=1): what the HUD is presenting, for the engine probes to wait on.
function M.mark(h,v)
    local wx=v.weather
    local words=wx.show and (wx.label.."|"..wx.road) or "OFF"
    if words~=h.m_weather then h.m_weather=words;print("HUD_WEATHER "..words) end
    -- the pit line and its second line as the model produced them (racing.menu_probe=1): what the engine probes check the assistant against
    local pit=v.pit
    local pit_words=pit.show and (pit.line.."|"..pit.sub) or "OFF"
    if pit_words~=h.m_pit then h.m_pit=pit_words;print("HUD_PIT "..pit_words) end
    local second=math.floor(h.model.clock)
    if second~=h.m_second then h.m_second=second;print("HUD_CLOCK "..second) end
    if v.finish.show and not h.m_finish then h.m_finish=true;print("HUD_FINISH") end
    if v.finish.show and v.finish.age>=1.6 and not h.m_finish_hold then h.m_finish_hold=true;print("HUD_FINISH_HOLD") end
    if not v.finish.show then h.m_finish,h.m_finish_hold=false,false end
    local st=v.start
    if st.counting and not h.m_start then h.m_start=true;print("HUD_START") end
    if not st.counting and h.m_start and not st.go then h.m_start=false end
    -- settled digit / GO peak: the moments worth a screenshot (the punch-in is over)
    if st.digit and st.digit_scale<1.2 and h.m_digit~=st.digit then h.m_digit=st.digit;print("HUD_DIGIT "..st.digit) end
    if not st.digit then h.m_digit=nil end
    if st.go and st.go_scale>=1.95 and not h.m_go then h.m_go=true;print("HUD_GO") end
    if not st.go then h.m_go=false end
    for _,lane in ipairs({"main","info"}) do
        local slot=v.callouts[lane]
        local kind=slot and slot.kind
        if kind~=h["m_"..lane] then
            h["m_"..lane]=kind;h["h_"..lane]=false
            if kind then print("HUD_CALLOUT "..kind) end
        end
        -- fully in and settled: the moment a screenshot should be taken
        if slot and slot.age>=.35 and not h["h_"..lane] then h["h_"..lane]=true;print("HUD_HOLD "..kind) end
    end
end
function M.delete(h) ui.delete(h.scene) end
return M
