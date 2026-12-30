-- How a driver answers a wet or snowy road. There is no separate weather personality: everything is derived from the traits a
-- driver already has (risk tolerance, aggression, consistency, cornering / drift skill, mistake resistance) by the formulas in
-- foundation/weather.json "ai", so a new driver gets a sensible response from the same data that drives its dry racing.
--
-- The response only changes what a driver DECIDES (how fast into a corner, how early to brake, how wide to drift, how hard to
-- attack, how often to slip up). It never touches the physics: every kart gets the identical road (gameplay.lua), and an AI driver
-- gets no grip bonus, no weather immunity and no traction aid. The difficulty only decides how well the weather is read.
local data=require "game.content.foundation.weather"
local A=data.ai
local PU=A.puddle
-- Development switch: racing.ai_puddles=0 makes the drivers ignore puddles (an A/B of the same race, native or in the stand-in); the data flag does the same.
local ok,build=pcall(require,"game.core.build_info")
local SWITCHED_OFF=ok and build.dev_config("racing.ai_puddles","1")=="0"
local M={}
local function clamp(v,low,high) return v<low and low or v>high and high or v end
-- Static, once per driver at session start. p: personality traits (0..1); d: difficulty "ai" block. Returns the resolved response.
function M.resolve(p,d)
    local b=A.boldness
    local boldness=clamp(b.risk*(p.risk_tolerance or .5)+b.aggression*(p.aggression or .5)+b.inconsistency*(1-(p.consistency or .8)),0,1)
    local competence=d and ((d.braking_execution or .8)+(d.corner_execution or .8))*.5 or A.trust.competence_pivot
    local T,G,B,D,S,P,X,K=A.trust,A.margin,A.brake,A.drift,A.steer,A.pass,A.mistake,A.cruise
    -- Control: how well the driver handles a loose car (cornering, braking, consistency, drifting). Skill earns back part of the caution,
    -- so a technical or drift-minded driver keeps more of its pace on a slippery road than a rough one with the same temperament.
    local control=((p.cornering_skill or .8)+(p.braking_skill or .8)+(p.consistency or .8)+(p.drift_skill or .7))/4
    local relief=clamp((control-A.control.pivot)/(1-A.control.pivot),0,1)
    -- trust < 1: the driver feels less of the lost grip than there is (pushes on and slides); > 1: it feels more (leaves room).
    local trust=clamp(T.base-T.boldness*boldness+T.competence_gain*(T.competence_pivot-competence),T.floor,T.ceiling)
    local margin=math.max(0,G.base+G.boldness*(G.pivot-boldness))*(1+G.competence_gain*(T.competence_pivot-competence))*(1-G.relief*relief)
    -- how far a driver lifts off its dry cruise speed on a slippery road: the cautious a lot, the bold hardly at all
    local cruise=math.max(0,K.base+K.boldness*(K.pivot-boldness))*(1+K.competence_gain*(T.competence_pivot-competence))*(1-K.relief*relief)
    local calm=clamp(((p.consistency or .8)*.6+(p.cornering_skill or .8)*.4-S.pivot)*S.gain,0,S.ceiling)
    return {boldness=boldness,control=control,trust=trust,margin=margin,cruise=cruise,
        brake_buffer=math.max(0,B.buffer+B.boldness*(B.pivot-boldness))*(1-B.relief*relief),
        drift_bias=clamp(((p.drift_skill or .7)-D.skill_pivot)*D.skill_gain+(boldness-D.boldness_pivot)*D.boldness_gain,-1,1),
        steer_calm=calm,
        mistake_gain=X.gain*(1-(p.mistake_resistance or .8))*(.5+boldness),
        severe_gain=X.severe_gain*math.max(0,boldness-X.severe_pivot),
        -- how far off its line a driver will go to keep out of standing water (the cautious a lot, the bold hardly at all), and how far ahead it reads the road
        puddle_shift=PU and PU.max_shift*(1-PU.boldness*boldness) or 0,
        puddle_pace=PU and clamp(PU.pace_floor+(PU.pace-PU.pace_floor)*boldness,0,1.2) or 0,       -- the share of the aquaplaning speed span a driver is willing to carry into standing water that it cannot avoid
        puddle_sight=PU and PU.horizon*(.75+.5*competence) or 0,
        rain_skill=p.rain_skill or .5,snow_skill=p.snow_skill or .5}        -- how well this driver reads and handles a wet / a snowy road (neutral .5): decisions only
