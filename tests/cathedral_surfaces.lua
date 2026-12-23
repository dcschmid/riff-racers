-- Cathedral Circuit SURFACES, WEATHER AND READABILITY (Sprint 6 C03-T14). Nothing here is a second weather engine or a new grip: it pins what the track's surfaces are today and that every place
-- where the road can lose grip is announced before the kart gets there.
--   * the grip sources of the track are exactly: the weather road (global, a rain ladder that ENDS at `rain`: no heavy rain, no snow, no day and night), the 15 puddles, the two Stage Fog
--     fields (H2) and the Stone Drips field (H4) (docs/grip-contract.md); stone, ramps, galleries and the two cuts change sound and look, never grip (`grip_zones` is absent)
--   * a puddle is aquaplaning above 17 m/s: it lies inside the road, under no roof (the nave keeps its road drier), clear of every hazard footprint, ramp, landing, pad and the pit mouth, and never on the pit lane
--   * the planner spread the fill thresholds up to .86, but this track's wettest road is .85 (`rain`): a puddle fills with smooth(thr, thr + fill_span, wetness), so three of them (nodes 98, 237 and 248)
--     stay empty or a film. They are listed here: a changed ladder or threshold must change this list on purpose
--   * and it is READABLE: the road shader adds the reflection of a light pool to standing water (lowpoly.fp `pool_spec`), so every puddle outside the coloured light of the apse windows (nodes 69, 76, 81)
--     has one Cold Silver pool of its own on its place, static, that shines as far as its puddle is filled (`puddle`, game/render/lighting.lua)
--   * a pool that gives no light takes no light slot from a torch: on a dry road, and on the tiers without road reflections, the picked lights are the same as without the puddle pools
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local puddles=require 'game.core.weather.puddles'
local shelter=require 'game.core.weather.shelter'
local weather=require 'game.content.foundation.weather'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.cathedral_of_ash.track'
local checks=0
local function hyp(a,b) return math.sqrt(a*a+b*b) end
local function check(v,m) assert(v,m); checks=checks+1 end
local function smooth(low,high,x) local t=(x-low)/(high-low); t=t<0 and 0 or t>1 and 1 or t; return t*t*(3-2*t) end
local environment=require('tests.lap_harness').environment(track)
runtime.new(world,track,environment)                          -- prepares the node headings (query.prepare) the puddle places need
local N=#track.points
local function circ(a,b) local d=math.abs(a-b)%N; return math.min(d,N-d) end
local dist={0}
for i=1,N do local a,b=track.points[i],track.points[i%N+1]; dist[i+1]=dist[i]+hyp(b.x-a.x,b.z-a.z) end
local LENGTH=dist[N+1]
local function along(a,b) local d=math.abs(dist[a]-dist[b]); return math.min(d,LENGTH-d) end

-- 1. The weather of the track: a rain ladder that ends at `rain`
local profile=weather.profiles.cathedral_of_ash
local cap=0
for _,state in ipairs(profile.allowed_weather) do
    local s=weather.states[state]
    check(s.snow_cap==0,'Cathedral weather has no snow ('..state..')')
    check(state~='heavy_rain','Cathedral weather has no heavy rain')
    if s.wet_cap>cap then cap=s.wet_cap end
end
check(profile.ladder=='rain' and profile.targets.intense==0,'the Cathedral is a rain track whose weather never gets intense')
check(cap==weather.states.rain.wet_cap and cap<1,'the wettest road of the track is the `rain` state ('..cap..')')
for _,state in ipairs{'drizzle','light_rain','rain'} do
    local found=false
    for _,s in ipairs(profile.allowed_weather) do if s==state then found=true end end
    check(found,state..' is a state of the Cathedral ladder (the three wet test cases)')
end

