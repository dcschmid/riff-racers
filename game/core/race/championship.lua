-- A pure future-mode adapter; race scores and Fans never become championship points.
local M={}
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
