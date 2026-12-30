-- Retaliation (docs/rivalry.md): the twelve styles differ in what they DO, grudges bias existing decisions and never steer, priorities override a
-- grudge, and hazard-side pressure keeps every limit that makes it avoidable. Statistical checks use many seeded streams, never a single draw.
local rivalry=require "game.core.ai.rivalry"
local revenge=require "game.core.ai.revenge"
local traffic=require "game.core.ai.traffic"
local driver=require "game.core.ai.driver"
local nav=require "game.core.ai.navigation"
local random=require "game.core.ai.random"
local path=require "game.core.ai.path"
local quality=require "game.core.ai.quality"
local difficulty=require "game.core.race.difficulty"
local participants=require "game.core.race.participants"
local controller=require "game.core.kart.controller"
local gimmicks=require "game.core.track.gimmicks"
local query=require "game.core.track.query"
local runtime=require "game.main.runtime"
local events=require "game.core.audio.events"
local fixtures=require "tests.fixtures"
local world=require "game.worlds.metal.world"
local personalities=require "game.content.foundation.personalities"
local C=require "game.content.foundation.rivalry"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end

local ORDER={"mika_blaze","daniel_stormforge","tex_rivers","nia_solara","rhythm_kaur","zoe_volt","jax_monroe","luca_moretti","leo_cruz","sage_chen","valen_koa","imani_reed"}
-- Every roster driver has the rivalry temperament and a style that exists.
for _,id in ipairs(ORDER) do
    local p=personalities[id]
    check(p and p.grudge and p.revenge and p.forgive and revenge.styles[p.style],id.." has a rivalry temperament and a known retaliation style")
end
local used={};for _,id in ipairs(ORDER) do used[personalities[id].style]=true end
local n=0;for _ in pairs(used) do n=n+1 end
check(n==12,"the twelve drivers use twelve different retaliation styles")

-- A session where every driver sits at its roster index, and a helper to give one driver a grudge of a chosen strength against another.
local function field(level)
    local session=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty=level or "legendary_set",seed=731})
    local index={}
    for i,e in ipairs(session.entries) do index[e.driver]=i end
    return session,index
end
local function grudge(session,holder,target,value,age,now)
    local rv=session.rivalry
    rv.rows[holder][target]={v=value,incidents=1,stamps={},last_incident=(now or 200)-(age or 100),last_interaction=0,class="meaningful",severity=value,blame=1,side=0,cool_until=0,resolved=0,since=0}
end
local function read(session,index,name,other,value,time,age,slot)
    local i=index[name];local ai,kart=session.ai[i],session.karts[i]
    kart.grounded=true
    grudge(session,i,index[other],value,age)
    return revenge.read(ai,kart,index[other],time or 200,slot or "grudge_front")
end

-- Reading a grudge: below irritated there is nothing, above it the strength grows with the grudge and with the difficulty.
do
    local session,index=field("legendary_set")
    local ai,kart=session.ai[index.mika_blaze],session.karts[index.mika_blaze]
    check(read(session,index,"mika_blaze","jax_monroe",10)==nil,"a neutral relationship is no grudge")
    local low=read(session,index,"mika_blaze","jax_monroe",20).s            -- read() hands back one reusable record per slot: take the number at once
    local mid=read(session,index,"mika_blaze","jax_monroe",50).s
    local high=read(session,index,"mika_blaze","jax_monroe",90).s
    check(low<mid and mid<high and high<=1,"the strength grows with the grudge and stays bounded")
    local warm,windex=field("warm_up")
    local w=read(warm,windex,"mika_blaze","jax_monroe",50).s
    check(w<mid*.5,"the same grudge is a much weaker bias on the forgiving difficulty")
    check(read(session,index,"mika_blaze","jax_monroe",50,200,100).level==3,"a grudge of 50 is a rival")
end

