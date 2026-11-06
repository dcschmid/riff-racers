-- Shared series adapter. The existing co-op new/add API remains compatible;
-- world-series managers use the same exported finalized classification/countback rules.
local rules=require "game.core.championship.rules"
local M={maximum=rules.maximum,grid=rules.grid,score=rules.score,classify=rules.classify,table=rules.table,movements=rules.movements}
function M.new(id) return {id=id,races={},standings={}} end
function M.add(championship,result)
    if championship.races[result.race_id] then return false end
    championship.races[result.race_id]=result.track_id
    for _,row in ipairs(result.standings) do
        local s=championship.standings[row.entrant_id] or {entrant_id=row.entrant_id,driver_id=row.driver_id,points=0,wins=0,podiums=0}
        if row.status=="finished" then
            s.points=s.points+row.championship_points
            s.wins=s.wins+(row.position==1 and 1 or 0);s.podiums=s.podiums+(row.position<=3 and 1 or 0)
        end
        championship.standings[row.entrant_id]=s
    end
    return true
end
return M
