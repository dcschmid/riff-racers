hash=hash or function(v) return v end
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local intro=require "game.core.race.intro"
local overlay=require "game.core.overlay"
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local registry=require("game.content.catalog").tracks
local query=require "game.core.track.query"
local count=0
local function check(ok,why) count=count+1;assert(ok,why) end
local function make(entry,seed,mode)
    local world=overlay.apply(require "game.worlds.metal.world",entry.overlay)
    local track=entry.runtime
    local env={surface=function() return "road" end,ground=function() return .0,0 end}
    return runtime.new(world,track,env,{difficulty=mode or "headliner",seed=seed,intro="show"})
end
for _,entry in ipairs(registry) do
    for seed=1,4 do
        local s=make(entry,seed)
        check(s.intro~=nil,entry.id.." has authored paths")
        local p=s.intro;p.active=true
        local original={}
        for id,k in ipairs(s.karts) do original[id]={k.x,k.y,k.z} end
        check(#s.karts==12,"twelve entrants")
        check(not manager.start(s.race),"cannot bypass active intro")
        manager.step(s.race,2);s.race.paused=true;local t=p.t;manager.step(s.race,20)
        check(p.t==t and s.race.elapsed==0,"pause freezes intro and race")
        s.race.paused=false
        for n=1,600 do
            manager.step(s.race,1/120)
            if p.finished then break end
            if p.focus then check(s.entries[p.focus]~=nil,"focus points to a real entrant") end
        end
        while not p.finished do manager.step(s.race,1/120) end
        check(p.seen and not p.skipped and s.race.phase=="countdown","natural completion to countdown")
        check(s.race.countdown==3 and s.race.elapsed==0,"one full countdown, no elapsed time")
        for id,k in ipairs(s.karts) do check(k.x==original[id][1] and k.y==original[id][2] and k.z==original[id][3],"grid unchanged") end
        check(not manager.skip_intro(s.race),"late skip idempotent")
        manager.step(s.race,3)
        check(s.race.phase=="racing" and s.race.go_serial==1 and s.race.elapsed==0,"one authoritative GO")
        manager.step(s.race,.1);check(s.race.elapsed==.1,"race timer starts after GO")
    end
    for _,skip_at in ipairs({0,1,3.6,5,6.5,7.6}) do
        local s=make(entry,71);s.intro.active=true;manager.step(s.race,skip_at)
        check(manager.skip_intro(s.race),"skip accepted in every intro phase")
        for n=1,20 do check(not manager.skip_intro(s.race),"repeated skip no-op") end
        check(not s.intro.seen and s.intro.skipped,"manual skip never seen")
        check(s.race.countdown==3 and s.race.phase=="countdown","skip retains full countdown")
    end
end
local p=require("game.core.progression.profile").sanitize({seen_intros={iron_chorus=true,razorline_riot=false}})
check(p.seen_intros.iron_chorus and not p.seen_intros.razorline_riot,"seen history survives sanitize")
local app=require "game.app.state"
local schema=require "game.core.preferences.schema"
local options=require "game.app.race_options"
local old_settings,old_launch=app.settings,app.launch
app.settings=p;app.launch={track_id="iron_chorus",mode="solo"}
check(options.intro_mode()=="show","default always show")
schema.set(p,"gameplay.race_intro","FIRST TIME PER TRACK")
check(options.intro_mode()=="skip","first time skips completed track")
app.launch.track_id="razorline_riot"
check(options.intro_mode()=="show","first time preserves unviewed track")
schema.set(p,"gameplay.race_intro","ALWAYS SKIP")
check(options.intro_mode()=="skip","always skip bypasses presentation")
app.launch.mode="coop";schema.set(p,"gameplay.race_intro","ALWAYS SHOW")
check(options.intro_mode()=="show","co-op shares intro preference")
app.settings,app.launch=old_settings,old_launch
for _,difficulty in ipairs(require("game.core.race.difficulty").data) do
    local s=make(registry[1],13,difficulty.id)
    check(#s.karts==12 and s.track.laps==difficulty.lap_count,"intro preserves grid/laps of every difficulty")
    s.intro.active=true
    local k=s.karts[1];local x,z=k.x,k.z
    for n=1,300 do runtime.step(s,{throttle=1,brake=0,steer=0,drift=false},1/60,false) end
    check(k.x==x and k.z==z and s.race.elapsed==0,"held throttle cannot move a racer during intro")
    manager.skip_intro(s.race)
    for n=1,170 do runtime.step(s,{throttle=1,brake=0,steer=0,drift=false},1/60,false) end
    check(k.x==x and k.z==z and s.race.elapsed==0,"held throttle cannot move a racer before GO")
end
print("RACE INTRO PASS "..count.." assertions")
