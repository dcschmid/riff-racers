local config=require "game.content.foundation.results"
local M={}
function M.points(position,championship)
    local list=championship and config.championship_points or config.position_rewards
    return list[position] or (championship and config.championship_tail or config.position_tail)
end
function M.snapshot(session,final)
    local standings={}
    for i,d in ipairs(session.race.drivers) do
        local e=session.entries and session.entries[i] or {}
        local p=session.participants and session.participants[i]
        standings[#standings+1]={entrant_id=session.mode=="coop" and p and p.id or e.entrant_id or "entrant_"..i,participant_id=p and p.id,driver_id=e.driver,kart_id=e.kart,
            driver_name=e.display_name or "Driver "..i,kart_name=e.kart_name or "Kart",
            position=d.position,is_player=p and p.type=="human" or (not p and i==1),
            participant_type=p and p.type or (i==1 and "human" or "ai"),player_slot=p and p.player_slot,
            riff_score=session.scoring and session.scoring[i].total or 0,
            status=d.finished and "finished" or (final and "dnf" or "racing"),
            total_time=d.finish_time,best_lap=d.best_lap,laps=d.laps,progress=d.progress or d.passed or 0,
            championship_points=d.finished and M.points(d.position,true) or 0}
    end
    table.sort(standings,function(a,b) return a.position<b.position end)
    return standings
end
function M.time(seconds)
    if not seconds then return "—" end
    local ms=math.floor(seconds*1000+.5)
    return string.format("%d:%02d.%03d",math.floor(ms/60000),math.floor(ms/1000)%60,ms%1000)
end
return M
