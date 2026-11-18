-- Results flow contract. Pure Lua: real complete.commit -> campaign report -> view-model, for every outcome the three
-- pages (RESULTS, PERFORMANCE, WHAT'S NEXT) have to present (trophy tiers, upgrades, replays, unlock once, world
-- complete, perfect set), plus the page timelines, standings window for 5..12+ racers, button sets, audio cue map and
-- the NEXT TRACK guard.
-- This does not prove the GUI renders; the engine probes (results-shots, menu-finish-smoke) do.
local catalog=require "game.content.catalog"
local profile=require "game.core.progression.profile"
local complete=require "game.core.results.complete"
local campaign=require "game.core.progression.campaign"
local difficulty=require "game.core.race.difficulty"
local model=require "game.ui.results.model"
local cues=require "game.ui.results.cues"
local sounds=require "game.content.audio.sounds"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function has(list,key,value) for _,v in ipairs(list) do if v[key]==value then return v end end end
local function copy(v) if type(v)~="table" then return v end;local c={};for k,x in pairs(v) do c[k]=copy(x) end;return c end
local function same(a,b)
    if type(a)~="table" or type(b)~="table" then return a==b end
    for k,v in pairs(a) do if not same(v,b[k]) then return false end end
    for k in pairs(b) do if a[k]==nil then return false end end
    return true
end
local select_model_ordinal=require("game.ui.track_select.model").ordinal
local world=catalog.track_ids("metal")
local N=#world
check(N>=3,"the metal world has several tracks")
local serial=0
local function result(index,position,opts)
    opts=opts or {};serial=serial+1
    local field={}
    for i=1,opts.grid or 8 do
        field[i]={position=i,driver_name="Racer "..i,is_player=i==position,status="finished",total_time=100+i}
    end
    return {race_id="rm_"..serial,track_id=world[index],world_id="metal",mode="solo",player_position=position,difficulty=opts.difficulty or "headliner",
        assists=opts.assists,lap_count=opts.lap_count or difficulty.get(opts.difficulty or "headliner").lap_count,progression_earned=opts.fans or 50,challenges_completed=opts.challenges or {},challenge_qualifying={},
        telemetry={routes={}},total_time=222.816,best_lap=69.442,riff_score=opts.riff or 4200,rating="x",
        position_reward=750,bonuses=opts.bonuses or {},race_score=opts.race_score or 4950,rating_name=opts.rating_name or "Electric",
        standings=field,record_broken=opts.record,already_awarded=opts.already_awarded}
end
local function finish(p,index,position,opts)
    local r=result(index,position,opts)
    check(complete.commit(r,p),"the result is committed")
    return r,model.build(r,{catalog=catalog,difficulty=difficulty,profile=p})