end
local function neutral(wx)
    wx.dry=true;wx.severity=0;wx.hold=nil;wx.cruise_scale=1;wx.speed_scale=1;wx.grip_ratio=1;wx.margin_scale=1;wx.brake_factor=1;wx.brake_buffer=0
    wx.drift_band=1;wx.drift_entry=1;wx.smoothing=1;wx.authority=1;wx.pass_scale=1;wx.clearance_add=0
    wx.mistake_scale=1;wx.severe_scale=1;wx.puddle_shift=0;wx.puddle_sight=0;wx.puddle_pace=0;wx.skill=.5
end
-- Per decision tick: the weather terms this driver plans with. ai.weather is the shared gameplay table of the race (read only),
-- r the driver's resolved response. Writes ai.wx in place; a dry road leaves every term at its neutral value exactly.
function M.update(ai,r)
    local wx=ai.wx
    if not wx then wx={};ai.wx=wx;neutral(wx) end
    local g=ai.weather
    if not g or g.dry or not r then
        if not wx.dry then neutral(wx) end
        return wx
    end
    wx.dry=false
    local s=g.severity
    wx.severity=s
    -- Weather skill (personalities rain_skill / snow_skill, by the share of snow in what the road takes): a master reads the road for what it is (the bias of its
    -- temperament, over- or under-confidence, shrinks toward the truth), keeps its pace instead of lifting out of caution, leaves less margin, slips up less and drifts
    -- with more control; a driver without the touch exaggerates its temperament and slips up more. The neutral driver (0.5) is exactly what it was. All of it is
    -- decisions: the road, the kart and the physics are the same for everybody.
    local K=A.skill
    local skill=r.rain_skill+(r.snow_skill-r.rain_skill)*(g.snow_share or 0)
    local gap=(.5-skill)*K.span                          -- >0 a driver without the touch, <0 a master (neutral: 0)
    local trust=clamp(1+(r.trust-1)*(1+gap),A.trust.floor*.4,A.trust.ceiling)             -- below the usual floor: a driver without the touch feels even less of what the road took
    local perceived=1-(1-g.grip)*trust
    wx.grip_ratio=perceived/g.grip
    wx.brake_factor=1-(1-g.brake)*trust
    wx.margin_scale=1-(r.margin*math.max(0,1+gap*K.margin)+K.unsure*math.max(0,gap))*s            -- the corners too: most of a lap is corners
    -- A driver without the touch also loses pace to its own corrections and slip-ups (the time a car that is not trusted costs); a master does not gain from this, the neutral driver neither.
    wx.cruise_scale=1-(r.cruise*math.max(0,1+gap*K.cruise)+K.unsure*math.max(0,gap))*s
    wx.hold=g.lat_limit and g.lat_limit*A.corner.reserve or nil         -- the cornering the road really allows, less the reserve for a bump, a splash or a late drift (ai/speed.lua held)
    wx.speed_scale=math.sqrt(perceived)         -- the authored approach speeds of technical nodes and routes were calibrated on dry asphalt: a corner is taken at about sqrt(grip)
    wx.brake_buffer=r.brake_buffer*math.max(0,1+gap*K.margin)*s
    local D,S,P=A.drift,A.steer,A.pass
    -- Drifting on a slippery road: the cautious drift less (a narrower band of corners, a firmer steering input to start one); the drift-minded
    -- get only a sliver more room. A drift is a speed gain in this game, so the weather must not hand it out: their edge is how they drift, not how often.
    local drift_bias=clamp(r.drift_bias-gap*K.drift*.5,-1,1)
    local more,less=math.max(0,drift_bias),math.max(0,-drift_bias)
    wx.drift_band=math.max(.3,1+s*(more*D.more-less*D.less))
    wx.drift_entry=1+s*less*D.entry
    local steer_calm=clamp(r.steer_calm-gap*K.calm*.5,0,S.ceiling)
    wx.smoothing=1-s*steer_calm*S.smoothing
    wx.authority=1-s*steer_calm*S.authority
    wx.pass_scale=clamp(1+s*P.gain*(r.boldness-P.pivot)*2,.4,1.6)
    wx.clearance_add=s*P.clearance*(1-r.boldness)
    wx.mistake_scale=1+s*r.mistake_gain*math.max(0,1+gap*K.mistake)
    wx.severe_scale=1+s*r.severe_gain*math.max(0,1+gap*K.mistake)
    wx.puddle_shift=r.puddle_shift;wx.puddle_sight=r.puddle_sight;wx.puddle_pace=r.puddle_pace*math.max(.3,1+gap*K.pace)
    wx.skill=skill
    return wx