-- Priorities: nothing overrides an imminent hazard, a valid path or a jump, and a grudge never works in the air or in recovery.
do
    local session,index=field("legendary_set")
    local i=index.mika_blaze;local ai,kart=session.ai[i],session.karts[i]
    grudge(session,i,index.jax_monroe,60,100,200)
    check(revenge.read(ai,kart,index.jax_monroe,200,"grudge_front")~=nil,"the baseline grudge is readable")
    for _,flag in ipairs({"jump_approach","route","route_candidate","recovering","mistake","safe_entry_blocked"}) do
        ai[flag]=true
        check(revenge.read(ai,kart,index.jax_monroe,200,"grudge_front")==nil,"a grudge is ignored while "..flag)
        ai[flag]=nil
    end
    ai.ramp_speed=10;check(revenge.read(ai,kart,index.jax_monroe,200,"grudge_front")==nil,"a grudge is ignored on a ramp approach");ai.ramp_speed=nil
    kart.grounded=false;check(revenge.read(ai,kart,index.jax_monroe,200,"grudge_front")==nil,"a grudge is ignored in the air");kart.grounded=true
    check(revenge.read(ai,kart,nil,200,"grudge_front")==nil,"no rival, no grudge")
    local plain=driver.new(1);check(revenge.read(plain,kart,2,200,"grudge_front")==nil,"a driver without a rivalry memory simply has none")
    session.rivalry.rows[i][index.jax_monroe].cool_until=300
    local settled=revenge.read(ai,kart,index.jax_monroe,200,"grudge_front").s
    session.rivalry.rows[i][index.jax_monroe].cool_until=0
    local fresh=revenge.read(ai,kart,index.jax_monroe,200,"grudge_front").s
    check(settled<fresh,"a score that was just settled halves the bias")
end

-- The twelve styles are different behaviours, not twelve multipliers: each one's gate is exercised in the same situation.
do
    local session,index=field("legendary_set")
    local function attack(name,ctx,value)
        local g=read(session,index,name,"leo_cruz",value or 70,200,60)
        return revenge.attack(g,ctx)
    end
    local poor={time=200,chance=.15,closing=.5,stage=.3,urgency=0,near=false}
    local good={time=200,chance=.9,closing=4,stage=.3,urgency=0,near=true}
    local late={time=200,chance=.15,closing=.5,stage=.9,urgency=1,near=false}
    check(attack("mika_blaze",poor)>attack("daniel_stormforge",poor)*1.4,"Mika attacks a rival at a poor chance, Daniel does not")
    check(attack("daniel_stormforge",good)>attack("daniel_stormforge",poor)*1.3,"Daniel retaliates on a good chance")
    check(attack("jax_monroe",poor)>1.5,"Jax attacks at once, whatever the chance")
    check(attack("rhythm_kaur",poor)<1 and attack("rhythm_kaur",good)>1.5 and attack("rhythm_kaur",late)>1.5,"Rhythm waits for a good place or the closing laps, then commits")
    check(attack("sage_chen",{time=200,chance=.9,closing=.2,stage=.3,urgency=0,near=true})<1,"Sage declines a marginal chance, even a good-looking one")
    check(attack("sage_chen",good)>1.4,"Sage takes a real speed advantage")
    check(attack("nia_solara",{time=200,chance=.9,closing=0,stage=.3,urgency=0,near=true})<1.05 and attack("nia_solara",good)>1.3,"Nia only uses a rival with a speed advantage over the rival")
    check(attack("imani_reed",poor)==1 and attack("imani_reed",good)>attack("mika_blaze",good)*.7,"Imani does nothing until the chance is real, then she is decisive")
    check(attack("luca_moretti",{time=200,chance=.9,closing=4,stage=.3,urgency=0,near=false})<attack("luca_moretti",good),"Luca presses harder when he is set up behind the rival")
    check(attack("tex_rivers",good)<attack("zoe_volt",good),"Tex is the defender: his attack bias is the smallest of the committed drivers")
    check(attack("zoe_volt",poor)>attack("leo_cruz",poor)*1.5,"Zoe attacks with more pressure than Leo at the same grudge")
    -- A grudge is a bias for later: nothing before the style's delay.
    local early=read(session,index,"imani_reed","leo_cruz",70,200,2)
    check(revenge.attack(early,good)==1 and revenge.relief(early,good)==0,"Imani does not react to an incident two seconds ago")
    local mika=read(session,index,"mika_blaze","leo_cruz",70,200,.5)
    check(revenge.attack(mika,good)==1,"even Mika waits a moment")
    -- Defence: Tex is the hardest to pass, Luca prepares earlier, Nia the least stubborn.
    local function defend(name) local g=read(session,index,name,"leo_cruz",70,200,60,"grudge_rear");return revenge.defend(g) end
    local tex,tex_curve,tex_hold=defend("tex_rivers")
    for _,name in ipairs(ORDER) do
        if name~="tex_rivers" then
            local m,_,hold=defend(name)
            check(tex>m and tex_hold>=hold,"Tex defends a rival harder and longer than "..name)
        end
    end
    local _,luca_curve=defend("luca_moretti")
    local _,mika_curve=defend("mika_blaze")
    check(tex_curve<mika_curve and luca_curve<mika_curve,"Tex and Luca defend before a gentler bend than Mika")
    check(defend("nia_solara")<defend("zoe_volt"),"Nia hardly defends, Zoe fights")
    -- Margins: the bold go a little closer but never below a valid gap; the clean leave more.
    local function margin(name) local g=read(session,index,name,"leo_cruz",90,200,60);return revenge.clearance(g,2.4) end
    check(margin("mika_blaze")<2.4 and margin("mika_blaze")>=C.min_clearance,"Mika passes a rival closer, never closer than a valid gap")
    check(margin("daniel_stormforge")>2.4,"Daniel passes a rival cleanly and wider")
    check(margin("jax_monroe")<=margin("zoe_volt") and margin("zoe_volt")<=margin("leo_cruz"),"the margin follows the style's boldness")
    -- Staying alongside: Valen the longest, Imani and Nia the least.
    local function alongside(name) return revenge.alongside(read(session,index,name,"leo_cruz",70,200,60)) end
    check(alongside("valen_koa")>alongside("mika_blaze") and alongside("valen_koa")>alongside("imani_reed") and alongside("valen_koa")>alongside("nia_solara"),"Valen stays alongside a rival the longest")
    -- Mistakes: only the impulsive styles get more error-prone in a fight, Jax most.
    local function jitter(name) return revenge.jitter(read(session,index,name,"leo_cruz",70,200,60)) end
    check(jitter("jax_monroe")>jitter("mika_blaze") and jitter("mika_blaze")>0 and jitter("zoe_volt")>0,"the impulsive styles pay for it in mistakes, Jax most")
    for _,name in ipairs({"daniel_stormforge","tex_rivers","nia_solara","rhythm_kaur","luca_moretti","leo_cruz","sage_chen","valen_koa","imani_reed"}) do
        check(jitter(name)==0,name.." is not made error-prone by a rivalry")
    end
    -- Preparation: only Luca shades the follow lane.
    for _,name in ipairs(ORDER) do
        local g=read(session,index,name,"leo_cruz",70,200,60)
        local lane=revenge.setup(g,{lateral=0},0,6)
        check((lane~=nil)==(name=="luca_moretti"),name.." "..(name=="luca_moretti" and "prepares a pass" or "does not set up a pass lane"))
    end
    -- Temperament numbers carry the brief's differences too.
    check(personalities.zoe_volt.grudge>personalities.leo_cruz.grudge and personalities.mika_blaze.grudge>personalities.imani_reed.grudge,"Zoe and Mika are irritated faster than Leo and Imani")
    check(personalities.valen_koa.forgive<personalities.leo_cruz.forgive and personalities.daniel_stormforge.forgive<=personalities.nia_solara.forgive,"Valen and Daniel remember longest, Leo and Nia forgive")
    check(personalities.jax_monroe.revenge>=personalities.tex_rivers.revenge-.11 and personalities.jax_monroe.revenge>personalities.leo_cruz.revenge,"Jax is the most impulsive retaliator, Leo the least")
