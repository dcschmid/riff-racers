-- Pure data for the 3D podium scenes. Race podium: the three best FINISHERS of one classification. Final: the three best of the
-- championship table. The two are never mixed: a race winner is not a champion until the series table says so.
local M={}
local function slot(place,id,status,extra)
    local s={place=place,driver_id=id,status=status or "finished"}
    for k,v in pairs(extra or {}) do s[k]=v end
    return s
end
-- result.standings rows: {driver_id, position, status, total_time, championship_points}. Only finished racers can stand on it.
function M.race(result,player_id)
    local slots,finished={},{}
    for _,row in ipairs(result.standings or {}) do if row.status=="finished" then finished[#finished+1]=row end end
    table.sort(finished,function(a,b) return a.position<b.position end)
    for i=1,math.min(3,#finished) do
        local r=finished[i];slots[i]=slot(i,r.driver_id,r.status,{position=r.position,time=r.total_time,points=r.championship_points})
    end
    local mine
    for _,row in ipairs(result.standings or {}) do if row.driver_id==player_id then mine=row end end
    -- call: a photo or close finish of the podium (close_finish.lua), played as one soft flash of the stage light when the winner appears.
    local data={kind="race",slots=slots,player=mine and {driver_id=player_id,place=mine.position,status=mine.status},call=require("game.ui.championship.close_finish").of(result)}
    -- rival: the quarrel of this race (result.rival, display-only; app/result.lua), for the podium's gestures. Only with a player in the result.
    if mine and type(result.rival)=="table" and result.rival.driver_id then data.rival={player=player_id,driver_id=result.rival.driver_id,peak=result.rival.peak} end
    if mine and not (mine.status=="finished" and mine.position<=3) then data.outside=data.player end
    return data
end
-- rows: rules.table(run) (position, driver_id, points, wins).
function M.final(rows,player_id)
    local slots={}
    for i=1,math.min(3,#rows) do slots[i]=slot(i,rows[i].driver_id,"finished",{points=rows[i].points,wins=rows[i].wins}) end
    local data={kind="final",slots=slots}
    for _,row in ipairs(rows) do
        if row.driver_id==player_id then
            data.player={driver_id=player_id,place=row.position,status="finished",points=row.points}
            if row.position>3 then data.outside=data.player end
        end
    end
    return data
end
return M
