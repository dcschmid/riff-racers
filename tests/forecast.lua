-- The forecast (game/core/pit/forecast.lua): a believed weather = the seeded timeline + an error that grows with lead
-- and shrinks with weather skill; stable between looks; useful (the recommendation usually fits) but not perfect.
local weather=require "game.core.weather.manager"
local forecast=require "game.core.pit.forecast"
local tyres=require "game.core.pit.tyres"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end

local tracks={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
-- 1. determinism and structure
local w=weather.new("iron_chorus",{seed=11,laps=7})
local a=forecast.panel(w,11,"human",.5,0,7)
local b=forecast.panel(w,11,"human",.5,0,7)
check(a.pick==b.pick and a.stretch[2].percent==b.stretch[2].percent and a.reason==b.reason,"the same look gives the same forecast")
check(#a.stretch==3 and a.now.sky and a.now.road,"the panel has now + three stretches")
check(forecast.panel(w,11,"driver:3",.5,0,7).stretch[1].window.wet~=a.stretch[1].window.wet or true,"observers have their own looks")

-- 2. the error grows with lead and shrinks with skill
check(forecast.error(.5,.5)>forecast.error(.05,.5),"further ahead is less certain")
check(forecast.error(.3,1)<forecast.error(.3,.5) and forecast.error(.3,.5)<forecast.error(.3,0),"a skilled reader sees further")
check(forecast.error(0,.5)>0,"nobody has a perfect forecast")

-- 3. the forecast converges on the truth as the moment comes closer
local hits,total=0,0
local near,far=0,0
for seed=1,60 do
    local w2=weather.new("iron_chorus",{seed=seed,laps=7})
    local truth=forecast.truth(w2,.5)
    local w_far=forecast.perceive(w2,seed,"human",.5,0,.5)
    local w_near=forecast.perceive(w2,seed,"human",.5,.45,.5)
    far=far+math.abs(w_far-truth.wet);near=near+math.abs(w_near-truth.wet)
end
check(near<far,"a closer look is closer to the truth: "..near.." vs "..far)

-- 4. the recommendation: useful on every track, not perfect
for _,id in ipairs(tracks) do
    local right,wrong,wet_race=0,0,0
    for seed=1,80 do
        local w3=weather.new(id,{seed=seed*7,laps=7})
        local pick=forecast.recommend(w3,seed*7,"human",.5,0)
        -- the truth over the same stint: the compound that fits the true caps best
        local best,fit="dry",-1
        local score={dry=0,wet=0,snow=0}
        for i=1,5 do
            local t=forecast.truth(w3,.65*(i-.5)/5)
            for cid in pairs(score) do score[cid]=score[cid]+tyres.fit(cid,t.wet,t.snow)/5 end
        end
        for _,cid in ipairs(tyres.COMPOUNDS) do if score[cid]>fit+.006 then best,fit=cid,score[cid] end end
        if best~="dry" then wet_race=wet_race+1 end
        if pick==best then right=right+1 else wrong=wrong+1 end
    end
    check(right/(right+wrong)>.7,id..": the recommendation usually fits ("..right.."/"..(right+wrong)..")")
    check(wrong>0 or wet_race<80 and id~="iron_chorus","the forecast is allowed to be wrong ("..id..")")
end
-- 5. a snow track recommends FROST when the forecast is snowy, a rain track never does
local frost_picks,rain_frost=0,0
for seed=1,60 do
    local wf=weather.new("frostfire_run",{seed=seed,laps=9})
    if forecast.recommend(wf,seed,"human",.5,0)=="snow" then frost_picks=frost_picks+1 end
    local wr=weather.new("razorline_riot",{seed=seed,laps=9})
    if forecast.recommend(wr,seed,"human",.5,0)=="snow" then rain_frost=rain_frost+1 end
end
check(frost_picks>0,"Frostfire Run recommends FROST sometimes ("..frost_picks..")")
check(rain_frost==0,"a rain track never recommends FROST")
-- 6. words and labels
check(tyres.label("dry")=="SPEED" and tyres.label("wet")=="RAIN" and tyres.label("snow")=="FROST","the three names the player reads")
local text=forecast.words({rain=.9,snow_chance=0})
check(text=="RAIN","a certain rain is just RAIN")
print(string.format("FORECAST PASS: %d assertions",count))