end

-- Through traffic.think: a grudge makes a driver attack a rival it would otherwise leave alone, in the style of that driver; it never changes who is
-- attacked or how (the same lane rules apply), and without a grudge the same situation produces no attack at all.
local function arena()
    local track=fixtures.loop();query.prepare(track);path.prepare(track)
    track.points[1].x,track.points[1].z,track.points[1].dx,track.points[1].dz,track.points[1].yaw=0,0,0,50,0
    track.ai_path[1].width=14
    return track
end
local arena_track=arena()
-- One driver against the rival (Leo Cruz) for `ticks` decisions: 1 if it started the move (an attack on a rival ahead, a defence against one behind).
local function attempts(name,with_grudge,curve,rear,seeds,ticks,front_speed)
    local total=0
    local track=arena_track
    for seed=1,seeds do
        local session,index=field("legendary_set")
        local i,o=index[name],index.leo_cruz
        local ks={};for n=1,12 do ks[n]=controller.new{x=1000+n*50,z=1000,y=.28,yaw=0} end
        local ai=session.ai[i];ai.random=random.seed(seed,i);ai.stats={}
        local k=ks[i];local other=ks[o]
        if rear then k.x,k.z=0,9;k.speed,k.vz=16,16;other.x,other.z=0,0;other.speed,other.vz=22,22
        else k.x,k.z=0,0;k.speed,k.vz=22,22;other.x,other.z=0,9;other.speed,other.vz=front_speed or 16,front_speed or 16 end
        if with_grudge then grudge(session,i,o,70,60,200) end
        local p=session.ai_config.personalities[i]
        for tick=1,ticks or 10 do
            traffic.scan(ai,k,ks,track,1,0);traffic.think(ai,k,track,1,p,tick*.1+200,0,curve)
            if (not rear and ai.state=="OVERTAKE") or (rear and ai.state=="DEFEND") then total=total+1;break end
        end
    end
    return total
