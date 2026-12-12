-- Tyre wear and grip (arcade): one condition value per racer (1.0 new .. 0.0 spent) and the compound it runs.
-- The wear is continuous and dt-based (the engine steps at a fixed 60 Hz, so it never depends on the frame rate).
-- Data: game/content/foundation/pitstop.json (`tyres`). Grip reaches the kart through the existing per-tick
-- multiplier slots (kart/controller.lua), identically for the player and every AI driver: drivers differ in
-- what they decide, never in what the road gives them. Visuals stay in game/core/racers/tyres.lua (cosmetic only).
local data=require "game.content.foundation.pitstop"
local T=data.tyres
local D=data.damage
local M={}
M.COMPOUNDS={"dry","wet","snow"}
-- The tuning breakpoints of the grip curve (condition values, descending) and the loss at each, both from the
-- data table: `grip_loss[i]` is the loss at `BREAKS[i]`. Piecewise-linear between them, flat above 0.7: every
-- threshold of the tuning brief exists, no step happens at one.
local BREAKS={0.70,0.50,0.30,0.15,0.00}
local function clamp(v,low,high)
    if v<low then return low end
    if v>high then return high end
    return v
end
-- The grip of a compound on a road of `wet`/`snow` load (both 0..1, from the road state, never from the sky label):
-- a compound is ideal at its own point and loses a little toward the neighbours; a compound that fits neither
-- condition pays a small, continuous price (never a cliff).
function M.fit(compound,wet,snow)
    local ideal=T.compounds[compound] or T.compounds.dry
    local wm=clamp(math.abs(wet-ideal.wet_ideal)-T.fit_slack,0,1)
    local sm=clamp(math.abs(snow-ideal.snow_ideal)-T.fit_slack,0,1)
    local lost=T.fit_loss*math.max(wm,sm)
    -- a tyre without tread (`snow_rate`) pays on any snow, long before the slack of the others is used up
    if ideal.snow_rate then lost=math.max(lost,math.min(ideal.snow_cap,ideal.snow_rate*(snow-ideal.snow_ideal))) end
    return 1-lost
end
-- The ice of a track's frost zone, as a road table: on it a set fits as its compound's `ice` says, whatever the sky does.
M.ICE={ice=true}
-- The road's own numbers from the weather gameplay table (wet and snowy share of the road's grip loss).
function M.road(gameplay)
    if not gameplay or gameplay.dry then return 0,0 end
    local term=gameplay.term or 0
    local share=gameplay.snow_share or 0
    return term*(1-share),term*share
end
-- The name the player reads for a compound (SPEED / RAIN / FROST); the ids stay dry / wet / snow everywhere else.
function M.label(compound) return T.labels[compound] or T.labels.dry end
function M.new(compound)
    return {condition=1.0,compound=compound or "dry",damage=0,set=1}
end
-- A fresh set: the service is the only place that calls this (new rubber, the damage is gone with the old set).
function M.reset(t,compound)
    t.condition=1.0
    t.set=(t.set or 0)+1
    t.damage=0;t.damage_cause=nil;t.damage_time=nil;t.damage_incident=nil;t.scrub=0;t.overload=0
    if compound then t.compound=compound end
end
-- One fixed step of wear for one racer. `kart` is the controller state (speed/visual_steer/drifting/brake/grounded),
-- `gameplay` the road table (weather/gameplay.lua). Wear per second, continuous, arcade-mild: clean driving
-- over a full stint costs far less than a stint of drifting and hard braking, and the road only raises the bill.
function M.step(t,kart,gameplay,dt)
    if not T.enabled or not kart.grounded then return end
    local speed=kart.speed or 0
    if speed<1 then return end
    local load=speed/T.speed_reference
    local wear=load*(1+T.steer_load*math.abs(kart.visual_steer or 0)*load
        +(kart.drifting and T.drift_load or 0)
        +T.brake_load*(kart.brake or 0)*load)
    local wet,snow=M.road(gameplay)
    wear=wear*(1+(T.wet_load-1)*wet+(T.snow_load-1)*snow)
    local ideal=T.compounds[t.compound] or T.compounds.dry
    local wrong=math.max(clamp(math.abs(wet-ideal.wet_ideal)-T.fit_slack,0,1),clamp(math.abs(snow-ideal.snow_ideal)-T.fit_slack,0,1))
    -- a damaged set wears out faster (a cause the driver can see in the damage readout, repaired only by new rubber)
    local hurt=1+D.wear_gain*(t.damage or 0)
    t.condition=clamp(t.condition-T.base_wear*wear*hurt*(1+(T.wrong_compound_load-1)*wrong)*dt,0,1)
end
-- How new the rubber is: 1 for a new set, 0 at the first breakpoint of the grip curve (0.70) and below (S5-05: the fresh-set bonus of the brakes fades over the same stretch).
function M.freshness(t)
    return clamp((t.condition-BREAKS[1])/(1-BREAKS[1]),0,1)
end
-- The grip lost at a condition, 0 .. the table maximum. Linear between the breakpoints.
function M.lose(t)
    local c=t.condition
    if c>=BREAKS[1] then return 0 end
    local L=T.grip_loss
    for i=1,#BREAKS-1 do
        if c>=BREAKS[i+1] then return L[i]+(L[i+1]-L[i])*(BREAKS[i]-c)/(BREAKS[i]-BREAKS[i+1]) end
    end
    return L[#L]
end
-- The per-tick multiplier the kart gets for its rubber (worn rubber and an ill-chosen compound both cost grip,
-- both gently). Written onto the kart in the same window as weather (runtime), read by the controller.
function M.scale(t,gameplay)
    local fit=gameplay and gameplay.ice and (T.compounds[t.compound] or T.compounds.dry).ice or M.fit(t.compound,M.road(gameplay))
    return (1-M.lose(t))*fit*(1-D.grip_loss*(t.damage or 0))
end
-- The pace a set costs: grip alone barely changes a lap (measured, docs/pit-strategy.md), so the whole loss of a set - wear, damage and a
-- compound that does not fit the road - also reaches the kart as a top-speed and a traction multiplier. One formula, identical for the
-- player and every driver; (1,1,x) for a set that costs nothing. Returns the speed, traction and brake multipliers (S5-05: the brake one is above 1 on a fresh set, a little less every
-- hundredth of condition down to the grip curve's first breakpoint, and falls below 1 with the same pace loss as the traction, so a worn set stops a kart later).
function M.pace(t,gameplay)
    local loss=math.min(1-M.scale(t,gameplay),T.pace_loss_cap)       -- the cap: a driver who never stops is slow, never stranded
    local fresh=1+(T.fresh_brake or 0)*M.freshness(t)
    if loss<=0 then return 1,1,fresh end
    return 1-T.pace_speed*loss,1-T.pace_traction*loss,fresh*(1-(T.pace_brake or 0)*loss)
end
-- The damaged set also slips earlier and steers a little less (still fully controllable: the losses are capped by data).
-- Returns slide and steer multipliers; (1,1) for an undamaged set, so a healthy racer is untouched.
function M.damage_scales(t)
    local d=t.damage or 0
    if d<=0 then return 1,1 end
    return 1-D.slide_loss*d,1-D.steer_loss*d
end
return M
