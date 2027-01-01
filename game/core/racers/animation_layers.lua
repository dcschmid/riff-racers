-- Plays the clips of one skinned driver: the base clip (whole body, always running) and gestures on animation layers over it (Defold 1.14.2).
-- It carries out, it does not decide: which clip fits the driving stays in `driver_motion.lua`, and nothing here knows or changes the race.
-- Interface, rules and measurements: docs/engineering/defold-1.14.2/animation-layers.md. Used by `view.lua` for the reactions of a driver who steers or boosts.
--   * The engine fades a layer in but not out. Leaving here means: the layer crosses over to the clip of the base, then it is taken off (`leave`, `drop`).
--   * A cross-fade on a layer is never cut short: the engine would drop what is left of the outgoing clip in one picture.
--   * Two layers that share bones never show two gestures: the higher priority wins, at the same priority the one that came first.
local driver_motion=require "game.core.racers.driver_motion"
local M={}
local IDLE=driver_motion.CLIP.idle
M.FADE=.2                                         -- seconds a gesture fades in and out when the request does not say otherwise
-- Evaluated by `order` from low to high, each with everything below its bones (assets/driver-rig.json). `over`: the base clips a gesture may play over;
-- the others move the head themselves. `allowed=false`: the hands would leave the steering wheel with the clips the drivers have today.
M.LAYERS={
    {name="body",order=1,weight=.5,bones={"spine"},overlaps={arms=true,head=true},allowed=false},
    {name="arms",order=2,weight=1,bones={"clavicle.L","clavicle.R"},overlaps={body=true},allowed=false},
    {name="head",order=3,weight=1,bones={"neck"},overlaps={body=true},over={drive_idle=true,steer_left=true,steer_right=true,boost=true}},
}
-- The handles belong to the engine and are shared by all models: one per definition, made at the first use, never one per driver.
local handles,told={},{}
local function handle(def)
    local h=handles[def]
    if not h then
        h={key={key=hash(def.name)},cancel={layer=model.animation_layer(def.name,{order=def.order,weight=def.weight,bones=def.bones})}}
        handles[def]=h
    end
    return h
end
-- Gives the handles back; the next gesture makes new ones. Only when no model shows a layer any more (`close` or `cancel` first). The game never needs it: the engine frees them at its end.
function M.shutdown()
    for def,h in pairs(handles) do model.destroy_animation_layer(h.cancel.layer);handles[def]=nil end
end
local function tell(text)                         -- every fault once, not once a picture
    if not told[text] then told[text]=true;print("WARNING: driver animation: "..text) end
end

-- The clips of a driver (an entry of racers.json) under their general names. `motion_clips` may point a gesture at a clip only this driver has.
function M.clips(driver)
    local out={}
    for _,name in pairs(driver_motion.CLIP) do
        if driver.clip_seconds[name] then out[name]={id=name,seconds=driver.clip_seconds[name]} end
    end
    for name,id in pairs(driver.motion_clips or {}) do out[name]={id=id,seconds=driver.clip_seconds[id] or driver_motion.DURATION[id] or 1} end
    return out
end

-- url: the model component; clips: see M.clips; name: for the log. Every model has its own state, nothing is shared but the handles.
function M.new(url,clips,name,layers)
    local s={url=url,clips=clips,name=name or "driver",slot={},clip=nil,rate=1,cursor=nil,serial=0,settle=0,paused=false,gone=false,waiting=nil}
    for i,def in ipairs(layers or M.LAYERS) do
        local slot={def=def,mix=0,rate=1}         -- request: the gesture it plays | follows: it is leaving and shows this start of the base | neither: not on the model
        for _,bone in ipairs(def.allowed~=false and def.bones or {}) do
            if not pcall(model.get_go,url,bone) then slot.broken=true;tell(s.name.." has no bone "..bone..", layer "..def.name.." stays off") end
        end
        s[i],s.slot[def.name]=slot,slot
    end
    return s
end
local function clip_of(s,name)
    local c=s.clips[name]
    if c and not c.missing then return c end
    tell(s.name.." has no clip "..tostring(name))
end
-- The engine only writes a log line when a model lacks a clip, so the first start of each clip is checked.
local function started(s,c,key)
    if not c.seen then
        local ok,id
        if key then ok,id=pcall(go.get,s.url,"animation",key) else ok,id=pcall(go.get,s.url,"animation") end
        c.seen=ok and id==hash(c.id);c.missing=not c.seen
        if c.missing then tell(s.name.." has no clip "..c.id) end
    end
    return c.seen
