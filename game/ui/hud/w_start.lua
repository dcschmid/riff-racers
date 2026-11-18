-- Race opening: the punched countdown digit and GO!, three start lights, the ready/paused prompt (direct-boot mode
-- and the rare in-race pause) in the centre cluster, and the start card (world, track, grid and laps) in the
-- top-centre cluster. Local coordinates: centre cluster origin at the canvas centre (y up); card origin at the top centre.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local M={}
local LIGHT_Y=150
local DIGIT_K,GO_K=1.4,1.2
function M.build(scene,g,groups)
    local w={last={}}
    w.digit=ui.text(scene,g,0,66,{font="display",scale=2,pivot=gui.PIVOT_CENTER,shadow=true})
    w.go=ui.text(scene,g,0,66,{font="display",scale=2,pivot=gui.PIVOT_CENTER,shadow=true})
    ui.put(w.go,tokens.copy.go)
    w.lights={}
    for i=1,3 do w.lights[i]=ui.box(scene,g,(i-2)*44,LIGHT_Y,36,10,{pivot=gui.PIVOT_CENTER}) end
    w.prompt=ui.text(scene,g,0,66,{font="display",scale=.9,pivot=gui.PIVOT_CENTER,shadow=true})
    w.prompt_sub=ui.text(scene,g,0,14,{scale=.85,pivot=gui.PIVOT_CENTER})
    ui.tint(w.prompt,tokens.white);ui.tint(w.prompt_sub,tokens.muted)
    -- start card: world, track, grid and laps, centred at the top where nothing else happens before the race
    w.card=ui.group(scene,groups.TC,0,0)
    w.kicker=ui.text(scene,w.card,0,-24,{scale=18/22,pivot=gui.PIVOT_CENTER})
    w.track=ui.text(scene,w.card,0,-58,{font="display",scale=.8,pivot=gui.PIVOT_CENTER,maxw=420,shadow=true})
    w.rule=ui.box(scene,w.card,0,-84,120,3,{pivot=gui.PIVOT_CENTER})
    w.grid=ui.text(scene,w.card,0,-104,{scale=18/22,pivot=gui.PIVOT_CENTER})
    w.who=ui.text(scene,w.card,0,-128,{scale=18/22,pivot=gui.PIVOT_CENTER,maxw=420})
    ui.tint(w.track,tokens.white);ui.tint(w.grid,tokens.white);ui.tint(w.who,tokens.soft)
    for _,item in ipairs({w.digit,w.go,w.prompt,w.prompt_sub}) do ui.show(item,false) end
    for i=1,3 do ui.show(w.lights[i],false) end
    return w
end
function M.apply(w,v)
    local st,last=v.start,w.last
    -- countdown digit, punched in and settling
    ui.show(w.digit,st.digit~=nil)
    if st.digit then
        if last.digit~=st.digit then last.digit=st.digit;ui.put(w.digit,tostring(st.digit)) end
        ui.scale(w.digit,st.digit_scale*DIGIT_K)
        ui.tint(w.digit,tokens.white,st.digit_alpha)
    end
    ui.show(w.go,st.go)
    if st.go then ui.scale(w.go,st.go_scale*GO_K);ui.tint(w.go,tokens.cyan,st.go_alpha) end
    -- lights: amber while counting down, cyan on GO
    for i,light in ipairs(w.lights) do
        ui.show(light,st.lights)
        if st.lights then ui.tint(light,st.go and tokens.cyan or st.lit[i] and tokens.warm or tokens.pip_off) end
    end
    ui.show(w.prompt,st.prompt~=nil);ui.show(w.prompt_sub,st.prompt~=nil)
    if st.prompt then
        if last.prompt~=st.prompt then last.prompt=st.prompt;ui.put(w.prompt,st.prompt) end
        if last.prompt_sub~=st.prompt_sub then last.prompt_sub=st.prompt_sub;ui.put(w.prompt_sub,st.prompt_sub) end
    end
    -- start card
    local main=v.callouts.main                       -- a callout in the top lane always wins over the card
    local alpha=main and st.card*(1-main.alpha) or st.card
    ui.fade(w.card,alpha,0,14*(1-st.card))
    ui.show(w.card,alpha>0)
    if alpha>0 then
        if last.track~=st.track then last.track=st.track;ui.put(w.track,st.track) end
        if last.world~=st.world then last.world=st.world;ui.put(w.kicker,st.world) end
        if last.grid~=st.grid then last.grid=st.grid;ui.put(w.grid,st.grid) end
        if last.who~=st.who then last.who=st.who;ui.put(w.who,st.who) end
        ui.show(w.who,st.who~="")
        ui.tint(w.kicker,tokens.accent_text(v.accent));ui.tint(w.rule,v.accent)
    end
end
return M
