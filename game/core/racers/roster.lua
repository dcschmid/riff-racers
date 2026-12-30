local definitions=require "game.core.racers.definitions"
local M={}
-- Kart a driver races in when the player did not choose one: the driver's own `kart_asset`, else the calibrated placeholder
-- pairing of the grid in use, else the full-field pairing, else the default kart.
local function kart_of(id,source)
    local data=definitions.data
    if data.drivers[id].kart_asset then return data.drivers[id].kart_asset end
    for _,list in ipairs({source,data.race_entries}) do
        for _,e in ipairs(list) do if e.driver==id then return e.kart end end
    end
    return data.entries[1].kart
end
-- The kart a local player races in when nobody chooses (solo has no selection screen): the first starter driver on that driver's own kart.
function M.default_player()
    local data=definitions.data
    local driver=data.entries[1].driver
    return {driver=driver,kart=kart_of(driver,data.entries)}
end
-- The field of a race: every official driver at most once. `humans` is the list of local players ({driver_id,kart_id}, both
-- optional) and takes the first slots. A player's driver leaves the pool; a player without a (free, available) driver
-- gets the first one in roster order. The remaining slots are AI drivers from the grid in use (the starter grid for the
-- small fixture field, the race grid otherwise), then from the roster order.
function M.resolve(count,humans)
    local data=definitions.data
    local source=count>#data.entries and data.race_entries or data.entries
    humans=humans or {}
    local picks,taken={},{}
    for i,h in ipairs(humans) do
        if h.driver_id then
            assert(data.drivers[h.driver_id],"Unknown race entry driver/kart")
            if definitions.available(h.driver_id) and not taken[h.driver_id] then picks[i]=h.driver_id;taken[h.driver_id]=true end
        end
    end
    local function free(list)
        for _,id in ipairs(list) do if definitions.available(id) and not taken[id] then return id end end
    end
    local ids={};for i,e in ipairs(source) do ids[i]=e.driver end
    for i=1,#humans do
        if not picks[i] then
            picks[i]=free(definitions.order);assert(picks[i],"Not enough available drivers for the field");taken[picks[i]]=true
        end
    end
    local entries={}
    for i=1,count do
        local id=picks[i]
        if not id then id=free(ids) or free(definitions.order);taken[id]=true end
        assert(id,"Not enough available drivers for the field")
        local kart_id=humans[i] and humans[i].kart_id or kart_of(id,source)
        if data.karts[kart_id] then kart_id=definitions.paired_kart(id,kart_id) end   -- fixed pairs; an unknown kart still fails loudly in resolve
        local driver,kart=definitions.resolve({driver=id,kart=kart_id})
        entries[i]={driver=id,kart=kart_id,entrant_id="entrant_"..i,
            driver_name=driver.display_name,short_name=definitions.short_name(id),kart_name=kart.display_name,display_name=driver.display_name}
    end
    return entries
end
return M
