-- Championship hub contract. Pure Lua: one primary action per state, locked driver/difficulty while a series runs, the five-race route
-- with real results, focus rows that reach every control, and the driver facts for all twelve drivers (own rig or concept art).
local hub=require "game.ui.championship.hub_model"
local info=require "game.ui.championship.driver_info"
local profile=require "game.core.progression.profile"
local manager=require "game.core.championship.manager"
local rules=require "game.core.championship.rules"
local difficulty=require "game.core.race.difficulty"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local p=profile.sanitize({});local state={}
local m=hub.build(state,p)
check(m.world.world_id=="metal" and m.total==5 and #m.route==5,"the hub shows the five-race metal championship")
local expected={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
for i,id in ipairs(expected) do check(m.route[i].track_id==id,"the route keeps the configured order at "..i) end
check(m.route[1].state=="next" and m.route[2].state=="later","a fresh series starts at race one")
check(m.primary.command=="champ_start" and m.primary.label=="START CHAMPIONSHIP" and not m.locked,"no series: one primary Start")
check(m.driver_id=="mika_blaze" and m.difficulty==p.difficulty,"driver and difficulty are ready without a selection step")
check(#m.drivers==12,"all twelve drivers are listed")
-- Facts for every driver: exactly one of own 3D rig or concept art.
for _,d in ipairs(m.drivers) do
    check(d.name and d.title~="" and d.genre~="" and d.kart~="","driver facts are complete for "..d.id)
    check(d.has_model~=d.has_concept,d.id.." is shown by exactly one of own 3D rig or concept art")
    check(type(d.accent)=="table" and #d.accent==3,d.id.." has a show colour")
end
-- Own karts only for the drivers that have them (all twelve have one since the last pair, Imani Reed, was integrated).
for _,d in ipairs(m.drivers) do check(info.info(d.id).own_kart,d.id.." claims its registered kart") end
-- Navigation rows.
local rows=hub.rows(m)
check(#rows==3 and rows[1].kind=="driver" and rows[2].kind=="difficulty" and rows[3].kind=="primary" or #rows==4,"a fresh hub: driver, difficulty, primary, secondary")
local row,col=1,1
for _=1,#rows do row,col=hub.move(m,row,col,"down") end
check(row==#rows,"down reaches the last row and stops")
for _=1,#rows do row,col=hub.move(m,row,col,"up") end
check(row==1,"up returns to the first row")
-- Difficulty cycling is a single left/right control that wraps through the five tiers.
local tier=m.difficulty;local seen={}
local mm={locked=false,tier_index=m.tier_index}
for _=1,5 do tier=hub.cycle_tier(mm,"right");mm.tier_index=difficulty.index(tier);seen[tier]=true end
check(tier==m.difficulty and #difficulty.data==5,"five right presses return to the start")
-- A running series locks driver and difficulty and offers Continue.
local run=assert(manager.start(p,"metal","daniel_stormforge","legendary_set"))
m=hub.build({champ_driver="tex_rivers",champ_difficulty="warm_up"},p)
check(m.locked and m.driver_id=="daniel_stormforge" and m.difficulty=="legendary_set","a running series keeps its own driver and difficulty, whatever was browsed")
check(m.primary.command=="champ_resume:metal" and m.primary.sub:find("RACE 1 OF 5",1,true),"Continue names the next race")
check(hub.cycle_tier(m,"right")=="legendary_set","a locked difficulty does not change")
rows=hub.rows(m);check(rows[1].kind=="primary","the locked hub starts on Continue")
local labels={};for _,s in ipairs(m.secondary) do labels[#labels+1]=s.command end
check(table.concat(labels,"|"):find("champ_table",1,true) and table.concat(labels,"|"):find("champ_start",1,true),"standings and a confirmed new series are secondary")
-- Real results appear on the route.
local function field(order)
    local out={};for i,id in ipairs(order) do out[i]={driver_id=id,position=i,status="finished",total_time=200+i,championship_points=rules.score(i,"finished")} end
    return out
end
local ids=rules.grid();local order={};for i=2,#ids do order[#order+1]=ids[i] end;order[#order+1]=ids[1]
local r={standings=field(order),difficulty=run.difficulty,world_id=run.world_id,track_id=manager.next(run),lap_count=difficulty.get(run.difficulty).lap_count,mode="solo",finalized=true,
    race_id=manager.race_id(run),championship={instance_id=run.instance_id,race_index=1},driver_id="daniel_stormforge"}
assert(manager.accept(p,r))
m=hub.build({},p)
check(m.route[1].state=="done" and m.route[2].state=="next" and m.route[1].points~=nil,"a finished race shows its real result on the route")
check(m.series.races==1 and m.series.position>=1,"the series standing comes from the table")
check(m.primary.sub:find("RACE 2 OF 5",1,true),"Continue advances to race two")
-- ===== UI sprint 2, package 08: the championship overview (route journey, series standing, notices, the next action) =====
local seeds=require "game.app.campaign_probe"
local points_table=require("game.content.foundation.results").championship_points
local function seeded(spec) local q=profile.sanitize({});seeds.seed_series(q,spec);return q end
-- a stable text image of a whole table: the model must not touch the profile it reads (no silent save migration)
local function snapshot(v,out)
    out=out or {}
    if type(v)=="table" then
        local keys={};for k in pairs(v) do keys[#keys+1]=k end
        table.sort(keys,function(a,b) return tostring(a)<tostring(b) end)
        out[#out+1]="{";for _,k in ipairs(keys) do out[#out+1]=tostring(k).."=";snapshot(v[k],out);out[#out+1]="," end;out[#out+1]="}"
    else out[#out+1]=tostring(v) end
    return out
end
local function image(v) return table.concat(snapshot(v)) end
-- The seeded player finishes 2nd, 4th, 1st, 6th, 3rd: the points come from the championship points table, not from the model under test.
local PLACES={2,4,1,6,3}
local function expected_points(races,dnf_race)
    local sum=0;for i=1,races do if i~=dnf_race then sum=sum+points_table[PLACES[i]] end end
    return sum
end
local ordinal=require("game.ui.track_select.model").ordinal
-- 1. The route: five cards in the configured order for every number of finished races; done / next / later, each done card with the player's own result.
for races=0,5 do
    local q=seeded(races==0 and "valid" or races==5 and "done" or "partial:"..races)
    local before=image(q)
    local m=hub.build({},q)
    check(image(q)==before,"building the hub model for "..races.." finished races changes nothing in the profile")
    check(#m.route==5,"five route cards after "..races.." races")
    for i,card in ipairs(m.route) do
        check(card.track_id==expected[i],"race "..i.." keeps its place in the route after "..races.." races")
        local want=i<=races and "done" or (i==races+1 and races<5) and "next" or "later"
        check(card.state==want,"race "..i.." is "..want.." after "..races.." races")
        if want=="done" then
            check(card.label==ordinal(PLACES[i]).."  /  +"..points_table[PLACES[i]].." PTS" and card.chip=="DONE","done card "..i.." names the player's place and points: "..card.label)
        else
            check(card.chip==nil and card.label==(want=="next" and "NEXT RACE" or "LATER"),"card "..i.." has the state word "..card.label)
        end
    end
    if races>=1 then
        check(m.series.points==expected_points(races) and m.series.races==races,"the series holds the player's own points ("..expected_points(races)..") after "..races.." races")
        check(m.standing.points==expected_points(races).." PTS","the card shows "..expected_points(races).." PTS")
        local table_=rules.table(q.championships.active.metal)
        local mine;for _,row in ipairs(table_) do if row.driver_id==q.championships.active.metal.driver_id then mine=row end end
        check(m.standing.place==ordinal(mine.position) and m.series.position==mine.position and m.series.count==12,"the card shows the place the rules table gives: "..m.standing.place)
        check(m.standing.kicker:find(races==5 and "FINAL STANDING" or races.." OF 5 RACES DONE",1,true),"the card says how far the series is: "..m.standing.kicker)
        check(m.series.leader==table_[1].driver_id and m.series.leader_points==table_[1].points and m.series.gap==table_[1].points-mine.points,"leader and gap come from the rules table")
    end
end
-- 2. A DNF and a disqualification show as such, with no points; the series total skips them.
local q=seeded("partial:3:dnf");local m=hub.build({},q)
check(m.route[2].label=="DNF  /  +0 PTS" and m.route[2].chip=="DONE" and m.route[2].position==nil,"a DNF card says DNF and +0 PTS")
check(m.series.points==expected_points(3,2),"a DNF race adds no points to the series")
for _,row in ipairs(q.championships.active.metal.results[1].rows) do if row.driver_id==q.championships.active.metal.driver_id then row.status="dsq";row.points=0 end end
check(hub.build({},q).route[1].label=="DSQ  /  +0 PTS","a disqualification card says DSQ and +0 PTS")
-- 3. What the player is offered, per state.
local function labels(list) local out={};for _,s in ipairs(list) do out[#out+1]=s.label end;return table.concat(out,"|") end
m=hub.build({},seeded("partial:2"))
check(m.primary.label=="CONTINUE CHAMPIONSHIP" and m.primary.command=="champ_resume:metal" and m.primary.sub=="RACE 3 OF 5 / CATHEDRAL CIRCUIT","a running series: Continue names race 3 and its track")
check(labels(m.secondary)=="STANDINGS|NEW CHAMPIONSHIP|BACK" and m.locked and not m.notice,"a running series: standings, a confirmed new series and Back; driver and difficulty locked")
m=hub.build({},seeded("valid"))
check(m.primary.label=="CONTINUE CHAMPIONSHIP" and m.series.races==0,"a series with no finished race continues")
-- a fresh world and a series before its first race show no standing card (there is no place to report yet)
check(hub.build({},profile.sanitize({})).standing==nil and m.standing.place=="-" and m.standing.line=="THE FIRST RACE STARTS THE POINT COUNT","before the first race there is no place to show")
q=seeded("done");m=hub.build({},q)
check(m.completed and not m.locked and m.primary.label=="WATCH THE FINALE" and m.primary.command=="champ_ceremony","a finished series whose finale was never watched offers the finale first")
check(labels(m.secondary)=="FINAL STANDINGS|NEW CHAMPIONSHIP|BACK","...and the new series is the second thing, not the first Enter")
check(m.primary.sub==m.standing.line and m.standing.kicker:find("FINAL STANDING",1,true),"the finale line says how the series ended")
q.championships.active.metal.ceremony_seen=true;m=hub.build({},q)
check(m.primary.label=="START NEW CHAMPIONSHIP" and m.primary.command=="champ_start" and labels(m.secondary)=="WATCH THE FINALE|FINAL STANDINGS|BACK","once the finale was watched a new series comes first")
-- 4. Notices: a saved series the flow would refuse, and a damaged save, are named up front; the saved data stays untouched.
local manager_=require "game.core.championship.manager"
for kind,line in pairs({roster="A DRIVER OF THIS SERIES IS NO LONGER IN THE GAME.",tracks="THE WORLD'S TRACK LIST CHANGED SINCE IT WAS SAVED."}) do
    q=seeded(kind);local before=image(q);m=hub.build({},q)
    check(m.blocked==kind and m.notice and m.notice.kind==kind and m.notice.line==line,kind..": the hub says why the series cannot be continued")
    check(m.primary.command=="champ_start" and m.primary.label=="START NEW CHAMPIONSHIP" and not m.locked,kind..": the offered action is a new series (it asks before it replaces), driver and difficulty are free")
    check(labels(m.secondary)=="STANDINGS|BACK","only the standings and Back stay: "..labels(m.secondary))
    check(m.route[1].state=="later" and m.route[1].label=="ON HOLD","a series that cannot be continued puts its remaining races on hold")
    check(image(q)==before,kind..": showing the notice does not touch the saved series")
    -- the same refusal the flow makes: the hub's verdict is the main menu's, which tests/ui_main_menu.lua pins against continue()
    local ok,why=require("game.ui.main_menu.model").resumable(q.championships.active.metal,require("game.core.championship.worlds").get("metal"),require("game.core.racers.definitions").available)
    check(ok==false and why==kind,kind..": the hub and the main menu refuse for the same reason")
end
-- a series with results whose driver left the roster: that driver is still in its saved classifications (the loader keeps it valid), the roster just cannot field him
q=seeded("partial:2");local run=q.championships.active.metal
local menu=require "game.ui.main_menu.model";local resumable=menu.resumable
menu.resumable=function() return false,"roster" end       -- the verdict a missing driver gives (pinned against the flow in tests/ui_main_menu.lua)
m=hub.build({},q);menu.resumable=resumable
check(m.blocked=="roster" and m.notice.line2=="YOUR SERIES: 3RD / 33 PTS AFTER 2 OF 5 RACES","a blocked series with results keeps its standing in the notice: "..tostring(m.notice.line2))
check(m.route[1].state=="done" and m.route[2].state=="done" and m.route[3].label=="ON HOLD" and m.standing~=nil,"its driven races stay shown as done, the rest on hold")
-- the same case without the stub: the engine fixtures roster:2 / tracks:2 (a series WITH results that cannot be continued) pass the real loader as an
-- active series (not as recovery data) and are refused by the real check, so the probe can put them on screen
local championship_save=require "game.core.championship.save"
for kind in pairs({roster=true,tracks=true}) do
    q=seeded(kind..":2")
    local loaded=championship_save.sanitize({championships=q.championships,career=q.career})
    check(loaded.active.metal and next(loaded.recovery)==nil and #loaded.active.metal.results==2,kind..":2 passes the loader as an active series with two results")
    m=hub.build({},q)
    check(m.blocked==kind and m.series.races==2 and m.notice.line2=="YOUR SERIES: 3RD / 33 PTS AFTER 2 OF 5 RACES",kind..":2 is refused by the real check and keeps its standing: "..tostring(m.notice.line2))
    check(m.route[1].state=="done" and m.route[2].state=="done" and m.route[3].state=="later" and m.route[3].label=="ON HOLD" and labels(m.secondary)=="STANDINGS|BACK",kind..":2 shows its driven races as done, the rest on hold, and keeps the standings")
end
check(hub.build({},seeded("tracks:2")).route[1].track_id~=expected[1],"a series saved with another track order shows its own order on the route")
-- a driver the game no longer knows is named by his saved id as words; a known driver keeps his display name
local driver_name=require("game.ui.championship.common").driver
check(driver_name("ella_rune")=="Ella Rune" and driver_name("probe_removed_driver")=="Probe Removed Driver" and driver_name("driver_01")=="Driver 01","a departed driver reads as words: "..driver_name("ella_rune"))
check(driver_name("tex_rivers")==require("game.core.racers.definitions").driver("tex_rivers").display_name and driver_name("tex_rivers")=="Tex Rivers","a known driver keeps his display name")
q=seeded("damaged");local before=image(q);m=hub.build({},q)
check(m.recovery and not m.series and m.notice.kind=="damaged" and m.notice.title=="THE SAVED SERIES CAN'T BE READ","a damaged save is named: "..m.notice.title)
check(m.primary.command=="champ_start" and m.primary.label=="START CHAMPIONSHIP" and m.primary.sub=="ASKS BEFORE IT REPLACES THE DAMAGED SERIES","...and starting asks before it replaces it")
check(image(q)==before and q.championships.recovery.metal~=nil and q.championships.active.metal==nil,"showing it keeps the damaged data as recovery and invents no series")
check(hub.build({},profile.sanitize({})).notice==nil and not hub.build({},profile.sanitize({})).recovery,"a clean profile shows no notice")
-- recovery data of a world with a running series is not shown over it
q=seeded("partial:2");q.championships.recovery.metal={broken=true};m=hub.build({},q)
check(not m.recovery and not m.notice and m.primary.label=="CONTINUE CHAMPIONSHIP","a running series is not hidden behind old recovery data")
-- The secondary buttons never squeeze together in any state: a gap of at least 8 units between them, all inside the 560 unit column.
for _,spec in ipairs({"valid","partial:2","done","damaged","roster","tracks"}) do
    local q2=seeded(spec);local mm=hub.build({},q2)
    for _,seen in ipairs({false,true}) do
        if q2.championships.active.metal then q2.championships.active.metal.ceremony_seen=seen;mm=hub.build({},q2) end
        local widths,gap=hub.secondary_layout(mm.secondary,560);local total=0;for _,w in ipairs(widths) do total=total+w end
        check(#mm.secondary<2 or gap>=8,spec.." (finale seen "..tostring(seen).."): the secondary buttons keep a gap of "..string.format("%.1f",gap))
        check(total+gap*math.max(0,#widths-1)<=560.001,spec..": the secondary row fits the column")
    end
end
-- 5. The standing text itself (pure): leading, level, behind, champion.
local base={total=5,run={completed=false},series={races=2,position=1,points=45,ordinal="1ST",gap=0,count=12,leader_name="A",leader_points=45,second_name="B",ahead=5}}
check(hub.standing(base).line=="YOU LEAD  /  5 AHEAD OF B","the leader sees the lead over the second place")
base.series.ahead=0;check(hub.standing(base).line=="YOU LEAD  /  LEVEL WITH B ON POINTS","level on points but ahead on countback")
base.series.position,base.series.ordinal,base.series.gap,base.series.ahead=2,"2ND",0,nil
check(hub.standing(base).line=="LEVEL WITH LEADER A ON POINTS","second on countback while level on points")
base.series.gap=7;check(hub.standing(base).line=="LEADER  A  /  45 PTS  /  7 BEHIND","behind: leader, his points and the gap")
base.run.completed=true;check(hub.standing(base).line=="CHAMPION  A  /  45 PTS" and hub.standing(base).kicker=="FINAL STANDING  /  5 RACES","finished: the champion")
print("CHAMPIONSHIP HUB PASS: "..count.." hub, route, focus, standing, notice and driver-fact assertions")
