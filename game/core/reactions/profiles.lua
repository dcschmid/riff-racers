-- Reaction profiles: how often, how fast and with which gestures each driver reacts to an event. The authored relationship (if any) wins over the
-- driver's own table, which wins over the shared default.
local data=require "game.content.foundation.reactions"
local relationships=require "game.core.reactions.relationships"
local M={}
function M.get(id) return data.profiles[id] end
-- weights, chance bonus, priority bonus, relationship  (weights is a shared read-only table; reaction name -> integer weight)
function M.weights(id,event,partner)
    local rel=relationships.get(id,partner)
    local side=rel and rel.events[event]
    local w=side and side[id]
    if w then return w,rel.chance,1,rel end
    local profile=data.profiles[id]
    return (profile and profile.weights[event]) or data.defaults[event],0,0,nil
end
return M
