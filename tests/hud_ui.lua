-- In-race HUD foundation: tokens, layout, callout queue and the pure derivations. Pure Lua.
-- This does not prove the GUI renders; the engine probes (hud-shots, menu-smoke, menu-finish-smoke) do.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local tokens=require "game.ui.hud.tokens"
local derive=require "game.ui.hud.derive"
local callouts=require "game.ui.hud.callouts"
local layout=require "game.ui.hud.layout"
local frame=require "game.ui.common.frame"
local query=require "game.core.track.query"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function near(a,b,e) return math.abs(a-b)<=(e or 1e-6) end

-- tokens ---------------------------------------------------------------------------------------------
local accents={razorline={.95,.07,.12},cathedral={.92,.32,.06},machine={.95,.52,.08},frostfire={.28,.62,1},metal={1,.22,.045}}
for name,a in pairs(accents) do
    local c=tokens.accent({accent=a})
    local luma=.2126*c[1]+.7152*c[2]+.0722*c[3]
    check(near(math.max(c[1],c[2],c[3]),1,1e-9),name.." accent brightest channel is 1")
    check(luma>=.2999,name.." accent is bright enough to read ("..luma..")")
    check((a[1]>=a[2])==(c[1]>=c[2]) and (a[2]>=a[3])==(c[2]>=c[3]),name.." accent keeps its hue order")
    check(c[4]==1,name.." accent is opaque")
end
check(tokens.accent(nil)==tokens.fallback_accent and tokens.accent({})==tokens.fallback_accent,"missing accent falls back")
local lit=tokens.accent_text({1,.5,.15,1})
check(lit[2]>.5 and lit[3]>.15 and lit[1]==1,"accent text is lifted toward white")
check(tokens.alpha(tokens.white,.4)[4]==.4,"alpha helper")

-- derive: formatting ---------------------------------------------------------------------------------
local expected={[1]="ST",[2]="ND",[3]="RD",[4]="TH",[10]="TH",[11]="TH",[12]="TH",[13]="TH",[21]="ST",[22]="ND",[23]="RD",[111]="TH"}
for n,s in pairs(expected) do check(derive.ordinal(n)==s,"ordinal "..n) end
local whole,frac=derive.clock_parts(59.999)
check(whole=="0:59" and frac==".99","59.999 floors to 0:59.99, never 0:60.00")
whole,frac=derive.clock_parts(134.328)
check(whole=="2:14" and frac==".32","clock_parts 134.328")
check(derive.clock(0)=="0:00.00" and derive.clock(nil)=="0:00.00" and derive.clock(-3)=="0:00.00","clock clamps empty values")
check(derive.clock(600.5)=="10:00.50","clock minutes beyond 9")
local timing={elapsed=82.5}
local finisher={finished=true,finish_time=80.25}
check(derive.race_time(timing,{finished=false})==82.5,"active player time follows the race")
timing.elapsed=90
check(derive.race_time(timing,finisher)==80.25,"finished player time stays frozen while the field races on")
check(derive.clock(derive.race_time(timing,finisher))=="1:20.25","Solo/Co-op use the player's authoritative finish time")
check(derive.delta(41.0,41.52)=="-0.52" and derive.delta(42.1,41.0)=="+1.10" and derive.delta(1,nil)==nil,"lap delta text")
check(derive.round_distance(47)==45 and derive.round_distance(101)==100 and derive.round_distance(156)==160,"distance rounding")

-- synthetic square lap: 8 nodes, 4 gates (nodes 1,3,5,7), length 800
local function new_track()
    local pts={{x=0,z=0},{x=100,z=0},{x=200,z=0},{x=200,z=100},{x=200,z=200},{x=100,z=200},{x=0,z=200},{x=0,z=100}}
    local track={points=pts,checkpoints={{node=1},{node=3},{node=5},{node=7}},width=20,shoulder=2,laps=3}
    return query.prepare(track)
