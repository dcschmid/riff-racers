-- Audio contact state does not influence collision response or scoring severity.
local audio=require "game.core.audio.service"
local M={}
function M.new(owner,mix) return {contacts={},scrape_time=0,owner=owner,mix=mix or 1} end
function M.impact_class(speed)
    if speed<2 then return end
    return speed>=10 and "heavy" or speed>=5 and "medium" or "light"
end
function M.hit(state,data,now)
    local id=data.contact_id or data.kind or "barrier"
    local old=state.contacts[id];local fresh=not old or now-old.last>.12
    local speed=data.impact_speed or data.severity or 0
    if fresh and (not old or now-(old.played or -100)>.25) then
        local weight=M.impact_class(speed)
        if weight then audio.play_sfx("collision_"..weight,{owner=state.owner,gain=state.mix*(weight=="heavy" and 1 or weight=="medium" and .78 or .5)});state.contacts[id]={last=now,played=now} end
    end
    state.contacts[id]=state.contacts[id] or {played=-100};state.contacts[id].last=now
    if data.kind=="barrier" and (data.tangent_speed or 0)>4 then state.scrape_time=now+.12 end
end
function M.step(state,now)
    if state.scrape_time>now then
        state.scrape=audio.start_loop("scrape",state) or state.scrape;audio.set_loop_gain(state.scrape,.6*state.mix)
    else audio.stop_loop(state.scrape);state.scrape=nil end
    for id,c in pairs(state.contacts) do if now-c.last>1 then state.contacts[id]=nil end end
end
-- The class of a touch-down (nil for an edge hop): the one rule of air.lua, which also holds the quiet gap and the gain (S4-18).
function M.landing_class(data) return require("game.core.audio.air").class_of(data.airtime,data.impact_speed) end
return M
