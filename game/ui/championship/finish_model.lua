-- Pure view-model of the combined championship race finish (podium + result + next race). Everything is read from the
-- finalized result and the accepted run; nothing is awarded, saved or recomputed here (tests/championship_finish.lua).
local results_model=require "game.ui.results.model"
local standings=require "game.core.results.standings"
local rules=require "game.core.championship.rules"
local select_model=require "game.ui.track_select.model"
local close_finish=require "game.ui.championship.close_finish"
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
local function points(n) return n.." "..(n==1 and "PT" or "PTS") end
-- The series standing in words, from the two numbers the table already holds (own points, and the points of the driver ahead or, for the leader, of the
-- runner-up). A tie is said as a tie: the order of equal points comes from the documented tie-break (core/championship/rules.lua), never invented here.
-- leader: the player heads the table; lead: points to the runner-up (leader) or to the leader (everyone else); nil when the table has no such driver.
function M.series_line(leader,lead)
    if not lead then return nil end
    if leader then return lead>0 and ("LEADING BY "..points(lead)) or "TIED FOR THE LEAD" end
    return lead>0 and (points(lead).." BEHIND 1ST") or "TIED WITH 1ST"
end
-- The movement of the series standing ("UP 2 FROM #6"), nil when the place did not change. It has its own line: appended to the standing it did not fit the card
-- ("SERIES #12 / 0 PTS  DOWN 1" is 241 units, the column 222) and was cut for every driver who dropped a place.
function M.move_line(from,position)
    if not from or not position or from==position then return nil end
    return (from>position and "UP "..(from-position) or "DOWN "..(position-from)).." FROM #"..from
end
-- The exits of a Quick Race finish in one row (RACE AGAIN first and wide, then the rest): x and width of each button, the label size and the left padding.
-- The padding (the skin's own 38) leaves room for the focus arrow that every skin button draws from x + 17, about 14 wide: with 16 units (measured on the unchanged
-- build) the arrow sat on the first letter of the focused button. The rest of the row is 18 units (the floor) so that the longest exit still fits beside the arrow.
M.EXIT={x=60,right=1220,gap=10,first=250,pad=38,size_first=24,size_rest=18,h=54}
function M.exit_row(count)
    local rest=count>1 and (M.EXIT.right-M.EXIT.x-M.EXIT.first-M.EXIT.gap*(count-1))/(count-1) or 0
    local out,x={},M.EXIT.x
    for i=1,count do
        local w=i==1 and M.EXIT.first or rest
        out[i]={x=x,w=w,size=i==1 and M.EXIT.size_first or M.EXIT.size_rest,pad=M.EXIT.pad}
        x=x+w+M.EXIT.gap
    end
    return out
end
-- The two small buttons under the card of a Quick Race (FULL RESULTS, SAVED HIGHLIGHTS) and the rival lines hang in the column left of the podium's second step,
-- which starts at x 285: a button 262 wide reached into it as soon as the card grew by a line. w 216 ends at x 276. Rows are placed from the card's bottom edge.
M.SIDE={x=60,w=216,h=40,gap=8,pad=38,size=18}
-- The rival of this race (result.rival: a read of the live rivalry record, see app/result.lua; never saved) and where that racer finished relative to the player,
-- as the two short lines under the card. nil without a rival, with a rival that is not in the classification, or without the player in it.
function M.rival(result)
    local rival=type(result)=="table" and result.rival
    if type(rival)~="table" then return nil end
    local you,other
    for _,r in ipairs(result.standings or {}) do
        if r.driver_id==result.driver_id then you=r elseif r.driver_id==rival.driver_id then other=r end
    end
    if not you or not other then return nil end
    local known=require("game.core.racers.definitions")
    local name=upper(known.driver(other.driver_id) and known.short_name(other.driver_id) or other.driver_name or (tostring(other.driver_id):gsub("_"," ")))
    local detail
    if other.status=="dnf" then detail="DID NOT FINISH"
    elseif other.status=="dsq" then detail="DISQUALIFIED"
    elseif you.status~="finished" then detail="FINISHED "..select_model.ordinal(other.position)
    else
        local places=math.abs(other.position-you.position)
        detail=places.." "..(places==1 and "PLACE" or "PLACES").." "..(other.position<you.position and "AHEAD" or "BEHIND")
    end
    return {driver_id=other.driver_id,name=name,title="RIVAL: "..name,detail=detail}
