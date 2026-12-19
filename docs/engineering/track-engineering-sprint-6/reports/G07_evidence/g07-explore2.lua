package.path="./?.lua;"..package.path
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=hash or function(v) return v end
local out=io.write
print=function() end
local runtime=require 'game.main.runtime'
local step=runtime.step
local events=require 'game.core.audio.events'
local pit=require 'game.core.pit.manager'
local world=require 'game.worlds.metal.world'
local TRACKS={iron_chorus='game.worlds.metal.track',razorline_riot='game.worlds.metal.razorline_riot.track',cathedral_of_ash='game.worlds.metal.cathedral_of_ash.track',
    machine_reign='game.worlds.metal.machine_reign.track',frostfire_run='game.worlds.metal.frostfire_run.track'}
local id=arg[1]
local worst,wy,stops,done,rec,hooked,served=0,0,0,{},0,false,{}
runtime.step=function(session,input,dt,auto,pi)
    if not hooked then hooked=true
        events.on(session.bus,'special_route_complete',function(d) done[d.route_id]=(done[d.route_id] or 0)+1 end)
        events.on(session.bus,"pit_stop_done",function(d) stops=stops+1;served[d.driver_id]=true end)
        events.on(session.bus,'recovery',function() rec=rec+1 end)
    end
    if session.race.elapsed>20 then for _,i in ipairs({3,6,9}) do local p=session.karts[i].pit;if (not p or p.state=="RACING") and not served[i] then session.ai[i].pit=true end end end
    local before={}
    for i,k in ipairs(session.karts) do before[i]={x=k.x,z=k.z,y=k.y} end
    step(session,input,dt,auto,pi)
    for i,k in ipairs(session.karts) do
        worst=math.max(worst,math.sqrt((k.x-before[i].x)^2+(k.z-before[i].z)^2));wy=math.max(wy,math.abs(k.y-before[i].y))
    end
end
local field=require 'tests.weather_field'
local t0=os.clock()
local r=field.run{world=world,track=require(TRACKS[id]),seed=731,laps=3,difficulty='legendary_set'}
local u={}
for k,v in pairs(done) do u[#u+1]=k..'='..v end
out(string.format('%-17s finished %d  stops %d  recoveries %d  worst plan step %.3f m  worst height step %.3f m  %s  %.0f s\n',id,field.summary(r).finished,stops,rec,worst,wy,table.concat(u,' '),os.clock()-t0))