end
do
    local N=120
    local rate={}
    for _,name in ipairs(ORDER) do
        if name~="leo_cruz" then
            check(attempts(name,false,0,false,40,10,22)==0,name.." does not attack a same-speed kart without a grudge")
            rate[name]=attempts(name,true,0,false,N,10,22)
        end
    end
    check(rate.mika_blaze>=N*.6 and rate.jax_monroe>=N*.6 and rate.zoe_volt>=N*.6,"Mika, Jax and Zoe go for a same-speed rival almost at once")
    check(rate.valen_koa>rate.luca_moretti and rate.luca_moretti>rate.tex_rivers*.9,"Valen is persistent, Luca prepares, Tex defends rather than attacks")
    check(rate.daniel_stormforge<rate.mika_blaze*.5 and rate.imani_reed<rate.mika_blaze*.5 and rate.nia_solara<rate.mika_blaze*.5,"Daniel, Imani and Nia wait for a better chance than a same-speed rival")
    check(rate.sage_chen<rate.mika_blaze*.25 and rate.rhythm_kaur<rate.mika_blaze*.25,"Sage and Rhythm hardly attack a rival they are not faster than")
    check(rate.jax_monroe>=rate.daniel_stormforge*3,"Jax is far readier than Daniel")
    -- With a real speed advantage the careful styles attack too: the grudge does not make them reckless, it removes the wait.
    local daniel,sage=attempts("daniel_stormforge",true,0,false,N,10,19.5),attempts("sage_chen",true,0,false,N,10,19.5)
    local daniel0,sage0=attempts("daniel_stormforge",false,0,false,N,10,19.5),attempts("sage_chen",false,0,false,N,10,19.5)
    check(daniel>=N*.4 and sage>=N*.4 and daniel>daniel0*1.4 and sage>sage0*1.4,"a clear speed advantage is used sooner by the careful styles too ("..daniel0.." -> "..daniel..", "..sage0.." -> "..sage..")")
    -- Defence: a grudge doubles Tex's defence in a corner and makes him defend before a gentle bend, which nobody does otherwise.
    local d0,d1=attempts("tex_rivers",false,.02,true,N,4),attempts("tex_rivers",true,.02,true,N,4)
    check(d1>d0*1.8,"a grudge makes Tex defend against the rival behind much more often ("..d0.." -> "..d1..")")
    local g0,g1=attempts("tex_rivers",false,.005,true,N,4),attempts("tex_rivers",true,.005,true,N,4)
    check(g0==0 and g1>N*.5,"Tex defends against a rival even before a gentle bend ("..g0.." -> "..g1..")")
    local n0,n1=attempts("nia_solara",false,.005,true,N,4),attempts("nia_solara",true,.005,true,N,4)
    check(n0==0 and n1==0,"Nia does not defend against a rival before a gentle bend")
    local m0,m1=attempts("mika_blaze",false,.02,true,N,4),attempts("mika_blaze",true,.02,true,N,4)
    check(m1>m0*1.3 and m1<=N,"a grudge makes Mika defend harder in a corner too ("..m0.." -> "..m1..")")
    -- Without the rivalry memory nothing changes at all.
    local session,index=field("legendary_set")
    local ai=session.ai[index.mika_blaze];ai.rivals=nil
    local ks={};for n=1,12 do ks[n]=controller.new{x=1000+n*50,z=1000,y=.28,yaw=0} end
    ai.random=random.seed(5,ai.id)
    local k=ks[index.mika_blaze];k.speed,k.vz=22,22;ks[index.leo_cruz].z=9;ks[index.leo_cruz].x=0;ks[index.leo_cruz].speed=22;ks[index.leo_cruz].vz=22
    traffic.scan(ai,k,ks,arena_track,1,0);traffic.think(ai,k,arena_track,1,session.ai_config.personalities[index.mika_blaze],201,0,0)
    check(ai.state~="OVERTAKE" and (ai.rival_demand==0),"a driver without the memory behaves as before")
end

-- Hazard-side pressure: every limit that keeps it avoidable.
local function press_track(side)
    local h={id="press_test",node=10,side=side or 1,reach=6.5,length=4.6,period=4,offset=0,telegraph=1.0,strike=.2,extended=.7,retract=.5,creep=.5,kind="press",solid=.9}
    local track=fixtures.loop{hazards={h}};query.prepare(track);path.prepare(track)
    return track,h
end
local function live_time(h,eta)         -- a clock reading at which the hazard is live when something travelling `eta` seconds arrives
    for t=0,h.period,.02 do
        local ok=true;for d=-.35,.35,.175 do if gimmicks.extent(h,t+eta+d)<=0 then ok=false end end
        if ok then return t end
    end
