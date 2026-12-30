-- Synthetic capacity fixture only; never saved or shown as gameplay data.
local M={}
local function copy(v)
    if type(v)~="table" then return v end
    local out={};for k,x in pairs(v) do out[k]=copy(x) end;return out
end
function M.check()
    local profile=require "game.core.progression.profile"
    local manager=require "game.core.championship.manager"
    local rules=require "game.core.championship.rules"
    local sample=profile.sanitize({});local run=manager.start(sample,"metal","daniel_stormforge","headliner")
    for i=1,5 do
        local rows={}
        for pos,id in ipairs(run.driver_ids) do rows[pos]={driver_id=id,position=pos,status="finished",points=rules.score(pos,"finished")} end
        run.results[i]={race_id=manager.race_id(run,i),track_id=run.track_ids[i],rows=rows}
    end
    run.completed=true;run.champion_id=run.driver_ids[1]
    require("game.core.progression.career").complete(sample,run)
    local bucket=sample.career.worlds.metal.headliner
    bucket.trophy=copy(bucket.best_points) -- Exercise all three bounded record slots even when the actual fixture lost.
    local p=profile.sanitize({})
    for wi=1,10 do
        local world="world_"..wi
        p.championships.active[world]=copy(run);p.career.worlds[world]={}
        for _,d in ipairs(require("game.core.race.difficulty").data) do p.career.worlds[world][d.id]=copy(bucket) end
        for ti=1,5 do
            local record={best_total=1000,best_lap=100,best_riff=100000,best_rating="showstopper",best_position=1,layout=3,totals={}}
            for _,d in ipairs(require("game.core.race.difficulty").data) do record.totals[tostring(d.lap_count)]=1000 end
            local entry={overall=record,difficulties={}}
            for _,d in ipairs(require("game.core.race.difficulty").data) do entry.difficulties[d.id]=copy(record) end
            p.records[world.."_track_"..ti]=entry
        end
    end
    local bytes=#sys.serialize(p)
    assert(bytes<512*1024,"Ten-world career exceeds Defold's serialization capacity")
    print("CHAMP_SAVE_CAPACITY bytes="..bytes.." limit=524288 worlds=10 records=50")
end
return M
