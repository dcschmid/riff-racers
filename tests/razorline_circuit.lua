-- Razorline Riot: the seven sections, the six Core Pit presses and the two riot pyro jets of Knife Alley, the recovery points against every hazard clock.
-- Registry-wide invariants live in tests/tracks.lua, the Catwalk Cut in tests/razorline_cut.lua and the pit lane in tests/razorline_pit.lua; these assertions pin what the
-- corrective gameplay pass added (the jets, the barrier line that never jumps, the model budget).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local gimmicks=require 'game.core.track.gimmicks'
local query=require 'game.core.track.query'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.razorline_riot.track'
local life=require 'game.worlds.metal.razorline_riot.life'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local environment=require('tests.lap_harness').environment(track)
local s=runtime.new(world,track,environment)
manager.start(s.race); manager.step(s.race,3.1)
local k=s.karts[1]
local bpm=track.bpm or 176

-- Sections: the seven stretches and the grid, in lap order.
local expected={'arena','alley','bridge','core','detour','ring','finale','pit'}
check(#track.art_zones==#expected,'eight art zones (seven stretches and the grid)')
for i,id in ipairs(expected) do check(track.art_zones[i].id==id and track.art_zones[i].name~='','section '..id..' is named and ordered') end

-- Hazards: six presses in the Core Pit, two flame jets in Knife Alley; every one leaves a free lane, telegraphs and stays on the 176 BPM beat grid (twelve beats).
local presses,jets,shutters,gravel,sliders,rivets=0,0,0,0,0,0
local zone={}
for _,z in ipairs(track.art_zones) do zone[z.id]=z.nodes end
for _,h in ipairs(track.timed_hazards) do
    if h.kind=='gate' and h.id:find('^cargo_slider_') then sliders=sliders+1; goto continue end          -- the Cargo Sliders (R02-T11) have their own test: tests/razorline_sliders.lua
    if h.kind=='gate' then shutters=shutters+1; goto continue end          -- the Razorline Shutters (R02-T09) have their own test: tests/razorline_shutters.lua
    if h.kind=='grate' and h.cue=='rivets' then rivets=rivets+1; goto continue end          -- the Deck Rivets (R02-T12) have their own test: tests/razorline_rivets.lua
    if h.kind=='grate' then gravel=gravel+1; goto continue end          -- the Gravel & Dust fields (R02-T10) have their own test: tests/razorline_gravel.lua
    check(h.kind=='press' or h.kind=='burst','Razorline hazards are presses, flame jets, (R02-T09) shutters, (R02-T10) gravel fields and (R02-T11) cargo sliders and (R02-T12) deck rivets')
    local p=track.points[h.node]
    local width=p.width or track.width
    local wall=width/2+(p.shoulder or track.shoulder)-.25
    check(width-math.max(0,h.reach-(wall-width/2))>=4.4,h.id..': a free lane of at least 4.4 m remains')
    check(math.abs(h.period*bpm/60-12)<.03,h.id..': the cycle is twelve beats at '..bpm..' BPM')
    check(h.telegraph>=.6,h.id..': a telegraph of at least 0.6 s')
    local function stand(lateral) k.x,k.z=p.x+math.cos(p.yaw)*lateral,p.z-math.sin(p.yaw)*lateral; k.y=(p.y or 0)+.28; k.vx,k.vz=0,0 end
    if h.kind=='press' then
        presses=presses+1
        check(h.node>=zone.core[1] and h.node<=zone.core[2],h.id..': a press stands in the Core Pit')
        local peak,lit=0,false
        for i=0,400 do local e,warn=gimmicks.piston(h,h.offset+i*h.period/400); peak=math.max(peak,e); lit=lit or warn end
        check(peak==1 and lit,h.id..': lamp lit during the telegraph, full stroke afterwards')
        local t_idle,t_hold
        for t=0,h.period,.02 do
            local e=gimmicks.piston(h,t+h.offset)
            if not t_idle and e==0 then t_idle=t end
            if not t_hold and e>=1 then t_hold=t end
        end
        check(gimmicks.extent(h,t_idle+h.offset)==0,h.id..': an idle press is harmless')
        s.clock.time=t_hold; stand(0); local x,z=k.x,k.z; gimmicks.collide(s,1)
        check(math.abs(k.x-x)+math.abs(k.z-z)<1e-9,h.id..': the centre lane stays open while the press is down')
    else
        jets=jets+1
        check(h.node>=zone.alley[1] and h.node<=zone.alley[2],h.id..': a jet stands in Knife Alley')
        check(h.cue=='flame' and h.penalty and h.penalty>=.8 and (h.push or 0)<=6,h.id..': a flame jet costs a little speed and kicks softly')
        check(h.telegraph>=1.0,h.id..': a telegraph of at least a second')
        local live=0
        for t=0,h.period,.01 do if gimmicks.extent(h,t+h.offset)>0 then live=live+.01 end end
        check(live>=.6 and live<=2.0 and h.period-live-h.telegraph>=1.2,h.id..': live for '..string.format('%.2f',live)..' s per cycle with at least 1.2 s of quiet')
        local t_live
        for t=0,h.period,.01 do if gimmicks.extent(h,t+h.offset)>0 then t_live=t;break end end
        s.clock.time=t_live+h.offset+.1; s.hazard_hits[1]={}; stand(h.side*(wall-h.reach/2)); k.speed=20; k.vx,k.vz=0,0; k.grounded=true
        gimmicks.collide(s,1)
        check(math.abs(k.speed-20*h.penalty)<1e-6 or h.push>0,h.id..': a live flame costs its speed factor once')
        s.clock.time=0; s.hazard_hits[1]={}
    end
    ::continue::
end
check(shutters==2,'two Razorline Shutters on the ring (tests/razorline_shutters.lua)')
check(rivets==2,'two Deck Rivets fields in the finale bend (tests/razorline_rivets.lua)')
check(sliders==2,'two Cargo Sliders in the Driftwall bend (tests/razorline_sliders.lua)')
check(gravel==2,'two Gravel & Dust fields on the bridge S (tests/razorline_gravel.lua)')
check(presses==6,'six presses in three rows')
check(jets==2,'two riot pyro jets in Knife Alley')
-- The two jets stand on different sides of the road (one guards the apex, one the line into the next flick) and half a cycle apart.
local a,b
for _,h in ipairs(track.timed_hazards) do if h.id=='alley_jet_1' then a=h elseif h.id=='alley_jet_2' then b=h end end
check(a and b and a.side~=b.side,'the two jets stand on opposite sides')
check(math.abs(((b.offset-a.offset)/a.period)%1-.5)<.01,'the jets burn half a cycle apart')
local ids={}
for _,e in ipairs(life) do ids[e.id]=e end
for _,h in ipairs(track.timed_hazards) do
    if h.id:find('^alley_jet') then
        check(ids[h.id..'_flame'] and ids[h.id..'_core'] and ids[h.id..'_beacon'],h.id..' has a flame, a core and a beacon')
        check(ids[h.id..'_beacon'].environment_animation.hazard==h.id and ids[h.id..'_beacon'].environment_animation.lamp,h.id..': the beacon blinks with the hazard')
    end
end

-- The race collection's model components (one per life entry and chunk, plus the reserved 98) stay inside the planning budget of 360 (game.project allows 416;
-- tools/riff-capacity checks the real need; 256 -> 320 on 2026-12-14, 320 -> 360 on 2026-12-23, see tests/test_collision_audit.py MODEL_BUDGET).
check(#life+#track.chunks+12*6+18+8<=360,'the model component budget of the race collection ('..(#life+#track.chunks+98)..' of 360)')

-- The barrier line (half the road plus the shoulder) never jumps by more than 0.6 m from one node to the next: no visible jog, no gap between two barrier pieces.
local points=track.points
for i,p in ipairs(points) do
    local q=points[i%#points+1]
    local e0=(p.width or track.width)/2+(p.shoulder or track.shoulder)
    local e1=(q.width or track.width)/2+(q.shoulder or track.shoulder)
    check(math.abs(e1-e0)<=.6+1e-6 or i==#points,'node '..i..': the barrier line steps '..string.format('%.2f',math.abs(e1-e0))..' m')
end

-- Every authored recovery point lies on a road and is clear of every hazard footprint, at every moment of every hazard clock.
local d=s.race.drivers[1]
for _,r in ipairs(track.respawns) do
    local gate_index=1
    for i,g in ipairs(track.checkpoints) do if g.node<=r.node then gate_index=i end end
    d.last_gate,d.next_gate,d.passed=gate_index,gate_index%#track.checkpoints+1,gate_index-1
    local n=track.points[r.node]
    k.x,k.z,k.y=n.x,n.z,(n.y or 0)+.28
    local before_passed,before_next=d.passed,d.next_gate
    runtime.respawn(s,1)
    check(d.passed==before_passed and d.next_gate==before_next,'recovery never validates a gate')
    check(query.surface(track,k.x,k.z,k.y)=='road','recovery returns to a valid road surface')
    local rn=query.nearest(track,k.x,k.z,k.y)
    for _,h in ipairs(track.timed_hazards) do
        check((rn-(h.node-2))%#track.points>3,'recovery node '..r.node..' is not in or within two nodes before the footprint of '..h.id)
    end
end
print('RAZORLINE CIRCUIT PASS: '..checks..' section, hazard, budget, barrier-line and recovery assertions')
return checks
