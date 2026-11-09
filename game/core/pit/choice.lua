-- The tyre choice before a race. Every racer starts on one compound (session.grid_tyres[id], read when the rubber is created
-- at the first racing step): the human picks it on the grid panel, each AI driver by its own forecast and temperament.
-- Nothing here waits for anybody: the panel is shown during the opening and the countdown with the RECOMMENDED compound already
-- selected, so doing nothing is a valid choice and the start is never longer than before. Without weather or without a pit lane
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
-- Steering edges pick: a clear push left or right is one step; the stick has to return to the middle before the next one.
function M.input(session,id,input)
    if not session.tyre_pick or not session.tyre_pick[id] or not input then return end
    local steer=input.steer or 0
    local edge=session.tyre_edge[id] or "neutral"
    if steer<-.6 and edge~="left" then session.tyre_edge[id]="left";M.cycle(session,id,-1)
    elseif steer>.6 and edge~="right" then session.tyre_edge[id]="right";M.cycle(session,id,1)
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
    for _,compound in ipairs(M.options(session)) do
        options[#options+1]={id=compound,label=tyres.label(compound),selected=session.tyre_pick[id]==compound,recommended=panel.pick==compound}
    end
    local counts={dry=0,wet=0,snow=0}
    for _,compound in pairs(session.grid_tyres) do counts[compound]=(counts[compound] or 0)+1 end
    return {sky=panel.now.sky,road=panel.now.road,stretch=panel.stretch,options=options,reason=panel.reason,
        confident=panel.confident,pick=panel.pick,selected=session.tyre_pick[id],field=counts}
end
return M
