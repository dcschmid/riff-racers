-- Pure view-model of the championship finale. The champion is the first row of the SERIES table (rules.table); the winner of
-- the last race is never consulted, so a race winner can never be shown as champion (tests/championship_finish.lua).
-- The recap (package 15) is read from the accepted run alone: the five stages in route order with each race's winner and the player's own
-- finish, the player's season and the state of the world's trophy. Nothing is awarded, saved or invented here.
local rules=require "game.core.championship.rules"
local definitions=require "game.core.racers.definitions"
local select_model=require "game.ui.track_select.model"
local M={}
local function name(id) local d=definitions.driver(id);return d and d.display_name or id end
local function upper(s) return string.upper(s or "") end
-- "1 WIN", "0 WINS", "4 WINS": the finale said "1 WINS" on the plates, the verdict card and the headline.
function M.wins(n) return n.." "..(n==1 and "WIN" or "WINS") end
-- The words of the recap and the finale's controls; tests/ui_text_fit.lua measures them against the geometry below.
M.WORDS={recap="RECAP & STANDINGS",close="CLOSE RECAP",stages="THE FIVE STAGES",season="YOUR SEASON",wins="STAGE WINS",podiums="PODIUMS",points="POINTS",
    winner="WINNER",you="YOU",nobody="NO CLASSIFIED FINISHER"}
-- The player's result in a stage when the race was not finished: the short word of the status (the classification knows three).
local STATUS={dnf="DNF",dsq="DSQ",disqualified="DSQ"}
-- Geometry of the recap column (canvas units), the left half of the full-width overlay (finish_tables.lua): five rows, each a thumbnail of the stage, its name
-- with the winner under it and the player's own finish at the right; under them the player's season (three tiles) and the trophy line.
M.RECAP={x=70,w=550,top=580,pitch=56,h=52,thumb={x=8,w=72,h=40},name_x=94,name_w=290,result_x=400,result_w=140,
    season_y=312,tile_y=266,tile_h=56,tile_gap=10,trophy_y=198,trophy_h=48}
-- The footer help line of the finale. Esc / B skips the show while it plays, closes the recap while it is open, and after the show leaves for the hub (the same
-- command as CELEBRATE & CONTINUE: it is "back" on that screen); it used to say SKIP SHOW in all three states.
function M.footer(open,running)
    local last=open and M.WORDS.close or running and "SKIP SHOW" or "CONTINUE"
    return "ENTER / A  CONTINUE    Y / TAB  "..(open and M.WORDS.close or M.WORDS.recap).."    ESC / B  "..last
end
-- One entry per race of the series, in route order. A race the run has no result for (a series that is not complete) is listed as not done; the finale only
-- ever receives a completed series, so every entry is done there. winner_id is the driver classified first; nil when nobody finished that race.
function M.stages(run)
    local catalog=require "game.content.catalog"
    local out={}
    for i,track_id in ipairs(run.track_ids) do
        local track=catalog.track(track_id)
        local s={index=i,track_id=track_id,name=upper(track and track.name or track_id),texture=track and track.texture,done=false}
        local race=run.results[i]
        if race then
            s.done=true
            for _,r in ipairs(race.rows) do
                if r.position==1 and r.status=="finished" then s.winner_id=r.driver_id;s.winner_name=upper(name(r.driver_id)) end
                if r.driver_id==run.driver_id then s.status=r.status;s.place=r.position;s.points=r.points end
            end
            s.winner_is_player=s.winner_id==run.driver_id
            -- The player's finish in words: "3RD", or the status of a race that was not finished.
            s.result=s.status=="finished" and select_model.ordinal(s.place) or s.status and (STATUS[s.status] or upper(s.status)) or nil
        end
        out[i]=s
    end
    return out
end
-- The state of the world's trophy for this series, from the career record the production rules wrote (career.complete); read only. earned: this very series won
-- it; held: the player won the title, the trophy was already in the room from an earlier series on this difficulty; open: not won, and what earns it. nil: the
-- player won the title but the record holds no trophy (cannot happen with the production rules), so no claim is made.
function M.trophy(run,world,profile,player_is_champion)
    local tier=require("game.core.race.difficulty").get(run.difficulty).name
    local title=upper(world and world.trophy_name or "CHAMPION TROPHY")
    local tiers=profile and profile.career and profile.career.worlds and profile.career.worlds[run.world_id]
    local bucket=tiers and tiers[run.difficulty]
    if player_is_champion then
        local award=bucket and bucket.trophy
        if not award then return nil end
        if award.instance_id==run.instance_id then return {kind="earned",title=title.." EARNED",line=upper(tier)} end
        return {kind="held",title=title,line="ALREADY IN YOUR TROPHY ROOM"}
    end
    return {kind="open",title=title,line="WIN THE TITLE ON "..upper(tier).." TO EARN IT"}
end
function M.build(run,world,profile)
    local rows=rules.table(run)
    local champion=rows[1]
    local m={rows=rows,slots={},champion={driver_id=champion.driver_id,name=string.upper(name(champion.driver_id)),points=champion.points,wins=champion.wins}}
    m.kicker=string.upper(world and world.name or "CHAMPIONSHIP").." / FINAL SHOW"
    for i=1,math.min(3,#rows) do
        local r=rows[i];m.slots[i]={place=i,driver_id=r.driver_id,name=string.upper(name(r.driver_id)),points=r.points,wins=r.wins,filled=true}
    end
    for _,r in ipairs(rows) do
        if r.driver_id==run.driver_id then
            m.you={place=r.position,points=r.points,wins=r.wins,podiums=r.podiums,ordinal=select_model.ordinal(r.position),behind=champion.points-r.points}
        end
    end
    m.player_is_champion=m.you~=nil and m.you.place==1
    m.title="WORLD CHAMPION"
    m.sub=(m.player_is_champion and "YOU WON THE TITLE / " or "")..m.champion.points.." POINTS / "..M.wins(m.champion.wins)
    if m.player_is_champion then m.verdict="TITLE WON"
    else m.verdict=m.you and (m.you.behind>0 and (m.you.behind.." PTS BEHIND") or "LEVEL ON POINTS") or "" end
    m.reveal="AND THE WORLD CHAMPION IS..."
    m.stages=M.stages(run)
    m.trophy=M.trophy(run,world,profile,m.player_is_champion)
    return m
end
return M
