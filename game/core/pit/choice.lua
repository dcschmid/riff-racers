-- The tyre choice before a race. Every racer starts on one compound (session.grid_tyres[id], read when the rubber is created
-- at the first racing step): the human picks it on the grid panel, each AI driver by its own forecast and temperament.
-- Nothing here is mandatory: the panel is shown with the RECOMMENDED compound already selected, so doing nothing is a valid choice. When the forecast
-- asks for a weather call the grid also waits a few seconds before the countdown (M.hold_seconds; ends by itself, a start key ends it at once). Without weather or without a pit lane
-- (no rubber) there is nothing to choose and no panel.
local forecast=require "game.core.pit.forecast"
local strategy=require "game.core.pit.strategy"
local tyres=require "game.core.pit.tyres"
local data=require "game.content.foundation.pitstop"
local M={}
local ORDER=tyres.COMPOUNDS            -- SPEED, RAIN, FROST
local function index_of(id) for i,c in ipairs(ORDER) do if c==id then return i end end return 1 end
-- Words for why an AI driver took a compound (the panel's FIELD line and the documentation read them).
local function why(pick,belief,pers)
    if pick=="dry" then return "SPEED - DRY EXPECTED" end
    local label=tyres.label(pick)
    return label.." - "..(belief or "WEATHER CALL")..((pers.risk or .5)>.65 and " (GAMBLE)" or "")
end
function M.init(session,options)
    session.tyre_pick,session.tyre_reason,session.tyre_edge={},{},{}
    session.tyre_panel=nil
    local w=session.weather
    if not session.pit or not w or not w.enabled then return end
    local laps=session.race.track.laps or 1
    for i,p in ipairs(session.participants or {}) do
        if p.type=="human" then
            local key,skill="human:"..i,data.forecast.human_skill
            local panel=forecast.panel(w,session.seed,key,skill,0,laps)
            session.tyre_panel=session.tyre_panel or {}
            session.tyre_panel[i]=panel
            session.tyre_pick[i]=panel.pick
            session.grid_tyres[i]=panel.pick
            -- a retry of the same race (same seed, so the same forecast) keeps what the person had picked: options.tyre_picks = {seed=..., picks={[i]=compound}}
            local carried=options and options.tyre_picks
            if carried and carried.seed==session.seed and carried.picks and carried.picks[i] then M.select(session,i,carried.picks[i],true) end
        else
            local pers=session.ai_config and session.ai_config.personalities and session.ai_config.personalities[i]
            if type(pers)=="table" and session.ai_config.quality then
                local pick=strategy.compound(session,i,{resolved=pers},pers,tyres.new())
                session.grid_tyres[i]=pick
                local key,skill=strategy.observer(session,i,{resolved=pers})
                local stretch=forecast.window(w,session.seed,key,skill,0,0,.65)
                session.tyre_reason[i]=why(pick,(forecast.words(stretch)),pers)
            else session.grid_tyres[i]="dry" end
        end
    end
end
-- Cycles a human's selection (+1 right, -1 left) while the race has not started.
function M.cycle(session,id,delta)
    if session.race.phase=="racing" or session.race.phase=="finished" or not session.tyre_pick or not session.tyre_pick[id] then return false end
    local i=(index_of(session.tyre_pick[id])-1+delta)%#ORDER+1
    if session.weather.profile and session.weather.profile.ladder=="snow" and ORDER[i]=="wet" then i=(i-1+delta)%#ORDER+1 end   -- no rain on a snow track
    if session.weather.profile and session.weather.profile.ladder~="snow" and ORDER[i]=="snow" then i=(i-1+delta)%#ORDER+1 end
    session.tyre_pick[id]=ORDER[i]
    session.grid_tyres[id]=ORDER[i]
    return true
end
-- Picks a compound by name (a click on its card; a retry). False when it is not on offer here or the race has started; `quiet` skips the phase check
-- (the session is being built).
function M.select(session,id,compound,quiet)
    if not session.tyre_pick or not session.tyre_pick[id] then return false end
    if not quiet and (session.race.phase=="racing" or session.race.phase=="finished") then return false end
    for _,offered in ipairs(M.options(session)) do
        if offered==compound then
            session.tyre_pick[id]=compound
            session.grid_tyres[id]=compound
            return true
        end
    end
    return false
end
-- Does the forecast ask the person for a weather call? True when the recommendation is not SPEED or any stretch of the race is not DRY (the panel's own
-- words). A plainly dry forecast needs no call: the countdown starts as it always did.
function M.needs_call(session,id)
    local panel=session.tyre_panel and session.tyre_panel[id]
    if not panel then return false end
    if panel.pick~="dry" then return true end
    for _,stretch in ipairs(panel.stretch or {}) do if stretch.text~="DRY" then return true end end
    return false
end
-- How long the grid waits before the countdown (seconds): the race with exactly one human on the solo HUD (co-op draws no panel) whose forecast asks for a call.
-- nil = no wait. The wait ends by itself; Enter / A / Start or a click on START RACE ends it at once.
M.HOLD=10
function M.hold_seconds(session)
    if session.mode=="coop" or not session.tyre_panel then return nil end
    local human
    for i,p in ipairs(session.participants or {}) do
        if p.type=="human" then if human then return nil end human=i end
    end
    return human and M.needs_call(session,human) and M.HOLD or nil
end
-- Steering edges pick: a clear push left or right is one step; the stick has to return to the middle before the next one.
-- `input.steer` is the game's own steering value (core/kart/input.lua: left minus right, so a push to the LEFT is positive). The cards are drawn in
-- the order of M.options, so left is the previous card and right the next one (UI sprint 2, package 07: the two directions were swapped).
function M.input(session,id,input)
    if not session.tyre_pick or not session.tyre_pick[id] or not input then return end
    local steer=input.steer or 0
    local edge=session.tyre_edge[id] or "neutral"
    if steer>.6 and edge~="left" then session.tyre_edge[id]="left";M.cycle(session,id,-1)
    elseif steer<-.6 and edge~="right" then session.tyre_edge[id]="right";M.cycle(session,id,1)
    elseif math.abs(steer)<.3 then session.tyre_edge[id]="neutral" end
end
-- The compounds a track can use, in display order: a rain track offers SPEED and RAIN, a snow track SPEED and FROST.
function M.options(session)
    local snowy=session.weather and session.weather.profile and session.weather.profile.ladder=="snow"
    local list={}
    for _,id in ipairs(ORDER) do
        if (id=="snow")==snowy or id=="dry" then list[#list+1]=id end
    end
    return list
end
-- What the grid panel draws for one human; nil when there is nothing to choose.
function M.view(session,id)
    local panel=session.tyre_panel and session.tyre_panel[id]
    local phase=session.race.phase
    if not panel or (phase~="ready" and phase~="countdown") then return nil end
    local options={}
    local offered=M.options(session)
    -- The expected grip of each compound on the road the forecast believes in: the very numbers the recommendation compares (forecast.recommend: tyres.fit
    -- averaged over the believed stint, the grip multiplier of a new set). `loss` is how many points below the best compound on offer a compound is expected
    -- to sit; nil when the panel carries no scores, so the screen never prints a value the game did not compute.
    local best
    for _,compound in ipairs(offered) do
        local score=panel.scores and panel.scores[compound]
        if score and (not best or score>best) then best=score end
    end
    for _,compound in ipairs(offered) do
        local score=panel.scores and panel.scores[compound]
        options[#options+1]={id=compound,label=tyres.label(compound),selected=session.tyre_pick[id]==compound,recommended=panel.pick==compound,
            score=score,loss=score and best and math.floor((best-score)*100+.5) or nil}
    end
    local counts={dry=0,wet=0,snow=0}
    for _,compound in pairs(session.grid_tyres) do counts[compound]=(counts[compound] or 0)+1 end
    local race=session.race
    return {sky=panel.now.sky,road=panel.now.road,stretch=panel.stretch,options=options,reason=panel.reason,
        confident=panel.confident,pick=panel.pick,selected=session.tyre_pick[id],field=counts,
        hold=race.hold and {left=math.max(0,race.hold),total=race.hold_total or race.hold} or nil}
end
return M
