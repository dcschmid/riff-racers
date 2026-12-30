-- Retaliation expressed through the existing racecraft (docs/rivalry.md). A grudge never steers a kart and never pushes one: it only biases decisions that
-- ai/traffic.lua already takes (when to attack, how firmly to defend, how long to stay alongside) and, for the boldest styles on the hardest
-- difficulties, one extra decision (hold the free lane beside a rival whose side of the road a hazard is about to close). Each of the twelve
-- drivers has a retaliation STYLE with its own gate, not only its own multipliers: who waits for a good place, who needs a real speed advantage, who
-- just goes. Priorities (docs/rivalry.md section 5): a grudge is ignored while a kart is airborne, on a route, in a jump approach, recovering or in the
-- middle of a mistake; it never makes a kart chase (it only applies to a rival the existing sensing already finds ahead or behind).
local util=require "game.core.math"
local gimmicks=require "game.core.track.gimmicks"
local random=require "game.core.ai.random"
local rivalry=require "game.core.ai.rivalry"
local C=require "game.content.foundation.rivalry"
local M={}
-- attack/defend/hold/cut/alongside/relief/jitter are slopes against the grudge strength s (0..1); delay: seconds after an incident before the attack bias
-- applies (a grudge is a bias for later, not an instant reaction); gate: what the style needs before it uses the bias; hazard: the strength from which the
-- style will hold a hazard-side line (absent: never), appetite: how readily (1 = the base chance of the difficulty).
M.styles={
    impulsive={attack=2.4,defend=.9,hold=.2,cut=.25,alongside=.6,relief=.9,jitter=.22,delay=3,gate="free",hazard=.55,appetite=.6},                       -- Mika
    technical={attack=1.6,defend=.8,hold=.3,cut=0,alongside=.3,relief=.3,jitter=0,delay=6,gate="quality",clean=.25},                                   -- Daniel
    stubborn={attack=.6,defend=2.2,hold=1.1,cut=.1,alongside=.5,relief=.2,jitter=0,delay=0,gate="free",defend_curve=.004},                             -- Tex
    momentum={attack=1.5,defend=.6,hold=.2,cut=0,alongside=.2,relief=.3,jitter=0,delay=5,gate="closing"},                                              -- Nia
    strategic={attack=2.0,defend=.7,hold=.3,cut=.1,alongside=.4,relief=.5,jitter=0,delay=8,gate="place"},                                              -- Rhythm
    passionate={attack=2.2,defend=1.0,hold=.3,cut=.2,alongside=.8,relief=.8,jitter=.15,delay=2,gate="free",hazard=.6,appetite=.65},                      -- Zoe
    reckless={attack=2.6,defend=.8,hold=.3,cut=.3,alongside=.7,relief=1.0,jitter=.3,delay=1,gate="free",hazard=.4,appetite=1},                       -- Jax
    tactical={attack=1.7,defend=1.3,hold=.6,cut=.1,alongside=.4,relief=.4,jitter=0,delay=4,gate="prepared",setup=.9,defend_curve=.004},                -- Luca
    balanced={attack=1.2,defend=1.0,hold=.3,cut=.05,alongside=.3,relief=.4,jitter=0,delay=5,gate="quality"},                                           -- Leo
    analytical={attack=1.8,defend=.8,hold=.3,cut=0,alongside=.2,relief=.2,jitter=0,delay=6,gate="advantage"},                                          -- Sage
    persistent={attack=1.5,defend=1.0,hold=.7,cut=.1,alongside=1.2,relief=.5,jitter=0,delay=4,gate="free",hazard=.7,appetite=.3},                     -- Valen
    composed={attack=2.0,defend=.8,hold=.3,cut=.05,alongside=.4,relief=.4,jitter=0,delay=10,gate="decisive"},                                          -- Imani
}
local function busy(ai,kart)
    return ai.jump_approach or ai.route or ai.route_candidate or ai.recovering or ai.mistake or ai.safe_entry_blocked or ai.ramp_speed~=nil or kart.grounded==false
