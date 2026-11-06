-- Campaign contract: unlock chain, trophies, robustness, persistence and commit integration. Pure Lua.
local campaign=require "game.core.progression.campaign"
local profile=require "game.core.progression.profile"
local complete=require "game.core.results.complete"
local catalog=require "game.content.catalog"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local ids={"one","two","three","four","five"}
local function race(p,track,position,list) return campaign.apply(p,{track_id=track,player_position=position},list or ids) end

-- Fresh profile: only the first track is available.
local p=profile.sanitize({})
check(campaign.status(p,ids,1)=="unlocked","first track starts unlocked")
for i=2,#ids do check(campaign.status(p,ids,i)=="locked","track "..i.." starts locked") end
check(campaign.suggested(p,ids)==1,"fresh profile suggests the first track")
local s=campaign.summary(p,ids)
check(s.total==5 and s.unlocked==1 and s.completed==0 and s.trophy_total==0 and not s.complete and not s.perfect,"fresh summary")

-- Trophy mapping and invalid positions.
check(campaign.trophy_for(1)=="gold" and campaign.trophy_for(2)=="silver" and campaign.trophy_for(3)=="bronze","podium trophies")
for _,v in ipairs({4,5,12,0,-1,1.5,"1",math.huge,0/0}) do check(campaign.trophy_for(v)==nil,"no trophy for "..tostring(v)) end
check(campaign.trophy_for(nil)==nil and campaign.trophy_rank("gold")>campaign.trophy_rank("silver")
    and campaign.trophy_rank("silver")>campaign.trophy_rank("bronze") and campaign.trophy_rank(nil)==0,"trophy ranks")

-- judge: the pure verdict the in-race finish card previews and apply() stores, so the two can never disagree.
local j=campaign.judge(nil,2)
check(j.trophy=="silver" and j.race_trophy=="silver" and j.new_best and j.improved and j.previous_trophy==nil and j.best_position==2,"a first 2nd place is a new best Silver")
j=campaign.judge(3,2);check(j.previous_trophy=="bronze" and j.trophy=="silver" and j.improved and j.new_best,"bronze to silver is an upgrade")
j=campaign.judge(1,3);check(j.trophy=="gold" and j.race_trophy=="bronze" and not j.improved and not j.new_best and j.best_position==1,"a worse race never downgrades the trophy")
j=campaign.judge(2,5);check(j.trophy=="silver" and j.race_trophy==nil and not j.new_best and not j.improved,"5th place after Silver keeps Silver and earns none")
j=campaign.judge(nil,5);check(j.trophy==nil and j.new_best and not j.improved and j.best_position==5,"a first 5th place is a best finish without a trophy")
check(campaign.judge(nil,0)==nil and campaign.judge(2,"x")==nil and campaign.judge(2,nil)==nil,"judge rejects anything that is not a finishing position")

-- 4th place or worse neither unlocks nor completes, and never worsens the best finish.
local r=race(p,"one",4)
check(r.unlocked_id==nil and r.trophy==nil and not r.completed and r.new_best,"4th place report")
check(campaign.status(p,ids,1)=="unlocked" and campaign.status(p,ids,2)=="locked","4th place keeps the next track locked")
check(campaign.best(p,"one")==4,"best finish stored")
r=race(p,"one",12);check(campaign.best(p,"one")==4 and not r.new_best,"a worse result never replaces the best")

-- 3rd place unlocks exactly the next track and awards bronze.
r=race(p,"one",3)
check(r.unlocked_id=="two" and r.trophy=="bronze" and r.improved and r.new_best and r.completed,"3rd place report")
check(campaign.status(p,ids,1)=="completed" and campaign.status(p,ids,2)=="unlocked" and campaign.status(p,ids,3)=="locked","3rd place unlocks only the next track")
check(campaign.suggested(p,ids)==2,"suggestion moves to the next track")

-- Better results upgrade the trophy; worse ones never downgrade it.
r=race(p,"one",1)
check(r.previous_trophy=="bronze" and r.trophy=="gold" and r.improved and r.unlocked_id==nil,"bronze upgrades to gold without a second unlock")
r=race(p,"one",3)
check(r.trophy=="gold" and r.race_trophy=="bronze" and not r.improved and not r.new_best and campaign.best(p,"one")==1,"gold is kept after a worse race")