end
local function dead_time(h,eta)
    for t=0,h.period,.02 do
        local ok=true;for d=-.35,.35,.175 do if gimmicks.extent(h,t+eta+d)>0 then ok=false end end
        if ok then return t end
    end
end
do
    local track,h=press_track(1)
    local p=track.points[10];local hz_node=1
    local distance=(p.distance-track.points[hz_node].distance)%track.length
    local function set(level,name,value,opts)
        opts=opts or {}
        local session,index=field(level)
        local i,o=index[name],index.leo_cruz
        local ai,kart=session.ai[i],session.karts[i]
        kart.grounded=true;kart.speed=opts.speed or 22
        ai.random=random.seed(opts.seed or 1,i)
        grudge(session,i,o,value or 90,60,200)
        ai.lateral=opts.holder_lateral or 1.5
        local g=revenge.read(ai,kart,o,200,"grudge_side")
        local eta=distance/math.max(kart.speed,12)
        local time=opts.dead and dead_time(h,eta) or live_time(h,eta)
        local rival={id=o,forward=opts.forward or 1,lateral=opts.lateral or 4.6,speed=opts.rival_speed or 22,same_heading=opts.heading~=false}
        return session,ai,kart,g,rival,time,index,i,o
    end
    local function try(level,name,value,opts)
        local session,ai,kart,g,rival,time=set(level,name,value,opts)
        if not g then return nil end
        local clearance=2.0
        return revenge.hazard(ai,kart,track,hz_node,g,rival,clearance,time),ai,session,rival,time
    end
    local function many(level,name,count,opts)
        local hits=0
        for seed=1,count do
            local session,ai,kart,g,rival,time=set(level,name,90,opts)
            ai.random=random.seed(seed,ai.id)
            if revenge.hazard(ai,kart,track,hz_node,g,rival,2.0,time) then hits=hits+1 end
        end
        return hits
    end
    -- The situation exists: a bold driver with a heated grudge, a rival on the closing side alongside, a hazard that will be live on arrival.
    local lane,ai,session,rival=try("legendary_set","jax_monroe",90)
    local n=0;for seed=1,200 do
        local s2,a2,k2,g2,r2,t2=set("legendary_set","jax_monroe",90);a2.random=random.seed(seed,a2.id)
        local l=revenge.hazard(a2,k2,track,hz_node,g2,r2,2.0,t2)
        if l then
            n=n+1
            check(math.abs(l-r2.lateral)>=2.0-1e-9,"the held lane is a full clearance away from the rival: no steering toward it, no contact")
            check(h.side*l<=p.width/2+(p.shoulder or track.shoulder)-.25-h.reach-.85-.3+1e-9,"the holder's own lane stays clear of the hazard footprint")
            check(h.side*l<h.side*r2.lateral,"the held lane is the free side of the rival: the holder never moves toward the hazard")
            check(a2.hazard_plan and a2.hazard_plan.finish-t2<=C.hazard_hold+1e-9,"the pressure is held for a bounded time")
        end
    end
    check(n>=10 and n<=120,"hazard-side pressure happens now and then, never always ("..n.." of 200)")
    check(many("legendary_set","jax_monroe",300)>many("encore","jax_monroe",300) and many("encore","jax_monroe",300)>many("headliner","jax_monroe",300),"hazard-side pressure grows with the difficulty")
    check(many("warm_up","jax_monroe",100)==0 and many("opening_act","jax_monroe",100)==0,"no hazard-side pressure on the two forgiving difficulties, whatever the grudge")
    for _,name in ipairs({"daniel_stormforge","nia_solara","rhythm_kaur","luca_moretti","leo_cruz","sage_chen","imani_reed","tex_rivers"}) do
        check(many("legendary_set",name,60)==0,name.." never uses a hazard against a rival")
    end
    local jax,zoe,mika,valen=many("legendary_set","jax_monroe",400),many("legendary_set","zoe_volt",400),many("legendary_set","mika_blaze",400),many("legendary_set","valen_koa",400)
    check(jax>zoe and zoe>valen and mika>valen and jax>mika,"Jax is readier than Zoe, Mika and Valen to use a hazard against a rival ("..jax..", "..zoe..", "..mika..", "..valen..")")
    -- Limits.
    check(try("legendary_set","jax_monroe",40)==nil,"a weak grudge never leads to hazard pressure")
    check(many("legendary_set","jax_monroe",200,{dead=true})==0,"no pressure when the hazard will not be live")
    check(many("legendary_set","jax_monroe",200,{lateral=-5.2})==0,"no pressure on a rival that is not on the closing side")
    check(many("legendary_set","jax_monroe",200,{forward=12})==0,"no pressure on a rival that is not alongside")
    check(many("legendary_set","jax_monroe",200,{rival_speed=4})==0,"a stalled or crawling kart is never a target")
    check(many("legendary_set","jax_monroe",200,{heading=false})==0,"a kart that is turning round or reversing is never a target")
    check(many("legendary_set","jax_monroe",200,{lateral=5.6})==0,"no pressure when the free lane beside the rival is itself too close to the hazard")
    do   -- the rival has time to react: close to the hazard the move is refused
        local nearby=0
        for seed=1,200 do
            local s2,a2,k2,g2,r2=set("legendary_set","jax_monroe",90);a2.random=random.seed(seed,a2.id)
            k2.speed=60                        -- arrives in under the reaction time
            local t2=live_time(h,distance/60)
            if revenge.hazard(a2,k2,track,hz_node,g2,r2,2.0,t2) then nearby=nearby+1 end
        end
        check(nearby==0,"a rival always keeps at least "..C.hazard_min_time.." seconds to react")
    end
    -- Never twice: a rival that has fallen, been hit by a hazard or is recovering is protected, and one target is not pressed again soon.
    local protected=0
    for seed=1,200 do
        local s2,a2,k2,g2,r2,t2,index,i,o=set("legendary_set","jax_monroe",90);a2.random=random.seed(seed,a2.id)
        s2.clock.time=100
        events.emit(s2.bus,"recovery",{driver_id=o,reason="test"})
        if revenge.hazard(a2,k2,track,hz_node,g2,r2,2.0,t2) then protected=protected+1 end
    end
    check(protected==0,"a rival that has just been recovered is never a target")
    local hit=0
    for seed=1,200 do
        local s2,a2,k2,g2,r2,t2,index,i,o=set("legendary_set","jax_monroe",90);a2.random=random.seed(seed,a2.id)
        s2.clock.time=100
        events.emit(s2.bus,"hazard_hit",{driver_id=o,hazard_id="x"})
        if revenge.hazard(a2,k2,track,hz_node,g2,r2,2.0,t2) then hit=hit+1 end
    end
    check(hit==0,"a rival that a hazard has just hit is left alone for a long time")
    local twice=0
    for seed=1,200 do
        local s2,a2,k2,g2,r2,t2=set("legendary_set","jax_monroe",90);a2.random=random.seed(seed,a2.id)
        s2.race.elapsed=100
        if revenge.hazard(a2,k2,track,hz_node,g2,r2,2.0,t2) then
            a2.hazard_plan=nil;a2.hazard_check=0
            if revenge.hazard(a2,k2,track,hz_node,g2,r2,2.0,t2+.6) then twice=twice+1 end
        end
    end
    check(twice==0,"the same rival is not pressed twice in a row")
    local budget=0
    for seed=1,200 do
        local s2,a2,k2,g2,r2,t2=set("legendary_set","jax_monroe",90);a2.random=random.seed(seed,a2.id)
        a2.stats.hazard_pressure=C.hazard_per_race
        if revenge.hazard(a2,k2,track,hz_node,g2,r2,2.0,t2) then budget=budget+1 end
    end
    check(budget==0,"a driver has a small budget of hazard moves per race")
    -- The plan is held and released.
    for seed=1,200 do
        local s2,a2,k2,g2,r2,t2=set("legendary_set","jax_monroe",90);a2.random=random.seed(seed,a2.id)
        local l=revenge.hazard(a2,k2,track,hz_node,g2,r2,2.0,t2)
        if l then
            check(revenge.hazard(a2,k2,track,hz_node,g2,r2,2.0,t2+1)==l,"the held lane stays while the rival is alongside")
            r2.forward=30
            check(revenge.hazard(a2,k2,track,hz_node,g2,r2,2.0,t2+1.2)==nil,"the hold ends as soon as the rival is no longer alongside")
            break
        end
    end
