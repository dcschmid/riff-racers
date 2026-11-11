local C=require "game.core.rewind.config"
local snapshot=require "game.core.rewind.snapshot"
local M={}
function M.new(config)
    local c=config or C
    local capacity=math.min(math.ceil(c.pre*c.hz)+2,math.floor(c.budget/c.frame_bytes))
    return {config=c,ring={},head=0,count=0,capacity=math.max(2,capacity),clips={},next=0,bytes=0,peak=0,
        closed=capacity<2 or c.max_clips<1}
end
local function cost(r)
    local frames=r.count
    for _,c in ipairs(r.clips) do frames=frames+#c.frames end
    r.bytes=frames*r.config.frame_bytes;r.peak=math.max(r.peak,r.bytes)
end
local function weakest(r)
    local index=1
    for i,c in ipairs(r.clips) do if c.score<r.clips[index].score then index=i end end
    return index
end
function M.event(r,e)
    if r.closed or e.score<r.config.minimum or r.count<2 then return false end
    for _,c in ipairs(r.clips) do
        if e.time-r.config.pre<=c.stop and e.time+r.config.post>=c.start then
            if e.score>c.score then
                c.provisional=nil;c.strategy=nil
                c.kind,c.score,c.driver,c.other,c.time,c.lap=e.kind,e.score,e.driver,e.other,e.time,e.lap
                c.start=e.time-r.config.pre;c.stop=e.time+r.config.post
                local frames={}
                local oldest=r.ring[(r.head-r.count)%r.capacity+1]
                for _,f in ipairs(c.frames) do if f.t>=c.start and f.t<oldest.t then frames[#frames+1]=f end end
                for n=1,r.count do
                    local f=r.ring[(r.head-r.count+n-1)%r.capacity+1]
                    if f.t>=c.start then frames[#frames+1]=f end
                end
                c.frames=frames;cost(r)
            end
            return true
        end
    end
    local same,weak=0,nil
    for i,c in ipairs(r.clips) do
        if c.kind==e.kind then same=same+1;if not weak or c.score<r.clips[weak].score then weak=i end end
    end
    if same>=(r.config.max_per_kind or 2) then
        if r.clips[weak].score>=e.score then return false end
        table.remove(r.clips,weak)
    end
    if #r.clips>=r.config.max_clips then
        local i=weakest(r);if r.clips[i].score>=e.score then return false end
        table.remove(r.clips,i)
    end
    local c={kind=e.kind,score=e.score,driver=e.driver,other=e.other,time=e.time,lap=e.lap,
        start=e.time-r.config.pre,stop=e.time+r.config.post,frames={}}
    for n=1,r.count do
        local f=r.ring[(r.head-r.count+n-1)%r.capacity+1]
        if f.t>=c.start then c.frames[#c.frames+1]=f end
    end
    if #c.frames<2 then return false end
    r.clips[#r.clips+1]=c;cost(r);return true
end
function M.step(r,s)
    if r.closed or s.race.elapsed<r.next then return end
    r.next=s.race.elapsed+1/r.config.hz-1e-6
    local f=snapshot.capture(s)
    r.head=r.head%r.capacity+1;r.ring[r.head]=f;r.count=math.min(r.capacity,r.count+1)
    for _,c in ipairs(r.clips) do if f.t<=c.stop and f.t>c.frames[#c.frames].t then c.frames[#c.frames+1]=f end end
    cost(r)
    while r.bytes>r.config.budget and #r.clips>0 do table.remove(r.clips,weakest(r));cost(r) end
end
function M.finish(r,session)
    if r.closed then return r.clips end
    r.closed=true;r.ring={};r.count=0
    if session then
        for _,c in ipairs(r.clips) do
            if c.kind=="winning_pass" and session.race.drivers[c.driver].position~=1 then
                c.kind="pass";c.score=r.config.scores.pass
            end
        end
    end
    local valid={};local kinds={}
    table.sort(r.clips,function(a,b) return a.score>b.score end)
    local seconds=0
    for _,c in ipairs(r.clips) do
        local f=c.frames
        local duration=#f>1 and f[#f].t-f[1].t or 0
        if not c.provisional and c.score>=r.config.minimum and duration>=1 and (kinds[c.kind] or 0)<(r.config.max_per_kind or 2) and seconds+duration<=r.config.max_seconds then
            valid[#valid+1]=c;kinds[c.kind]=(kinds[c.kind] or 0)+1;seconds=seconds+duration
        end
    end
    -- Build toward the strongest scene; a verified finish always closes the edit.
    table.sort(valid,function(a,b)
        local af=a.kind=="photo" or a.kind=="finish";local bf=b.kind=="photo" or b.kind=="finish"
        if af~=bf then return bf end
        return a.score<b.score
    end)
    -- descriptive only: what the driver's head and face did in the window (game/core/reactions), when the feature is on
    if session and session.reactions then
        local controller=require "game.core.reactions.controller"
        for _,c in ipairs(valid) do c.reaction=controller.metadata(session,c.driver,c.time-r.config.pre,c.time+r.config.post) end
    end
    r.clips=valid;cost(r);return valid
end
function M.discard(r) r.ring={};r.clips={};r.count=0;r.bytes=0;r.closed=true end
return M
