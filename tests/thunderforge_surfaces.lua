-- Thunderforge SURFACES, WEATHER AND READABILITY (Sprint 6 T04-T14). No second weather engine and no new grip: it pins what takes grip on this track today and that each of those places shows before a kart gets there.
--   * the grip sources are exactly the weather road (a rain ladder up to `heavy_rain`; the track is always a night of storm, there is no snow and no day), the eight puddles and the two Steam Vents (H2).
--     The Stormwalk wind carries a kart and takes no grip; steel, ramps, the bridge deck and the cuts change sound and look, never grip
--   * a puddle is aquaplaning above 17 m/s. It pulls a kart toward its wetter side, so a kart that runs wide and grazes the INNER edge of water on the outside of a bend is pulled into the wall: 70, 154 and 229 lie on the
--     rim of the road, outside the reach of the field (docs/worlds/machine-reign.md)
--   * and it is READABLE: every puddle has one electric white light of its own (lowpoly.fp `pool_spec` mirrors it in standing water), which shines as far as the water stands (`puddle`, game/render/lighting.lua)
--   * a light without water takes no slot from a beacon: dry road, empty puddles and the tiers without road reflections pick the same lights as without the puddle lights
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local puddles=require 'game.core.weather.puddles'
local weather=require 'game.content.foundation.weather'
local catalog=require 'game.content.catalog'
local entry=catalog.track('machine_reign')
local world=require('game.core.overlay').apply(catalog.world(entry.world_id).config,require 'game.worlds.metal.machine_reign.overlay')
local track=require 'game.worlds.metal.machine_reign.track'
require('game.core.track.query').prepare(track)
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local function hyp(a,b) return math.sqrt(a*a+b*b) end
local points,N=track.points,#track.points
local function circ(a,b) local d=math.abs(a-b)%N; return math.min(d,N-d) end
local dist={0}
for i=1,N do local a,b=points[i],points[i%N+1]; dist[i+1]=dist[i]+hyp(b.x-a.x,b.z-a.z) end
local function along(a,b) local d=math.abs(dist[a]-dist[b]); return math.min(d,dist[N+1]-d) end

-- 1. The weather of the track.
local profile,allowed=weather.profiles.machine_reign,{}
for _,state in ipairs(profile.allowed_weather) do allowed[state]=true; check(weather.states[state].snow_cap==0,'no snow on Thunderforge ('..state..')') end
check(profile.ladder=='rain' and allowed.heavy_rain and profile.scenarios.storm>0,'Thunderforge is a rain track that ends in heavy rain, with a storm scenario')
for _,state in ipairs{'clear','drizzle','light_rain','rain'} do check(allowed[state],state..' is a state of the ladder') end
local cap=weather.states.heavy_rain.wet_cap
check(cap==1,'the wettest road of the track is a soaked one')