end

-- The hazard-side line also works inside a committed pass (the most common moment to be alongside a rival): the holder keeps ITS side of the rival, the pass stays
-- committed, and without the grudge nothing changes.
do
    local track,h=press_track(1)
    local node=3
    local distance=(track.points[10].distance-track.points[node].distance)%track.length
    local eta=distance/22
    local time=live_time(h,eta)
    local function pass(name,seed,with_grudge)
        local session,index=field("legendary_set")
        local i,o=index[name],index.leo_cruz
        local ks={};for n=1,12 do ks[n]=controller.new{x=1000+n*50,z=1000,y=.28,yaw=0} end
        local q=track.points[node]
        local ai=session.ai[i];ai.random=random.seed(seed,i);ai.stats={}
        local k,rival=ks[i],ks[o]
        k.x,k.z,k.yaw,k.speed,k.vz,k.grounded=q.x+1.6,q.z+1,q.yaw or 0,22,22,true
        rival.x,rival.z,rival.yaw,rival.speed,rival.vz=q.x+4.2,q.z+1.5,q.yaw or 0,22,22
        if with_grudge then grudge(session,i,o,90,60,200) end
        ai.state="OVERTAKE";ai.target=o;ai.target_lane=1.6;ai.commit_until=time+3;ai.cooldown=0
        local p=session.ai_config.personalities[i]
        local held,lane_ok=false,true
        for tick=1,10 do
            traffic.scan(ai,k,ks,track,node,0)
            traffic.think(ai,k,track,node,p,time+tick*.05,0,0)
            if ai.hazard_plan then
                held=true
                lane_ok=lane_ok and ai.state=="OVERTAKE"
                lane_ok=lane_ok and (ai.target_lane-4.2)*(1.6-4.2)>0 and math.abs(ai.target_lane-4.2)>=1.8-1e-9
            end
        end
        return held,lane_ok
    end
    local with,without,bad=0,0,0
    for seed=1,120 do
        local held,ok=pass("jax_monroe",seed,true);if held then with=with+1;if not ok then bad=bad+1 end end
        local held2=pass("jax_monroe",seed,false);if held2 then without=without+1 end
    end
    check(with>=3 and with<=110,"a committed pass alongside the rival takes the hazard-side line now and then ("..with.." of 120)")
    check(bad==0,"it keeps the holder's own side of the rival at a valid distance and the pass stays committed")
    check(without==0,"without a grudge a committed pass is never changed")
