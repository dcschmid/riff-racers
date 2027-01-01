-- Pure view-model of the solo results flow: three pages (RESULTS, PERFORMANCE, WHAT'S NEXT), their copy, buttons,
-- timelines and input gate. No gui calls, so tests/results_model.lua exercises every outcome. Progress comes only from
-- result.campaign (core/progression/campaign.lua report); this module never recomputes unlocks or trophies.
-- build() always returns the data of every page; `page` only selects the buttons, timeline and cues of the page on screen.
local standings=require "game.core.results.standings"
local select_model=require "game.ui.track_select.model"
local pages=require "game.ui.results.pages"
local M={MAX_ROWS=12,GUARD=.3,PAGES={"podium","results","performance","next"},thousands=pages.thousands}
M.copy={reveal="RACE RESULTS",best="NEW BEST",upgraded="TROPHY UPGRADED",unlocked="NEW TRACK UNLOCKED",
    world="WORLD COMPLETE",world_sub="EVERY TRACK CLEARED",perfect="PERFECT SET",perfect_sub="ALL GOLD",
    hint_next=pages.copy.hint_next,hint_final=pages.copy.hint_final}
M.TITLE={podium="PODIUM",results="RACE RESULTS",performance="PERFORMANCE",next="WHAT'S NEXT"}
local upper=pages.upper
function M.save_notice(result)
    return result and result.save_pending and "Progress earned. Saving is pending; retrying when you leave results." or nil
end
-- Rows [first,last] of the field that fit on screen, keeping the player visible for grids larger than `max`.
function M.window(list,max)
    max=max or M.MAX_ROWS
    local n=#list
    if n<=max then return 1,n end
    local player=1
    for i,row in ipairs(list) do if row.is_player then player=i end end
    local first=math.max(1,math.min(n-max+1,player-math.floor(max/2)))
    return first,first+max-1
end
-- Seconds behind the winner as "+1.700" (under a minute) or "+1:02.300"; nil for a tie or a missing time. Derived from the
-- committed total times only, never recomputed from the race.
local function gap_text(d)
    if not d or d<=0 then return nil end
    return d<60 and string.format("+%.3f",d) or "+"..standings.time(d)
end
M.gap_text=gap_text
local function leader_time(list)
    for _,x in ipairs(list) do if x.position==1 and x.status=="finished" then return x.total_time end end
end
local function field(list)
    local rows={}
    local first,last=M.window(list)
    local lead=leader_time(list)
    for i=first,last do
        local r=list[i]
        local finished=r.status=="finished"
        rows[#rows+1]={position=r.position,label=string.format("%02d",r.position),name=r.driver_name or "",player=r.is_player==true,
            time=finished and standings.time(r.total_time) or r.status=="dnf" and "DNF" or "RACING",
            gap=finished and r.position>1 and lead and r.total_time and gap_text(r.total_time-lead) or nil}
    end
    return rows,#list
end
-- The one extra line of the RESULTS statistics: WIN MARGIN (to the runner-up) for the winner, GAP TO 1ST for everyone else.
-- Only finished rows count; a missing time or a dead heat leaves the row out instead of inventing a number.
function M.margin_row(r)
    local winner,second,player
    for _,x in ipairs(r.standings or {}) do
        if x.status=="finished" and x.total_time then
            if x.position==1 then winner=x elseif x.position==2 then second=x end
        end
        if x.is_player then player=x end
    end
    if not winner or not player or player.status~="finished" or not player.total_time then return end
    if player.position==1 then
        local g=second and gap_text(second.total_time-winner.total_time)
        return g and {"WIN MARGIN",g} or nil
    end
    local g=gap_text(player.total_time-winner.total_time)
    return g and {"GAP TO 1ST",g} or nil
end
local function badges(cp)
    local list={}
    if not cp then return list end
    if cp.new_best then list[#list+1]={text=M.copy.best,kind="best"} end
    -- A first trophy is a new best, not an upgrade; only replacing an owned trophy is an upgrade.
    if cp.improved and cp.previous_trophy then list[#list+1]={text=M.copy.upgraded,kind="upgraded"} end
    return list
end
-- Banner priority: perfect set > world complete > new track. Each is reported once by the campaign core. The hint that
-- the next track is still locked is not a banner: it lives on the WHAT'S NEXT page (m.next.hint).
local function banner(cp,ctx,world_name)
    if not cp then return {kind="none"} end
    if cp.world_perfect then
        return {kind="perfect",kicker=cp.world_complete and M.copy.world or M.copy.perfect_sub,title=M.copy.perfect,sub=M.copy.perfect_sub.."  •  "..world_name}
    elseif cp.world_complete then
        return {kind="world",kicker=M.copy.world_sub,title=M.copy.world,sub=world_name}
    elseif cp.unlocked_id then
        local card=pages.track_card(ctx.catalog,cp.unlocked_id,true)
        return {kind="track",kicker=M.copy.unlocked,title=card and card.name or upper(cp.unlocked_id),texture=card and card.texture,
            sub=card and card.line or "",detail=card and card.detail or ""}
    end
    return {kind="none"}
end
-- Every finalized page offers the same exits. Details are optional; one Confirm repeats the race.
function M.buttons(cp,page)
    local list={{label="RACE AGAIN",command="retry"},{label="DIFFICULTY",command="results_difficulty"},
        {label="TRACK SELECT",command="results_tracks"}}
    if cp and cp.next_id and cp.next_open then list[#list+1]={label="NEXT TRACK",command="next_track"}
    elseif cp and not cp.next_id and cp.completed then list[#list+1]={label="WORLD SELECT",command="results_world"} end
    list[#list+1]={label=page=="podium" and "RESULTS" or page=="performance" and "WHAT'S NEXT" or page=="next" and "PODIUM" or "PERFORMANCE",command="results_next"}
    list[#list+1]={label="MAIN MENU",command="main_menu"}
    return list
end
-- A fixed entry guard prevents carry-over presses. Decorative reveals never extend it.
function M.gate(name,done,guard)
    if (guard or 0)>=M.GUARD then return "pass" end
    if not done then return (name=="confirm" or name=="back") and "skip" or "block" end
    return "block"
end
-- Seconds of one page's staged reveal. Stages overlap a little and are skipped when absent, so every page stays 0.8 - 3 s.
function M.timeline(m,page)
    local t={dim={0,.28}}
    local c
    if page=="podium" then
        t.rise={.08,.93};t.cast={.45,1.25};t.winner={1.1,1.6};t.note={1.35,1.75};c=1.5
    elseif page=="performance" then
        c=.12
        t.score={c,c+.55};c=c+.5
        t.rating={c-.1,c+.35};c=c+.3
        t.fans={c-.2,c+.4};c=c+.25
        if #m.challenges>0 then t.challenges={c,c+.35};c=c+.25 end
        if m.banner.kind~="none" then t.banner={c,c+.5};c=c+.35 end
    elseif page=="next" then
        t.fans={.1,.5};t.track={.3,.8};c=.6
    else
        t.position={.12,.6};c=.5
        if m.trophy then t.trophy={c,c+.45};c=c+.4 end
        if #m.badges>0 then t.badges={c,c+.3};c=c+.2 end
        t.stats={c,c+.35};c=c+.2
        t.field={c,c+.4};c=c+.3
    end
    t.buttons={c,c+.25};t.total=c+.25
    return t
end
local function cue_list(m,t,page)
    local cues={}
    if page=="podium" then
        cues[1]={t=.1,name="reveal"}
        if m.position<=3 then cues[#cues+1]={t=t.winner[1],name="trophy"} end
    elseif page=="performance" then
        cues[1]={t=.05,name="reveal"}
        if m.record then cues[#cues+1]={t=t.fans[1]+.2,name="record"} end
        if t.challenges then cues[#cues+1]={t=t.challenges[1],name="challenge"} end
        local kind=m.banner.kind
        if t.banner then cues[#cues+1]={t=t.banner[1],name=kind=="track" and "unlock" or kind} end
    elseif page=="next" then
        cues[1]={t=.05,name="reveal"}
    else
        cues[1]={t=t.position[1],name="reveal"}
        if t.trophy then cues[#cues+1]={t=t.trophy[1],name="trophy"} end
        if t.badges then cues[#cues+1]={t=t.badges[1],name="best"} end
    end
    return cues
end
-- Podium: places 1-3 of the finalized field. Only a finished row can stand on it (a DNF or unfinished racer never does,
-- so a small or thinned field leaves slots empty instead of inventing a result); gaps are measured to the winner.
function M.podium(r)
    local list,slots,winner=r.standings or {},{},nil
    for place=1,3 do
        local row
        for _,x in ipairs(list) do if x.position==place and x.status=="finished" then row=x;break end end
        local slot={place=place,filled=row~=nil}
        if row then
            slot.driver_id,slot.name,slot.kart=row.driver_id,upper(row.driver_name or ""),row.kart_name or ""
            slot.player=row.is_player==true;slot.time=standings.time(row.total_time)
            if place==1 then winner=row else slot.gap=gap_text(winner and row.total_time and winner.total_time and row.total_time-winner.total_time) end
        end
        slots[place]=slot
    end
    return slots
end
-- One honest line about the player's own race, whatever the place; the gap exists only for a finished, non-winning row.
function M.you_line(r)
    local winner
    for _,x in ipairs(r.standings or {}) do if x.position==1 and x.status=="finished" then winner=x end end
    for _,x in ipairs(r.standings or {}) do
        if x.is_player then
            if x.status~="finished" then return "YOU DID NOT FINISH" end
            local gap=x.position>1 and gap_text(winner and x.total_time and winner.total_time and x.total_time-winner.total_time)
            return "YOUR FINISH "..select_model.ordinal(x.position).."   "..standings.time(x.total_time)..(gap and ("   "..gap.." BEHIND THE WINNER") or "")
        end
    end
    return ""
end
-- BEST FINISH is the stored best (never this race's own result): "2ND — SILVER", or just the place below the podium.
local function best(cp)
    if not cp or not cp.best_position then return end
    local tier=cp.trophy
    return {label="BEST FINISH",value=select_model.ordinal(cp.best_position)..(tier and (" — "..upper(tier)) or ""),tier=tier}
end
-- ctx: {catalog,difficulty,profile}. r: a committed solo result (campaign report optional). page: "results" (default),
-- "performance" or "next".
function M.build(r,ctx,page)
    page=page or "results"
    local cp=r.campaign
    local track=ctx.catalog.track(r.track_id)
    local world=ctx.catalog.world(r.world_id or (track and track.world_id))
    local diff=ctx.difficulty.get(r.difficulty)
    local world_name=upper(world and world.config.name)
    local m={page=page,title=M.TITLE[page],track_id=r.track_id,position=r.player_position,ordinal=select_model.ordinal(r.player_position),world_name=world_name,
        track_name=upper(track and track.name or r.track_id),campaign=cp,badges=badges(cp),banner=banner(cp,ctx,world_name),
        buttons=M.buttons(cp,page),difficulty=upper(diff.name),record=r.record_broken==true,best=best(cp),
        challenges=pages.challenges(r),perf=pages.performance(r,diff),
        next=pages.next_up(cp,r,ctx,select_model.threshold())}
    if r.championship then
        m.buttons={{label="CHAMPIONSHIP STANDINGS",command="champ_standings"},
            {label=page=="performance" and "RESULTS" or "PERFORMANCE",command="results_next"},
            {label="MAIN MENU",command="main_menu"}}
    end
    m.kicker=world_name.."  •  "..m.track_name
    m.podium,m.you_line=M.podium(r),M.you_line(r)
    m.crowd=require("game.ui.hud.tokens").copy.crowd[({"gold","silver","bronze"})[r.player_position] or "none"]
    m.crowd_tier=({"gold","silver","bronze"})[r.player_position]
    local tier=cp and cp.race_trophy
    if tier then m.trophy={tier=tier,label=upper(tier).." TROPHY",track=r.track_id} end
    -- Page 1 shows only what the finish card did not: the clock, laps and standings. Score and difficulty are page 2.
    m.stats={{"RACE TIME",standings.time(r.total_time)},{"BEST LAP",standings.time(r.best_lap)},
        {"LAPS",tostring(r.lap_count or require("game.core.race.difficulty").get(r.difficulty).lap_count)}}
    local margin=M.margin_row(r)
    if margin then m.stats[#m.stats+1]=margin end
    if not r.already_awarded then
        m.fans={amount=r.progression_earned or 0,text="+"..M.thousands(r.progression_earned),
            total=ctx.profile and ctx.profile.fans and M.thousands(ctx.profile.fans) or nil}
    end
    m.field,m.field_size=field(r.standings or {})
    m.timeline=M.timeline(m,page)
    m.cues=cue_list(m,m.timeline,page)
    return m
end
return M
