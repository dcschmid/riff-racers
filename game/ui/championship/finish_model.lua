-- Pure view-model of the combined championship race finish (podium + result + next race). Everything is read from the
-- finalized result and the accepted run; nothing is awarded, saved or recomputed here (tests/championship_finish.lua).
local results_model=require "game.ui.results.model"
local standings=require "game.core.results.standings"
local rules=require "game.core.championship.rules"
local select_model=require "game.ui.track_select.model"
local M={}
local function upper(s) return string.upper(s or "") end
local function tone(place,status)
    if status~="finished" then return "out" end
    if place==1 then return "win" elseif place<=3 then return "podium" elseif place<=6 then return "mid" end
    return "low"
end
local function race_rows(result)
    local rows={}
    for i,r in ipairs(result.standings) do
        rows[i]={position=r.position,driver_id=r.driver_id,status=r.status,player=r.driver_id==result.driver_id,
            value=r.status=="finished" and standings.time(r.total_time) or upper(r.status),points=r.championship_points or 0}
    end
    return rows
end
-- track: catalog entry (name, display); next_track: catalog entry of the following race or nil after the last one.
function M.build(result,run,track,next_track)
    local m={slots=results_model.podium(result),race_rows=race_rows(result),table_rows=rules.movements(run),completed=run.completed}
    m.kicker=upper(track and track.name or result.track_id).." / RACE "..#run.results.." OF "..#run.track_ids
    local winner=m.slots[1]
    m.title=winner.filled and (winner.name.." WINS") or "NO CLASSIFIED FINISHER"
    m.subtitle=winner.filled and ("RACE WINNER   "..winner.time) or ""
    m.winner_is_player=winner.filled and winner.player==true
    local own
    for _,r in ipairs(m.table_rows) do if r.driver_id==run.driver_id then own=r end end
    for _,r in ipairs(m.race_rows) do if r.player then m.you=r end end
    if m.you then
        m.you.tone=tone(m.you.position,m.you.status);m.you.line=results_model.you_line(result)
        m.you.ordinal=select_model.ordinal(m.you.position)
    end
    if own then
        m.series={position=own.position,from=own.position+(own.change or 0),points=own.points,gained=own.last_points,
            leader=m.table_rows[1].driver_id==run.driver_id,gap=m.table_rows[1].points-own.points}
    end
    if run.completed then
        m.primary={label="CHAMPIONSHIP FINALE",command="champ_ceremony",hint="THE FINAL STANDINGS DECIDE THE CHAMPION"}
    else
        m.primary={label="NEXT RACE",command="champ_next",hint=next_track and ("UP NEXT: "..upper(next_track.name)) or ""}
    end
    return m
end
-- Quick Race: the same podium screen for a finalized solo race outside a championship. Exits, badges and the campaign banner come from
-- the results model (nothing is recomputed here); ctx={catalog,difficulty,profile}.
function M.quick(result,ctx)
    local rm=results_model.build(result,ctx,"podium")
    local m={quick=true,slots=rm.podium,race_rows=race_rows(result),buttons=rm.buttons,kicker=rm.kicker.."  /  "..rm.difficulty,extra={}}
    local winner=m.slots[1]
    m.winner_is_player=winner.filled and winner.player==true
    m.title=winner.filled and (winner.name.." WINS") or "NO CLASSIFIED FINISHER"
    for _,r in ipairs(m.race_rows) do if r.player then m.you=r end end
    if m.you then m.you.tone=tone(m.you.position,m.you.status);m.you.line=(rm.you_line:gsub(" BEHIND THE WINNER",""));m.you.ordinal=rm.ordinal end
    -- At most two honest lines of campaign news, in priority order: trophy, unlocked track / world news, new best, fans earned.
    local news={}
    if rm.trophy then news[#news+1]={text=rm.trophy.label,tone="gold"} end
    if rm.banner.kind~="none" then news[#news+1]={text=rm.banner.kind=="track" and ("NEW: "..rm.banner.title) or rm.banner.title,tone="cyan"} end
    for _,b in ipairs(rm.badges) do news[#news+1]={text=b.text,tone="gold"} end
    if rm.fans and rm.fans.amount>0 then news[#news+1]={text=rm.fans.text.." FANS",tone="cyan"} end
    for i=1,math.min(2,#news) do m.extra[i]=news[i] end
    m.primary={label=rm.buttons[1].label,command=rm.buttons[1].command,hint=""}
    return m
end
return M
