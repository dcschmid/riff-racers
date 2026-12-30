-- AI random streams: SplitMix64 per driver identity (core/ai/random.lua over core/weather/rng.lua). Reproducibility, independence,
-- identity (not grid slot) keying and the absence of per-frame randomness.
local random=require "game.core.ai.random"
local driver=require "game.core.ai.driver"
local runtime=require "game.main.runtime"
local fixtures=require "tests.fixtures"
local world=require "game.worlds.metal.world"
local C=require "game.content.foundation.ai"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function draws(seed,key,n)
    local ai={random=random.seed(seed,key)};local out={}
    for i=1,n do out[i]=random.next(ai) end
    return out
end
-- Reproducible: the same seed and driver give the same sequence, any other seed or driver a different one.
local a,b=draws(731,"jax_monroe",8),draws(731,"jax_monroe",8)
for i=1,8 do check(a[i]==b[i],"a driver's stream reproduces exactly") end
local other_seed,other_driver=draws(732,"jax_monroe",8),draws(731,"sage_chen",8)
local same_seed,same_driver=0,0
for i=1,8 do if a[i]==other_seed[i] then same_seed=same_seed+1 end;if a[i]==other_driver[i] then same_driver=same_driver+1 end end
check(same_seed==0 and same_driver==0,"another seed or another driver gets a different stream")
-- Uniform on [0,1) and independent between drivers (correlation of two streams over 2000 draws).
local ids={"mika_blaze","daniel_stormforge","tex_rivers","nia_solara","rhythm_kaur","zoe_volt","jax_monroe","luca_moretti","leo_cruz","sage_chen","valen_koa","imani_reed"}
local mean_all=0
local streams={}
for i,id in ipairs(ids) do
    streams[i]=draws(918273,id,2000)
    local sum=0;for _,v in ipairs(streams[i]) do check(v>=0 and v<1,"draws stay in [0,1)");sum=sum+v end
    check(math.abs(sum/2000-.5)<.03,"each stream is uniform on average");mean_all=mean_all+sum/2000
end
local worst=0
for i=1,#ids-1 do
    local x,y=streams[i],streams[i+1]
    local mx,my,sxy,sxx,syy=0,0,0,0,0
    for n=1,2000 do mx=mx+x[n];my=my+y[n] end
    mx,my=mx/2000,my/2000
    for n=1,2000 do sxy=sxy+(x[n]-mx)*(y[n]-my);sxx=sxx+(x[n]-mx)^2;syy=syy+(y[n]-my)^2 end
    worst=math.max(worst,math.abs(sxy/math.sqrt(sxx*syy)))
end
check(worst<.06,"neighbouring drivers' streams are uncorrelated (|r|="..string.format("%.3f",worst)..")")
-- Neighbouring race seeds start far apart (the first draw of 200 consecutive seeds covers the unit interval).
local buckets={}
for seed=1000,1199 do local v=draws(seed,"mika_blaze",1)[1];buckets[math.floor(v*10)]=true end
local covered=0;for _ in pairs(buckets) do covered=covered+1 end
check(covered==10,"consecutive seeds spread over the interval")
-- One driver's draws never move another's.
local ai1={random=random.seed(731,"tex_rivers")};local ai2={random=random.seed(731,"zoe_volt")}
local expected=draws(731,"zoe_volt",5)
for _=1,500 do random.next(ai1) end
for i=1,5 do check(random.next(ai2)==expected[i],"drawing for one driver leaves another's stream untouched") end
-- A route decision is a pure function of (seed, driver, lap, route): no dependence on the draws before it.
local c1,c2=random.choice(731,"leo_cruz",3,2),random.choice(731,"leo_cruz",3,2)
check(c1==c2 and c1>=0 and c1<1,"choice is pure")
check(random.choice(731,"leo_cruz",4,2)~=c1 and random.choice(731,"leo_cruz",3,1)~=c1 and random.choice(731,"nia_solara",3,2)~=c1,"choice differs by lap, route and driver")
-- Identity, not grid slot: the stream a driver starts the race with is the one derived from its id, wherever it stands on the grid.
for _,seed in ipairs({731,1907,918273}) do
    local session=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty="legendary_set",seed=seed})
    session.race.phase="racing"
    runtime.step(session,nil,1/60,true)
    local slots={}
    for i,ai in ipairs(session.ai) do
        local c=session.ai_config.personalities[i]
        check(ai.key==c.identity,"the AI stream key is the driver identity")
        local fresh={random=random.seed(seed,c.identity)}
        local u=random.next(fresh)
        local expected_launch=session.clock.time+c.reaction*(C.launch_floor+C.launch_spread*u)*(1.15-.3*c.aggression)
        check(math.abs(ai.launch_at-expected_launch)<1e-9,"launch reaction comes from the identity stream, whatever the slot")
        slots[c.identity]=session.race.drivers[i].grid_slot
    end
    check(next(slots)~=nil,"grid slots recorded")
end
-- Same race, same seed: the whole field's decisions reproduce (two sessions step identically for two simulated seconds).
local function trace(seed)
    local s=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty="headliner",seed=seed})
    s.race.phase="racing"
    for _=1,180 do runtime.step(s,nil,1/60,true) end
    local out={}
    for i,k in ipairs(s.karts) do out[i]=string.format("%.6f,%.6f,%.6f",k.x,k.z,k.speed) end
    return table.concat(out,"|")
end
check(trace(4242)==trace(4242),"a seed reproduces the field exactly")
check(trace(4242)~=trace(4243),"another seed gives another race")
print('AI RANDOM PASS: '..checks..' SplitMix64 stream, independence, identity-keying and reproducibility assertions')