end
local track=new_track()
check(near(track.length,800),"square track length")
local g=derive.gate_distances(track)
check(g[1]==0 and near(g[2],200) and near(g[3],400) and near(g[4],600),"gate distances start at the finish gate")
check(derive.gate_distances(track)==g,"gate distances are cached")
local function driver(over) local d={laps=0,last_gate=1,next_gate=2,passed=0,progress=0,position=1,finished=false}; for k,v in pairs(over or {}) do d[k]=v end; return d end
check(near(derive.meters(track,driver()),0),"meters at the line")
check(near(derive.meters(track,driver{last_gate=2,next_gate=3,passed=1,progress=1.5}),300),"meters interpolates inside a gate interval")
check(near(derive.meters(track,driver{last_gate=2,next_gate=3,passed=1,progress=1}),200),"invalid progress adds nothing")
local before=derive.meters(track,driver{last_gate=4,next_gate=1,passed=3,progress=3.9})
local after=derive.meters(track,driver{laps=1,last_gate=1,next_gate=2,passed=4,progress=4})
check(near(before,780) and near(after,800) and after>before,"meters stay continuous across the lap line")
local ahead_d,behind_d=driver{last_gate=2,next_gate=3,passed=1,progress=1.5,position=1},driver{position=2}
local dm,secs=derive.gap(track,behind_d,ahead_d,{speed=20},{speed=10})
check(near(dm,300) and near(secs,15),"gap to a rival ahead uses the chaser's speed")
dm,secs=derive.gap(track,ahead_d,behind_d,{speed=10},{speed=2})
check(near(dm,-300) and near(secs,300/8),"gap behind floors the chaser speed at 8 m/s")

-- derive: neighbours, laps -------------------------------------------------------------------------
local race={drivers={driver{position=3},driver{position=1},driver{position=2},driver{position=4}}}
local a,b=derive.neighbors(race,1)
check(a==3 and b==4,"neighbours around P3")
a,b=derive.neighbors(race,2)
check(a==nil and b==3,"P1 has nobody ahead")
a,b=derive.neighbors(race,4)
check(a==1 and b==nil,"last place has nobody behind")
check(derive.neighbors(race,9)==nil,"unknown driver")
local lap,laps,final=derive.lap_state(driver{laps=0},track)
check(lap==1 and laps==3 and not final,"lap 1 of 3")
lap,laps,final=derive.lap_state(driver{laps=2},track)
check(lap==3 and final,"last lap is flagged")
lap,laps,final=derive.lap_state(driver{laps=3,finished=true},track)
check(lap==3 and not final,"finished driver is no longer on the final lap")

-- derive: guidance and wrong way ---------------------------------------------------------------------
local function session(k,d,over)
    local s={track=track,race={phase="racing",paused=false,drivers={d}},karts={k},routes={{}}}
    for key,v in pairs(over or {}) do s[key]=v end
    return s
end
local gate_session=session({x=0,z=0,yaw=0,speed=0},driver{node=1})
local rel,meters=derive.guidance(gate_session,1)
check(rel>1.5 and rel<1.6,"a checkpoint to +x while facing +z is to the left (positive)")
check(derive.direction_label(rel)=="< LEFT","co-op labels the same positive bearing as the solo arrow")
check(near(meters,200,1e-6),"guidance straight distance")
gate_session.karts[1].yaw=math.pi
rel=derive.guidance(gate_session,1)
check(rel<-1.5 and rel>-1.6,"facing -z puts +x on the right (negative)")
check(derive.direction_label(rel)=="RIGHT >","co-op labels the same negative bearing as the solo arrow")
for _,angle in ipairs({-.3,0,.3}) do check(derive.direction_label(angle)=="AHEAD","co-op keeps the forward dead band") end
local valid=session({x=100,z=0,yaw=math.pi/2,speed=0},driver{node=2,valid_progress=true,last_gate=1,next_gate=2})
rel,meters=derive.guidance(valid,1)
check(near(rel,0,1e-6) and near(meters,100,1e-6),"driving at the gate reads dead ahead")
local k={grounded=true,speed=10,vx=-10,vz=0}
check(derive.wrong_way_raw(session(k,driver{node=1}),1),"driving against the track direction is wrong way")
k={grounded=true,speed=10,vx=10,vz=0}
check(not derive.wrong_way_raw(session(k,driver{node=1}),1),"with the track is fine")
k={grounded=false,speed=10,vx=-10,vz=0}
check(not derive.wrong_way_raw(session(k,driver{node=1}),1),"airborne never flags")
k={grounded=true,speed=3,vx=-3,vz=0}
check(not derive.wrong_way_raw(session(k,driver{node=1}),1),"crawling never flags")
k={grounded=true,speed=10,vx=-10,vz=0}
check(not derive.wrong_way_raw(session(k,driver{node=1,finished=true}),1),"finished never flags")
check(not derive.wrong_way_raw(session(k,driver{node=1},{race={phase="countdown",drivers={driver{node=1}}}}),1),"only while racing")
check(not derive.wrong_way_raw(session(k,driver{node=1},{routes={{active={id="solo"}}}}),1),"special routes never flag")
local paused=session(k,driver{node=1});paused.race.paused=true
check(not derive.wrong_way_raw(paused,1),"paused never flags")