end
-- The speed a driver will carry into standing water it is going to drive through (aquaplaning, core/weather/puddles.lua, the same physics for every kart): the
-- water ahead whose band holds the lane the kart will run, deep enough to matter, and a speed above the aquaplaning threshold. A driver lifts before it, with
-- the braking it believes it has, to a speed between the threshold and the speed at which the water takes everything: the bold carry most of that span, the cautious
-- stay at the threshold. Returns a cap (or nil) for the speed target this tick. A dodge that clears the water needs no lift: only what is actually in the way counts.
function M.puddle_speed(ai,track,node,speed,lane,target)
    local wx,list=ai.wx,ai.puddles
    if not PU or PU.enabled==false or SWITCHED_OFF or not list or #list==0 or not wx or wx.dry or wx.puddle_pace<=0 then return target end
    if not PU.tracks[track.id] then return target end
    local H=data.puddle.hydro
    if speed<=H.speed_from-6 and target<=H.speed_from then return target end
    local bias=ai.lateral and ai.lateral-ai.lane or 0
    if bias>PU.max_bias then bias=PU.max_bias elseif bias<-PU.max_bias then bias=-PU.max_bias end
    local expected=lane+bias
    local length=track.length
    local here=track.points[node].distance
    local allowed=H.speed_from+(H.speed_to-H.speed_from)*wx.puddle_pace
    if allowed>=target then return target end
    local decel=math.max(4,(wx.brake_factor or 1)*26*.9)
    local best=target
    for i=1,#list do
        local p=list[i]
        if p.fill>=.45 and p.distance then
            local half=p.radius*p.aspect
            local ahead=(p.distance-here)%length
            if ahead>length-half then ahead=ahead-length end
            local wide=p.radius*.9
            if ahead+half>=-1 and ahead-half<=PU.hold_reach and expected>p.lateral-wide and expected<p.lateral+wide then
                local room=math.max(0,ahead-half-2)
                local cap=math.sqrt(allowed*allowed+2*decel*room)
                if cap<best then best=cap end
            end
        end
    end
    return best
end
-- Standing water on the line (a decision, taken in ai/driver.lua after the lane is chosen and before hazards, ramps, walls and traffic get their say, so
-- every safety rule still wins). A puddle costs every kart a little grip (puddles.apply: the same for everybody) and a driver sees it like the player does:
-- only water that is really there (filled), within a couple of seconds of road. If the line runs through it and the driver can step out of it cheaply
-- (within its own limit: the bold hardly bother, the cautious go further, no bend is given up for a puddle, nothing is decided from a lane the kart is not
-- holding) it makes ONE decision: a lane just outside the nearer edge of the water, with a little room for the kart's own swing (data `hold`), and it holds that
-- lane until the puddle is behind it. The decision is not re-estimated every tick: the racing line keeps swinging from apex to apex (it crosses the road right
-- where a puddle lies on some tracks), and a lane that comes and goes never moves a kart. Nothing is written to a kart and nobody gets a grip bonus; the saving is the
-- grip a human would save by steering round it. Returns the lane to use; sets ai.puddle_dodging (the quick lane rate) while it holds.
local function in_sight(p,track,here,length,reach)
    local half=p.radius*p.aspect
    local ahead=(p.distance-here)%length
    if ahead>length-half then ahead=ahead-length end
    if ahead-half<=reach and ahead+half>=-2 then return ahead end           -- the near edge is within sight and the tail has not been passed
    return nil
