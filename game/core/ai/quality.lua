-- Session-resolved decision capabilities. No physical performance modifiers.
local personalities=require "game.content.foundation.personalities"
local util=require "game.core.math"
local config=require "game.content.foundation.ai"
local definitions=require "game.core.racers.definitions"
local weather_response=require "game.core.weather.response"
local M={parameters=config}
-- Route-choice chance per route id. A route names the personality trait that drives it (`ai_trait`);
-- the two Iron Chorus routes keep their implicit traits for callers that pass no track.
local LEGACY_TRAITS={backstage_cut="shortcut_usage",amp_cut="drift_skill"}
local function capability(skill,trait,weight) return util.clamp(skill*(1-weight+weight*(trait or .85)),0,1) end
-- What the line accuracy decides: how far ahead the driver looks, how hard it steers, how cautious it is into a bend and how much braking margin it keeps.
function M.derive(r)
    r.look_ahead=config.look_ahead_base+config.look_ahead_skill*r.precision
    r.speed_look=config.speed_look_base+config.speed_look_skill*r.precision
    r.steering=config.steering_base+config.steering_skill*r.precision
    r.corner_caution=config.corner_caution_base+config.corner_caution_skill*r.precision
    r.brake_margin=config.brake_margin_base+config.brake_margin_error*(1-r.precision)
end
function M.config(base,difficulty,entries,seed,track)
    local c={};for k,v in pairs(base) do c[k]=v end
    c.personalities={};c.quality=true;c.seed=seed or 1
    for i,e in ipairs(entries) do
        local p=personalities[e.driver] or personalities[definitions.order[1]]      -- one calibrated profile per driver id
        local d=difficulty.ai;local skill=difficulty.ai_skill
        local r={driver=e.driver,archetype=p.archetype,speed=config.nominal_target_speed,
            identity=e.driver,
            precision=d.line_accuracy*(.9+.1*p.cornering_skill),consistency=p.consistency*.65+difficulty.ai_consistency*.35,
            aggression=util.clamp(p.aggression*difficulty.ai_aggression_modifier,0,1),
            mistake_rate=d.mistakes_per_minute*(.45+5*p.mistake_rate)*(1.25-.45*p.mistake_resistance)*(1.3-.3*p.consistency),
            severe=util.clamp((config.severe_base+config.severe_risk*p.risk_tolerance)*(d.mistake_severity or 1),0,.5),
            raw_skill=capability(skill,p.raw_skill,.24),cornering=capability(d.corner_execution,p.cornering_skill,.18),
            braking=capability(d.braking_execution,p.braking_skill,.18),throttle=d.throttle_execution,
            overtaking=capability(d.overtaking,p.overtaking_skill,.45),defending=capability(d.defending,p.defensive_skill,.45),
            risk=capability(d.risk_tolerance,p.risk_tolerance,.65),shortcut_skill=d.shortcut_competence,
            jump_skill=capability(d.jump_competence,p.jump_confidence,.4),recovery=capability(d.recovery_skill,p.recovery_skill,.35),
            reaction=d.reaction_delay*(1.1-.2*p.reaction_time),decision_interval=1/d.decision_hz,
            following_distance=d.following_distance,boost_skill=d.boost_timing,
            drift_skill=p.drift_skill*skill,drift_exec=capability(d.drift_execution,p.drift_skill,.5),routes={},
            pace=util.clamp(difficulty.rubber_band or 0,0,1),lift_scale=util.clamp(difficulty.pace_lift or 1,0,1)}       -- how strongly the running order moves this driver's pace (ai/pace.lua); 0 is the plain driver
        r.drift=r.drift_exec>.05;r.drift_delay=(1-r.drift_exec)*config.drift_delay_max
        -- Racing temperament beyond the skill numbers. Each is a decision parameter (never a physical one); a missing trait is neutral.
        local steady=.5+.5*difficulty.ai_consistency
        r.composure=util.clamp((p.composure or .5)*steady,0,1)       -- how little pressure and contact disturb the driver
        r.patience=p.patience or .3                                  -- waits for a clear chance instead of attacking at every chance
        r.grit=p.grit or .3                                          -- keeps fighting after losing ground
        r.closer=p.closer or 0                                       -- holds back in the low-value early race, full strength at the end
        r.stubborn=p.stubborn or .3                                  -- how firmly a driver protects its position
        r.boost_skill=util.clamp(d.boost_timing+config.boost_sense_range*((p.boost_sense or .5)-.5),0,1)
        -- Rivalry temperament (docs/rivalry.md): how easily this driver is irritated, how much of a grudge becomes retaliation, how fast it forgives, and the
        -- STYLE in which it retaliates (ai/revenge.lua). The difficulty only scales the intensity (core/race rivalry rows), never these.
        r.grudge,r.revenge,r.forgive,r.style=p.grudge or .5,p.revenge or .5,p.forgive or .5,p.style or "balanced"
        r.weather=weather_response.resolve(p,d)        -- the driver's answer to a wet or snowy road, from the traits above (never a physics bonus)
        for _,route in ipairs(track and track.shortcuts or {}) do
            local trait=route.ai_trait or LEGACY_TRAITS[route.id]
            if trait then r.routes[route.id]=(p[trait] or p.shortcut_affinity or .5)*d.shortcut_competence end
        end
        if not track then r.routes={backstage_cut=p.shortcut_usage*d.shortcut_competence,amp_cut=p.drift_skill*d.shortcut_competence} end
        M.derive(r)
        r.avoidance=config.avoidance_base+config.avoidance_aggression*r.aggression
        c.personalities[i]=r
    end
    return c
end
function M.adjust(c,ai,time)
    if not c.quality then return c,0 end
    ai.resolved=ai.resolved or {}
    if ai.resolved_source~=c then
        for k,v in pairs(c) do ai.resolved[k]=v end
        for k,v in pairs(c.personalities[ai.id]) do ai.resolved[k]=v end
        ai.resolved_source=c;ai.pace_base=nil
    end
    local p=c.personalities[ai.id]
    return ai.resolved,math.sin((time or 0)*.7+ai.id)*(1-p.consistency)*.5
end
return M
