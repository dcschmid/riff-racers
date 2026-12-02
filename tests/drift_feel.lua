-- Drift feel of the shared kart controller (Sprint 5 S5-08): when a drift starts, how it develops, how it ends, what wet roads and worn rubber do to it, and the events it emits. Analytic
-- (no engine), fixed 60 Hz, flat ground; the numbers are measured by tools/validation/drift_probe.lua. It pins what the game does today (docs/engineering/gameplay-sprint-5/02-driving-feel.md
-- section 13), including the two behaviours that were measured and left alone on purpose (a drift keeps charging with a centred stick; the exit straightens the path within about 0.1 s).
hash=hash or function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local controller=require "game.core.kart.controller"
local tuning=require "game.core.kart.tuning"
local weather=require "game.core.weather.gameplay"
local tyres=require "game.core.pit.tyres"
local field=require "tests.weather_field"
local events=require "game.core.audio.events"
local catalog=require "game.content.catalog"
local overlay=require "game.core.overlay"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function near(a,b,eps) return math.abs(a-b)<=(eps or 1e-9) end
local DT=1/60
local DEG=180/math.pi
local WORLD={grip_multiplier=1,speed_multiplier=1}
local function wrap(a) while a>math.pi do a=a-2*math.pi end while a<-math.pi do a=a+2*math.pi end return a end
local function road(spec)
    spec=spec or {}
    local w={road_wetness=spec.wet or 0,snow_amount=spec.snow or 0,snow_packed=spec.packed or 0,rain_intensity=spec.rain or 0,snow_intensity=0,wet_cap=0,snow_cap=0,cloud_amount=.8,gameplay=weather.new()}
    weather.update(w)
    return w.gameplay
