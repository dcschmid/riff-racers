-- Pure series rules. Stable driver identities survive shuffled race entrant slots.
local points=require("game.content.foundation.results").championship_points
local definitions=require "game.core.racers.definitions"
local M={points=points}
function M.maximum(races) return (points[1] or 0)*races end
function M.grid()
    local ids={};for _,id in ipairs(definitions.order) do if definitions.available(id) then ids[#ids+1]=id end end
    return ids
end
function M.score(position,status) return status=="finished" and (points[position] or 0) or 0 end
-- Accept only a complete, immutable classification, including explicit DNF/DSQ entries.
function M.classify(rows,driver_ids)
    if type(rows)~="table" or #rows~=#driver_ids then return nil,"The final field must contain twelve drivers." end
    local expected,seen,positions,out={},{},{},{}
    for _,id in ipairs(driver_ids) do expected[id]=true end
    for _,r in ipairs(rows) do
        if type(r)~="table" or not expected[r.driver_id] or seen[r.driver_id] then return nil,"Invalid or duplicate driver." end
        local p=r.position
        if type(p)~="number" or p~=math.floor(p) or p<1 or p>#driver_ids or positions[p] then return nil,"Invalid final position." end
        if r.status~="finished" and r.status~="dnf" and r.status~="dsq" and r.status~="disqualified" then return nil,"The field has not been finalized." end
        seen[r.driver_id]=true;positions[p]=true
        out[#out+1]={driver_id=r.driver_id,position=p,status=r.status,points=M.score(p,r.status)}
    end
    table.sort(out,function(a,b) return a.position<b.position end)
    return out
end
function M.table(run)
    local map,list={},{}
    for _,id in ipairs(run.driver_ids) do
        local row={driver_id=id,points=0,last_points=0,finishes={},last_position=13,wins=0,podiums=0}
        for i=1,12 do row.finishes[i]=0 end
        map[id]=row;list[#list+1]=row
    end
    for _,race in ipairs(run.results) do
        for _,r in ipairs(race.rows) do
            local s=map[r.driver_id]
            s.points=s.points+r.points;s.last_points=r.points
            s.last_position=r.status=="finished" and r.position or 13
            if r.status=="finished" then
                s.finishes[r.position]=s.finishes[r.position]+1
                s.wins=s.wins+(r.position==1 and 1 or 0);s.podiums=s.podiums+(r.position<=3 and 1 or 0)
            end
        end
    end
    table.sort(list,function(a,b)
        if a.points~=b.points then return a.points>b.points end
        for i=1,12 do if a.finishes[i]~=b.finishes[i] then return a.finishes[i]>b.finishes[i] end end
        if a.last_position~=b.last_position then return a.last_position<b.last_position end
        return a.driver_id<b.driver_id
    end)
    for i,s in ipairs(list) do s.position=i end
    return list
end
function M.movements(run)
    local list=M.table(run)
    if #run.results<=1 then return list end
    local previous={driver_ids=run.driver_ids,results={}}
    for i=1,#run.results-1 do previous.results[i]=run.results[i] end
    local positions={};for i,r in ipairs(M.table(previous)) do positions[r.driver_id]=i end
    for _,r in ipairs(list) do r.change=positions[r.driver_id]-r.position end
    return list
end
return M