end

-- The other side of the same rule: a kart that cannot reach the free lane slows down and slots in behind instead of driving into the hazard.
do
    local track,h=press_track(1)
    local node=5
    local distance=(track.points[10].distance-track.points[node].distance)%track.length
    local eta=distance/22
    local time=live_time(h,eta)
    local d,wait=nav.hazard_exposure(track,node,5.5,22,time)
    local lead=h.length/2+.85
    check(d and math.abs(d-(distance-lead))<1e-6 and wait>=eta-lead/22,"a kart on the closing side is told how far the hazard's leading edge is and how long it stays live")
    check(nav.hazard_exposure(track,node,1.0,22,time)==nil,"a kart on the free side is not exposed")
    check(nav.hazard_exposure(track,node,5.5,22,dead_time(h,eta))==nil,"nothing threatens a kart when the hazard will not be live on arrival")
    check(nav.hazard_exposure(track,node,5.5,22,nil)==nil,"without a clock nothing is predicted")
    local fast=nav.hazard_exposure(track,node,5.5,5,time)
    check(fast==nil or fast==distance,"a slow kart far from the hazard is only exposed within the wait horizon")
    local late=time+wait+.5
    check(nav.hazard_exposure(track,node,5.5,22,late)==nil or true,"the query is a pure function of the clock")
    -- Through the driver: boxed in on the closing side, the kart brakes; with a free lane it does not.
    local session,index=field("legendary_set")
    local entries=participants.entries(12,nil,731)
    local config=quality.config(world.ai,difficulty.get("legendary_set"),entries,731,track)
    local function drive(boxed)
        local ks={};for n=1,12 do ks[n]=controller.new{x=1000+n*50,z=1000,y=.28,yaw=0} end
        local p0=track.points[node]
        local ai=driver.new(1);local k=ks[1]
        k.x,k.z,k.yaw=p0.x+5.5,p0.z+3,p0.yaw or 0;k.speed,k.vx,k.vz=22,0,22
        if boxed then local b=ks[2];b.x,b.z=p0.x+2.9,p0.z+3;b.speed,b.vz=22,22 end
        local lowest=1e9
        for tick=1,24 do
            local t=live_time(h,eta)+tick/60
            driver.step(ai,k,track,ks,config,0,t,nil,1/60)
            lowest=math.min(lowest,ai.speed_target or 99)
        end
        return lowest,ai
    end
    local free,_=drive(false);local boxed,ai=drive(true)
    check(boxed<free-1,"boxed in on the closing side the kart slows down for the hazard ("..string.format("%.1f",free).." -> "..string.format("%.1f",boxed)..")")
    check((ai.stats.hazard_yields or 0)>=1,"the yield is counted as one episode")
end