end
local function page(r,p,name) return model.build(r,{catalog=catalog,difficulty=difficulty,profile=p},name) end
local function labels(list) local out={};for _,b in ipairs(list) do out[#out+1]=b.label end;return table.concat(out,"|") end
local function track_name(i) return string.upper(catalog.track(world[i]).name) end
check(model.save_notice({save_pending=true}):find("Saving is pending",1,true),"a failed result save remains visible on staged solo pages")
check(model.save_notice({save_pending=false})==nil and model.save_notice({})==nil and model.save_notice(nil)==nil,"saved results do not show a pending warning")

-- First-ever 1st place: Gold, new best, completed, next track unlocked and reachable without delaying retry.
local p=profile.sanitize({})
local r,m=finish(p,1,1)
check(m.ordinal=="1ST" and m.trophy.tier=="gold" and m.trophy.label=="GOLD TROPHY","1st place shows 1ST and the gold trophy")
check(campaign.best(p,world[1])==1 and select(2,campaign.best(p,world[1]))=="gold" and campaign.completed(p,world[1]),"gold is stored and the track is completed")
check(has(m.badges,"text","NEW BEST") and not has(m.badges,"text","TROPHY UPGRADED"),"a first result is a NEW BEST, not an upgrade")
check(m.banner.kind=="track" and m.banner.kicker=="NEW TRACK UNLOCKED" and m.banner.title==track_name(2) and m.banner.texture==catalog.track(world[2]).texture,"the unlock banner names the next track with its preview")
check(campaign.status(p,world,2)=="unlocked" and r.campaign.unlocked_id==world[2],"the next track is unlocked")
local up=page(r,p,"next")
check(labels(up.buttons)=="RACE AGAIN|DIFFICULTY|TRACK SELECT|NEXT TRACK|PODIUM|MAIN MENU" and up.buttons[1].command=="retry" and up.buttons[6].command=="main_menu","every final page offers direct actions, with retry first")
check(m.buttons[1].command=="retry" and page(r,p,"performance").buttons[1].command=="retry" and has(m.buttons,"command","results_difficulty"),"RESULTS and PERFORMANCE offer retry and difficulty without compulsory detail pages")
check(up.next.track.name==track_name(2) and up.next.track.open and up.next.hint==nil and up.next.track.line=="Heavy Metal — Track 02","the next-track card names the track and its place in the world")
check(m.kicker=="HEAVY METAL  •  "..track_name(1),"the world and track line")
-- The unlock is shown exactly once.
local snapshot=copy(p.campaign)
r,m=finish(p,1,1)
check(m.banner.kind=="none" and #m.badges==0 and m.trophy.tier=="gold" and r.campaign.unlocked_id==nil and not r.campaign.new_best and not r.campaign.improved,"replaying gold shows no fake NEW BEST and no second unlock")
check(same(snapshot,p.campaign),"replaying gold leaves the save state unchanged")
check(m.best.label=="BEST FINISH" and m.best.value=="1ST — GOLD" and has(page(r,p,"next").buttons,"command","next_track"),"the stored best stays visible and the next track stays reachable")

-- First-ever 2nd and 3rd place.
for position,tier in pairs({[2]="silver",[3]="bronze"}) do
    local q=profile.sanitize({})
    r,m=finish(q,1,position)
    check(m.trophy.tier==tier and m.trophy.label==string.upper(tier).." TROPHY" and m.banner.kind=="track" and campaign.status(q,world,2)=="unlocked","first "..position.." place awards "..tier.." and unlocks the next track")
    check(select(2,campaign.best(q,world[1]))==tier,tier.." is stored")
    check(m.best.value==select_model_ordinal(position).." — "..string.upper(tier) and has(m.badges,"text","NEW BEST"),"BEST FINISH stays visible next to the NEW BEST chip: "..m.best.value)
end

-- 4th place or worse: no trophy, nothing unlocked, a hint instead of a failure screen.
for _,position in ipairs({4,5,8,12}) do
    local q=profile.sanitize({})
    r,m=finish(q,1,position,{grid=12})
    local up=page(r,q,"next")
    check(m.trophy==nil and not m.record and campaign.status(q,world,2)=="locked","position "..position..": no trophy and the next track stays locked")
    check(m.banner.kind=="none" and up.next.hint=="FINISH TOP 3 TO UNLOCK THE NEXT TRACK" and up.next.track.open==false,"position "..position..": the encouraging hint on WHAT'S NEXT")
    check(labels(up.buttons)=="RACE AGAIN|DIFFICULTY|TRACK SELECT|PODIUM|MAIN MENU","position "..position..": no NEXT TRACK or CONTINUE")
    check(m.ordinal==select_model_ordinal(position) and has(m.badges,"text","NEW BEST") and m.best.value==select_model_ordinal(position),"position "..position..": shown normally, best finish without a trophy")
    check(not up.next.hint:lower():find("fail") and not up.next.hint:lower():find("lose"),"the hint stays encouraging")
end

-- Trophy upgrades: Bronze -> Silver -> Gold, never replaying the unlock.
local u=profile.sanitize({})
finish(u,1,3)
r,m=finish(u,1,2)
check(m.trophy.tier=="silver" and has(m.badges,"text","TROPHY UPGRADED") and has(m.badges,"text","NEW BEST") and m.banner.kind=="none","bronze to silver upgrades without replaying the unlock")
check(select(2,campaign.best(u,world[1]))=="silver" and r.campaign.previous_trophy=="bronze","the stored trophy became silver")
r,m=finish(u,1,1)
check(m.trophy.tier=="gold" and has(m.badges,"text","TROPHY UPGRADED") and m.banner.kind=="none" and select(2,campaign.best(u,world[1]))=="gold","silver to gold upgrades")
-- A worse result never downgrades.
for _,position in ipairs({2,3,4,9}) do
    r,m=finish(u,1,position)
    check(campaign.best(u,world[1])==1 and select(2,campaign.best(u,world[1]))=="gold" and #m.badges==0 and not r.campaign.new_best and not r.campaign.improved,"gold stays stored after finishing "..position)
    check((position<=3)==(m.trophy~=nil) and m.best.value=="1ST — GOLD","this race's trophy only for the top 3; the best line shows gold")
    check(m.banner.kind=="none" and has(page(r,u,"next").buttons,"command","next_track") and page(r,u,"next").next.hint==nil,"no hint and no new unlock after a worse replay")
end
-- A first trophy on a track that had a lesser finish is a NEW BEST, still not an "upgrade".
local first_trophy=profile.sanitize({});finish(first_trophy,1,6)
r,m=finish(first_trophy,1,3)
check(has(m.badges,"text","NEW BEST") and not has(m.badges,"text","TROPHY UPGRADED") and m.trophy.tier=="bronze","a first trophy over a trophy-less best is a new best only")

-- The same race can never be committed twice (finish callback firing twice).
local dup=profile.sanitize({});local first=result(1,1)
check(complete.commit(first,dup) and campaign.best(dup,world[1])==1,"first commit")
local fans=dup.fans;local twin=result(1,2);twin.race_id=first.race_id;twin.progression_earned=999
check(not complete.commit(twin,dup) and twin.campaign==nil and campaign.best(dup,world[1])==1 and dup.fans==fans,"a repeated race id changes nothing")
local ghost=model.build(twin,{catalog=catalog,difficulty=difficulty,profile=dup})
check(ghost.fans==nil and ghost.banner.kind=="none" and ghost.trophy==nil and ghost.best==nil and page(twin,dup,"next").next.earned==nil,"an already-awarded result shows no Fans, trophy, best line or banner")

-- Driving assists never gate progression.
local assists=profile.sanitize({})
r,m=finish(assists,1,2,{assists={auto_recovery=false,track_guidance=false}})
check(m.trophy.tier=="silver" and campaign.status(assists,world,2)=="unlocked","assists off still earn trophies and unlocks")

-- Walk the whole world: finale handling, WORLD COMPLETE once, PERFECT SET once, no invalid next track.
local w=profile.sanitize({})
for i=1,N-1 do r,m=finish(w,i,2);check(m.banner.kind=="track" and m.banner.title==track_name(i+1),"track "..i.." unlocks track "..(i+1)) end
r,m=finish(w,N,4)
local up=page(r,w,"next")
check(r.campaign.next_id==nil and m.banner.kind=="none" and up.next.hint=="FINISH TOP 3 TO CLEAR THE FINAL TRACK" and up.next.track==nil and labels(up.buttons)=="RACE AGAIN|DIFFICULTY|TRACK SELECT|PODIUM|MAIN MENU","a 4th place on the finale gives the final-track hint and no next track")
r,m=finish(w,N,2)
check(r.campaign.next_id==nil and not r.campaign.next_open and r.campaign.unlocked_id==nil,"the finale has no next track to unlock")
check(m.banner.kind=="world" and m.banner.title=="WORLD COMPLETE" and m.banner.sub=="HEAVY METAL","WORLD COMPLETE followed by the world name")
up=page(r,w,"next")
check(labels(up.buttons)=="RACE AGAIN|DIFFICULTY|TRACK SELECT|WORLD SELECT|PODIUM|MAIN MENU" and up.buttons[4].command=="results_world" and not has(up.buttons,"command","next_track") and up.next.hint=="FINAL TRACK CLEARED","WORLD SELECT replaces NEXT TRACK on the finale without taking the retry default")
check(campaign.world_state(w,world,"metal").complete and not campaign.world_state(w,world,"metal").perfect and w.campaign.worlds.metal.complete,"world completion is stored")
r,m=finish(w,N,2);check(m.banner.kind=="none" and not r.campaign.world_complete,"WORLD COMPLETE is not repeated")
for i=1,N-1 do r,m=finish(w,i,1);check(m.banner.kind=="none","upgrading track "..i.." to gold shows no world banner") end
r,m=finish(w,N,1)
check(r.campaign.world_perfect and not r.campaign.world_complete and m.banner.kind=="perfect" and m.banner.title=="PERFECT SET" and m.banner.kicker=="ALL GOLD" and m.banner.sub=="ALL GOLD  •  HEAVY METAL","the last gold reports PERFECT SET once")
check(campaign.summary(w,world,"metal").perfect and w.campaign.worlds.metal.perfect,"the perfect set is stored for World Select")
r,m=finish(w,N,1);check(m.banner.kind=="none" and not r.campaign.world_perfect,"PERFECT SET is not repeated")
-- Completing and perfecting at once: the stronger banner leads, WORLD COMPLETE becomes its kicker.
local both=profile.sanitize({});for i=1,N-1 do finish(both,i,1) end
r,m=finish(both,N,1);check(m.banner.kind=="perfect" and m.banner.kicker=="WORLD COMPLETE","a combined achievement shows one banner with both words")

-- Save/load: everything restores and nothing is announced again.
local store,real_sys={},sys
sys={get_config_string=function() return "" end,get_save_file=function() return "results-fixture" end,
    load=function(path) return copy(store[path]) or {} end,save=function(path,data) store[path]=copy(data);return true end}
local live=profile.sanitize({});finish(live,1,2);finish(live,2,1);finish(live,3,5)
profile.current=live;check(profile.save(live),"save")
local back=profile.load()
check(same(live.campaign,back.campaign),"best positions, trophies, unlocks and world flags restore exactly")
r,m=finish(back,2,1);check(m.banner.kind=="none" and #m.badges==0,"after a restart a gold replay announces nothing")
r,m=finish(back,3,2);check(m.banner.kind=="track" and has(m.badges,"text","NEW BEST"),"after a restart real progress is still announced")
profile.read_only=false;profile.current=nil;sys=real_sys

-- Stats and Fans (only values the game tracks; multipliers come from the difficulty table).
local s=profile.sanitize({fans=12450});r,m=finish(s,1,1,{fans=1250})
check(m.stats[1][1]=="RACE TIME" and m.stats[1][2]=="3:42.816" and m.stats[2][1]=="BEST LAP" and m.stats[2][2]=="1:09.442","race time and best lap")
check(m.stats[3][1]=="LAPS" and m.stats[3][2]==tostring(r.lap_count),"page 1 keeps the clock, race laps and standings; score and difficulty live on page 2")
-- The fourth line is derived from the committed standings only: WIN MARGIN for the winner, GAP TO 1ST for the others.
check(#m.stats==4 and m.stats[4][1]=="WIN MARGIN" and m.stats[4][2]=="+1.000","a winner sees the margin to the runner-up")
local _,third=finish(profile.sanitize({}),1,3)
check(#third.stats==4 and third.stats[4][1]=="GAP TO 1ST" and third.stats[4][2]=="+2.000","a podium finisher sees the gap to the winner")
check(third.field[1].gap==nil and third.field[2].gap=="+1.000" and third.field[3].gap=="+2.000" and third.field[8].gap=="+7.000","each standings row carries its gap to the winner, the winner none")
local lost=result(1,4);lost.standings[4].status="dnf";lost.standings[4].total_time=nil
local lm=model.build(lost,{catalog=catalog,difficulty=difficulty,profile=profile.sanitize({})})
check(#lm.stats==3 and lm.field[4].gap==nil,"a player who did not finish gets no gap line and no gap value")
local tie=result(1,2);tie.standings[2].total_time=tie.standings[1].total_time
check(#model.build(tie,{catalog=catalog,difficulty=difficulty,profile=profile.sanitize({})}).stats==3,"a dead heat invents no margin")
check(model.gap_text(0)==nil and model.gap_text(nil)==nil and model.gap_text(.5)=="+0.500" and model.gap_text(62.3)=="+1:02.300","gap wording: seconds below a minute, then m:ss.ms")
check(#model.build({standings={},player_position=1,track_id=world[1],difficulty="headliner"},{catalog=catalog,difficulty=difficulty,profile=profile.sanitize({})}).stats==3,"an empty field is safe")
check(m.fans.text=="+1,250" and m.perf.multiplier=="×1.25" and m.fans.amount==1250 and m.fans.total=="13,700","Fans earned, the difficulty multiplier and the committed total")
check(page(r,s,"next").next.earned=="+1,250" and page(r,s,"next").next.total=="13,700","WHAT'S NEXT repeats the Fans total")
for id,label in pairs({warm_up="×0.75",opening_act="×1.00",headliner="×1.25",encore="×1.50",legendary_set="×2.00"}) do
    local q=profile.sanitize({});local _,mm=finish(q,1,1,{difficulty=id});check(mm.perf.multiplier==label and mm.perf.difficulty==string.upper(difficulty.get(id).name),"multiplier and difficulty copy for "..id)
end
check(model.thousands(0)=="0" and model.thousands(999)=="999" and model.thousands(1000)=="1,000" and model.thousands(1234567)=="1,234,567","thousands separators")
local rec=profile.sanitize({});_,m=finish(rec,1,1,{record=true,challenges={{id="a"},{id="b"}}})
check(m.record and #m.challenges==2,"a record and two challenges reach page 2")

-- Standings: 5..12 racers fit; larger grids keep the player visible.
for grid=5,12 do
    local q=profile.sanitize({});_,m=finish(q,1,math.min(grid,3),{grid=grid})
    local players=0;for _,row in ipairs(m.field) do if row.player then players=players+1 end end
    check(#m.field==grid and m.field_size==grid and players==1 and m.field[1].label=="01","a "..grid.."-racer grid fits, with the player highlighted once")
end
local first,last=model.window((function() local l={};for i=1,16 do l[i]={is_player=i==15} end;return l end)())
check(last-first+1==model.MAX_ROWS and first<=15 and last>=15,"a 16-racer grid scrolls to the player")
first,last=model.window((function() local l={};for i=1,16 do l[i]={is_player=i==2} end;return l end)());check(first==1,"an early player keeps the top of the field")
local dnf=result(1,5);dnf.standings[8].status="dnf";dnf.standings[8].total_time=nil
check(model.build(dnf,{catalog=catalog,difficulty=difficulty,profile=p}).field[8].time=="DNF","unfinished racers read DNF")

-- PERFORMANCE: Race Difficulty and Performance Rating are separate rows with different vocabularies, and the
-- visible score rows always add up.
local pf=profile.sanitize({})
r,m=finish(pf,1,2,{difficulty="headliner",rating_name="Chart Topper",bonuses={{name="Clean Race",points=200},{name="Best Lap",points=250}}})
check(m.perf.difficulty=="HEADLINER" and m.perf.rating=="CHART TOPPER" and m.perf.difficulty~=m.perf.rating and m.perf.multiplier=="×1.25","difficulty and performance rating are separate values")
check(#m.perf.rows==4 and m.perf.rows[1].label=="2ND PLACE" and m.perf.rows[1].value=="+750" and m.perf.rows[2].label=="RIFF SCORE" and m.perf.rows[2].value=="+4,200"
    and m.perf.rows[3].label=="CLEAN RACE" and m.perf.rows[4].value=="+250" and m.perf.total=="4,950","place, Riff Score and every bonus, then the total")
local many={};for i=1,9 do many[i]={name="Bonus "..i,points=100} end
r,m=finish(profile.sanitize({}),1,1,{bonuses=many})
local summed=0;for i=3,#m.perf.rows do summed=summed+tonumber((m.perf.rows[i].value:gsub("[+,]",""))) end
check(#m.perf.rows==7 and m.perf.rows[7].label=="5 MORE BONUSES" and summed==900,"extra bonuses fold into one row that still adds up")
-- A rating never shares a name with a Race Difficulty (the real tables, not fixtures).
local real_ratings=require("game.content.foundation.results").ratings
for _,rating in ipairs(real_ratings) do
    for index=1,#difficulty.data do
        check(string.upper(rating.name)~=string.upper(difficulty.data[index].name),"rating "..rating.name.." is not a difficulty name")
    end
end
-- The unlock reveal belongs to PERFORMANCE and names the track with its place in the world.
local fresh=profile.sanitize({})
r,m=finish(fresh,1,2)
check(world[2]=="razorline_riot" and m.banner.kind=="track" and m.banner.title=="RAZORLINE RIOT" and m.banner.kicker=="NEW TRACK UNLOCKED" and m.banner.sub=="Heavy Metal — Track 02","Iron Chorus 2nd: NEW TRACK UNLOCKED, RAZORLINE RIOT, Heavy Metal — Track 02")
check(page(r,fresh,"performance").timeline.banner~=nil and page(r,fresh,"results").timeline.banner==nil,"the unlock reveal plays on page 2, not on page 1")
r,m=finish(fresh,1,2)
check(m.banner.kind=="none" and page(r,fresh,"performance").timeline.banner==nil,"a second Iron Chorus 2nd does not replay the unlock")

-- Timelines: every page and combination stays 0.8-3 s, stages are ordered, cues fall inside it and are named.
local full={record=true,challenges={{id="a"}}}
local function sample(position,opts,name) local q=profile.sanitize({});local rr=finish(q,1,position,opts);return page(rr,q,name) end
for _,name in ipairs(model.PAGES) do
    local samples={sample(1,nil,name),sample(5,nil,name),sample(2,full,name),
        (function() local q=profile.sanitize({});for i=1,N-1 do finish(q,i,1) end;local rr=finish(q,N,1);return page(rr,q,name) end)()}
    for _,mm in ipairs(samples) do
        local t=mm.timeline
        check(t.total>=.8 and t.total<=3,name.." page length "..t.total.." is 0.8-3 s")
        check(t.buttons[1]>0 and t.total>t.buttons[1],name..": buttons come last")
        if name=="results" then check(t.position[1]<t.position[2] and t.stats[1]>=t.position[2]-.1 and t.field[1]>=t.stats[1] and t.buttons[1]>=t.field[1],"results stages run in order") end
        if name=="performance" then check(t.score[1]<t.fans[1]+.3 and t.fans[1]>0 and t.buttons[1]>=t.fans[1],"performance stages run in order") end
        for _,cue in ipairs(mm.cues) do check(cue.t>=0 and cue.t<=t.total and cues.map[cue.name]~=nil,"cue "..cue.name.." is inside the "..name.." page and mapped") end
    end
end

-- Podium page: the first of four solo pages; one entry per place, only finished rows stand on it, gaps are to the winner.
check(model.PAGES[1]=="podium" and #model.PAGES==4 and model.TITLE.podium=="PODIUM","the podium opens the four solo pages")
do
    local q=profile.sanitize({});local rr=finish(q,1,3)
    local m3=page(rr,q,"podium")
    check(#m3.podium==3 and m3.podium[1].filled and m3.podium[2].filled and m3.podium[3].filled,"a full field fills all three places")
    check(m3.podium[1].name=="RACER 1" and m3.podium[1].gap==nil and m3.podium[2].gap=="+1.000" and m3.podium[3].gap=="+2.000","gaps are measured to the winner, none for the winner")
    check(m3.podium[3].player and not m3.podium[1].player and m3.podium[1].time=="1:41.000","the player stands on the podium in 3rd")
    check(m3.crowd=="THE CROWD IS WITH YOU" and m3.crowd_tier=="bronze","a bronze finish gets the bronze crowd line")
    check(m3.you_line=="YOUR FINISH 3RD   1:43.000   +2.000 BEHIND THE WINNER","the player line names place, time and gap")
    check(labels(m3.buttons)=="RACE AGAIN|DIFFICULTY|TRACK SELECT|NEXT TRACK|RESULTS|MAIN MENU" and m3.buttons[1].command=="retry","the podium page keeps the same exits, retry first")
    local t=m3.timeline
    check(t.rise[1]<t.cast[1] and t.cast[1]<t.winner[1] and t.winner[1]<t.note[1] and t.buttons[1]>=t.note[1]-.2 and t.total>t.buttons[1],"podium stages run in order")
    check(m3.cues[1].name=="reveal" and m3.cues[2] and m3.cues[2].name=="trophy","a podium finish plays reveal and trophy")
    local w=page(finish(profile.sanitize({}),1,1),profile.sanitize({}),"podium")
    check(w.crowd_tier=="gold" and w.podium[1].player and w.you_line:find("YOUR FINISH 1ST",1,true) and not w.you_line:find("BEHIND",1,true),"a win has no gap line")
    local s5=sample(5,nil,"podium")
    check(s5.crowd=="KEEP THE RIFF GOING" and s5.crowd_tier==nil and #s5.cues==1,"below the podium: encouragement and no trophy sound")
    check(not s5.podium[1].player and not s5.podium[2].player and not s5.podium[3].player and s5.you_line:find("YOUR FINISH 5TH",1,true),"a loss still shows the real podium and the player's own place")
    -- DNF / unfinished rows never stand on the podium and never invent a time.
    local thin=result(1,2,{grid=4});thin.standings[3].status="dnf";thin.standings[3].total_time=nil;thin.standings[4].status="racing"
    local pt=model.podium(thin)
    check(pt[1].filled and pt[2].filled and not pt[3].filled and pt[3].time==nil and pt[3].name==nil,"a DNF leaves its podium slot empty")
    thin.standings[2].status="dnf";thin.standings[2].is_player=true
    check(model.you_line(thin)=="YOU DID NOT FINISH","a player DNF is stated plainly")
    check(#model.podium({standings={}})==3 and not model.podium({})[1].filled and model.you_line({})=="","an empty or missing field is safe")
    -- Tied times keep their classified order and show a zero gap as no gap.
    local tie=result(1,2,{grid=3});tie.standings[2].total_time=tie.standings[1].total_time
    check(model.podium(tie)[2].gap==nil,"a tied time has no gap")
end
local hint,trophy=sample(5,nil,"results"),sample(1,nil,"results")
check(hint.timeline.trophy==nil and trophy.timeline.trophy~=nil and hint.timeline.total<trophy.timeline.total,"no trophy stage below 3rd; the page gets shorter")
check(has(trophy.cues,"name","trophy") and has(trophy.cues,"name","reveal") and has(trophy.cues,"name","best") and not has(hint.cues,"name","trophy"),"page 1 cues follow what is shown")
local perf=sample(1,full,"performance")
check(has(perf.cues,"name","unlock") and has(perf.cues,"name","record") and has(perf.cues,"name","challenge"),"page 2 cues follow the unlock, record and challenge")
check(not has(sample(1,nil,"results").cues,"name","unlock"),"the unlock sound never plays on page 1")

-- Input gating: Confirm / Back only skip while the reveal runs; every input is dead for the guard window after it ends.
for _,name in ipairs({"confirm","back"}) do check(model.gate(name,false,0)=="skip","before the end "..name.." skips") end
for _,name in ipairs({"up","down","left","right","any"}) do check(model.gate(name,false,0)=="block","before the end "..name.." is ignored") end
for _,name in ipairs({"confirm","back","down","left"}) do
    check(model.gate(name,true,0)=="block" and model.gate(name,true,model.GUARD-.01)=="block","inside the guard "..name.." is ignored")
    check(model.gate(name,true,model.GUARD)=="pass" and model.gate(name,true,5)=="pass","after the guard "..name.." reaches the buttons")
end
check(model.GUARD>0 and model.gate("confirm",true,nil)=="block","a missing guard clock never opens the buttons")
for _,name in ipairs({"confirm","back","left","right"}) do check(model.gate(name,false,model.GUARD)=="pass","decorative reveals never hold up "..name.." after the short entry guard") end

-- Audio: every mapped sound exists in the project's registry; nothing external is introduced.
for step,entry in pairs(cues.map) do
    local list=type(entry)=="string" and {entry} or entry
    for _,e in ipairs(list) do
        local id=type(e)=="string" and e or e[1]
        check(sounds[id]~=nil and sounds[id].bank=="ui","step "..step.." uses the registered UI sound "..id)
    end
end

-- NEXT TRACK guard: only an open next track starts race setup; the final track and locked tracks are refused.
local state=require "game.app.state"
local nav=require "game.app.results_nav"
local real=sys
sys={get_config_string=function(_,default) return default end}
local entered={}
local flow={showcase=function(_,name) entered[#entered+1]=name end}
local g=profile.sanitize({});state.settings=g;state.mode="solo";state.world_index=1;state.track_index=1
local rr=result(1,1);complete.commit(rr,g);state.result=rr
check(nav.next_track({},flow) and entered[1]=="DIFFICULTY" and state.track_index==2 and state.track_stage=="track" and state.world_index==1,"NEXT TRACK selects the unlocked track and opens race setup")
check(#entered==1,"it enters race setup once and never starts a race by itself")
local locked=profile.sanitize({});state.settings=locked;state.track_index=1
rr=result(1,6);complete.commit(rr,locked);state.result=rr;entered={}
check(not nav.next_track({},flow) and #entered==0 and state.track_index==1,"a locked next track is refused without changing the selection")
local done=profile.sanitize({});for i=1,N-1 do finish(done,i,1) end
state.settings=done;rr=result(N,1);complete.commit(rr,done);state.result=rr;state.track_index=N
check(not nav.next_track({},flow) and #entered==0 and state.track_index==N,"the final track never offers an invalid next track")
nav.select({},flow,"world");check(entered[1]=="TRACK_SELECT" and state.track_stage=="world" and state.track_index==1,"CONTINUE opens the world stage")
nav.select({},flow,"track");check(entered[2]=="TRACK_SELECT" and state.track_stage=="track" and state.track_index==N,"TRACK SELECT opens the track stage on the raced track")
state.settings=g;state.result=rr;entered={}
rr=result(1,1);state.result=rr
local before=copy(g)
check(nav.difficulty({},flow) and entered[1]=="DIFFICULTY" and state.track_index==1,"difficulty action opens the same raced track without loading a race")
check(same(g,before),"opening same-track setup never changes progression or awards")
rr.tour={run_id="locked",leg=1};entered={}
check(not nav.difficulty({},flow) and #entered==0,"a locked tour cannot change difficulty through solo results")
rr.tour=nil;rr.mode="coop"
check(not nav.difficulty({},flow),"co-op results retain their separate flow")
state.result=nil;state.settings=nil;sys=real
-- Package 12 (R-01 of package 00): Back on the race screens. The finish coast has no Back: the result is committed while the state is RACE_FINISH or RESULTS,
-- and leaving for the main menu there lost the race (0 Fans, no record, a championship race not counted).
do
    local race_screen=require "game.ui.race.screen"
    check(race_screen.back_command("RACE_FINISH")==nil,"Back during the finish coast leaves nothing (the result is not committed yet)")
    check(race_screen.back_command("RACE_INTRO")=="skip_reveal" and race_screen.back_command("RACE_LOADING")=="track_select","Back still skips the opening and leaves loading")
    check(race_screen.back_command("SOMETHING_ELSE")=="main_menu","every other race screen keeps its way out")
end
print("RESULTS MODEL PASS: "..count.." trophy, upgrade, unlock-once, world complete, perfect set, persistence, stats, standings, timeline, audio and navigation assertions")
