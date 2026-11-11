-- The pure reaction choice: driver profile + event + relationship context + seeded random stream -> one gesture (or none, or deliberate stillness).
-- Every call draws exactly three numbers from the driver's own stream, whatever the outcome, so a stream stays in step across runs and a skipped event
-- never shifts the later ones. The stream is derived from the race seed and the driver id and is NOT one of the AI streams (core/ai/random.lua).
local data=require "game.content.foundation.reactions"
local rng=require "game.core.weather.rng"
local profiles=require "game.core.reactions.profiles"
local M={}
function M.stream(seed,driver_id) return rng.new(math.floor(tonumber(seed) or 0),rng.hash("reaction",driver_id or "")) end
local function remembered(memory,name) return memory~=nil and (memory[1]==name or memory[2]==name) end
local function weight(base,name,ctx)
    local w=base[name] or 0
    if w==0 then return 0 end
    if remembered(ctx.memory,name) then w=w*.15 end                       -- the same gesture twice in a row is rare
    local grudge=ctx.grudge or 0
    if grudge>=3 then                                                       -- a real quarrel: sharper, no cheerful or startled answers
        if name=="shake" then w=w*1.8 elseif name=="surprise" or name=="disappointed" or name=="nod" then w=w*.6 end
    end
    return w
end
local function clip_of(reaction,side,standing)
    local set=standing and data.clips.standing or data.clips.seated
    if reaction=="gaze" then return side<0 and set.gaze_right or set.gaze_left end
    return set[reaction]
end
-- ctx: partner (driver id), side (1 = partner on the driver's left, -1 right, 0 unknown), level (1..3), standing (podium), memory ({last,previous} reactions),
--      grudge (rivalry level 1..5, read only), chance_scale (distance), event_priority_bonus.
-- Returns nil + reason, or {event, reaction, clip (nil for "focus": a deliberate non-gesture), rate, delay, priority, relation}.
function M.choose(stream,id,event,ctx)
    ctx=ctx or {}
    local cfg,profile=data.events[event],data.profiles[id]
    local roll,pick,spread=rng.next(stream),rng.next(stream),rng.next(stream)
    if not cfg or not profile then return nil,"unknown" end
    if (ctx.level or 3)<cfg.level then return nil,"level" end
    local base,bonus,pbonus,rel=profiles.weights(id,event,ctx.partner)
    local chance=math.min(1,cfg.chance*profile.frequency*(ctx.chance_scale or 1)+bonus)
    if roll>chance then return nil,"chance" end
    local total=0
    for _,name in ipairs(data.reactions) do total=total+weight(base,name,ctx) end
    if total<=0 then return nil,"empty" end
    local target,reaction=pick*total,"focus"
    for _,name in ipairs(data.reactions) do
        local w=weight(base,name,ctx)
        if w>0 then
            reaction=name
            if target<w then break end
            target=target-w
        end
    end
    local side=ctx.side or 0
    if side==0 then side=spread<.5 and 1 or -1 end
    local lat,rate=profile.latency,profile.rate
    local out={event=event,reaction=reaction,clip=reaction~="focus" and clip_of(reaction,side,ctx.standing) or nil,
        rate=rate[1]+(rate[2]-rate[1])*spread,delay=lat[1]+(lat[2]-lat[1])*pick,priority=cfg.priority+pbonus+(ctx.priority_bonus or 0),
        relation=rel and rel.type or nil,partner=ctx.partner}
    if (ctx.grudge or 0)>=3 then out.rate=out.rate*1.12 end
    return out
end
return M