end
-- The grudge `ai` holds against racer `id` as it bears on this decision (slot "front" or "rear", one reusable record each), or nil.
function M.read(ai,kart,id,time,slot)
    local rv=ai.rivals
    if not rv or not id then return nil end
    local rec=rv.rows[ai.id][id]
    if not rec or rec.v<C.levels[1] or busy(ai,kart) then return nil end
    local trait=rv.traits[ai.id]
    local style=M.styles[trait.style] or M.styles.balanced
    local s=util.clamp(rec.v/100*rv.scale.effect*(.4+.9*(trait.revenge or .5)),0,1)
    if rec.cool_until>time then s=s*.5 end           -- the score was just settled
    local g=ai[slot] or {};ai[slot]=g
    g.id,g.rec,g.s,g.style,g.level=id,rec,s,style,rivalry.level(rec.v)
    return g
end
-- Multiplier on the odds of attacking this rival now. ctx: chance (0..1, closing speed, a boost in hand, a corner to dive into), closing (m/s),
-- stage (0..1), urgency (final lap), near (close enough to be set up behind it).
function M.attack(g,ctx)
    local st,s=g.style,g.s
    if ctx.time-g.rec.last_incident<st.delay then return 1 end
    local q,gate=ctx.chance,st.gate
    if gate=="free" then return 1+st.attack*s
    elseif gate=="quality" then return 1+st.attack*s*(.35+.65*q)
    elseif gate=="closing" then return 1+st.attack*s*util.clamp(ctx.closing/C.momentum_closing,0,1)
    elseif gate=="place" then
        if q>=C.strategic_quality or ctx.urgency>0 or ctx.stage>.7 then return 1+st.attack*s end
        return 1-C.wait_share*s
    elseif gate=="advantage" then
        if ctx.closing>=C.analytic_closing then return 1+st.attack*s end
        return 1-C.wait_share*s
    elseif gate=="prepared" then return 1+st.attack*s*(ctx.near and 1 or .5)
    elseif gate=="decisive" then
        if q>=C.decisive_quality or ctx.urgency>0 then return 1+st.attack*s*1.4 end
        return 1
    end
    return 1
end
-- How much of the patience requirement a grudge lifts (0..~0.9): the driver attacks at a worse chance than it normally would.
function M.relief(g,ctx)
    if ctx.time-g.rec.last_incident<g.style.delay then return 0 end
    return math.min(.9,g.style.relief*g.s)
end
-- Defence against a rival behind: odds multiplier, the curvature from which the driver defends, and the multiplier on how long it holds the line.
function M.defend(g)
    local st,s=g.style,g.s
    local threshold=C.defend_curve+((st.defend_curve or C.defend_curve)-C.defend_curve)*s
    return 1+st.defend*s,threshold,1+st.hold*s
end
-- The side margin used for a pass against this rival: a little smaller than usual for the bold (never below a valid gap), a little wider for the clean.
function M.clearance(g,clearance)
    local st=g.style
    return math.max(C.min_clearance,clearance-st.cut*g.s)+(st.clean or 0)*g.s
end
function M.alongside(g) return 1+g.style.alongside*g.s end
function M.jitter(g) return g.style.jitter*g.s end
-- Tactical drivers prepare a pass: while following a rival they shade the follow lane toward the side with more room.
function M.setup(g,front,ideal,edge)
    local amount=(g.style.setup or 0)*g.s
    if amount<=0 then return nil end
    local side=front.lateral>ideal and -1 or 1
    return util.clamp(ideal+side*amount,-edge,edge)
end
-- Hazard-side pressure (hardest difficulties, boldest styles, strong grudge, rare). Where a timed hazard is about to close the rival's side of the road and
-- the rival is alongside, hold the free lane BESIDE it (one clearance away: never a steering command toward it and never a contact) instead of backing
-- off. The rival keeps every escape: it sees the lamp and the hazard a second and a half before it is live, it can brake and slot in behind
-- (the hazard-wait rule in ai/driver.lua), and a rival that has just fallen, been hit by a hazard, or is recovering is never a target.
-- Returns the lane to hold, or nil.
local function footprint_edge(track,h)
    local p=track.points[h.node]
    return (p.width or track.width)/2+(p.shoulder or track.shoulder)-.25-h.reach-.85        -- lateral (hazard side) from which the footprint can touch a kart