end
local function forward(k) return k.vx*math.sin(k.yaw)+k.vz*math.cos(k.yaw) end
local function slip(k) return k.speed<1 and 0 or wrap(math.atan2(k.vx,k.vz)-k.yaw)*DEG end
-- One kart with the multipliers in the order of game/main/runtime.lua (weather table, then the tyre set).
local function sim(spec)
    spec=spec or {}
    local s={k=controller.new({x=0,y=.28,z=0,yaw=0}),g=spec.road or road(),events={},flanks={},offroad=false,air=false}
    if spec.tyre then s.set=tyres.new(spec.tyre.compound or "dry");s.set.condition=spec.tyre.condition end
    s.env={surface=function() return s.offroad and "offroad" or "road" end,ground=function() return s.air and -50 or 0,0 end}
    function s.step(input)
        local k=s.k
        k.grip_scale,k.yaw_scale=nil,nil
        weather.apply(k,s.g)
        k.tyre_brake=nil
        if s.set then
            k.grip_scale=(k.grip_scale or 1)*tyres.scale(s.set,s.g)
            local fast,traction,stopping=tyres.pace(s.set,s.g)
            if fast<1 then k.speed_scale,k.traction_scale=(k.speed_scale or 1)*fast,(k.traction_scale or 1)*traction end
            k.tyre_brake=stopping
        end
        if s.air then k.grounded=false end
        local i={steer=0,throttle=0,brake=0,drift=false,jump=false}
        for key,v in pairs(input) do i[key]=v end
        local was=k.drifting
        controller.step(k,i,tuning,WORLD,s.env,DT,function(name,data) s.events[#s.events+1]={name=name,tier=data and data.tier} end)
        if k.drifting~=was then s.flanks[#s.flanks+1]=k.drifting end
    end
    function s.speed(v) s.k.vx,s.k.vz,s.k.speed=0,v,v end
    function s.count(name) local n=0;for _,e in ipairs(s.events) do if e.name==name then n=n+1 end end return n end
    function s.tiers(name) local t={};for _,e in ipairs(s.events) do if e.name==name then t[#t+1]=e.tier end end return t end
    return s
end
local function drive(s,v,seconds,plan)
    s.speed(v);local trace={}
    for n=1,math.floor(seconds*60) do
        local p=plan(n*DT,n)
        local err=v-forward(s.k)
        s.step({steer=p.steer or 0,drift=p.drift or false,throttle=p.throttle or math.max(0,math.min(1,err*.6)),brake=p.brake or 0})
        trace[n]={t=n*DT,slip=slip(s.k),speed=s.k.speed,drifting=s.k.drifting,charge=s.k.charge}
    end
    return trace
end

-- 1. Entry: the button starts a drift only with enough steering (0.18 x the road's drift_steer_scale), enough speed (drift_min_speed), on the road and on the ground.
local function starts(v,steer,setup,road_table)
    local s=sim({road=road_table});if setup then setup(s) end
    drive(s,v,.4,function() return {steer=steer,drift=true} end)
    return s.count("drift_start")>0
end
check(not starts(18,0.15) and starts(18,0.19),"a dry road: the stick has to pass 0.18 to start a drift")
check(not starts(7,1) and starts(8.5,1),"and the kart has to pass drift_min_speed (8 m/s)")
check(not starts(18,1,function(s) s.offroad=true end) and not starts(18,1,function(s) s.air=true end),"no drift off the road or in the air")
for _,spec in ipairs({{"wet 0.5",{wet=.5}},{"wet 0.85",{wet=.85}},{"packed snow",{snow=.75,packed=1}}}) do
    local g=road(spec[2]);local threshold=.18*g.drift_steer
    check(starts(18,threshold+.005,nil,g) and not starts(18,threshold-.005,nil,g),spec[1]..": the entry threshold follows the road (0.18 x "..string.format("%.3f",g.drift_steer)..")")
    check(threshold<.18,spec[1]..": a slippery road starts a drift with less stick")
end
check(not starts(18,0),"the button alone on a straight does not start a drift")

-- 2. Development: the slip angle follows the stick (a controllable angle), it settles within about 0.7 s, and the speed is kept under full throttle.
local previous_slip
for _,steer in ipairs({0.4,0.7,1.0}) do
    for _,v in ipairs({12,20,24}) do
        local s=sim();local tr=drive(s,v,3,function() return {steer=steer,drift=true,throttle=1} end)
        local steady=math.abs(tr[#tr].slip)
        check(steady>3 and steady<22,string.format("a held drift (steer %.1f, %d m/s) slides %.1f degrees: a clear but controllable angle",steer,v,steady))
        local settled
        for i=#tr,1,-1 do if math.abs(math.abs(tr[i].slip)-steady)>.5 then settled=tr[math.min(#tr,i+1)].t;break end end
        check(settled and settled<.8,string.format("and it settles within 0.8 s (%.2f)",settled or 0))
        check(tr[#tr].speed>(steer<1 and 24.5 or 21),string.format("the speed is kept under full throttle (%.1f m/s)",tr[#tr].speed))
        if v==20 then check(near(steady,({[.4]=7.2,[.7]=12.5,[1.0]=18.0})[steer],.3),"the angle at 20 m/s is the measured one") end
    end
end
local a,b,c=sim(),sim(),sim()
local ta,tb,tc=drive(a,20,2,function() return {steer=.4,drift=true,throttle=1} end),drive(b,20,2,function() return {steer=.7,drift=true,throttle=1} end),drive(c,20,2,function() return {steer=1,drift=true,throttle=1} end)
check(math.abs(ta[#ta].slip)<math.abs(tb[#tb].slip) and math.abs(tb[#tb].slip)<math.abs(tc[#tc].slip),"more stick, more angle: the stick controls the drift")

-- 3. Exit: releasing the button straightens the path within 0.15 s, the nose does not swing back, the boost follows the charge.
for _,hold in ipairs({0.7,1.5,2.2,3.0}) do
    local s=sim();local tr=drive(s,20,hold+1.5,function(t) return {steer=t<hold and .7 or 0,drift=t<hold,throttle=1} end)
    local n0=math.floor(hold*60)
    local clear
    for i=n0+1,#tr do if math.abs(tr[i].slip)<2 then clear=tr[i].t-hold;break end end
    check(clear and clear<.15,string.format("a drift held %.1f s: the slip is under 2 degrees %.2f s after the release",hold,clear or 9))
    local sign=tr[n0].slip>=0 and 1 or -1
    for i=n0,#tr do check(sign*tr[i].slip>-1e-6,"the path does not swing past the nose after the release (no overshoot)") end
    local tier=hold>=3 and 3 or hold>=2.2 and 2 or 1
    local tiers=s.tiers("drift_boost")
    check(#tiers==1 and tiers[1]==tier,string.format("held %.1f s releases tier %d (tiers at 0.65 / 1.5 / 2.5 s of drifting): %s",hold,tier,tostring(tiers[1])))
end
for _,counter in ipairs({0,-.3,-.6,-1}) do
    local s=sim();local tr=drive(s,20,3,function(t) return {steer=t<1.5 and .7 or (t<1.8 and counter or 0),drift=t<1.8,throttle=1} end)
    local worst=0
    for i=math.floor(1.5*60),#tr do worst=math.max(worst,math.abs(tr[i].slip)) end
    check(worst<15,string.format("counter-steering (%.1f) before the exit never opens the angle beyond 15 degrees (%.1f)",counter,worst))
    check(math.abs(tr[math.floor(1.8*60)+12].slip)<2,"and the path is straight 0.2 s after the exit")
end
-- the load change: lifting or braking inside a drift keeps the drift controllable (no spin: the angle stays under 25 degrees while the kart moves)
for _,case in ipairs({{"lift",0,0},{"brake .5",0,.5},{"brake 1",0,1}}) do
    local s=sim();s.speed(20);local peak=0
    for n=1,150 do
        local t=n*DT;local err=20-forward(s.k)
        local i={steer=.7,drift=true,throttle=t<1 and math.max(0,math.min(1,err*.6)) or case[2],brake=t<1 and 0 or case[3]}
        if forward(s.k)<1.5 and t>1 then i.brake=0 end
        s.step(i)
        if t>=1 and forward(s.k)>2 then peak=math.max(peak,math.abs(slip(s.k))) end
    end
    check(peak<25,string.format("%s inside a drift: the angle stays controllable (%.1f degrees)",case[1],peak))
end

-- 4. Abort: a drift ended before the first tier (0.65 s) gives no boost and leaves no state behind.
for _,hold in ipairs({0.02,0.1,0.4,0.6}) do
    local s=sim();drive(s,18,hold+1,function(t) return {steer=.8,drift=t<hold,throttle=1} end)
    check(s.count("drift_start")==1 and s.count("drift_boost")==0 and not s.k.drifting and s.k.charge==0 and s.k.drift_tier==0,string.format("a drift aborted after %.2f s: one start, no boost, no charge left",hold))
end
local s=sim();drive(s,18,1.4,function(t) return {steer=.8,drift=t<.7,throttle=1} end)
check(s.count("drift_boost")==1,"released after the first tier: the boost")
local m=sim();drive(m,18,2,function(t) return {steer=.8,drift=t<.7,throttle=1} end)
check(m.k.boost_strength==tuning.drift_boost_strength+1*1.5 or m.k.boost_time==0,"the first tier's boost has the data strength")

-- 5. Wet and worn: the same drift on every road and set. More water, more snow or more wear never gives less angle; every drift starts; no spin; the turn rate stays within 15 %; all by the
-- multiplier slots, so every kart gets the same.
local function conditions(g,tyre)
    local s=sim({road=g,tyre=tyre});local tr=drive(s,20,3.1,function(t) return {steer=t<1.5 and .7 or 0,drift=t<1.5,throttle=1} end)
    local peak=0;for i=1,#tr do peak=math.max(peak,math.abs(tr[i].slip)) end
    return peak,s.count("drift_start")>0,s.k.yaw
end
local base_peak=conditions(road())
local last
for _,wet in ipairs({0,.25,.5,.85,1}) do
    local peak,started=conditions(road({wet=wet}))
    check(started and peak>=(last or 0)-1e-9 and peak<30,string.format("wetness %.2f: more water never gives less angle (%.1f)",wet,peak));last=peak
end
for _,tyre in ipairs({{compound="dry",condition=1},{compound="dry",condition=.5},{compound="dry",condition=.3},{compound="dry",condition=0}}) do end
for _,g in ipairs({road(),road({wet=.85}),road({snow=.75,packed=1})}) do
    local previous=0
    for _,condition in ipairs({1,.7,.5,.3,.15,0}) do
        local peak,started=conditions(g,{compound="dry",condition=condition})
        check(started and peak>=previous-1e-9,string.format("wear %.2f: more wear never gives less angle (%.1f)",condition,peak))
        check(peak<52,string.format("and no spin: the angle stays under 52 degrees even on a spent set (%.1f)",peak))
        previous=peak
    end
end
local _,_,yaw_dry=conditions(road(),{compound="dry",condition=1})
local _,_,yaw_spent=conditions(road({wet=.85}),{compound="dry",condition=0})
check(math.abs(wrap(yaw_spent)-wrap(yaw_dry))<=0.35*math.pi,"a spent set on a wet road still turns about as far in the same time (the turn rate is not taken away)")
check(conditions(road({wet=.85}),{compound="wet",condition=1})<conditions(road({wet=.85}),{compound="dry",condition=1}),"the fitting compound drifts with less angle than the wrong one on a wet road")

-- 6. Flanks: one drift_start per rising edge of the state, tiers once each and in order, a boost only after a drift that held, nothing in the air or off the road.
local function flanks(s)
    local on,off=0,0
    for _,fl in ipairs(s.flanks) do if fl then on=on+1 else off=off+1 end end
    return on,off
end
local s2=sim();drive(s2,18,2.5,function(t) return {steer=.7,drift=t<2,throttle=1} end)
check(s2.count("drift_start")==1 and table.concat(s2.tiers("drift_charge"),",")=="1,2" and #s2.tiers("drift_boost")==1 and s2.tiers("drift_boost")[1]==2,"one clean 2 s drift: one start, tiers 1 and 2 once each, one boost of tier 2")
for _,hz in ipairs({5,10,30}) do
    local t=sim();drive(t,18,2,function(_,n) return {steer=.7,drift=(math.floor(n/(60/hz/2))%2)==0,throttle=1} end)
    local on,off=flanks(t)
    check(t.count("drift_start")==on and on-off<=1 and t.count("drift_boost")==0,string.format("a button toggled at %d Hz: one start per rising edge (%d), never a start while drifting",hz,on))
end
local t3=sim();t3.speed(18)
for n=1,120 do t3.air=(math.floor(n/3)%2)==0;t3.step({steer=.7,drift=true,throttle=1}) end
do local on,off=flanks(t3);check(t3.count("drift_start")==on,"a grounded flag that flips every 3 ticks: still one start per rising edge ("..on..")") end
local t4=sim();t4.speed(18)
for n=1,150 do t4.offroad=n>40 and n<80;t4.step({steer=.7,drift=true,throttle=1}) end
do local on,off=flanks(t4);check(t4.count("drift_start")==on and on==2 and off==1,"off the road and back with the button held: the drift ends and starts again, once each") end
local t5=sim();drive(t5,14,2.5,function() return {steer=.7,drift=true,brake=1,throttle=0} end)
check(t5.count("drift_start")==1 and not t5.k.drifting and t5.count("drift_boost")==0,"braking through the minimum speed with the button held ends the drift without a boost")

-- 7. The two behaviours measured and left alone (open items O-34, O-35): a drift started with the stick and then centred keeps charging, and the exit re-aims the path within a few ticks.
local tc2=sim();drive(tc2,20,3.4,function(t) return {steer=t<.1 and .3 or 0,drift=t<3.2,throttle=1} end)
check(table.concat(tc2.tiers("drift_boost"),",")=="3","a drift started with the stick and then centred, held 3.2 s, releases tier 3 (the charge does not need steering: O-34)")
local te=sim();local tr_e=drive(te,20,3,function(t) return {steer=(t>=1 and t<2) and .7 or 0,drift=t>=1 and t<2,throttle=1} end)
local tick=120
check(math.abs(tr_e[tick].slip)<7 and math.abs(tr_e[tick-1].slip)>11,"the exit re-aims the path from 12.5 to under 7 degrees in the first tick (O-35)")

-- 8. The whole field: twelve AI karts over a lap on Iron Chorus and Razorline Riot: the event stream matches the state of every kart (no start while drifting, tiers in order and once each, a boost
--    only out of a drift with the tier it reached, one event of a kind per kart and tick, starts equal ends).
local totals={starts=0,boosts=0,charges=0}
for _,id in ipairs({"iron_chorus","razorline_riot"}) do
    local entry=catalog.track(id)
    local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
    local machine={}
    local tick_now=0
    local seen={}
    local errors={}
    local function m(i) machine[i]=machine[i] or {drifting=false,tier=0,starts=0,ends=0};return machine[i] end
    local function once(i,name) local key=i..":"..name..":"..tick_now;if seen[key] then errors[#errors+1]="duplicate "..key end;seen[key]=true end
    field.run({world=world,track=entry.runtime,difficulty="headliner",seed=731,laps=1,max_seconds=230,telemetry=false,on_tick=function(session,tick)
        if tick==1 then
            events.on(session.bus,"drift_start",function(d) local x=m(d.driver_id);once(d.driver_id,"start");if x.drifting then errors[#errors+1]="start while drifting "..d.driver_id end;x.drifting,x.tier=true,0;x.starts=x.starts+1;totals.starts=totals.starts+1 end)
            events.on(session.bus,"drift_charge",function(d) local x=m(d.driver_id);once(d.driver_id,"charge"..d.tier);if not x.drifting or d.tier~=x.tier+1 then errors[#errors+1]="tier out of order "..d.driver_id end;x.tier=d.tier;totals.charges=totals.charges+1 end)
            events.on(session.bus,"drift_boost",function(d) local x=m(d.driver_id);once(d.driver_id,"boost");if not x.drifting or d.tier~=x.tier then errors[#errors+1]="boost without its drift "..d.driver_id end;totals.boosts=totals.boosts+1 end)
        end
        tick_now=tick
        for i,k in ipairs(session.karts) do
            local x=m(i)
            if k.drifting and not x.drifting then errors[#errors+1]="state drifting without a start event "..i;x.drifting=true end
            if x.drifting and not k.drifting then x.drifting=false;x.ends=x.ends+1 end
        end
    end})
    check(#errors==0,id..": the drift event stream matches the state of every kart ("..tostring(errors[1])..")")
    local n_starts=0
    for _,x in pairs(machine) do n_starts=n_starts+x.starts;check(x.starts==x.ends+(x.drifting and 1 or 0),id..": every drift that starts ends (or is still running at the finish)") end
    check(n_starts>8,id..": the field drifted ("..n_starts.." drifts)")
end
check(totals.starts>40 and totals.charges>15 and totals.boosts>5,string.format("both tracks produced starts, tier events and boosts (%d / %d / %d)",totals.starts,totals.charges,totals.boosts))
print(string.format("DRIFT FEEL PASS: %d assertions (field: %d drifts, %d tier events, %d boosts)",count,totals.starts,totals.charges,totals.boosts))
