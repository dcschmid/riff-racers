local definitions=require "game.core.racers.definitions"
local M={}
function M.resolve(count)
    local entries,uses={},{}
    local grid=count>#definitions.data.entries and definitions.data.race_entries or definitions.data.entries
    for i=1,count do
        local source=grid[(i-1)%#grid+1]
        uses[source.driver]=(uses[source.driver] or 0)+1
        local driver,kart=definitions.resolve(source)
        entries[i]={driver=source.driver,kart=source.kart,entrant_id="entrant_"..i,
            driver_name=driver.display_name,kart_name=kart.display_name,duplicate=uses[source.driver],
            personality_variant=source.personality_variant}
    end
    for _,e in ipairs(entries) do
        e.display_name=e.driver_name..(uses[e.driver]>1 and " #"..e.duplicate or "")
    end
    return entries
end
return M
