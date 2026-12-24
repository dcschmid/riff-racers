-- game/render/shadow.lua M.due: the static shadow map is redrawn every few frames, above 60 fps in a frame that carries no simulation step (docs/performance.md, "Work that comes in bursts").
local shadow=require "game.render.shadow"
-- `fps`: frames per second; the simulation runs 60 steps a second. Returns the redraws, those in a frame with a step, the longest pause between two redraws.
local function drive(fps,rate,frames)
    local state,clock,steps={},0,0
    local redraws,heavy,longest,last=0,0,0,0
    for i=1,frames do
        clock=clock+60/fps
        local stepped=math.floor(clock+1e-9)>steps
        steps=math.floor(clock+1e-9)
        if shadow.due(state,rate,stepped) then
            if i>20 then redraws=redraws+1;if stepped then heavy=heavy+1 end;longest=math.max(longest,i-last) end
            last=i
        end
    end
    return redraws,heavy,longest
end
-- 60 fps and below: every frame carries a step, nothing waits, exactly every `rate` frames as before
for _,fps in ipairs({40,60}) do for rate=1,3 do
    local n,heavy,longest=drive(fps,rate,620)
    assert(math.abs(n-600/rate)<=1 and heavy==n and longest==rate,fps.." fps, rate "..rate..": "..n.." "..heavy.." "..longest)
end end
-- well above 60 fps there is always a light frame within the wait: no redraw shares a frame with a step
for _,fps in ipairs({95,110,120,144,165,240}) do
    local n,heavy,longest=drive(fps,2,2020)
    assert(heavy==0,fps.." fps: "..heavy.." of "..n.." redraws in a frame with a step");assert(longest<=4,"pause "..longest)
    assert(n>=2000/4,"redraws "..n)
end
-- a little above 60 fps light frames are rare: the map still never waits longer than the limit
for _,fps in ipairs({62,66,72,80,90}) do local n,_,longest=drive(fps,2,2020);assert(longest<=2+shadow.WAIT,fps.." fps: pause "..longest);assert(n>=500) end
-- paused, menu, Riff Rewind: no steps at all, every `rate` frames
do local state,n={},0;for _=1,600 do if shadow.due(state,2,false) then n=n+1 end end;assert(n==300) end
-- rate 1 (redrawn every frame) is never held back
do local state,n={},0;for i=1,100 do if shadow.due(state,1,i%2==0) then n=n+1 end end;assert(n==100) end
print("SHADOW RATE PASS")
