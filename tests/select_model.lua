-- World/track select view-model contract: lock states, copy, summaries and the developer unlock switch. Pure Lua.
local content=require "game.content.catalog"
local campaign=require "game.core.progression.campaign"
local profile=require "game.core.progression.profile"
local model=require "game.ui.track_select.model"
local widgets=require "game.ui.common.widgets"
local probe=require "game.app.campaign_probe"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local flag="0";local saved_sys=sys
sys={get_engine_info=function() return {is_debug=true} end,
    get_config_string=function(key,default) if key=="racing.unlock_all" then return flag end;return default end}
local ids=content.track_ids(content.worlds[1].id)
local function names(i) return content.track(ids[i]).name end
local function build(p,index) return model.build({world_index=1,track_index=index or 1},p,content,flag=="1") end

-- Fresh profile: first track open, the rest locked but still listed.
local p=profile.sanitize({})
local m=build(p)
check(#m.rows==#ids and #ids>=2,"every track is listed")
check(m.rows[1].status=="unlocked" and not m.rows[1].locked and m.rows[1].detail=="NOT RACED YET" and m.suggested==1,"first track unlocked")
for i=2,#ids do
    local row=m.rows[i]
    check(row.locked and row.label=="LOCKED" and row.trophy==nil and row.best==nil,"track "..i.." locked")
    if i==2 then check(row.detail=="Finish "..names(1).." in the top 3 to unlock","the first locked track names the track in front of it")
    else check(row.detail=="Unlock "..names(2).." first: finish "..names(1).." in the top 3.","a track behind a locked one names the first step that can be taken (package 06)") end
    check(not row.detail:find("Finish "..names(i-1),1,true) or i==2,"no hint asks for a track the player cannot race yet")
end
check(m.summary.total==#ids and m.summary.unlocked==1 and m.summary.completed==0 and m.threshold==3,"fresh summary")
-- First track raced but not in the top 3: nothing new opens, and every hint still points at what to do (replay the first track), never at a locked track.
do
    local late=profile.sanitize({});campaign.apply(late,{track_id=ids[1],player_position=5},ids)
    local r=build(late).rows
    check(r[1].status=="unlocked" and r[1].best==5 and r[2].locked and r[2].detail=="Finish "..names(1).." in the top 3 to unlock","a 5th place keeps the second track locked and says why")
    check(r[3].detail=="Unlock "..names(2).." first: finish "..names(1).." in the top 3.","...and the third one names the same first step")
end
check(model.selected_locked({world_index=1,track_index=1},p,content)==false,"track 1 is raceable")
check(model.selected_locked({world_index=1,track_index=2},p,content)==true,"track 2 is locked")
check(m.row==m.rows[1] and build(p,99).index==#ids and build(p,0).index==1,"selection is clamped")
check(model.entry_index(m,nil)==1 and model.entry_index(m,2)==1 and model.entry_index(m,99)==1,"first or invalid visit opens a raceable recommendation")

-- Mid progress: silver on track 1, a 4th on track 2.
campaign.apply(p,{track_id=ids[1],player_position=2},ids)
m=build(p,1)
check(m.rows[1].status=="completed" and m.rows[1].trophy=="silver" and m.rows[1].label=="COMPLETED","completed row")
check(m.rows[1].detail=="BEST FINISH 2ND  -  SILVER" and m.rows[1].next_step=="Win for the Gold trophy.","completed copy")
check(m.rows[2].status=="unlocked" and m.suggested==2 and m.summary.unlocked==2 and m.summary.completed==1,"next track opens")
check(model.entry_index(m,nil)==2,"first visit follows campaign progress")
check(model.entry_index(m,1)==1 and model.entry_index(m,2)==2,"return visits preserve either unlocked track")
check(model.entry_index(m,3)==2,"a locked remembered track never becomes the start target")
check(m.rows[2].next_step=="Top 3 unlocks "..names(3)..".","unlocked copy names the next track")
campaign.apply(p,{track_id=ids[2],player_position=4},ids)
m=build(p,2)
check(m.rows[2].status=="unlocked" and m.rows[2].detail=="BEST FINISH 4TH" and m.rows[2].trophy==nil and m.rows[3].locked,"4th place stays unlocked and keeps the next one locked")
check(m.suggested==2 and model.world_marker(m.summary)==nil,"no world marker yet")

-- Finishing everything: complete, then perfect.
for i=1,#ids do campaign.apply(p,{track_id=ids[i],player_position=i==1 and 3 or 2},ids) end
m=build(p)
local marker,kind=model.world_marker(m.summary)
check(marker=="WORLD COMPLETE" and kind=="complete" and m.summary.completed==#ids,"world complete marker")
check(m.rows[#ids].next==nil and m.rows[#ids].next_step=="Win for the Gold trophy.","the finale has no next track")
for i=1,#ids do campaign.apply(p,{track_id=ids[i],player_position=1},ids) end
marker,kind=model.world_marker(build(p).summary)
check(marker=="ALL GOLD  -  PERFECT WORLD" and kind=="perfect","perfect world marker")
check(build(p).rows[1].next_step=="Perfect run. Gold trophy earned.","gold copy")

-- Developer switch: everything selectable, progress is still honest.
flag="1";local fresh=profile.sanitize({})
m=build(fresh,3)
check(m.rows[3].status=="unlocked" and not m.rows[3].locked and m.summary.unlocked==m.summary.total,"unlock_all opens every track")
check(model.selected_locked({world_index=1,track_index=3},fresh,content)==false,"unlock_all disables the lock guard")
flag="0";check(model.selected_locked({world_index=1,track_index=3},fresh,content)==true,"guard returns without the switch")

-- Copy helpers.
for n,text in pairs({[1]="1ST",[2]="2ND",[3]="3RD",[4]="4TH",[11]="11TH",[12]="12TH",[13]="13TH",[21]="21ST",[22]="22ND",[101]="101ST",[111]="111TH"}) do
    check(model.ordinal(n)==text,"ordinal "..n)
end
-- (Whether a description fits its box is measured on the real font metrics in tests/ui_text_fit.lua; the old character-count wrap is gone.)
for _,track in ipairs(content.tracks) do
    check(#track.description>0,track.id.." has a description")
end
check(#content.worlds[1].description>0 and #content.worlds[1].tagline<=40,"world copy is there and the tagline fits the card")

-- Probe seeding goes through the real rules.
-- one genre per track on both screens (2026-12-29): the track stage read the song's `subgenre`, the NEXT TRACK card the genre of tracks.json, and they differed on all five
local pages=require "game.ui.results.pages"
for _,t in ipairs(content.tracks) do
    local genre=model.genre(t)
    check(genre and genre~="" and genre==t.mureka.genre,"track "..t.id.." names its genre")
    check(pages.track_card(content,t.id,true,1).detail:sub(1,#genre)==genre:upper(),"the results card of "..t.id.." names the same genre as the track stage")
end
check(model.genre({})==nil,"a track without a genre leaves the line to the world name")
local seeded=profile.sanitize({});probe.seed(seeded,ids[1]..":1,"..ids[2]..":4,unknown:1,"..ids[3]..":x")
local described=probe.describe(seeded)
check(described:find(ids[1].."=completed:1:gold",1,true) and described:find(ids[2].."=unlocked:4:-",1,true) and described:find(ids[3].."=locked:-:-",1,true),"probe seed and describe")
sys=saved_sys
print("SELECT MODEL PASS: "..count.." lock state, copy, summary, developer switch, wrapping and probe-seed assertions")
