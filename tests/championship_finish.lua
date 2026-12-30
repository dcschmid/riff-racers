-- Championship race finish and 3D podium contracts. Pure Lua: stage layout/clips/projection, the podium occupants of a race versus
-- the final table (never mixed), and the combined finish view-model. This does not prove rendering; the native show-review does.
local podium=require "game.ui.presentation.podium"
local stage_data=require "game.ui.championship.stage_data"
local model=require "game.ui.championship.finish_model"
local profile=require "game.core.progression.profile"
local manager=require "game.core.championship.manager"
local rules=require "game.core.championship.rules"
local difficulty=require "game.core.race.difficulty"
local catalog=require "game.content.catalog"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
-- Performance mapping: only an honest finish earns a cheer.
check(podium.performance(1,"finished")=="winner" and podium.performance(2,"finished")=="cheer" and podium.performance(3,"finished")=="cheer","podium places perform")
check(podium.performance(4,"finished")=="proud" and podium.performance(6,"finished")=="proud" and podium.performance(7,"finished")=="gutted","off the podium: proud then gutted")
check(podium.performance(1,"dnf")=="angry" and podium.performance(2,"dsq")=="angry","a DNF/DSQ never cheers")
local intro,hold=podium.clips("winner");check(intro=="victory_jubilation" and hold=="victory_idle","the winner uses the standing victory clips")
-- The clips exist for every presentation rig.
for _,slug in ipairs({"mika-blaze","daniel-stormforge","tex-rivers","nia-solara","rhythm-kaur","zoe-volt","jax-monroe","luca-moretti","leo-cruz","sage-chen","valen-koa","imani-reed"}) do
    local f=io.open("game/ui/presentation/"..slug..".animationset");check(f,"animation set exists "..slug);local text=f:read("*a");f:close()
    for _,kind in ipairs({"winner","cheer","proud","gutted","angry"}) do
        local a,b=podium.clips(kind)
        check(text:find("/"..a..".glb",1,true) and text:find("/"..b..".glb",1,true),slug.." animation set holds the "..kind.." clips")
    end
end
-- Projection: the plates hang on the real step fronts and do not overlap at the resting camera.
local rest=podium.REST;local fov=math.rad(34)
local xs={}
for i=1,3 do
    local s=podium.SLOT[i];local x,y=podium.project({s.x,.45,.95},rest.pos,rest.target,fov)
    check(x and x>0 and x<1280 and y>150 and y<340,"step front "..i.." is on screen above the controls")
    xs[i]=x
