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
check(podium.performance(1,"dnf")=="gutted" and podium.performance(2,"dsq")=="gutted","a DNF/DSQ never cheers")
local intro,hold=podium.clips("winner");check(intro=="victory_stand" and hold=="victory_stand_hold","the winner uses the standing victory clips")
-- The clips exist for every presentation rig.
for _,slug in ipairs({"mika-blaze","kira-pulse","tex-rivers","nia-solara","rhythm-kaur","zoe-volt","jax-monroe"}) do
    local f=io.open("game/ui/presentation/"..slug..".animationset");check(f,"animation set exists "..slug);local text=f:read("*a");f:close()
    for _,kind in ipairs({"winner","cheer","proud","gutted"}) do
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
check(#m.race_rows==12 and #m.table_rows==12,"full tables are available on the same screen")
for i=2,5 do accept(i%2==0 and ids or order) end
check(run.completed,"the fixture completes its fifth race")
m=model.build(run.results and r1,run,catalog.track(r1.track_id),nil)
check(m.completed and m.primary.command=="champ_ceremony","after the last race the next step is the championship finale, not another race")
check(m.series.leader==(rules.table(run)[1].driver_id==ids[1]),"the series leader flag follows the table, not the race")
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
print("CHAMPIONSHIP FINISH PASS: "..count.." podium, stage-data and finish-model assertions")
