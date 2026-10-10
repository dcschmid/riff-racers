-- Pure data of the second and third results pages (PERFORMANCE & REWARDS, WHAT'S NEXT): the score breakdown, challenges,
-- reward announcements, and the next-track card. No gui calls; ui/results/model.lua assembles these into the view-model and
-- tests/results_model.lua exercises them. Nothing here recomputes a score, unlock or trophy: it only words what the
-- committed result (and its campaign report) already says.
local select_model=require "game.ui.track_select.model"
local kinds=require("game.ui.garage.copy").KIND
local M={MAX_SCORE_ROWS=7,MAX_CHALLENGES=3,MAX_REWARDS=2,
    copy={garage="Available in Garage",cleared="FINAL TRACK CLEARED",
        hint_next="FINISH TOP %d TO UNLOCK THE NEXT TRACK",hint_final="FINISH TOP %d TO CLEAR THE FINAL TRACK"}}
local function upper(s) return string.upper(s or "") end
M.upper=upper
M.thousands=require("game.ui.common.format").thousands
-- Place, Riff Score, then one row per earned bonus. When more bonuses were earned than there are rows, the tail folds into
-- one row that still adds up, so the visible rows always sum to the race score.
function M.score_rows(r)
    local rows={{label=select_model.ordinal(r.player_position).." PLACE",value="+"..M.thousands(r.position_reward)},
        {label="RIFF SCORE",value="+"..M.thousands(r.riff_score)}}
    local bonuses=r.bonuses or {}
    local room=M.MAX_SCORE_ROWS-#rows
    local fold=#bonuses>room
    local shown=fold and room-1 or #bonuses
    local folded=0
    for i,b in ipairs(bonuses) do
        if i<=shown then rows[#rows+1]={label=upper(b.name),value="+"..M.thousands(b.points)}
        else folded=folded+(b.points or 0) end
    end
    if fold then rows[#rows+1]={label=(#bonuses-shown).." MORE BONUSES",value="+"..M.thousands(folded)} end
    return rows
end
-- DIFFICULTY (the Race Difficulty that was raced) and PERFORMANCE RATING (how well it went) are different vocabularies.
function M.performance(r,diff)
    return {difficulty=upper(diff.name),multiplier=string.format("×%.2f",diff.reward_multiplier),
        rows=M.score_rows(r),total=M.thousands(r.race_score),rating=upper(r.rating_name)}
end
function M.challenges(r)
    local all,list=r.challenges_completed or {},{}
    for i,c in ipairs(all) do
        if i>M.MAX_CHALLENGES then break end
        list[i]={name=upper(c.name),fans=(c.reward or {}).fans or 0,description=c.description}
    end
    list.more=#all-#list
    return list
end
-- "NEW TRAIL / CHORUS CYAN / Available in Garage": the kind leads, so the player knows what they got before its name.
function M.rewards(r)
    local all,list=r.rewards_unlocked or {},{}
    for i,reward in ipairs(all) do
        if i>M.MAX_REWARDS then break end
        local kind=kinds[reward.type]
        local label=kind and kind.short or upper((tostring(reward.type or "reward"):gsub("_"," ")))
        list[i]={kind=reward.type,kicker="NEW "..label,name=upper(reward.name),hint=M.copy.garage,color=reward.color}
    end
    list.more=#all-#list
    return list
end
-- "Heavy Metal — Track 02": the world and the track's place in it.
function M.track_line(catalog,track)
    local world=catalog.world(track.world_id)
    local index
    for i,t in ipairs(catalog.for_world(track.world_id)) do if t.id==track.id then index=i end end
    return (world and world.config.name or "").." — Track "..string.format("%02d",index or 1)
end
function M.track_card(catalog,id,open,difficulty)
    local t=catalog.track(id)
    if not t then return end
    local genre=t.mureka and t.mureka.genre
    return {id=id,name=upper(t.name),line=M.track_line(catalog,t),texture=t.texture,open=open,
        detail=(genre and upper(genre).."  •  " or "")..require("game.core.race.difficulty").get(difficulty).lap_count.." LAPS"}
end
-- What's next: the Fans total, the next track (or why it is still locked / that the finale is cleared).
function M.next_up(cp,r,ctx,threshold)
    local n={earned=not r.already_awarded and "+"..M.thousands(r.progression_earned) or nil,
        total=ctx.profile and ctx.profile.fans and M.thousands(ctx.profile.fans) or nil}
    if not cp then return n end
    if cp.next_id then
        n.track=M.track_card(ctx.catalog,cp.next_id,cp.next_open,r.difficulty)
        if not cp.next_open then n.hint=string.format(M.copy.hint_next,threshold) end
    else
        n.hint=cp.completed and M.copy.cleared or string.format(M.copy.hint_final,threshold)
    end
    return n
end
return M
