-- Cue gate for visual effects (Sprint 3, AP-06; docs/engineering/vfx-sprint-3/06-vfx-architecture.md). NOT an event bus: effects keep listening on the race's own bus (game/core/audio/events.lua)
-- exactly like effects.lua and the racers view do. What the raw events cannot give them, this module does, from the data profiles of game/content/foundation/vfx.json:
--   * de-duplication: kart contacts arrive every physics tick for as long as two karts overlap, once per kart; a barrier hit arrives several times per frame; one landing is two events (`land`
--     and `jump_landing`). A profile names the key (driver, contact, pair), the quiet gap that ends an episode and the minimum interval between two cues.
--   * intensity: the class of the event (a metric such as impact_speed against thresholds), scaled by the track's neutral-by-default factor; tiny events fall below a floor.
--   * budget: at most `max_active` live cues per kind (a cue lives `life` seconds) and a global budget in which decoration gives way before feedback and feedback before signals
--     (gameplay-relevant cues: a hazard, a boost pad, a jump, the pit release).
--   * quality and reduced effects: the quality tier's share of the profile's key thins the budget (0 = off); a reduced-effects preference calms the cue (AP-20: never a signal, never below the weakest class of feedback) or, for decoration, turns it off.
-- Visual only. It reads the event payload and writes nothing back: no event data, no kart, no race state. A refused cue costs no allocation.
local M={}
local PRIORITY={signal=3,feedback=2,decoration=1}
local function neutral_prefs() return false end
local function default_quality() local ok,q=pcall(function() return require("game.render.quality").current() end);return ok and q or {} end
local function default_prefs()
    return function(key)
        local ok,value=pcall(function() return require("game.core.preferences.runtime").get(key) end)
        return ok and value==true
    end
end
-- opts: track (track id, optional), profiles / global / tracks (data overrides, for tests), quality (function -> tier table), prefs (function(key) -> boolean)
function M.new(opts)
    opts=opts or {}
    local data=require "game.content.foundation.vfx"
    local tracks=opts.tracks or data.tracks
    return {profiles=opts.profiles or data.profiles,global=opts.global or data.global,track=tracks[opts.track or ""] or tracks.default or {intensity=1,max_active_scale=1},
        quality=opts.quality or default_quality,prefs=opts.prefs or default_prefs(),seen={},sent={},slots={},stats={},peak={}}
end
-- A restart or a cut of the focus: nothing of the old race may delay a cue of the new one.
function M.reset(state)
    state.seen,state.sent,state.slots={}, {}, {}
end
local function count(state,kind,reason)
    local row=state.stats[kind]
    if not row then row={};state.stats[kind]=row end
    row[reason]=(row[reason] or 0)+1
end
local function refuse(state,kind,reason)
    count(state,kind,reason)
    return nil,reason
end
local function active(slots,now)
    local n=0
    if slots then for i=1,#slots do if slots[i]>now then n=n+1 end end end
    return n
end
local function total_active(state,now)
    local n=0
    for _,slots in pairs(state.slots) do n=n+active(slots,now) end
    return n
end
-- The episode key of an event: a number (driver, or the two drivers of a contact folded into one) or a string that already exists (contact_id): no string is built per call.
local function key_of(profile,payload)
    local how=profile.key
    if how=="pair" then
        local a,b=payload.driver_id,payload.other_id
        if type(a)~="number" then return nil end
        if type(b)~="number" then return a end
        return a<b and a*64+b or b*64+a
    elseif how=="contact" then return payload.contact_id or payload.driver_id
    elseif how=="driver" then return payload.driver_id end
    return 0
end
local function class_of(profile,payload)
    local floor=profile.floor
    if floor then
        local any=false
        for metric,minimum in pairs(floor) do if (payload[metric] or 0)>=minimum then any=true;break end end
        if not any then return nil,"below_floor" end
    end
    if not profile.metric then return {name="fixed",intensity=1} end
    local value=payload[profile.metric]
    if type(value)~="number" then return nil,"no_data" end
    local chosen
    for _,c in ipairs(profile.classes or {}) do if value>=c.from then chosen=c end end
    if not chosen then return nil,"below_threshold" end
    return chosen
end
-- The slots of a kind that a cue of a kart that matters less may take (AP-11): of `limit` slots a kart of rank 2 (near a human kart) may fill `near` of them, a kart of rank 1 (farther away) `far` of them
-- (vfx.json global.relevance), never the last one: a human kart's own cue always finds a slot. A kind with a single slot cannot hold one back: it is first come, first served, as before.
local function share_of(rel,relevance) return relevance==2 and rel.near or rel.far end
local function reserved_cap(state,limit,relevance)
    local rel=state.global.relevance
    if not rel or limit<=1 then return limit end
    local cap=math.floor(limit*share_of(rel,relevance)+.5)
    if cap>limit-1 then cap=limit-1 end
    return cap<1 and 1 or cap