-- 2. What takes grip.
check(not track.grip_zones or #track.grip_zones==0,'no grip zones: steel, ramps, the bridge deck and the cuts change look and sound, never grip')
local steam,wind=0,0
for _,h in ipairs(track.timed_hazards) do
    if h.kind=='grate' then
        check(h.telegraph>=2,h.id..': at least two seconds of warning')
        if h.cue=='steam' then steam=steam+1; check(h.grip<1 and not h.route,h.id..' takes grip, on the road') end
        if h.cue=='wind' then wind=wind+1; check(not h.grip and not h.traction and h.route,h.id..' carries, it takes no grip, and it stands on a shortcut') end
    end
end
check(steam==2 and wind==1,'the surface hazards are two Steam Vents and the Stormwalk wind')

-- 3. The puddles.
local list=puddles.build(track)
check(#list==8,'Thunderforge has eight puddles ('..#list..')')
local first=1
for _,p in ipairs(list) do
    local half=(points[p.node].width or track.width)/2
    local name='puddle '..p.node..': '
    check(math.abs(p.lateral)+.6*p.radius<=half,name..'on the road')
    check(math.abs(p.lateral)>p.radius,name..'more than half of the road beside it stays without standing water')
    for _,h in ipairs(track.timed_hazards) do
        if not h.route then check(along(h.node,p.node)-p.radius*p.aspect-(h.length or 6)/2>=10,name..'at least 10 m of road between it and '..h.id) end
    end
    for _,b in ipairs(track.boost_pads) do check(circ(b.node,p.node)>5,name..'clear of '..b.id) end
    for _,r in ipairs(track.ramps) do if r.node then check(circ(r.node,p.node)>8,name..'clear of '..r.id) end end
    for _,c in ipairs(track.shortcuts) do check(circ(c.node,p.node)>5 and circ(c.exit_node,p.node)>5,name..'clear of the mouths of '..c.id) end
    for _,q in ipairs(list) do check(q==p or along(p.node,q.node)>=50,name..'50 m from '..q.node) end
    first=math.min(first,p.thr)
end
check(first<weather.states.drizzle.wet_cap,'the first water stands in a drizzle already')
-- Rain has to be felt (owner, 2026-12-26): puddle 178 lies on the line of the field and is full in plain rain already, not only in a downpour; it stays empty in light rain
for _,p in ipairs(list) do if p.node==178 then
    check(p.thr+.22<=weather.states.rain.wet_cap and p.thr>=weather.states.light_rain.wet_cap,'puddle 178 is full in rain and empty in light rain')
    check(math.abs(p.lateral)-p.radius<=3 and math.abs(p.lateral)+p.radius>=6,'puddle 178 lies on the line of the field (5 m from the middle)')
end end
-- metres from the middle of the road to the inner edge of the puddles in the fast bends: karts that graze an inner edge are pulled out into the wall (numbers in tests/test_puddle_places.py). 237 reaches half way in on purpose: a visible risk
for node,edge in pairs{[87]=6.5,[105]=6.9,[154]=6.9,[229]=5.6,[237]=4.2} do
    local found
    for _,p in ipairs(list) do if p.node==node then found=p end end
    check(found and math.abs(found.lateral)-found.radius>=edge-1e-6,'puddle '..node..' keeps its inner edge at least '..edge..' m from the middle')
end

-- 4. A light for every puddle.
local white,other={}, {}
for _,l in ipairs(track.light_pools) do if l.puddle then check(not white[l.puddle],'one light for puddle '..l.puddle); white[l.puddle]=l else other[#other+1]=l end end
check(#track.light_pools==#other+#list,'as many puddle lights as puddles')
for _,p in ipairs(list) do
    local l,name=white[p.node],'puddle '..p.node..': '
    check(l,name..'has a light of its own')
    check(hyp(l.position[1]-p.x,l.position[3]-p.z)<=.1,name..'the light stands on the water')
    check(math.abs(l.position[2]-p.y-.3)<=.05,name..'the light lies .3 m over the road: a higher one is mirrored in front of the water')
    check(l.radius>=p.radius*1.6 and l.radius<=math.max(4,p.radius*2)+.06,name..'the light covers the water and little more ('..l.radius..' m)')
    check(l.color[3]>=.95 and l.color[3]>l.color[2] and l.color[2]>l.color[1] and l.color[1]>=.6,name..'Electric White of the palette, never a warning colour')
    check(l.intensity>=.3 and l.intensity<=.5 and l.music.energy==0 and l.music.pulse==0 and not l.flicker,name..'a steady glint, not a lamp')
end

-- 5. The real game/render/lighting.lua: which lights it picks along the whole lap.
do
    local stubs,saved={'game.render.quality','game.core.preferences.runtime','game.core.audio.presentation','game.render.lighting'},{}
    for _,name in ipairs(stubs) do saved[name]=package.loaded[name] or false; package.loaded[name]=nil end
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
    local kart={x=0,y=0,z=0,yaw=0}
    local function scene(lights,wet)
        local water=puddles.build(track); puddles.update(water,{enabled=true,road_wetness=wet,snow_amount=0})
        local s={track=setmetatable({light_pools=lights},{__index=track}),world=world,karts={kart},humans={},clock={time=0},weather={enabled=true,road_wetness=wet},puddles=water}
        local self,constants={}, {}; lighting.init(constants)
        return function()
            bridge.current,bridge.presentation=s,s
            lighting.apply(self,constants,{m03=0,m13=0,m23=0})
            local lit={}
            for i=1,6 do local p,c=constants.pool_pos[i],constants.pool_col[i]; if c.w>1e-3 then lit[string.format('%.2f/%.2f/%.2f',p.x,p.y,p.z)]=c.w end end
            return lit
        end
    end
    local function stand(node,back)                                                                        -- the kart on the middle of the road, `back` metres before a node
        local i,run=node,0
        while run<back do local b=i; i=(i-2)%N+1; run=run+hyp(points[b].x-points[i].x,points[b].z-points[i].z) end
        local a,b=points[i],points[i%N+1]; local f=(run-back)/hyp(b.x-a.x,b.z-a.z)
        kart.x,kart.y,kart.z,kart.yaw=a.x+(b.x-a.x)*f,a.y or 0,a.z+(b.z-a.z)*f,math.atan2(b.x-a.x,b.z-a.z)
    end
    for _,case in ipairs{{'HIGH dry',6,1,0},{'MEDIUM dry',4,1,0},{'LOW heavy rain',3,0,cap},{'PERFORMANCE heavy rain',2,0,cap}} do
        tier.lights,tier.reflections=case[2],case[3]
        local without,with=scene(other,case[4]),scene(track.light_pools,case[4])
        for i=1,N do
            stand(i,0)
            local x,y,same=without(),with(),true
            for key,w in pairs(x) do if math.abs(w-(y[key] or 0))>1e-6 then same=false end end
            for key in pairs(y) do if not x[key] then same=false end end
            check(same,case[1]..': the lights at node '..i..' are the same as without the puddle lights')
        end
    end
    local wet=scene(track.light_pools,cap)
    for _,p in ipairs(list) do
        local l=white[p.node]
        for _,case in ipairs{{'HIGH',6,50},{'MEDIUM',4,35}} do                                                -- 50 m = 1.6 s, 35 m = 1.1 s at the 32 m/s of the fast stretches
            tier.lights,tier.reflections=case[2],1
            for back=case[3],10,-5 do
                stand(p.node,back)
                local lit=wet()[string.format('%.2f/%.2f/%.2f',l.position[1],l.position[2],l.position[3])] or 0
                check(lit>=l.intensity*.9,'puddle '..p.node..', '..case[1]..': '..back..' m before it its light shines ('..string.format('%.2f of %.2f',lit,l.intensity)..')')
            end
        end
    end
    bridge.current,bridge.presentation=old_current,old_presentation
    vmath=old_vmath
    for name,module in pairs(saved) do package.loaded[name]=module or nil end
end
print(string.format('THUNDERFORGE SURFACES PASS %d checks (%d puddles, %d lights, %d vents)',checks,#list,#list,steam))
