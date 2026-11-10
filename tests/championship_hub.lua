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
local run=assert(manager.start(p,"metal","kira_pulse","legendary_set"))
m=hub.build({champ_driver="tex_rivers",champ_difficulty="warm_up"},p)
check(m.locked and m.driver_id=="kira_pulse" and m.difficulty=="legendary_set","a running series keeps its own driver and difficulty, whatever was browsed")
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
    race_id=manager.race_id(run),championship={instance_id=run.instance_id,race_index=1},driver_id="kira_pulse"}
assert(manager.accept(p,r))
m=hub.build({},p)
check(m.route[1].state=="done" and m.route[2].state=="next" and m.route[1].points~=nil,"a finished race shows its real result on the route")
check(m.series.races==1 and m.series.position>=1,"the series standing comes from the table")
check(m.primary.sub:find("RACE 2 OF 5",1,true),"Continue advances to race two")
print("CHAMPIONSHIP HUB PASS: "..count.." hub, route, focus and driver-fact assertions")
