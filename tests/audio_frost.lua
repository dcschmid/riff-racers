-- S4-26: Frostfire Run: gusts instead of a wind carpet, the weather's wind in a blizzard, and the ice under the tyres.
-- The REAL voice service, the REAL ambience and weather modules, the REAL profile and the REAL track (zones, grip zones, hazards) run on stand-ins for the Defold natives.
--   python3 tools/validation/run_lua.py tests/audio_frost.lua
-- 1. the gust envelope (ambience.lua M.gust_level / M.gust_step): rises from the floor to 1, holds, falls, is over before the next one, the mean energy is 4.6 dB under the peak;
-- 2. the profile: in every zone exactly its layers run; the wind layers (and only they) follow the gust clock, the others stay where they are; the first gust comes after a wait, not at the start;
-- 3. the weather's wind: `wind_lift` 0.35 takes 1.42 times the gain in the heaviest snow (2.2 times without it), the high wind the weather adds is lifted with it; no other world has the keys;
-- 4. the ice (weather.lua): inside a frost zone the swish of the snow runs at its full level and 1.3 of its pitch, in any weather, never on a standing kart, never off the road, never in a world without frost zones;
--    it stops after the zone and leaves no loop behind;
-- 5. one real lap at 40 m/s through the three frost zones and the transition from the icy to the hot part (the dragon's maw): the swish starts three times, in the zones and only there; the layers of each zone arrive.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=function(s) return s end
local next_id=100
local pitches={}
sound={set_group_gain=function() end,pause=function() end,stop=function() end,set_gain=function() end,set_pan=function() end,
    play=function() next_id=next_id+1;return next_id end}
go={set=function(url,prop,value) if prop=="speed" then pitches[url]=value end end}
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function near(a,b,tol,why) check(math.abs(a-b)<=tol,string.format("%s: %.4f vs %.4f (tolerance %.4f)",why,a,b,tol)) end

local audio=require "game.core.audio.service"
local voices=audio.voices
local ambience=require "game.core.audio.ambience"
local weather=require "game.core.audio.weather"
local events=require "game.core.audio.events"
local catalog=require "game.content.catalog"
local profile=require "game.content.audio.worlds.frostfire_run"

local function track_of(id) for _,t in ipairs(catalog.tracks) do if t.id==id then return t end end end
local frost=track_of("frostfire_run").runtime
local function zone_index(rt,node) for i,z in ipairs(rt.art_zones) do if node>=z.nodes[1] and node<=z.nodes[2] then return i end end return 1 end
local DT=1/60
local function clear_clock() for k in pairs(voices.cooldowns) do voices.cooldowns[k]=nil end end
local function session_at(rt,world_profile,node,over)
    local p=rt.points[node]
    local s={mode="solo",karts={{x=p.x,y=.28,z=p.z,yaw=0,vx=0,vz=0,speed=30,grounded=true,surface="road"}},zone={zone_index(rt,node)},clock={time=0},world={audio=world_profile},bus=events.new(),
        zone_state={{}},track={landmarks=rt.landmarks,art_zones=rt.art_zones,timed_hazards={},points=rt.points,grip_zones=rt.grip_zones}}
    for k,v in pairs(over or {}) do s[k]=v end
    return s
end
local function release(state)
    for _,layer in pairs(state.layers) do audio.stop_loop(layer.handle) end
    for _,list in pairs(state.emitter_slots or {}) do for _,slot in ipairs(list) do audio.stop_loop(slot.handle) end end
end
local function snow_snapshot(wx)
    local h=wx.loops.snow.handle
    return h and voices.active[h.serial]==h and h or nil
end

-- 1. the envelope ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local spec=profile.gusts
check(spec and spec.floor==.4 and spec.rise==1.2 and spec.hold==.8 and spec.fall==2.8 and spec.every[1]==8 and spec.every[2]==15,"the profile's gusts")
do
    local g={floor=.4,rise=1.2,hold=.8,fall=2.8}
    near(ambience.gust_level(g,0),.4,1e-9,"a gust starts at the floor")
    near(ambience.gust_level(g,.6),.7,1e-9,"half way up (raised cosine)")
    near(ambience.gust_level(g,1.2),1,1e-9,"the top")
    near(ambience.gust_level(g,2.0),1,1e-9,"the hold ends at the top")
    near(ambience.gust_level(g,3.4),.7,1e-9,"half way down")
    near(ambience.gust_level(g,4.8),.4,1e-9,"back at the floor")
    near(ambience.gust_level(g,30),.4,1e-9,"and it stays there")
    -- the stepped clock over ten minutes: the real wait between gusts, the real depth
    local clock=ambience.new(session_at(frost,profile,1)).gust
    local lo,hi,sum,sq,near_peak,n=2,0,0,0,0,0
    local starts,last_start,gaps,time=0,nil,{},0
    local previous=clock.floor
    for _=1,60*600 do
        local level=ambience.gust_step(clock,DT)
        time=time+DT;n=n+1
        lo=math.min(lo,level);hi=math.max(hi,level);sum=sum+level;sq=sq+level*level
        if level>=10^(-3/20) then near_peak=near_peak+1 end
        if previous<=clock.floor+1e-9 and level>clock.floor+1e-9 then
            starts=starts+1
            if last_start then gaps[#gaps+1]=time-last_start end
            last_start=time
        end
        previous=level
    end
    near(lo,.4,1e-9,"the level never falls under the floor")
    near(hi,1,1e-9,"the level reaches the peak")
    check(starts>=40 and starts<=75,"gusts in ten minutes: "..starts)
    local shortest,longest=1e9,0
    for _,gap in ipairs(gaps) do shortest=math.min(shortest,gap);longest=math.max(longest,gap) end
    check(shortest>=8-.05 and longest<=15+.05,string.format("the time from one gust to the next lies in 8 to 15 s (%.2f to %.2f)",shortest,longest))
    local under=10*math.log(sq/n)/math.log(10)
    near(under,-4.57,.8,"the mean energy of the wind is 4.6 dB under its peak (the model of world_mix.py)")
    check(near_peak/n>=.15 and near_peak/n<=.35,string.format("the wind is within 3 dB of its peak %.0f %% of the time",100*near_peak/n))
    local fresh=ambience.new(session_at(frost,profile,1)).gust
    for _=1,60*3 do ambience.gust_step(fresh,DT) end
    near(fresh.level,.4,1e-9,"no gust in the first seconds: the race does not start in a blast")
end

-- 2. the profile in every zone -----------------------------------------------------------------------------------------------------------------------------------------------------------------------
local WIND={mw_wind_high=true,mw_wind_gust=true}
local function expected_layers(zone_id)
    local set={}
    for id,g in pairs(profile.global_layers or {}) do set[id]=g end
    for id,g in pairs((profile.zones or {})[zone_id] or {}) do set[id]=(set[id] or 0)+g end
    return set
end
local function names(set) local list={};for id in pairs(set) do list[#list+1]=id end;table.sort(list);return table.concat(list,",") end
do
    audio.attach(profile.bank,"main:/main#")
    for _,zone in ipairs(frost.art_zones) do
        clear_clock()
        local node=math.floor((zone.nodes[1]+zone.nodes[2])/2)
        local s=session_at(frost,profile,node)
        local state=ambience.new(s)
        local lowest,highest={},{}
        for step=1,60*90 do
            s.clock.time=s.clock.time+DT;voices.update(DT);ambience.step(state,s,DT)
            if step>60*8 then
                for id,layer in pairs(state.layers) do
                    local out=ambience.output_gain(state,id,layer.gain)               -- what the voice is set to
                    lowest[id]=math.min(lowest[id] or 9,out);highest[id]=math.max(highest[id] or 0,out)
                end
            end
        end
        local want=expected_layers(zone.id)
        local running={}
        for id,layer in pairs(state.layers) do if layer.handle and voices.active[layer.handle.serial]==layer.handle then running[id]=true end end
        check(names(running)==names(want),zone.id..": the layers that run are the zone's ("..names(running).." / "..names(want)..")")
        for id,g in pairs(want) do
            if WIND[id] then
                check(highest[id]>=g*.97 and lowest[id]<=g*.45,string.format("%s: %s is a gust: %.2f to %.2f of its gain %.2f",zone.id,id,lowest[id],highest[id],g))
            else
                check(math.abs(highest[id]-lowest[id])<.01,string.format("%s: %s stays where it is (%.3f to %.3f)",zone.id,id,lowest[id],highest[id]))
            end
        end
        release(state)
        check(voices.count()==0,zone.id..": nothing left")
    end
    -- the zones the player drives through without a carpet: the hot part has none, the icy part has the wind
    check(not profile.zones.rift.mw_wind_high and not profile.zones.rift.mw_wind_gust and not profile.zones.maw.mw_wind_high and not profile.zones.maw.mw_wind_gust,"the hot part (maw, rift) has no wind layer of its own")
    check(not profile.global_layers.mw_wind_high,"no global wind: it ran in every zone")
    check(profile.zones.fang.mw_wind_high and profile.zones.valhalla.mw_wind_high,"the icy part and the summit have it")
end

-- 3. the weather's wind -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local function wind_gains(world_profile,zone_id,snow)
        clear_clock()
        audio.attach(world_profile.bank,"main:/main#")
        local node
        for _,z in ipairs(frost.art_zones) do if z.id==zone_id then node=math.floor((z.nodes[1]+z.nodes[2])/2) end end
        local s=session_at(frost,world_profile,node,{weather={enabled=true,rain_intensity=0,snow_intensity=snow,road_wetness=0,snow_amount=snow*.8,shelter=0}})
        local state=ambience.new(s)
        if state.gust then state.gust.wait=nil;state.gust.t=1e6;state.gust.level=1 end
        local out={}
        s.clock.time=1
        ambience.step(state,s,DT)
        for id,g in pairs(state.target) do out[id]=g end
        if state.gust then out.level=state.gust.level end
        return out
    end
    local no_lift={}
    for k,v in pairs(profile) do no_lift[k]=v end
    no_lift.wind_lift=nil;no_lift.gusts=nil
    local lifted=wind_gains(profile,"fang",1.0)
    local plain=wind_gains(no_lift,"fang",1.0)
    -- heavy snow: wind = 1.2; with the lift of 0.35 the layers take 1 + 0.42
    check(profile.wind_lift==.35,"the profile takes 0.35 of the weather's wind")
    near(lifted.mw_wind_high/profile.zones.fang.mw_wind_high,1+1.2*profile.wind_lift,.02,"the heaviest snow lifts the wind layer 1.42 times (the gust is applied to the output, not to this target)")
    near(plain.mw_wind_high/profile.zones.fang.mw_wind_high,2.2,.02,"without wind_lift it was 2.2 times")
    local rift=wind_gains(profile,"rift",1.0)
    near(rift.mw_wind_high or 0,.2*1.2*profile.wind_lift,.01,"in the hot rift only the high wind the weather adds is there: 0.2 x wind x lift")
    local dry=wind_gains(profile,"fang",0)
    near(dry.mw_wind_high,profile.zones.fang.mw_wind_high,.01,"dry: the profile's gain")
    for _,name in ipairs({"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign"}) do
        local other=require("game.content.audio.worlds."..name)
        check(other.gusts==nil and other.wind_lift==nil,name.." has neither gusts nor wind_lift: its wind is what it was")
    end
end

-- 4. the ice ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local function make(world_profile,rt,wx_state)
    clear_clock()
    audio.attach("race","main:/main#")
    local s=session_at(rt,world_profile,1,{weather=wx_state})
    local wx=weather.new(s)
    return s,wx
end
local function run(s,wx,seconds,ground)
    for _=1,math.floor(seconds/DT+.5) do s.clock.time=s.clock.time+DT;voices.update(DT);weather.step(wx,s,DT,ground or "road",nil) end
end
do
    local s,wx=make(profile,frost,nil)                                  -- no weather system at all: a dry probe, a developer run
    run(s,wx,3)
    check(not snow_snapshot(wx),"dry road, no frost: no swish")
    s.zone_state[1].ice_lake=true
    run(s,wx,3)
    local h=snow_snapshot(wx)
    check(h,"inside a frost zone the swish runs, also without a weather system")
    near(wx.loops.snow.gain,1.0*1,.02,"at the full level of the snow swish at full speed (speed 30 m/s)")
    near(wx.snow_pitch,1.3,.02,"the pitch glides to 1.3")
    check(pitches[h.url]~=nil and math.abs(pitches[h.url]-1.3)<.03,"and the voice's own speed property follows ("..tostring(pitches[h.url])..")")
    s.karts[1].speed=0
    run(s,wx,3)
    check(not snow_snapshot(wx),"a standing kart on the ice makes no roll")
    s.karts[1].speed=30
    run(s,wx,3)
    check(snow_snapshot(wx),"it rolls again")
    run(s,wx,3,"offroad")
    check(not snow_snapshot(wx),"off the road (the floor, the kerb): the ice layer is silent, as every weather layer is")
    run(s,wx,3,"road")
    s.zone_state[1].ice_lake=false
    run(s,wx,4)
    check(not snow_snapshot(wx),"four seconds after the zone nothing of it runs")
    check(voices.loop_started-voices.loop_ended==voices.count(),"every loop that started and did not end is a voice of the registry")
    -- snow and ice together: the swish is the snow's (level 1 at full snow) with the ice's pitch
    local w2={enabled=true,rain_intensity=0,snow_intensity=1,road_wetness=0,snow_amount=.8,shelter=0}
    local s2,wx2=make(profile,frost,w2)
    run(s2,wx2,4)
    near(wx2.snow_pitch,1,.02,"in the snow outside a frost zone: the old pitch")
    local plain_gain=wx2.loops.snow.gain
    s2.zone_state[1].ice_shelf=true
    run(s2,wx2,4)
    near(wx2.snow_pitch,1.3,.02,"in the snow inside a frost zone: the ice's pitch")
    check(wx2.loops.snow.gain>=plain_gain-.01,"and not quieter than the snow alone")
    for _,id in ipairs({"rain_light","rain_heavy","tire","snow"}) do if wx.loops[id].handle then audio.stop_loop(wx.loops[id].handle) end;if wx2.loops[id].handle then audio.stop_loop(wx2.loops[id].handle) end end
    -- a grip zone of another kind (the tracks of the game have oil, mud, boost: their zone_state is true as well) is not ice
    local s4,wx4=make(profile,frost,nil)
    s4.track.grip_zones={{id="oil_slick_1",kind="oil",grip=.6}}
    s4.zone_state[1].oil_slick_1=true
    run(s4,wx4,4)
    check(not snow_snapshot(wx4),"a zone of kind oil is not frost: no ice roll")
    for _,id in ipairs({"rain_light","rain_heavy","tire","snow"}) do if wx4.loops[id].handle then audio.stop_loop(wx4.loops[id].handle) end end
    -- the ice floor of a shortcut (Sprint 6 F05-T05: the Glacier Cut) rolls like a frost zone, and stops with it
    local s5,wx5=make(profile,frost,nil)
    s5.track.shortcuts=frost.shortcuts
    s5.zone_state[1].glacier_ice=true
    run(s5,wx5,4)
    check(snow_snapshot(wx5),"the ice of the Glacier Cut rolls like a frost zone")
    s5.zone_state[1].glacier_ice=false
    run(s5,wx5,4)
    check(not snow_snapshot(wx5),"and is silent behind the tunnel")
    for _,id in ipairs({"rain_light","rain_heavy","tire","snow"}) do if wx5.loops[id].handle then audio.stop_loop(wx5.loops[id].handle) end end
    -- a world without frost zones never claims ice
    local iron_rt=track_of("iron_chorus").runtime
    local iron_profile=require "game.content.audio.worlds.iron_chorus"
    local s3,wx3=make(iron_profile,iron_rt,nil)
    s3.zone_state[1].ice_lake=true                                       -- the id of another track's zone: not in this track's grip zones
    run(s3,wx3,4)
    check(not snow_snapshot(wx3),"Iron Chorus has no frost zones: a zone state of another track's name makes no ice")
    local kinds={}
    for _,z in ipairs(iron_rt.grip_zones or {}) do kinds[z.kind or "?"]=true end
    check(not kinds.frost,"and its grip zones are not frost")
end

-- 5. a real lap -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    audio.attach(profile.bank,"main:/main#");audio.attach("race","main:/main#")
    clear_clock()
    local s=session_at(frost,profile,1)
    local state=ambience.new(s)
    local wx=weather.new(s)
    local nodes=#frost.points
    local ice_seconds,wrong_seconds,starts=0,0,0
    local was=false
    local zones_seen,arrived={},{}
    local maw_wind_max=0
    for node=1,nodes do
        local p=frost.points[node]
        s.karts[1].x,s.karts[1].z=p.x,p.z
        s.zone[1]=zone_index(frost,node)
        local inside=false
        for _,z in ipairs(frost.grip_zones) do
            local here=node>=z.from and node<=z.to
            s.zone_state[1][z.id]=here
            inside=inside or (here and z.kind=="frost")
        end
        for _=1,18 do
            s.clock.time=s.clock.time+DT;voices.update(DT)
            ambience.step(state,s,DT);weather.step(wx,s,DT,"road",nil)
            local running=snow_snapshot(wx)~=nil
            if running and not was then starts=starts+1 end
            was=running
            if running then ice_seconds=ice_seconds+DT end
            if running and not inside then wrong_seconds=wrong_seconds+DT end
        end
        local id=frost.art_zones[s.zone[1]].id
        if not zones_seen[id] then zones_seen[id]=true;arrived[#arrived+1]=id end
        if (id=="maw" or id=="rift") and node==frost.art_zones[s.zone[1]].nodes[2] then      -- the last node of the zone: the wind of the zone before has faded (the maw is 4.5 s long at this speed)
            local g=0
            for sid,layer in pairs(state.layers) do if WIND[sid] and layer.gain>g then g=layer.gain end end
            if g>maw_wind_max then maw_wind_max=g end
        end
    end
    check(starts==3,"the swish starts once in each of the three frost zones in a lap: "..starts)
    local expected=0
    for _,z in ipairs(frost.grip_zones) do if z.kind=="frost" then expected=expected+(z.to-z.from+1)*.3 end end
    check(ice_seconds>=expected*.85 and ice_seconds<=expected+3*3,string.format("it runs about as long as the three zones are (%.1f s of %.1f s)",ice_seconds,expected))
    check(wrong_seconds<=3*3,string.format("and, with its stop, no more than three seconds after each zone outside it (%.1f s)",wrong_seconds))
    check(#arrived==8,"all eight zones were driven through ("..#arrived..")")
    check(maw_wind_max<.25,string.format("the hot part (maw, rift) has no wind to speak of at the end of its zones (%.2f)",maw_wind_max))
    release(state)
    for _,id in ipairs({"rain_light","rain_heavy","tire","snow"}) do if wx.loops[id].handle then audio.stop_loop(wx.loops[id].handle) end end
    check(voices.count()==0 and voices.loop_started-voices.loop_ended==0,"the end of the session ends every voice")
end

print("AUDIO FROST PASS: "..checks.." checks")