-- 2nd and 1st also unlock; the finale unlocks nothing.
r=race(p,"two",2);check(r.unlocked_id=="three" and r.trophy=="silver","2nd place unlocks the next")
r=race(p,"three",5);check(r.unlocked_id==nil and campaign.status(p,ids,4)=="locked" and campaign.suggested(p,ids)==3,"5th place on track 3 keeps track 4 locked")
r=race(p,"three",1);check(r.unlocked_id=="four" and campaign.suggested(p,ids)==4,"1st place unlocks track 4")
race(p,"four",2);r=race(p,"five",1)
check(r.unlocked_id==nil and r.next_id==nil,"the last track has nothing to unlock")
s=campaign.summary(p,ids)
check(s.total==5 and s.unlocked==5 and s.completed==5 and s.complete and not s.perfect,"world complete")
check(s.trophies.gold==3 and s.trophies.silver==2 and s.trophies.bronze==0 and s.trophy_total==5,"trophy tally")
check(campaign.suggested(p,ids)==5,"a complete world suggests the finale")
race(p,"two",1);race(p,"four",1);check(campaign.summary(p,ids).perfect,"all gold is perfect")

-- Results without a usable position do not touch progress (for example a DNF).
local fresh=profile.sanitize({})
for _,v in ipairs({0,-1,1.5,"2",math.huge,0/0}) do check(race(fresh,"one",v)==nil,"invalid position "..tostring(v)) end
check(campaign.apply(fresh,{player_position=1},ids)==nil and campaign.apply(fresh,nil,ids)==nil and next(fresh.campaign.tracks)==nil,"no result, no progress")

-- Content changes keep saves safe: appended, inserted and reordered tracks.
local grown={"one","two","three","four","five","six"}
check(campaign.status(p,grown,6)=="unlocked","a track appended after a completed finale is reachable")
local partial=profile.sanitize({});race(partial,"one",2)
local inserted={"one","two","new","three"}
check(campaign.status(partial,inserted,2)=="unlocked" and campaign.status(partial,inserted,3)=="locked" and campaign.status(partial,inserted,4)=="locked","inserted track waits for its predecessor")
check(campaign.status(partial,{"one","x","two"},3)=="unlocked","an earlier unlock survives a reorder")
race(fresh,"three",1,ids)
check(campaign.status(fresh,ids,3)=="completed","a raced track is never shown locked (co-op tour order)")
check(campaign.unlocked(fresh,{},1)==false and campaign.unlocked(fresh,ids,9)==false,"unknown index is not unlocked")

-- Sanitizing hostile save data.
local g=profile.sanitize({version=3,campaign={
    tracks={one={best_position="1",trophy="gold"},two={best_position=-3},three={best_position=2.5},four=7,[5]={best_position=1},
        five={best_position=0/0},six={best_position=math.huge},seven={best_position=3,trophy="gold"},eight={best_position=1}},
    unlocked={one="yes",two=true,[3]=true,four=1}}})
check(g.campaign.tracks.one==nil and g.campaign.tracks.two==nil and g.campaign.tracks.three==nil and g.campaign.tracks.four==nil
    and g.campaign.tracks.five==nil and g.campaign.tracks.six==nil,"invalid entries dropped")
check(g.campaign.tracks.seven.trophy=="bronze" and g.campaign.tracks.eight.trophy=="gold","trophy is re-derived from the best position")
check(g.campaign.unlocked.two and not g.campaign.unlocked.one and not g.campaign.unlocked.four,"only boolean true unlock flags survive")
for _,bad in ipairs({"bad",42,{tracks="x",unlocked=7}}) do
    local c=profile.sanitize({campaign=bad}).campaign;check(next(c.tracks)==nil and next(c.unlocked)==nil,"malformed campaign falls back to empty")
end
local old=profile.sanitize({version=3,music=.4,fans=12})
check(old.version==profile.VERSION and old.music==.4 and old.fans==12 and next(old.campaign.tracks)==nil,"v3 save without campaign loads")
check(campaign.status({},ids,1)=="unlocked" and campaign.status(nil,ids,2)=="locked","queries tolerate a missing campaign table")

-- Persistence through the real profile save/load path with a serializing fake of sys.
local function copy(v) if type(v)~="table" then return v end;local c={};for k,x in pairs(v) do c[k]=copy(x) end;return c end
local storage,saved_sys={},sys
sys={get_config_string=function() return "" end,get_save_file=function() return "campaign-fixture" end,
    load=function(path) if storage[path]=="corrupt" then error("invalid file") end;return copy(storage[path]) or {} end,
    save=function(path,data) storage[path]=copy(data);return true end}
local live=profile.sanitize({});race(live,"one",2);race(live,"two",4)
profile.current=live;check(profile.save(live),"save")
local loaded=profile.load()
check(loaded.campaign.tracks.one.best_position==2 and loaded.campaign.tracks.one.trophy=="silver" and loaded.campaign.unlocked.two,"progress survives a restart")
check(loaded.campaign.tracks.two.best_position==4 and loaded.campaign.tracks.two.trophy==nil and not loaded.campaign.unlocked.three,"a 4th place survives a restart without a trophy or unlock")
storage["campaign-fixture"]="corrupt";check(profile.load().campaign.tracks.one.best_position==2,"backup recovery keeps campaign progress")
storage["campaign-fixture"]={version=99,campaign=live.campaign};profile.load();check(not profile.save(profile.current),"future save is read-only")
profile.read_only=false;profile.current=nil;sys=saved_sys

