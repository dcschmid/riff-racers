-- Iron Chorus V4: forge presses, shortcut corridors, the guitar deck, the speaker jump, recoveries and section data.
-- Registry-wide invariants live in tests/tracks.lua; these assertions pin what is specific to this circuit.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local gimmicks=require 'game.core.track.gimmicks'
local zones=require 'game.core.track.zones'
local tuning=require 'game.core.kart.tuning'
local query=require 'game.core.track.query'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.track'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local environment=require('tests.lap_harness').environment(track)
local s=runtime.new(world,track,environment)
manager.start(s.race); manager.step(s.race,3.1)
local k=s.karts[1]
local function route(id) for _,r in ipairs(track.shortcuts) do if r.id==id then return r end end end

-- Section list: the seven named stretches plus the grid, in lap order, covering every node once.
local expected={'arena','canyon','guitar','forge','backstage','jump','finale','pit'}
check(#track.art_zones==#expected,'eight art zones (seven stretches and the grid)')
for i,id in ipairs(expected) do check(track.art_zones[i].id==id and track.art_zones[i].name~='','section '..id..' is named and ordered') end
check(track.length>=1750 and track.length<=2000,'the lap is about 1.9 km long')

-- Forge presses, canyon lifts and stage pyro: every trap leaves a free lane, telegraphs before it can hurt and stays on the beat grid.
-- The presses and the lifts are solid `press` hazards (eight beats, 0.9 s lamp and creep); the pyro is a `burst` (ten beats, a telegraph of more than a second, a cost in speed and never a stop).
local presses,lifts,jets,hammers,grates,sweeps,forges=0,0,0,0,0,0,0
for _,h in ipairs(track.timed_hazards) do
    check(h.kind=='press' or h.kind=='burst' or h.kind=='swing' or h.kind=='grate' or h.kind=='sweep','Iron Chorus hazards are presses, lifts, flame jets, the Resonance Hammers, the Hot Grates, the Scaffold Sweeps and the Forge Grate')
    local p=track.points[h.node]
    local wall=(p.width or track.width)/2+(p.shoulder or track.shoulder)-.25
    check((p.width or track.width)-math.max(0,h.reach-(wall-(p.width or track.width)/2))>=4.4,h.id..': a free lane of at least 4.4 m remains')
    local function stand(lateral) k.x,k.z=p.x+math.cos(p.yaw)*lateral,p.z-math.sin(p.yaw)*lateral; k.y=(p.y or 0)+.28; k.vx,k.vz=0,0 end
    if h.kind=='press' then
        if h.id:find('^canyon_lift') then lifts=lifts+1 else presses=presses+1 end
        check(h.telegraph>=.6 and math.abs(h.period*world.music.bpm/60-8)<.03,h.id..': the cycle is eight beats with a telegraph of at least 0.6 s')
        local peak,lit=0,false
        for i=0,400 do local e,warn=gimmicks.piston(h,h.offset+i*h.period/400); peak=math.max(peak,e); lit=lit or warn end
        check(peak==1 and lit,h.id..': lamp lit during the telegraph, full stroke afterwards')
        -- Footprint: harmless while telegraphing, solid only once the head is nearly down, centre lane always open.
        local t_idle,t_hold
        for t=0,h.period,.02 do
            local e=gimmicks.piston(h,t+h.offset)
            if not t_idle and e==0 then t_idle=t end
            if not t_hold and e>=1 then t_hold=t end
        end
        check(gimmicks.extent(h,t_idle+h.offset)==0,h.id..': an idle press is harmless')
        s.clock.time=t_hold; stand(0); local x,z=k.x,k.z; gimmicks.collide(s,1)
        check(math.abs(k.x-x)+math.abs(k.z-z)<1e-9,h.id..': the centre lane stays open while the press is down')
        stand(h.side*(wall-h.reach/2)); x,z=k.x,k.z; gimmicks.collide(s,1)
        check(math.sqrt((k.x-x)^2+(k.z-z)^2)<=.351,h.id..': a pressed footprint pushes at most a soft 0.35 m per step')
    elseif h.kind=='swing' then
        -- Sprint 6 I01-T09 H1 Resonance Hammers: a held hammer (a swing with a telegraph) over the outer lane of the backstage sweep. It hangs cocked high through the cooldown,
        -- winds up while its lamp is lit, and only the low part of its one swing hits; the middle of the road is never touched, and the wall side leaves no gap to squeeze through.
        hammers=hammers+1
        check(h.telegraph>=1.0 and math.abs(h.period*world.music.bpm/60-16)<.03,h.id..': sixteen beats with a telegraph of at least a second')
        check((p.y or 0)<.5,h.id..': on flat ground')
        local start=h.offset+h.period-h.telegraph-h.strike-h.extended-h.retract
        local _,bottom=gimmicks.swing_state(h,start-.05)
        check(bottom>3 and gimmicks.extent(h,start-.05)==0,h.id..': cocked high above the karts through the cooldown ('..string.format('%.1f',bottom)..' m)')
        local first
        for t=0,h.period,.005 do if gimmicks.extent(h,start+t)>0 then first=t;break end end
        check(first and first>=1.0,h.id..': harmless for at least 1 s after its lamp lights')
        local _,lit=gimmicks.piston(h,start+.1)
        check(lit,h.id..': the lamp is lit while it winds up')
        local live=0
        for t=0,h.period,.005 do if gimmicks.extent(h,t)>0 then live=live+.005 end end
        check(live>.8 and live<1.6,h.id..': low for '..string.format('%.2f',live)..' s per cycle (two passes)')
        -- at the low point: the outer lane is hit, the middle and the inner lane are not, and a kart cannot slip past at the wall
        local low=start+h.telegraph+h.strike
        local _,rim=gimmicks.swing_state(h,low)
        check(rim<.6,h.id..': at the low point the head is down at kart height ('..string.format('%.2f',rim)..' m)')
        local function hit(lateral,t)
            s.clock.time=t or low;s.hazard_hits[1]={};stand(lateral);k.speed=20;k.vx,k.vz=math.sin(p.yaw)*20,math.cos(p.yaw)*20;k.grounded=true
            local before=k.speed;gimmicks.collide(s,1);return k.speed<before
        end
        check(hit(h.lateral) and hit(h.side*(wall-tuning.radius)),h.id..': the low hammer hits under it and at the wall')
        check(not hit(0) and not hit(-h.side*4),h.id..': the middle and the far lane stay open')
        check(not hit(h.lateral,start-.05),h.id..': a kart passes under the cocked hammer')
        -- what you see is what hits: the life entry turns the model (origin = pivot, head hanging along -y) about its x axis by angle*sign on top of its yaw, which puts the head
        -- -sin(angle*sign)*cos(yaw-heading) along the road; gimmicks.swing_state puts the solid head +sin(angle) along it
        local part
        for _,e in ipairs(require('game.worlds.metal.life')) do if e.id==h.id then part=e end end
        check(part and part.environment_animation.swing and part.environment_animation.axis=='x',h.id..': a swinging life entry drives the hammer')
        local seen=-math.sin(.5*(part.environment_animation.sign or 1))*math.cos(part.yaw-p.yaw)
        check(seen>.45,h.id..': the hammer model swings the same way as its solid head')
        check(math.abs(part.position[2]-((p.y or 0)+h.pivot))<.01 and math.abs(math.sqrt((part.position[1]-p.x)^2+(part.position[3]-p.z)^2)-math.abs(h.lateral))<.05,h.id..': the model hangs at the pivot of its footprint')
        s.clock.time=0;s.hazard_hits[1]={}
    elseif h.kind=='grate' and h.cue=='forge' then
        -- Sprint 6 I01-T12 H4 Forge Grates, the closing hazard: a steel lattice at the turn-in of the finale U, from the inside barrier over the middle. While it shakes a
        -- grounded kart on it keeps 40 % of its steering and 85 % of its top speed; grip, traction, drift and cornering limit stay (a lock, not the Hot Grates' slide).
        -- Never a hit, never a push, no reset; cold, in the air or on the outside lanes it changes nothing.
        forges=forges+1
        check(math.abs(h.period*world.music.bpm/60-10)<.03 and h.telegraph>=1.0,h.id..': ten beats with a telegraph of at least a second')
        check(h.steer==.4 and h.speed==.85 and h.grip==1 and h.traction==1 and h.lat==nil and (h.charge or 1)==1 and h.penalty==nil and h.push==nil,
            h.id..': a steering lock (steer .4) and a drag (top speed .85), nothing else, never a hit')
        check(h.node>track.marks.jump_end and h.node<track.marks.finale_end and h.side==1,h.id..': on the inside of the finale U')
        local exit=track.pitlane.entry_node
        check(h.node>exit,h.id..': behind the pit lane entry')
        for _,g in ipairs(track.pitlane.openings) do
            if g.from<=h.node+2 and g.to>=h.node-2 then check(g.side==-h.side,h.id..': the pit lane mouth is on the free side') end
        end
        local live,t_live=0
        for t=0,h.period,.01 do if gimmicks.extent(h,t+h.offset)>0 then live=live+.01;t_live=t_live or t end end
        check(live>=.6 and live<=2.0 and h.period-live-h.telegraph>=1.2,h.id..': live for '..string.format('%.2f',live)..' s per cycle with at least 1.2 s of quiet')
        local function on(lateral,t,air)
            s.clock.time=t;s.hazard_hits[1]={};stand(lateral);k.speed=20;k.vx,k.vz=math.sin(p.yaw)*20,math.cos(p.yaw)*20;k.grounded=not air
            k.grip_scale,k.yaw_scale,k.traction_scale,k.lat_limit,k.speed_scale,k.charge_scale=nil,nil,nil,nil,nil,nil
            local x,z,hit=k.x,k.z,false
            events.on(s.bus,'hazard_hit',function(d) if d.hazard_id==h.id then hit=true end end)
            gimmicks.collide(s,1);zones.grates(s,1)
            check(not hit and k.speed==20 and k.x==x and k.z==z,h.id..': a forge grate is never a hit and never moves or slows a kart by itself')
            return k.yaw_scale,k.speed_scale,k.grip_scale,k.traction_scale,k.lat_limit,k.charge_scale
        end
        local live_t=t_live+h.offset+.2
        local cue
        events.on(s.bus,'grate_enter',function(d) if d.hazard_id==h.id then cue=d.cue end end)
        s.zone_state[1]={}
        local st,sp,g,tr,lat,ch=on(h.side*(wall-h.reach/2),live_t)
        check(math.abs(st-.4)<1e-9 and math.abs(sp-.85)<1e-9 and g==1 and tr==1 and lat==nil and ch==1,h.id..': a shaking grate locks the steering and drags, grip and traction stay')
        check(cue=='forge',h.id..': grate_enter names the forge cue (no hot-grate sizzle)')
        local edge=wall-h.reach-tuning.radius*.5          -- the kart centre is on the plates from here (side frame)
        check(on(0,live_t)~=nil and on(-h.side*2.6,live_t)~=nil,h.id..': the middle of the road and the AI line at the apex (2.6 m outside) are on the grate')
        check(on(h.side*(edge-.05),live_t)==nil and on(-h.side*6,live_t)==nil,h.id..': the outside lanes stay normal road')
        check((p.width or track.width)/2+wall-h.reach>=4.4,h.id..': at least 4.4 m of the asphalt on the outside stay free')
        check(on(h.side*(wall-h.reach/2),h.offset+.2)==nil,h.id..': a still grate is normal road')
        check(on(h.side*(wall-h.reach/2),live_t,true)==nil,h.id..': a kart in the air over it is not touched')
        -- what you see is where it shakes: the plates cover the footprint, each with its outline, the plates judder on the cycle and the outline grows with the warning
        local plates,warns,beacon,lo,hi,left,right=0,0,false,math.huge,-math.huge,math.huge,-math.huge
        for _,e in ipairs(require('game.worlds.metal.life')) do
            local c=e.environment_animation
            if c and c.hazard==h.id then
                local dx,dz=e.position[1]-p.x,e.position[3]-p.z
                local along,lateral=dx*math.sin(p.yaw)+dz*math.cos(p.yaw),dx*math.cos(p.yaw)-dz*math.sin(p.yaw)
                if e.asset=='iron-forge-grate' then
                    plates=plates+1;lo,hi=math.min(lo,along),math.max(hi,along);left,right=math.min(left,h.side*lateral),math.max(right,h.side*lateral)
                    check(c.judder and c.fixed and math.abs(e.position[2]-.005-(p.y or 0))<.05,h.id..': a plate lies on the road and shakes on the cycle')
                elseif e.asset=='iron-forge-grate-warn' then warns=warns+1;check(c.shadow and c.lamp and c.glow and e.unlit,h.id..': the outline grows with the warning, red while it warns and amber while it shakes')
                elseif e.asset=='iron-beacon' then beacon=c.lamp==true end
            end
        end
        check(plates==6 and warns==6 and beacon,h.id..': six plates, six outlines and a beacon')
        local tile,across=h.length/3,h.reach/2
        check(math.abs(lo-tile/2+h.length/2)<.05 and math.abs(hi+tile/2-h.length/2)<.05,h.id..': the plates cover the length of the footprint')
        check(math.abs(right+across/2-wall)<.05 and math.abs(left-across/2-(wall-h.reach))<.05,h.id..': the plates cover the footprint across the road')
        s.clock.time=0;s.hazard_hits[1]={};k.grip_scale,k.yaw_scale,k.traction_scale,k.lat_limit,k.speed_scale,k.charge_scale=nil,nil,nil,nil,nil,nil
    elseif h.kind=='grate' then
        -- Sprint 6 I01-T10 H2 Hot Grates, the heat slalom: a surface on the apex of each bend of the guitar descent S, over the middle of the road. While it glows a grounded
        -- kart on it loses grip and traction, runs wide, scrubs top speed and charges a drift faster (zones.grates, the grip window), nothing else: no hit, no push, no speed
        -- taken by itself, no reset; cold, in the air or on the outside lane (where the AI dodges to) it changes nothing.
        grates=grates+1
        check(math.abs(h.period*world.music.bpm/60-12)<.03 and h.telegraph>=1.0,h.id..': twelve beats with a telegraph of at least a second')
        check(h.grip==.55 and h.traction==.65 and h.steer==1.08 and h.lat==6 and h.speed==.85 and h.charge==1.5 and h.penalty==nil and h.push==nil,
            h.id..': the strong surface (grip .55, traction .65, steer 1.08, lateral 6 m/s^2, top speed .85, drift charge 1.5), never a hit')
        do      -- on the apex: the side of the grate is the inside of its bend
            local a,b,c=track.points[(h.node-3)%#track.points+1],p,track.points[h.node%#track.points+2]
            local turn=math.atan2(c.x-b.x,c.z-b.z)-math.atan2(b.x-a.x,b.z-a.z)
            turn=(turn+math.pi)%(2*math.pi)-math.pi
            check((turn>0 and 1 or -1)==h.side,h.id..': on the apex (inside) of its bend')
        end
        check(h.node>=track.marks.headstock and h.node<=track.marks.guitar_end,h.id..': on the guitar descent')
        local live,t_live=0
        for t=0,h.period,.01 do if gimmicks.extent(h,t+h.offset)>0 then live=live+.01;t_live=t_live or t end end
        check(live>=.6 and live<=2.0 and h.period-live-h.telegraph>=1.2,h.id..': live for '..string.format('%.2f',live)..' s per cycle with at least 1.2 s of quiet')
        local function on(lateral,t,air)
            s.clock.time=t;s.hazard_hits[1]={};stand(lateral);k.speed=20;k.vx,k.vz=math.sin(p.yaw)*20,math.cos(p.yaw)*20;k.grounded=not air
            k.grip_scale,k.yaw_scale,k.traction_scale,k.lat_limit,k.speed_scale,k.charge_scale=nil,nil,nil,nil,nil,nil
            local x,z,hit=k.x,k.z,false
            events.on(s.bus,'hazard_hit',function(d) if d.hazard_id==h.id then hit=true end end)
            gimmicks.collide(s,1);zones.grates(s,1)
            check(not hit and k.speed==20 and k.x==x and k.z==z,h.id..': a grate is never a hit and never moves or slows a kart by itself')
            return k.grip_scale,k.traction_scale,k.yaw_scale,k.lat_limit,k.speed_scale,k.charge_scale
        end
        local hot=t_live+h.offset+.2
        local entries=0
        events.on(s.bus,'grate_enter',function(d) if d.hazard_id==h.id then entries=entries+1 end end)
        s.zone_state[1]={}
        local g,tr,st,lat,sp,ch=on(h.side*(wall-h.reach/2),hot)
        check(math.abs(g-.55)<1e-9 and math.abs(tr-.65)<1e-9 and math.abs(st-1.08)<1e-9 and lat==6 and math.abs(sp-.85)<1e-9 and math.abs(ch-1.5)<1e-9,
            h.id..': a glowing grate takes grip and traction from a kart on it, caps its cornering, scrubs its top speed and charges its drift')
        on(h.side*(wall-h.reach/2),hot+.05)
        check(entries==1,h.id..': grate_enter fires once per entry ('..entries..')')
        check(on(h.side*(wall-h.reach+tuning.radius*.5+.05),hot)~=nil,h.id..': a kart with a wheel on the inner edge of the plate is on it')
        check(on(0,hot)~=nil,h.id..': the middle of the road is on the grate (the apex line has to choose)')
        check(on(-h.side*2.2,hot)==nil and on(-h.side*6,hot)==nil,h.id..': the outside lanes (the AI dodge lane at 2.2 m) stay normal road')
        check(on(h.side*(wall-h.reach/2),h.offset+.2)==nil,h.id..': a cold grate is normal road')
        check(on(h.side*(wall-h.reach/2),hot,true)==nil,h.id..': a kart in the air over it is not touched')
        local function road_at(node,metres)          -- road height `metres` along the lap from a node (query.height takes a fraction of one segment)
            local n=#track.points
            while metres<0 do node=(node-2)%n+1;metres=metres+track.points[node].length end
            while metres>track.points[node].length do metres=metres-track.points[node].length;node=node%n+1 end
            return query.height(track,node,metres/track.points[node].length)
        end
        -- what you see is where it grips: the plates (and their glow layers) cover the footprint, lie on the grade, and the glow follows the cycle
        local plates,glows,beacon,lo,hi=0,0,false,math.huge,-math.huge
        for _,e in ipairs(require('game.worlds.metal.life')) do
            local c=e.environment_animation
            if c and c.hazard==h.id then
                local dx,dz=e.position[1]-p.x,e.position[3]-p.z
                local along,lateral=dx*math.sin(p.yaw)+dz*math.cos(p.yaw),dx*math.cos(p.yaw)-dz*math.sin(p.yaw)
                if e.asset=='iron-hot-grate' then
                    plates=plates+1;lo,hi=math.min(lo,along),math.max(hi,along)
                    check(math.abs(h.side*lateral-(wall-h.reach/2))<.05 and math.abs(e.scale*6-h.reach)<.01,h.id..': a plate spans the footprint across the road')
                    check(e.pitch and math.abs(e.pitch-math.atan2(road_at(h.node,along-4)-road_at(h.node,along+4),8))<.02,h.id..': a plate lies on the grade')
                    check(math.abs(e.position[2]-.005-road_at(h.node,along))<.05,h.id..': a plate lies on the road')
                elseif e.asset=='iron-hot-grate-glow' then glows=glows+1;check(c.lamp and c.glow and e.unlit,h.id..': the glow layer is lit by the cycle')
                elseif e.asset=='iron-beacon' then beacon=c.lamp==true end
            end
        end
        check(plates==2 and glows==2 and beacon,h.id..': two plates, two glow layers and a beacon')
        local tile=h.length/2
        check(math.abs(lo-tile/2+h.length/2)<.05 and math.abs(hi+tile/2-h.length/2)<.05,h.id..': the plates cover the length of the footprint')
        s.clock.time=0;s.hazard_hits[1]={};k.grip_scale,k.yaw_scale,k.traction_scale,k.lat_limit,k.speed_scale,k.charge_scale=nil,nil,nil,nil,nil,nil
    elseif h.kind=='sweep' then
        -- Sprint 6 I01-T11 H3 Scaffold Sweeps: a light truss on a hub in the shoulder of the guitar body. Parked it lies along the barrier on the shoulder (a kart fits between it and
        -- the wall, none on the asphalt touches it); while it warns it creeps without hitting; out, it closes the side lane; the middle and the far lane are never touched.
        sweeps=sweeps+1
        check(math.abs(h.period*world.music.bpm/60-16)<.03 and h.telegraph>=1.0 and h.penalty==.7,h.id..': sixteen beats, a telegraph of at least a second, a hit costs 30 %')
        check(h.node>=track.marks.spiral_end and h.node<=track.marks.headstock,h.id..': on the guitar body and neck straight')
        local function at(forward,lateral)
            return p.x+math.sin(p.yaw)*forward+math.cos(p.yaw)*lateral,p.z+math.cos(p.yaw)*forward-math.sin(p.yaw)*lateral
        end
        local function touch(forward,lateral,t)
            s.clock.time=t;s.hazard_hits[1]={};k.x,k.z=at(forward,lateral);k.y=(p.y or 0)+.28;k.speed=20;k.vx,k.vz=math.sin(p.yaw)*20,math.cos(p.yaw)*20;k.grounded=true
            local x,z,hit=k.x,k.z,false
            events.on(s.bus,'hazard_hit',function(d) if d.hazard_id==h.id then hit=true end end)
            gimmicks.collide(s,1)
            return hit,math.abs(k.x-x)+math.abs(k.z-z)>1e-9
        end
        local start=h.offset+h.period-h.telegraph-h.strike-h.extended-h.retract
        local out=start+h.telegraph+h.strike+h.extended/2
        local half=(p.width or track.width)/2
        local moved,hit=false,false
        for f=h.along-h.arm-1,h.along+1,.25 do
            local hh,mm=touch(f,h.side*(half-tuning.radius),start-.05);hit=hit or hh;moved=moved or mm
            local gh,gm=touch(f,h.side*(wall-tuning.radius-.05),start-.05);hit=hit or gh;moved=moved or gm
            local wh,wm=touch(f,h.side*(half-tuning.radius),start+h.telegraph-.02);hit=hit or wh;moved=moved or wm
        end
        check(not hit and not moved,h.id..': parked and creeping it leaves the asphalt and the gap at the wall alone')
        local hh,hm=touch(h.along-h.arm*.6*math.cos(h.open),h.lateral-h.side*h.arm*.6*math.sin(h.open),out)
        check(hh and hm,h.id..': out, the truss hits a kart in the side lane')
        local ph,pm=touch(h.along-h.arm*.5,h.lateral,start-.05)
        check(pm and not ph,h.id..': the parked truss is a fixture: it pushes, it never hits')
        for t=0,h.period,.02 do
            for f=h.along-h.arm-1,h.along+1,.5 do
                local a,am=touch(f,0,t);local b,bm=touch(f,-h.side*4,t)
                check(not (a or am or b or bm),h.id..': the middle and the far lane stay open')
            end
        end
        check(math.abs(gimmicks.extent(h,out)-h.reach)<.01 and gimmicks.extent(h,start+.1)==0,h.id..': reach '..h.reach..' m from the wall while out, nothing while it warns')
        -- what you see is what hits: the truss's +x is the arm; the life entry's yaw (heading + 90 degrees) points it back up the road and `sign` = side turns it to the middle
        local part,fan,beacon
        for _,e in ipairs(require('game.worlds.metal.life')) do
            if e.id==h.id then part=e elseif e.id==h.id..'_warn' then fan=e elseif e.id==h.id..'_beacon' then beacon=e end
        end
        check(part and part.asset=='iron-scaffold-sweeper' and part.environment_animation.swing and part.environment_animation.axis=='y' and part.environment_animation.sign==h.side,h.id..': a turning life entry drives the truss')
        local hx,hz=at(h.along,h.lateral)
        check(math.abs(part.position[1]-hx)<.01 and math.abs(part.position[3]-hz)<.01,h.id..': the model stands on the hub of its footprint')
        for _,a in ipairs({0,.6,h.open}) do
            local Y=part.yaw+a*h.side                      -- quat_rotation_y(Y) turns the model's +x to (cos Y, -sin Y)
            local _,_,dx,dz=gimmicks.sweep_state({along=0,lateral=0,side=h.side,open=a,creep=a,period=1,telegraph=.1,strike=.1,extended=.7,retract=.1},.5)
            local wx,wz=math.sin(p.yaw)*dx+math.cos(p.yaw)*dz,math.cos(p.yaw)*dx-math.sin(p.yaw)*dz
            check(math.abs(math.cos(Y)-wx)<.01 and math.abs(-math.sin(Y)-wz)<.01,h.id..': the model turns the same way as its solid truss')
        end
        check(fan and fan.environment_animation.shadow and math.abs(fan.position[1]-hx)<.01,h.id..': the light fan grows from the hub')
        check(beacon and beacon.environment_animation.lamp,h.id..': its own beacon on the barrier')
        s.clock.time=0;s.hazard_hits[1]={}
    else
        jets=jets+1
        check(h.cue=='flame' and h.penalty and h.penalty>=.8 and (h.push or 0)<=6,h.id..': a flame jet costs a little speed and kicks softly')
        check(math.abs(h.period*world.music.bpm/60-10)<.03 and h.telegraph>=1.0,h.id..': ten beats and a telegraph of at least a second')
        -- It stands on the inside of the sweep it guards, and is harmless at the pilot flame, live for 0.6-2.0 s per cycle, quiet for at least 1.2 s.
        check(math.abs(h.side)==1,h.id..': on one side of the road')
        local live=0
        for t=0,h.period,.01 do if gimmicks.extent(h,t+h.offset)>0 then live=live+.01 end end
        check(live>=.6 and live<=2.0 and h.period-live-h.telegraph>=1.2,h.id..': live for '..string.format('%.2f',live)..' s per cycle with at least 1.2 s of quiet')
        local t_live
        for t=0,h.period,.01 do if gimmicks.extent(h,t+h.offset)>0 then t_live=t;break end end
        s.clock.time=t_live+h.offset+.1; s.hazard_hits[1]={}; stand(h.side*(wall-h.reach/2)); local speed=k.speed; k.speed=20; k.vx,k.vz=0,0; k.grounded=true
        gimmicks.collide(s,1)
        check(math.abs(k.speed-20*h.penalty)<1e-6 or h.push>0,h.id..': a live flame costs its speed factor once')
        s.clock.time=0; s.hazard_hits[1]={}
    end
end
check(presses>=5,'the Steelworks has at least five presses')
check(lifts==2,'two lifting road barriers stand in the Amp Canyon')
check(jets==2,'two stage pyro jets stand in the arena sweep')
check(hammers==2,'two Resonance Hammers stand in the backstage sweep')
check(grates==2,'two Hot Grates lie in the guitar descent S')
check(sweeps==2,'two Scaffold Sweeps stand on the guitar body')
check(forges==1,'one Forge Grate lies at the turn-in of the finale')
do      -- the wave: both trusses on the same side, at the first and the third light mast of the body, the second six beats behind the first
    local w={}
    for _,h in ipairs(track.timed_hazards) do if h.kind=='sweep' then w[#w+1]=h end end
    table.sort(w,function(a,b) return a.node<b.node end)
    local gap=track.points[w[2].node].distance-track.points[w[1].node].distance
    check(w[1].side==w[2].side and gap>45 and gap<65,'the Scaffold Sweeps stand on one side 45-65 m apart ('..string.format('%.1f',gap)..' m)')
    local pace=gap/24/(60/world.music.bpm)                  -- beats a kart at the 24 m/s pace of the straight needs between them
    check(math.abs((w[2].offset-w[1].offset)*world.music.bpm/60-6)<.03 and math.abs(pace-6)<.5,'the second truss swings six beats after the first, with the pack ('..string.format('%.1f',pace)..' beats apart)')
end
do      -- the heat slalom: the two grates lie on opposite apexes, far enough apart to change sides (two rows of the hazard contract), the second 5 beats behind the first
    local g={}
    for _,h in ipairs(track.timed_hazards) do if h.kind=='grate' then g[#g+1]=h end end
    table.sort(g,function(a,b) return a.node<b.node end)
    local gap=track.points[g[2].node].distance-track.points[g[1].node].distance
    check(g[1].side==-g[2].side and gap>40 and gap<60,'the Hot Grates lie on opposite apexes 40-60 m apart ('..string.format('%.1f',gap)..' m)')
    check(math.abs((g[2].offset-g[1].offset)*world.music.bpm/60-5)<.03,'the second grate runs five beats behind the first')
end

-- Shortcuts: the Foundry Lane (a walled ground corridor) and the Backstage Bridge (Sprint 6 I01-T06: walled ramps, an open deck over a closed pit) sit between
-- mandatory gates, never skip one and save time on the map.
local backstage,amp=route('backstage_cut'),route('amp_cut')
check(backstage and amp,'Foundry Lane and Backstage Bridge exist')
check(amp.kind=='corridor' and backstage.kind=='bridge' and backstage.deck_pit~=nil,'the Foundry Lane is a corridor, the Backstage Bridge a bridge over a pit')
for _,r in ipairs({backstage,amp}) do
    check(r.wall_penalty~=nil,r.id..': its walls carry a wall penalty')
    for _,g in ipairs(track.checkpoints) do check(not (g.node>r.node and g.node<r.exit_node),r.id..': no mandatory gate inside the route') end
    local main=0
    for n=r.node,r.exit_node-1 do main=main+track.points[n].length end
    local cut=0
    for i=1,#r.points-1 do cut=cut+math.sqrt((r.points[i+1].x-r.points[i].x)^2+(r.points[i+1].z-r.points[i].z)^2) end
    check(cut<main*.9,r.id..': the corridor is a real shortcut ('..string.format('%.0f',cut)..' m against '..string.format('%.0f',main)..' m)')
end
check(backstage.width<=amp.width and backstage.exit_strength>=amp.exit_strength,'the Backstage Bridge is the narrower, bigger shortcut')

-- The elevated Guitar Bridge: climbs gently, never exceeds the grade rule and is a deck, not terrain.
local guitar_lo,guitar_hi
for i,z in ipairs(track.art_zones) do if z.id=='guitar' then guitar_lo,guitar_hi=z.nodes[1],z.nodes[2] end end
local top=0
for n=guitar_lo,guitar_hi do top=math.max(top,track.points[n].y or 0) end
check(top>=12.5 and top<=13.5,'the guitar deck crests about 13 m above the arena')
check(math.abs(track.points[1].y or 0)<.01 and math.abs(track.points[#track.points].y or 0)<.01,'the lap starts and ends at ground level')
local neck=track.points[track.marks.headstock]
check(query.surface(track,neck.x,neck.z,neck.y+.28)=='road' and query.surface(track,neck.x,neck.z,0)=='offroad','neck is road, terrain below it is not')
-- A kart that fell off the neck is recovered onto the deck above, without gate credit.
local d=s.race.drivers[1]
local gate=1
for i,g in ipairs(track.checkpoints) do if g.node<=track.marks.headstock then gate=i end end
d.last_gate,d.next_gate,d.passed=gate,gate%#track.checkpoints+1,gate-1
k.x,k.z,k.y=neck.x+10,neck.z,.28
local passed=d.passed
runtime.respawn(s,1)
local node,along=query.nearest(track,k.x,k.z,k.y)
check(d.passed==passed and k.y>=query.height(track,node,along),'recovery from the ground below the neck lands on the deck, no credit')

-- Overpass: the loading spiral crosses over the canyon exit. A kart is matched to the deck it is on, never recovered or
-- ranked from the other level, and no gate sits inside the crossing.
check(track.layered and #track.crossings==1,'one overpass: the guitar spiral over the canyon exit')
local cross=track.crossings[1]
local deck,low,lowd=nil,nil,math.huge
for u=cross.upper[1],cross.upper[2] do
    for n=cross.lower[1],cross.lower[2] do
        local a,p=track.points[u],track.points[n]; local dd=math.sqrt((p.x-a.x)^2+(p.z-a.z)^2)
        if dd<lowd then deck,low,lowd=a,n,dd end
    end
end
local lowp=track.points[low]
check(lowd<5 and deck.y-(lowp.y or 0)>=cross.clearance,'the overpass deck lies directly above the canyon exit road')
check(cross.clearance>=7,'at least 7 m of free height under the deck')
check(deck.y-(lowp.y or 0)<=14,'the deck is not absurdly high above the road below')
local function within(n,range) return n>=range[1] and n<=range[2] end
local up_node=query.nearest(track,deck.x,deck.z,deck.y+.28)
local low_node=query.nearest(track,deck.x,deck.z,(lowp.y or 0)+.28)
check(within(up_node,cross.upper) and within(low_node,cross.lower),'a kart is matched to the deck it is on')
check(query.surface(track,deck.x,deck.z,deck.y+.28)=='road' and query.surface(track,deck.x,deck.z,(lowp.y or 0)+.28)=='road','both levels are road')
for _,g in ipairs(track.checkpoints) do
    check(not (within(g.node,{cross.upper[1]+10,cross.upper[2]-10}) or within(g.node,{cross.lower[1]+10,cross.lower[2]-10})),'no gate inside the overpass footprint')
end
local gate={x=lowp.x,z=lowp.z,y=lowp.y or 0,nx=math.sin(lowp.yaw),nz=math.cos(lowp.yaw),width=30,layered=true}
local bx,bz=lowp.x+gate.nx*2,lowp.z+gate.nz*2
check(query.crossed(gate,lowp.x-gate.nx*2,lowp.z-gate.nz*2,bx,bz,(lowp.y or 0)+.28),'a gate on the lower road is crossed by a kart on the lower road')
check(not query.crossed(gate,lowp.x-gate.nx*2,lowp.z-gate.nz*2,bx,bz,deck.y+.28),'the same line crossed on the deck above does not count')
-- Grounded on the lower road under the deck is not a fall, and it stays on the lower road.
local recovered=0
events.on(s.bus,'recovery',function(e) if e.driver_id==1 then recovered=recovered+1 end end)
local idle={throttle=0,brake=0,steer=0,drift=false,jump=false}
k.x,k.z,k.y,k.vx,k.vz=lowp.x,lowp.z,(lowp.y or 0)+.28,0,0
for _=1,180 do runtime.step(s,idle,1/60,false) end
check(recovered==0 and k.y<2.5,'a kart under the overpass is not recovered and stays on the lower road')
-- Progress under the deck follows the lower road, progress on the deck follows the deck.
local function progress_at(x,z,y)
    k.x,k.z,k.y=x,z,y; manager.rank(s.race,s.karts)
    return s.race.drivers[1].node
end
check(within(progress_at(deck.x,deck.z,deck.y+.28),cross.upper),'ranking on the deck reads deck nodes')
check(within(progress_at(deck.x,deck.z,(lowp.y or 0)+.28),cross.lower),'ranking under the deck reads road nodes')

-- Speaker Jump: two ramps on one flat approach, the risk ramp pays only with a perfect landing.
local normal,risk
for _,r in ipairs(track.ramps) do if r.route then elseif r.variant=='normal' then normal=r else risk=r end end      -- road ramps only (the Backstage Step kicker is a route ramp)
check(normal and risk and risk.height>normal.height and risk.width<normal.width,'a wide safe ramp and a narrow high risk ramp')
check(#track.landing_zones==2,'one landing strip per ramp')
for _,z in ipairs(track.landing_zones) do
    check(z.finish-z.start>=18,z.id..': the landing strip is generous')
    local pad=track.points[z.node]
    check(math.abs((pad.y or 0)-(track.points[track.marks.landing_end].y or 0))<.01,z.id..': the landing deck lies on the plateau')
end

-- Every authored recovery stays inside its validated interval, on a road, above its deck, clear of the presses.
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
    local rn,ra=query.nearest(track,k.x,k.z,k.y)
    check(k.y>=query.height(track,rn,ra),'recovery is above its selected deck')
    for _,h in ipairs(track.timed_hazards) do
        check((rn-(h.node-4))%#track.points>5,'recovery node '..r.node..' is not in or right before the footprint of '..h.id)
    end
end
-- Gate integrity under contact: a kart bumped across a gate plane between two steps (kart against kart, wall response) must still
-- be credited, a teleport must not. Found by an 8-kart field in which one bump on the Speaker Jump gate cost a whole extra lap.
do
    local gates=track.checkpoints
    for i,g in ipairs(gates) do
        local y=(track.points[g.node].y or 0)+.28
        local function stage(distance)
            d.laps,d.next_gate,d.last_gate=0,i,(i-2)%#gates+1
            d.passed=i-1
            k.x,k.z,k.y=g.x+g.nx*distance,g.z+g.nz*distance,y
            k.vx,k.vz,k.vy,k.speed,k.grounded=0,0,0,0,true
            k.end_x,k.end_z=nil,nil
        end
        local expected=i%#gates+1
        stage(-.1); runtime.step(s,idle,1/60,false)
        check(d.next_gate==i,'gate '..i..': a kart parked just before the plane has not crossed it')
        k.x,k.z=g.x+g.nx*.12,g.z+g.nz*.12                 -- a 0.22 m contact push over the plane between two steps
        runtime.step(s,idle,1/60,false)
        check(d.next_gate==expected,'gate '..i..': a push across the plane between two steps is credited')
        stage(-.1); runtime.step(s,idle,1/60,false)
        k.x,k.z=g.x+g.nx*6,g.z+g.nz*6                     -- a 6 m move is a teleport
        runtime.step(s,idle,1/60,false)
        check(d.next_gate==i,'gate '..i..': a teleport over the plane is not credited')
        stage(-.1); runtime.step(s,idle,1/60,false)
        runtime.respawn(s,1)
        runtime.step(s,idle,1/60,false)
        check(d.next_gate==i and d.passed==i-1,'gate '..i..': a respawn never validates the gate')
    end
end
-- Sprint 6 I01-T07: the IRON LEAP pit (track.deck_gaps) in the analytical model: the deck beyond `inner` is a hole down to the terrain, the safe bridge
-- beside it is deck, and the pit walls act only inside the pit (a strip without an outer bound once caught every kart on the track).
do
    local harness=require 'tests.lap_harness'
    local g=track.deck_gaps and track.deck_gaps[1]
    check(g and g.id=='iron_leap_pit' and g.ramp=='speaker_risk','iron leap: the pit behind the risk ramp is declared')
    local m=track.points[g.from_node+2]
    local c,sn=math.cos(m.yaw),math.sin(m.yaw)
    local function at(lat) return m.x+c*g.side*lat,m.z-sn*g.side*lat end
    local deck=m.y or 0
    local bx,bz=at(g.inner-1.5)
    check(math.abs(environment.ground(bx,deck+.3,bz)-deck)<.05,'iron leap: the safe bridge beside the pit is deck')
    local px,pz=at(g.inner+3)
    check(environment.ground(px,deck+.3,pz)<deck-3,'iron leap: the pit is a hole in the deck, down to the terrain')
    local kart={x=px,z=pz,y=0,vx=0,vz=0,vy=0,speed=0,grounded=true}
    local rx,rz=at(g.inner+.2)
    kart.x,kart.z=rx,rz
    harness.clamp_walls(track,kart,nil,1)
    local lat=g.side*((kart.x-m.x)*c-(kart.z-m.z)*sn)
    check(lat>=g.inner+.5,'iron leap: a kart in the pit is held off the rail of the bridge')
    local a0=track.points[g.from_node]                 -- 0.3 m into the pit along, where the end wall acts
    local far={x=a0.x+math.sin(a0.yaw)*.3+math.cos(a0.yaw)*g.side*60,z=a0.z+math.cos(a0.yaw)*.3-math.sin(a0.yaw)*g.side*60,y=0,vx=0,vz=0,vy=0,speed=0,grounded=true}
    local fx,fz=far.x,far.z
    harness.clamp_walls(track,far,nil,1)
    check(far.x==fx and far.z==fz,'iron leap: the pit walls do not act 60 m beside the track')
end
-- Sprint 6 I01-T08: the BACKSTAGE STEP (jump J2), a bridge route beside the forge twist with its own kicker over a closed cable trench. Gate 13 moved from the
-- twist to two nodes before the fork (18 gates stay); a kart that falls short stays in the trench (the end wall under the platform's face), a kart on the
-- platform is not touched by it.
do
    local harness=require 'tests.lap_harness'
    local step=route('backstage_step')
    check(step and step.kind=='bridge' and step.deck_pit~=nil and step.label=='BACKSTAGE STEP','backstage step: a bridge route over a closed pit')
    local kicker
    for _,r in ipairs(track.ramps) do if r.route=='backstage_step' then kicker=r end end
    check(kicker and kicker.id=='step_kicker' and step.points[kicker.point+1].air,'backstage step: its kicker launches into the airborne legs')
    local airs={}
    for i,p in ipairs(step.points) do if p.air then airs[#airs+1]=i; check(p.open,'backstage step: an airborne leg lies over the open trench') end end
    check(#airs==2,'backstage step: two airborne legs, the kicker and the gap')
    check(step.ai_min_speed>=18 and step.ai_trait=='jump_confidence','backstage step: the AI takes it only fast and confident')
    local gates={}
    for _,g in ipairs(track.checkpoints) do gates[g.node]=true end
    check(#track.checkpoints==18 and gates[step.node-2] and not gates[236],'backstage step: gate 13 stands two nodes before the fork, 18 gates stay')
    local run=0
    for n=step.node-2,step.node-1 do run=run+track.points[n].length end
    check(run>=10,'backstage step: the AI has 10 m from gate 13 to the mouth ('..string.format('%.1f',run)..' m)')
    local a,b=step.points[airs[2]],step.points[airs[2]+1]
    local len=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2)
    local fx,fz=(b.x-a.x)/len,(b.z-a.z)/len
    local mx,mz=a.x+fx*len*.5,a.z+fz*len*.5
    check(environment.ground(mx,b.y+.3,mz)<.5,'backstage step: the trench under the gap is the ground, no deck')
    check(environment.ground(b.x+fx*1.5,b.y+.3,b.z+fz*1.5)>b.y-.1,'backstage step: the landing platform is a deck at the lip height')
    local low={x=a.x+fx*(len-.3),z=a.z+fz*(len-.3),y=.3,vx=fx*10,vz=fz*10,vy=0,speed=10,grounded=true}
    harness.clamp_corridor(s,low,1)
    check(((low.x-a.x)*fx+(low.z-a.z)*fz)<len-.3-1e-3,'backstage step: a kart in the trench is held by the wall under the platform face')
    local high={x=a.x+fx*(len-.3),z=a.z+fz*(len-.3),y=b.y+.28,vx=fx*10,vz=fz*10,vy=-1,speed=10,grounded=false}
    local hx,hz=high.x,high.z
    harness.clamp_corridor(s,high,1)
    check(high.x==hx and high.z==hz,'backstage step: a kart flying onto the platform is not stopped by the trench wall')
end
print('IRON CHORUS PASS: '..checks..' press, shortcut, guitar deck, overpass, jump and recovery assertions')
return checks