end
function M.puddle_lane(ai,track,node,lane,speed,edge,curve)
    ai.puddle_dodging=false
    local wx,list=ai.wx,ai.puddles
    if not PU or PU.enabled==false or SWITCHED_OFF or not list or #list==0 or not wx or wx.dry or wx.puddle_shift<=0 then ai.puddle_hold=nil;return lane end
    local state=ai.state
    if (state~="RACE_LINE" and state~="FOLLOW") or ai.route or ai.route_candidate or ai.jump_approach then ai.puddle_hold=nil;return lane end
    if not PU.tracks[track.id] then return lane end                          -- only where it was measured to help (data ai.puddle.tracks; see docs/weather.md)
    local length=track.length
    local here=track.points[node].distance
    local held=ai.puddle_hold
    if held then
        local pending=false
        for i=1,#held.chain do
            local p=held.chain[i]
            if p.fill>=PU.min_fill and in_sight(p,track,here,length,PU.hold_reach) then pending=true;break end      -- ahead of the kart (not 'almost a lap' ahead: a puddle behind it is passed)
        end
        if pending then
            -- The lane is held; only the kart's lag behind it is made up for, smoothed over `lead_tau` seconds so that the swing of the racing line does not come back in.
            local now=ai.time or 0
            local blend=1-math.exp(-math.max(0,now-held.time)/PU.lead_tau)
            local offset=ai.lateral and ai.lateral-ai.lane or 0
            if offset>PU.max_bias then offset=PU.max_bias elseif offset<-PU.max_bias then offset=-PU.max_bias end
            held.offset=held.offset+(offset-held.offset)*blend
            held.time=now
            ai.puddle_dodging=true
            -- Only a kart that lags toward the water is helped, and only by commanding the lane further from the water; a kart that is further out than its lane
            -- is left alone (making up for it would steer the lane into the water, and a kart that cannot follow, at a wall, would wind that up).
            local extra=held.side=="hi" and math.max(0,-held.offset) or math.max(0,held.offset)
            local out=held.side=="hi" and held.lane+PU.lead*extra or held.lane-PU.lead*extra
            return out<-edge and -edge or out>edge and edge or out
        end
        ai.puddle_hold=nil
    end
    if math.abs(curve)>PU.corner_curve then return lane end
    -- A kart does not run on its lane: it lags behind it and cuts corners (measured: a median 1.2 m, up to 4 m off). The offset it runs at now is the one it is
    -- expected to run at over the water, so the decision is taken from where the kart will be. A kart that is further off its lane than that cannot be predicted: no decision.
    local bias=ai.lateral and ai.lateral-ai.lane or 0
    if bias>PU.max_bias or bias<-PU.max_bias then return lane end
    local expected=lane+bias
    local reach=speed*wx.puddle_sight
    local nearest,nearest_ahead
    for i=1,#list do
        local p=list[i]
        if p.fill>=PU.min_fill and p.distance then
            local ahead=in_sight(p,track,here,length,reach)
            if ahead and (not nearest or ahead<nearest_ahead) then
                local wide=p.radius*PU.core+PU.margin
                if expected>p.lateral-wide and expected<p.lateral+wide then nearest,nearest_ahead=p,ahead end
            end
        end
    end
    if not nearest then return lane end
    -- The water ahead as one: every puddle of the next stretch (`chain` metres from this one) closes a band of the road; bands that touch are one band. The lane to hold
    -- lies just outside the band that holds the kart's expected lane, so the way round one puddle never leads into the next.
    local chain,bands={nearest},{}
    for i=1,#list do
        local p=list[i]
        if p~=nearest and p.fill>=PU.min_fill and p.distance then
            local ahead=in_sight(p,track,here,length,reach+PU.chain)
            if ahead and ahead>=nearest_ahead-PU.chain and ahead<=nearest_ahead+PU.chain then chain[#chain+1]=p end
        end
    end
    for i=1,#chain do
        local p=chain[i]
        local wide=p.radius*PU.core+PU.margin+PU.hold
        bands[i]={p.lateral-wide,p.lateral+wide}
    end
    local band=bands[1]
    local merged=true
    while merged do                                                         -- grow the band over every band that touches it
        merged=false
        for i=2,#bands do
            local b=bands[i]
            if b and b[2]>=band[1] and b[1]<=band[2] and (b[1]<band[1] or b[2]>band[2]) then
                band[1]=math.min(band[1],b[1]);band[2]=math.max(band[2],b[2]);merged=true
            end
        end
    end
    local lo,hi=band[1],band[2]
    local sides=ai.puddle_side
    if not sides then sides={};ai.puddle_side=sides end
    local cap=wx.puddle_shift
    local to_lo,to_hi=expected-lo,hi-expected
    local lo_ok=lo>=-edge and to_lo<=cap
    local hi_ok=hi<=edge and to_hi<=cap
    local side=sides[nearest.id]                                            -- a side once chosen is kept while it stays possible
    if not ((side=="lo" and lo_ok) or (side=="hi" and hi_ok)) then
        if lo_ok and hi_ok then side=to_lo<=to_hi and "lo" or "hi" elseif lo_ok then side="lo" elseif hi_ok then side="hi" else side=nil end
    end
    if not side then return lane end
    sides[nearest.id]=side
    local target=side=="lo" and lo or hi
    ai.puddle_hold={chain=chain,lane=target,side=side,offset=bias,time=ai.time or 0}
    ai.puddle_dodging=true
    local extra=side=="hi" and math.max(0,-bias) or math.max(0,bias)
    return side=="hi" and target+PU.lead*extra or target-PU.lead*extra
end
return M
