-- Razorline Riot SURFACES, WEATHER AND READABILITY (Sprint 6 R02-T14). Nothing here is a second weather engine or a new grip: it pins what the track's surfaces are today and that every place
-- where the road can lose grip is announced before the kart gets there.
--   * the grip sources of the track are exactly: the weather road (global), the 8 puddles, the two Gravel & Dust fields (H2) and the two Deck Rivets fields (H4) (docs/grip-contract.md);
--     steel decks, ramps, the bridge and the cuts change sound and look, never grip (`grip_zones` is absent)
--   * a puddle is aquaplaning above 17 m/s: it lies inside the road, clear of every hazard footprint, ramp, landing, pad and the pit mouth, and never on the pit lane
--   * and it is READABLE: the road shader adds the reflection of a light pool to standing water (lowpoly.fp `pool_spec`), so every puddle has one cold-steel pool of its own on its place,
--     under every authored pool in priority (it never takes a slot from one except right at the puddle), static (no pulse, no music), inside the Cold Steel family of the palette
local runtime=require 'game.main.runtime'
local puddles=require 'game.core.weather.puddles'
local weather=require 'game.content.foundation.weather'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.razorline_riot.track'
local checks=0
local function hyp(a,b) return math.sqrt(a*a+b*b) end
local function check(v,m) assert(v,m); checks=checks+1 end
local environment=require('tests.lap_harness').environment(track)
runtime.new(world,track,environment)                          -- prepares the node headings (query.prepare) the puddle places need
local N=#track.points
local function circ(a,b) local d=math.abs(a-b)%N; return math.min(d,N-d) end
local dist={0}
for i=1,N do local a,b=track.points[i],track.points[i%N+1]; dist[i+1]=dist[i]+hyp(b.x-a.x,b.z-a.z) end
local LENGTH=dist[N+1]
local function along(a,b) local d=math.abs(dist[a]-dist[b]); return math.min(d,LENGTH-d) end