end
-- The footer help of the finish screen. CLOSE TABLES is only a key's meaning while the tables are open; before that Esc / B does nothing.
function M.footer(label,tables_open)
    local confirm="ENTER / A  "..label
    if tables_open then return confirm.."    Y / TAB / ESC / B  CLOSE TABLES" end
    return confirm.."    Y / TAB  FULL RESULTS"
end
-- Is this entry of the finish screen a repeat of one the player has seen? carried: the race id the screen itself carried over from its previous build (survives only a rebuild
-- of the same screen: the PERFORMANCE page and back, a controller change), seen: the race id of the last finish screen entered at all (state.finish_seen; it also survives a
-- detour through another screen: SAVED HIGHLIGHTS and back, which replayed the whole 3D show, flash included, before package 13). A repeat shows the final state at once.
function M.replay(carried,seen,race_id)
    return carried==race_id or (race_id~=nil and seen==race_id)
end
-- track: catalog entry (name, display); next_track: catalog entry of the following race or nil after the last one.
function M.build(result,run,track,next_track)
    local m={slots=results_model.podium(result),race_rows=race_rows(result),table_rows=rules.movements(run),completed=run.completed,rival=M.rival(result),call=close_finish.of(result)}
    m.kicker=upper(track and track.name or result.track_id).." / RACE "..#run.results.." OF "..#run.track_ids
    local winner=m.slots[1]
    m.title=winner.filled and (winner.name.." WINS") or "NO CLASSIFIED FINISHER"
    m.subtitle=winner.filled and ("RACE WINNER   "..winner.time) or ""
    m.winner_is_player=winner.filled and winner.player==true
    local own
    for _,r in ipairs(m.table_rows) do if r.driver_id==run.driver_id then own=r end end
    for _,r in ipairs(m.race_rows) do if r.player then m.you=r end end
    if m.you then
        -- The card says whose finish it is; the gap to the winner already carries its meaning (the full sentence was cut to "+10.200 BEHI...").
        m.you.tone=tone(m.you.position,m.you.status);m.you.line=(results_model.you_line(result):gsub(" BEHIND THE WINNER",""))
        m.you.ordinal=select_model.ordinal(m.you.position)
    end
    if own then
        local leader=m.table_rows[1].driver_id==run.driver_id
        -- lead: the leader's margin over the runner-up, everyone else's distance to the leader (both read from the series table).
        local other=leader and m.table_rows[2] or m.table_rows[1]
        local lead=other and (leader and own.points-other.points or other.points-own.points) or nil
        m.series={position=own.position,from=own.position+(own.change or 0),points=own.points,gained=own.last_points,
            leader=leader,gap=m.table_rows[1].points-own.points,lead=lead,line=M.series_line(leader,lead)}
        m.series.move=M.move_line(m.series.from,m.series.position)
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
    local m={quick=true,slots=rm.podium,race_rows=race_rows(result),buttons=rm.buttons,kicker=rm.kicker.."  /  "..rm.difficulty,extra={},rival=M.rival(result),call=close_finish.of(result)}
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
    -- Riff Rewind: the saved highlights (the library the track select offers) one step from the finish. A Quick Race only: a championship race has no track
    -- select to land on after a watched highlight, and its next race must not be started from there (app/rewind_flow.lua).
    m.library={label="SAVED HIGHLIGHTS",command="rewind_library"}
    return m
end
return M
