-- Frostfire Run SURFACES, WEATHER AND READABILITY (Sprint 6 F05-T14). No second weather engine and no new grip: it pins what takes grip on this track and that each of those places shows before a kart gets there.
--   * the grip sources are exactly the weather road (a snow ladder up to `heavy_snow`; no rain, no puddles), three frost zones, the ice floor of the Glacier Cut and the hazards that say so in their data
--   * WEATHER ICE (core/weather/lines.lua, `surface.ice` of pitstop.json) takes up to a third of the grip over the full width of the road in one step and has no picture of its own. It used to lie in the middle of
--     the lava loop and on the landing of the summit jump, unmarked. Now it freezes only where the ice is painted and the snowflake sign stands: on the lake, the shelf and the glaze
--   * the painted ice (tools/asset_import/winter_paint.py) begins before the grip changes; tests/test_winter_paint.py checks the floes, tests/test_ice_signs.py the signs
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local lines=require 'game.core.weather.lines'
local gameplay=require 'game.core.weather.gameplay'
local weather=require 'game.content.foundation.weather'
local pitstop=require 'game.content.foundation.pitstop'
local puddles=require 'game.core.weather.puddles'
local track=require 'game.worlds.metal.frostfire_run.track'
local query=require 'game.core.track.query'; query.prepare(track)
local FRONT,TAIL=14,10          -- metres of floes before and after a zone (winter_paint.py)
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local points,N,length=track.points,#track.points,track.length