-- 1. The grip sources of the track
check(track.grip_zones==nil or #track.grip_zones==0,'Razorline Riot has no grip zones: its decks, ramps, bridge and cuts change look and sound, never grip')
local grates,gravel,rivets={}, {}, {}
for _,h in ipairs(track.timed_hazards) do
    if h.kind=='grate' then
        grates[#grates+1]=h
        check(h.cue=='gravel' or h.cue=='rivets','a grate on this track is Gravel & Dust or Deck Rivets ('..h.id..')')
        check((h.grip or 1)<1,h.id..': a grate takes grip, so it has a cue and a telegraph')
        check(h.telegraph and h.telegraph>=1.0,h.id..': the warning lasts at least one second ('..tostring(h.telegraph)..')')
        if h.cue=='gravel' then gravel[#gravel+1]=h else rivets[#rivets+1]=h end
    end
end
check(#grates==4 and #gravel==2 and #rivets==2,'four grates: two Gravel & Dust (H2), two Deck Rivets (H4)')

-- 2. The puddles
local list=puddles.build(track)
local data=weather.puddles.razorline_riot
check(#data==8 and #list==8,'Razorline Riot has 8 puddles ('..#list..')')
-- R02-T15/T16: five places where karts at 18-35 m/s aquaplaned into a wall or off the bridge in the 12-kart rain races (measured, engine and analytic); the puddles there were removed
-- 2026-12-30 (D-01): nodes 56, 163 and 196, where boosted karts slid into the wall in the wet 12-kart races
for _,n in ipairs{56,79,91,108,163,196,330,351} do for _,p in ipairs(list) do check(p.node~=n,'no puddle on node '..n..' (kart crashes there at pad speed in heavy rain)') end end
for i,p in ipairs(list) do
    local pt=track.points[p.node]
    local half=(pt.width or track.width)/2
    check(math.abs(p.lateral)+p.radius<=half,'puddle '..p.node..': inside the road ('..string.format('%.2f',math.abs(p.lateral)+p.radius)..' of '..half..' m)')
    check(math.abs(pt.y or 0)<8.5,'puddle '..p.node..': a sane height')
    local length_half=p.radius*p.aspect
    for _,h in ipairs(track.timed_hazards) do
        check(circ(h.node,p.node)>4,'puddle '..p.node..': more than 4 nodes from hazard '..h.id)
        local gap=along(h.node,p.node)-length_half-(h.length or 6)/2
        check(gap>=10,'puddle '..p.node..': at least 10 m of road between its edge and the footprint of '..h.id..' (gap '..string.format('%.1f',gap)..' m)')
    end
    for _,pad in ipairs(track.boost_pads) do check(circ(pad.node,p.node)>=5,'puddle '..p.node..': a boost pad is at least 5 nodes away') end
    -- R02-T15/T16: a pad throws a kart through the next stretch at 27-35 m/s, far above the 17 m/s aquaplaning limit. Measured crash places (12-kart rain races): node 79 (11 nodes behind
    -- alley_exit_boost, in the bend), node 330 (8 behind ring_boost, before the finale chicane, 3 of 6 engine races hit the wall at 30 m/s, 0 of 6 without it), node 108 (8 behind bridge_boost,
    -- a kart left the 8 m high bridge deck there: fell below road in a wet census race) and node 91 (23 behind alley_exit_boost, wall at 30 m/s in 5 of 11 engine races, 0 of 6 without it).
    -- and node 351 (29 behind ring_boost, finale chicane entry: wall at 18-25 m/s in 6 of 24 engine races, 0 of 12 without it).
    -- No puddle may lie within 16 nodes behind a pad.
    for _,pad in ipairs(track.boost_pads) do
        local behind=(p.node-pad.node)%N
        check(behind>16,'puddle '..p.node..' lies '..behind..' nodes behind pad '..pad.id..' (a kart at pad speed aquaplanes there)')
    end
    for _,r in ipairs(track.ramps) do if r.node then check(circ(r.node,p.node)>=9,'puddle '..p.node..': a ramp is at least 9 nodes away') end end
    for _,l in ipairs(track.landing_zones or {}) do check(circ(l.node,p.node)>=10,'puddle '..p.node..': a landing zone is at least 10 nodes away') end
    check(circ(track.pitlane.entry_node,p.node)>8 and circ(track.pitlane.exit_node,p.node)>8,'puddle '..p.node..': clear of the pit mouths')
    check(not require('game.core.track.pitlane').contains(track,p.x,p.z),'puddle '..p.node..': not on the pit lane')
end
local order={}
for i,p in ipairs(list) do order[i]=p end
table.sort(order,function(a,b) return a.node<b.node end)
for i=1,#order do
    local a,b=order[i],order[i%#order+1]
    check(along(a.node,b.node)>=45,'puddles '..a.node..' and '..b.node..' are at least 45 m apart: a puddle is an event, not a texture (the planner keeps 50)')
end

-- 3. Every puddle is readable: one cold-steel pool of its own
local pools,steel={}, {}
for _,l in ipairs(track.light_pools) do if l.priority==1.4 then steel[#steel+1]=l else pools[#pools+1]=l end end
check(#steel==#list,'one puddle pool per puddle ('..#steel..' pools, '..#list..' puddles)')
local lowest=1e9
for _,l in ipairs(pools) do lowest=math.min(lowest,l.priority) end
for _,l in ipairs(steel) do
    check(l.priority<lowest,'a puddle pool stays under every authored pool in priority ('..l.priority..' < '..lowest..')')
    check(l.music.energy==0 and l.music.pulse==0,'a puddle pool is static: no pulse, no music entry')
    check(type(l.puddle)=='number','a puddle pool belongs to a puddle: it shines as far as that one is filled (a dry road keeps its colour)')
    check(l.color[3]>=l.color[2] and l.color[2]>=l.color[1] and l.color[3]>=.95 and l.color[1]>=.6 and l.color[1]<=.85,'Cold Steel family of the palette (a cool white-blue, never the warning colours)')
    check(l.intensity>=.3 and l.intensity<=.5,'restrained: a glint, not a lamp ('..l.intensity..')')
    check(l.radius>=8 and l.radius<=9.5,'the pool is a small patch of light around one puddle ('..l.radius..' m)')
end
for _,p in ipairs(list) do
    local best,own=1e9,nil
    for _,l in ipairs(steel) do local h=hyp(l.position[1]-p.x,l.position[3]-p.z); if h<best then best,own=h,l end end
    check(own and own.puddle==p.node,'puddle '..p.node..': the pool on its place belongs to it')
    -- (rework package after C03-T16) a mirror image lies between the eye and the light: the old light 3.2 m up glinted metres in front of the water
    check(own.position[2]-p.y>=.3 and own.position[2]-p.y<=.7,'puddle '..p.node..': its pool light is 0.3-0.7 m over the road ('..string.format('%.2f',own.position[2]-p.y)..')')
    check(best<=.6,'puddle '..p.node..' has its pool on its place (off by '..string.format('%.2f',best)..' m)')
end
-- a puddle pool never sits on another puddle's place
for _,l in ipairs(steel) do
    local near=0
    for _,p in ipairs(list) do if hyp(l.position[1]-p.x,l.position[3]-p.z)<=l.radius then near=near+1 end end
    check(near==1,'a puddle pool covers exactly its own puddle')
end
print(string.format('RAZORLINE SURFACES PASS %d checks (%d puddles, %d pools, %d grates)',checks,#list,#steel,#grates))