end
local function over(slot,clip) return clip~=nil and (not slot.def.over or slot.def.over[clip]==true) end

local function play(s,slot,c,mode,rate,blend,offset,done)
    local h=handle(slot.def)
    model.play_anim(s.url,c.id,mode,{layer=h.cancel.layer,blend_duration=blend,playback_rate=s.paused and 0 or rate,offset=offset},done)
    return started(s,c,h.key)
end
local function drop(s,slot)
    if slot.request or slot.follows then model.cancel(s.url,handle(slot.def).cancel) end
    slot.request,slot.follows,slot.out,slot.mix=nil,nil,nil,0
end
local function leave(s,slot,blend)
    slot.request,slot.out,slot.follows,slot.mix,slot.rate=nil,nil,s.serial,blend,s.rate
    play(s,slot,s.clips[s.clip],go.PLAYBACK_LOOP_FORWARD,s.rate,blend,s.cursor or go.get(s.url,"cursor"))
end
local function start(s,r)
    local slot=r.slot
    -- On a layer a clip may end: the engine holds its last pose and says so (`done`) only when it was not replaced in between.
    local ok=play(s,slot,r.clip,r.hold and go.PLAYBACK_LOOP_FORWARD or go.PLAYBACK_ONCE_FORWARD,r.rate,r.blend,r.offset,not r.hold and function() r.done=true end or nil)
    if ok then slot.request,slot.follows,slot.out,slot.mix,slot.rate=r,nil,nil,r.blend,r.rate end
end
-- Whether a gesture can start on its layer now: no cross-fade runs there and no layer with the same bones is on the model.
local function free(s,slot)
    if slot.mix>0 then return false end
    for i=1,#s do
        local o=s[i]
        if slot.def.overlaps[o.def.name] and (o.request or o.follows) then return false end
    end
    return true
end

-- Starts a clip on the whole body, always as a loop: after a clip played once the picture shows the standing rest pose. A clip the driver lacks becomes the idle loop
-- (second value false). `cursor` (0..1) guides a clip that does not run by itself. Gestures that do not fit over the new clip leave with the same blend.
function M.base(s,name,rate,blend,cursor)
    if s.gone then return nil,false end
    local c=clip_of(s,name)
    rate,blend=rate or cursor and 0 or 1,blend or driver_motion.BLEND[name] or M.FADE
    if c then
        model.play_anim(s.url,c.id,go.PLAYBACK_LOOP_FORWARD,{blend_duration=blend,playback_rate=s.paused and 0 or rate})
        c=started(s,c) and c
    end
    if not c then return name~=IDLE and M.base(s,IDLE) or nil,false end
    s.clip,s.rate,s.cursor,s.settle,s.serial=name,rate,nil,blend,s.serial+1
    if cursor then M.cursor(s,cursor) end
    for i=1,#s do
        local slot=s[i]
        if slot.request and not over(slot,name) then
            if slot.mix<=0 then leave(s,slot,blend) else slot.out=blend end
        end
    end
    return name,true
end
-- Moves a guided base clip; a layer that is leaving shows the same clip and follows.
function M.cursor(s,cursor)
    if s.gone or s.cursor==cursor then return end
    s.cursor=cursor
    go.set(s.url,"cursor",cursor)
    for i=1,#s do if s[i].follows==s.serial then go.set(s.url,"cursor",cursor,handle(s[i].def).key) end end
end

-- Asks for a gesture on a layer. req: clip, priority (1), rate (1), blend (FADE), offset (0..1, where the clip begins), hold (repeat until `release`),
-- cursor (0..1: the gesture does not run by itself, `seek` moves it until `release`; the rewind shows recorded gestures this way).
-- Returns true and its seconds, or false and why: gone | layer | paused | base | clip | busy. An accepted gesture waits until a cross-fade or an overlapping layer
-- is out of the way. One can wait; it is forgotten for a more important one and when the base no longer allows it.
function M.request(s,layer,req)
    local slot=s.slot[layer]
    if s.gone then return false,"gone" end
    if not slot or slot.broken or slot.def.allowed==false then return false,"layer" end
    if s.paused then return false,"paused" end
    if not over(slot,s.clip) then return false,"base" end
    local c=clip_of(s,req.clip)
    if not c then return false,"clip" end
    local priority=req.priority or 1
    if s.waiting and s.waiting.priority>=priority then return false,"busy" end
    for i=1,#s do
        local o=s[i]
        if o.request and not o.out and (o==slot or slot.def.overlaps[o.def.name]) and o.request.priority>=priority then return false,"busy" end
    end
    local r={slot=slot,name=req.clip,clip=c,priority=priority,rate=req.cursor and 0 or math.max(.5,math.min(1.6,req.rate or 1)),blend=req.blend or M.FADE,offset=req.cursor or req.offset or 0,
        hold=req.hold or req.cursor~=nil,guided=req.cursor~=nil}
    for i=1,#s do if s[i].request and slot.def.overlaps[s[i].def.name] then s[i].out=s[i].out or r.blend end end
    s.waiting=nil
    if not free(s,slot) then s.waiting=r
    else
        start(s,r)
        if slot.request~=r then return false,"clip" end
    end
    return true,r.guided and c.seconds or c.seconds*(1-r.offset)/r.rate
