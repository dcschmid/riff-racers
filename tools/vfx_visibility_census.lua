-- Sprint 3 / AP-21: where the decorative effects of every Metal track stand against the road and against what the player must keep seeing, from the REAL data of the game (no engine, read-only):
-- the track's own points, width and shoulder, the life entries of the world (the classed props: flames, deco, lightning, crowd, the banners), the ember / smoke / spark SOURCES that
-- game/core/environment/fx.lua makes from them (and the extra ember sources and steam puffs of the atmosphere profiles), against the CRITICAL FEATURES of the track: the pit lane's entry and exit,
-- every ramp's take-off and landing zone, the mouth of every shortcut, every boost pad and every timed hazard (its lamp and beacon are warnings).
--   per source / prop: its lateral CLEARANCE to the driving corridor = |lateral offset| - half the width of the nearest point (negative: it stands OVER the road), its height above the road;
--   per critical feature: the decorative sources within RADIUS metres in plan, the nearest one, and how many of them stand over the road or within NEAR metres of its edge.
--   python3 tools/validation/run_lua.py tools/vfx_visibility_census.lua [TRACK,TRACK] [RADIUS]
-- Output: one `CENSUS {json}` line per track (and a table for reading); `dofile` it with VISIBILITY_QUIET=true to get the table of results (tests/vfx_visibility.lua). The shaders and the camera are not run: engine pictures are in docs/engineering/vfx-sprint-3/07-accessibility.md.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function() return {} end,quat_rotation_x=function() return {} end,
    quat_rotation_z=function() return {} end,quat=function() return {} end,vector=function(t) return t end}
msg={url=function(_,id) return id end,post=function() end}
go={PLAYBACK_ONCE_FORWARD=1,PLAYBACK_LOOP_FORWARD=2,PLAYBACK_LOOP_PINGPONG=3,EASING_LINEAR=1,EASING_INOUTSINE=2,get=function() return 0 end,set=function() end,set_position=function() end,set_rotation=function() end,
    set_scale=function() end,set_parent=function() end,animate=function() end,cancel_animations=function() end}
local created=0
factory={create=function(url,pos) created=created+1;return {url=url} end}
particlefx={play=function() end,stop=function() end,set_constant=function() end}
sys={get_config_string=function(_,default) return default end,get_engine_info=function() return {is_debug=true} end}
package.loaded["game.render.quality"]={current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,crowd=1,crowd_rate=30,deco=1,storm=1} end}
package.loaded["game.core.preferences.runtime"]={get=function() return false end}
local life=require "game.core.environment.life"
local fx=require "game.core.environment.fx"
local depth=require "game.core.environment.depth"
local steam=require "game.core.environment.steam"
local catalog=require "game.content.catalog"
local WORLD={iron_chorus="game.worlds.metal.life",razorline_riot="game.worlds.metal.razorline_riot.life",cathedral_of_ash="game.worlds.metal.cathedral_of_ash.life",
    machine_reign="game.worlds.metal.machine_reign.life",frostfire_run="game.worlds.metal.frostfire_run.life"}
