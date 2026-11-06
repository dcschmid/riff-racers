-- Bounded personal records, separate from every series' twelve-driver classification.
local M={}
function M.bucket(profile,world,diff)
    local worlds=profile.career.worlds;worlds[world]=worlds[world] or {}
    local tiers=worlds[world];tiers[diff]=tiers[diff] or {attempts=0,completed=0,titles=0,race_wins=0,podiums=0,races=0,last_sequence=0}
    return tiers[diff]
end
function M.complete(profile,run)
    if run.completed~=true or #run.results~=#run.track_ids then return false end
    local b=M.bucket(profile,run.world_id,run.difficulty)
    if run.sequence<=b.last_sequence then return false end
    local player
    for _,row in ipairs(require("game.core.championship.rules").table(run)) do if row.driver_id==run.driver_id then player=row end end
    local result={instance_id=run.instance_id,sequence=run.sequence,driver_id=run.driver_id,world_id=run.world_id,difficulty=run.difficulty,
        points=player.points,position=player.position,wins=player.wins,podiums=player.podiums,completed_at=run.updated_at,
        champion_id=run.champion_id,races={}}
    for i,race in ipairs(run.results) do
        for _,row in ipairs(race.rows) do
            if row.driver_id==run.driver_id then result.races[i]={track_id=race.track_id,position=row.position,status=row.status,points=row.points} end
        end
    end
    b.completed=b.completed+1;b.titles=b.titles+(player.position==1 and 1 or 0)
    b.race_wins=b.race_wins+player.wins;b.podiums=b.podiums+player.podiums;b.races=b.races+#run.results
    b.last_sequence=run.sequence
    if not b.best_points or result.points>b.best_points.points or result.points==b.best_points.points and result.position<b.best_points.position then b.best_points=result end
    if not b.best_finish or result.position<b.best_finish.position or result.position==b.best_finish.position and result.points>b.best_finish.points then b.best_finish=result end
    if player.position==1 and not b.trophy then b.trophy=result end
    return true
end
function M.overview(profile,filter,world_id)
    local out={points=0,titles=0,race_wins=0,podiums=0,completed=0,races=0,attempts=0,best_finish=nil,worlds_won=0}
    local available={};for _,w in ipairs(require("game.core.championship.worlds").available()) do available[w.world_id]=true end
    for world,tiers in pairs(profile.career.worlds) do
        if not world_id or world==world_id then
            local won=false
            for diff,b in pairs(tiers) do if not filter or filter==diff then
                -- Records of temporarily absent DLC are retained, but its points are not counted as installed content.
                if available[world] then out.points=out.points+(b.best_points and b.best_points.points or 0) end
                for _,key in ipairs({"titles","race_wins","podiums","completed","races","attempts"}) do out[key]=out[key]+b[key] end
                if b.best_finish then out.best_finish=math.min(out.best_finish or 13,b.best_finish.position) end
                won=won or b.trophy~=nil
            end end
            if won then out.worlds_won=out.worlds_won+1 end
        end
    end
    return out
end
function M.record(profile,world_id,filter)
    local out={won={},best_points=nil,best_finish=nil}
    for _,d in ipairs(require("game.core.race.difficulty").data) do
        local diff=d.id;local b=(profile.career.worlds[world_id] or {})[diff] or {}
        if not filter or diff==filter then
        if b.trophy then out.won[diff]=b.trophy end
        if b.best_points and (not out.best_points or b.best_points.points>out.best_points.points) then out.best_points=b.best_points end
        if b.best_finish and (not out.best_finish or b.best_finish.position<out.best_finish.position) then out.best_finish=b.best_finish end
    end end
    return out
end
return M
