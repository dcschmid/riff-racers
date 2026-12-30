-- The forecast: what an observer BELIEVES about the weather of the rest of the race.
-- The truth is the race's seeded weather timeline (core/weather/timeline.lua). Nobody sees it: every observer (the
-- player's panel, each of the twelve drivers) gets the truth plus an error that grows with how far ahead it looks and
-- shrinks with the observer's weather skill (the driver's rain/snow skill, the neutral 0.5 for the player). The error
-- is a pure function of (race seed, observer key, race-progress bucket), so a forecast never flickers between two
-- looks and converges on the truth as the moment comes closer. Decisions only: the road, the grip and the physics never read
-- a belief, so a driver that misreads the sky pays for it with the same rules as everybody else.
local random=require "game.core.ai.random"
local tyres=require "game.core.pit.tyres"
local data=require "game.content.foundation.pitstop"
local F=data.forecast
local M={}
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local DRAWS={}              -- seed -> observer -> bucket -> {z,y}; bounded by the seeds a session ever uses (reset by M.forget)
local UNIFORM=3.4641016        -- sqrt(12): a uniform draw in [-.5,.5] times this has unit variance
-- The state the timeline is heading for at race progress p (the keyframe in force): {wet,snow,kind,label,level}.
function M.truth(w,p)
    local keys=w.timeline.keyframes
    local key=keys[1]
    for i=1,#keys do
        if keys[i].progress<=p then key=keys[i] else break end
    end
    local state=w.rungs[key.rung].state
    return {wet=state.wet_cap,snow=state.snow_cap,kind=state.kind,label=state.label,level=state.precip*(key.intensity or 1)}
end
-- Drops the remembered draws (a new race; tests).
function M.forget() for k in pairs(DRAWS) do DRAWS[k]=nil end end
-- Standard deviation of the error at a lead (race fractions ahead) for an observer of the given skill (0..1).
function M.error(lead,skill)
    local relief=1-F.skill_relief*clamp(((skill or .5)-.5)*2,-1,1)
    return (F.error_base+F.error_lead*clamp(lead/.5,0,1))*relief
end
-- One perceived sample at progress p seen from progress `now`.
local function perceive(w,seed,key,skill,now,p)
    local truth=M.truth(w,p)
    local sd=M.error(math.max(0,p-now),skill)
    local bucket=math.floor(p*40+.5)
    -- the two draws of a (race seed, observer, bucket) never change: remembered per observer (a few hundred numbers for a whole race)
    local byseed=DRAWS[seed]
    if not byseed then byseed={};DRAWS[seed]=byseed end
    local byobserver=byseed[key]
    if not byobserver then byobserver={};byseed[key]=byobserver end
    local draw=byobserver[bucket]
    if not draw then
        draw={(random.choice(seed,"forecast:"..key,bucket,1)-.5)*UNIFORM,(random.choice(seed,"forecast:"..key,bucket,2)-.5)*UNIFORM}
        byobserver[bucket]=draw
    end
    local z,y=draw[1],draw[2]
    -- a snow track cannot rain and a rain track cannot snow: the error only blurs what the sky can do there. A sky that leaves no snow is read as such: the speed
    -- set pays on any snow, so an error around zero would send drivers to the frost set under a clear sky
    local snowy=w.profile and w.profile.ladder=="snow"
    return snowy and 0 or clamp(truth.wet+z*sd,0,1),snowy and truth.snow>0 and clamp(truth.snow+y*sd,0,1) or 0,sd,truth
end
M.perceive=perceive
local function chance(amount) return clamp(amount*1.8,0,F.chance_cap) end
-- The believed weather over a stretch of the race [from, to] (race fractions), as the average of `samples` looks.
-- Returns {wet,snow,rain,snow_chance,error,confident}.
function M.window(w,seed,key,skill,now,from,to)
    local n=F.samples
    local wet,snow,sd=0,0,0
    for i=1,n do
        local p=from+(to-from)*(i-.5)/n
        local a,b,e=perceive(w,seed,key,skill,now,p)
        wet,snow,sd=wet+a,snow+b,sd+e
    end
    wet,snow,sd=wet/n,snow/n,sd/n
    return {wet=wet,snow=snow,rain=chance(wet),snow_chance=chance(snow),error=sd,confident=sd<=F.confident_error}
end
-- The words the panel shows for a stretch: "CLEAR", "RAIN POSSIBLE", "SNOW LIKELY" ... with the chance in percent.
function M.words(win)
    local amount,kind=win.rain,"RAIN"
    if win.snow_chance>win.rain then amount,kind=win.snow_chance,"SNOW" end
    if amount<.2 then return "DRY",0 end
    local pct=math.floor(amount*100/5+.5)*5
    if amount<.5 then return kind.." POSSIBLE",pct end
    if amount<.8 then return kind.." LIKELY",pct end
    return kind,pct
end
-- The exact present: the sky and the road as they are now (no error: the player can see it).
function M.now(w,lines_words)
    local sky=w.enabled and w.current_state and require("game.content.foundation.weather").states[w.current_state]
    local wet,snow=w.road_wetness or 0,w.snow_amount or 0
    local road="DRY"
    if (w.snow_packed or 0)>.55 and snow>.3 then road="PACKED SNOW"
    elseif snow>.25 then road="SNOW"
    elseif wet>.6 then road="WET"
    elseif wet>.25 then road="DAMP" end
    return {sky=sky and sky.label or "CLEAR",road=road,wet=wet,snow=snow}
end
-- Which compound suits a believed stint best: the mean fit over `samples` looks, SPEED wins unless another beats it by a margin.
-- Returns the winner id and the table of scores.
function M.recommend(w,seed,key,skill,now,span)
    local n=F.samples
    local scores={dry=0,wet=0,snow=0}
    for i=1,n do
        local p=now+(span or F.stint_share)*(i-.5)/n
        local a,b=perceive(w,seed,key,skill,now,math.min(.999,p))
        for id in pairs(scores) do scores[id]=scores[id]+tyres.fit(id,a,b)/n end
    end
    local pick,best="dry",scores.dry
    for _,id in ipairs(tyres.COMPOUNDS) do
        if scores[id]>best+F.recommend_margin then pick,best=id,scores[id] end
    end
    return pick,scores
end
-- The whole panel in one table (race start: now = 0). `skill` is the observer's weather skill; `key` its identity.
function M.panel(w,seed,key,skill,now,laps)
    local out={now=M.now(w),stretch={},skill=skill}
    local cuts={0,1/3,2/3,1}
    local names={"EARLY","MID","LATE"}
    for i=1,3 do
        local win=M.window(w,seed,key,skill,now,math.max(now,cuts[i]),math.max(now+.001,cuts[i+1]))
        local text,pct=M.words(win)
        out.stretch[i]={name=names[i],window=win,text=text,percent=pct}
    end
    local pick,scores=M.recommend(w,seed,key,skill,now)
    out.pick,out.scores=pick,scores
    local confident=true
    for _,s in ipairs(out.stretch) do if not s.window.confident then confident=false end end
    out.confident=confident
    -- why: the first stretch that asks for another compound than SPEED (the reason the panel prints under the star)
    out.reason="DRY RACE EXPECTED"
    if pick~="dry" then
        for _,s in ipairs(out.stretch) do
            if s.text~="DRY" then out.reason=s.text.." "..string.lower(s.name);break end
        end
    else
        for _,s in ipairs(out.stretch) do if s.text~="DRY" then out.reason=s.text.." LATER - SPEED STILL BEST";break end end
    end
    return out
end
return M
