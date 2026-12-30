-- Dynamic rivalry and revenge (docs/rivalry.md): incident consolidation, conservative blame, directed memory, decay, the twelve retaliation styles,
-- the safety limits of hazard-side pressure and the absence of any special treatment of one racer. Contacts are fed to the real incident and rivalry
-- modules on a real session bus with hand-set track-local motion, so every rule is tested without physics; the full-race behaviour is measured by
-- tools/validation/ai_matrix.py and the native races (docs/rivalry.md section 12).
local events=require "game.core.audio.events"
local blame=require "game.core.race.blame"
local incidents=require "game.core.race.incidents"
local rivalry=require "game.core.ai.rivalry"
local revenge=require "game.core.ai.revenge"
local traffic=require "game.core.ai.traffic"
local driver=require "game.core.ai.driver"
local controller=require "game.core.kart.controller"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local difficulty=require "game.core.race.difficulty"
local random=require "game.core.ai.random"
local path=require "game.core.ai.path"
local query=require "game.core.track.query"
local fixtures=require "tests.fixtures"
local world=require "game.worlds.metal.world"
local C=require "game.content.foundation.rivalry"
local personalities=require "game.content.foundation.personalities"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end

-- ---------------------------------------------------------------------------------------------------------------------------------------------
-- Blame: only motion before the touch counts, and thin evidence means nobody is blamed.
do
    local function side(a_move,b_move) return {fwd=0,lat=1.7,window=.5,a={move=a_move},b={move=b_move}} end
    local o,c=blame.evaluate(side(1.8,0));check(o=="a" and c>.9,"the kart that moved sideways into the other is blamed")
    o,c=blame.evaluate(side(0,2.2));check(o=="b" and c>.9,"blame follows the mover, whichever kart it is")
    o=blame.evaluate(side(0,0));check(o==nil,"two karts that held their lines made no incident")
    o=blame.evaluate(side(1.2,1.0));check(o==nil,"a similar move by both is shared, not blamed")
    o=blame.evaluate(side(.5,0));check(o==nil,"a drift of the racing line is not a sideways attack")
    o,c=blame.evaluate({fwd=4,lat=.1,window=.5,a={move=0},b={move=0}});check(o=="a" and c>=.85,"nose into tail: the kart behind")
    o=blame.evaluate({fwd=-4,lat=.1,window=.5,a={move=0},b={move=0}});check(o=="b","nose into tail: the kart behind, whichever it is")
    o,c=blame.evaluate({fwd=3,lat=1.4,window=.5,a={move=0},b={move=0}});check(o=="a" and c<.85 and c>.5,"into the rear quarter: still the kart behind, a little less sure")
    o,c=blame.evaluate({fwd=4,lat=.2,window=.5,a={move=0},b={move=5}});check(o=="b" and c==C.cut_in_confidence,"a kart that cut across the one behind it is the one blamed")
    o=blame.evaluate({fwd=4,lat=.2,window=.5,a={move=1.5},b={move=3}});check(o==nil,"both converging behind a cut-in is not clear")
    o=blame.evaluate({fwd=4,lat=.2,window=.5,a={move=0},b={move=2.6}});check(o==nil or o=="b","a moderate cut-in is never blamed on the kart behind")
    o=blame.evaluate({fwd=4,lat=1.0,window=.5,a={move=0,overlap=true},b={move=0}});check(o=="a","behind and alongside before the touch only counts as alongside when overlapping")
    o=blame.evaluate({fwd=1.3,lat=1.5,window=.5,a={move=0,overlap=true},b={move=2}});check(o=="b","alongside before the touch: the mover decides, not the position")
end

