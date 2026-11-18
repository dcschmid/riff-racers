-- The tyre choice before the race (game/core/pit/choice.lua): a clear panel, the recommendation pre-selected, an uncertain forecast,
-- twelve explained AI choices from their own beliefs, no extra waiting.
local weather=require "game.core.weather.manager"
local choice=require "game.core.pit.choice"
local tyres=require "game.core.pit.tyres"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function session(id,seed,laps)
    local w=weather.new(id,{seed=seed,laps=laps})
    local s={track={id=id,laps=laps,checkpoints={{},{},{},{}}},seed=seed,weather=w,pit={busy={}},grid_tyres={},clock={time=0},
        race={phase="ready",track={laps=laps,checkpoints={{},{},{},{}}},drivers={}},participants={},ai={},entries={},karts={},
        ai_config={quality=true,personalities={}}}
    for i=1,12 do
        s.participants[i]={type=i==1 and "human" or "ai"}
        s.race.drivers[i]={laps=0,progress=0,position=i,lap_times={}}
        s.entries[i]={driver="d"..i}
        s.ai_config.personalities[i]={risk=i/12,patience=1-i/12,weather={rain_skill=i/12,snow_skill=.5}}
    end
    return s
end
-- 1. a panel with the three facts and a recommendation, selected by default
local wet_seed
for seed=1,300 do
    local w=weather.new("iron_chorus",{seed=seed,laps=7})
    local picks=require("game.core.pit.forecast").recommend(w,seed,"human:1",.5,0)
    if picks=="wet" then wet_seed=seed;break end
end
check(wet_seed,"a seed whose forecast recommends RAIN exists")
local s=session("iron_chorus",wet_seed,7)
choice.init(s,{})
local view=choice.view(s,1)
check(view and view.sky and view.road and #view.stretch==3 and #view.options==2,"sky, road, three stretches, two compounds on a rain track")
check(view.selected==view.pick and view.pick=="wet","the recommendation is pre-selected: doing nothing is a valid choice")
local star=0
for _,o in ipairs(view.options) do if o.recommended then star=star+1 end end
check(star==1,"exactly one recommendation is marked")
-- 2. changing the choice with the wheel, one step per push, only before the start
choice.input(s,1,{steer=1});check(s.grid_tyres[1]~="wet" or #view.options==1,"a push to the right picks the next compound")
choice.input(s,1,{steer=1})
local after=s.grid_tyres[1]
choice.input(s,1,{steer=0})
choice.input(s,1,{steer=1})
check(s.grid_tyres[1]~=after,"the stick must return before the next step")
s.race.phase="racing"
local locked=s.grid_tyres[1]
choice.input(s,1,{steer=-1});choice.input(s,1,{steer=0});choice.input(s,1,{steer=-1})
check(s.grid_tyres[1]==locked and choice.view(s,1)==nil,"after the start the choice is locked and the panel is gone")
-- 3. a rain track never offers FROST, a snow track never RAIN
for _,o in ipairs(choice.view((function() local r=session("iron_chorus",wet_seed,7);choice.init(r,{});return r end)(),1).options) do check(o.id~="snow","no FROST on a rain track") end
local fs=session("frostfire_run",9,7);choice.init(fs,{})
for _,o in ipairs(choice.view(fs,1).options) do check(o.id~="wet","no RAIN on a snow track") end
for _=1,6 do choice.cycle(fs,1,1);check(fs.grid_tyres[1]~="wet","cycling skips RAIN on a snow track") end
-- 4. twelve drivers each take a compound for a reason, and temperaments differ when the sky is uncertain
local differ=false
for seed=1,200 do
    local r=session("iron_chorus",seed,9);choice.init(r,{})
    local first
    for i=2,12 do
        check(r.grid_tyres[i] and r.tyre_reason[i],"every driver has a compound and a reason")
        first=first or r.grid_tyres[i]
        if r.grid_tyres[i]~=first then differ=true end
    end
end
check(differ,"drivers disagree on an uncertain sky (their forecasts and temperaments differ)")
-- 5. no weather, no lane: nothing to choose
local plain=session("iron_chorus",1,5);plain.weather=weather.disabled();choice.init(plain,{})
check(plain.tyre_panel==nil and choice.view(plain,1)==nil,"a dry race without weather has no panel")
local lane_less=session("iron_chorus",1,5);lane_less.pit=nil;choice.init(lane_less,{})
check(lane_less.tyre_panel==nil,"no pit lane, no rubber, no panel")
-- 7. the wheel's two sides are two separate edges (the game's steering value is positive to the LEFT: core/kart/input.lua), one step per push each
do
    local e=session("iron_chorus",wet_seed,7);choice.init(e,{})
    choice.input(e,1,{steer=1})
    check(e.tyre_edge[1]=="left","a push to the left (positive steering) is the left edge")
    local after_left=e.tyre_pick[1]
    choice.input(e,1,{steer=1})
    check(e.tyre_pick[1]==after_left,"a held push is one step")
    choice.input(e,1,{steer=-1})
    check(e.tyre_edge[1]=="right" and e.tyre_pick[1]~=after_left,"a push to the right (negative steering) is the other edge and steps again")
    choice.input(e,1,{steer=0})
    check(e.tyre_edge[1]=="neutral","the stick back in the middle re-arms both edges")
end
-- 8. the expected grip next to each compound is the forecast's own number: every option carries it, the best one sits at 0 points, none is negative or above 100
for seed=1,60 do
    for _,track in ipairs({"iron_chorus","frostfire_run"}) do
        local g=session(track,seed,7);choice.init(g,{})
        local v=choice.view(g,1)
        local best_loss,count=math.huge,0
        for _,o in ipairs(v.options) do
            count=count+1
            check(type(o.score)=="number" and o.score>0 and o.score<=1 and math.floor(o.loss)==o.loss and o.loss>=0 and o.loss<=100,"every option carries a grip score and a whole-number loss")
            best_loss=math.min(best_loss,o.loss)
        end
        check(best_loss==0 and count==2,"the best compound on offer is at 0 points; two compounds are on offer")
        -- the score IS the forecast's: it equals the tyre model's fit averaged over the believed stint
        local _,scores=require("game.core.pit.forecast").recommend(g.weather,seed,"human:1",.5,0)
        for _,o in ipairs(v.options) do check(o.score==scores[o.id],"the option's score is the forecast's score") end
    end
end
-- a panel without scores (nothing computed) shows no number: the view says nil, never a guess
local blank=session("iron_chorus",wet_seed,7);choice.init(blank,{});blank.tyre_panel[1].scores=nil
for _,o in ipairs(choice.view(blank,1).options) do check(o.score==nil and o.loss==nil,"no scores, no grip numbers") end
-- the selection is what the race gets: grid_tyres always equals tyre_pick for the human, whatever was pressed
do
    local f=session("iron_chorus",wet_seed,7);choice.init(f,{})
    for step=1,9 do
        choice.input(f,1,{steer=step%2==0 and 1 or -1});choice.input(f,1,{steer=0})
        check(f.grid_tyres[1]==f.tyre_pick[1],"the grid compound always follows the selection")
    end
end
-- 6. the forecast is labelled uncertain
check(type(view.confident)=="boolean","the panel says whether the forecast is confident")
print(string.format("TYRE CHOICE PASS: %d assertions",count))