end
-- Hazard-side pressure without a grudge (a bold driver and the kart abreast of it): the strength is the driver's temperament, not a memory, so every driver
-- of enough aggression qualifies on a difficulty that allows it (rivalry.json `contest`). Everything else, and every safety rule, is the grudge version's.
local CONTEST={}
function M.contest(ai,kart,id,p)
    local rv=ai.rivals
    if not rv or rv.scale.contest<=0 or busy(ai,kart) then return nil end
    local g=ai.contest_side or {};ai.contest_side=g
    CONTEST.hazard,CONTEST.appetite=C.contest_threshold,C.contest_appetite
    g.id,g.rec,g.s,g.style,g.level,g.contest=id,nil,util.clamp(p.aggression*C.contest_strength,0,1),CONTEST,0,true
    return g
end
function M.hazard(ai,kart,track,node,g,other,clearance,time)
    local rv=ai.rivals
    local st=g.style
    local scale=g.contest and rv.scale.contest or rv.scale.hazard
    local plan=ai.hazard_plan
    if plan then
        if time<plan.finish and other.id==plan.target and math.abs(other.forward)<C.hazard_alongside+3 then return plan.lane end
        ai.hazard_plan=nil
    end
    if not st.hazard or g.s<st.hazard or scale<=0 or time<(ai.hazard_check or 0) then return nil end
    ai.hazard_check=time+.5
    local funnel=rv.funnel
    local function stage(name) funnel[name]=(funnel[name] or 0)+1 end
    stage("eligible")
    if (ai.stats.hazard_pressure or 0)>=C.hazard_per_race or (rv.protect[other.id] or 0)>time then return nil end
    if math.abs(other.forward)>=C.hazard_alongside then return nil end
    if other.speed<C.hazard_rival_speed or not other.same_heading then return nil end        -- a kart that is stalled, reversing or turning round is recovering: never a target
    local gap=math.abs(other.lateral-ai.lateral)
    if gap<clearance or gap>clearance+3.5 then return nil end
    stage("alongside")
    local best,ahead
    local points=track.points
    for _,h in ipairs(track.timed_hazards or {}) do
        local d=(points[h.node].distance-points[node].distance)%track.length
        if not h.route and not h.verge and d>12 and d<C.hazard_range and (not ahead or d<ahead) then best,ahead=h,d end
    end
    if not best then return nil end
    for _,h in ipairs(track.timed_hazards) do               -- two-sided rows leave only the centre open: not a place to claim a lane
        if h~=best and not h.route and h.side==-best.side and math.abs((points[h.node].distance-points[best.node].distance)%track.length)<12 then return nil end
    end
    stage("hazard_ahead")
    local edge=footprint_edge(track,best)
    if best.side*other.lateral<=edge then return nil end    -- the rival is not on the closing side
    stage("rival_exposed")
    local eta=ahead/math.max(kart.speed,12)
    if eta<C.hazard_min_time then return nil end
    stage("time_to_react")
    local live=false
    for d=-.35,.35,.175 do if gimmicks.extent(best,time+eta+d)>0 then live=true end end
    if not live then return nil end
    stage("live_on_arrival")
    local lane=other.lateral-best.side*clearance
    if best.side*lane>edge-C.hazard_margin then return nil end   -- the holder itself stays clear of the footprint, with room for its own lane error
    stage("lane_safe")
    if random.next(ai)>=C.hazard_chance*scale*st.appetite*(.5+g.s) then return nil end
    stage("drawn")
    ai.hazard_plan={lane=lane,finish=time+math.min(C.hazard_hold,eta+.8),target=other.id,hazard=best.id}      -- held until the hazard has gone by, never longer than the hold
    ai.stats.hazard_pressure=(ai.stats.hazard_pressure or 0)+1
    rv.protect[other.id]=time+C.hazard_target_cooldown
    if #rv.log<C.log_size then rv.log[#rv.log+1]={t=time,holder=ai.id,target=other.id,hazard=best.id,level=g.level,distance=ahead,eta=eta} end
    return lane
end
return M
