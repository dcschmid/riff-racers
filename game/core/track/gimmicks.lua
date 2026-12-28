-- Predictable track gimmicks driven only by the race clock: timed hazards and pulse boost lanes.
-- Phase functions are pure so visuals (environment/life.lua) and logic share one timeline.
-- Hazards never fill the road: a free lane stays open, and missing a pulse lane costs nothing.
-- A hazard `kind` only changes its footprint and visuals: piston (default), gate and doom slide in from
-- the wall as it extends; press drops a fixed footprint onto the road once it is nearly down.
-- `swing` is a pendulum (a bell on a chain) over one lane: it swings along the road for ever, and only the middle of the arc is low enough to hit a kart.
-- `burst` (a steam vent, an electric arc) is not a solid: it has the press cycle, and while it is live a kart inside its footprint loses speed (`penalty`) and is kicked sideways
-- (`push`, m/s, toward the middle of the road), once per episode. Nothing stops the kart, so a hit costs a second and never the race.
-- A hazard may carry `penalty` (a speed factor applied once per hit) on top of the push of the contact.
-- `grate` (Sprint 6 I01-T10, Iron Chorus Hot Grates) is a strip of steel grating in the road that glows on the press cycle. It is not a solid and never a hit: while it is live
-- a kart on the ground on it has less grip and traction (its `grip`, `steer` and `traction` multipliers, applied by track/zones.lua in the grip window), nothing else.
-- A grate with `cue` "forge" (Sprint 6 I01-T12, Iron Chorus Forge Grates) is a steel lattice that shakes instead of glowing: the same cycle and footprint, a steering lock and a drag instead of a slide.
-- A grate with `cue` "gravel" (Sprint 6 R02-T10, Razorline Riot Gravel & Dust) is a field of loose gravel on the edge of the deck: the same cycle, footprint and slots as a hot grate (grip .72, traction .8, a lateral limit,
-- a drag), no glow; the audio plays the press cue set, the visual is a slab that rises out of the road.
-- A grate with `cue` "rivets" (Sprint 6 R02-T12, Razorline Riot Deck Rivets, the finale bend) is a field of deck seams: the 12-beat cycle, grip .85, steering .88, drift charge .3 and NO drag (speed, traction 1): it taxes the drift,
-- not the speed; the audio plays the press cue set, the visual is a strip that stands up out of the deck.
-- A grate with `cue` "fog" (Sprint 6 C03-T10, Cathedral Circuit Stage Fog) is a bank of stage haze on the outside of a bend: the 12-beat cycle, a 3-beat warning, live about 1.6 s, and a milder surface than the gravel's
-- (grip .78, traction .85, steering .95, lateral limit 9.5, speed .96; a damp film, not stones): the same slots and footprint, the audio is silent (the Cathedral's bank has no free cue, rules R3/R11), the visual is a fog machine behind the barrier and
-- a patch that gathers on the road while the field warns.
-- A grate with `cue` "drips" (Sprint 6 C03-T12, Cathedral Circuit Stone Drips, the apex of the last bend) is a field of wet flagstones: the 10-beat cycle, a 3-beat warning, live about 1.6 s, and a SLICK, not a drag: grip .62,
-- traction .72, steering .92, lateral limit 8, drift charge and top speed untouched (fog: a film that also scrubs the speed). The same slots and footprint, the audio is silent (no free cue in the Cathedral's bank), the visual is a
-- gutter gallery with three spouts behind the barrier, rings that gather on the road while the field warns and flagstones that stand up while it is live.
-- A grate with `cue` "steam" (Sprint 6 T04-T10, the Steam Vents of Thunderforge) is the wet outer edge of a bend under two jets of steam: a 16-beat cycle, 4 beats of warning, live 1.5 s, and a SLICK: grip .6,
-- traction .75 and a `carry` of 5 m/s away from the barrier; no cap on the side force (with one, karts went into the wall in heavy rain), steering, drag and drift charge untouched. The audio plays the steam cue set (the `burst` vents of Frostfire Run keep theirs: those hit).
-- A grate with `cue` "wind" (Sprint 6 T04-T06, the Stormwalk Connector of Thunderforge) is a crosswind over the deck of a shortcut: the same press cycle, but it stands on a route (`route`, with its own frame
-- x, y, z, yaw, width) and never on the road, so the road beside it is the free lane. It takes no grip, no steering and no speed: while it is live it carries a kart sideways at `carry` m/s, away from
-- `side`, as a conveyor belt does, and the driver steers against it. Never a hit: no penalty, no tyre damage.
-- A grate with `cue` "heat" (Sprint 6 F05-T06, the Lava Vent Bypass of Frostfire Run) stands on a route as well, in its own frame: one half of the lane glows, the other half never does. The hot grate's slots, but
-- hard ones (grip and top speed .5, traction .25, lateral limit 3.5): a kart that drives through loses its speed and slides wide into the wall of the lane. The AI drives round it (core/ai/special.lua route_obstacles).
-- A grate with `cue` "thermal" (Sprint 6 F05-T09, the Thermal Vent Sequence of Frostfire Run) is one of eight fields in four rows on the run-up to the leap: a 16-beat cycle, 3 beats of warning, and the `offset`s make a wave that runs
-- down the road on one half and 8 beats later on the other. Hot ground: grip .6, traction .5, top speed .6, no push and no hit. The middle of the road never glows and one half is always cold. `silent` = a field without a voice of its own (one per half sounds).
-- A grate with `cue` "icewind" (Sprint 6 F05-T10, the Ice Bridge Winds of Frostfire Run) is a gust over the lee half of the High Road's climb: it stands on a route in its own frame as the `wind` does, carries a kart
-- toward the open edge at `carry` m/s and takes a little grip there (grip .7, traction .8: ice), nothing else. The half to the right of the middle line is always calm. `silent`: no sound of its own.
-- A grate with `cue` "icefall" (Sprint 6 F05-T11, the Icefall Signals of Frostfire Run) is the one grate that hits, and it hits once for the whole field: a mass of ice falls into a marked side zone and lies there, and it is
-- `brittle`. The first kart that drives into it smashes it: that kart loses speed once (`penalty`), nothing stops it, nothing pushes it, and the zone is free for everybody behind it until the next cycle (`hazard_breaks`). It takes no
-- grip. `verge` = the practice zone in front of the others: the same signals and the same rule, but only on the shoulder, so the road beside it is free over its whole width and the AI has nothing to avoid there.
-- A grate with `cue` "cinder" (Sprint 6 F05-T12, the Cinder Drifts of Frostfire Run) is hot ash that the wind lays over the outside of the bend after the leap: a 12-beat cycle, 4 beats of warning (`creep`: the ash trickles over the
-- shoulder, never onto the road), live 1.7 s. It takes side hold and nothing else: grip .5 and a lateral limit of 5 m/s^2, so a kart that turns there runs wide; speed, traction and steering stay, and a drift charges twice as fast.
-- A `gate` with a long, slow cycle (Sprint 6 R02-T11, Razorline Riot Cargo Sliders: 28 beats, a 2 s crawl in and a 2.4 s crawl back, `length` 2.4 m) is a cargo container on a rail: the same solid, a stopper to pass in front of or behind.
-- `sweep` (Sprint 6 I01-T11, Iron Chorus Scaffold Sweeps) is a low light truss on a hub in the shoulder that turns about the vertical: through the cooldown it lies parked along the
-- barrier (pointing back up the road, a kart fits between it and the wall), on the press cycle it creeps, swings `open` rad out across the marked side lane, holds and swings back.
-- Solid all the time (the parked truss is a fixture like the wall: contact, no hit); a kart it meets while it moves or stands out is pushed off the truss and slowed once (`penalty`).
-- A sweep with a `head` (Sprint 6 T04-T11, Thunderforge Hammer Sweepers) is a war hammer: a long, thin handle and at its end a head of that radius. It crawls (2.5 s out, 1.5 s back) instead of snapping out, so a driver
-- reads the angle of the handle and passes before it closes or on the free half of the road. `ahead`: the arm lies in front of its hub, down the road, and opens against the traffic to a slant like a boom: a kart
-- that runs into it slides off along the handle toward the free half, and it closes with the traffic (an arm behind its hub is a pocket: a kart in it was carried back up the road). `park` (rad) turns the parked line
-- so that it follows the wall beside a bend.
local controller=require "game.core.kart.controller"
local events=require "game.core.audio.events"
local tuning=require "game.core.kart.tuning"
local landings=require "game.core.track.landings"
local M={}
local function smooth(f) return f*f*(3-2*f) end
-- Piston cycle: idle -> telegraph (lamp + slow creep) -> fast strike -> hold -> retract.
-- Returns extension 0..1 of the full reach and whether the warning lamp is lit.
function M.piston(h,t)
    local creep=(h.creep or 0)/h.reach
    local idle=h.period-h.telegraph-h.strike-h.extended-h.retract
    local u=(t-(h.offset or 0))%h.period
    if u<idle then return 0,false end
    u=u-idle
    if u<h.telegraph then return creep*(u/h.telegraph),true end
    u=u-h.telegraph
    if u<h.strike then return creep+(1-creep)*smooth(u/h.strike),false end
    u=u-h.strike
    if u<h.extended then return 1,false end
    u=u-h.extended
    return smooth(1-u/h.retract),false
end
-- The same cycle as named stages with their progress 0..1, for visuals that do more than slide (a falling block that crumbles, a shadow that grows).
function M.stage(h,t)
    local idle=h.period-h.telegraph-h.strike-h.extended-h.retract
    local u=(t-(h.offset or 0))%h.period
    if u<idle then return "idle",u/idle end
    u=u-idle
    if u<h.telegraph then return "telegraph",u/h.telegraph end
    u=u-h.telegraph
    if u<h.strike then return "strike",u/h.strike end
    u=u-h.strike
    if u<h.extended then return "extended",u/h.extended end
    u=u-h.extended
    return "retract",u/h.retract
end
-- How full a hazard is that loads up before it strikes (Sprint 6 T04-T09, the Thunder Coils of Thunderforge): 0 while it is quiet, then one more of `steps` equal parts at the start of each part of the
-- telegraph (steps = its beats: one window of the coil per beat), full while it is live, and it drains on the retract. A driver reads from it how long the field stays safe.
function M.fill(h,t,steps)
    local stage,u=M.stage(h,t)
    if stage=="idle" then return 0 end
    if stage=="telegraph" then return math.min(steps,math.floor(u*steps)+1)/steps end
    return stage=="retract" and 1-u or 1
end
-- Pendulum: angle (rad) from the vertical, zero at the lowest point of the arc.
-- A swing with a `telegraph` is a held hammer (Sprint 6 I01-T09, Iron Chorus Resonance Hammers): it uses the press cycle of M.stage. Through the idle it hangs cocked forward at
-- `amplitude` (high above the karts), through the telegraph it winds up `windup` rad further and settles back, and through strike + extended + retract it makes one full swing:
-- down through the low point (the end of the strike), up behind the pivot, down through the low point again (the end of the extended stage) and back to the cocked angle.
function M.swing_angle(h,t)
    if not h.telegraph then return h.amplitude*math.sin((t-(h.offset or 0))/h.period*math.pi*2) end
    local stage,u=M.stage(h,t)
    if stage=="idle" then return h.amplitude end
    if stage=="telegraph" then return h.amplitude+(h.windup or 0)*math.sin(u*math.pi) end
    local swing=h.strike+h.extended+h.retract
    local done=stage=="strike" and u*h.strike or stage=="extended" and h.strike+u*h.extended or h.strike+h.extended+u*h.retract
    return h.amplitude*math.cos(done/swing*math.pi*2)
end
-- Where the bell is: metres along the road from the pivot line (+forward) and the height of its rim above the road.
function M.swing_state(h,t)
    local angle=M.swing_angle(h,t)
    return h.arm*math.sin(angle),h.pivot-h.arm*math.cos(angle)-h.drop
end
-- A FREE pendulum (a swing without a telegraph, the Cathedral's bell) warns by where it is and has three phases, all read from the same race clock:
--   warning   the bell is still out of reach but will hang low enough to hit within `lead` seconds (the beacon is lit, the shadow patch under it has grown to the size of its footprint a moment before it can hurt),
--   active    it is low enough to hit (extent > 0),   cooldown   it is high, between two low passes (the beacon is dark, the patch has shrunk to a third).
-- `lead` must be shorter than the low pass, so that warning and active join into one lit window.
function M.swing_warning(h,t)
    return M.extent(h,t)>0 or M.extent(h,t+(h.lead or 0))>0
end
-- 0 at the end of the arc, 1 at the lowest point: how close to the road the rim of the bell hangs (the shadow patch under the bell grows with it).
function M.swing_nearness(h,t)
    local _,bottom=M.swing_state(h,t)
    local low,high=h.pivot-h.arm-h.drop,h.pivot-h.arm*math.cos(h.amplitude)-h.drop
    return math.max(0,math.min(1,(high-bottom)/(high-low)))
end
-- The point on the road straight under the bell (world x, y, z) at time t: in the road frame of the hazard's node (forward along its heading, lateral to its left, the frame swing_collide uses)
-- and at the height of the road there, which follows the points of the track (a descent drops the foot of the bell by up to 0.6 m between the end of its arc and the node).
-- It needs nothing but the x, y, z of the points: the heading is the one query.prepare stores (the direction to the next node) or, on a track that is not prepared yet, the same direction.
local atan2=math.atan2 or function(y,x) return math.atan(y,x) end
function M.swing_ground(track,h,t)
    local along=M.swing_state(h,t)
    local points=track.points
    local p=points[h.node]
    local next_point=points[h.node%#points+1]
    local q=along>=0 and next_point or points[(h.node-2)%#points+1]
    local run=math.sqrt((q.x-p.x)^2+(q.z-p.z)^2)
    local u=run>0 and math.min(1,math.abs(along)/run) or 0
    local yaw=p.yaw or atan2(next_point.x-p.x,next_point.z-p.z)
    local s,c=math.sin(yaw),math.cos(yaw)
    return p.x+s*along+c*h.lateral,(p.y or 0)+((q.y or 0)-(p.y or 0))*u,p.z+c*along-s*h.lateral
end
-- Sweep: angle (rad) of the truss from its parked line along the barrier, on the press cycle: 0 through the idle, a `creep` through the telegraph, out to `open` on the strike,
-- held while extended, back on the retract.
function M.sweep_angle(h,t)
    local stage,u=M.stage(h,t)
    if stage=="idle" then return 0 end
    local creep=h.creep or 0
    if stage=="telegraph" then return creep*smooth(u) end
    if stage=="strike" then return creep+(h.open-creep)*smooth(u) end
    if stage=="extended" then return h.open end
    return h.open*smooth(1-u)
end
-- Where the truss is, in the road frame of its node (metres forward, metres lateral): the hub and the unit direction from the hub to the tip. Parked it points back up the road (`ahead`: down the road);
-- a positive angle turns it toward the middle of the road (away from its wall, `side`).
function M.sweep_state(h,t)
    local a=M.sweep_angle(h,t)+(h.park or 0)
    return h.along,h.lateral,h.ahead and math.cos(a) or -math.cos(a),-h.side*math.sin(a)
end
-- How far (metres from the wall) a hazard's solid reaches at time t; 0 while it is harmless.
-- A swing reports its full `reach` while the bell hangs low enough to hit a kart (that is what the AI looks at).
-- A sweep reports the reach of its tip from the wall while it swings out, stands out and swings back (parked and creeping it stays on the shoulder).
function M.extent(h,t)
    if h.kind=="sweep" then
        local stage=M.stage(h,t)
        if stage=="idle" or stage=="telegraph" then return 0 end
        return h.hub_in+h.arm*math.sin(M.sweep_angle(h,t)+(h.park or 0))+math.max(h.radius,h.head or 0)
    end
    if h.kind=="swing" then
        local _,bottom=M.swing_state(h,t)
        return bottom<(h.clear or 1.4) and h.reach or 0
    end
    local e=M.piston(h,t)
    if h.kind=="press" or h.kind=="burst" or h.kind=="grate" then return e>=(h.solid or .7) and h.reach or 0 end
    return e>(h.creep or 0)/h.reach+.02 and e*h.reach or 0
end
function M.lane_active(lane,beat)
    return (beat/lane.period+lane.phase)%1<lane.duty
end
local function beat(session) return session.clock.time*session.world.music.bpm/60 end
-- A hit slows the kart once per episode (the flag clears when the kart leaves the footprint). Returns true for the hit that opens an episode.
local function first_hit(session,id,h,k)
    local hit=session.hazard_hits[id]
    if hit[h.id] then return false end
    hit[h.id]=true
    if h.penalty then k.vx,k.vz,k.speed=k.vx*h.penalty,k.vz*h.penalty,k.speed*h.penalty end
    events.emit(session.bus,"hazard_hit",{driver_id=id,hazard_id=h.id})
    return true
end
-- Where a kart is in the frame of a hazard on a route deck: metres ahead of its middle, metres to its left.
function M.deck_frame(h,k)
    local dx,dz,s,c=k.x-h.x,k.z-h.z,math.sin(h.yaw),math.cos(h.yaw)
    return dx*s+dz*c,dx*c-dz*s
end
-- How hard a wind blows on this kart, 0 to 1: nothing before the field is live, then it rises with the rest of the strike and falls with the retract; at both ends of the field it fades over 3 m.
function M.blow(h,k,t)
    local solid=h.solid or .7
    local forward=M.deck_frame(h,k)
    return math.max(0,(M.piston(h,t)-solid)/(1-solid))*math.max(0,math.min(1,(h.length/2-math.abs(forward))/3))
end
-- The floor footprint of a burst or a grate: `reach` metres from the wall and `length` along the road; a kart in the air above it (a jump) is not on it.
local function on_floor(track,h,k)
    if h.route then
        local forward,lateral=M.deck_frame(h,k)
        return k.grounded and math.abs(forward)<h.length/2 and math.abs(lateral)<h.width/2+tuning.radius*.5 and math.abs((k.y or 0)-h.y)<2
    end
    local p=track.points[h.node]
    local forward,lateral=landings.frame(track,h.node,k.x,k.z)
    local wall=(p.width or track.width)/2+(p.shoulder or track.shoulder)-.25
    return k.grounded and math.abs(forward)<h.length/2+tuning.radius*.5
        and h.side*lateral>wall-h.reach-tuning.radius*.5 and h.side*lateral<wall+tuning.radius
end
-- A grate under this kart that is live now (zones.grates applies its multipliers).
function M.on_grate(track,h,k,t)
    return M.extent(h,t)>0 and on_floor(track,h,k)
end
-- Which cycle of this hazard the race clock is in (it begins with the rest of the cycle, the idle), and how many seconds ago a brittle hazard was smashed in this cycle: nil while it is whole.
function M.cycle(h,t) return math.floor((t-(h.offset or 0))/h.period) end
function M.broken(session,h,t)
    local breaks=session.hazard_breaks and session.hazard_breaks[h.id]
    local b=breaks and breaks[M.cycle(h,t)]
    return b and t>=b.time and t-b.time or nil
end
-- Icefall: the first kart on the ground inside the live zone smashes the ice. Everything is on the race clock and in the session, so a replay shows the same break (rewind/playback.lua hands the list over).
local function shatter(session,id,k,track,h)
    local t=session.clock.time
    if M.extent(h,t)<=0 or not on_floor(track,h,k) then session.hazard_hits[id][h.id]=nil;return end
    if M.broken(session,h,t) or session.hazard_hits[id][h.id] then return end
    local all=session.hazard_breaks or {};session.hazard_breaks=all
    all[h.id]=all[h.id] or {}
    all[h.id][M.cycle(h,t)]={time=t,x=k.x,z=k.z,yaw=k.yaw,driver=id}
    local speed=k.speed
    first_hit(session,id,h,k)
    events.emit(session.bus,"hazard_break",{driver_id=id,hazard_id=h.id,speed=speed})
end
-- Burst: a kart on the ground inside its live footprint is slowed and kicked toward the middle of the road once.
local function burst_collide(session,id,k,track,h)
    local hits=session.hazard_hits[id]
    if M.extent(h,session.clock.time)<=0 then hits[h.id]=nil;return end
    local p=track.points[h.node]
    if not on_floor(track,h,k) then hits[h.id]=nil;return end
    if first_hit(session,id,h,k) and h.push then
        k.vx,k.vz=k.vx-h.side*math.cos(p.yaw)*h.push,k.vz+h.side*math.sin(p.yaw)*h.push
        k.speed=math.sqrt(k.vx*k.vx+k.vz*k.vz)
    end
end
-- Swing: the bell is a vertical cylinder of radius `radius` at (along, lateral) in the road frame of its node, solid while its rim is below `clear`.
-- A kart under it is pushed out sideways from the bell's axis and slowed by the hazard's penalty, once per hit.
local function swing_collide(session,id,k,track,h)
    local along,bottom=M.swing_state(h,session.clock.time)
    local p=track.points[h.node]
    local high=(k.y or 0)-(p.y or 0)
    if bottom>=(h.clear or 1.4) or high+.7<=bottom or high>bottom+2*h.drop then session.hazard_hits[id][h.id]=nil;return end
    local forward,lateral=landings.frame(track,h.node,k.x,k.z)
    local dx,dz=forward-along,lateral-h.lateral
    local reach=h.radius+tuning.radius
    local d=math.sqrt(dx*dx+dz*dz)
    if d>=reach then session.hazard_hits[id][h.id]=nil;return end
    if d<1e-3 then dx,dz,d=0,h.side,1 end
    local s,c=math.sin(p.yaw),math.cos(p.yaw)
    controller.contact(k,(dx*s+dz*c)/d,(dx*c-dz*s)/d,math.min(reach-d,.35),tuning)
    first_hit(session,id,h,k)
end
-- Sweep: the hub is a column of radius `hub`, the truss a capsule of radius `radius` from the hub to `arm` metres out, a hammer's `head` a disc of that radius at its end. A kart on the ground (or in the air
-- under `top`) that overlaps one of them is pushed out along the shortest way; only a truss that moves or stands out hits (penalty, hazard_hit), the parked one is a fixture like the barrier beside it.
-- The height of the kart counts from the grade of the hazard's segment, the plane the truss turns in (on the Forge Drop the ends of the arm lie 0.8 m above and below the node).
local function sweep_free(session,id,h,t)          -- a kart that touches nothing may be hit again; a hammer stands out for seconds and a kart bounces off it: one hit per swing there, not one per touch
    if not h.head or M.extent(h,t)==0 then session.hazard_hits[id][h.id]=nil end
end
local function sweep_collide(session,id,k,track,h)
    local t=session.clock.time
    local p,q=track.points[h.node],track.points[h.node%#track.points+1]
    local forward,lateral=landings.frame(track,h.node,k.x,k.z)
    local ground=(p.y or 0)+((q.y or 0)-(p.y or 0))*forward/math.sqrt((q.x-p.x)^2+(q.z-p.z)^2)
    if (k.y or 0)-ground>=(h.top or 1.1) then return sweep_free(session,id,h,t) end
    local hx,hz,dx,dz=M.sweep_state(h,t)
    local rx,rz=forward-hx,lateral-hz
    local s=math.max(0,math.min(h.arm,rx*dx+rz*dz))
    local ox,oz,radius=rx-dx*s,rz-dz*s,h.radius
    if s<h.hub then ox,oz,radius=rx,rz,math.max(h.hub,h.radius) end       -- next to the hub the column is the wider solid
    local d=math.sqrt(ox*ox+oz*oz)
    if h.head then          -- whichever the kart is deeper in: the handle or the head at its end
        local ex,ez=rx-dx*h.arm,rz-dz*h.arm
        local far=math.sqrt(ex*ex+ez*ez)
        if h.head-far>radius-d then ox,oz,radius,d=ex,ez,h.head,far end
    end
    local reach=radius+tuning.radius
    if d>=reach then return sweep_free(session,id,h,t) end
    if d<1e-3 then ox,oz,d=0,-h.side,1 end
    local sy,cy=math.sin(p.yaw),math.cos(p.yaw)
    controller.contact(k,(ox*sy+oz*cy)/d,(ox*cy-oz*sy)/d,math.min(reach-d,.35),tuning)
    if M.extent(h,t)>0 then first_hit(session,id,h,k) end          -- the parked and the creeping truss (the warning) push, they never hit
end
-- Solid ram: resolve overlap along the shallower axis, capped per tick (no violent knockback).
function M.collide(session,id)
    local k,track=session.karts[id],session.track
    local t=session.clock.time
    for _,h in ipairs(track.timed_hazards or {}) do
        if h.kind=="swing" then swing_collide(session,id,k,track,h)
        elseif h.kind=="sweep" then sweep_collide(session,id,k,track,h)
        elseif h.kind=="burst" then burst_collide(session,id,k,track,h)
        elseif h.kind=="grate" then          -- not a solid: its grip loss is a surface (zones.grates); only an icefall is smashed
            if h.brittle then shatter(session,id,k,track,h) end
        else
            local reach=M.extent(h,t)
            if reach>0 then
                local p=track.points[h.node]
                local forward,lateral=landings.frame(track,h.node,k.x,k.z)
                local wall=(p.width or track.width)/2+(p.shoulder or track.shoulder)-.25
                local front=wall-reach
                local r=tuning.radius
                local across=h.side*lateral+r-front
                local along=h.length/2+r-math.abs(forward)
                if across>0 and along>0 and h.side*lateral<wall+r then
                    local nx,nz,depth
                    if along<across then
                        local sign=forward>=0 and 1 or -1
                        nx,nz,depth=sign*math.sin(p.yaw),sign*math.cos(p.yaw),along
                    else
                        nx,nz,depth=-h.side*math.cos(p.yaw),h.side*math.sin(p.yaw),across
                    end
                    controller.contact(k,nx,nz,math.min(depth,.35),tuning)
                    first_hit(session,id,h,k)
                else session.hazard_hits[id][h.id]=nil end
            else session.hazard_hits[id][h.id]=nil end
        end
    end
end
-- Alternating boost lanes: entering an active lane boosts once per activation.
function M.lanes(session,id)
    local k,track=session.karts[id],session.track
    local cool=session.lane_cooldowns[id]
    local b=beat(session)
    for _,lane in ipairs(track.pulse_lanes or {}) do
        local forward,side=landings.frame(track,lane.node,k.x,k.z)
        local inside=k.grounded and math.abs(forward)<=lane.length/2 and math.abs(side-lane.offset)<=lane.width/2
        local active=M.lane_active(lane,b)
        if inside and active and not cool[lane.id] then
            controller.boost(k,lane.strength,lane.duration)
            events.emit(session.bus,"boost_lane",{driver_id=id,lane_id=lane.id})
            cool[lane.id]=true
        elseif not (inside and active) then cool[lane.id]=nil end
    end
end
return M