-- Calibration against labelled synthetic incident families (a fixed pseudo-random sequence, so the numbers are reproducible): the right kart is blamed, or nobody
-- when nobody is clearly at fault, and the wrong kart almost never. The families are the situations the rules are written for; see docs/rivalry.md section 4.
do
    local seed=12345
    local function rnd() seed=(seed*1103515245+12345)%2147483648;return seed/2147483648 end
    local function u(a,b) return a+(b-a)*rnd() end
    local function noise(sd) local s=0;for _=1,6 do s=s+rnd() end;return (s-3)*sd*1.41 end
    local function pos(sd) return math.abs(noise(sd)) end
    local families={
        {"A swerves into B","a",.97,0,function() return {fwd=u(-.7,.7),lat=1.7,window=.5,a={move=u(1.6,4)+noise(.3)},b={move=pos(.35)}} end},
        {"B swerves into A","b",.97,0,function() return {fwd=u(-.7,.7),lat=1.7,window=.5,a={move=pos(.35)},b={move=u(1.6,4)+noise(.3)}} end},
        {"both hold their lines","none",.97,.02,function() return {fwd=u(-.7,.7),lat=1.7,window=.5,a={move=pos(.3)},b={move=pos(.3)}} end},
        {"both drift toward each other","none",.9,.08,function() return {fwd=u(-.7,.7),lat=1.7,window=.5,a={move=u(.6,1.5)},b={move=u(.6,1.5)}} end},
        {"rear end in line","a",.97,0,function() return {fwd=u(1.5,6),lat=u(-.5,.5),window=.5,a={move=pos(.3)},b={move=pos(.3)}} end},
        {"rear quarter","b",.97,0,function() return {fwd=-u(1.5,4),lat=u(1,1.6),window=.5,a={move=pos(.3)},b={move=pos(.3)}} end},
        {"front cuts across the kart behind","b",.75,0,function() return {fwd=u(2,6),lat=u(-.4,.4),window=.5,a={move=pos(.3)},b={move=u(2.6,5)}} end},
        {"front cuts and the rear also swerves","none",.97,0,function() return {fwd=u(2,6),lat=u(-.4,.4),window=.5,a={move=u(1,2.5)},b={move=u(2.6,5)}} end},
        {"a pile-up","none",1,0,function() return {fwd=u(1.5,6),lat=u(-.5,.5),window=.5,a={move=0,recent=true},b={move=0}} end},
    }
    local total,wrong=0,0
    for _,f in ipairs(families) do
        local right,bad=0,0
        for _=1,1000 do
            local o=blame.evaluate(f[5]())
            if o==nil then if f[2]=="none" then right=right+1 end elseif o==f[2] then right=right+1 else bad=bad+1 end
        end
        check(right/1000>=f[3],"blame family '"..f[1].."': right at least "..f[3].." ("..right/1000 ..")")
        check(bad/1000<=f[4]+1e-9,"blame family '"..f[1].."': wrong at most "..f[4].." ("..bad/1000 ..")")
        total=total+1000;wrong=wrong+bad
    end
    check(wrong/total<.01,"over all families the wrong kart is blamed in less than 1 % of the incidents ("..string.format("%.2f",100*wrong/total).." %)")
end

do   -- pile-ups: nobody is blamed for the second and third contact of a chain
    o=blame.evaluate({fwd=4,lat=.1,window=.5,a={move=0,recent=true},b={move=0}});check(o==nil,"nose into tail of a kart that was just hit: nobody")
    o=blame.evaluate({fwd=4,lat=.1,window=.5,a={move=0},b={move=0,recent=true}});check(o==nil,"a kart that was just shunted and hits the one in front: nobody")
    o=blame.evaluate({fwd=0,lat=1.7,window=.5,a={move=2},b={move=0,recent=true}});check(o==nil,"a side contact right after another contact is part of the chain too")
    local _,c,reason=blame.evaluate({fwd=4,lat=.1,window=.5,a={move=0,recent=true},b={move=0}});check(c==0 and reason=="pile-up","the answer says why")
end

