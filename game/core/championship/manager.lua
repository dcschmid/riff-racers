local worlds=require "game.core.championship.worlds"
local rules=require "game.core.race.championship"
local career=require "game.core.progression.career"
local difficulty=require "game.core.race.difficulty"
local M={}
function M.active(profile,world_id) return profile.championships.active[world_id] end
function M.next(run) return run.track_ids[#run.results+1] end
function M.race_id(run,index) return run.instance_id.."/race/"..(index or #run.results+1) end
function M.start(profile,world_id,driver_id,diff,replace)
    local w=worlds.get(world_id);local ids=rules.grid();local found=false
    for _,id in ipairs(ids) do found=found or driver_id==id end
    if not w or not found or #ids~=12 or difficulty.index(diff)==0 then return nil,"Invalid championship configuration." end
    local old=M.active(profile,world_id)
    if old and not old.completed and not replace then return nil,"Confirm replacing this world's active championship." end
    profile.championships.sequence=profile.championships.sequence+1
    local sequence=profile.championships.sequence
    local tracks={};for i,id in ipairs(w.track_ids) do tracks[i]=id end
    local run={instance_id=string.format("wc:%s:%d:%d",world_id,os.time(),sequence),sequence=sequence,championship_id=w.id,
        world_id=world_id,difficulty=diff,driver_id=driver_id,driver_ids=ids,track_ids=tracks,results={},
        started_at=os.time(),updated_at=os.time(),completed=false,ceremony_seen=false,current_race_index=1,completed_race_ids={}}
    profile.championships.active[world_id]=run
    career.bucket(profile,world_id,diff).attempts=career.bucket(profile,world_id,diff).attempts+1
    return run
end
-- Pure validation first; the owning finish transaction saves this together with Fans/records/campaign.
function M.accept(profile,result)
    local context=result.championship
    if type(context)~="table" then return false,"Not a championship result." end
    local run=M.active(profile,result.world_id)
    if not run or context.instance_id~=run.instance_id then return false,"This championship is no longer active." end
    if run.completed_race_ids[result.race_id] then return false,"already_classified" end
    local index=#run.results+1
    if run.completed or context.race_index~=index or result.race_id~=M.race_id(run) or result.track_id~=M.next(run)
        or result.driver_id~=run.driver_id or result.difficulty~=run.difficulty or result.mode~="solo"
        or result.lap_count~=difficulty.get(run.difficulty).lap_count or result.finalized~=true then
        return false,"Result does not match the locked championship race."
    end
    local rows,err=rules.classify(result.standings,run.driver_ids)
    if not rows then return false,err end
    run.results[index]={race_id=result.race_id,track_id=result.track_id,rows=rows}
    run.completed_race_ids[result.race_id]=true;run.current_race_index=index+1;run.updated_at=os.time()
    run.completed=index==#run.track_ids
    if run.completed then run.champion_id=rules.table(run)[1].driver_id;career.complete(profile,run) end
    return true
end
return M
