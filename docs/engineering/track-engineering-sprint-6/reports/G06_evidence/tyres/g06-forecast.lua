-- How often the recommendation says FROST, for 2000 race seeds per weather state, with the speed set's snow penalty as given.
package.path="./?.lua;"..package.path
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=hash or function(v) return v end
local weather=require 'game.core.weather.manager'
local forecast=require 'game.core.pit.forecast'
local data=require 'game.content.foundation.pitstop'
local dry=data.tyres.compounds.dry
for _,v in ipairs({{'before (no penalty)',0.05,nil},{'penalty from 0',0,0.48},{'penalty from .05',0.05,0.48}}) do
    dry.snow_ideal,dry.snow_rate=v[2],v[3]
    local line=string.format('%-20s',v[1])
    for _,state in ipairs({'clear_cold','cloudy','flurries','light_snow'}) do
        local w=weather.new('frostfire_run',{seed=1,laps=3,override={state=state}})
        local frost=0
        forecast.forget()
        for seed=1,2000 do
            if forecast.recommend(w,seed,'d'..(seed%12),.5,0)=='snow' then frost=frost+1 end
        end
        line=line..string.format('  %s %3.0f%%',state,frost/20)
    end
    print(line)
end
