-- game/core/audio/tyres.lua against a stub of the audio service: the squeal loop follows the locked wheels, the chirp plays once per lock,
-- the discs sizzle when they glow, the field is heard only near the first human kart and only the nearest few, everything fades out and stops.
local tyres=require "game.core.racers.tyres"
local saved=package.loaded["game.core.audio.service"]
local loops,oneshots,serial={},{},0
local stub={}
function stub.start_loop(id,owner)
    local key=id..":"..tostring(owner)
    if not loops[key] then serial=serial+1;loops[key]={id=id,owner=owner,gain=0,pitch=1,pan=0,serial=serial} end
    return loops[key]
end
function stub.stop_loop(h) if h then loops[h.id..":"..tostring(h.owner)]=nil end end
function stub.set_loop_gain(h,v) if h then h.gain=v end end
function stub.set_loop_pitch(h,v) if h then h.pitch=v end end
function stub.set_loop_pan(h,v) if h then h.pan=v end end
function stub.play_sfx(id,options) oneshots[#oneshots+1]={id=id,gain=options.gain,owner=options.owner,pan=options.pan} end
stub.play_world=stub.play_sfx
package.loaded["game.core.audio.service"]=stub
package.loaded["game.core.audio.tyres"]=nil
local ok,err=pcall(function()
    local audio=require "game.core.audio.tyres"
    local DT=1/60
    local function kart(x,z,speed) return {x=x,y=.28,z=z,yaw=0,vx=0,vz=speed,speed=speed,grounded=true,surface="road",brake=0,drifting=false} end
    local function session(karts)
        local drivers,t={},{}
        for i=1,#karts do drivers[i]={finished=false};t[i]=tyres.new() end
        return {mode="solo",karts=karts,tyres=t,race={phase="racing",paused=false,drivers=drivers}}
    end
    local function count(id) local n=0;for _,h in pairs(loops) do if h.id==id then n=n+1 end end return n end
    local function loop_of(id,owner) return loops[id..":"..tostring(owner)] end
    local function frames(state,s,n,hook) for _=1,n do if hook then hook() end;audio.step(state,s,DT) end end
    local function lock(s,i) -- drive the cosmetic state of kart i straight into a hard lock at speed
        local k=s.karts[i];k.brake=1;tyres.step(s.tyres[i],k,DT,1)
    end

    -- nothing without tyre state (audio fixtures and probes have no racer view)
    local bare=session({kart(0,0,25)});bare.tyres=nil
    local state=audio.new(bare)
    audio.step(state,bare,DT)
    assert(next(loops)==nil and #oneshots==0,"no tyre state, no tyre sound")

    -- cruising: silent
    local s=session({kart(0,0,25),kart(20,0,25),kart(10,5,25)})
    state=audio.new(s)
    frames(state,s,30,function() for i=1,3 do tyres.step(s.tyres[i],s.karts[i],DT,1) end end)
    assert(count("tyre_skid")==0 and count("disc_sizzle")==0 and #oneshots==0,"cruising is silent")

    -- the human kart locks its wheels: one chirp, a squeal that swells, pitch follows the speed
    frames(state,s,40,function() lock(s,1);s.karts[1].speed=math.max(8,s.karts[1].speed-.4) end)
    local chirps=0;for _,o in ipairs(oneshots) do if o.id=="tyre_lockup" and o.owner==1 then chirps=chirps+1 end end
    assert(chirps==1,"one chirp for one lock, got "..chirps)
    local skid=loop_of("tyre_skid",1)
    assert(skid and skid.gain>.3,"the squeal swells while the wheels are locked: "..tostring(skid and skid.gain))
    assert(skid.pitch>.82 and skid.pitch<1.3,"its pitch follows the speed: "..skid.pitch)
    local gain_locked=skid.gain
    -- released: it dies away and stops
    s.karts[1].brake=0
    frames(state,s,12,function() tyres.step(s.tyres[1],s.karts[1],DT,1) end)
    assert(loop_of("tyre_skid",1)==nil or loop_of("tyre_skid",1).gain<gain_locked,"the squeal fades once the brake is released")
    frames(state,s,200,function() tyres.step(s.tyres[1],s.karts[1],DT,1) end)
    assert(loop_of("tyre_skid",1)==nil,"and stops when it is silent")
    -- a second lock chirps again
    local before=#oneshots
    s.karts[1].speed=25
    frames(state,s,10,function() lock(s,1) end)
    assert(#oneshots==before+1,"each new lock chirps once")

    -- glowing discs sizzle, and stop sizzling when they have cooled
    s.tyres[1].heat_front,s.tyres[1].heat_rear=.9,.5
    s.karts[1].brake=0;s.karts[1].speed=20
    frames(state,s,40,function() s.tyres[1].heat_front=.9 end)
    assert(loop_of("disc_sizzle",1) and loop_of("disc_sizzle",1).gain>.3,"hot discs sizzle")
    s.tyres[1].heat_front,s.tyres[1].heat_rear=0,0
    frames(state,s,200)
    assert(loop_of("disc_sizzle",1)==nil,"cold discs are silent")

    -- the field: a locked opponent within earshot squeals with a distance gain and a pan, one far away is not heard
    for _,i in ipairs({1,2,3}) do tyres.reset(s.tyres[i]) end
    s.karts[1].speed=25;s.karts[2].speed=25;s.karts[3].speed=25
    frames(state,s,60,function() lock(s,2);lock(s,3) end)
    local near=loop_of("tyre_skid",2)
    assert(near and near.gain>0,"a locked opponent in earshot squeals")
    assert(near.pan~=0 and math.abs(near.pan)<=1.0001,"and is panned: "..near.pan)
    local nearer=loop_of("tyre_skid",3)
    assert(nearer and nearer.gain>near.gain,"a nearer opponent is louder ("..near.gain.." / "..nearer.gain..")")
    local far=session({kart(0,0,25),kart(200,0,25)})
    local fstate=audio.new(far)
    for id in pairs(loops) do loops[id]=nil end
    frames(fstate,far,40,function() lock(far,2) end)
    assert(loop_of("tyre_skid",2)==nil,"an opponent out of earshot is silent")

    -- at most OPPONENTS opponents squeal at a time: the nearest ones
    local crowd=session({kart(0,0,25),kart(5,0,25),kart(10,0,25),kart(15,0,25),kart(20,0,25)})
    local cstate=audio.new(crowd)
    for id in pairs(loops) do loops[id]=nil end
    frames(cstate,crowd,60,function() for i=2,5 do lock(crowd,i) end end)
    local voices=count("tyre_skid")
    assert(voices==audio.OPPONENTS,"only the nearest "..audio.OPPONENTS.." of the field squeal, got "..voices)
    assert(loop_of("tyre_skid",2) and loop_of("tyre_skid",3) and not loop_of("tyre_skid",5),"the nearest ones")

    -- a braking zone: every wheel of the field locks at once (S4-17): the nearest two opponents chirp, not all four, and no more than the budget in a second
    local pack=session({kart(0,0,25),kart(20,0,25),kart(15,0,25),kart(10,0,25),kart(5,0,25)})      -- the nearest are the LAST in the list
    local pstate=audio.new(pack)
    for i=1,#oneshots do oneshots[i]=nil end
    frames(pstate,pack,1,function() for i=2,5 do lock(pack,i) end end)
    local first=0;for _,o in ipairs(oneshots) do if o.id=="tyre_lockup" then first=first+1 end end
    assert(first==audio.OPPONENTS,"four opponents lock in one frame: the nearest "..audio.OPPONENTS.." chirp, got "..first)
    assert(pstate.chirps_held==4-audio.OPPONENTS,"the others are counted as held ("..pstate.chirps_held..")")
    local who={};for _,o in ipairs(oneshots) do if o.id=="tyre_lockup" then who[o.owner]=true end end
    assert(who[5] and who[4] and not who[2] and not who[3],"and they are the NEAREST two (karts 5 and 4), whatever their place in the list")
    -- a second wave inside the same second: the budget is used up
    for i=2,5 do tyres.reset(pack.tyres[i]) end
    frames(pstate,pack,20,function() for i=2,5 do pack.tyres[i].hard=false end end)
    frames(pstate,pack,1,function() for i=4,5 do lock(pack,i) end end)
    local second=0;for _,o in ipairs(oneshots) do if o.id=="tyre_lockup" then second=second+1 end end
    assert(second==audio.CHIRP_BUDGET,"inside one second at most "..audio.CHIRP_BUDGET.." opponent chirps in all, got "..second)
    -- a second later they chirp again
    for i=2,5 do tyres.reset(pack.tyres[i]) end
    frames(pstate,pack,70,function() for i=2,5 do pack.tyres[i].hard=false end end)
    frames(pstate,pack,1,function() lock(pack,5) end)
    local third=0;for _,o in ipairs(oneshots) do if o.id=="tyre_lockup" then third=third+1 end end
    assert(third==audio.CHIRP_BUDGET+1,"after the window a lock chirps again, got "..third)
    -- the human's own chirp is never held back, even when the field has used the budget
    local own=session({kart(0,0,25),kart(5,0,25),kart(10,0,25)})
    local ostate=audio.new(own)
    for i=1,#oneshots do oneshots[i]=nil end
    frames(ostate,own,1,function() for i=1,3 do lock(own,i) end end)
    local owner1,others=0,0;for _,o in ipairs(oneshots) do if o.id=="tyre_lockup" then if o.owner==1 then owner1=owner1+1 else others=others+1 end end end
    assert(owner1==1 and others==2,"the own chirp and the two nearest opponents: "..owner1.."/"..others)
    audio.stop(pstate);audio.stop(ostate)
    for id in pairs(loops) do loops[id]=nil end

    -- a race that is not running is silent: the loops die away (no cut) in the countdown and for a finished kart, and a stop silences every loop
    crowd.race.phase="countdown"
    frames(cstate,crowd,3,function() for i=2,5 do tyres.step(crowd.tyres[i],crowd.karts[i],DT,1) end end)
    assert(count("tyre_skid")==voices,"the loops are not cut in one frame")
    frames(cstate,crowd,120,function() for i=2,5 do tyres.step(crowd.tyres[i],crowd.karts[i],DT,1) end end)
    assert(count("tyre_skid")==0,"but are gone after they have faded")
    crowd.race.phase="racing"
    frames(cstate,crowd,60,function() for i=2,5 do lock(crowd,i) end end)
    assert(count("tyre_skid")==voices,"the squeal comes back when the race runs")
    crowd.race.drivers[3].finished=true;crowd.race.drivers[2].finished=true
    frames(cstate,crowd,120,function() for i=2,5 do tyres.step(crowd.tyres[i],crowd.karts[i],DT,1) end end)
    audio.stop(cstate)
    assert(count("tyre_skid")==0 and count("disc_sizzle")==0,"stop silences every loop")

    -- co-op: the second human hears their own tyres too
    local coop=session({kart(0,0,25),kart(8,0,25)});coop.mode="coop"
    local costate=audio.new(coop)
    package.loaded["game.content.foundation.coop"]=package.loaded["game.content.foundation.coop"] or {vehicle_mix_gain=.8}
    for id in pairs(loops) do loops[id]=nil end
    frames(costate,coop,60,function() lock(coop,1);lock(coop,2) end)
    assert(loop_of("tyre_skid",1) and loop_of("tyre_skid",2),"both co-op players hear their own squeal")
end)
package.loaded["game.core.audio.service"]=saved
package.loaded["game.core.audio.tyres"]=nil
assert(ok,err)
print("AUDIO TYRES PASS: squeal, chirp, sizzle, fade out, field in earshot, nearest only, stop, co-op")
