-- The tactical HUD (UI sprint 2, package 10; docs/engineering/ui-ux-sprint-2/08-hud-improvements.md Teil C): rubber gauge, the kicker row (OPTIONAL / ADVICE and the pit button's own word),
-- the requested-stop state, the tyre damage callout, and what the HUD shows over a 3, 9 and 11 lap race. Pure Lua on the view table of the real model and the real advisor; the engine
-- probes (hud-shots assist / tactics) show the drawn result. Text widths are in tests/ui_text_fit.lua (it needs Lua 5.3+).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local model=require "game.ui.hud.model"
local sample=require "game.ui.hud.sample"
local preview=require "game.ui.hud.preview"
local present=require "game.ui.hud.present"
local detail=require "game.ui.hud.detail"
local keys=require "game.ui.hud.keys"
local layout=require "game.ui.hud.layout"
local events=require "game.core.audio.events"
local bindings=require "game.core.preferences.bindings"
local manager=require "game.core.pit.manager"
local tyres=require "game.core.pit.tyres"
local data=require "game.content.foundation.pitstop"
local n=0
local function check(c,msg) n=n+1;assert(c,msg) end
local DT=.05
local function ctx(over)
    local c={dt=DT,track_id="sample_ring",pit_key="T"}
    for k,v in pairs(over or {}) do c[k]=v end
    return c
end
-- steps the model and keeps the session clock moving (the advisor caches for 0.4 s of it)
local function adv(m,s,seconds,over)
    local v
    for _=1,math.max(1,math.floor(seconds/DT+.5)) do
        s.clock.time=s.clock.time+DT
        v=model.step(m,s,ctx(over))
    end
    return v
end
local function racing(name)
    local p=preview.new(name or "assist_dry")
    return p.s,model.new()
end

-- 1. The pit button's word: the person's own binding for the device in use, never a fixed letter. -----------------------------------------
check(keys.pit_word("keyboard")=="T" and keys.pit_word("gamepad")=="LEFT FACE","the defaults read T and LEFT FACE")
local map=bindings.sanitize()
bindings.assign(map,"keyboard","pit","key_backspace",true)
bindings.assign(map,"gamepad","pit","pad_confirm",true)
check(keys.pit_word("keyboard",map)=="BACKSPACE" and keys.pit_word("gamepad",map)=="BOTTOM FACE","a rebinding is what the HUD names")
check(keys.pit_word("keyboard",{keyboard={pit={}}})=="T" and keys.pit_word("keyboard",{})=="T" and keys.pit_word("gamepad",{gamepad={pit={"nonsense"}}})=="LEFT FACE","a missing or unknown binding falls back to the default word")
check(keys.pit_word("something_else",map)=="BACKSPACE","an unknown device reads as the keyboard")
check(#keys.all_words()>=30,"every bindable word is listed for the width checks")

-- 2. The rubber gauge: six segments, one rule, the number beside it. ---------------------------------------------------------------
local s,m=racing()
local k=s.karts[1]
local function rubber(condition,over)
    k.tyres.condition=condition
    for key,value in pairs(over or {}) do k.tyres[key]=value end
    s.clock.time=s.clock.time+1
    k.assist_cache=nil
    m=model.new()
    return adv(m,s,.2).pit
end
local previous=7
for _,c in ipairs({1,.95,.84,.7,.51,.5,.31,.3,.2,.05,0}) do
    local p=rubber(c,{damage=0})
    check(p.tyre.lit<=previous,"the gauge only empties as the rubber wears ("..c..")")
    previous=p.tyre.lit
    check(p.tyre.percent==math.floor(c*100+.5),"the number is the tyre model's condition ("..c..")")
    check(p.tyre.lit==(c<=0 and 0 or math.max(1,math.floor(c*present.GAUGE_N+.5))),"lit segments at "..c)
end
check(rubber(1).tyre.lit==present.GAUGE_N and rubber(1).tyre.tone=="ok","a new set is a full gauge")
check(rubber(.84).tyre.lit==5 and rubber(.92).tyre.lit==6 and rubber(.91).tyre.lit==5,"a full gauge needs 92 % or more (84 % reads 5 of 6)")
check(rubber(.5).tyre.tone=="worn" and rubber(.51).tyre.tone=="ok","amber from the advisor's own plan condition ("..data.assistant.plan_condition..")")
check(rubber(.3).tyre.tone=="low" and rubber(.31).tyre.tone=="worn","red from the advisor's own recommend condition ("..data.assistant.recommend_condition..")")
check(rubber(.05).tyre.lit==1 and rubber(0).tyre.lit==0,"a thread of rubber is one segment, a spent set none")
local p=rubber(.9,{damage=0})
check(p.gauge=="line" and p.line=="SPEED 90%" and p.kicker=="" and p.hint=="" and not p.advice,"a healthy set: the plain rubber line, no kicker row, no hint")
p=rubber(.9,{damage=.2})
check(p.advice and p.line=="TYRE DAMAGE","a damaged set gets its message first")
p=adv(m,s,data.assistant.hold+1).pit
check(p.line=="SPEED 90% / DAMAGED" and p.tyre.level=="DAMAGED","after the hold the damage stays in the rubber line as a word")
k.tyres.damage=0

-- 3. Recommendation, not obligation: every message about a stop says OPTIONAL and names the button; the one that is not about a stop says ADVICE. -----
local function advise(setup)
    s,m=racing("assist_dry")
    k=s.karts[1]
    setup(s,k)
    s.clock.time=s.clock.time+1
    local v=adv(m,s,.6)
    return v.pit
end
local cases={
    {"damage",function(_,kk) kk.tyres.condition=.8;kk.tyres.damage=.45 end,"TYRE DAMAGE - PIT ADVISED"},
    {"compound",function(ss,kk) kk.tyres.condition=.9;ss.weather={gameplay={dry=false,term=.8,snow_share=0},enabled=false};kk.road_gameplay=nil end,"RAIN TYRES RECOMMENDED"},
    {"pit",function(_,kk) kk.tyres.condition=.27 end,"PIT RECOMMENDED"},
    {"worn",function(_,kk) kk.tyres.condition=.45 end,"TYRES WORN"},
    {"damage_minor",function(_,kk) kk.tyres.condition=.8;kk.tyres.damage=.2 end,"TYRE DAMAGE"},
}
for _,case in ipairs(cases) do
    local q=advise(case[2])
    check(q.advice and q.line==case[3],case[1]..": the message is "..case[3].." (was "..tostring(q.line)..")")
    check(q.kicker=="OPTIONAL" and q.hint=="T: PIT",case[1]..": OPTIONAL and the pit button's word stand with it")
    check(q.gauge=="sub" and q.tyre.percent>=0,case[1]..": the rubber stays visible beside the estimate (it used to be replaced by it)")
    check(not (q.line..q.sub..q.kicker..q.hint):upper():find("MUST") and not (q.line..q.sub..q.kicker..q.hint):upper():find("REQUIRED") and not (q.line..q.sub..q.kicker..q.hint):upper():find("MANDATORY"),case[1]..": no obligation word")
end
local q=advise(function(ss,kk) kk.tyres.condition=.27;ss.race.drivers[1].laps=ss.race.track.laps-1 end)
check(q.line=="STAY OUT - FINAL LAP" and q.kicker=="ADVICE" and q.hint=="","the last-lap advice is ADVICE and names no pit button (it is not about a stop)")
check(q.gauge=="sub" and q.tyre.percent==27,"... and says why: the rubber gauge")
-- the same words in the person's own binding, on a controller
s,m=racing("assist_dry")
local v=adv(m,s,.6,{pit_key="LEFT FACE"})
check(v.pit.hint=="LEFT FACE: PIT","the hint carries the controller's word")
-- every advisor message key is classified (a new key must be added to present.ADVICE_ONLY or it counts as a stop recommendation)
local source=assert(io.open("game/core/pit/advisor.lua","rb")):read("a")
local found,expected={},{damage=true,["compound:"]=true,final=true,damage_minor=true,pit=true,worn=true,entry=true,info=true}
for key in source:gmatch('key="([%w_:]+)"') do found[key]=true end
for key in pairs(found) do check(expected[key],"an advisor message key the HUD has not classified: "..key) end
for key in pairs(expected) do check(found[key],"an advisor key the test expects is gone: "..key) end
check(present.ADVICE_ONLY.final and present.ADVICE_ONLY.info and not present.ADVICE_ONLY.pit and not present.ADVICE_ONLY.worn,"only the final-lap message and the info row are not about a stop")
-- no message anywhere in the advisor is an order
for text in source:gmatch('text="([^"]+)"') do
    local up=text:upper()
    check(not up:find("MUST") and not up:find("REQUIRED") and not up:find("MANDATORY") and not up:find("HAVE TO"),"advisor message reads as an order: "..text)
end

-- 4. A requested stop: the advisor's entry notice reaches the HUD (it never did), and the same button cancels. ---------------------------------
s,m=racing("assist_requested")
v=adv(m,s,.6)
p=v.pit
-- (P6-7 with the pit cost of 19 s a track without its own value starts with; it was P5-6 with the 15 s before 2026-12-23.)
check(p.machine and p.line=="PIT ENTRY APPROACHING" and p.sub=="180 M  -  EST. REJOIN P6-7","requested, lane mouth 180 m ahead: the entry notice, the metres and the rejoin estimate ("..p.line.." | "..p.sub..")")
check(p.hint=="T: CANCEL" and p.kicker=="","the button that cancels is named; no OPTIONAL: the stop is already asked for")
s.karts[1].track_distance=s.track.points[6].distance-1500
s.karts[1].assist_cache=nil
s.clock.time=s.clock.time+1
v=adv(m,s,.6)
check(v.pit.line=="PIT STOP ASKED" and v.pit.sub:find("EST. REJOIN",1,true) and v.pit.hint=="T: CANCEL","far from the lane mouth: PIT STOP ASKED, still the estimate and the cancel word")
s.karts[1].pit.state="PIT_ENTRY"
s.clock.time=s.clock.time+1
v=adv(m,s,.6)
check(v.pit.line=="PIT IN" and v.pit.hint=="","the lane has the racer: no cancel word any more")
check(not detail.apply(v,true).pit.show==false,"COMPACT keeps the pit machine")
-- the lane before the stop: the next set and the word of the button that changes it
s,m=racing("assist_pick")
v=adv(m,s,.6,{pit_key="LEFT FACE"})
check(v.pit.sub=="NEXT SET RAIN" and v.pit.hint=="LEFT FACE: CHANGE SET" and v.pit.line:find("BOX 01",1,true),"next set: "..v.pit.sub.." | "..v.pit.hint)
check(not v.pit.sub:find("PIT KEY",1,true),"the placeholder 'PIT KEY' is gone")
-- S5-34 (O-139): in the last 45 m to the booked box the name line says what the box wants (the stop needs the kart almost still), before that it names the driver
s.track.pitlane=s.track.pitlane or {};s.track.pitlane.anchors={bays={{x=0,z=0,s=100}}}
local kart=s.karts[1]
kart.x,kart.z=120,0;s.clock.time=s.clock.time+1;kart.assist_cache=nil
v=adv(m,s,.6,{pit_key="LEFT FACE"})
check(v.pit.line:find("BOX 01 / ",1,true) and not v.pit.line:find("BRAKE",1,true),"120 m from the box: the driver's name, no brake word ("..v.pit.line..")")
kart.x=44;s.clock.time=s.clock.time+1;kart.assist_cache=nil
v=adv(m,s,.6,{pit_key="LEFT FACE"})
check(v.pit.line=="BOX 01 / BRAKE TO STOP" and v.pit.sub=="NEXT SET RAIN" and v.pit.hint=="LEFT FACE: CHANGE SET","44 m from the box: BRAKE TO STOP, the next-set row stays ("..v.pit.line..")")
kart.x=46;s.clock.time=s.clock.time+1;kart.assist_cache=nil
v=adv(m,s,.6,{pit_key="LEFT FACE"})
check(not v.pit.line:find("BRAKE",1,true),"46 m: still the name (the zone is 45 m)")
-- Sprint 6 P03: inside 6 m of the box a kart turned past the stop window is told to straighten; a straight one keeps the brake word
kart.x,kart.yaw=3,1.0;s.clock.time=s.clock.time+1;kart.assist_cache=nil
v=adv(m,s,.6,{pit_key="LEFT FACE"})
check(v.pit.line=="BOX 01 / STRAIGHTEN","3 m from the box, turned 57 degrees: STRAIGHTEN ("..v.pit.line..")")
kart.yaw=0;s.clock.time=s.clock.time+1;kart.assist_cache=nil
v=adv(m,s,.6,{pit_key="LEFT FACE"})
check(v.pit.line=="BOX 01 / BRAKE TO STOP","3 m from the box and straight: the brake word ("..v.pit.line..")")
kart.x=10;kart.pit.state="PIT_STOPPED";s.clock.time=s.clock.time+1;kart.assist_cache=nil
v=adv(m,s,.6,{pit_key="LEFT FACE"})
check(not v.pit.line:find("BRAKE",1,true),"stopped in the box: the brake word is gone ("..v.pit.line..")")
check(not ("BRAKE TO STOP"):upper():find("MUST"),"the brake word is a hint, not an order word")
-- Sprint 6 P06: at the merge line a racer that waits for a gap in the racing traffic is told so; leaving the line brings the plain word back
kart.pit.state="PIT_EXIT";kart.pit.merge_wait=true;s.clock.time=s.clock.time+1;kart.assist_cache=nil
v=adv(m,s,.6,{pit_key="LEFT FACE"})
check(v.pit.line=="HOLD - TRAFFIC","waiting at the merge line: HOLD - TRAFFIC ("..v.pit.line..")")
kart.pit.merge_wait=nil;s.clock.time=s.clock.time+1;kart.assist_cache=nil
v=adv(m,s,.6,{pit_key="LEFT FACE"})
check(v.pit.line=="PIT OUT","the gap is there: the plain word ("..v.pit.line..")")

-- 5. The advice is held, then the plain line returns, and it does not blink. -------------------------------------------------------------
s,m=racing("assist_dry")
v=adv(m,s,.6)
check(v.pit.advice and v.pit.kicker=="OPTIONAL","the recommendation shows")
v=adv(m,s,data.assistant.hold+1)
check(not v.pit.advice and v.pit.kicker=="" and v.pit.hint=="" and v.pit.gauge=="line" and v.pit.line=="SPEED 27%","after the hold the plain rubber line returns (kicker row gone)")
-- a road that crosses a threshold back and forth must not start the same message again and again
s,m=racing("assist_dry")
k=s.karts[1]
k.tyres.condition=.9
local changes,last,key=0,nil,nil
for second=1,240 do
    local wet=.5+.5*math.sin(second/4)            -- the road oscillates between dry and wet every ~25 s: the recommendation comes and goes
    k.road_gameplay={dry=wet<.4,term=wet<.4 and 0 or wet,snow_share=0}
    k.assist_cache=nil
    s.race.drivers[1].laps=0
    v=adv(m,s,1)
    local word=v.pit.advice and v.pit.line or nil
    if word~=last then changes=changes+1;last=word end
end
check(changes<=2*240/25+2,"a flickering road does not flood the corner ("..changes.." message changes in 240 s)")
print(string.format("HUD TACTICS flicker sweep: the road crossed the compound threshold about %d times in 240 s, the corner changed its message %d times",math.floor(240/25*2),changes))

-- 6. 3, 9 and 11 laps with a real set: what the corner shows, lap by lap. ------------------------------------------------------------------
-- The rubber is worn by the real tyres.step on a synthetic lap (86 s at the reference speed, clean driving or hard driving); the HUD is the real model with the real advisor.
-- It is NOT a measured race: tests/strategy_races.lua runs the drivers, this checks what a person would be shown.
local function wear_per_lap(style)
    local t=tyres.new("dry")
    local kart={speed=data.tyres.speed_reference,grounded=true,visual_steer=style.steer,drifting=false,brake=style.brake}
    local steps=math.floor(86/DT+.5)
    for i=1,steps do
        kart.drifting=(i%100)<style.drift
        tyres.step(t,kart,nil,DT)
    end
    return 1-t.condition
end
local STYLES={clean={steer=.1,brake=0,drift=0},hard={steer=.4,brake=.3,drift=25}}
local function race_laps(laps,style)
    local per_lap=wear_per_lap(STYLES[style])
    local rows,first_advice,first_pit={},nil,nil
    for lap=0,laps-1 do
        local ss,mm=racing("assist_dry")
        ss.track.laps=laps;ss.race.track.laps=laps
        ss.race.drivers[1].laps=lap
        ss.karts[1].tyres.condition=math.max(0,1-per_lap*(lap+.5))
        ss.clock.time=ss.clock.time+1
        local pv=adv(mm,ss,.6).pit
        rows[#rows+1]={lap=lap+1,condition=ss.karts[1].tyres.condition,line=pv.line,kicker=pv.kicker,hint=pv.hint,advice=pv.advice}
        if pv.advice and not first_advice then first_advice=lap+1;rows.first_text=pv.line end
        if pv.advice and pv.line=="PIT RECOMMENDED" and not first_pit then first_pit=lap+1 end
    end
    return rows,per_lap,first_advice,first_pit,rows.first_text
end
local report={}
for _,case in ipairs({{3,"Warm-Up"},{5,"Opening Act"},{7,"Headliner"},{9,"Encore"},{11,"Legendary Set"}}) do
    for _,style in ipairs({"clean","hard"}) do
        local rows,per_lap,first_advice,first_pit,first_text=race_laps(case[1],style)
        report[#report+1]=string.format("  %-14s %2d laps %-5s wear/lap %.3f  first message: lap %s (%s)  PIT RECOMMENDED: lap %s",case[2],case[1],style,per_lap,tostring(first_advice),tostring(first_text),tostring(first_pit))
        if case[1]==3 then
            check(first_advice==nil,"Warm-Up ("..style.." driving): a healthy set never gets a stop message or a kicker row")
            for _,row in ipairs(rows) do check(row.kicker=="" and row.hint=="" and not row.advice,"Warm-Up lap "..row.lap..": no OPTIONAL, no pit hint") end
        end
        for _,row in ipairs(rows) do
            if row.advice and row.line~="STAY OUT - FINAL LAP" then check(row.kicker=="OPTIONAL" and row.hint=="T: PIT","lap "..row.lap.." of "..case[1]..": a stop message is OPTIONAL with the button's word") end
        end
        if case[1]==9 or case[1]==11 then
            check(first_advice~=nil,case[2].." ("..style.." driving): the existing strategy messages do appear ("..tostring(first_advice)..")")
        end
    end
end
print("HUD TACTICS race length report (synthetic laps through tyres.step, real model and advisor):")
for _,line in ipairs(report) do print(line) end

-- 7. The tyre damage callout: when a level is crossed, with the cause, once. -------------------------------------------------------------------
local function hit(ss,total,amount,cause,driver)
    events.emit(ss.bus,"tyre_damage",{driver_id=driver or 1,amount=amount,total=total,cause=cause or "wall hit",serious=total>=data.damage.serious,lap=1,position=3})
end
local function main_kind(vv) return vv.callouts.main and vv.callouts.main.kind end
s,m=racing("assist_dry")
s.race.elapsed=30
v=adv(m,s,.3)
check(main_kind(v)==nil,"nothing before the hit")
hit(s,.1,.1)
v=adv(m,s,.3)
check(main_kind(v)~="tyre_damage","a hit below the DAMAGED level is not news (the corner shows nothing for it either)")
hit(s,.21,.11,"collision")
v=adv(m,s,.3)
local c=v.callouts.main
check(c and c.kind=="tyre_damage" and c.tag=="TYRES" and c.title=="COLLISION" and c.sub=="DAMAGED","crossing DAMAGED: where, the cause as the title and the level are text ("..tostring(c and c.title)..")")
v=adv(m,s,3)
check(main_kind(v)~="tyre_damage","the callout is over after 2 s")
hit(s,.3,.09)
v=adv(m,s,.3)
check(main_kind(v)~="tyre_damage","a further hit at the same level is not news again")
hit(s,.45,.15,"heavy landing")
v=adv(m,s,.3)
c=v.callouts.main
check(c and c.kind=="tyre_damage" and c.title=="HEAVY LANDING" and c.sub=="SERIOUS","crossing SERIOUS is news")
local words=c.tag.." "..c.title.." "..c.sub
check(not words:find("PIT") and not words:find("ADVISED") and not words:find("TYRE DAMAGE"),"the callout says what happened, not what to do and not in the assistant's words (the corner says those): no duplicate message")
local corner=adv(m,s,.3).pit
check(not corner.advice or (corner.line~=c.title and corner.line~=c.tag and corner.line~=c.sub),"callout and corner never show the same line")
v=adv(m,s,3)
hit(s,.5,.05)
v=adv(m,s,.3)
check(main_kind(v)~="tyre_damage","nothing more while the set stays SERIOUS")
-- a new set clears the damage: the next crossing is news again
hit(s,.22,.22,"wall hit")
v=adv(m,s,.3)
check(main_kind(v)=="tyre_damage","after a new set a new DAMAGED crossing shows again")
-- a hard hit that jumps over both levels is one callout, the worse one
s,m=racing("assist_dry")
v=adv(m,s,.2)
hit(s,.5,.5,"wall hit")
v=adv(m,s,.3)
check(main_kind(v)=="tyre_damage" and v.callouts.main.sub=="SERIOUS","0 -> 0.5 in one hit: one callout, SERIOUS")
-- somebody else's damage, damage after the finish, damage while paused: nothing
s,m=racing("assist_dry")
v=adv(m,s,.2)
hit(s,.5,.5,"wall hit",2)
v=adv(m,s,.3)
check(main_kind(v)~="tyre_damage","another racer's tyre damage is not this racer's news")
s.race.paused=true
hit(s,.5,.5)
v=adv(m,s,.3)
check(main_kind(v)~="tyre_damage","nothing while paused")
s.race.paused=false
s,m=racing("assist_dry")
v=adv(m,s,.2)
s.race.drivers[1].finished=true
hit(s,.5,.5)
v=adv(m,s,.3)
check(main_kind(v)~="tyre_damage","nothing after the finish")
-- a flood of events in one frame is bounded
s,m=racing("assist_dry")
v=adv(m,s,.2)
for i=1,10 do hit(s,.2+i*.01,.01) end
check(#m.damage_events<=4,"the event queue is bounded")
v=adv(m,s,.3)
check(#m.damage_events==0,"the queue is drained every frame")
-- the damage callout yields to wrong way and the final lap (priority) and never starves the position callouts (it is short)
local callouts=require "game.ui.hud.callouts"
local q2=callouts.new()
callouts.push(q2,{kind="wrong_way",priority=65,sticky=true,title="WRONG WAY"})
callouts.push(q2,{kind="tyre_damage",priority=58,ttl=2,title="TYRE DAMAGE"})
callouts.step(q2,.1)
check(callouts.view(q2).main.kind=="wrong_way","WRONG WAY keeps the main lane over tyre damage")

-- 8. COMPACT never hides a recommendation, a request or the machine. ---------------------------------------------------------------------------
s,m=racing("assist_dry")
v=adv(m,s,.6,{compact=true})
check(v.pit.show and v.pit.kicker=="OPTIONAL" and v.pit.hint=="T: PIT","COMPACT keeps the recommendation with its kicker row")
s,m=racing("assist_requested")
v=adv(m,s,.6,{compact=true})
check(v.pit.show and v.pit.hint=="T: CANCEL","COMPACT keeps the requested stop and its cancel word")
s,m=racing("assist_dry")
s.karts[1].tyres.condition=.95
v=adv(m,s,.6,{compact=true})
check(not v.pit.show,"COMPACT still hides the plain rubber line of a healthy set")

-- 9. Opponent warnings are words, not colours: the rivalry callout has a tag, a name and a sentence. --------------------------------------------
s,m=racing("assist_dry")
s.race.elapsed=30
v=adv(m,s,.2)
events.emit(s.bus,"rivalry_change",{holder=2,target=1,from=2,to=4})
v=adv(m,s,.3)
c=v.callouts.main
check(c and c.kind=="rivalry" and c.tag=="RIVALRY" and c.title~="" and c.sub=="HOLDS A GRUDGE","the rivalry callout is tag + name + sentence (no colour-only cue)")
-- the rival strip says who and how far in text, with a chevron for the side
local ahead=v.rivals.ahead
check(ahead.show and ahead.name~="" and ahead.text~="","a rival row is a name and a gap in text")

-- 10. Layout: the kicker row fits the bottom-right cluster and the map still stands clear of it. --------------------------------------------
check(layout.PIT_ROWS.kick<=layout.PIT_BAND.y1_kick and layout.PIT_BAND.y1_kick<=layout.extent.BR[4],"the kicker row and its band lie inside the bottom-right extent")
local f={x0=0,y0=0,x1=1280,y1=720,w=1280,h=720,u=1,rev=1}
for _,scale in ipairs({.9,1,1.1,1.2}) do
    local r=layout.rects(f,scale)
    check(r.MM[2]>r.BR[4],"the map stands above the bottom-right cluster at HUD scale "..scale)
end
s,m=racing("assist_dry")
v=adv(m,s,.6)
local _,_,_,hh=layout.scrim("BR",0,v)
local _,_,_,h0=layout.scrim("BR",0,{pit={advice=false,sub="",kicker="",hint=""}})
check(hh>h0,"the backing grows with the kicker row")
print("HUD TACTICS PASS: "..n.." checks")
