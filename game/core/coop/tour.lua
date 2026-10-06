local config=require "game.content.foundation.coop"
local cups=require "game.content.foundation.championships"
local championship=require "game.core.race.championship"
local M={serial=0}
function M.tracks(id) return cups[config.tours[id].championship].races end
function M.start(profile,id,difficulty,assists,humans)
    M.serial=M.serial+1
    local locked={};for key,value in pairs(assists) do locked[key]=value end
    local stamp=socket and socket.gettime and math.floor(socket.gettime()*1000) or os.time()
    local run={id=id,run_id=tostring(stamp)..":"..M.serial,legs={},difficulty=difficulty,assists=locked,humans=humans,
        p1_points=0,p2_points=0,team_points=0,riff_score=0,fans=0,rewards={},championship=championship.new(id)}
    profile.coop_tours.active=run;return run
end
function M.next(run) return M.tracks(run.id)[#run.legs+1] end
function M.apply(profile,result)
    local run=profile.coop_tours.active
    if not result.tour or not run or run.run_id~=result.tour.run_id or result.tour.leg~=#run.legs+1 then return end
    championship.add(run.championship,result)
    local leg={race_id=result.race_id,track_id=result.track_id,p1_points=0,p2_points=0,
        riff_score=result.team_riff_score,fans=result.progression_earned}
    for _,row in ipairs(result.standings) do
        if row.player_slot==1 then leg.p1_points=row.championship_points end
        if row.player_slot==2 then leg.p2_points=row.championship_points end
    end
    run.legs[#run.legs+1]=leg
    run.p1_points=run.p1_points+leg.p1_points;run.p2_points=run.p2_points+leg.p2_points
    run.team_points=run.p1_points+run.p2_points;run.riff_score=run.riff_score+leg.riff_score;run.fans=run.fans+leg.fans
    for _,reward in ipairs(result.rewards_unlocked) do run.rewards[reward.id]=true end
    run.rating="Completed"
    for _,tier in ipairs(config.tours[run.id].thresholds) do if run.team_points>=tier.points then run.rating=tier.name end end
    result.tour_summary=run
    if not M.next(run) then
        run.completed=true
        profile.coop_tours.completed[run.id]=profile.coop_tours.completed[run.id] or {}
        local old=profile.coop_tours.completed[run.id][run.difficulty]
        if not old or old.team_points<run.team_points then profile.coop_tours.completed[run.id][run.difficulty]=run end
        profile.coop_tours.active=nil
    end
end
return M