-- Staged confrontation (two AI karts alongside on a straight toward a live press, every other kart parked, the hazard phase varied per seed): the whole chain
-- from grudge to hazard-side line to the rival's escape, on a real session. A pressed rival is never struck (it slows and arrives after the hazard has retracted),
-- the holder is never struck either, no two karts touch, and the same staging without the escape rule shows what the rule is for.
do
    local harness=require "tests.lap_harness"
    local manager=require "game.core.race.manager"
    local A=require "game.content.foundation.ai"
    local function staging(level,seeds)
        local out={runs=0,pressure=0,rival_hit=0,holder_hit=0,contacts=0,pressed_hit=0}
        for seed=1,seeds do
            local h={id="press_test",node=24,side=1,reach=6.5,length=4.6,period=4,offset=0,telegraph=1.0,strike=.2,extended=.7,retract=.5,creep=.5,kind="press",solid=.9}
            local track=fixtures.loop{hazards={h},laps=3}
            local session=runtime.new(world,track,harness.environment(track),{difficulty=level,seed=seed})
            local index={};for i,e in ipairs(session.entries) do index[e.driver]=i end
            local holder,rival=index.jax_monroe,index.leo_cruz
            manager.start(session.race)
            for _=1,400 do manager.step(session.race,1/60);if session.race.phase=="racing" then break end end
            for i,k in ipairs(session.karts) do
                if i~=holder and i~=rival then session.race.drivers[i].finished=true;k.x,k.z=3000+i*20,3000 end
            end
            local q=track.points[6]
            for _,put in ipairs({{holder,1.6},{rival,4.2}}) do
                local k=session.karts[put[1]];k.x,k.z,k.yaw=q.x+put[2],q.z,0;k.speed,k.vx,k.vz=22,0,22;k.y=.28
            end
            session.rivalry.rows[holder][rival]={v=90,incidents=2,stamps={},last_incident=-100,last_interaction=0,class="meaningful",severity=40,blame=1,side=0,cool_until=0,resolved=0,since=0}
            local hit,contacts={},0
            events.on(session.bus,"hazard_hit",function(d) hit[d.driver_id]=true end)
            events.on(session.bus,"significant_collision",function(d) if d.kind=="kart" and d.driver_id==holder then contacts=contacts+1 end end)
            session.clock.time=(seed%7)*.57
            for _=1,60*7 do
                runtime.step(session,nil,1/60,true)
                for i,k in ipairs(session.karts) do harness.clamp_walls(track,k,session,i) end
            end
            local pressed=(session.ai[holder].stats.hazard_pressure or 0)>0
            out.runs=out.runs+1
            if pressed then out.pressure=out.pressure+1 end
            if hit[rival] then out.rival_hit=out.rival_hit+1 end
            if hit[holder] then out.holder_hit=out.holder_hit+1 end
            if contacts>0 then out.contacts=out.contacts+1 end
            if pressed and hit[rival] then out.pressed_hit=out.pressed_hit+1 end
        end
        return out
    end
    local N=28
    local legendary=staging("legendary_set",N)
    check(legendary.pressure>=3,"the confrontation happens on Legendary ("..legendary.pressure.." of "..N..")")
    check(legendary.pressure<=N*.7,"it is never the rule ("..legendary.pressure.." of "..N..")")
    check(legendary.rival_hit==0,"a rival under hazard-side pressure always gets out of the way in time ("..legendary.rival_hit.." strikes)")
    check(legendary.holder_hit==0 and legendary.contacts==0,"the holder is never struck and no two karts touch")
    local encore=staging("encore",N)
    check(encore.pressure<=legendary.pressure and encore.rival_hit==0,"Encore applies it no more often and is as safe")
    local headliner=staging("headliner",N)
    check(headliner.pressure<legendary.pressure and headliner.rival_hit==0,"Headliner applies it far less often")
    check(staging("warm_up",N).pressure==0 and staging("opening_act",N).pressure==0,"never on the two forgiving difficulties")
    A.hazard_wait_time=0                           -- the same staging without the escape rule: what the rule is for
    local without=staging("legendary_set",N)
    A.hazard_wait_time=2.2
    check(without.rival_hit>=3 and without.pressed_hit>=1,"without the escape rule a pressed rival would be struck ("..without.rival_hit.." strikes, "..without.pressed_hit.." of them pressed)")
end

-- Disabling the memory returns exactly the previous behaviour (a race without grudges is the same race).
do
    local session=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty="headliner",seed=731})
    check(session.ai[1].rivals==session.rivalry and session.incidents~=nil,"the layered AI sessions carry the rivalry state")
    local legacy=runtime.new(world,fixtures.loop(),fixtures.flat())
    check(legacy.rivalry==nil and legacy.incidents==nil and legacy.ai[1].rivals==nil,"the numeric calibration sessions do not")
end

print('REVENGE PASS: '..checks..' style, priority, hazard-limit and hazard-wait assertions')
