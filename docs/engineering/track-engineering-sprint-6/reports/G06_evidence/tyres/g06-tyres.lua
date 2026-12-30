-- One Frostfire weather state: twelve drivers, three laps, three race seeds. Everyone held on one compound, then "own" = the drivers choose and stop
-- themselves. Analytic ground. Run from a repository root: luajit g06-tyres.lua <state>
package.path="./?.lua;"..package.path
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=hash or function(v) return v end
local out=io.write
print=function() end          -- the race's own pit log
local field=require 'tests.weather_field'
local events=require 'game.core.audio.events'
local catalog=require 'game.content.catalog'
local item=catalog.track('frostfire_run')
local world=catalog.world(item.world_id).config
local state=arg[1]
for _,compound in ipairs({'dry','wet','snow','own'}) do
    local t={mean=0,walls=0,recoveries=0,finished=0,stops=0,start={dry=0,wet=0,snow=0}}
    local seeds={731,100,2024}
    for _,seed in ipairs(seeds) do
        local hooked,counted=false,false
        local r=field.run{world=world,track=require(item.runtime_module),seed=seed,laps=3,weather={seed=1,override={state=state}},
            on_tick=function(session)
                if not hooked then hooked=true;events.on(session.bus,'pit_stop_done',function() t.stops=t.stops+1 end) end
                for _,k in ipairs(session.karts) do
                    if k.tyres and compound~='own' then k.tyres.compound=compound end
                    if k.tyres and not counted then t.start[k.tyres.compound]=t.start[k.tyres.compound]+1 end
                end
                counted=counted or session.karts[1].tyres~=nil
            end}
        local s=field.summary(r)
        t.mean=t.mean+s.mean/#seeds;t.walls=t.walls+s.walls;t.recoveries=t.recoveries+s.recoveries;t.finished=t.finished+s.finished
    end
    out(string.format('%-11s %-4s mean %7.2f s  finished %d/36  walls %d  recoveries %d',state,compound,t.mean,t.finished,t.walls,t.recoveries))
    if compound=='own' then out(string.format('  start speed/rain/frost %d/%d/%d  stops %d',t.start.dry,t.start.wet,t.start.snow,t.stops)) end
    out('\n')
end
