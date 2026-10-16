local roster=require "game.core.racers.roster"
local M={}
function M.entries(count,humans,seed)
    local entries=roster.resolve(count)
    if seed then
        local random=require "game.core.ai.random"
        local rng={random=random.seed(seed,0)}
        local first=(humans and #humans or 1)+1
        for i=count,first+1,-1 do
            local j=first+math.floor(random.next(rng)*(i-first+1))
            entries[i],entries[j]=entries[j],entries[i]
        end
        local slots={};for i=1,count do slots[i]=i end
        for i=count,2,-1 do
            local j=1+math.floor(random.next(rng)*i)
            slots[i],slots[j]=slots[j],slots[i]
        end
        -- Logical human/entrant IDs stay stable; only their physical grid slots vary.
        for i,e in ipairs(entries) do e.entrant_id="entrant_"..i;e.grid_slot=slots[i] end
    end
    for i,e in ipairs(entries) do e.grid_slot=e.grid_slot or i end
    for i,h in ipairs(humans or {}) do
        if h.driver_id then entries[i].driver=h.driver_id;entries[i].personality_variant=nil end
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