end
check(xs[1]>640 and xs[1]<730,"the winner's step sits a little right of centre, leaving the left text column free")
check(xs[1]-xs[2]>=255 and xs[3]-xs[1]>=255,"three 250-unit plates fit side by side")
local fx,fy=podium.project({0,.98,0},rest.pos,rest.target,fov);local hx,hy=podium.project({0,2.85,0},rest.pos,rest.target,fov)
check(fy>300 and hy<600 and hy>fy+180,"the winner stands inside the picture below the headline band")
check(podium.project({0,1,20},rest.pos,rest.target,fov)==nil,"points behind the camera are not projected")
-- Package 13: the finale's plates (250 wide) are one plate apart on every frame of the show. Raw, the wide shot squeezes them to 175 units (t = 5.3 s; measured in the engine:
-- the champion's plate was covered by the other two from 4.7 s to 8.3 s); podium.spread keeps the winner's plate where it is and moves the other two out only as far as needed.
do
    local min=podium.PLATE.w+podium.PLATE.gap
    local worst_raw,worst=1e9,1e9
    for step=0,260 do
        local t=step*.05
        for _,reduced in ipairs({false,true}) do
            local raw={}
            for i=1,3 do raw[i]=podium.plate(i,"final",t,reduced,250) or 640 end
            local out=podium.spread(raw)
            worst_raw=math.min(worst_raw,raw[1]-raw[2],raw[3]-raw[1]);worst=math.min(worst,out[1]-out[2],out[3]-out[1])
            check(out[1]==raw[1],"the winner's plate never moves")
            check(out[2]<=raw[2]+1e-9 and out[3]>=raw[3]-1e-9,"the others only move outwards")
            if raw[1]-raw[2]>=min and raw[3]-raw[1]>=min then check(out[2]==raw[2] and out[3]==raw[3],"plates that already have room do not move") end
        end
    end
    check(worst_raw<min-30,"the wide shot really squeezes the raw plates (closest "..string.format("%.0f",worst_raw).." units, a plate is "..podium.PLATE.w..")")
    check(worst>=min-1e-9,"after the spread no two plates are closer than one plate and a gap ("..string.format("%.1f",worst)..")")
    local rest3={};for i=1,3 do rest3[i]=podium.plate(i,"final",99,false,250) end
    check(rest3[1]-rest3[2]>=min and rest3[3]-rest3[1]>=min,"at the resting framing nothing needs to move")
    -- The trophy glint (finale only): once, after the cup has reached its pose, bounded, absent when calm or skipped, and no extra light pool.
    local G=podium.GLINT
    check(G.at>podium.FINAL.enter[1]+2.5 and G.at<podium.FINAL.done,"the glint comes after the cup is up, inside the show ("..G.at.." s)")
    check(podium.glint(G.at-.01,false)==0 and podium.glint(G.at+G.length,false)==0 and podium.glint(99,false)==0 and podium.glint(G.at+.5,true)==0,"no glint before, after, when skipped (t = 99) or when calm")
    local gpeak,glast,grises,gfalls=0,0,true,0
    for i=1,400 do
        local v=podium.glint(G.at+i*.01,false);gpeak=math.max(gpeak,v)
        if v>glast+1e-9 then grises=grises and gfalls==0 else gfalls=gfalls+1 end
        glast=v
    end
    check(gpeak>.5*G.gain and gpeak<=G.gain+1e-9 and grises and gfalls>200,"one swell: it rises once to about its gain ("..string.format("%.2f",gpeak).."), then only settles")
    local theme_={accent={.2,.8,1},secondary={1,.3,.5}}
    local base=podium.pools(theme_,"final",G.at-1,nil,false);local lit=podium.pools(theme_,"final",G.at+.5,nil,false)
    check(#base==6 and #lit==6 and lit[1].intensity>base[1].intensity+.3,"in the finale the gold key swells with the glint and no pool is added (the renderer holds six)")
    check(podium.pools(theme_,"final",G.at+.5,nil,true)[1].intensity<=base[1].intensity*1.06+1e-9,"calm: the gold key keeps its ordinary pulse")
    check(podium.pools(theme_,"race",G.at+.5,nil,false)[1].intensity<1.06,"the race podium never glints")
    check(podium.spread({[1]=640})[1]==640 and podium.spread({})[1]==nil and podium.spread({[2]=500,[3]=900})[2]==500,"missing plates are left alone")
end
-- Camera: reduced motion starts on the final framing.
local pos=podium.camera("race",0,true);check(math.abs(pos[1]-rest.pos[1])<1e-6 and math.abs(pos[3]-rest.pos[3])<1e-6,"reduced motion starts on the resting framing")
local early=podium.camera("race",0,false);check(early[1]<-4,"the sweep starts low and to the left")
-- Occupants.
local function row(id,position,status,time) return {driver_id=id,driver_name=id,position=position,status=status or "finished",total_time=time or 200+position,championship_points=rules.score(position,status or "finished"),is_player=false} end
local ids=rules.grid()
local function field(order,dnf)
    local out={}
    for i,id in ipairs(order) do out[i]=row(id,i,dnf and dnf[id] or "finished") end
    return {standings=out,driver_id=order[1]}
end
local data=stage_data.race(field(ids),ids[1])
check(data.kind=="race" and #data.slots==3 and data.slots[1].driver_id==ids[1] and data.slots[3].driver_id==ids[3],"the race podium holds the three best finishers")
check(data.outside==nil,"a podium finisher is not shown twice")
local with_dnf=field(ids,{[ids[1]]="dnf",[ids[2]]="dsq"})
with_dnf.standings[1].position,with_dnf.standings[2].position=11,12
for i=3,12 do with_dnf.standings[i].position=i-2 end
table.sort(with_dnf.standings,function(a,b) return a.position<b.position end)
data=stage_data.race(with_dnf,ids[1])
check(data.slots[1].driver_id==ids[3] and data.slots[1].status=="finished","a DNF/DSQ never takes a podium step")
check(data.outside and data.outside.driver_id==ids[1] and data.outside.status=="dnf","the player who retired stands apart from the podium")
local thin={standings={row(ids[1],1),row(ids[2],2),row(ids[3],3,"dnf"),row(ids[4],4,"dnf")},driver_id=ids[1]}
data=stage_data.race(thin,ids[1]);check(#data.slots==2 and data.slots[3]==nil,"a thinned field leaves the third step empty instead of inventing a result")
local seventh=field(ids);data=stage_data.race(seventh,ids[7]);check(data.outside and data.outside.place==7,"the player outside the podium is placed apart with their real place")
-- Final: the series table, not the last race.
local rows={};for i,id in ipairs(ids) do rows[i]={position=i,driver_id=id,points=100-i,wins=0} end
data=stage_data.final(rows,ids[5]);check(data.kind=="final" and data.slots[1].driver_id==ids[1] and data.outside and data.outside.place==5,"the final shows the championship table order and the player's own place")
-- Finish view-model against a real accepted run.
local p=profile.sanitize({})
local run=assert(manager.start(p,"metal",ids[1],"headliner"))
local function accept(order,opts)
    local r=field(order);r.difficulty=run.difficulty;r.world_id=run.world_id;r.track_id=manager.next(run);r.lap_count=difficulty.get(run.difficulty).lap_count
    r.mode="solo";r.finalized=true;r.race_id=manager.race_id(run);r.championship={instance_id=run.instance_id,race_index=#run.results+1}
    r.driver_id=ids[1]
    for _,x in ipairs(r.standings) do x.is_player=x.driver_id==ids[1] end
    assert(manager.accept(p,r));return r
end
local order={};for i=2,#ids do order[#order+1]=ids[i] end;order[#order+1]=ids[1]
local r1=accept(order)   -- the player finishes last; an AI wins the race
local next_track=catalog.track(manager.next(run))
local m=model.build(r1,run,catalog.track(r1.track_id),next_track)
check(m.title==string.upper(ids[2]).." WINS" or m.slots[1].driver_id==ids[2],"the headline names the race winner (an AI here)")
check(m.slots[1].driver_id==ids[2] and not m.winner_is_player,"the race winner is not the player")
check(m.you and m.you.position==12 and m.you.tone=="low","the player's own finish is reported honestly")
check(m.series and m.series.points==rules.table(run)[12].points and m.series.position==12 and m.series.gained==rules.score(12,"finished"),"series position and points come from the accepted run")
check(m.primary.command=="champ_next" and m.primary.hint:find(string.upper(next_track.name),1,true),"one bold next step names the next race")
-- Package 12: the series standing in words comes from the table (distance to the leader), and the result line is never cut by the card.
local leader_points=rules.table(run)[1].points
check(m.series.lead==leader_points-m.series.points and m.series.leader==false,"a trailing player's margin is the distance to the leader's points")
check(m.series.line==(m.series.lead.." "..(m.series.lead==1 and "PT" or "PTS").." BEHIND 1ST"),"the margin is worded from that number")
check(not m.you.line:find("BEHIND THE WINNER",1,true) and m.you.line:find("^YOUR FINISH 12TH"),"the card line keeps place and time; the gap to the winner stays, the long sentence does not")
check(model.series_line(true,13)=="LEADING BY 13 PTS" and model.series_line(true,1)=="LEADING BY 1 PT","a leader's margin over the runner-up")
check(model.series_line(true,0)=="TIED FOR THE LEAD" and model.series_line(false,0)=="TIED WITH 1ST","a tie is said as a tie, never as a lead")
check(model.series_line(false,7)=="7 PTS BEHIND 1ST" and model.series_line(true,nil)==nil,"no table row to compare with: no sentence")
check(model.move_line(6,8)=="DOWN 2 FROM #6" and model.move_line(8,6)=="UP 2 FROM #8" and model.move_line(5,5)==nil and model.move_line(nil,5)==nil,"the movement is worded from the previous and the new place; no change, no line")
check(m.series.move==model.move_line(m.series.from,m.series.position),"the card's movement line comes from the accepted run's previous table")
check(model.footer("NEXT RACE",false)=="ENTER / A  NEXT RACE    Y / TAB  FULL RESULTS","the footer does not offer CLOSE TABLES while no table is open")
check(model.footer("NEXT RACE",true):find("CLOSE TABLES",1,true) and model.footer("NEXT RACE",true):find("ESC / B",1,true),"with the tables open the footer names the keys that close them")
check(#m.race_rows==12 and #m.table_rows==12,"full tables are available on the same screen")
for i=2,5 do accept(i%2==0 and ids or order) end
check(run.completed,"the fixture completes its fifth race")
m=model.build(run.results and r1,run,catalog.track(r1.track_id),nil)
check(m.completed and m.primary.command=="champ_ceremony","after the last race the next step is the championship finale, not another race")
check(m.series.leader==(rules.table(run)[1].driver_id==ids[1]),"the series leader flag follows the table, not the race")
do
    local t=rules.table(run);local own_row
    for _,r in ipairs(t) do if r.driver_id==ids[1] then own_row=r end end
    local expected=m.series.leader and own_row.points-t[2].points or t[1].points-own_row.points
    check(m.series.lead==expected,"the lead is read from the final table: runner-up margin for the leader, leader distance for everyone else")
end
-- Finale model: the champion comes from the series table; the last race's winner never decides it.
local ceremony=require "game.ui.championship.ceremony_model"
local table_=rules.table(run)
local fm=ceremony.build(run,{name="Metal Championship"})
check(fm.champion.driver_id==table_[1].driver_id and fm.slots[1].driver_id==table_[1].driver_id,"the finale champion is the first row of the series table")
check(fm.slots[2].driver_id==table_[2].driver_id and fm.slots[3].driver_id==table_[3].driver_id,"second and third come from the same table")
check(fm.you and fm.you.place>=1 and fm.you.place<=12,"the player's own place is reported")
local mine
for _,r in ipairs(table_) do if r.driver_id==run.driver_id then mine=r end end
check(fm.you.place==mine.position and fm.you.points==mine.points,"the player's final place and points come from the table")
check(fm.player_is_champion==(table_[1].driver_id==run.driver_id),"champion flag follows the series table")
if not fm.player_is_champion then
    check(fm.title=="WORLD CHAMPION" and not fm.sub:find("YOU WON",1,true) and fm.verdict:find("BEHIND",1,true) and fm.you.behind==table_[1].points-mine.points,"a lost championship names the real champion and the real gap")
else check(fm.sub:find("YOU WON THE TITLE",1,true),"a won championship says so")
end
-- Package 15: the recap of the five stages, the player's season and the trophy are read from the accepted run and the career record alone.
do
    local world=require("game.core.championship.worlds").get("metal")
    local rm=ceremony.build(run,world,p)
    check(#rm.stages==5 and #run.track_ids==5,"the recap lists the five stages of the series")
    local points_sum,own_wins,own_podiums=0,0,0
    for i,st in ipairs(rm.stages) do
        local race=run.results[i];local winner,own
        for _,r in ipairs(race.rows) do
            if r.position==1 then winner=r.driver_id end
            if r.driver_id==run.driver_id then own=r end
        end
        check(st.index==i and st.done and st.track_id==run.track_ids[i] and st.name==string.upper(catalog.track(run.track_ids[i]).name),"stage "..i.." is the track of that race, in route order")
        check(st.texture==catalog.track(run.track_ids[i]).texture,"stage "..i.." carries the real preview of its track")
        check(st.winner_id==winner and st.winner_is_player==(winner==run.driver_id),"stage "..i.." names the driver classified first")
        check(st.place==own.position and st.points==own.points and st.result==require("game.ui.track_select.model").ordinal(own.position),"stage "..i.." carries the player's own place and points")
        points_sum=points_sum+st.points;own_wins=own_wins+(st.winner_is_player and 1 or 0);own_podiums=own_podiums+(st.place<=3 and 1 or 0)
    end
    check(points_sum==rm.you.points and own_wins==rm.you.wins and own_podiums==rm.you.podiums,"the stage points, wins and podiums add up to the season the table reports")
    check(rm.trophy and rm.trophy.kind=="open" and rm.trophy.title=="METAL CHAMPION TROPHY" and rm.trophy.line=="WIN THE TITLE ON HEADLINER TO EARN IT","a series that did not win the title shows what earns the trophy, and does not claim it")
    check(ceremony.build(run,nil,nil).trophy.title=="CHAMPION TROPHY","a world without a trophy name and a missing profile still build the finale")
    -- A won title: the trophy this series earned, then a second title on the same difficulty (the trophy is already in the room).
    local function title_run(profile_)
        local r=assert(manager.start(profile_,"metal",ids[1],"headliner"))
        for i=1,5 do
            local res=field(ids);res.difficulty=r.difficulty;res.world_id=r.world_id;res.track_id=manager.next(r);res.lap_count=difficulty.get(r.difficulty).lap_count
            res.mode="solo";res.finalized=true;res.race_id=manager.race_id(r);res.championship={instance_id=r.instance_id,race_index=#r.results+1};res.driver_id=ids[1]
            for _,x in ipairs(res.standings) do x.is_player=x.driver_id==ids[1] end
            assert(manager.accept(profile_,res))
        end
        return r
    end
    local p2=profile.sanitize({})
    local won=title_run(p2)
    local wm=ceremony.build(won,world,p2)
    check(wm.player_is_champion and wm.trophy.kind=="earned" and wm.trophy.title=="METAL CHAMPION TROPHY EARNED" and wm.trophy.line=="HEADLINER","a won title says the trophy was earned by this series")
    check(wm.you.wins==5 and wm.you.podiums==5 and wm.stages[3].winner_is_player and wm.stages[5].result=="1ST","five stage wins are five wins on the recap")
    local again=title_run(p2)
    local am=ceremony.build(again,world,p2)
    check(am.trophy.kind=="held" and am.trophy.line=="ALREADY IN YOUR TROPHY ROOM" and am.trophy.title=="METAL CHAMPION TROPHY","a second title shows the trophy that is already in the room, not a new one")
    p2.career.worlds.metal.headliner.trophy=nil
    check(ceremony.build(again,world,p2).trophy==nil,"a title without a trophy record makes no trophy claim")
    -- Races that were not finished, a race nobody finished and a series with a missing result are said as they are.
    local synthetic={driver_id="a",track_ids={"iron_chorus","razorline_riot","cathedral_of_ash"},results={
        {rows={{driver_id="b",position=1,status="finished",points=25},{driver_id="a",position=12,status="dnf",points=0}}},
        {rows={{driver_id="b",position=11,status="dsq",points=0},{driver_id="a",position=12,status="dnf",points=0}}}}}
    local st=ceremony.stages(synthetic)
    check(st[1].result=="DNF" and st[1].winner_id=="b" and st[1].winner_name=="B" and not st[1].winner_is_player,"a retired player's stage reads DNF and still names the winner")
    check(st[2].winner_id==nil and st[2].winner_name==nil and st[2].result=="DNF","a race with no finisher names no winner")
    check(st[3].done==false and st[3].result==nil and st[3].place==nil and st[3].name==string.upper(catalog.track("cathedral_of_ash").name),"a stage without a result is listed as not done and carries no invented result")
    synthetic.results[2].rows[2].status="disqualified"
    check(ceremony.stages(synthetic)[2].result=="DSQ","a disqualification reads DSQ")
    check(ceremony.wins(0)=="0 WINS" and ceremony.wins(1)=="1 WIN" and ceremony.wins(4)=="4 WINS","a single win is a WIN, not 1 WINS (plates, verdict card, headline)")
    local cm=ceremony.build(run,world,p)
    check(cm.sub:sub(-#ceremony.wins(cm.champion.wins))==ceremony.wins(cm.champion.wins),"the headline words the champion's wins with that helper")
    check(ceremony.footer(false,true)=="ENTER / A  CONTINUE    Y / TAB  RECAP & STANDINGS    ESC / B  SKIP SHOW","while the show plays Esc skips it")
    check(ceremony.footer(false,false)=="ENTER / A  CONTINUE    Y / TAB  RECAP & STANDINGS    ESC / B  CONTINUE","after the show Esc leaves, as CONTINUE does (it was labelled SKIP SHOW)")
    check(ceremony.footer(true,false):find("Y / TAB  CLOSE RECAP",1,true) and ceremony.footer(true,true):sub(-20)=="ESC / B  CLOSE RECAP","with the recap open both keys name what closes it")
end
local forced=model.build(run.results[#run.results] and r1,run,catalog.track(r1.track_id),nil)
check(forced.slots[1].driver_id==ids[2],"the first race winner is a race fact; it does not change the finale champion")
-- The player outside the podium stands on screen, right of the steps.
local ox,oy=podium.project({podium.OUTSIDE.x,0,podium.OUTSIDE.z},rest.pos,rest.target,fov)
check(ox and ox>1000 and ox<1230 and oy>100,"an outside player stands inside the frame, right of the third step")
-- Quick Race finish: same stage, exits and campaign news come from the results model.
local quick_source={};for k,v in pairs(r1) do quick_source[k]=v end
quick_source.championship=nil;quick_source.player_position=12;quick_source.is_quick=true
local q=model.quick(quick_source,{catalog=catalog,difficulty=difficulty,profile=p})
check(q.quick and #q.slots>=1 and #q.race_rows==12,"a Quick Race finish lists the real classification")
check(q.buttons[1].command=="retry" and q.primary.command=="retry","Race Again is the first and primary exit")
local cmds={};for _,b in ipairs(q.buttons) do cmds[b.command]=true end
check(cmds.results_tracks and cmds.main_menu and cmds.results_next and cmds.results_difficulty,"every solo exit stays one press away")
check(#q.extra<=2 and q.you and q.you.position==12 and q.table_rows==nil,"at most two news lines; no championship table in a Quick Race")
-- Package 12: a field with missing optional times, a dead heat and a name the roster does not know still builds a complete finish screen: no time is invented, no row is dropped.
do
    local odd=field(ids)
    for i,row_ in ipairs(odd.standings) do row_.is_player=i==5;if i==5 then odd.driver_id=row_.driver_id end end
    odd.standings[1].total_time=nil                                  -- the winner's time is missing
    odd.standings[3].total_time=odd.standings[2].total_time          -- a dead heat for 2nd / 3rd
    odd.standings[5].total_time=nil;odd.standings[5].best_lap=nil    -- the player's own time and best lap are missing
    odd.standings[7].driver_name=nil
    odd.race_id="odd";odd.track_id=r1.track_id;odd.world_id=run.world_id;odd.mode="solo";odd.player_position=5
    local ok,om=pcall(model.quick,odd,{catalog=catalog,difficulty=difficulty,profile=p})
    check(ok and om.slots[1].filled and #om.race_rows==12,"a missing winner time still builds the screen with all twelve rows"..(ok and "" or (": "..tostring(om))))
    check(om.slots[1].time=="—" and om.race_rows[1].value=="—" and om.race_rows[5].value=="—","a missing time is a dash, never a made-up number")
    check(om.slots[3].gap==nil or om.slots[3].gap:sub(1,1)=="+","a dead heat has no negative or invented gap")
    check(om.you and om.you.position==5 and om.you.line:find("YOUR FINISH 5TH",1,true)==1,"the player's own line survives a missing time")
end
-- Package 12 follow-up: the rival of the race and the saved highlights. The rival is a read of the live rivalry record (app/result.lua) shown on the card; it is not saved.
do
    local function standings_of(me,other,other_status)
        return {{driver_id="me",driver_name="Me",position=me,status="finished",is_player=true},
            {driver_id="jax_monroe",driver_name="Jax Monroe",position=other,status=other_status or "finished"}}
    end
    local function rival_for(me,other,status) return model.rival({driver_id="me",rival={driver_id="jax_monroe"},standings=standings_of(me,other,status)}) end
    local a=rival_for(7,5)
    check(a and a.title=="RIVAL: JAX MONROE" and a.detail=="2 PLACES AHEAD","a rival who finished two places ahead: "..tostring(a and a.detail))
    check(rival_for(5,6).detail=="1 PLACE BEHIND","one place behind is singular, and behind")
    check(rival_for(5,6,"dnf").detail=="DID NOT FINISH" and rival_for(5,6,"dsq").detail=="DISQUALIFIED","a rival who did not finish says so instead of a place")
    local out=model.rival({driver_id="me",rival={driver_id="jax_monroe"},standings={{driver_id="me",position=12,status="dnf"},{driver_id="jax_monroe",driver_name="Jax Monroe",position=3,status="finished"}}})
    check(out and out.detail=="FINISHED 3RD","a player who did not finish is only told where the rival finished")
    check(model.rival({driver_id="me",standings=standings_of(7,5)})==nil,"no rival on the result: no rival lines")
    check(model.rival({driver_id="me",rival={driver_id="ghost"},standings=standings_of(7,5)})==nil,"a rival who is not in the classification is not shown")
    check(model.rival({driver_id="me",rival={driver_id="jax_monroe"},standings={{driver_id="jax_monroe",position=1,status="finished"}}})==nil,"without the player in the classification there is nothing to compare")
    check(model.rival(nil)==nil and model.rival({})==nil,"no result, no rival")
    check(q.library and q.library.command=="rewind_library" and q.library.label=="SAVED HIGHLIGHTS","a Quick Race finish reaches the saved highlights")
    check(model.build(r1,run,catalog.track(r1.track_id),nil).library==nil,"a championship finish does not offer the library (no track select to land on)")
    local with=model.quick((function() local c={};for k,v in pairs(quick_source) do c[k]=v end;c.rival={driver_id=quick_source.standings[3].driver_id};return c end)(),{catalog=catalog,difficulty=difficulty,profile=p})
    check(with.rival and with.rival.name==string.upper(require("game.core.racers.definitions").short_name(quick_source.standings[3].driver_id)) and with.rival.detail:find("PLACES AHEAD",1,true),"the Quick model carries the rival of the result")
    -- The adapter: the strongest fall-out of the player in the session's rivalry record, in either direction; below the rival level nothing is shown.
    local result_adapter=require "game.app.result"
    local floor=require("game.content.foundation.rivalry").levels[2]
    local function session_with(pairs_)
        return {rivalry={pairs=pairs_},entries={{driver="mika_blaze"},{driver="daniel_stormforge"},{driver="tex_rivers"},{driver="nia_solara"}}}
    end
    check(result_adapter.rival({},1)==nil and result_adapter.rival({rivalry={}},1)==nil,"a session without a rivalry record has no rival")
    check(result_adapter.rival(session_with({}),1)==nil,"no fall-out, no rival")
    check(result_adapter.rival(session_with({[1]={holder=1,target=2,peak=floor-1,incidents=4}}),1)==nil,"a fall-out below the rival level is not a rival")
    local both=result_adapter.rival(session_with({[1]={holder=2,target=1,peak=floor+5,incidents=1},[2]={holder=1,target=2,peak=floor+20,incidents=2}}),1)
    check(both and both.driver_id=="daniel_stormforge" and both.peak==floor+20 and both.incidents==3,"both directions of a pair count as one rival: the higher peak, the incidents added")
    local strongest=result_adapter.rival(session_with({[1]={holder=2,target=1,peak=40,incidents=1},[2]={holder=1,target=3,peak=70,incidents=1},[3]={holder=4,target=3,peak=99,incidents=9}}),1)
    check(strongest and strongest.driver_id=="tex_rivers","the strongest fall-out of the player wins, a quarrel between two other racers is not the player's")
    local tie=result_adapter.rival(session_with({[1]={holder=1,target=3,peak=50,incidents=2},[2]={holder=1,target=2,peak=50,incidents=2}}),1)
    check(tie and tie.driver_id=="daniel_stormforge","a tie goes to the lower grid index, whatever the table order")
    check(result_adapter.rival(session_with({[1]={holder=1,target=9,peak=80,incidents=1}}),1)==nil,"a racer the session does not know is never invented")
    -- The same with the REAL rivalry memory (core/ai/rivalry.lua) fed with real incidents: the adapter reads the record shape the game really writes, not one assumed here.
    do
        local events=require "game.core.audio.events"
        local rivalry=require "game.core.ai.rivalry"
        local live={karts={{},{},{},{}},difficulty={id="headliner"},bus=events.new(),race={elapsed=100},
            entries={{driver="mika_blaze"},{driver="daniel_stormforge"},{driver="tex_rivers"},{driver="nia_solara"}}}
        local rv=rivalry.new(live)
        check(result_adapter.rival(live,1)==nil,"a fresh race has no rival")
        local function hit(offender,victim,at) live.race.elapsed=at;rivalry.incident(live,rv,{offender=offender,victim=victim,class="severe",confidence=1}) end
        hit(3,4,110);hit(3,4,130);hit(3,4,150)                       -- Tex hits Nia three times: a quarrel of two other racers
        check(result_adapter.rival(live,1)==nil,"a quarrel between two other racers is not the player's rival")
        hit(1,2,170)                                                 -- the player hits Daniel once: below the rival level
        local one=result_adapter.rival(live,1)
        hit(1,2,190);hit(1,2,210)                                    -- and again: Daniel now holds a real grudge against the player
        local real=result_adapter.rival(live,1)
        check(real and real.driver_id=="daniel_stormforge" and real.peak>=floor and real.incidents==3,"the player's repeated contact makes Daniel the rival, read from the real record: "..tostring(real and real.peak))
        check(one==nil or one.peak<real.peak,"the rival's peak grows with the quarrel (one contact: "..tostring(one and one.peak)..", three: "..real.peak..")")
        check(rv.pairs[1*64+2] or rv.pairs[2*64+1],"the record has the directed pair the adapter reads")
    end
end
-- Package 13: a close finish. The call comes from the two limits and the two labels Riff Rewind already owns; the podium's contests only; nothing invented.
do
    local close_finish=require "game.ui.championship.close_finish"
    local rewind=require "game.core.rewind.config"
    local function race(g12,g23,extra)
        local rows={row("a",1,"finished",200),row("b",2,"finished",200+g12),row("c",3,"finished",200+g12+g23),row("d",4,"finished",260),row("e",5,"finished",261)}
        for k,v in pairs(extra or {}) do rows[k]=v end
        return {standings=rows,driver_id="a"}
    end
    check(close_finish.of(race(1.7,1.7))==nil,"an ordinary finish (1.7 s apart) has no call")
    local c=close_finish.of(race(.031,1.7))
    check(c and c.kind=="photo" and c.place==1 and c.title==rewind.labels.photo and c.detail=="WIN BY 0.031 S" and c.winner=="a" and c.other=="b","a gap below photo_seconds is a photo finish for the win, worded with the Riff Rewind label and the real margin")
    check(close_finish.of(race(rewind.photo_seconds-1e-6,1.7)).kind=="photo","just below the photo limit is a photo finish")
    c=close_finish.of(race(rewind.photo_seconds,1.7))
    check(c and c.kind=="close" and c.title==rewind.labels.finish,"the photo limit itself is strict (as in rewind/detect.lua): that is a close finish, RACE TO THE LINE")
    check(close_finish.of(race(rewind.close_finish_seconds-1e-6,1.7)).kind=="close","just below the close limit is a close finish")
    check(close_finish.of(race(rewind.close_finish_seconds,1.7))==nil,"the close limit itself is strict: an ordinary finish")
    c=close_finish.of(race(1.7,.02))
    check(c and c.kind=="photo" and c.place==2 and c.detail=="2ND PLACE BY 0.020 S" and c.winner=="b" and c.other=="c","the contest for second place is called too")
    c=close_finish.of(race(.2,.03))
    check(c and c.kind=="photo" and c.place==2,"a photo finish outranks a close one, wherever it is on the podium")
    c=close_finish.of(race(.03,.02))
    check(c and c.place==1,"two photo finishes: the win comes first")
    c=close_finish.of(race(.2,.3))
    check(c and c.kind=="close" and c.place==1,"two close finishes: the win comes first")
    check(close_finish.of(race(1.7,1.7,{[4]=row("d",4,"finished",200+1.7+1.7+.01),[5]=row("e",5,"finished",200+1.7+1.7+.02)}))==nil,"a tight finish behind the podium is a highlight of Riff Rewind, not a podium call")
    c=close_finish.of(race(0,1.7))
    check(c and c.kind=="photo" and c.detail=="SAME FINISHING TIME","equal times say so and invent no margin")
    check(close_finish.of(race(-.02,1.7))==nil,"a classification that does not follow the times is never turned into a call")
    check(close_finish.of(race(1.7,.02,{[3]=row("c",3,"dnf",200+1.7+.02)}))==nil,"a driver who did not finish is no contest")
    check(close_finish.of(race(.02,1.7,{[2]=row("b",2,"dsq",200.02)}))==nil,"a disqualified driver is no contest")
    local gap={standings={row("a",1,"finished",200),{driver_id="b",position=3,status="finished",total_time=200.01}}}
    check(close_finish.of(gap)==nil,"drivers who are not neighbours in the classification are no contest")
    local no_time=race(.02,1.7);no_time.standings[2].total_time=nil
    check(close_finish.of(no_time)==nil and close_finish.of(nil)==nil and close_finish.of({})==nil and close_finish.of({standings={}})==nil,"missing times or results: no call, no error")
    check(close_finish.margin(.031)=="0.031" and close_finish.margin(0)==nil and close_finish.margin(nil)==nil and close_finish.margin(61.5)=="1:01.500","the margin is written in thousandths, a dead heat has none")
    -- The view-models and the podium data carry the same call.
    local fast=field(ids);fast.standings[1].total_time=200;fast.standings[2].total_time=200.031;fast.standings[3].total_time=203
    check(stage_data.race(fast,ids[1]).call and stage_data.race(fast,ids[1]).call.kind=="photo","the podium data carries the call for the 3D scene")
    check(stage_data.race(field(ids),ids[1]).call==nil,"an ordinary race has no call in the podium data")
    local feud=field(ids);feud.rival={driver_id=ids[2],peak=70,incidents=3}
    local fd=stage_data.race(feud,ids[1])
    check(fd.rival and fd.rival.player==ids[1] and fd.rival.driver_id==ids[2] and fd.rival.peak==70,"the podium data carries the quarrel of the race for the gestures")
    check(stage_data.race(field(ids),ids[1]).rival==nil and stage_data.race(feud,"nobody").rival==nil,"no quarrel without one, and none without a player in the result")
    local silent=field(ids);silent.rival={peak=70}
    check(stage_data.race(silent,ids[1]).rival==nil,"a quarrel without a rival is not carried")
    local function quick_with(g12)
        local c={};for k,v in pairs(quick_source) do c[k]=v end
        c.standings={};for i,r in ipairs(quick_source.standings) do local x={};for k,v in pairs(r) do x[k]=v end;c.standings[i]=x end
        table.sort(c.standings,function(a,b) return a.position<b.position end)
        for i,x in ipairs(c.standings) do x.total_time=200+(i==1 and 0 or g12+(i-2)*1.7) end
        return c
    end
    local q=model.quick(quick_with(.031),{catalog=catalog,difficulty=difficulty,profile=p})
    check(q.call and q.call.title=="PHOTO FINISH" and q.call.detail=="WIN BY 0.031 S","the Quick Race finish says it")
    check(model.quick(quick_with(1.7),{catalog=catalog,difficulty=difficulty,profile=p}).call==nil,"and says nothing after an ordinary finish")
    local ch=model.build(quick_with(.031),run,catalog.track(r1.track_id),next_track)
    check(ch.call and ch.call.kind=="photo","the championship finish says it too")
    -- A repeat of the finish: the screen's own carry (same-screen rebuilds) or the last finish entered (a detour through another screen) says so; a new race never does.
    check(model.replay("a","b","c")==false and model.replay(nil,nil,"c")==false and model.replay(nil,"b","c")==false,"a first visit is no replay")
    check(model.replay("c",nil,"c") and model.replay(nil,"c","c"),"the carry or the last finish entered makes the same race a replay")
    check(model.replay(nil,"b","d")==false,"another race is not a replay of the last one")
    check(model.replay(nil,nil,nil)==true and model.replay(nil,"x",nil)==true,"unchanged: a result without an id keeps the carry rule (nil carried equals nil)")
    -- The stage flash: one soft pulse when the better of the two appears, never for an ordinary race, never when calm or skipped.
    local F=podium.FLASH
    check(podium.RACE_ENTER[3]<podium.RACE_ENTER[2] and podium.RACE_ENTER[2]<podium.RACE_ENTER[1],"the race podium reveals third, second, winner")
    local win_call={kind="photo",place=1}
    check(podium.flash(nil,2.5,false)==0 and podium.flash(win_call,2.5,true)==0,"no call and calm mode: no flash")
    check(podium.flash(win_call,podium.RACE_ENTER[1]-.01,false)==0 and podium.flash(win_call,podium.RACE_ENTER[1]+F.length,false)==0 and podium.flash(win_call,99,false)==0,"no flash before the winner appears, after it has faded, or when the show is skipped")
    local peak,last,rising,falling=0,0,true,0
    for i=1,200 do
        local v=podium.flash(win_call,podium.RACE_ENTER[1]+i*.01,false)
        peak=math.max(peak,v)
        if v>last+1e-9 then rising=rising and falling==0 else falling=falling+1 end
        last=v
    end
    check(peak>.4 and peak<=F.gain+1e-9,"the flash is bounded by its gain: "..peak)
    check(rising and falling>100,"one pulse: it rises once and then only decays")
    local second_call={kind="close",place=2}
    check(podium.flash(second_call,podium.RACE_ENTER[2]+.1,false)>0 and podium.flash(second_call,podium.RACE_ENTER[2]+F.length+.1,false)==0 and podium.flash(second_call,podium.RACE_ENTER[2]-.1,false)==0,"a call for second place flashes when the second place appears")
    check(podium.flash({kind="photo",place=7},3,false)==0,"a call for a place that is not on the podium does not flash")
    local theme={accent={.2,.8,1},secondary={1,.3,.5}}
    check(#podium.pools(theme,"race",2.4,nil,false)==4 and #podium.pools(theme,"race",2.4,win_call,false)==5 and #podium.pools(theme,"race",2.4,win_call,true)==4,"the flash is one extra pool, and there is none when calm (the renderer holds six)")
    check(#podium.pools(theme,"final",2.4,win_call,false)==6,"the finale never flashes (its searchlights are the six pools)")
    local fx=podium.pools(theme,"race",podium.RACE_ENTER[1]+.1,win_call,false)[5]
    check(fx and fx.intensity>0 and fx.intensity<=F.gain+1e-9 and #fx.position==3 and #fx.color==3,"the flash pool is a well-formed light pool")
end
print("CHAMPIONSHIP FINISH PASS: "..count.." podium, stage-data and finish-model assertions")
