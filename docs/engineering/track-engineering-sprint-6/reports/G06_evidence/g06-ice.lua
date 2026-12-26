-- Frostfire under a clear cold sky: twelve drivers, three laps, everyone held on one compound. Analytic ground, three race seeds. Run from the repository root.
package.path="./?.lua;"..package.path
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=hash or function(v) return v end
local field=require 'tests.weather_field'
local catalog=require 'game.content.catalog'
local item=catalog.track('frostfire_run')
local world=catalog.world(item.world_id).config
for _,compound in ipairs({'dry','wet','snow'}) do
    local t={mean=0,walls=0,recoveries=0,spins=0,finished=0,ice=0,ice_n=0}
    local seeds={731,100,2024}
    for _,seed in ipairs(seeds) do
        local r=field.run{world=world,track=require(item.runtime_module),seed=seed,laps=3,weather={seed=1,override={state='clear_cold'}},
            on_tick=function(session)
                for i,k in ipairs(session.karts) do
                    if k.tyres then k.tyres.compound=compound end
                    if session.zone_state[i].ice_lake then t.ice=t.ice+k.speed;t.ice_n=t.ice_n+1 end
                end
            end}
        local s=field.summary(r)
        t.mean=t.mean+s.mean/#seeds;t.walls=t.walls+s.walls;t.recoveries=t.recoveries+s.recoveries;t.spins=t.spins+s.spins;t.finished=t.finished+s.finished
    end
    print(string.format('%-4s mean %.2f s  finished %d/36  walls %d  recoveries %d  spins %d  speed on the ice lake %.2f m/s',compound,t.mean,t.finished,t.walls,t.recoveries,t.spins,t.ice/math.max(1,t.ice_n)))
end
