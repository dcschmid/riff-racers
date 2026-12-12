-- Group reactions of the crowd (Sprint 3, AP-17; game/core/environment/crowd.lua, applied by game/core/environment/life.lua): the crowd blocks of a track answer the start, the last lap, the flag, a pass of a human kart
-- and a landing by GROUP: areas (tribunes), a wave with a speed, a fixed delay and strength per block, priorities, a cooldown and a limit of areas that react at once. Against the REAL crowd module, the REAL profiles
-- (game/content/foundation/vfx.json), the REAL crowd blocks of the five tracks and the REAL life.step. Nothing here is a beat and nothing reads the music clock.
--   python3 tools/validation/run_lua.py tests/vfx_crowd.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number",(why or "")..": a number is missing ("..tostring(a).." / "..tostring(b)..")");assert(math.abs(a-b)<=(eps or 1e-6),(why or "").." ("..a.." vs "..b..")") end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end,quat_rotation_z=function(a) return quat(0,a) end,
    quat=function() return quat(0,0) end}
msg={url=function(_,id) return id end,post=function() end}
local positions={}
go={set_position=function(p,id) if type(id)=="table" then id.pos=p end end,set=function() end,set_rotation=function() end,set_scale=function() end,set_parent=function() end}
factory={create=function(url,pos) local o={url=url,x=pos.x,y=pos.y,z=pos.z};return o end}
particlefx={play=function() end,stop=function() end,set_constant=function() end}
local tier={prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,crowd=1,crowd_rate=60,deco=1,storm=1}
package.loaded["game.render.quality"]={current=function() return tier end}
local prefs={}
package.loaded["game.core.preferences.runtime"]={get=function(key) return prefs[key]==true end}
package.loaded["game.core.audio.presentation"]=nil
local data=require "game.content.foundation.vfx"
local crowd=require "game.core.environment.crowd"
local cheer=require "game.core.environment.cheer"
local life=require "game.core.environment.life"
local presentation=require "game.core.audio.presentation"
local catalog=require "game.content.catalog"
local IDS={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
local WORLD={iron_chorus="game.worlds.metal.life",razorline_riot="game.worlds.metal.razorline_riot.life",cathedral_of_ash="game.worlds.metal.cathedral_of_ash.life",
    machine_reign="game.worlds.metal.machine_reign.life",frostfire_run="game.worlds.metal.frostfire_run.life"}
local function crowd_items(id)
    local items={}
    for _,e in ipairs(require(WORLD[id])) do
        if life.class(e.asset)=="crowd" then items[#items+1]={class="crowd",config=e,hidden=false} end
    end
    return items
end
local function jumpers(items) local n=0 for _,it in ipairs(items) do if it.config.environment_animation.type=="oscillate" then n=n+1 end end return n end
local function dist(ax,az,bx,bz) return math.sqrt((ax-bx)^2+(az-bz)^2) end

-- 1. The data: every track has a profile; the numbers are in the intended room; the priorities rank the events; no tempo, no beat; the swell of AP-12/13 no longer carries a crowd gain.
local KINDS={"go","final_lap","finish","pass","landing"}
for _,id in ipairs(IDS) do
    local p=data.tracks[id].atmosphere.crowd
    check(p~=nil,id..": a crowd profile")
    check(p.range>=200 and p.range<=300 and p.speed>=60 and p.speed<=200 and p.max_delay>=.6 and p.max_delay<=2 and p.jitter>=.2 and p.jitter<=.8 and p.amp_jitter>=.05 and p.amp_jitter<=.3,id..": range (the visible distance: life.lua shows props to 280 m), wave speed, its delay cap and the spread in the intended room")
    check(p.hop>=.2 and p.hop<=.8 and p.hop_rate>=1.2 and p.hop_rate<=3,id..": the hop is a jump of a few tens of centimetres at a few jumps a second")
    check(p.attack>=.1 and p.attack<=.4 and p.max_areas>=2 and p.max_areas<=6 and p.area_gap>=30 and p.area_gap<=70 and p.calm>0 and p.calm<1,id..": attack, limit of areas, tribune gap and calm factor are sane")
    check(p.pass_after>=5 and p.pass_hold>=.3 and p.pass_distance>=15 and p.pass_distance<=50 and p.landing_air>=.3,id..": the pass and landing detection are conservative")
    for _,k in ipairs(KINDS) do
        local e=p.events[k]
        check(e and e.gain>0 and e.gain<=1.3 and e.radius>=60 and e.radius<=300 and e.hold>=.4 and e.hold<=2.5 and e.decay>=.8 and e.decay<=3 and e.cooldown>=4,id..": the "..k.." reaction is in the intended room")
    end
    local e=p.events
    check(e.finish.priority>e.landing.priority and e.landing.priority>e.go.priority and e.go.priority>=e.pass.priority and e.pass.priority>e.final_lap.priority,id..": the flag outranks a landing, the start and a pass, the last lap is the smallest")
    check(e.finish.gain>=e.go.gain and e.go.gain>=e.final_lap.gain,id..": the flag is the biggest reaction")
    local text=""
    for k,v in pairs(p) do if k~="events" then text=text..k end end
    check(not text:find("bpm") and not text:find("beat") and not text:find("tempo") and not text:find("music"),id..": the profile names no tempo")
end
check(data.tracks.cathedral_of_ash.atmosphere.crowd.events.finish.gain<data.tracks.iron_chorus.atmosphere.crowd.events.finish.gain,"the cathedral's crowds jump higher by themselves: a smaller gain")
check(data.tracks.iron_chorus.atmosphere.cheer.crowd==nil and data.tracks.razorline_riot.atmosphere.cheer.crowd==nil,"the swell carries no crowd gain any more")
check(data.tracks.default.atmosphere==nil,"no crowd profile on the default entry")

-- 2. Areas: every block is in exactly one area; the tribunes are what the track data puts together (measured, pinned).
-- (Iron Chorus: all eleven blocks stand in ONE row, 16.4 m apart, a 164 m tribune beside the start straight)
-- (the cathedral has 19 crowd entries, four of them native `sweep` terraces that nothing can lift: 15 blocks)
local AREAS={iron_chorus={entries=19,blocks=19,areas=7},razorline_riot={entries=4,blocks=4,areas=3},cathedral_of_ash={entries=19,blocks=15,areas=7},machine_reign={entries=10,blocks=10,areas=6},frostfire_run={entries=14,blocks=14,areas=12}}
local states={}
for _,id in ipairs(IDS) do
    local items=crowd_items(id)
    local st=crowd.new(items)
    states[id]=st
    local track=require(catalog.track(id).runtime_module)
    -- one step makes the areas (the profile gives the gap)
    local s={track=track,race={phase="countdown",drivers={},paused=false,elapsed=0},karts={{x=1e5,z=1e5}},humans=nil}
    crowd.step(st,s,1/60,0)
    local n,seen=0,{}
    for _,a in ipairs(st.areas) do
        for _,b in ipairs(a.blocks) do
            n=n+1
            check(not seen[b],id..": a block is in one area only");seen[b]=true
            check(b.area==a,id..": a block knows its area")
        end
    end
    local want=AREAS[id]
    check(#items==want.entries and n==jumpers(items) and #st.blocks==n,id..": the crowd entries that jump are the blocks ("..n.." of "..#items..")")
    check(n==want.blocks and #st.areas==want.areas,id..": "..n.." blocks in "..#st.areas.." areas (pinned: "..want.blocks.." in "..want.areas..")")
end

-- 3. Determinism and spread: the fixed delay and strength of a block are a hash of its id: the same every time, different between blocks.
do
    local a=crowd.new(crowd_items("iron_chorus"))
    local b=crowd.new(crowd_items("iron_chorus"))
    local lo,hi=1,0
    for i,bl in ipairs(a.blocks) do
        close(bl.j1,b.blocks[i].j1,0,"the same block, the same delay");close(bl.j2,b.blocks[i].j2,0,"and strength")
        check(bl.j1>=0 and bl.j1<1 and bl.j2>=0 and bl.j2<1 and bl.j3>=0 and bl.j3<1,"in 0..1")
        lo,hi=math.min(lo,bl.j1),math.max(hi,bl.j1)
    end
    check(hi-lo>.4,"the delays of eleven blocks are spread over most of the range ("..string.format("%.2f",hi-lo)..")")
end

-- 2b. The real grids and the real start lines: the start and the flag reach a tribune on EVERY track (measured: the nearest crowd block is 27 m (Cathedral) to 252 m (Iron Chorus) from the grid; a radius of
--     130 m would have left three of the five tracks without any reaction at the start and the flag).
do
    for _,id in ipairs(IDS) do
        local track=require(catalog.track(id).runtime_module)
        local items=crowd_items(id)
        local function at(node) local pt=track.points[node];return pt.x,pt.z end
        for _,where in ipairs({{"the first grid slot",track.spawns[1].node},{"the last grid slot",track.spawns[#track.spawns].node},{"the start line",1}}) do
            local x,z=at(where[2])
            local st=crowd.new(items)
            local drivers={}
            for i=1,12 do drivers[i]={position=i,laps=0,finished=false} end
            local s={track=track,race={phase="racing",go_serial=1,elapsed=0,paused=false,drivers=drivers},humans={{entrant_id=1}},karts={{x=x,z=z,y=0,grounded=true}}}
            local n=0
            crowd.log=function(kind,xx,zz,count) n=n+count end
            crowd.step(st,s,1/60,0)
            crowd.log=nil
            check(n>=1,id..": the start reaches a tribune from "..where[1].." ("..n.." blocks)")
            local f=crowd.new(items)
            s.race.go_serial=nil
            crowd.step(f,s,1/60,0)
            s.race.drivers[1].finished=true
            local m=0
            crowd.log=function(kind,xx,zz,count) m=m+count end
            crowd.step(f,s,1/60,1)
            crowd.log=nil
            if where[2]==1 then check(m>=1,id..": the flag at the line reaches a tribune ("..m.." blocks)") end
        end
    end
end

-- helper: a session for a track with a human kart 1 somewhere
local function session_for(id,x,z)
    local track=require(catalog.track(id).runtime_module)
    local drivers={}
    for i=1,12 do drivers[i]={position=i,laps=0,finished=false} end
    local karts={}
    for i=1,12 do karts[i]={x=x+i*8,z=z,y=0,grounded=true,pit=nil} end
    karts[1].x=x;karts[1].z=z
    return {track=track,race={phase="racing",go_serial=nil,elapsed=20,paused=false,drivers=drivers},humans={{entrant_id=1}},karts=karts,section="chorus"},drivers
end
local function boosts(st,items,now) local out={} for i,it in ipairs(items) do out[i]=crowd.boost(st,it,now) end return out end
local function spread(list) local lo,hi=1e9,-1e9 for _,v in ipairs(list) do lo=math.min(lo,v);hi=math.max(hi,v) end return hi-lo end

-- 4. The start: the blocks near the grid react, each with its own start and strength; the blocks far away do not; the wave runs away from the grid.
do
    local id="iron_chorus"
    local items=crowd_items(id)
    local st=crowd.new(items)
    local p=data.tracks[id].atmosphere.crowd
    local b1=items[1].config.position
    local s=session_for(id,b1[1]+10,b1[3])
    s.race.go_serial=7
    local logged={}
    crowd.log=function(kind,x,z,n,a) logged[#logged+1]={kind=kind,n=n,a=a} end
    crowd.step(st,s,1/60,10)
    crowd.log=nil
    check(#logged==1 and logged[1].kind=="go" and logged[1].n>=6,"the start reaches the tribune near the grid ("..(logged[1] and logged[1].n or 0).." blocks)")
    local n_go=logged[1].n
    -- start times and peaks: spread
    local starts,peaks={},{}
    for _,b in ipairs(st.blocks) do if b.r then starts[#starts+1]=b.r.t0;peaks[#peaks+1]=b.r.peak end end
    check(#starts>=6,"blocks reacting")
    check(spread(starts)>=.15,"the blocks start at different moments ("..string.format("%.2f s",spread(starts))..")")
    check(spread(peaks)>=.05,"and with different strength ("..string.format("%.2f",spread(peaks))..")")
    -- over time the boosts of the blocks are not one curve
    local worst=0
    for t=10,13,.05 do worst=math.max(worst,spread(boosts(st,items,t))) end
    check(worst>=.12,"the reaction is not mechanical: at some moment the blocks differ by "..string.format("%.2f",worst))
    -- the hop: a block jumps UP (never below the ground), no two blocks jump in unison, it is highest where the reaction is, and there is none without a reaction
    do
        local lo,hi=1e9,-1e9
        local worst_unison=0
        for t=10,13,.02 do
            local hops={}
            for i,it in ipairs(items) do
                local m,hop=crowd.boost(st,it,t)
                if hop then
                    check(hop>=0,"a hop is never below the ground")
                    hops[#hops+1]=hop;lo=math.min(lo,hop);hi=math.max(hi,hop)
                else check(m==1,"no hop, no lift") end
            end
            if #hops>=6 then worst_unison=math.max(worst_unison,spread(hops)) end
        end
        check(hi>=.5*p.hop*p.events.go.gain and hi<=p.hop*p.events.go.gain*(1+p.amp_jitter)+1e-9,"the highest hop is of the profile's height ("..string.format("%.2f m",hi)..")")
        check(lo<.02,"a block comes back down to the ground between two hops ("..string.format("%.3f m",lo)..")")
        check(worst_unison>=.15,"the tribune does not jump in unison: at some moment its blocks are "..string.format("%.2f m",worst_unison).." apart in height")
        -- the own rate and phase of a block, independent of its start: two blocks given the SAME start and strength still jump differently
        do
            -- (on a state of its own: the forced reactions must not leak into the checks below)
            local stf=crowd.new(items)
            crowd.step(stf,session_for(id,b1[1]+10,b1[3]),1/60,0)   -- loads the profile's hop (no event: go_serial is nil)
            local a,b=stf.blocks[1],stf.blocks[2]
            a.r={t0=10,peak=.8,attack=.2,hold=5,tau=2,prio=1};b.r={t0=10,peak=.8,attack=.2,hold=5,tau=2,prio=1}
            local apart=0
            for tt=10.4,12.4,.02 do
                local _,ha=crowd.boost(stf,a.item,tt);local _,hb=crowd.boost(stf,b.item,tt)
                apart=math.max(apart,math.abs(ha-hb))
            end
            check(apart>=.1,"two blocks with the same start and strength do not jump in step ("..string.format("%.2f m",apart)..")")
        end
        local _,none=crowd.boost(st,{},10)
        check(none==nil,"an unknown block has no hop")
    end
    -- nobody exceeds the profile: gain times the spread of the strength
    local top=0
    for t=10,14,.05 do for _,v in ipairs(boosts(st,items,t)) do top=math.max(top,v) end end
    check(top<=1+p.events.go.gain*(1+p.amp_jitter)+1e-9,"no block is lifted above the profile's gain and spread ("..string.format("%.2f",top)..")")
    check(top>=1+p.events.go.gain*.5,"the start is clearly seen ("..string.format("%.2f",top)..")")
    -- the wave: the block nearest the grid starts no later than the farthest one (the delay of the distance dominates the spread of the hash: speed 60 m/s, spread .4 s)
    local near,far
    for _,b in ipairs(st.blocks) do
        if b.r then
            local d=dist(b.x,b.z,s.karts[1].x,s.karts[1].z)
            if not near or d<near.d then near={d=d,t=b.r.t0} end
            if not far or d>far.d then far={d=d,t=b.r.t0} end
        end
    end
    check(far.t-10<=p.max_delay+p.jitter+1e-9,"no tribune starts later than max_delay plus its own spread ("..string.format("%.2f s",far.t-10)..")")
    check(far.t>=near.t-p.jitter,"the wave runs away from the grid (nearest "..string.format("%.0f m at %.2f s, farthest %.0f m at %.2f s",near.d,near.t-10,far.d,far.t-10)..")")
    -- it dies away: no reaction is left after the time constants
    do
        local far_future=10+p.events.go.hold+p.attack+p.jitter+8*p.events.go.decay
        for i,it in ipairs(items) do
            local b=st.by_item[it]
            local v=crowd.boost(st,it,far_future)
            close(v,1,1e-9,"back to 1 (block "..i..", reaction "..(b.r and string.format("t0 %.2f hold %.2f tau %.2f",b.r.t0,b.r.hold,b.r.tau) or "none")..")")
        end
    end
    -- a block outside the radius did not react
    for _,b in ipairs(st.blocks) do
        local d=dist(b.x,b.z,s.karts[1].x,s.karts[1].z)
        if d>p.events.go.radius then check(b.r==nil,"a block beyond the radius does not react") end
    end
    -- the second GO of the same race does not repeat; a restart (reset) brings it back
    -- (a fresh state: the checks above read the reactions away)
    s.race.go_serial=nil
    local st0=crowd.new(items);crowd.step(st0,s,1/60,0)
    local again_log={}
    crowd.log=function(kind,x,z,n,a) again_log[#again_log+1]=kind end
    s.race.go_serial=7
    crowd.step(st0,s,1/60,10);crowd.step(st0,s,1/60,10.02);crowd.step(st0,s,1/60,10.04)
    crowd.log=nil
    check(#again_log==1,"the start is cheered once per race ("..#again_log..")")
    local n0=n_go
    crowd.reset(st)
    for _,v in ipairs(boosts(st,items,10.05)) do close(v,1,1e-9,"after a restart: nothing is left") end
    s.race.go_serial=8
    crowd.step(st,s,1/60,50)
    local n2=0 for _,b in ipairs(st.blocks) do if b.r then n2=n2+1 end end
    check(n2==n0,"the new race's start is cheered again, the same way ("..n2.." / "..n0..")")
    local again={}
    for _,b in ipairs(st.blocks) do if b.r then again[#again+1]=b.r.t0-50 end end
    local first={}
    -- the same delays as the first time (the hash is fixed): the sorted start offsets are identical
    local st2=crowd.new(crowd_items(id));local s2=session_for(id,b1[1]+10,b1[3]);s2.race.go_serial=3;crowd.step(st2,s2,1/60,0)
    for _,b in ipairs(st2.blocks) do if b.r then first[#first+1]=b.r.t0 end end
    table.sort(first);table.sort(again)
    for i=1,#first do close(again[i],first[i],1e-9,"a repetition is the same cheer") end
end

-- 5. Priorities and collisions: the flag takes an area over, a lower reaction does not interrupt a higher one, simultaneous events never add up, a cooldown folds a repetition.
do
    local id="iron_chorus"
    local p=data.tracks[id].atmosphere.crowd
    -- one tribune as the fixture: the stage pit blocks (crowd-block-*). Since Sprint 6 I01-T04 the track also has fan groups in six
    -- other areas; a second event would reach those (they are not in cooldown), which is right but not what these checks are about.
    local items={}
    for _,it in ipairs(crowd_items(id)) do if it.config.asset:find("^crowd%-block%-") then items[#items+1]=it end end
    check(#items==11,"the stage pit tribune has its 11 blocks ("..#items..")")
    local b1=items[1].config.position
    local function fresh() local st=crowd.new(items);local s=session_for(id,b1[1]+10,b1[3]);crowd.step(st,s,1/60,0);return st,s end
    local function reacting(st) local n=0 for _,b in ipairs(st.blocks) do if b.r then n=n+1 end end return n end
    -- the flag over the start
    local st,s=fresh()
    crowd.trigger(st,p,"go",s.karts[1].x,s.karts[1].z,5,s.karts[1])
    local peak_go=0 for _,b in ipairs(st.blocks) do if b.r then peak_go=math.max(peak_go,b.r.peak) end end
    local n_fin=crowd.trigger(st,p,"finish",s.karts[1].x,s.karts[1].z,5.5,s.karts[1])
    local peak_fin=0 for _,b in ipairs(st.blocks) do if b.r then peak_fin=math.max(peak_fin,b.r.peak) end end
    check(n_fin>0 and peak_fin>peak_go,"the flag takes the area over while the start still goes on ("..string.format("%.2f > %.2f",peak_fin,peak_go)..")")
    -- a pass during the flag does not interrupt it
    local n_pass=crowd.trigger(st,p,"pass",s.karts[1].x,s.karts[1].z,6,s.karts[1])
    check(n_pass==0,"a pass does not interrupt the flag ("..n_pass..")")
    -- simultaneous events at one place: a landing and a pass: the landing (higher priority) wins, nothing adds
    local st2,s2=fresh()
    crowd.trigger(st2,p,"pass",s2.karts[1].x,s2.karts[1].z,5,s2.karts[1])
    crowd.trigger(st2,p,"landing",s2.karts[1].x,s2.karts[1].z,5,s2.karts[1])
    local top=0
    for t=5,9,.05 do for _,v in ipairs(boosts(st2,items,t)) do top=math.max(top,v) end end
    check(top<=1+p.events.landing.gain*(1+p.amp_jitter)+1e-9,"a landing and a pass at once never add up ("..string.format("%.2f",top)..")")
    -- the cooldown: a second pass within 5 s folds; after the cooldown it counts
    local st3,s3=fresh()
    local a=crowd.trigger(st3,p,"pass",s3.karts[1].x,s3.karts[1].z,5,s3.karts[1])
    crowd.reset(st3);crowd.step(st3,s3,1/60,5)       -- (reset clears the cooldowns: use a second state for the real check)
    local st4,s4=fresh()
    local n1=crowd.trigger(st4,p,"pass",s4.karts[1].x,s4.karts[1].z,5,s4.karts[1])
    local n2=crowd.trigger(st4,p,"pass",s4.karts[1].x,s4.karts[1].z,5+p.events.pass.cooldown-.5,s4.karts[1])
    local n3=crowd.trigger(st4,p,"pass",s4.karts[1].x,s4.karts[1].z,5+p.events.pass.cooldown+8,s4.karts[1])
    check(n1>0 and n2==0 and n3>0,"a repeated pass is folded by the cooldown and counts after it ("..n1.."/"..n2.."/"..n3..")")
    -- the cooldown alone (the area has long stopped reacting): a second flag at +14 s is folded (cooldown 20 s), at +21 s it counts
    local st6,s6=fresh()
    local f1=crowd.trigger(st6,p,"finish",s6.karts[1].x,s6.karts[1].z,5,s6.karts[1])
    for _,a in ipairs(st6.areas) do check(a.active_until<5+14,"the area has stopped reacting by +14 s") end
    local f2=crowd.trigger(st6,p,"finish",s6.karts[1].x,s6.karts[1].z,5+14,s6.karts[1])
    local f3=crowd.trigger(st6,p,"finish",s6.karts[1].x,s6.karts[1].z,5+21,s6.karts[1])
    check(f1>0 and f2==0 and f3>0,"the cooldown folds a repetition after the area has stopped ("..f1.."/"..f2.."/"..f3..")")
    -- reduced motion
    prefs["accessibility.reduced_motion"]=true
    local st5,s5=fresh();crowd.step(st5,s5,1/60,0)
    crowd.trigger(st5,p,"finish",s5.karts[1].x,s5.karts[1].z,5,s5.karts[1])
    local calm_top=0
    for t=5,9,.05 do for _,v in ipairs(boosts(st5,items,t)) do calm_top=math.max(calm_top,v) end end
    prefs["accessibility.reduced_motion"]=nil
    local calm_hop=0
    prefs["accessibility.reduced_motion"]=true
    for t=5,9,.02 do for _,it in ipairs(items) do local _,hop=crowd.boost(st5,it,t);calm_hop=math.max(calm_hop,hop or 0) end end
    prefs["accessibility.reduced_motion"]=nil
    check(calm_top<=1+(p.events.finish.gain*(1+p.amp_jitter))*p.calm+1e-9 and calm_top>1,"reduced motion: the reaction is the calm share ("..string.format("%.2f",calm_top)..")")
    check(calm_hop<=p.hop*p.events.finish.gain*(1+p.amp_jitter)*p.calm+1e-9 and calm_hop>0,"and so is the hop ("..string.format("%.2f m",calm_hop)..")")
end

-- 6. The limit of areas: more areas in reach than `max_areas`: the nearest to the followed kart react, the others do not.
do
    local id="iron_chorus"
    local p=data.tracks[id].atmosphere.crowd
    local items={}
    for i=1,8 do                                       -- eight single blocks on a ring of 70 m around the kart: eight areas
        local a=i*math.pi/4
        items[#items+1]={class="crowd",hidden=false,config={id="ring_"..i,environment_animation={type="oscillate"},position={1000+70*math.cos(a)*(1+(9-i)*.02),0,2000+70*math.sin(a)*(1+(9-i)*.02)}}}       -- (the NEAREST blocks come last in the list: the order of the list is not the order of the answer)
    end
    local st=crowd.new(items);local s=session_for(id,1000,2000);crowd.step(st,s,1/60,0)
    check(#st.areas==8,"eight areas")
    local n=crowd.trigger(st,p,"go",1000,2000,3,s.karts[1])
    local reacting=0 for _,b in ipairs(st.blocks) do if b.r then reacting=reacting+1 end end
    check(reacting==p.max_areas,"only max_areas ("..p.max_areas..") areas react at once ("..reacting..")")
    -- they are the nearest ones
    local worst_in,best_out=0,1e9
    for _,b in ipairs(st.blocks) do
        local d=dist(b.x,b.z,1000,2000)
        if b.r then worst_in=math.max(worst_in,d) else best_out=math.min(best_out,d) end
    end
    check(worst_in<=best_out+1e-9,"and the nearest to the followed kart")
    -- areas whose blocks are all hidden do not use up the limit: the four nearest hidden, the four visible ones react
    local items2={}
    for i,it in ipairs(items) do items2[i]={class="crowd",hidden=false,config=it.config} end
    local order={}
    for i,it in ipairs(items2) do order[i]={i=i,d=dist(it.config.position[1],it.config.position[3],1000,2000)} end
    table.sort(order,function(u,v) return u.d<v.d end)
    for k=1,4 do items2[order[k].i].hidden=true end
    local st2=crowd.new(items2);crowd.step(st2,s,1/60,0)
    crowd.trigger(st2,p,"go",1000,2000,3,s.karts[1])
    local seen=0
    for _,b in ipairs(st2.blocks) do if b.r then seen=seen+1;check(not b.item.hidden,"only visible blocks react") end end
    check(seen==4,"hidden areas do not use up the limit: the four visible ones react ("..seen..")")
    -- once they have died away, the others may react to the next event
    local n2=crowd.trigger(st,p,"landing",1000,2000,3+60,s.karts[1])
    check(n2>=1,"later events reach the others")
end

-- 7. Visibility: hidden blocks (the quality tier's share, the reach) never react; blocks beyond the range of the followed kart never react; a camera that changes hands drops what the old place cheered.
do
    local id="iron_chorus"
    local p=data.tracks[id].atmosphere.crowd
    local items=crowd_items(id)
    local b1=items[1].config.position
    local st=crowd.new(items);local s=session_for(id,b1[1]+10,b1[3]);crowd.step(st,s,1/60,0)
    for i,it in ipairs(items) do if i%2==0 then it.hidden=true end end
    crowd.trigger(st,p,"finish",s.karts[1].x,s.karts[1].z,5,s.karts[1])
    for i,b in ipairs(st.blocks) do
        if b.item.hidden then check(b.r==nil,"a hidden block does not react") end
    end
    local visible=0 for _,b in ipairs(st.blocks) do if b.r then visible=visible+1 end end
    check(visible>=2,"the visible ones do ("..visible..")")
    for _,it in ipairs(items) do it.hidden=false end
    -- far from every block: the event reaches none
    local st2=crowd.new(items);local s2=session_for(id,b1[1]+4000,b1[3]);crowd.step(st2,s2,1/60,0)
    check(crowd.trigger(st2,p,"finish",s2.karts[1].x,s2.karts[1].z,5,s2.karts[1])==0,"an event far from every tribune reaches none")
    -- the followed kart is far from the event (a camera on another kart): the blocks near the EVENT but out of the camera's range do not react
    local st3=crowd.new(items);local s3=session_for(id,b1[1]+10,b1[3]);crowd.step(st3,s3,1/60,0)
    local far_focus={x=b1[1]+p.range+500,z=b1[3]}
    check(crowd.trigger(st3,p,"finish",s3.karts[1].x,s3.karts[1].z,5,far_focus)==0,"blocks out of the followed kart's range do not react")
    -- a cut of the focus (a respawn) clears the reactions
    local st4=crowd.new(items);local s4=session_for(id,b1[1]+10,b1[3]);crowd.step(st4,s4,1/60,0)
    crowd.trigger(st4,p,"finish",s4.karts[1].x,s4.karts[1].z,5,s4.karts[1])
    local any=false for _,b in ipairs(st4.blocks) do if b.r then any=true end end
    check(any,"reacting")
    s4.karts[1].x=s4.karts[1].x+500
    crowd.step(st4,s4,1/60,5.1)
    for _,v in ipairs(boosts(st4,items,5.5)) do close(v,1,1e-9,"after a cut nothing of the old place is left") end
end

-- 8. The events as edges of the race: the last lap and the flag once, the pass (rank held, the passed kart close, on the road, not in the pit lane, not at the start), the landing (air time), no events in a playback.
do
    local id="razorline_riot"
    local p=data.tracks[id].atmosphere.crowd
    local items=crowd_items(id)
    local b1=items[1].config.position
    local function fresh()
        local st=crowd.new(items)
        local s,drivers=session_for(id,b1[1]+10,b1[3])
        crowd.step(st,s,1/60,0)
        return st,s,drivers
    end
    local function run(st,s,seconds,now0)
        local now=now0
        for _=1,math.floor(seconds*60) do now=now+1/60;s.race.elapsed=(s.race.elapsed or 0)+1/60;crowd.step(st,s,1/60,now) end
        return now
    end
    local function count(st) local n=0 for _,b in ipairs(st.blocks) do if b.r then n=n+1 end end return n end
    local function logger() local l={} crowd.log=function(kind,x,z,n,a) l[#l+1]=kind end return l end
    -- the last lap and the flag, once each
    local st,s,dr=fresh();local l=logger()
    s.track=setmetatable({laps=3},{__index=s.track})
    dr[1].laps=2
    run(st,s,.5,0);run(st,s,.5,.5)
    dr[1].finished=true
    run(st,s,1,1)
    crowd.log=nil
    local kinds=table.concat(l,",")
    check(kinds=="final_lap,finish","the last lap once and the flag once ("..kinds..")")
    -- a pass: kart 1 is fifth, kart 4 fourth; kart 1 gets by (rank 5 -> 4, kart 4 drops to 5) and the passed kart is 8 m behind it; the rank has to hold for `pass_hold` seconds
    local st2,s2,dr2=fresh();local l2=logger()
    for i=1,12 do dr2[i].position=i end
    dr2[1].position=5;dr2[5].position=1                  -- before: kart 1 fifth (kart 5 first), kart 4 fourth
    run(st2,s2,.1,0)
    check(st2.passes.stable[1] and st2.passes.stable[1].rank==5,"the rank is remembered")
    dr2[1].position=4;dr2[4].position=5                  -- kart 1 passes kart 4
    s2.karts[4].x,s2.karts[4].z=s2.karts[1].x-8,s2.karts[1].z
    run(st2,s2,.3,.1)
    check(#l2==0,"a pass is not cheered before its rank has held ("..#l2..")")
    run(st2,s2,.6,.4)
    crowd.log=nil
    check(#l2==1 and l2[1]=="pass","the pass is cheered once, after the hold ("..table.concat(l2,",")..")")
    -- a flip back within the hold is no pass
    local st3,s3,dr3=fresh();local l3=logger()
    for i=1,12 do dr3[i].position=i end
    dr3[1].position=5;dr3[5].position=1
    run(st3,s3,.1,0)
    dr3[1].position=4;dr3[4].position=5
    s3.karts[4].x,s3.karts[4].z=s3.karts[1].x-8,s3.karts[1].z
    run(st3,s3,.3,.1)
    dr3[1].position=5;dr3[4].position=4
    run(st3,s3,1,.4)
    crowd.log=nil
    check(#l3==0,"a rank that does not hold is no pass")
    -- the passed kart is in the pit lane, or far away: no pass
    for _,variant in ipairs({"pit","far"}) do
        local st4,s4,dr4=fresh();local l4=logger()
        for i=1,12 do dr4[i].position=i end
        dr4[1].position=5;dr4[5].position=1
        run(st4,s4,.1,0)
        dr4[1].position=4;dr4[4].position=5
        if variant=="pit" then s4.karts[4].x,s4.karts[4].z=s4.karts[1].x-8,s4.karts[1].z;s4.karts[4].pit={state="PIT_SERVICING"}
        else s4.karts[4].x,s4.karts[4].z=s4.karts[1].x-200,s4.karts[1].z end
        run(st4,s4,1.2,.1)
        crowd.log=nil
        check(#l4==0,"a place gained on a kart in the pit lane or far away is no pass ("..variant..")")
    end
    -- the first seconds of a race are the start, not passes
    local st5,s5,dr5=fresh();local l5=logger()
    s5.race.elapsed=2
    for i=1,12 do dr5[i].position=i end
    dr5[1].position=5;dr5[5].position=1
    run(st5,s5,.1,0);s5.race.elapsed=2
    dr5[1].position=4;dr5[4].position=5
    s5.karts[4].x,s5.karts[4].z=s5.karts[1].x-8,s5.karts[1].z
    for _=1,90 do s5.race.elapsed=2;crowd.step(st5,s5,1/60,1) end
    crowd.log=nil
    check(#l5==0,"no pass before pass_after ("..p.pass_after.." s)")
    -- a landing: 0.6 s in the air counts, 0.2 s does not
    local st6,s6=fresh();local l6=logger()
    s6.karts[1].grounded=false
    run(st6,s6,.6,0)
    s6.karts[1].grounded=true
    run(st6,s6,.1,.6)
    s6.karts[1].grounded=false
    run(st6,s6,.2,.7)
    s6.karts[1].grounded=true
    run(st6,s6,.5,.9)
    crowd.log=nil
    check(#l6==1 and l6[1]=="landing","a landing after 0.6 s in the air is cheered, a hop of 0.2 s is not ("..table.concat(l6,",")..")")
    -- a playback has no events, and a playback that starts or ends is a cut
    local st7,s7=fresh();local l7=logger()
    s7.rewind_playback=true
    s7.race.go_serial=1
    run(st7,s7,.5,0)
    crowd.log=nil
    check(#l7==0 and count(st7)==0,"a Riff Rewind playback has no group reactions")
    -- no humans: nobody to cheer for
    local st8,s8=fresh();local l8=logger()
    s8.humans=nil;s8.race.go_serial=1
    run(st8,s8,.5,0)
    crowd.log=nil
    check(#l8==0,"no human kart: no event")
end

-- 9. A track without the profile (and the development switch): nothing, and the old behaviour.
do
    local items=crowd_items("iron_chorus")
    local st=crowd.new(items)
    local s=session_for("iron_chorus",items[1].config.position[1],items[1].config.position[3])
    s.track={id="some_other_track",points={}}
    s.race.go_serial=1
    crowd.step(st,s,1/60,0)
    local n=0 for _,b in ipairs(st.blocks) do if b.r then n=n+1 end end
    check(n==0,"a track without the profile: no reaction")
    -- the development switch
    local off="0"
    sys={get_config_string=function(key,default) if key=="release.channel" then return "dev" end if key=="racing.cap_fx_arena_off" then return off end return default end,get_engine_info=function() return {is_debug=true} end}
    package.loaded["game.core.build_info"]=nil
    local s2=session_for("iron_chorus",items[1].config.position[1],items[1].config.position[3]);s2.race.go_serial=1
    local function reacting(st2) local k=0 for _,b in ipairs(st2.blocks) do if b.r then k=k+1 end end return k end
    off="crowd";local st2=crowd.new(items);crowd.step(st2,s2,1/60,0);check(reacting(st2)==0,"switch `crowd`: no reaction")
    off="1";local st3=crowd.new(items);s2.race.go_serial=2;crowd.step(st3,s2,1/60,0);check(reacting(st3)==0,"switch 1: no reaction")
    off="strikes";local st4=crowd.new(items);s2.race.go_serial=3;crowd.step(st4,s2,1/60,0);check(reacting(st4)>0,"another part's switch changes nothing here")
    sys=nil;package.loaded["game.core.build_info"]=nil
    local st5=crowd.new(items);s2.race.go_serial=4;crowd.step(st5,s2,1/60,0)
    check(reacting(st5)>0,"in a release build the switch is inert")
end

-- 10. life.lua applies it: the real life.step, the real blocks of Iron Chorus: after the start the nearest blocks jump higher than without, the others do not; with no swell involved.
do
    local id="iron_chorus"
    local track=require(catalog.track(id).runtime_module)
    local entries={}
    for _,e in ipairs(require(WORLD[id])) do if life.class(e.asset)=="crowd" then entries[#entries+1]=e end end
    local function run(with_start)
        local state=life.new(entries,vmath.vector4(.3,.3,.4,1),nil,{})
        local b1=entries[1].position
        local drivers={}
        for i=1,12 do drivers[i]={position=i,laps=0,finished=false} end
        local session={race={paused=false,phase="racing",elapsed=20,drivers=drivers,go_serial=with_start and 1 or nil},humans={{entrant_id=1}},clock={time=0},track=track,
            karts={{x=b1[1]+10,z=b1[3],y=0,remix_time=0,grounded=true}},world={environment={section_energy={chorus=.5},solo_energy={}},music={bpm=148}},section="chorus"}
        for i=2,12 do session.karts[i]={x=1e5,z=1e5,y=0,remix_time=0,grounded=true} end
        local top={}
        local t=0
        for _=1,60*5 do
            t=t+1/60
            session.clock.time=t
            life.step(state,session,1/60)
            for i,it in ipairs(state.objects) do
                local o=it.id
                if o.pos then top[i]=math.max(top[i] or 0,math.abs(o.pos.y-entries[i].position[2])) end
            end
        end
        return top,state,session
    end
    -- positions are recorded through go.set_position on the factory objects
    go.set_position=function(p,id) if type(id)=="table" then id.pos=p end end
    local base=run(false)
    local cheered=run(true)
    local higher,same=0,0
    local b1=entries[1].position
    for i,e in ipairs(entries) do
        local d=dist(e.position[1],e.position[3],b1[1]+10,b1[3])
        if base[i] and cheered[i] then
            if cheered[i]>base[i]*1.3 then higher=higher+1 end
            if d>data.tracks[id].atmosphere.crowd.events.go.radius+5 then check(cheered[i]<=base[i]*1.02+1e-6,"a block beyond the radius jumps as before") end
        end
    end
    check(higher>=5,"after the start, the blocks near the grid jump clearly higher than without it ("..higher.." of "..#entries..")")
    local lifted=0
    for i,e in ipairs(entries) do if base[i] and cheered[i] and cheered[i]>=base[i]+.2 then lifted=lifted+1 end end
    check(lifted>=3,"at least three blocks are lifted by 20 cm or more by the hop ("..lifted..")")
end

print(string.format("vfx_crowd PASS: %d checks",checks))
