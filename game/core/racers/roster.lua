local definitions=require "game.core.racers.definitions"
local M={}
function M.resolve(count)
    local entries,uses={},{}
    for i=1,count do
        local source=definitions.data.entries[(i-1)%#definitions.data.entries+1]
        uses[source.driver]=(uses[source.driver] or 0)+1
        local driver,kart=definitions.resolve(source)
        entries[i]={driver=source.driver,kart=source.kart,entrant_id="entrant_"..i,
            driver_name=driver.display_name,kart_name=kart.display_name,duplicate=uses[source.driver]}
    end
    for _,e in ipairs(entries) do
        e.display_name=e.driver_name..(uses[e.driver]>1 and " #"..e.duplicate or "")
    end
    return entries
end
return M
