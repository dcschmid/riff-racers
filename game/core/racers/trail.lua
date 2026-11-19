-- The last 1.75 s of a 0..1 value (the smoke of a tyre pair, the dust under a kart, the spray of a wheel), for effects that are born with the value of the moment they were EMITTED.
-- The GPU particle fields (render/wx_smoke.vp, wx_spray.vp) place a puff from its age: `now - age` is the moment the wheel threw it, so the vertex program looks that moment up here instead
-- of using the value of this moment. A rising value then grows the cloud from the wheels backwards, a falling one lets it run out behind the kart, and a contact that never was (a kart in
-- the air) leaves no puffs. Pure Lua, no engine API; sampled by tyres.lua and render/weather_spray.lua.
--   t = trail.new()      trail.push(t, dt, value)      t.samples[1..N] = the value now, .25 s ago, .5 s ago ...      t.peak = the largest of them      trail.clear(t)
--   trail.new(true) is a trail of a value that is never "nothing" (a ground height): it is filled with the first value it sees and always up to date, and t.peak stays 0.
local M={}
M.N,M.STEP=8,.25
local REC,CAP=1/40,72                -- the ring: one entry per 1/40 s, 72 of them cover the 1.75 s
function M.new(level)
    local samples,ring={}, {}
    for i=1,M.N do samples[i]=0 end
    for i=1,CAP do ring[i]=0 end
    return {samples=samples,ring=ring,head=0,acc=0,quiet=2,peak=0,level=level and true or false,primed=false}
end
-- Forgets everything (a restart, a respawn, a replay cut): nothing is left to trail behind a kart that did not throw anything where it is now.
function M.clear(t)
    for i=1,M.N do t.samples[i]=0 end
    for i=1,CAP do t.ring[i]=0 end
    t.peak,t.head,t.acc,t.quiet,t.primed=0,0,0,2,false
end
-- Value of the ring `age` seconds ago (age >= the time since the newest entry), linear between the two entries around it; older than the ring: nothing.
local function ring_at(ring,head,acc,age)
    local pos=(age-acc)/REC
    local m=math.floor(pos)
    local frac=pos-m
    local a,b=0,0
    if m<CAP then local i=head-m if i<1 then i=i+CAP end a=ring[i] end
    if m+1<CAP then local i=head-m-1 if i<1 then i=i+CAP end b=ring[i] end
    return a+(b-a)*frac
end
-- Records `value` for the next `dt` seconds and refreshes the samples. A trail that has been quiet for longer than the ring reaches back costs one comparison.
function M.push(t,dt,value)
    if t.level and not t.primed then         -- the first value of a ground height is the height of the whole past (nothing was there before)
        for i=1,CAP do t.ring[i]=value end
        for i=1,M.N do t.samples[i]=value end
        t.primed,t.acc=true,0
    end
    if value<.003 and not t.level then
        t.quiet=t.quiet+dt
        if t.quiet>2 then return end
    else t.quiet=0 end
    t.acc=t.acc+dt
    local pushed=0
    local ring=t.ring
    while t.acc>=REC do
        t.acc=t.acc-REC
        t.head=t.head%CAP+1
        ring[t.head]=value
        pushed=pushed+1
        if pushed>=CAP then t.acc=0 break end
    end
    local samples=t.samples
    local peak=t.level and 0 or value
    samples[1]=value
    for j=2,M.N do
        local v=ring_at(ring,t.head,t.acc,(j-1)*M.STEP)
        samples[j]=v
        if v>peak and not t.level then peak=v end
    end
    t.peak=peak
end
return M