-- 1. The weather of the track.
local profile,allowed=weather.profiles.frostfire_run,{}
for _,state in ipairs(profile.allowed_weather) do allowed[state]=true; check(weather.states[state].wet_cap==0 or weather.states[state].snow_cap>0,'no rain on Frostfire ('..state..')') end
check(profile.ladder=='snow' and allowed.heavy_snow and allowed.clear_cold,'Frostfire is a snow track between a clear cold evening and heavy snow')
check(#puddles.build(track)==0,'no standing water')

-- 2. What takes grip: the frost zones, one shortcut floor and the hazards, nothing else.
local zones={}
for _,z in ipairs(track.grip_zones) do
    zones[#zones+1]={id=z.id,from=points[z['from']].distance,to=points[z.to].distance+points[z.to].length,grip=z.grip}
    check(z.kind=='frost' and z.grip>=.7 and z.grip<=.74,z.id..': a frost zone keeps at least 70 % of the grip')
end
check(#zones==3,'three frost zones')
local floors=0
for _,r in ipairs(track.shortcuts) do if r.ice then floors=floors+1; check(r.id=='glacier_cut','only the Glacier Cut has a floor of ice') end end
check(floors==1,'one shortcut with an ice floor')
local takes={thermal=0,cinder=0,heat=0,icewind=0}
for _,h in ipairs(track.timed_hazards) do
    if h.grip or h.traction or h.lat then
        check(takes[h.cue],h.id..': a hazard that takes grip is one of the known kinds ('..tostring(h.cue)..')')
        takes[h.cue]=takes[h.cue]+1
        check((h.telegraph or 0)>=1,h.id..': at least one second of warning')
    end
end
check(takes.thermal==8 and takes.cinder==2 and takes.heat==2 and takes.icewind==1,'eight Thermal Vents, two Cinder Drifts, two heat fields of the bypass and the wind of the High Road')

-- 3. Weather ice lies on painted ice.
local function road(snowing,cap)
    return {enabled=true,profile={ladder='snow'},road_wetness=0,snow_amount=0,snow_packed=0,rain_intensity=0,snow_intensity=snowing,wet_cap=0,snow_cap=cap,cloud_amount=.8,warm=0,gameplay=gameplay.new()}
end
-- Where a cut begins to be one: its fork, 14 m before its entry gate. The route data may begin further up the open road (the leads of Sprint 6 F05-T15), where every kart crosses the ice anyway.
local function fork(r)
    local a,b=r.points[1],r.points[2]; local node=query.nearest(track,a.x+(b.x-a.x)*r.entry_u,a.z+(b.z-a.z)*r.entry_u,a.y)
    return points[node].distance-14
end
local surface=lines.build(track,road(.5,.7),{})
local step,iced,total=length/surface.count,{},0
for i,sec in ipairs(surface.sec) do
    if sec.spot then
        total=total+step
        local from,to,home=(i-1)*step,i*step
        for _,z in ipairs(zones) do if from>=z.from-FRONT and to<=z.to+TAIL then home=z.id end end
        check(home,string.format('the weather ice from %.0f to %.0f m lies on the floes of a frost zone',from,to))
        iced[home]=(iced[home] or 0)+1
        for _,r in ipairs(track.shortcuts) do check(to<=fork(r) or from>=points[r.exit_node].distance,string.format('the weather ice at %.0f m is outside the window of %s',from,r.id)) end
        for _,l in ipairs(track.landing_zones) do
            local a=points[l.node].distance
            check(to<=a or from>=a+l.finish+20,string.format('no kart lands on the weather ice at %.0f m',from))
        end
    end
end
check(iced.ice_lake and iced.ice_glaze,'the lake and the glaze freeze over')
check(total>=200 and total<=400,string.format('the snow keeps a bit of risk: %.0f m of weather ice',total))
local count=0
for _ in pairs(pitstop.surface.ice.spots) do count=count+1 end
check(count==1 and #pitstop.surface.ice.spots.frostfire_run==total/step,'the spots are those of this track, one section each')
check(math.abs(pitstop.surface.ice.half*surface.count-.5)<.2,'one spot of the data is one section of the road')

-- 4. How much grip is left where a zone and the weather ice meet, and how it is shared between the two: the zone is felt first, the weather ice on the lake begins inside it.
local lake=zones[1]
local worst=1
for _,case in ipairs{{'flurries',.12,.3},{'light_snow',.3,.45},{'snow',.55,.75},{'heavy_snow',.9,1}} do
    local w=road(case[2],case[3])
    local z=lines.build(track,w,{})
    for _=1,60*240 do lines.step(z,w,1/60) end
    for i,sec in ipairs(z.sec) do
        local d=(i-.5)*step
        local k={track_node=lines.node_at(track,d),track_distance=d,track_lateral=0,grounded=true,speed=25}
        local grip=lines.gameplay(z,w,track,k,lines.scratch()).grip
        if sec.spot then worst=math.min(worst,grip) end
        check(sec.spot or sec.ice==0,'no ice beside the spots')
    end
end
check(worst>.5 and worst*.7>.36,string.format('ice under snow keeps %.2f of the grip, with the frost zone %.2f',worst,worst*.7))
for i,sec in ipairs(surface.sec) do if sec.spot then check((i-1)*step>=lake.from+20,'the lake is felt before it freezes over'); break end end

-- 5. The steam of the climb is pale on EVERY quality tier. The paint of its column is dark: the emissive gain of the float scene target makes it white, and the two tiers without that target (PERFORMANCE,
--    LOW) showed a pile of grey rock. There life.lua lifts the tint by the entry's `ldr`. The REAL life.lua on the REAL entries, with the presets of the game.
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
local turn=setmetatable({},{__mul=function(a) return a end}); getmetatable(turn).__index={}
vmath={vector3=vec,vector4=vec,quat=function() return turn end,quat_rotation_x=function() return turn end,quat_rotation_y=function() return turn end,quat_rotation_z=function() return turn end}
msg={url=function(_,id) return id end,post=function() end}
sys=sys or {get_config_string=function(_,d) return d end,get_engine_info=function() return {is_debug=false} end}
local tints
go={set=function(id,key,v) if key=='tint' then tints[#tints+1]={v.x,v.y,v.z} end end,get=function() return vec(1,1,1,1) end,set_scale=function() end,set_position=function() end,set_rotation=function() end,
    set_parent=function() end,delete=function() end,animate=function() end,cancel_animations=function() end}
factory={create=function(url) return {url=url} end}
particlefx={play=function() end,stop=function() end,set_constant=function() end}
local tier
package.loaded['game.render.quality']={current=function() return tier end}
package.loaded['game.core.preferences.runtime']={get=function() return false end}
package.loaded['game.core.audio.presentation']={values=function() return .3,.3,0,0 end}
package.loaded['game.core.environment.cheer']={new=function() return {} end,reset=function() end,step=function() end,energy=function(_,e) return e end,flutter=function() return 0 end}
local life=require 'game.core.environment.life'
local presets=require 'game.render.quality_presets'
local jets={}
for _,e in ipairs(require 'game.worlds.metal.frostfire_run.life') do if e.asset=='ff-steam-jet' then jets[#jets+1]=e end end
check(#jets==2,'the two steam vents of the climb')
for _,name in ipairs(presets.ORDER) do
    tier=presets.tiers[name];tints={}
    local state=life.new(jets,vec(0,0,0,1),nil,{})
    local session={race={paused=false},karts={{x=jets[1].position[1],y=0,z=jets[1].position[3],remix_time=0}},clock={time=0},track=track,world={music={bpm=140}}}
    for i=1,600 do session.clock.time=i/60;life.step(state,session,1/60) end
    local lifted=0
    for _,t in ipairs(tints) do if t[1]>=1.8 and t[1]<=2.3 and t[1]==t[2] and t[2]==t[3] then lifted=lifted+1 end end
    if tier.hdr then check(lifted==0,name..': the float scene target makes the steam white, no second gain') else check(lifted==2,name..': both columns are lifted ('..lifted..')') end
end

print('FROSTFIRE SURFACES PASS checks='..checks..string.format(' weather ice %.0f m, worst %.2f',total,worst))
