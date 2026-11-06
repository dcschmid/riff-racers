-- Track weather profiles: which weather a track may show and how likely each scenario is.
-- Profiles are data (foundation/weather.json "profiles", keyed by track id). A track without an entry gets the
-- default profile (a dry, clear race). Nothing here knows about a particular track.
local data=require "game.content.foundation.weather"
local M={data=data}
local cache={}
-- Does a scenario have everything it needs inside the allowed rungs of this profile? A snow scenario on a rain track
-- (or the reverse) is never feasible, so it can never be chosen.
local function feasible(def,rung_of,rungs)
    local function any(weights)
        for id,w in pairs(weights or {}) do if w>0 and rung_of[id] then return true end end
        return false
    end
    if def.pattern=="wander" then
        local dry=0
        for _,rung in ipairs(rungs) do if rung.state.kind=="dry" then dry=dry+1 end end
        return dry>=2
    end
    if not any(def.start) then return false end
    if def.pattern=="hold" then return true end
    if def.family~="dry" then
        local matches=false
        for _,rung in ipairs(rungs) do if rung.state.kind==def.family then matches=true end end
        if not matches then return false end
    end
    if def.peak and next(def.peak) then
        if not any(def.peak) then return false end
        local peak=false      -- some allowed peak rung must lie above some allowed start rung
        for start in pairs(def.start) do
            for top in pairs(def.peak) do
                if rung_of[start] and rung_of[top] and rung_of[top]>rung_of[start] then peak=true end
            end
        end
        return peak
    end
    for start in pairs(def.start) do          -- a clearing scenario starts inside the weather it describes
        if rung_of[start] and rungs[rung_of[start]].state.kind==def.family then return true end
    end
    return false
end
-- raw: {ladder, allowed_weather, scenarios, look}; returns the resolved profile.
function M.resolve(raw,id)
    raw=raw or data.default_profile
    local ladder=data.ladders[raw.ladder or "rain"]
    assert(ladder,"unknown weather ladder "..tostring(raw.ladder))
    local allowed={}
    for _,state in ipairs(raw.allowed_weather or {}) do allowed[state]=true end
    local rungs,rung_of={},{}
    for _,state in ipairs(ladder) do
        if allowed[state] then
            rungs[#rungs+1]={id=state,state=data.states[state],index=#rungs+1}
            rung_of[state]=#rungs
        end
    end
    if #rungs==0 then                       -- a profile that allows nothing runs dry and clear
        local first=ladder[1]
        rungs[1]={id=first,state=data.states[first],index=1};rung_of[first]=1
    end
    local list,total={},0
    for scenario,weight in pairs(raw.scenarios or {}) do
        local def=data.scenarios[scenario]
        if def and weight>0 and feasible(def,rung_of,rungs) then list[#list+1]={id=scenario,weight=weight};total=total+weight end
    end
    table.sort(list,function(a,b) return a.id<b.id end)
    if #list==0 then list={{id="stable_clear",weight=1}};total=1 end       -- the generator then holds the first allowed rung
    local weights={}
    for _,entry in ipairs(list) do weights[entry.id]=entry.weight/total end
    return {id=id or "custom",ladder=raw.ladder or "rain",rungs=rungs,rung_of=rung_of,allowed=allowed,
        scenarios=list,weights=weights,atmosphere=raw.atmosphere,look=raw.look,declared=raw~=data.default_profile}
end
-- Can this scenario run inside the profile's allowed rungs? (tests and forced scenarios ask; the profile list is already filtered)
function M.can_run(profile,id)
    local def=data.scenarios[id]
    return def~=nil and feasible(def,profile.rung_of,profile.rungs)
end
function M.for_track(track_id)
    local profile=cache[track_id]
    if not profile then
        profile=M.resolve(data.profiles[track_id],track_id)
        cache[track_id]=profile
    end
    return profile
end
-- The states a developer may force on this track (the override menu offers nothing else).
function M.allowed_states(profile)
    local out={}
    for _,rung in ipairs(profile.rungs) do out[#out+1]=rung.id end
    return out
end
function M.allows(profile,state) return profile.rung_of[state]~=nil end
-- What falls on this track when it rains or snows at all: "rain", "snow" or nil (a dry-only profile). Decides which precipitation emitters a race builds.
function M.precipitation(profile)
    for _,rung in ipairs(profile.rungs) do
        if rung.state.kind~="dry" then return rung.state.kind end
    end
end
return M
