-- How a driver answers a wet or snowy road. There is no separate weather personality: everything is derived from the traits a
-- driver already has (risk tolerance, aggression, consistency, cornering / drift skill, mistake resistance) by the formulas in
-- foundation/weather.json "ai", so a new driver gets a sensible response from the same data that drives its dry racing.
--
-- The response only changes what a driver DECIDES (how fast into a corner, how early to brake, how wide to drift, how hard to
-- attack, how often to slip up). It never touches the physics: every kart gets the identical road (gameplay.lua), and an AI driver
-- gets no grip bonus, no weather immunity and no traction aid. The difficulty only decides how well the weather is read.
local data=require "game.content.foundation.weather"
local A=data.ai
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
        severe_gain=X.severe_gain*math.max(0,boldness-X.severe_pivot)}
end
local function neutral(wx)
    wx.dry=true;wx.severity=0;wx.cruise_scale=1;wx.speed_scale=1;wx.grip_ratio=1;wx.margin_scale=1;wx.brake_factor=1;wx.brake_buffer=0
    wx.drift_band=1;wx.drift_entry=1;wx.smoothing=1;wx.authority=1;wx.pass_scale=1;wx.clearance_add=0
    wx.mistake_scale=1;wx.severe_scale=1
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
    local perceived=1-(1-g.grip)*r.trust
    wx.grip_ratio=perceived/g.grip
    wx.brake_factor=1-(1-g.brake)*r.trust
    wx.margin_scale=1-r.margin*s
    wx.cruise_scale=1-r.cruise*s
    wx.speed_scale=math.sqrt(perceived)         -- the authored approach speeds of technical nodes and routes were calibrated on dry asphalt: a corner is taken at about sqrt(grip)
    wx.brake_buffer=r.brake_buffer*s
    local D,S,P=A.drift,A.steer,A.pass
    -- Drifting on a slippery road: the cautious drift less (a narrower band of corners, a firmer steering input to start one); the drift-minded
    -- get only a sliver more room. A drift is a speed gain in this game, so the weather must not hand it out: their edge is how they drift, not how often.
    local more,less=math.max(0,r.drift_bias),math.max(0,-r.drift_bias)
    wx.drift_band=math.max(.3,1+s*(more*D.more-less*D.less))
    wx.drift_entry=1+s*less*D.entry
    wx.smoothing=1-s*r.steer_calm*S.smoothing
    wx.authority=1-s*r.steer_calm*S.authority
    wx.pass_scale=clamp(1+s*P.gain*(r.boldness-P.pivot)*2,.4,1.6)
    wx.clearance_add=s*P.clearance*(1-r.boldness)
    wx.mistake_scale=1+s*r.mistake_gain
    wx.severe_scale=1+s*r.severe_gain
    return wx
end
return M
