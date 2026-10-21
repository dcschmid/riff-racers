local util=require "game.core.math"
local C=require "game.content.foundation.ai"
local random=require "game.core.ai.random"
local M={}
function M.think(ai,kart,p,time,interval,curve)
    if ai.mistake and time>=ai.mistake_until then ai.mistake=nil;ai.mistake_lane=0 end
    if ai.mistake or time<(ai.mistake_cooldown or 0) then return end
    local corner=util.clamp(math.abs(curve)*kart.speed,0,1)
    local traffic=math.min(1,(ai.near_count or 0)/5)
    local pressure=ai.pressure or 0
    local risk=ai.route and .8 or ai.jump_approach and .65 or 0
    local contact=time-(ai.contact_time or -10)<2 and .8 or 0
    local calm=1.3-(p.composure or .5)         -- a composed driver is hardly disturbed by pressure or a recent contact
    local demand=corner+traffic*.5+pressure*C.pressure_demand*calm+risk+contact*calm+(ai.rival_demand or 0)        -- an impulsive driver fighting a rival is a little more error-prone
    if demand<.2 then return end
    local wx=ai.wx
    -- A slippery road makes every driver's slips more likely, the less consistent and the bolder more so (core/weather/response.lua).
    local probability=1-math.exp(-p.mistake_rate*(wx and not wx.dry and wx.mistake_scale or 1)/60*interval*(.45+demand))
    if random.next(ai)>=probability then return end
    local choice=random.next(ai)*(1-C.pressure_wide*pressure*calm)         -- a rattled driver mostly hesitates or misses the apex (what a chaser can use)
    -- A rare overdrive (too much speed into a corner, running wide) is the cost of a risk-taking style; it is the only error that can cost real time.
    local severe=(p.severe or 0)>0 and random.next(ai)<p.severe*(wx and not wx.dry and wx.severe_scale or 1)*(1+pressure*(1-(p.composure or .5)))
    ai.mistake=severe and "overdrive" or choice<.32 and "hesitation" or choice<.64 and "miss_apex" or choice<.90 and "early_brake" or "late_brake"
    local rattled=pressure*calm
    ai.mistake_strength=(.03+random.next(ai)*(.07+.05*(1-p.consistency)))*(1+C.pressure_error_gain*rattled)
    ai.mistake_lane=(random.next(ai)*2-1)*C.mistake_lane_max*(1+C.pressure_lane_gain*rattled)
    ai.mistake_until=time+C.mistake_duration_min+random.next(ai)*(C.mistake_duration_max-C.mistake_duration_min)
    if severe then
        local outside=math.abs(curve)>.004 and (curve>0 and -1 or 1) or (random.next(ai)<.5 and -1 or 1)
        ai.mistake_strength=C.severe_strength*(.8+.4*random.next(ai))
        ai.mistake_lane=outside*C.severe_lane*(.75+.5*random.next(ai))
        ai.mistake_until=math.max(ai.mistake_until,time+.9)
        ai.stats.severe_mistakes=(ai.stats.severe_mistakes or 0)+1
    end
    ai.mistake_cooldown=ai.mistake_until+C.mistake_cooldown*(1-C.pressure_cooldown*pressure)
    ai.stats.mistakes=(ai.stats.mistakes or 0)+1
end
function M.speed(ai,target)
    if ai.mistake=="hesitation" or ai.mistake=="early_brake" then target=target*(1-ai.mistake_strength)
    elseif ai.mistake=="late_brake" then target=target*(1+ai.mistake_strength*.4)
    elseif ai.mistake=="overdrive" then target=target*(1+ai.mistake_strength)
    end
    return target
end
function M.line(ai,lane)
    return (ai.mistake=="miss_apex" or ai.mistake=="overdrive") and lane+(ai.mistake_lane or 0) or lane
end
function M.apply(ai,target,lane)
    return M.speed(ai,target),M.line(ai,lane)
end
return M