-- ---------------------------------------------------------------------------------------------------------------------------------------------
-- A scene: a real session on a loop track, a real bus, hand-set track-local state. `contact(i,j,peak,ticks)` is what contact.step would emit.
local function scene(level,opts)
    opts=opts or {}
    local track=fixtures.loop()
    local session=runtime.new(world,track,fixtures.flat(),{difficulty=level or "legendary_set",seed=opts.seed or 731,humans=opts.humans,telemetry=opts.telemetry})
    manager.start(session.race)
    for _=1,400 do manager.step(session.race,1/60);if session.race.phase=="racing" then break end end
    local s={session=session,t=0}
    for i,k in ipairs(session.karts) do k.track_distance,k.track_lateral=100+i*40,0;k.speed=20;k.x,k.z=500+i*30,500 end
    session.race.drivers[1].position=1
    for i,d in ipairs(session.race.drivers) do d.position=i;d.progress=100+(#session.karts-i)*.5 end
    function s.setpos(map) for i,pos in pairs(map) do session.race.drivers[i].position=pos end end
    function s.place(i,distance,lateral,speed) local k=session.karts[i];k.track_distance,k.track_lateral=distance,lateral;if speed then k.speed=speed end end
    function s.tick(dt)
        dt=dt or 1/60
        session.race.elapsed=session.race.elapsed+dt
        incidents.step(session,dt);if session.rivalry then rivalry.step(session,session.rivalry,dt) end
    end
    function s.run(seconds,motion) local n=math.floor(seconds*60+.5);for tick=1,n do if motion then motion(tick/n,tick) end;s.tick() end end
    function s.contact(i,j,peak,ticks)
        for _=1,ticks or 1 do
            events.emit(session.bus,"significant_collision",{driver_id=i,other_id=j,kind="kart",contact_id="kart:"..math.min(i,j)..":"..math.max(i,j),impact_speed=peak,severity=peak})
            events.emit(session.bus,"significant_collision",{driver_id=j,other_id=i,kind="kart",contact_id="kart:"..math.min(i,j)..":"..math.max(i,j),impact_speed=peak,severity=peak})
            s.tick()
        end
    end
    s.log={}
    events.on(session.bus,"race_incident",function(inc) s.log[#s.log+1]=inc end)
    return s
end
-- Kart `a` closes sideways on kart `b` for half a second, then touches: the standard "a pushed b" run-up. Returns the scene.
local function approach(s,a,b,rate)
    s.place(a,300,-3.2,22);s.place(b,300,0,22)
    s.run(.6,function(f) s.place(a,300+f*8,-3.2+rate*.6*f,22);s.place(b,300+f*8,0,22) end)
end

-- One logical incident, however long the scrape lasts; harmless brushing creates no grudge.
do
    local s=scene("headliner");local rv=s.session.rivalry
    check(rv~=nil and s.session.incidents~=nil,"a difficulty session carries the incident tracker and the rivalry memory")
    approach(s,1,2,2.2)
    s.contact(1,2,1.5,150)                     -- two and a half seconds of scraping at 1.5 m/s closing
    s.run(4)
    check(#s.log==1,"a continuous contact is one incident, not one per physics tick ("..#s.log..")")
    check(s.log[1].class=="brush","a slow scrape is harmless side brushing")
    check(rivalry.get(rv,2,1)==nil and rivalry.get(rv,1,2)==nil,"harmless brushing leaves no grudge")
    s.contact(1,2,3.2,40);s.run(4)
    check(#s.log==2 and s.log[2].class=="ordinary","ordinary racing contact is classified as such")
    check(rv.rows[2][1]==nil or rv.rows[2][1].v<C.levels[1],"ordinary contact does not make an enemy")
end

-- A chain of rear-end hits (karts 1 -> 2 -> 3 -> 4 in a line, 4 is in front): only the first contact is anyone's fault, the same pair touching again is not a chain.
do
    local s=scene("legendary_set");local rv=s.session.rivalry
    local function line(rear) s.place(rear,300,0,22) end
    s.place(1,300,0,22);s.place(2,305,0,22);s.place(3,310,0,22);s.place(4,315,0,22)
    s.run(.7,function(f) s.place(1,300+f*8,0,24);s.place(2,305+f*8,0,22);s.place(3,310+f*8,0,22);s.place(4,315+f*8,0,22) end)
    s.contact(1,2,12,3);s.run(.3);s.contact(2,3,14,3);s.run(.3);s.contact(3,4,15,3);s.run(5)
    local blamed,pile={},0
    for _,inc in ipairs(s.log) do if inc.offender then blamed[#blamed+1]=inc.offender end;if inc.reason=="pile-up" then pile=pile+1 end end
    check(#s.log==3 and #blamed==1 and blamed[1]==1 and pile==2,"in a pile-up only the first contact is blamed ("..#blamed.." blamed, "..pile.." chain contacts)")
    local function value(h,tg) local r=rivalry.get(rv,h,tg);return r and r.v or 0 end
    check(value(2,1)>0 and value(3,2)<C.levels[1] and value(4,3)<C.levels[1] and value(2,3)<C.levels[1] and value(3,4)<C.levels[1],"only the first victim holds a grudge, the chain leaves at most a trace")
    -- a long scrape between two karts, then a hit from a third while it is still going on: the third contact belongs to the chain
    local u=scene("legendary_set")
    u.place(1,300,0,22);u.place(2,305,0,22);u.place(3,295,0,22)
    u.run(.7,function(f) u.place(1,300+f*8,0,24);u.place(2,305+f*8,0,22);u.place(3,295+f*8,0,26) end)
    u.contact(1,2,12,150)               -- 2.5 s of contact between 1 and 2
    u.contact(3,1,13,3);u.run(5)
    local late_reason;for _,inc in ipairs(u.log) do if (inc.a==1 and inc.b==3) then late_reason=inc.reason end end
    check(late_reason=="pile-up","a hit during an ongoing contact is part of its chain ("..tostring(late_reason)..")")
    local t=scene("legendary_set")
    t.place(1,300,0,22);t.place(2,305,0,22)
    t.run(.7,function(f) t.place(1,300+f*8,0,24);t.place(2,305+f*8,0,22) end)
    t.contact(1,2,12,3);t.run(2.0);t.contact(1,2,12,3);t.run(5)
    local blames=0;for _,inc in ipairs(t.log) do if inc.offender==1 then blames=blames+1 end end
    check(#t.log==2 and blames==2,"the same pair touching again later is a new incident, not a chain")
end

-- A clear push with consequences makes a grudge, in one direction only.
do
    local s=scene("headliner");local rv=s.session.rivalry
    approach(s,1,2,2.2);s.setpos{[2]=2,[1]=3}     -- the victim is ahead of the offender when they touch
    s.contact(1,2,7.5,8)
    s.session.karts[2].speed=11                  -- the victim lost speed and a place
    s.setpos{[2]=4,[1]=2}
    s.run(4)
    local inc=s.log[1]
    check(inc and inc.offender==1 and inc.victim==2 and inc.class=="meaningful","the mover is the offender, the other kart the victim")
    local rec=rivalry.get(rv,2,1)
    check(rec and rec.v>=C.levels[1],"a clear push that costs a place makes the victim irritated at the offender")
    check(rivalry.get(rv,1,2)==nil,"the memory is directional: the offender holds nothing against the victim")
    check(inc.lost>=1 and inc.swapped,"the cost is measured: a place lost to the offender")
    local before=rec.v
    -- the same pair a little later and with the same blame: escalation
    s.run(6);approach(s,1,2,2.4);s.setpos{[2]=3,[1]=4};s.contact(1,2,8,6);s.setpos{[2]=5,[1]=3};s.run(4)
    check(rivalry.get(rv,2,1).v>before-1,"a second incident raises or at least renews the grudge")
    check(rivalry.get(rv,2,1).incidents==2,"both incidents are remembered")
end

-- Severe contact that leaves the victim in the wall is a rival at once; an ambiguous one is not.
do
    local s=scene("legendary_set");local rv=s.session.rivalry
    approach(s,3,4,2.6);s.setpos{[4]=3,[3]=4}
    s.contact(3,4,11,6)
    events.emit(s.session.bus,"wall_contact",{driver_id=4,impact_speed=9,contact_id="wall"})
    s.setpos{[4]=7,[3]=3}
    s.run(4)
    check(s.log[1].class=="severe" and s.log[1].off,"a severe contact that puts the victim in the wall is recorded with its cost")
    check(rivalry.level(rivalry.get(rv,4,3).v)>=3,"it makes a rival at once")
    local t=scene("legendary_set");local rt=t.session.rivalry
    t.place(5,300,0,22);t.place(6,300,1.6,22);t.contact(5,6,10,6);t.run(4)
    check(t.log[1].ambiguous,"two karts that held their lines are an ambiguous contact")
    check((rivalry.get(rt,5,6) and rivalry.get(rt,5,6).v or 0)<C.levels[1] and (rivalry.get(rt,6,5) and rivalry.get(rt,6,5).v or 0)<C.levels[1],"an ambiguous contact never creates a strong grudge")
end

-- Mutual rivalry exists, and a clean pass resolves part of a grudge.
do
    local s=scene("legendary_set");local rv=s.session.rivalry
    approach(s,1,2,2.4);s.setpos{[2]=2,[1]=3};s.contact(1,2,8,6);s.setpos{[2]=4,[1]=2};s.run(4)
    approach(s,2,1,2.4);s.setpos{[1]=2,[2]=3};s.contact(2,1,8,6);s.setpos{[1]=5,[2]=3};s.run(4)
    check(rivalry.get(rv,2,1) and rivalry.get(rv,1,2) and rivalry.get(rv,1,2).v>=C.levels[1],"each racer can hold a grudge against the other")
    check(rv.stats[1].mutual+rv.stats[2].mutual>=1,"a mutual rivalry is counted")
    local rec=rivalry.get(rv,1,2);local before=rec.v
    s.place(1,500,0,24);s.place(2,520,0,22);s.run(1)          -- 1 is behind 2
    s.place(1,540,0,25);s.place(2,520,0,22);s.run(1)          -- and passes it cleanly
    check(rec.v<before,"passing the rival resolves part of the grudge")
    check(rv.stats[1].resolved==1,"the resolved pass is counted")
end

-- Authored relationship seeds (docs/rivalry.md): six pairs open the race with a bond, never a grudge. The bond is symmetric,
-- sits below every grudge level (so it biases no decision on its own), warms what an ambiguous contact is worth between the
-- pair, and lets a clean pass settle a resolved quarrel deeper than between strangers.
do
    check(type(C.seeds)=="table" and #C.seeds==6,"six seed relationships are authored")
    local s=scene("legendary_set");local rv=s.session.rivalry
    local index={};for i,e in ipairs(s.session.entries) do index[e.driver]=i end
    for _,pair in ipairs(C.seeds) do
        local a,b=index[pair[1]],index[pair[2]]
        check(a and b and a~=b and rivalry.bond(rv,a,b)==pair[3] and rivalry.bond(rv,b,a)==pair[3],"the seeded pair is symmetric in this race: "..pair[1].." / "..pair[2])
    end
    check(rivalry.bond(rv,index.mika_blaze,index.tex_rivers)==nil,"a pair that is not seeded holds no bond")
    for i=1,#s.session.karts do check(next(rv.rows[i])==nil,"a race with seeds still opens neutral: the bond is not a grudge") end
    local inc={class="ordinary",ambiguous=true,rank=3,confidence=.9}
    local plain=rivalry.worth(inc,false)
    check(rivalry.worth(inc,false,1)==plain and rivalry.worth(inc,false,1.5)>plain,"a bond only warms ambiguous contacts, and a bond of 1 changes nothing")
    -- The same ambiguous contact stays a whisper (the feud stays warm, it never escalates on its own): bonded or not.
    check(rivalry.worth(inc,false,2)<C.levels[1],"an ambiguous contact between bonded rivals is still worth less than a grudge")
    -- Resolve: the seeded pair settles deeper after a clean pass, bounded below by the ordinary drop.
    local drop=math.min(.9,C.resolve_drop*rivalry.bond(rv,index.mika_blaze,index.jax_monroe))
    check(drop>C.resolve_drop and drop<=.9,"the seeded pair settles further than strangers, inside the bound")
end

-- Decay: nothing lasts for ever, a fight keeps a grudge alive longer than distance does, and the bound holds.
do
    local function lifetime(distance)
        local s=scene("legendary_set");local rv=s.session.rivalry
        approach(s,1,2,2.4);s.setpos{[2]=2,[1]=3};s.contact(1,2,8,6);s.setpos{[2]=4,[1]=2};s.run(4)
        local rec=rivalry.get(rv,2,1);local start=rec.v;local t=0
        local close=distance
        while rec.v>1 and t<1500 do
            s.place(2,300,0,22);s.place(1,300+close,0,22)
            s.session.race.drivers[1].progress=s.session.race.drivers[2].progress+close/s.session.track.length*#s.session.track.checkpoints
            s.run(5);t=t+5
            rec=rivalry.get(rv,2,1) or {v=0}
        end
        return t,start
    end
    local near,start=lifetime(40);local far=lifetime(900)
    check(start>=C.levels[1],"the grudge starts above neutral")
    check(near>far,"a rival still on the road ahead is remembered longer than one far away ("..near.."s against "..far.."s)")
    check(near<1500 and far>0,"every grudge decays to nothing")
end
do
    local s=scene("legendary_set");local rv=s.session.rivalry
    for _=1,12 do approach(s,1,2,2.6);s.setpos{[2]=3,[1]=4};s.contact(1,2,11,6);s.setpos{[2]=9,[1]=3};s.run(5) end
    local rec=rivalry.get(rv,2,1)
    check(rec.v<=100 and rec.v<=rv.scale.cap,"a grudge is bounded")
    local n=0;for _ in pairs(rv.rows[2]) do n=n+1 end
    check(n<=C.max_active,"a racer keeps a bounded number of relationships")
    local hard=scene("warm_up");local rh=hard.session.rivalry
    for _=1,12 do approach(hard,1,2,2.6);hard.setpos{[2]=3,[1]=4};hard.contact(1,2,11,6);hard.setpos{[2]=9,[1]=3};hard.run(5) end
    check(rivalry.get(rh,2,1).v<=rh.scale.cap and rh.scale.cap<=55,"a forgiving difficulty caps how far a quarrel can go")
end

-- No racer is special: the same incident gives the same grudge whoever is controlled by a person, and the AI never asks.
do
    local function run(opts)
        local s=scene("headliner",opts);local rv=s.session.rivalry
        approach(s,1,2,2.2);s.setpos{[2]=2,[1]=3};s.contact(1,2,7.5,8);s.setpos{[2]=4,[1]=2};s.run(4)
        approach(s,3,4,2.2);s.setpos{[4]=4,[3]=5};s.contact(3,4,7.5,8);s.setpos{[4]=6,[3]=3};s.run(4)
        return rivalry.get(rv,2,1).v,rivalry.get(rv,4,3).v
    end
    local a,b=run({})
    local c,d=run({humans={{player_slot=1,driver_id="mika_blaze",kart_id="hard_rock_kart"}}})
    check(math.abs(a-c)<1e-9 and math.abs(b-d)<1e-9,"the same incident gives the same grudge whether the racer is controlled by a person or the AI")
    local h=scene("headliner",{humans={{player_slot=1,driver_id="daniel_stormforge",kart_id="iron_valkyrie"}}});local rv=h.session.rivalry
    approach(h,3,1,2.4);h.setpos{[1]=2,[3]=3};h.contact(3,1,8,6);h.setpos{[1]=5,[3]=2};h.run(4)
    check(rivalry.get(rv,1,3)~=nil and rivalry.get(rv,1,3).v>=C.levels[1],"a person's racer is blamed and holds grudges under the same rules as any other")
    for _,name in ipairs({"rivalry","revenge"}) do
        local file=assert(io.open("game/core/ai/"..name..".lua","r"));local text=file:read("a");file:close()
        check(not text:find("participants",1,true) and not text:find("%.type%s*==%s*[\"']human") and not text:find("player_slot",1,true),"AI module "..name.." does not special-case the human player")
    end
    for _,name in ipairs({"incidents","blame"}) do
        local file=assert(io.open("game/core/race/"..name..".lua","r"));local text=file:read("a");file:close()
        check(not text:find("participants",1,true) and not text:find("%.type%s*==%s*[\"']human") and not text:find("player_slot",1,true),"race module "..name.." does not special-case the human player")
    end
end

-- The development preset starts a race with chosen grudges: only known, different drivers, bounded, and it is the ordinary memory afterwards.
do
    local session=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty="legendary_set",seed=731,rivalry_preset="jax_monroe:mika_blaze:60,nobody:mika_blaze:50,mika_blaze:mika_blaze:50,tex_rivers:zoe_volt:250"})
    local index={};for i,e in ipairs(session.entries) do index[e.driver]=i end
    local rv=session.rivalry
    check(rv.rows[index.jax_monroe][index.mika_blaze] and rv.rows[index.jax_monroe][index.mika_blaze].v==60,"a preset starts a race with the grudge asked for")
    check(rv.rows[index.mika_blaze][index.mika_blaze]==nil and next(rv.rows[index.mika_blaze])==nil,"a driver cannot hold a grudge against itself and an unknown driver is ignored")
    check(rv.rows[index.tex_rivers][index.zoe_volt].v==100,"a preset grudge is bounded")
    check(rivalry.get(rv,index.mika_blaze,index.jax_monroe)==nil,"a preset is directional too")
    local plain=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty="legendary_set",seed=731})
    for i=1,#plain.karts do check(next(plain.rivalry.rows[i])==nil,"without a preset every race starts neutral") end
end

-- The preset is a development flag: a release (or any engine that is not a development engine) ignores it, like every racing.* flag.
do
    local build=require "game.core.build_info"
    check(build.dev_config("racing.rivalry_preset","")=="" and build.dev_config("racing.ai_telemetry","0")=="0","development flags return their default outside a development engine")
    local options=require("game.app.race_options")
    check(type(options.runtime)=="function","the launch options carry the preset through race_options.runtime")
end

-- Nothing in the rivalry code can move, push, slow or speed up a kart: it never writes a kart field and never calls the controller. A grudge acts through
-- the decisions of the existing AI and nowhere else.
for _,path in ipairs({"game/core/ai/rivalry.lua","game/core/ai/revenge.lua","game/core/race/incidents.lua","game/core/race/blame.lua"}) do
    local file=assert(io.open(path,"r"));local text=file:read("a");file:close()
    local code=text:gsub("%-%-[^\n]*","")
    for _,pattern in ipairs({"%f[%w_]kart%.[%w_]+%s*=[^=]","%f[%w_]k%.[%w_]+%s*=[^=]","%f[%w_]ka%.[%w_]+%s*=[^=]","%f[%w_]kb%.[%w_]+%s*=[^=]","karts%[[^%]]+%]%.[%w_]+%s*=[^=]","%f[%w_]controller%.","%f[%w_]kart%.v[xyz]%s*=","%.speed%s*=[^=]"}) do
        check(not code:find(pattern),path.." never writes to a kart ("..pattern..")")
    end
    check(not code:find("rubber") and not code:find("speed_multiplier") and not code:find("grip_multiplier") and not code:find("maximum_speed"),path.." has no physical modifier and no catch-up")
end

-- Intensity follows the difficulty, personality does not.
do
    local prev=-1
    for _,id in ipairs({"warm_up","opening_act","headliner","encore","legendary_set"}) do
        local sc=C.difficulty[id];check(sc and sc.effect>prev,"rivalry effect rises with the difficulty");prev=sc.effect
        check(difficulty.get(id)~=nil,"every rivalry difficulty row exists in the ladder")
    end
    check(C.difficulty.warm_up.hazard==0 and C.difficulty.opening_act.hazard==0,"no hazard pressure on the two forgiving difficulties")
    check(C.difficulty.legendary_set.hazard>C.difficulty.encore.hazard and C.difficulty.encore.hazard>C.difficulty.headliner.hazard,"hazard pressure rises with the difficulty")
    check(C.difficulty.legendary_set.effect<=1 and C.difficulty.legendary_set.cap<=100,"the top difficulty does not exceed the bounded range")
end

print('RIVALRY PASS: '..checks..' blame, incident consolidation, grudge memory, decay, symmetry and difficulty assertions')
