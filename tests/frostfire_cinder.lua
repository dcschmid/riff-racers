-- FROSTFIRE RUN, CINDER DRIFTS (Sprint 6 F05-T12, hazard H4, the end of the track's danger sequence): the wind lays hot ash over the outside of the basalt bend after the leap (two grates with cue `cinder`). The ash takes side hold and
-- nothing else: a kart that corners in it runs wide, a kart that drifts in it charges twice as fast. This file proves the rules on the race clock, the free line, the landing before it, and the whole sequence H1 to H4 for many
-- reproducible timings; the real-engine runs are in the task report.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local query=require 'game.core.track.query'
local gimmicks=require 'game.core.track.gimmicks'
local zones=require 'game.core.track.zones'
local navigation=require 'game.core.ai.navigation'
local tuning=require 'game.core.kart.tuning'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.frostfire_run.track'
local life=require 'game.worlds.metal.frostfire_run.life'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local points=track.points
local BEAT=60/require('game.worlds.metal.frostfire_run.overlay').music.bpm
local drifts={}
for _,h in ipairs(track.timed_hazards) do if h.cue=='cinder' then drifts[#drifts+1]=h end end
local A,B=drifts[1],drifts[2]
local P=A.period
local function road(h) local p=points[h.node]; return (p.width or track.width)/2 end
local function wall(h) local p=points[h.node]; return road(h)+(p.shoulder or track.shoulder)-.25 end
local MARGIN=tuning.radius*.5          -- how far the middle of a kart may lie outside a field and still be on it (gimmicks.on_floor)
local at={[1]=0}
for n=2,#points do at[n]=at[n-1]+math.sqrt((points[n].x-points[n-1].x)^2+(points[n].z-points[n-1].z)^2) end

-- 1. The data: two fields on the outside of one bend, one behaviour, side hold only
check(#drifts==2 and A.id=='cinder_drift_1' and B.id=='cinder_drift_2','two drifts')
for _,h in ipairs(drifts) do
    check(h.kind=='grate' and not h.route and not h.push and not h.carry and not h.penalty and not h.brittle,h.id..': a surface, no push and no hit')
    check(h.grip<1 and h.lat and h.charge==2 and h.traction==1 and not h.speed and not h.steer,h.id..' takes side hold only and pays a drift')
    local a,b,c=points[h.node-3],points[h.node],points[h.node+3]
    local cross=(b.z-a.z)*(c.x-b.x)-(b.x-a.x)*(c.z-b.z)
    check(cross>0 and h.side==-1,h.id..' lies on the outside of the left bend')
    check(math.abs(P/BEAT-12)<.01 and h.period==P and h.offset==A.offset and h.telegraph>=4*BEAT-.01,h.id..' runs twelve beats with four beats of warning, both on one beat')
    check(2*road(h)-(h.reach-(wall(h)-road(h)))>=12,h.id..' leaves 12 m of road free, always')
    check(wall(h)-h.creep>=road(h)+MARGIN,h.id..': the warning stays on the shoulder')
end
check(B.silent and not A.silent,'one gust, one voice')
for _,h in ipairs(track.timed_hazards) do if h.cue~='cinder' then check(math.abs(h.period-P)>.01 or h.route,h.id..' has another cycle than the drifts') end end

-- 2. The clock: rest, warning, sweep, ash on the road, gone
do
    local order,live={},0
    for i=0,math.floor(P/.01) do
        local t=A.offset+i*.01; local stage=gimmicks.stage(A,t)
        if order[#order]~=stage then order[#order+1]=stage end
        if gimmicks.extent(A,t)>0 then live=live+.01; check(stage~='idle' and stage~='telegraph','live only after the warning') end
        check((gimmicks.extent(A,t)>0)==(gimmicks.extent(B,t)>0),'both fields lie down and go together')
    end
    check(table.concat(order,' '):find('idle telegraph strike extended retract',1,true)==1,'it runs through its stages')
    check(live>=1.2 and live<=2 and P-live-A.telegraph>=1.2,string.format('the ash lies for %.2f s and rests',live))
end

-- 3. The mechanic in the real session: grip, side hold and charge while it lies there, nothing else and nobody else
local env=harness.environment(track)
local s=runtime.new(world,track,env)
manager.start(s.race); manager.step(s.race,3.1)
local got=0
events.on(s.bus,'grate_enter',function(d) if d.cue=='cinder' then got=got+1 end end)
local function put(id,h,lateral,air)
    local k,p=s.karts[id],points[h.node]
    k.x,k.z=p.x+math.cos(p.yaw)*lateral,p.z-math.sin(p.yaw)*lateral; k.y=p.y+(air and 3 or .28); k.grounded=not air; k.yaw=p.yaw
    k.vx,k.vz,k.speed=math.sin(p.yaw)*25,math.cos(p.yaw)*25,25
    k.grip_scale,k.traction_scale,k.speed_scale,k.yaw_scale,k.charge_scale,k.lat_limit=1,1,1,1,1,nil
    return k
end
local function live_at(h) return h.offset+3*P-h.retract-.5 end
for _,h in ipairs(drifts) do
    s.clock.time=live_at(h)
    local edge=-(wall(h)-h.reach)
    local k=put(1,h,edge-1); local x,z=k.x,k.z; zones.grates(s,1,1/60)
    check(k.grip_scale==h.grip and k.lat_limit==h.lat and k.charge_scale==2,h.id..' takes side hold and pays a drift')
    check(k.traction_scale==1 and k.speed_scale==1 and k.yaw_scale==1 and k.speed==25 and k.x==x and k.z==z,h.id..': no drag, no push')
    k=put(1,h,edge+MARGIN+.05); zones.grates(s,1,1/60); check(k.grip_scale==1 and not k.lat_limit,h.id..': the road beside it is untouched')
    k=put(1,h,edge-1,true); zones.grates(s,1,1/60); check(k.grip_scale==1,h.id..': a kart in the air does not feel it')
    for i=0,19 do s.clock.time=h.offset+4*P+(P-h.strike-h.extended-h.retract)*i/20; k=put(1,h,edge-1); zones.grates(s,1,1/60); check(k.grip_scale==1 and not k.lat_limit,h.id..' does nothing while it rests or warns') end
end
check(got==2,'one event a crossing, with its cue ('..got..')')

-- 4. The landing of the leap: no way leads from the air into the ash. The ground between is long enough to see the whole warning and to change the side
local leap; for _,r in ipairs(track.shortcuts) do if r.id=='hellfire_leap' then leap=r end end
local touch=leap.points[#leap.points]; local p=points[A.node]
local after=math.sqrt((p.x-touch.x)^2+(p.z-touch.z)^2)-A.length/2-MARGIN
check(after>=50,string.format('%.0f m of road between the leap and the ash',after))
check(after/34>=1.4,'even at 34 m/s more than 1.4 s on the wheels')
-- the widest way out: from the barrier to the free side at 4 m/s sideways takes less than that ground at 25 m/s
check((A.reach-(wall(A)-road(A))+MARGIN)/4<=after/25+A.telegraph,'who lands on the outside has the time to leave it')
-- one of the two at most: the ground between them takes about half a cycle
do
    local gap=at[B.node]-at[A.node]; local both,met=0,0
    for _,v in ipairs({16,18,20,22,24,25,26,28,30,32}) do for i=0,199 do
        local T=10*P+P*i/200; local a,b=false,false
        for m=-(A.length/2+MARGIN),A.length/2+MARGIN,.5 do
            if gimmicks.extent(A,T+m/v)>0 then a=true end
            if gimmicks.extent(B,T+(gap+m)/v)>0 then b=true end
        end
        if a or b then met=met+1 end
        if a and b and v>=20 and v<=30 then both=both+1 end
    end end
    check(met>200 and both/1400<=.12,string.format('a kart that stays outside at 20 to 30 m/s meets both drifts in %.0f %% of the arrivals',100*both/1400))
end

-- 5. THE WHOLE SEQUENCE, H1 to H4 with the steam vents: every family of hazards is moved by a reproducible draw of whole beats, karts of different pace start at different moments, alone and beside traffic
-- that never gives way. A kart must always find a way that touches no live field: the search below moves over the lanes of the road at most 4 m/s sideways (a kart at 25 m/s that turns its nose by 9 degrees).
local FAMILY={icefall=1,thermal=2,steam=3,cinder=4}
local fields={}
for _,h in ipairs(track.timed_hazards) do if not h.route then fields[#fields+1]={h=h,f=assert(FAMILY[h.cue],h.id),s=at[h.node],half=h.length/2+MARGIN} end end
local function draw(seed,f,n) return ((seed*7919+f*104729)*48271%2147483647)%n end
local STEP,LANE,SIDEWAYS=2,.5,4
local function drive(seed,v,start,traffic)
    local first,last=at[fields[1].h.node]-60,at[205]+90
    local open={}
    for i=-17,17 do open[i]=math.abs(i*LANE)<=8.2 end
    local move=math.max(1,math.floor(SIDEWAYS/v*STEP/LANE+.5)); local worst=99
    local budget=0
    for m=first,last,STEP do
        local t=start+(m-first)/v
        budget=budget+SIDEWAYS/v*STEP/LANE; local reachable=math.floor(budget); budget=budget-reachable
        local nxt={}
        local half=8.5
        for i=-17,17 do if open[i] then for d=-reachable,reachable do if math.abs((i+d)*LANE)<=half then nxt[i+d]=true end end end end
        for _,q in ipairs(fields) do
            if math.abs(m-q.s)<=q.half+STEP/2 then
                local h=q.h; local shift=draw(seed,q.f,math.floor(h.period/BEAT+.5))*BEAT
                if gimmicks.extent(h,t-shift)>0 then
                    local e=wall(h)-h.reach-MARGIN
                    for i=-17,17 do if nxt[i] and h.side*i*LANE>e then nxt[i]=nil end end
                end
            end
        end
        for k=1,traffic do          -- another kart drives beside this one and holds a lane drawn from the seed, a new one every 200 m; this kart can neither pass through it nor push it away
            local c=draw(seed*37+math.floor((m-first)/200),10+k,29)*.5-7
            for i=-17,17 do if nxt[i] and math.abs(i*LANE-c)<2*tuning.radius then nxt[i]=nil end end
        end
        local n=0; for i=-17,17 do if nxt[i] then n=n+1 end end
        if n==0 then return nil,m end
        worst=math.min(worst,n*LANE); open=nxt
    end
    return worst
end
do
    local runs,least=0,99
    local beside={0,0}
    for seed=0,59 do for _,v in ipairs({18,22,25,30,34}) do for i=0,2 do
        -- alone, or behind the others: there must be a way, with room to spare
        local worst,where=drive(seed,v,30+i*1.7,0)
        check(worst,string.format('timing seed %d, %d m/s, start %d: no way through at %d m',seed,v,i,where or 0))
        runs=runs+1; least=math.min(least,worst)
        -- side by side with one or two karts that never give way: usually there is still a way; where there is none a kart lifts and drives the free way of above behind them
        for karts=1,2 do if drive(seed,v,30+i*1.7,karts) then beside[karts]=beside[karts]+1 end end
    end end end
    check(runs==900 and least>=2,string.format('the sequence of all hazards is passable in %d runs, the narrowest choice is %.1f m',runs,least))
    check(beside[1]/runs>=.5,string.format('beside one kart that never gives way %.0f %% get through without lifting, beside two %.0f %%',100*beside[1]/runs,100*beside[2]/runs))
    print(string.format('sequence H1-H4: %d of %d timings passable, narrowest choice %.1f m; side by side without lifting: one kart %.0f %%, two karts %.0f %%',runs,runs,least,100*beside[1]/runs,100*beside[2]/runs))
end

-- 6. The AI goes round the ash that will lie there when it arrives and keeps its line otherwise
do
    local away=0
    for i=0,99 do
        local t=20*P+P*i/100
        local lane=navigation.hazard_lane(track,A.node-4,-6,25,t)
        if lane>-6 then away=away+1 end
        local free=navigation.hazard_lane(track,A.node-4,1,25,t)
        check(lane==-6 or lane>-(wall(A)-A.reach)+MARGIN,'who changes, changes to the free road')
        check(free>=1 and free<=2.2,'a kart on the free road stays there')
    end
    check(away>20,'an AI kart on the outside goes round the ash ('..away..' of 100)')
end

-- 7. What a driver sees: per field a drift that grows out of the barrier, settles and is gone, a gust and a beacon, all on the clock of their own hazard
for _,h in ipairs(drifts) do
    local parts={}
    for _,e in ipairs(life) do local a=e.environment_animation; if a and a.hazard==h.id then parts[e.id:sub(#h.id+2)]=a end end
    check(parts.drift and parts.drift.grow and parts.drift.hide and parts.drift.settle,h.id..': the ash grows, thins out and leaves nothing behind')
    check(parts.gust and parts.gust.steam and parts.beacon and parts.beacon.lamp,h.id..': gust and beacon')
end
print('FROSTFIRE CINDER PASS: '..checks..' checks')
