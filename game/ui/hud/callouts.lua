-- Short in-race callouts: two lanes (main + info), one visible per lane, a small waiting queue.
-- Pure and clock-driven: step(q,dt) advances q.clock, view(q) derives alpha/scale/offset from it, so a
-- rebuilt or reset HUD leaves nothing running. Higher priority preempts, stale news is dropped.
local motion=require "game.ui.common.motion"
local M={}
M.IN,M.OUT=.18,.25
M.QUEUE=3
M.STALE,M.STALE_HIGH=1.2,2.5
local function new_lane() return {cur=nil,queue={},slot={}} end
function M.new()
    return {clock=0,locked=false,cool={},lanes={main=new_lane(),info=new_lane()},out={}}
end
local function stale(c)
    if c.sticky then return math.huge end   -- a sticky stays queued until it is cleared
    return c.priority>=70 and M.STALE_HIGH or M.STALE
end
local function leave_at(q,c)
    if c.sticky then return nil end
    return q.clock+(c.ttl or 1.5)
end
local function begin(q,lane,c)
    c.t0=q.clock;c.t_leave=leave_at(q,c)
    lane.cur=c
end
local function enqueue(q,lane,c)
    c.queued=q.clock
    lane.queue[#lane.queue+1]=c
    if #lane.queue>M.QUEUE then
        local worst=1
        for i,e in ipairs(lane.queue) do if e.priority<lane.queue[worst].priority then worst=i end end
        table.remove(lane.queue,worst)
    end
end
-- c = {kind,lane="main"|"info",priority,ttl,sticky,cooldown,min_show,pulse,tag,title,sub,color,progress,key}
function M.push(q,c)
    if q.locked and c.kind~="finish" then return false end
    if c.cooldown and (q.cool[c.kind] or -1)>q.clock then return false end
    local lane=q.lanes[c.lane or "main"]
    c.lane=c.lane or "main"
    local cur=lane.cur
    if cur and cur.kind==c.kind then
        for k,v in pairs(c) do cur[k]=v end
        cur.t_leave=leave_at(q,cur)
        if c.cooldown then q.cool[c.kind]=q.clock+c.cooldown end
        return true
    end
    if c.cooldown then q.cool[c.kind]=q.clock+c.cooldown end
    if not cur or cur.cleared or (cur.t_leave and q.clock>=cur.t_leave) then begin(q,lane,c)
    elseif c.priority>cur.priority then
        if cur.sticky then enqueue(q,lane,cur) end   -- a displaced sticky returns when the interrupter is gone
        begin(q,lane,c)
    else enqueue(q,lane,c) end
    return true
end
-- Update fields of a showing or queued callout of this kind (e.g. a progress bar); false when none exists.
function M.refresh(q,kind,fields)
    for _,lane in pairs(q.lanes) do
        local cur=lane.cur
        if cur and cur.kind==kind and not (cur.t_leave and q.clock>=cur.t_leave) then
            for k,v in pairs(fields) do cur[k]=v end
            return true
        end
        for _,e in ipairs(lane.queue) do if e.kind==kind then for k,v in pairs(fields) do e[k]=v end;return true end end
    end
    return false
end
function M.active(q,kind)
    for _,lane in pairs(q.lanes) do
        local cur=lane.cur
        if cur and cur.kind==kind and not cur.t_leave then return true end
        for _,e in ipairs(lane.queue) do if e.kind==kind then return true end end
    end
    return false
end
-- End a callout: a showing one starts its exit (after min_show), a queued one is simply removed.
function M.clear(q,kind)
    for _,lane in pairs(q.lanes) do
        local cur=lane.cur
        if cur and cur.kind==kind and not cur.t_leave then
            cur.t_leave=math.max(q.clock,cur.t0+(cur.min_show or 0))
            cur.cleared=true   -- finished business: any new callout may take the lane at once
        end
        for i=#lane.queue,1,-1 do if lane.queue[i].kind==kind then table.remove(lane.queue,i) end end
    end
end
-- Finish owns the screen: drop everything and refuse anything but the finish callout afterwards.
function M.lock(q)
    q.locked=true
    for _,lane in pairs(q.lanes) do lane.cur=nil;lane.queue={} end
end
local function pop(q,lane)
    for i=#lane.queue,1,-1 do
        if q.clock-lane.queue[i].queued>stale(lane.queue[i]) then table.remove(lane.queue,i) end
    end
    local best
    for i,e in ipairs(lane.queue) do
        if not best or e.priority>lane.queue[best].priority then best=i end
    end
    if best then begin(q,lane,table.remove(lane.queue,best)) end
end
function M.step(q,dt)
    q.clock=q.clock+(dt or 0)
    for _,lane in pairs(q.lanes) do
        local cur=lane.cur
        local leaving=cur and cur.t_leave and q.clock>=cur.t_leave
        if leaving and q.clock>=cur.t_leave+M.OUT then lane.cur=nil end
        -- A waiting callout takes over as soon as the current one's hold ends; otherwise the fade-out finishes.
        if leaving or not lane.cur then pop(q,lane) end
    end
end
local function fill(q,lane)
    local c=lane.cur
    if not c then return nil end
    local age=q.clock-c.t0
    local k_in=motion.seg(age,0,M.IN,motion.outback)
    local alpha=motion.seg(age,0,M.IN)
    local out=c.t_leave and motion.seg(q.clock,c.t_leave,c.t_leave+M.OUT) or 0
    if c.pulse and not require("game.ui.common.calm").flashes() then alpha=alpha*(1-.35*(1-motion.pulse(q.clock,c.pulse))) end
    local s=lane.slot
    s.kind,s.tag,s.title,s.sub,s.color,s.progress=c.kind,c.tag,c.title,c.sub,c.color,c.progress
    s.alpha=alpha*(1-out)
    s.scale=.7+.3*k_in
    s.dy=8*out
    s.age=age
    s.wipe=motion.seg(age,0,.3,motion.outcubic)   -- flank bars wipe outward
    return s
end
-- {main=slot|nil, info=slot|nil}; tables are reused between calls.
function M.view(q)
    q.out.main=fill(q,q.lanes.main)
    q.out.info=fill(q,q.lanes.info)
    return q.out
end
return M
