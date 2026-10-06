local roster=require "game.core.racers.roster"
local M={}
function M.entries(count,humans)
    local entries=roster.resolve(count)
    for i,h in ipairs(humans or {}) do
        if h.driver_id then entries[i].driver=h.driver_id end
        if h.kart_id then entries[i].kart=h.kart_id end
    end
    return entries
end
function M.bind(session,humans)
    session.participants={};session.humans={}
    humans=humans or {{player_slot=1}}
    for i,entry in ipairs(session.entries) do
        local h=humans[i]
        local p={id=h and "PLAYER_"..(h.player_slot or i) or entry.entrant_id,
            type=h and "human" or "ai",player_slot=h and (h.player_slot or i),entrant_id=i,vehicle=session.karts[i]}
        session.participants[i]=p;session.race.drivers[i].participant=p
        if h then session.humans[#session.humans+1]=p end
    end
end
function M.finished(session)
    for _,p in ipairs(session.humans) do if not session.race.drivers[p.entrant_id].finished then return false end end
    return true
end
function M.last_finish(session)
    local value=0
    for _,p in ipairs(session.humans) do value=math.max(value,session.race.drivers[p.entrant_id].finish_time or 0) end
    return value
end
return M
