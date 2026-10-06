-- Difficulty changes driving decisions. Physical kart tuning is shared with the player.
local personalities=require "game.content.foundation.personalities"
local util=require "game.core.math"
local config=require "game.content.foundation.ai"
local M={parameters=config}
-- Route-choice chance per route id. A route names the personality trait that drives it (`ai_trait`);
-- the two original Iron Chorus routes keep their implicit traits so existing track data is unchanged.
local LEGACY_TRAITS={solo_bridge="shortcut_usage",maintenance_corridor="drift_skill"}
local function route_chances(track,p,skill)
    if not track then return {solo_bridge=p.shortcut_usage*skill,maintenance_corridor=p.drift_skill*skill} end
    local routes={}
    for _,r in ipairs(track.shortcuts or {}) do
        local trait=r.ai_trait or LEGACY_TRAITS[r.id]
        if trait then routes[r.id]=p[trait]*skill end
    end
    return routes
end
function M.config(base,difficulty,entries,seed,track)
    local c={};for k,v in pairs(base) do c[k]=v end
    c.personalities={};c.quality=true;c.seed=seed or 1;c.rubber_band=difficulty.rubber_band
    for i,e in ipairs(entries) do
        local p=personalities[e.driver] or personalities.kira_volt
        local skill=difficulty.ai_skill
        c.personalities[i]={speed=config.nominal_target_speed,drift=skill*p.drift_skill>.35,
            precision=.45+.55*skill,consistency=(p.consistency+difficulty.ai_consistency)/2,
            aggression=util.clamp(p.aggression*difficulty.ai_aggression_modifier,0,1),
            mistake_rate=p.mistake_rate*difficulty.mistake_modifier,
            drift_skill=p.drift_skill*skill,boost_skill=skill,
            routes=route_chances(track,p,skill)}
    end
    return c
end
function M.adjust(c,ai,time)
    if not c.quality then return c,0 end
    local p=c.personalities[ai.id]
    local r={};for k,v in pairs(c) do r[k]=v end
    r.look_ahead=config.look_ahead_base+config.look_ahead_skill*p.precision
    r.speed_look=config.speed_look_base+config.speed_look_skill*p.precision
    r.steering=config.steering_base+config.steering_skill*p.precision
    r.corner_caution=config.corner_caution_base+config.corner_caution_skill*p.precision
    r.brake_margin=config.brake_margin_base+config.brake_margin_error*(1-p.precision)
    r.avoidance=config.avoidance_base+config.avoidance_aggression*p.aggression
    local bucket=math.floor((time or 0)/2)
    local random=((ai.id*7919+bucket*104729+(c.seed or 1)*31337)%1000)/1000
    local wobble=math.sin((time or 0)*.7+ai.id)*(1-p.consistency)*1.5
    if random<p.mistake_rate then wobble=wobble+math.sin((time or 0)*3+ai.id)*1.8 end
    return r,wobble
end
return M
