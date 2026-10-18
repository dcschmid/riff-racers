-- Competitive calibration regressions (docs/competitive-calibration.md): drift opportunities from geometry, drift execution by skill and driver,
-- the racing temperaments (composure, patience, grit, closer, stubborn, boost sense), launch faults and the absence of human-specific code.
-- Pace and race-shape numbers are measured by tools/validation/ai_matrix.py; this file pins the mechanisms.
local difficulty=require "game.core.race.difficulty"
local participants=require "game.core.race.participants"
local quality=require "game.core.ai.quality"
local traffic=require "game.core.ai.traffic"
local mistakes=require "game.core.ai.mistakes"
local random=require "game.core.ai.random"
local driver=require "game.core.ai.driver"
local special=require "game.core.ai.special"
local path=require "game.core.ai.path"
local controller=require "game.core.kart.controller"
local query=require "game.core.track.query"
local routes=require "game.core.track.routes"
local fixtures=require "tests.fixtures"
local world=require "game.worlds.metal.world"
local circuit=require "game.worlds.metal.track"
local C=require "game.content.foundation.ai"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local entries=participants.entries(12,nil,731)

-- A drift is possible in any sustained bend; the authored flag only adds. Short kinks and straights never qualify.
do
    local track=fixtures.loop();query.prepare(track);path.prepare(track)
    local bend,straight=0,0
    for i,d in ipairs(track.ai_path) do
        check(track.points[i].drift==nil,"the fixture carries no authored drift hint")
        if math.abs(d.curvature)>=C.drift_curve_min then check(d.drift==true and d.run~=nil,"a sustained bend in the drift band is a drift opportunity");bend=bend+1
        elseif math.abs(d.curvature)<.002 then check(not d.drift and d.run==nil,"a straight is never a drift opportunity");straight=straight+1 end
    end
    check(bend>20 and straight>20,"the fixture has bends and straights")
    local runs={};for _,d in ipairs(track.ai_path) do if d.run then runs[d.run]=true end end
    local count=0;for _ in pairs(runs) do count=count+1 end
    check(count==2,"each bend of the loop is one decision (two semicircles)")
    -- a kink shorter than the minimum run is not a bend worth a drift
    local kink=fixtures.loop{radius=3,step=2};query.prepare(kink);path.prepare(kink)
    local any=false;for _,d in ipairs(kink.ai_path) do if d.run and math.abs(d.curvature)>C.drift_curve_max then any=true end end
    check(not any,"a corner tighter than the drift band is not a drift opportunity")
    -- Two of the five tracks have no authored hint at all; every track now offers drift opportunities.
    for _,id in ipairs({"iron_chorus","razorline_riot","machine_reign","cathedral_of_ash","frostfire_run"}) do
        local catalog=require "game.content.catalog"
        local item=catalog.track(id);local t=require(item.runtime_module);query.prepare(t);path.prepare(t)
        local n=0;for _,d in ipairs(t.ai_path) do if d.drift then n=n+1 end end
        check(n>=#t.ai_path*.25,id.." offers drift opportunities on at least a quarter of its road")
    end
end

-- Drift execution grows with the difficulty and keeps the driver's own style.
do
    local last
    for _,d in ipairs(difficulty.data) do
        local c=quality.config(world.ai,d,entries,731)
        local by={};for _,p in ipairs(c.personalities) do by[p.identity]=p end
        check(by.nia_solara.drift_exec>by.rhythm_kaur.drift_exec,"Nia drifts better than Rhythm on every difficulty")
        local mean=0;for _,p in ipairs(c.personalities) do mean=mean+p.drift_exec/12 end
        check(not last or mean>last,"drift execution rises with the difficulty");last=mean
        check(by.mika_blaze.drift_delay>=0 and by.mika_blaze.drift_delay<=C.drift_delay_max,"a late commitment is bounded")
    end
end

-- Racing temperament: each trait moves its own decision, in the direction its name says, and a missing trait is neutral.
do
    local function p_with(patch)
        local p={aggression=.6,overtaking=.7,defending=.7,decision_interval=.1,following_distance=3.1,reaction=.1,risk=.6,composure=.5,patience=.3,grit=.3,closer=0,stubborn=.3}
        for k,v in pairs(patch or {}) do p[k]=v end
        return p
    end
    local track=fixtures.loop();query.prepare(track);path.prepare(track)
    track.points[1].x,track.points[1].z,track.points[1].dx,track.points[1].dz,track.points[1].yaw=0,0,0,50,0
    track.ai_path[1].width=14
    local function attacks(patch,setup)
        local total=0
        for id=1,160 do
            local ai=driver.new(id);ai.random=random.seed(731,id)
            if setup then setup(ai) end
            local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=22;k.vz=22
            local front=controller.new{x=0,z=9,y=.28,yaw=0};front.speed=21;front.vz=21        -- barely slower: a marginal chance
            local p=p_with(patch)
            for tick=1,40 do
                traffic.scan(ai,k,{k,front},track,1,0);traffic.think(ai,k,track,1,p,tick*.1,0,0)
                if ai.state=="OVERTAKE" then total=total+1;break end
            end
        end
        return total
    end
    check(attacks{patience=.9}<attacks{patience=.1},"a patient driver attacks a marginal chance less often than an impatient one")
    check(attacks({grit=1},function(ai) ai.lost_ground=1 end)>attacks({grit=1},function(ai) ai.lost_ground=0 end),"a gritty driver attacks more after losing ground")
    check(attacks({grit=0},function(ai) ai.lost_ground=1 end)==attacks({grit=0},function(ai) ai.lost_ground=0 end),"a driver without grit does not react to lost ground")
    check(attacks({closer=1},function(ai) ai.stage=0 end)<attacks({closer=1},function(ai) ai.stage=1 end),"a closer holds back early and attacks late")
    check(attacks({closer=0},function(ai) ai.stage=0 end)==attacks({closer=0},function(ai) ai.stage=1 end),"without the trait the stage of the race changes nothing")
    check(attacks({closer=-1},function(ai) ai.stage=0 end)>attacks({closer=-1},function(ai) ai.stage=1 end),"an opener attacks hardest in the early race")
    local function defends(patch)
        local total=0
        for id=1,200 do
            local ai=driver.new(id);ai.random=random.seed(731,id)
            local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=22;k.vz=22
            local rear=controller.new{x=0,z=-8,y=.28,yaw=0};rear.speed=26;rear.vz=26
            local p=p_with(patch)
            for tick=1,40 do
                traffic.scan(ai,k,{k,rear},track,1,0);traffic.think(ai,k,track,1,p,tick*.1,0,.02)
                if ai.state=="DEFEND" then total=total+1;break end
            end
        end
        return total
    end
    check(defends{stubborn=1}>defends{stubborn=0},"a stubborn driver protects its position more often")
    -- composure: pressure and contact raise a nervous driver's error odds and leave a composed one alone
    local function slips(composure)
        local n=0
        for id=1,400 do
            local ai=driver.new(id);ai.random=random.seed(731,id);ai.pressure=1;ai.near_count=5;ai.contact_time=-1
            mistakes.think(ai,controller.new{x=0,z=0,y=.28,yaw=0},{mistake_rate=2.5,composure=composure,consistency=.8,severe=0},0.5,1,.04)
            if ai.mistake then n=n+1 end
        end
        return n
    end
    check(slips(0)>slips(1)*1.5,"pressure and contact disturb a nervous driver far more than a composed one")
    -- a clean driver (composed and consistent) leaves more room than a rough one
    local function room(patch)
        local ai=driver.new(1);ai.random=random.seed(731,1)
        local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=22;k.vz=22
        traffic.scan(ai,k,{k},track,1,0);traffic.think(ai,k,track,1,p_with(patch),1,0,0)
        return ai.clearance
    end
    check(room{composure=1,consistency=1}>room{composure=.2,consistency=.4}+.3,"a clean driver leaves more room beside other karts than a rough one")
    check(room{composure=1,consistency=1}<=C.comfortable_clearance+C.clean_margin*.25+1e-9,"the extra room stays bounded")
    -- boost sense: the quality config adds the trait to the difficulty's boost timing and never leaves [0,1]
    for _,d in ipairs(difficulty.data) do
        local c=quality.config(world.ai,d,entries,731);local by={};for _,p in ipairs(c.personalities) do by[p.identity]=p end
        check(by.zoe_volt.boost_skill>=by.tex_rivers.boost_skill and by.zoe_volt.boost_skill<=1 and by.tex_rivers.boost_skill>=0,"boost sense orders boost skill inside [0,1]")
    end
end

-- A launch over a gap can be misjudged with the odds the driver's own jump skill implies; a clean one commits.
do
    local track=circuit
    query.prepare(track);routes.prepare(track);special.prepare(track)
    local cut;for _,r in ipairs(track.shortcuts) do if r.id=="backstage_cut" then cut=r end end
    local saved_speed,saved_risk=cut.ai_info.jump_speed,cut.ai_info.risk
    cut.ai_info.jump_speed=10;cut.ai_info.risk=.85
    local function committed(skill)
        local c=quality.config(world.ai,difficulty.get("legendary_set"),entries,731,track).personalities[1]
        c.jump_skill=skill;c.shortcut_skill=1
        local node=cut.node-4;local n=0
        for trial=0,299 do
            local ai=driver.new(1);ai.seed=731+trial*7919
            local k=controller.new{x=track.points[node].x,z=track.points[node].z,y=track.points[node].y+.28,yaw=track.points[node].yaw};k.speed=22
            ai.plan[cut.id..":0"]=true
            special.think(ai,k,track,node,c,0,{next_gate=cut.entry_gate,position=6},1)
            if ai.route then n=n+1 end
        end
        return n/300
    end
    local clean,shaky=committed(.98),committed(.3)
    cut.ai_info.jump_speed,cut.ai_info.risk=saved_speed,saved_risk
    check(clean>.9,"a driver that clears the gap almost always commits to it")
    check(shaky<clean-.2,"a driver that often misjudges the launch backs out far more often")
end

-- Nothing in the AI knows who is human, and nothing reads a rubber band: the only inputs are positions, speeds, the road and the driver's traits.
for _,name in ipairs({"driver","quality","speed","special","traffic","mistakes","navigation","path","recovery","random","route_cost"}) do
    local file=assert(io.open("game/core/ai/"..name..".lua","r"));local text=file:read("a");file:close()
    check(not text:find("participants",1,true) and not text:find("%.type%s*==%s*[\"']human") and not text:find("player_slot",1,true),"AI module "..name.." does not special-case the human player")
end
print('AI CALIBRATION PASS: '..checks..' drift opportunity, execution, temperament, launch-fault and no-special-casing assertions')