-- 2. The grip sources of the track
check(track.grip_zones==nil or #track.grip_zones==0,'the Cathedral Circuit has no grip zones: stone, ramps, galleries and the cuts change look and sound, never grip')
local grates,fog,drips={}, {}, {}
for _,h in ipairs(track.timed_hazards) do
    if h.kind=='grate' then
        grates[#grates+1]=h
        check(h.cue=='fog' or h.cue=='drips','a grate on this track is Stage Fog or Stone Drips ('..h.id..')')
        check((h.grip or 1)<1,h.id..': a grate takes grip, so it has a cue and a telegraph')
        check(h.telegraph and h.telegraph>=2.0,h.id..': the warning lasts at least two seconds ('..tostring(h.telegraph)..')')
        if h.cue=='fog' then fog[#fog+1]=h else drips[#drips+1]=h end
    end
end
check(#grates==3 and #fog==2 and #drips==1,'three grates: two Stage Fog (H2), one Stone Drips (H4)')

-- 3. The puddles
local list=puddles.build(track)
local data=weather.puddles.cathedral_of_ash
check(#data==15 and #list==15,'the Cathedral Circuit has 15 puddles ('..#list..')')
-- Engine races (12 karts, rain): water on the outside of the first bend after nave_boost threw karts into the outer wall at node 31 (20 hard hits in three races, 0 without it).
for _,p in ipairs(list) do check(p.node<20 or p.node>40,'no standing water in the bend after nave_boost (nodes 20-40), found one at '..p.node) end
-- (C03-T16) Two long engine races in rain (headliner 7 laps, legendary set 11): puddle 179 lay 15 m before the fallen column (node 180, `debris_3`) on the same side; a kart in each aquaplaned there (27 and 24 m/s), hit the
-- column (impact 15 and 19) and was set back. No standing water on the run to it.
for _,p in ipairs(list) do check(p.node<170 or p.node>181,'no standing water on the run to the fallen column (nodes 170-181), found one at '..p.node) end
-- (Rework package after C03-T16) Puddle 105 pushed karts into the wall of the ring in three of eight rain races of the acceptance (four hits, no reset).
for _,p in ipairs(list) do check(p.node<100 or p.node>112,'no standing water before the ring bend at nodes 105-112, found one at '..p.node) end
local roof=shelter.build('cathedral_of_ash')
check(#roof==1,'one roofed place: the nave')
local dead={}
for i,p in ipairs(list) do
    local pt=track.points[p.node]
    local half=(pt.width or track.width)/2
    check(math.abs(p.lateral)+p.radius<=half,'puddle '..p.node..': inside the road ('..string.format('%.2f',math.abs(p.lateral)+p.radius)..' of '..half..' m)')
    check(math.abs(pt.y or 0)<17,'puddle '..p.node..': a sane height')
    check(shelter.factor(roof,p.x,p.y,p.z)==0,'puddle '..p.node..': not under the roof of the nave (rain does not fall there, the road is drier)')
    local length_half=p.radius*p.aspect
    for _,h in ipairs(track.timed_hazards) do
        check(circ(h.node,p.node)>4,'puddle '..p.node..': more than 4 nodes from hazard '..h.id)
        local gap=along(h.node,p.node)-length_half-(h.length or 6)/2
        check(gap>=10,'puddle '..p.node..': at least 10 m of road between its edge and the footprint of '..h.id..' (gap '..string.format('%.1f',gap)..' m)')
    end
    for _,pad in ipairs(track.boost_pads) do check(circ(pad.node,p.node)>=5,'puddle '..p.node..': a boost pad is at least 5 nodes away') end
    for _,r in ipairs(track.ramps) do if r.node then check(circ(r.node,p.node)>=9,'puddle '..p.node..': a ramp is at least 9 nodes away') end end
    for _,l in ipairs(track.landing_zones or {}) do check(circ(l.node,p.node)>=10,'puddle '..p.node..': a landing zone is at least 10 nodes away') end
    for _,c in ipairs(track.shortcuts or {}) do
        check(circ(c.node,p.node)>=5 and circ(c.exit_node,p.node)>=5,'puddle '..p.node..': clear of the mouths of '..c.id)
    end
    check(circ(track.pitlane.entry_node,p.node)>8 and circ(track.pitlane.exit_node,p.node)>8,'puddle '..p.node..': clear of the pit mouths')
    check(not require('game.core.track.pitlane').contains(track,p.x,p.z),'puddle '..p.node..': not on the pit lane')
    -- can it fill on this track? (the curve of puddles.update: smooth(thr, thr + fill_span, wetness))
    local fill=smooth(p.thr,math.min(1,p.thr+weather.puddle.fill_span),cap)
    if fill<.5 then dead[#dead+1]=p.node end
end
-- the planner spread the thresholds to .86 for a heavy-rain track; this track tops out at .85
table.sort(dead)
check(#dead==3 and dead[1]==98 and dead[2]==237 and dead[3]==248,'exactly the puddles at nodes 98, 237 and 248 cannot fill beyond a film in the wettest weather of this track (found '..table.concat(dead,',')..')')
local order={}
for i,p in ipairs(list) do order[i]=p end
table.sort(order,function(a,b) return a.node<b.node end)
for i=1,#order do
    local a,b=order[i],order[i%#order+1]
    check(along(a.node,b.node)>=45,'puddles '..a.node..' and '..b.node..' are at least 45 m apart: a puddle is an event, not a texture (the planner keeps 50)')
end
-- two puddles on opposite sides must never close the road: a dry line stays free
for i=1,#order do
    for j=i+1,#order do
        local a,b=order[i],order[j]
        if along(a.node,b.node)<80 and a.lateral*b.lateral<0 then
            local gap=along(a.node,b.node)-a.radius*a.aspect-b.radius*b.aspect
            check(gap>=30,'puddles '..a.node..' and '..b.node..' lie on opposite sides: '..string.format('%.0f',gap)..' m of clear road between their edges')
        end
    end
end

-- 4. Every puddle is readable: a Cold Silver pool of its own, or the coloured light of the apse windows
local depth=require 'game.core.environment.depth'
local glass=depth.accents(track)
local function in_glass(p) for _,g in ipairs(glass) do if hyp(g.position[1]-p.x,g.position[3]-p.z)<g.radius*math.sqrt(2.6) then return true end end return false end
local pools,silver={}, {}
for _,l in ipairs(track.light_pools) do if l.puddle then silver[#silver+1]=l else pools[#pools+1]=l end end
local bare={}
for _,p in ipairs(list) do
    local own
    for _,l in ipairs(silver) do if l.puddle==p.node then check(own==nil,'puddle '..p.node..' has one pool, not two'); own=l end end
    if in_glass(p) then
        bare[#bare+1]=p.node
        check(own==nil,'puddle '..p.node..' glows in the light of the apse windows: no second pool')
    else
        check(own,'puddle '..p.node..' has a pool of its own')
        local off,high=hyp(own.position[1]-p.x,own.position[3]-p.z),own.position[2]-p.y
        check(off<=.6,'puddle '..p.node..' has its pool on its place (off by '..string.format('%.2f',off)..' m)')
        check(high>=.3 and high<=.7,'puddle '..p.node..': its pool light is 0.3-0.7 m over the road, a higher one is mirrored metres in front of the water ('..string.format('%.2f',high)..')')
    end
end
table.sort(bare)
check(table.concat(bare,',')=='69,76,81','the three apse puddles stand in the light of the windows ('..table.concat(bare,',')..')')
check(#silver==#list-#bare,'no pool without its puddle ('..#silver..')')
for _,l in ipairs(silver) do
    check(l.music.energy==0 and l.music.pulse==0,'a puddle pool is static: no pulse, no music entry')
    check(l.color[3]>=l.color[2] and l.color[2]>=l.color[1] and l.color[3]>=.95 and l.color[1]>=.6 and l.color[1]<=.85,'Cold Silver of the palette (a cool white-blue, never a warning colour)')
    check(l.intensity>=.3 and l.intensity<=.5,'restrained: a glint, not a lamp ('..l.intensity..')')
    check(l.radius>=8 and l.radius<=9.5,'the pool is a small patch of light around one puddle ('..l.radius..' m)')
end

-- 5. The real game/render/lighting.lua: a dark pool takes no light slot, a full puddle shines before the kart reaches it
do
    local saved={}
    for _,name in ipairs{'game.render.quality','game.core.preferences.runtime','game.core.audio.presentation','game.render.lighting'} do saved[name]=package.loaded[name] or false; package.loaded[name]=nil end
    local old_vmath=vmath
    vmath={vector3=function(x,y,z) return {x=x,y=y,z=z} end,vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end,
        normalize=function(v) local l=math.sqrt(v.x*v.x+v.y*v.y+v.z*v.z); return {x=v.x/l,y=v.y/l,z=v.z/l} end}
    local tier={}
    package.loaded['game.render.quality']={current=function() return tier end}
    package.loaded['game.core.preferences.runtime']={get=function() return true end}                        -- reduced flashing: no flicker, a stable comparison
    package.loaded['game.core.audio.presentation']={values=function() return 1,1,0 end}
    local bridge=require 'game.core.session'
    local old_current,old_presentation=bridge.current,bridge.presentation
    local lighting=require 'game.render.lighting'
    local rig=require('game.core.overlay').apply(world,require 'game.worlds.metal.cathedral_of_ash.overlay')
    local kart={x=0,y=0,z=0,yaw=0}
    local function scene(lights,wet)
        local water=puddles.build(track)
        puddles.update(water,{enabled=true,road_wetness=wet,snow_amount=0})
        local s={track=setmetatable({light_pools=lights},{__index=track}),world=rig,karts={kart},humans={},clock={time=0},weather={enabled=true,road_wetness=wet},puddles=water}
        local self,constants={}, {}
        lighting.init(constants)
        return function()
            bridge.current,bridge.presentation=s,s
            lighting.apply(self,constants,{m03=0,m13=0,m23=0})
            local lit={}
            for i=1,6 do local p,c=constants.pool_pos[i],constants.pool_col[i]; if c.w>1e-3 then lit[string.format('%.2f/%.2f/%.2f',p.x,p.y,p.z)]=c.w end end
            return lit
        end
    end
    local function at(p,back)                                                                              -- the kart on the centre line, exactly `back` metres before a puddle
        local i,run=p.node,0
        while run<back do local b=i; i=(i-2)%N+1; run=run+hyp(track.points[b].x-track.points[i].x,track.points[b].z-track.points[i].z) end
        local a,b=track.points[i],track.points[i%N+1]
        local f=(run-back)/hyp(b.x-a.x,b.z-a.z)
        kart.x,kart.y,kart.z,kart.yaw=a.x+(b.x-a.x)*f,a.y or 0,a.z+(b.z-a.z)*f,math.atan2(b.x-a.x,b.z-a.z)
    end
    for _,case in ipairs{{'HIGH dry',6,1,0},{'MEDIUM dry',4,1,0},{'HIGH drizzle on empty puddles',6,1,.26},{'LOW rain',3,0,cap},{'PERFORMANCE rain',2,0,cap}} do
        tier.lights,tier.reflections=case[2],case[3]
        local without,with=scene(pools,case[4]),scene(track.light_pools,case[4])
        for i=1,N do
            local a,b=track.points[i],track.points[i%N+1]
            kart.x,kart.y,kart.z,kart.yaw=a.x,a.y or 0,a.z,math.atan2(b.x-a.x,b.z-a.z)
            local x,y,same=without(),with(),true
            for key,w in pairs(x) do if math.abs(w-(y[key] or 0))>1e-6 then same=false end end
            for key in pairs(y) do if not x[key] then same=false end end
            check(same,case[1]..': the lights at node '..i..' are the same as without the puddle pools')
        end
    end
    local wet=scene(track.light_pools,cap)
    for _,p in ipairs(list) do
        local own
        for _,l in ipairs(silver) do if l.puddle==p.node then own=l end end
        local fill=smooth(p.thr,math.min(1,p.thr+weather.puddle.fill_span),cap)
        if own and fill>=.5 then
            for _,case in ipairs{{'HIGH',6,50},{'MEDIUM',4,35}} do                                            -- 50 m = 1.9 s, 35 m = 1.3 s at the 27 m/s of the fast stretches
                tier.lights,tier.reflections=case[2],1
                at(p,case[3])
                local lit=wet()[string.format('%.2f/%.2f/%.2f',own.position[1],own.position[2],own.position[3])] or 0
                check(lit>=own.intensity*fill*.95 and lit<=own.intensity*fill+1e-6,'puddle '..p.node..', '..case[1]..': '..case[3]..' m before it its pool shines as far as the puddle is filled ('..string.format('%.2f of %.2f',lit,own.intensity*fill)..')')
            end
        end
    end
    bridge.current,bridge.presentation=old_current,old_presentation
    vmath=old_vmath
    for name,module in pairs(saved) do package.loaded[name]=module or nil end
end
print(string.format('CATHEDRAL SURFACES PASS %d checks (%d puddles, %d cannot fill, %d pools, %d grates)',checks,#list,#dead,#silver,#grates))
