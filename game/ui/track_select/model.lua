-- Pure view-model for the world/track select screens: lock state, best finish, trophies, hints and
-- summaries come from core/progression/campaign.lua; no gui calls, so it is unit-tested (tests/select_model.lua).
local campaign=require "game.core.progression.campaign"
local M={}
-- Developer/QA switch (racing.unlock_all=1): every track is selectable, progress is still recorded.
function M.unlock_all() return require("game.core.build_info").dev_config("racing.unlock_all","0")=="1" end
function M.ordinal(n)
    local last,teen=n%10,n%100>=11 and n%100<=13
    return n..((teen and "TH") or (last==1 and "ST") or (last==2 and "ND") or (last==3 and "RD") or "TH")
end
local function title(name) return (name or ""):upper() end
-- first_locked: the first locked row of the world (nil when none), goal: the track in front of it. A track behind that one cannot be unlocked by finishing its own
-- predecessor (that one is locked too), so its hint names the first step the player can take now (UI sprint 2, package 06).
local function row_text(row,threshold,first_locked,goal)
    local next_name=row.next and row.next.name
    if row.status=="locked" then
        row.label="LOCKED"
        if not row.previous then row.detail="Not available yet"
        elseif first_locked and first_locked.index<row.index and goal then
            row.detail="Unlock "..first_locked.track.name.." first: finish "..goal.name.." in the top "..threshold.."."
        else row.detail="Finish "..row.previous.name.." in the top "..threshold.." to unlock" end
    elseif row.status=="completed" then
        row.label="COMPLETED"
        row.detail="BEST FINISH "..M.ordinal(row.best).."  -  "..title(row.trophy)
        row.next_step=row.trophy=="gold" and "Perfect run. Gold trophy earned." or "Win for the Gold trophy."
    else
        row.label="UNLOCKED"
        row.detail=row.best and ("BEST FINISH "..M.ordinal(row.best)) or "NOT RACED YET"
        -- one line of 311 units: "Top 3 earns a trophy and unlocks Cathedral of Ash." was 410 and ended in "..." (layout audit, docs 02 C8); the trophy is the icon beside it
        row.next_step=next_name and ("Top "..threshold.." unlocks "..next_name..".") or ("Top "..threshold.." earns a trophy.")
    end
end
-- state: {world_index,track_index}; catalog: content/catalog.lua; profile: the canonical profile.
function M.build(state,profile,catalog,unlock_all)
    local world=catalog.worlds[state.world_index]
    local tracks=catalog.for_world(world.id)
    local ids={};for i,t in ipairs(tracks) do ids[i]=t.id end
    local threshold=campaign.config.unlock_position
    local rows,first_locked={}
    for i,t in ipairs(tracks) do
        local best,trophy=campaign.best(profile,t.id)
        local status=campaign.status(profile,ids,i)
        if unlock_all and status=="locked" then status="unlocked" end
        rows[i]={index=i,track=t,status=status,locked=status=="locked",best=best,trophy=trophy,
            previous=tracks[i-1],next=tracks[i+1]}
        if rows[i].locked and not first_locked then first_locked=rows[i] end
    end
    for _,row in ipairs(rows) do row_text(row,threshold,first_locked,first_locked and first_locked.previous) end
    local summary=campaign.summary(profile,ids,world.id)
    if unlock_all then summary.unlocked=summary.total end
    local index=math.max(1,math.min(state.track_index or 1,#tracks))
    return {world=world,world_index=state.world_index,world_count=#catalog.worlds,tracks=tracks,ids=ids,rows=rows,index=index,row=rows[index],
        summary=summary,suggested=campaign.suggested(profile,ids),threshold=threshold}
end
-- The genre of a track as the player reads it, on the track stage and on the NEXT TRACK card of the results: always the one of tracks.json (owner decision E-1). The
-- `subgenre` of a song in audio/music.json is production metadata and named another genre on all five tracks.
function M.genre(track) return track.mureka and track.mureka.genre end
function M.threshold() return campaign.config.unlock_position end
-- Remember visits only for this app session. On the first visit use the campaign recommendation;
-- a locked/stale remembered track falls back to that same safe recommendation.
function M.entry_index(m,remembered)
    local row=remembered and m.rows[remembered]
    return row and not row.locked and remembered or m.suggested
end
-- Where Back from the world stage leads: a co-op Single Race returns to Co-op Select so the joined devices survive.
function M.back_command(state) return state.mode=="coop" and "coop_select" or "main_menu" end
-- World progress line items shown on the world card.
function M.world_marker(summary)
    if summary.perfect then return "ALL GOLD  -  PERFECT WORLD","perfect" end
    if summary.complete then return "WORLD COMPLETE","complete" end
end
-- Whether the track currently highlighted in `state` may be raced (used by flow as a second guard).
function M.selected_locked(state,profile,catalog)
    if M.unlock_all() then return false end
    return M.build(state,profile,catalog).row.locked
end
return M
