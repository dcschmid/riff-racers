-- Recommendation quality: FROST share under fixed skies, and over seeded real Frostfire timelines how often it names the set that truly fits best.
package.path="./?.lua;"..package.path
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=hash or function(v) return v end
local weather=require 'game.core.weather.manager'
local tyres=require 'game.core.pit.tyres'
local data=require 'game.content.foundation.pitstop'
local dry,F=data.tyres.compounds.dry,data.forecast
local source=io.open('game/core/pit/forecast.lua'):read('*a')
local function variant(find,put)
    local text=source
    if find then local a,b=text:find(find,1,true);assert(a,find);text=text:sub(1,a-1)..put..text:sub(b+1) end
    return assert(loadstring(text))()
end
local function oracle(f,w,span)
    local s={dry=0,wet=0,snow=0}
    for i=1,F.samples do
        local t=f.truth(w,math.min(.999,span*(i-.5)/F.samples))
        for id in pairs(s) do s[id]=s[id]+tyres.fit(id,t.wet,t.snow)/F.samples end
    end
    local pick,best='dry',s.dry
    for _,id in ipairs(tyres.COMPOUNDS) do if s[id]>best+F.recommend_margin then pick,best=id,s[id] end end
    return pick
end
local VARIANTS={
    {'before the change',0.05,nil},
    {'penalty only',0.05,0.48},
    {'dry sky is certain',0.05,0.48,'    local z,y=draw[1],draw[2]\n','    local z,y=draw[1],draw[2]\n    if truth.snow==0 and truth.wet==0 then y,z=0,0 end\n'},
    {'noise needs .1 snow',0.05,0.48,'clamp(truth.snow+y*sd,0,1)','clamp(truth.snow+(truth.snow>0 and y*sd or math.max(0,y*sd-.1)),0,1)'},
}
for _,v in ipairs(VARIANTS) do
    dry.snow_ideal,dry.snow_rate=v[2],v[3]
    local f=variant(v[4],v[5])
    local line=string.format('%-21s',v[1])
    for _,state in ipairs({'clear_cold','flurries','light_snow'}) do
        local w=weather.new('frostfire_run',{seed=1,laps=3,override={state=state}})
        local frost=0;f.forget()
        for seed=1,1500 do if f.recommend(w,seed,'d'..(seed%12),.5,0)=='snow' then frost=frost+1 end end
        line=line..string.format('  %s %3.0f%%',state,frost/15)
    end
    local right,wrong_frost,n=0,0,1500
    f.forget()
    for seed=1,n do
        local w=weather.new('frostfire_run',{seed=seed,laps=5})
        local got,best=f.recommend(w,seed,'d'..(seed%12),.5,0,F.stint_share),oracle(f,w,F.stint_share)
        if got==best then right=right+1 elseif got=='snow' then wrong_frost=wrong_frost+1 end
    end
    print(line..string.format('  | real timelines: right %.0f%%, FROST when SPEED fits better %.0f%%',right/n*100,wrong_frost/n*100))
end
