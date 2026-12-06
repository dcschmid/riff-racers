-- Tyre damage: a fair second way to lose rubber, always with a visible cause. Wear (pit/tyres.lua) is the slow, certain
-- cost of racing; damage is the price of a specific event, and it never rolls a die:
--   collision   a hard hit (closing speed above `collision_min`): a wall counts in full, a kart against kart less
--   landing     a very heavy touch-down (vertical speed above `landing_min`, well beyond the risk ramps' own landings)
--   hazard      a trackside hazard that hit the kart (`hazard_hit`)
--   shortcut    a shortcut attempt that failed (`special_route_failed`)
--   scrub       fast on rough ground for longer than a grace time, capped far below the pit threshold
--   overload    racing on rubber below `overload_below` condition: the old set gives up gradually
-- Damage costs grip, stability and wear by smooth, capped formulas (tyres.lua), is the SAME for the player and every
-- driver, and is repaired only by the service that fits a new set (the one `tyres.reset` call in pit/manager.lua).
-- Events on the session bus: "tyre_damage" {driver_id,amount,total,cause,serious}. The AI strategy and the HUD read kart.tyres.damage.
local events=require "game.core.audio.events"
local data=require "game.content.foundation.pitstop"
local D=data.damage
local M={}
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local function frac(value,low,high) return clamp((value-low)/(high-low),0,1) end
local function eligible(session,id)
    local kart=session.karts[id]
    return D.enabled and kart and kart.tyres and not kart.pit_halt and session.race.phase=="racing" and not session.race.drivers[id].finished
end
-- The gravity of a discrete cause within one incident (default 2): the failed shortcut is the mildest, the wall the gravest.
local RANK={["failed shortcut"]=1,["wall hit"]=3}
-- Adds damage to a racer's set. `cooldown` makes a continuing contact one event, not sixty per second. `gradual` damage (scrub, overload)
-- accumulates in small steps and reports only when it crosses the warning or the serious level.
function M.hurt(session,id,amount,cause,cooldown,gradual)
    if not eligible(session,id) or amount<=0 then return 0 end
    local t=session.karts[id].tyres
    local now=session.clock.time
    local inside=cooldown and t.damage_time and now-t.damage_time<cooldown
    if inside then
        -- One incident, one damage: inside the quiet gap the causes do not add up. A graver cause of the same incident (a wall hit after the failed shortcut it
        -- caused, a wall after a touch of a kart) only tops the damage up to its own amount and takes the name; a milder or equal one costs nothing. (S5-12: a hard wall hit on
        -- a shortcut used to cost the 0.1 of the failed shortcut and nothing more, because that event comes first and the gap swallowed the wall.)
        local top=amount-(t.damage_incident or 0)
        if gradual or (RANK[cause] or 2)<=(RANK[t.damage_cause] or 2) or top<=0 then return 0 end
        amount=top
    end
    local before=t.damage or 0
    t.damage=clamp(before+amount,0,D.max)
    local gained=t.damage-before
    if gained<=0 then return 0 end
    -- Only a discrete event starts the quiet gap and fixes the cause: a slow cause (rough ground, a worn-out set) adds damage every tick and must neither swallow the next real hit
    -- (S5-12: a wall hit within 1.5 s of a cut across the grass, or on a spent set, cost nothing) nor overwrite the name of a hit.
    if not gradual then t.damage_time,t.damage_cause=now,cause;t.damage_incident=(inside and t.damage_incident or 0)+gained
    elseif not t.damage_time then t.damage_cause=cause end
    if gradual and not ((before<D.warn and t.damage>=D.warn) or (before<D.serious and t.damage>=D.serious)) then return gained end
    t.damage_events=(t.damage_events or 0)+1
    events.emit(session.bus,"tyre_damage",{driver_id=id,amount=gained,total=t.damage,cause=cause,serious=t.damage>=D.serious,
        lap=session.race.drivers[id].laps,position=session.race.drivers[id].position})
    return gained
end
-- The damage of a hit at a closing speed (0 below the threshold; scaled up to the full-speed hit).
function M.collision(speed,scale)
    if speed<D.collision_min then return 0 end
    return D.collision_gain*(.25+.75*frac(speed,D.collision_min,D.collision_full))*(scale or 1)
end
function M.landing(speed)
    if speed<D.landing_min then return 0 end
    return D.landing_gain*(.25+.75*frac(speed,D.landing_min,D.landing_full))
end
function M.bind(session)
    local bus=session.bus
    events.on(bus,"significant_collision",function(d)
        local scale=d.kind=="barrier" and D.barrier_scale or D.kart_scale
        M.hurt(session,d.driver_id,M.collision(d.impact_speed or 0,scale),d.kind=="barrier" and "wall hit" or "collision",D.cooldown)
    end)
    events.on(bus,"land",function(d) M.hurt(session,d.driver_id,M.landing(d.impact_speed or 0),"heavy landing",D.cooldown) end)
    events.on(bus,"hazard_hit",function(d) M.hurt(session,d.driver_id,D.hazard_gain,"track hazard",D.cooldown) end)
    events.on(bus,"special_route_failed",function(d)
        if d.reason~="recovery" then M.hurt(session,d.driver_id,D.route_fail_gain,"failed shortcut",D.cooldown) end
    end)
    session.scrub={}
end
-- Fixed step per racer: the two causes that need time. Scrub is capped at `scrub_cap` per episode (an episode ends when the
-- kart is back on the road), so a cut across the grass can never be the reason for a stop by itself.
function M.step(session,id,kart,dt)
    if not eligible(session,id) then return end
    local scrub=session.scrub[id]
    if not scrub then scrub={time=0};session.scrub[id]=scrub end
    local t=kart.tyres
    -- An authorised shortcut (a special route) is part of the track: it never scrubs. Rough ground costs a set at most `scrub_cap` in all.
    local route=session.routes and session.routes[id] and session.routes[id].active
    if kart.surface=="offroad" and not route and (kart.speed or 0)>=D.scrub_speed and kart.grounded then
        scrub.time=scrub.time+dt
        local used=t.scrub or 0
        if scrub.time>D.scrub_grace and used<D.scrub_cap then
            t.scrub=used+M.hurt(session,id,math.min(D.scrub_rate*dt,D.scrub_cap-used),"rough ground",nil,true)
        end
    elseif kart.surface~="offroad" then scrub.time=0 end
    if t.condition<D.overload_below and (kart.speed or 0)>8 and kart.grounded and (t.overload or 0)<D.overload_cap then
        -- the rate follows how hard the worn set is worked (speed share), never a chance; a spent set gives up at most `overload_cap` in all
        t.overload=(t.overload or 0)+M.hurt(session,id,math.min(D.overload_rate*dt*clamp((kart.speed or 0)/25,0,1),D.overload_cap-(t.overload or 0)),"worn out",nil,true)
    end
end
-- Words for the HUD and the assistant.
function M.level(t)
    local d=t and t.damage or 0
    if d>=D.serious then return "SERIOUS" end
    if d>=D.warn then return "DAMAGED" end
    return nil
end
return M