local ORDER={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
local wanted={}
for name in tostring((ARGS or {})[1] or table.concat(ORDER,",")):gmatch("[^,]+") do wanted[#wanted+1]=name end
local RADIUS=tonumber((ARGS or {})[2]) or 30
local NEAR=3                                        -- a source within NEAR metres of the road's edge counts as "at the edge"
local LOW=12                                        -- analysis parameter (not a game value): the height above the deck up to which a thing over the road counts as `over_low`
local function round(v,d) local m=10^(d or 2) return math.floor(v*m+.5)/m end
local function encode(v)
    local t=type(v)
    if t=="number" then return tostring(round(v,3)) elseif t=="string" then return string.format("%q",v):gsub("\\\n","\\n")
    elseif t=="boolean" then return tostring(v) elseif t=="nil" then return "null" end
    local n=0 for _ in pairs(v) do n=n+1 end
    if n==#v then local out={} for i=1,#v do out[i]=encode(v[i]) end return "["..table.concat(out,",").."]" end
    local keys={} for k in pairs(v) do keys[#keys+1]=k end table.sort(keys)
    local out={} for _,k in ipairs(keys) do out[#out+1]=string.format("%q",k)..":"..encode(v[k]) end
    return "{"..table.concat(out,",").."}"
end
-- the nearest point of the track's polyline to (x,z): the lap metre, the lateral offset (signed, + to the right of the direction of travel), the road's half width and the road height there
local function locate(track,cum,x,z,y)
    local best
    local pts=track.points
    -- (a closed lap wraps from its last point to its first; the route of a shortcut is an open line)
    for i=1,(track.open and #pts-1 or #pts) do
        local a,b=pts[i],pts[i%#pts+1]
        local dx,dz=b.x-a.x,b.z-a.z
        local len2=dx*dx+dz*dz
        local t=len2>0 and math.max(0,math.min(1,((x-a.x)*dx+(z-a.z)*dz)/len2)) or 0
        local px,pz=a.x+dx*t,a.z+dz*t
        local d2=(x-px)^2+(z-pz)^2
        -- (a track that crosses itself, over- and underpasses: the deck a thing belongs to is the one nearest in 3D, not in plan)
        local py=((a.y or 0)*(1-t)+(b.y or 0)*t)
        local rank=d2+((y or py)-py)^2
        if not best or rank<best.rank then
            local len=math.sqrt(len2)
            local side=((x-a.x)*dz-(z-a.z)*dx)             -- cross product: the sign of the side
            local half=((a.width or track.width)*(1-t)+((b.width or track.width)*t))/2
            best={rank=rank,metre=cum[i]+len*t,lateral=math.sqrt(d2)*(side>=0 and 1 or -1),half=half,y=(a.y or 0)*(1-t)+(b.y or 0)*t,index=i}
        end
    end
    return best
end
local function cumulative(track)
    local cum={0}
    local pts=track.points
    for i=1,#pts-1 do cum[i+1]=cum[i]+math.sqrt((pts[i+1].x-pts[i].x)^2+(pts[i+1].z-pts[i].z)^2) end
    return cum
end
local function node_position(track,cum,node,along)
    local pts=track.points
    local p=pts[math.max(1,math.min(#pts,node))]
    local metre=cum[math.max(1,math.min(#pts,node))]+(along or 0)
    return p.x,p.y or 0,p.z,metre
end
local function at_metre(track,cum,metre)
    local pts=track.points
    for i=1,#pts-1 do
        if metre<=cum[i+1] then
            local t=(metre-cum[i])/math.max(1e-6,cum[i+1]-cum[i])
            return pts[i].x+(pts[i+1].x-pts[i].x)*t,(pts[i].y or 0)+((pts[i+1].y or 0)-(pts[i].y or 0))*t,pts[i].z+(pts[i+1].z-pts[i].z)*t
        end
    end
    local p=pts[#pts] return p.x,p.y or 0,p.z
end
local out={}
for _,id in ipairs(wanted) do
    local track=require(catalog.track(id).runtime_module)
    local config=require(WORLD[id])
    local cum=cumulative(track)
    local length=cum[#cum]+math.sqrt((track.points[1].x-track.points[#track.points].x)^2+(track.points[1].z-track.points[#track.points].z)^2)
    -- 1. the decorative things: classed props, the sources of fx.lua, the extras and the steam stacks
    local things={}
    local function add(kind,source,x,y,z,detail)
        local at=locate(track,cum,x,z,y)
        things[#things+1]={kind=kind,source=source,x=x,y=y,z=z,metre=at.metre,lateral=at.lateral,half=at.half,clearance=math.abs(at.lateral)-at.half,height=y-at.y,detail=detail}
    end
    for _,entry in ipairs(config) do
        local p=entry.position
        local anim=entry.environment_animation
        if p and not entry.sky and not (anim and anim.type=="timed") then
            local class=life.class(entry.asset)
            if class then add(class,"life:"..entry.asset,p[1],p[2],p[3],entry.id) end
            if life.banner(entry.asset) then add("banner","life:"..entry.asset,p[1],p[2],p[3],entry.id) end
        end
    end
    local extras=depth.motes(track)
    for _,puff in ipairs(steam.puffs(track) or {}) do extras[#extras+1]=puff end
    local fx_state=fx.new(config,nil,nil,extras)
    for _,s in ipairs(fx_state.sources) do add(s.extra and "motes" or s.kind,s.extra and "depth.motes" or "fx source",s.x,s.y,s.z) end
    for _,p in ipairs(fx_state.puffs) do add("steam","steam stack",p.x,p.y,p.z,p.hazard) end
    -- 2. the critical features
    local features={}
    local function feature(kind,name,x,y,z,metre,corridor)
        local near,over,over_low,edge,nearest,nearest_d={},0,0,0,nil,1e9
        for _,t in ipairs(things) do
            if t.kind~="banner" and t.kind~="crowd" then
                local d=math.sqrt((t.x-x)^2+(t.z-z)^2)
                -- a feature of a shortcut route is read against the ROUTE's own corridor (its points and width), not against the main road
                local clearance,height=t.clearance,t.height
                if corridor then local r=locate(corridor.track,corridor.cum,t.x,t.z,t.y);clearance=math.abs(r.lateral)-r.half;height=t.y-r.y end
                if d<nearest_d then nearest_d=d;nearest=t;nearest.route_clearance=clearance;nearest.route_height=height end
                if d<=RADIUS then
                    near[#near+1]={kind=t.kind,d=d,clearance=clearance,height=height}
                    -- `over` counts a thing that stands over the corridor at any height; `over_low` only one that stands over it within LOW metres above the deck (-1 m: at the deck's own level), the ones a camera
                    -- behind the kart can see against the road ahead; a thing further above is sky, a thing below the deck is another level
                    if clearance<0 then over=over+1;if height>=-1 and height<=LOW then over_low=over_low+1 end elseif clearance<NEAR and height>=-1 and height<=LOW then edge=edge+1 end
                end
            end
        end
        features[#features+1]={kind=kind,name=name,metre=metre,x=x,z=z,sources_within=#near,over_road=over,over_low=over_low,at_edge=edge,nearest=nearest and {kind=nearest.kind,d=nearest_d,clearance=corridor and nearest.route_clearance or nearest.clearance,height=corridor and nearest.route_height or nearest.height,source=nearest.source} or nil}
    end
    for _,r in ipairs(track.ramps or {}) do
        if r.node then local x,y,z,m=node_position(track,cum,r.node,0) feature("ramp",r.id,x,y,z,m) end
    end
    for _,l in ipairs(track.landing_zones or {}) do
        if l.node then
            local _,_,_,m=node_position(track,cum,l.node,0)
            local x,y,z=at_metre(track,cum,m+(l.start or 0)+(l.length or 0)/2)
            feature("landing",l.id,x,y,z,m+(l.start or 0))
        end
    end
    for _,s in ipairs(track.shortcuts or {}) do
        if s.node then local x,y,z,m=node_position(track,cum,s.node,0) feature("shortcut",s.id,x,y,z,m) end
    end
    -- the routes of the shortcuts: the route's own ramp (`route`, `point`) and its exit; their corridor is the route's points and width
    for _,sc in ipairs(track.shortcuts or {}) do
        if sc.points and #sc.points>1 then
            local corridor={track={points=sc.points,width=sc.width or 6,open=true},cum=cumulative({points=sc.points})}
            for _,r in ipairs(track.ramps or {}) do
                if r.route==sc.id and sc.points[r.point] then
                    local p=sc.points[r.point]
                    feature("route_ramp",r.id,p.x,p.y or 0,p.z,corridor.cum[r.point],corridor)
                end
            end
            local last=sc.points[#sc.points]
            feature("route_exit",sc.id,last.x,last.y or 0,last.z,corridor.cum[#sc.points],corridor)
            local first=sc.points[1]
            feature("route_entry",sc.id,first.x,first.y or 0,first.z,0,corridor)
        end
    end
    local pit=track.pitlane
    if pit then
        if pit.entry_node then local x,y,z,m=node_position(track,cum,pit.entry_node,0) feature("pit_entry",pit.id,x,y,z,m) end
        if pit.exit_node then local x,y,z,m=node_position(track,cum,pit.exit_node,0) feature("pit_exit",pit.id,x,y,z,m) end
    end
    for _,h in ipairs(track.timed_hazards or {}) do
        if h.node then local x,y,z,m=node_position(track,cum,h.node,0) feature("hazard",h.id,x,y,z,m) end
    end
    for _,b in ipairs(track.boost_pads or {}) do
        if b.node then local x,y,z,m=node_position(track,cum,b.node,0) feature("boost",b.id,x,y,z,m) end
    end
    -- 3. the whole: how many of each kind stand over the road or at its edge
    local kinds={}
    for _,t in ipairs(things) do
        local k=kinds[t.kind] or {n=0,over=0,edge=0,min_clearance=1e9,max_height=-1e9}
        kinds[t.kind]=k
        k.n=k.n+1
        if t.clearance<0 then k.over=k.over+1 elseif t.clearance<NEAR then k.edge=k.edge+1 end
        if t.clearance<k.min_clearance then k.min_clearance=t.clearance end
        if t.height>k.max_height then k.max_height=t.height end
    end
    -- 4. every one that stands over the road or within NEAR metres of its edge (crowd and banners are the arena's, they are listed too: they never stand over it)
    local close={}
    for _,t in ipairs(things) do
        if t.clearance<NEAR then close[#close+1]={kind=t.kind,source=t.source,detail=t.detail,metre=t.metre,lateral=t.lateral,clearance=t.clearance,height=t.height} end
    end
    table.sort(close,function(p,q) return p.metre<q.metre end)
    out[#out+1]={id=id,length=length,width=track.width,shoulder=track.shoulder,radius=RADIUS,near=NEAR,kinds=kinds,features=features,things=#things,close=close}
    if not VISIBILITY_QUIET then print("CENSUS "..encode(out[#out])) end
end
if VISIBILITY_QUIET then return out end
print(string.format("%-18s %-9s %5s %5s %5s %9s %9s","track","kind","n","over","edge","min clr","max h"))
for _,o in ipairs(out) do
    local names={} for k in pairs(o.kinds) do names[#names+1]=k end table.sort(names)
    for _,k in ipairs(names) do local v=o.kinds[k] print(string.format("%-18s %-9s %5d %5d %5d %9.1f %9.1f",o.id,k,v.n,v.over,v.edge,v.min_clearance,v.max_height)) end
end
print(string.format("sources made for the census: %d objects (mock, nothing is drawn)",created))
return out