-- layout -------------------------------------------------------------------------------------------
local sizes={{1280,720},{1920,1080},{2560,1440},{2560,1080},{1024,768},{1280,800},{980,650}}
for _,s in ipairs(sizes) do
    local f=frame.compute(s[1],s[2])
    for _,scale in ipairs({.9,1,1.2}) do
    local rects=layout.rects(f,scale)
    local names={}
    for name in pairs(rects) do names[#names+1]=name end
    table.sort(names)
    for _,name in ipairs(names) do check(layout.inside(rects[name],f),string.format("%s inside the %dx%d window",name,s[1],s[2])) end
    for i=1,#names do for j=i+1,#names do
        check(layout.exclusive_pair(names[i],names[j]) or not layout.overlap(rects[names[i]],rects[names[j]]),string.format("%s and %s are disjoint at %dx%d",names[i],names[j],s[1],s[2]))
    end end
end
end
local base=layout.anchors(frame.compute(1280,720))
for _,s in ipairs({{1920,1080},{2560,1440}}) do
    local at=layout.anchors(frame.compute(s[1],s[2]))
    for _,name in ipairs(layout.GROUPS) do
        check(near(at[name][1],base[name][1]) and near(at[name][2],base[name][2]),name.." keeps canvas coordinates at "..s[1])
    end
end
local wide=layout.edges(frame.compute(2560,1080))
check(wide.l<0 and wide.r>1280,"ultrawide pins to the real window edges")
local tall=layout.edges(frame.compute(1024,768))
check(tall.t>720 and tall.b<0,"4:3 pins to the taller window")
local e=layout.edges(frame.compute(1280,720))
check(e.l==52 and e.r==1228 and e.t==682 and e.b==38,"reference edges")
check(layout.exclusive_pair("BC","C") and layout.exclusive_pair("C","BC") and not layout.exclusive_pair("TL","TR"),"only the declared clusters may share space")
-- UI sprint 2, package 09: the mini-map moved from the left to the right safe edge (the line audit, hud/line_audit.lua, found the left place under the centre line of the next 70 m in 8 % of
-- the sampled frames and the right place in about half of that); it gives way to the tyre choice (GR) on the grid and to nothing else.
check(layout.exclusive_pair("MM","GR") and layout.exclusive_pair("GR","MM") and not layout.exclusive_pair("MM","TR") and not layout.exclusive_pair("MM","BR") and not layout.exclusive_pair("MM","TL"),"the map gives way to the tyre choice only")
for _,scale in ipairs({.9,1,1.2}) do
    local rm=layout.rects(frame.compute(1280,720),scale)
    check(near(rm.MM[3],1228,1e-6) and near(rm.MM[1],1228-146*scale,1e-6),"the map hangs from the right safe edge at HUD scale "..scale)
    check(rm.MM[2]>rm.BR[4] and rm.MM[4]<rm.TR[2],"the map stands between the time block and the speed numerals at HUD scale "..scale)
end
-- The map on the grid (UI sprint 2, package 09 follow-up): it stands above the tyre panel (GR, widest state) and under the time block (TR), or is hidden where there is no room (HUD SCALE 110 and 120 %).
for _,s in ipairs(sizes) do
    local f=frame.compute(s[1],s[2])
    for _,scale in ipairs({.9,1,1.1,1.2}) do
        local dy=layout.map_grid_dy(f,scale)
        local r=layout.rects(f,scale)
        if dy then
            check(dy>=0 and r.MM[2]+dy>=r.GR[4]+layout.MAP_GAP-1e-6,string.format("the dodged map clears the tyre panel at %dx%d, HUD scale %.1f",s[1],s[2],scale))
            check(r.MM[4]+dy+layout.MAP_GAP<=r.TR[2]+1e-6,string.format("the dodged map stays under the time block at %dx%d, HUD scale %.1f",s[1],s[2],scale))
        end
        if scale<=1 then check(dy~=nil,string.format("the map is shown on the grid at %dx%d, HUD scale %.1f",s[1],s[2],scale)) end
    end
end
check(layout.map_grid_dy(frame.compute(1280,720),1.2)==nil and layout.map_grid_dy(frame.compute(1280,720),1.1)==nil,"no room for the map above the tyre panel at HUD scale 110 and 120 % (1280x720): hidden until GO")
-- The time block's backing grows to the left with the label column once the minutes have two digits.
do
    local v={weather={show=false,road=""},times={time={whole="9:59"}}}
    local x4,_,w4=layout.scrim("TR",0,v)
    v.times.time.whole="10:00"
    local x5,_,w5=layout.scrim("TR",0,v)
    check(near(w5-w4,layout.scrim_box.TR[1]-(layout.TIMES.reach+4),1e-6) and w5>w4 and x5<x4,"the time block's backing is wider by the slide of the label column")
end
local sx,sy,sw,sh=layout.scrim("TL")
-- Package 03: the top-left content box grew from 176 to 186 units for the two 22 unit rival rows (pitch 22), so the pinned backing is 10 units taller.
check(sw==248 and sh==214 and sx==110 and sy==-93,"scrim covers the padded cluster")
-- The value tier (22 units) of the HUD: the rival rows sit inside the cluster extent and the scrim content box, one 22 unit row apart.
check(layout.TEXT.value==22 and layout.TEXT.label==18 and layout.scale("value")==1 and math.abs(layout.scale("label")-18/22)<1e-9,"HUD text tiers")
check(layout.extent.TL[2]<=-186-4 and layout.scrim_box.TL[2]==-186,"the second rival row (centre -175, 22 units high) is inside the TL extent and backing")
for name,box in pairs(layout.scrim_box) do
    local ext=layout.extent[name]
    check(box[1]>=ext[1] and box[2]>=ext[2] and box[3]<=ext[3] and box[4]<=ext[4],name.." scrim content box fits its extent")
end

-- Weather dimensions describe the actual widget, including both 18-unit lines.
local wx_bounds=layout.weather_bounds()
check(layout.weather.text_size>=18,"weather and road labels keep an actual readable size")
do
    local v={weather={show=false,road=""},feed={text=""},drift={label=""}}
    local _,_,_,dry_h=layout.scrim("TR",8,v)
    v.weather.show=true
    local _,_,_,sky_h=layout.scrim("TR",8,v)
    v.weather.road="WET ROAD"
    local _,_,_,road_h=layout.scrim("TR",8,v)
    check(dry_h<sky_h and sky_h<road_h,"weather backing grows with the actual visible lines")
    local _,_,_,quiet_h=layout.scrim("BL",8,v)
    v.drift.label="DRIFT"
    local _,_,_,drift_h=layout.scrim("BL",8,v)
    v.feed.text="GROOVE GAIN"
    local _,_,_,feed_h=layout.scrim("BL",8,v)
    check(quiet_h<drift_h and drift_h<feed_h,"Groove backing leaves more track visible while feedback is quiet")
end
for i,v in ipairs(wx_bounds) do
    local covered=(i<3 and v>=layout.scrim_box.TR[i]) or (i>=3 and v<=layout.scrim_box.TR[i])
    check(covered,"weather content is covered by the timer/weather scrim")
end
local wx=require "game.ui.hud.weather"
local out={}
check(not wx.describe(out,nil).show,"no weather indicator when the session has no weather")
local wet={enabled=true,current_state="heavy_rain",snow_amount=0,road_wetness=.7}
wx.describe(out,wet);check(out.show and out.kind=="rain" and out.road=="WET ROAD","shared Solo/Co-op heavy rain words")
wet.current_state="heavy_snow";wet.snow_amount=.8;wet.road_wetness=.1;wet.snow_packed=.8
wx.describe(out,wet);check(out.kind=="snow" and out.road=="PACKED SNOW","shared Solo/Co-op packed snow words")
wet.road_wetness=.5;wx.describe(out,wet);check(out.road=="SLUSH","shared slush priority")
local split=require "game.ui.coop.hud_layout"
for _,size in ipairs(sizes) do
    local f=frame.compute(size[1],size[2])
    for _,scale in ipairs({.9,1,1.2}) do
        for slot,rects in ipairs(split.rects(f,scale)) do
            local half={x0=f.x0,x1=f.x1,y0=slot==1 and 360 or f.y0,y1=slot==1 and f.y1 or 360}
            for name,r in pairs(rects) do check(layout.inside(r,half),"co-op "..slot.." "..name.." stays in its real viewport") end
            check(not layout.overlap(rects.TL,rects.TR) and not layout.overlap(rects.BL,rects.BR)
                and not layout.overlap(rects.TL,rects.BL) and not layout.overlap(rects.TR,rects.BR),"co-op panels stay disjoint at every HUD scale")
        end
    end
end

-- callouts -----------------------------------------------------------------------------------------
local function lane(q) return callouts.view(q) end
local q=callouts.new()
check(lane(q).main==nil and lane(q).info==nil,"empty queue shows nothing")
check(callouts.push(q,{kind="lap",priority=60,ttl=1.8,title="LAP 2 / 3"}),"push accepted")
callouts.step(q,0)
local v=lane(q)
check(v.main and v.main.kind=="lap" and v.main.title=="LAP 2 / 3","callout is showing")
callouts.step(q,.05)
check(lane(q).main.alpha>0 and lane(q).main.alpha<1,"fades in")
callouts.step(q,.5)
check(near(lane(q).main.alpha,1) and near(lane(q).main.scale,1,1e-6),"fully in at rest")
callouts.push(q,{kind="gained",priority=50,ttl=1.5,title="2ND"})
check(lane(q).main.kind=="lap","lower priority waits")
callouts.push(q,{kind="final",priority=80,ttl=2,title="FINAL LAP"})
check(lane(q).main.kind=="final","higher priority preempts immediately")
callouts.step(q,2.0+callouts.OUT+.01)
check(lane(q).main==nil,"a queued callout that waited past the stale window is dropped")
callouts.step(q,5)
check(lane(q).main==nil,"everything times out")
-- a short callout hands over to the waiting one without waiting for its fade-out
q=callouts.new()
callouts.push(q,{kind="a",priority=60,ttl=.5,title="A"})
callouts.push(q,{kind="b",priority=40,ttl=1,title="B"})
callouts.step(q,.4)
check(lane(q).main.kind=="a","first callout holds")
callouts.step(q,.15)
check(lane(q).main.kind=="b" and lane(q).main.age<.01,"queued callout takes over when the hold ends")
-- stale news dropped
q=callouts.new()
callouts.push(q,{kind="a",priority=60,ttl=3,title="A"})
callouts.push(q,{kind="b",priority=40,ttl=1,title="B"})
callouts.step(q,2)                                  -- B waited longer than STALE
callouts.step(q,1.5)
callouts.step(q,.5)
check(lane(q).main==nil,"stale queued callout is dropped instead of shown late")
-- priority >= 70 survives a longer wait
q=callouts.new()
callouts.push(q,{kind="a",priority=60,ttl=1.5,title="A"})
callouts.push(q,{kind="b",priority=70,ttl=1,title="B"}) -- preempts
check(lane(q).main.kind=="b","priority 70 preempts 60")
-- queue cap
q=callouts.new()
callouts.push(q,{kind="top",priority=90,ttl=9,title="T"})
for i=1,6 do callouts.push(q,{kind="k"..i,priority=10+i,ttl=1,title="K"..i}) end
check(#q.lanes.main.queue==callouts.QUEUE,"queue is capped")
local lowest=1e9
for _,e in ipairs(q.lanes.main.queue) do lowest=math.min(lowest,e.priority) end
check(lowest>=14,"the cap drops the lowest priorities first")
-- cooldown
q=callouts.new()
check(callouts.push(q,{kind="cp",lane="info",priority=10,ttl=.8,cooldown=2.5,title="CP 1"}),"first checkpoint")
callouts.step(q,1)
check(not callouts.push(q,{kind="cp",lane="info",priority=10,ttl=.8,cooldown=2.5,title="CP 2"}),"cooldown rejects a repeat")
callouts.step(q,2)
check(callouts.push(q,{kind="cp",lane="info",priority=10,ttl=.8,cooldown=2.5,title="CP 3"}),"cooldown expires")
check(lane(q).info and lane(q).main==nil,"info lane is independent of the main lane")
-- sticky: refresh, clear, min_show
q=callouts.new()
callouts.push(q,{kind="wrong",priority=65,sticky=true,min_show=1,pulse=2.5,title="WRONG WAY"})
callouts.step(q,10)
check(lane(q).main and lane(q).main.kind=="wrong","sticky never times out")
check(callouts.active(q,"wrong"),"active reports a sticky")
callouts.push(q,{kind="stuck",priority=40,sticky=true,title="STUCK",progress=0})
check(callouts.refresh(q,"stuck",{progress=.5}),"refresh updates a queued sticky")
callouts.step(q,.1)
callouts.clear(q,"wrong")
callouts.step(q,callouts.OUT+.1)
check(lane(q).main and lane(q).main.kind=="stuck" and lane(q).main.progress==.5,"queued sticky shows after the first is cleared")
q=callouts.new()
callouts.push(q,{kind="wrong",priority=65,sticky=true,min_show=1,title="WRONG WAY"})
callouts.step(q,.2)
callouts.clear(q,"wrong")
callouts.step(q,.5)
check(lane(q).main and lane(q).main.alpha>0,"min_show keeps a very short sticky on screen")
callouts.step(q,2)
check(lane(q).main==nil,"cleared sticky leaves after its minimum")
q=callouts.new()
callouts.push(q,{kind="wrong",priority=65,sticky=true,title="W"})
callouts.step(q,1)
local pulse_a=lane(q).main.alpha
callouts.step(q,.1)
check(lane(q).main.alpha>0 and lane(q).main.alpha<=1 and pulse_a>0,"pulse keeps alpha in range")
-- displaced sticky returns
q=callouts.new()
callouts.push(q,{kind="wrong",priority=65,sticky=true,title="W"})
callouts.step(q,.5)
callouts.push(q,{kind="final",priority=80,ttl=1,title="F"})
check(lane(q).main.kind=="final","interrupter shows")
callouts.step(q,3)
check(lane(q).main and lane(q).main.kind=="wrong","a displaced sticky comes back")
-- lock
callouts.lock(q)
callouts.step(q,.1)
check(lane(q).main==nil and lane(q).info==nil,"lock clears both lanes")
check(not callouts.push(q,{kind="lap",priority=99,ttl=1,title="L"}),"locked queue refuses callouts")
check(callouts.push(q,{kind="finish",priority=99,ttl=1,title="FINISH"}),"locked queue still accepts the finish")
-- same kind refreshes in place
q=callouts.new()
callouts.push(q,{kind="lap",priority=60,ttl=1,title="LAP 2"})
callouts.step(q,.5)
callouts.push(q,{kind="lap",priority=60,ttl=1,title="LAP 3"})
check(lane(q).main.title=="LAP 3" and #q.lanes.main.queue==0,"same kind replaces in place")
-- determinism and reused tables
local q1,q2=callouts.new(),callouts.new()
for _,qq in ipairs({q1,q2}) do
    callouts.push(qq,{kind="x",priority=50,ttl=1,title="X"});callouts.step(qq,.1);callouts.push(qq,{kind="y",priority=40,ttl=1,title="Y"})
    for _=1,20 do callouts.step(qq,.1) end
end
local m1,m2=lane(q1).main,lane(q2).main
check(m1.kind==m2.kind and m1.alpha==m2.alpha and m1.scale==m2.scale and m1.dy==m2.dy,"identical inputs give identical views")
q=callouts.new()
callouts.push(q,{kind="x",priority=50,ttl=1,title="X"});callouts.step(q,.3)
check(callouts.view(q)==callouts.view(q) and callouts.view(q).main==callouts.view(q).main,"view reuses its tables")
print("HUD UI PASS: "..count.." token, layout, callout and derivation assertions")