end
-- Moves a gesture that was asked for with a `cursor`, also while it still waits.
function M.seek(s,layer,cursor)
    local slot=s.slot[layer]
    if s.gone or not slot then return end
    local w,r=s.waiting,slot.request
    if w and w.slot==slot and w.guided then w.offset=cursor
    elseif r and r.guided and r.offset~=cursor then r.offset=cursor;go.set(s.url,"cursor",cursor,handle(slot.def).key) end
end
-- Lets the gesture of a layer fade out now (also one that only waits).
function M.release(s,layer,blend)
    local slot=s.slot[layer]
    if s.gone or not slot then return end
    if s.waiting and s.waiting.slot==slot then s.waiting=nil end
    if slot.request then slot.out=blend or slot.request.blend end
end
-- Takes one layer off at once, without a fade. Only ever one: `model.cancel` without a layer would stop the base as well.
function M.cancel(s,layer)
    local slot=s.slot[layer]
    if s.gone or not slot then return end
    if s.waiting and s.waiting.slot==slot then s.waiting=nil end
    drop(s,slot)
end

-- Once a picture. Whether `base` and `request` come before or after it does not matter: the times are counted at the end, like the engine does after the scripts.
function M.step(s,dt)
    if s.gone or s.paused then return end
    for i=1,#s do
        local slot=s[i]
        if slot.mix<=0 and not (s.waiting and s.waiting.slot==slot) then       -- (the one that waits for this layer crosses over from what it shows)
            local r=slot.request
            if r then
                if slot.out or r.done then leave(s,slot,slot.out or r.blend) end
            elseif slot.follows then
                if slot.follows~=s.serial then leave(s,slot,math.max(s.settle,.1))      -- the base changed meanwhile: cross over once more
                elseif s.settle<=0 then drop(s,slot) end
            end
        end
    end
    local w=s.waiting
    if w then
        if not over(w.slot,s.clip) then s.waiting=nil
        elseif free(s,w.slot) then s.waiting=nil;start(s,w) end
    end
    s.settle=math.max(0,s.settle-dt)
    for i=1,#s do s[i].mix=math.max(0,s[i].mix-dt) end
end
-- Holds and resumes base and layers where they are. A running cross-fade goes on (the engine only stops the clips), nothing starts and nothing ends.
function M.pause(s,on)
    if s.gone or s.paused==on then return end
    s.paused=on
    go.set(s.url,"playback_rate",on and 0 or s.rate)
    for i=1,#s do
        local slot=s[i]
        if slot.request or slot.follows then go.set(s.url,"playback_rate",on and 0 or slot.rate,handle(slot.def).key) end
    end
end
-- Race restart: no gesture and not paused; the next `base` says what the body does. `reset` starts the idle loop as well.
function M.clear(s)
    if s.gone then return end
    s.waiting,s.paused=nil,false
    for i=1,#s do drop(s,s[i]) end
end
function M.reset(s)
    M.clear(s)
    M.base(s,IDLE)
end
-- Before or after the game object is deleted; every later call does nothing.
function M.close(s)
    if s.gone then return end
    s.waiting=nil
    if go.exists(s.url) then for i=1,#s do drop(s,s[i]) end end
    s.gone=true
end
-- What a layer shows: the gesture (the clip of this driver) and "in", "on" or "out"; nil when it is not on the model.
function M.state(s,layer)
    local slot=s.slot[layer]
    if slot and slot.request then return slot.request.clip.id,slot.out and "out" or slot.mix>0 and "in" or "on" end
    if slot and slot.follows then return nil,"out" end
end
-- For the recorder of the rewind: the gesture under its general name and where its clip stands (0..1); nil as soon as it leaves.
function M.shown(s,layer)
    local slot=s.slot[layer]
    local r=slot and not s.gone and not slot.out and slot.request
    if r then return r.name,go.get(s.url,"cursor",handle(slot.def).key) end
end
return M