end
-- Ask for one cue. kind = profile name, payload = the event's data (read only), now = race time (any monotonic clock that the caller uses consistently), surface = the kart's surface
-- ("road" / "offroad", kart.surface: no event carries it, so the caller passes it; optional, a profile without a surface list never asks). relevance = how much the kart matters to the player (3 a human
-- kart, 2 near one, 1 farther away; see hits.lua `relevance`): a cue of lower relevance leaves room for the ones above it. Without it (nil) a cue is unrestricted, as before AP-11.
-- Returns a cue {kind,key,class,intensity,priority,driver_id} or nil plus the reason (never raises on missing data: a missing field is a refusal, not an error).
function M.accept(state,kind,payload,now,surface,relevance)
    local profile=state.profiles[kind]
    if not profile then return refuse(state,kind,"unknown_kind") end
    if not profile.priority then return refuse(state,kind,"blocked") end      -- a profile of a source that does not exist (type none) or is state, not an event
    if type(payload)~="table" or type(now)~="number" then return refuse(state,kind,"no_data") end
    -- the source's own filter (an event name can carry several kinds: significant_collision is kart or barrier)
    local want=profile.source and profile.source.kind
    if want and payload.kind~=want then return refuse(state,kind,"other_kind") end
    local key=key_of(profile,payload)
    if key==nil then return refuse(state,kind,"no_data") end
    -- episode and interval: a sighting inside the quiet gap belongs to the running episode (and extends it), a cue is never closer than `cooldown` to the last one
    local seen,sent=state.seen[kind],state.sent[kind]
    if not seen then seen,sent={}, {};state.seen[kind],state.sent[kind]=seen,sent end
    local last_seen,last_sent=seen[key],sent[key]
    seen[key]=now
    if last_seen and (profile.gap or 0)>0 and now-last_seen<profile.gap then return refuse(state,kind,"duplicate") end
    if last_sent and now-last_sent<(profile.cooldown or 0) then return refuse(state,kind,"cooldown") end
    surface=surface or payload.surface
    if profile.surfaces and surface then
        local ok=false
        for _,s in ipairs(profile.surfaces) do if s==surface then ok=true;break end end
        if not ok then return refuse(state,kind,"surface") end
    end
    local class,why=class_of(profile,payload)
    if not class then return refuse(state,kind,why) end
    local intensity=class.intensity*(state.track.intensity or 1)
    -- (Sprint 3, AP-20) A reduced-effects preference calms a cue; it never takes away what the player needs to see. The SIGNALS (priority `signal`: a hazard, a boost pad, a jump, the pit release) ignore it
    -- altogether; FEEDBACK (a collision, a scrape, a landing) is calmed but never below the weakest standard class of its profile, so an obstacle always answers; only decoration may be switched off (`off`).
    local reduced=profile.reduced
    if reduced and profile.priority~="signal" then
        for _,pref in ipairs(reduced.by or {}) do
            if state.prefs(pref) then
                if reduced.mode=="off" and profile.priority~="feedback" then return refuse(state,kind,"reduced") end
                local weakest                                 -- the weakest standard class: a profile without classes has no floor
                for _,c in ipairs(profile.classes or {}) do
                    local value=c.intensity*(state.track.intensity or 1)
                    if not weakest or value<weakest then weakest=value end
                end
                intensity=math.max(intensity*(reduced.scale or .5),math.min(intensity,weakest or 0));break
            end
        end
    end
    -- quality: the tier's share of the profile's key scales the budget; below one half of a slot nothing is left
    local share=1
    if profile.quality then
        local q=state.quality() or {}
        share=q[profile.quality]
        if share==nil then share=1 end
        if share<=0 then return refuse(state,kind,"lod_off") end
        if share>1.25 then share=1.25 end
    end
    local slots=state.slots[kind]
    if not slots then slots={};state.slots[kind]=slots end
    local limit=math.floor((profile.max_active or 1)*(state.track.max_active_scale or 1)*share+.5)
    if limit<1 then return refuse(state,kind,"lod_off") end
    local live=active(slots,now)
    if live>=limit then return refuse(state,kind,"kind_full") end
    local lesser=relevance and relevance<3
    if lesser and live>=reserved_cap(state,limit,relevance) then return refuse(state,kind,"reserved") end
    -- the global budget: decoration yields first, then feedback, signals last
    local g=state.global
    local rank=PRIORITY[profile.priority] or 1
    local ceiling=g.max_active*(rank==3 and 1 or rank==2 and (g.feedback_share or .8) or (g.decoration_share or .5))
    local rel=g.relevance
    if lesser and rel then ceiling=ceiling*share_of(rel,relevance) end
    if total_active(state,now)>=ceiling then return refuse(state,kind,"budget") end
    -- take a free slot (an expired one, else a new one)
    local life=now+(profile.life or .5)
    local taken
    for i=1,#slots do if slots[i]<=now then slots[i]=life;taken=true;break end end
    if not taken then slots[#slots+1]=life end
    sent[key]=now
    local alive=live+1
    if alive>(state.peak[kind] or 0) then state.peak[kind]=alive end        -- the most cues of this kind that were alive at once (the census reads it)
    count(state,kind,"accepted")
    return {kind=kind,key=key,class=class.name,intensity=intensity,priority=profile.priority,driver_id=payload.driver_id}
end
return M