-- Commit integration: one report per race, idempotent per race id, co-op uses the better human.
local world=catalog.track_ids("metal")
check(#world>=2 and catalog.world("metal"),"catalog exposes the ordered unlock chain")
local function result(position,race_id)
    return {race_id=race_id,track_id=world[1],world_id="metal",mode="solo",player_position=position,difficulty="warm_up",progression_earned=10,
        challenges_completed={},challenge_qualifying={},telemetry={routes={}},total_time=100,best_lap=30,riff_score=1,rating="x"}
end
local c=profile.sanitize({})
local first=result(4,"campaign_1");check(complete.commit(first,c),"commit")
check(first.campaign.position==4 and first.campaign.unlocked_id==nil and not c.campaign.unlocked[world[2]],"4th place commit does not unlock")
local second=result(2,"campaign_2");complete.commit(second,c)
check(second.campaign.unlocked_id==world[2] and second.campaign.trophy=="silver" and c.campaign.unlocked[world[2]],"2nd place commit unlocks the next track")
-- Heavy Metal order with the real catalog: Iron Chorus 2nd opens Razorline Riot (track 02) once, and replays stay silent.
check(world[1]=="iron_chorus" and world[2]=="razorline_riot","Heavy Metal track 01 is Iron Chorus and track 02 is Razorline Riot")
check(second.campaign.unlocked_id=="razorline_riot" and second.campaign.next_id=="razorline_riot" and second.campaign.next_open,"Iron Chorus 2nd place announces Razorline Riot and leaves it open")
local replay=result(2,"campaign_2b");check(complete.commit(replay,c),"a new race id commits")
check(replay.campaign.unlocked_id==nil and replay.campaign.next_open and not replay.campaign.new_best and replay.campaign.best_position==2,"a later Iron Chorus 2nd place does not announce Razorline Riot again")
local again=result(1,"campaign_2");check(not complete.commit(again,c) and again.campaign==nil and campaign.best(c,world[1])==2,"the same race id is applied once")
local team=result(3,"campaign_3");team.mode="coop";team.players={result(3,"a"),result(5,"b")}
complete.commit(team,c);check(team.campaign.position==3 and campaign.best(c,world[1])==2,"co-op commit uses player_position without downgrading")
local coop_fresh=profile.sanitize({});local coop=result(1,"campaign_4");coop.mode="coop";coop.players={result(1,"a"),result(6,"b")}
complete.commit(coop,coop_fresh);check(coop.campaign.trophy=="gold" and coop_fresh.campaign.unlocked[world[2]],"co-op win unlocks the next track")

-- World achievements: WORLD COMPLETE and PERFECT SET are reported once, persist, and survive later content changes.
local W="metal"
local function world_race(prof,track,position,list) return campaign.apply(prof,{track_id=track,player_position=position,world_id=W},list or ids) end
local w=profile.sanitize({})
for i=1,4 do r=world_race(w,ids[i],2);check(not r.world_complete and not r.world_perfect and not r.world_state.complete,"no world event before the finale "..i) end
check(not campaign.world_state(w,ids,W).complete,"four of five tracks is not a complete world")
r=world_race(w,ids[5],4);check(not r.world_complete and r.completed==false and not campaign.world_state(w,ids,W).complete,"4th place on the finale does not complete the world")
r=world_race(w,ids[5],3)
check(r.world_complete and not r.world_perfect and r.world_state.complete and not r.world_state.perfect and r.next_id==nil and not r.next_open,"top-3 finale completes the world once, with no next track")
check(w.campaign.worlds[W].complete and not w.campaign.worlds[W].perfect,"world completion is stored in the campaign table")
r=world_race(w,ids[5],1);check(not r.world_complete and not r.world_perfect,"winning the finale later does not repeat WORLD COMPLETE")
for i=1,4 do r=world_race(w,ids[i],1);check(not r.world_complete,"no repeat of world complete on "..i);if i<4 then check(not r.world_perfect,"not perfect before the last silver is won") end end
check(r.world_perfect and r.world_state.perfect,"the race that makes every track gold reports PERFECT SET once")
check(w.campaign.worlds[W].perfect,"perfect set is stored")
r=world_race(w,ids[2],1);check(not r.world_perfect and not r.world_complete and r.world_state.perfect,"a further win reports nothing new")
local before=campaign.sanitize(w.campaign);r=world_race(w,ids[3],1)
check(next(r)~=nil and campaign.best(w,ids[3])==1 and campaign.sanitize(w.campaign).worlds[W].perfect==before.worlds[W].perfect,"replaying gold leaves the stored world state unchanged")
-- Completing and perfecting in the same race reports both; gold everywhere but the last track.
local both=profile.sanitize({});for i=1,4 do world_race(both,ids[i],1) end
r=world_race(both,ids[5],1);check(r.world_complete and r.world_perfect,"one race can complete and perfect a world")
-- Completed with silver first, then the perfect set later reports only the new achievement.
local late=profile.sanitize({});for i=1,5 do world_race(late,ids[i],i==3 and 2 or 1) end
check(late.campaign.worlds[W].complete and not late.campaign.worlds[W].perfect,"a gold and silver mix is a complete world but not a perfect set")
r=world_race(late,ids[3],1);check(r.world_perfect and not r.world_complete,"upgrading the last silver to gold reports only PERFECT SET")
local up=profile.sanitize({});for i=1,5 do world_race(up,ids[i],2) end
r=world_race(up,ids[1],1);check(not r.world_perfect,"one gold of five is not a perfect set")
for i=2,4 do world_race(up,ids[i],1) end
r=world_race(up,ids[5],1);check(r.world_perfect and not r.world_complete,"silver to gold on the last track reports only PERFECT SET")
-- Worlds without ids or a world id never invent an achievement.
local plain=profile.sanitize({});r=campaign.apply(plain,{track_id="one",player_position=1},ids)
check(r.world_complete==nil and r.world_state==nil and next(plain.campaign.worlds)==nil,"no world id, no world achievement")
r=campaign.apply(plain,{track_id="x",player_position=1,world_id="ghost"},{});check(not r.world_complete and next(plain.campaign.worlds)==nil,"a world without tracks cannot complete")
-- next_open describes the state after the race.
local open=profile.sanitize({})
r=race(open,"one",4);check(r.next_id=="two" and r.next_open==false,"4th place leaves the next track closed")
r=race(open,"one",2);check(r.next_open==true and r.unlocked_id=="two","a top-3 finish opens the next track")
r=race(open,"one",5);check(r.next_open==true and r.unlocked_id==nil,"an open next track stays open after a worse race")
-- Content changes and legacy or hostile saves.
local grown_ids={"one","two","three","four","five","six"}
check(campaign.world_state(w,grown_ids,W).complete and campaign.world_state(w,grown_ids,W).perfect,"flags keep the world complete after a track is appended")
check(campaign.summary(w,grown_ids,W).complete and campaign.summary(w,grown_ids,W).perfect and not campaign.summary(w,grown_ids).perfect,"summary folds in the sticky flags only for a named world")
r=world_race(w,"six",1,grown_ids);check(not r.world_complete and not r.world_perfect,"an appended track never repeats an earned world achievement")
local legacy=profile.sanitize({version=4,campaign={tracks={},unlocked={}}})
check(next(legacy.campaign.worlds)==nil and legacy.version==profile.VERSION,"a campaign without worlds loads with defaults")
local hostile=profile.sanitize({campaign={worlds={good={complete=true},perfect_only={perfect=true},[1]={complete=true},no={complete="yes"},bad="x",both={complete=true,perfect=true},nope={perfect=false,complete=false}}}})
local hw=hostile.campaign.worlds
check(hw.good.complete and not hw.good.perfect and hw.perfect_only.complete and hw.perfect_only.perfect and hw.both.perfect,"world flags are read; perfect implies complete")
check(hw[1]==nil and hw.no==nil and hw.bad==nil and hw.nope==nil,"invalid world flags are dropped")
check(next(profile.sanitize({campaign={worlds="x"}}).campaign.worlds)==nil,"malformed worlds table falls back to empty")
-- Persistence through the real profile save/load path: nothing is re-announced after a restart.
local store,real_sys={},sys
sys={get_config_string=function() return "" end,get_save_file=function() return "world-fixture" end,
    load=function(path) return copy(store[path]) or {} end,save=function(path,data) store[path]=copy(data);return true end}
local saved=profile.sanitize({});for i=1,5 do world_race(saved,ids[i],1) end
profile.current=saved;check(profile.save(saved),"save a perfect world")
local back=profile.load()
check(back.campaign.worlds[W].complete and back.campaign.worlds[W].perfect,"world flags survive a restart")
r=world_race(back,ids[5],1);check(not r.world_complete and not r.world_perfect and not r.new_best and r.unlocked_id==nil,"nothing is announced twice after a restart")
profile.read_only=false;profile.current=nil;sys=real_sys
print("CAMPAIGN PASS: "..count.." unlock, trophy, upgrade, content-change, sanitize, persistence and commit assertions")
