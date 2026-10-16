-- Scenario patterns: how a weather scenario unfolds over race progress (0 = start, 1 = end).
-- Every pattern appends keyframes {progress, rung, speed, intensity}: "from this progress on, move toward this rung".
-- Rungs are positions on the profile's ladder, so two consecutive keyframes are neighbours: weather never jumps.
-- All numbers come from foundation/weather.json; all randomness comes from the seeded stream passed in.
local rng=require "game.core.weather.rng"
local data=require "game.content.foundation.weather"
local M={}
local TIMING=data.timing
local function span(r,range) return rng.range(r,range[1],range[2]) end
local function choose(r,weights,ctx,low,high)
    return rng.pick(r,weights,function(id)
        local i=ctx.profile.rung_of[id]
        return i~=nil and (not low or i>=low) and (not high or i<=high)
    end)
end
local function key(ctx,list,progress,rung,speed,intensity)
    local last=list[#list]
    if last and last.rung==rung then last.speed,last.intensity=speed,intensity or 1;return end       -- the same target again only changes the pace
    list[#list+1]={progress=math.min(progress,TIMING.end_margin),rung=rung,state=ctx.profile.rungs[rung].id,speed=speed,intensity=intensity or 1}
end
-- The rung a scenario starts on (the first allowed one of its list; the lowest rung when none is allowed).
function M.start(ctx,weights,low,high)
    local id=choose(ctx.r,weights,ctx,low,high)
    return id and ctx.profile.rung_of[id] or 1
end
function M.hold(ctx,list,at) key(ctx,list,0,at,1) end
-- Cloud cover that drifts between dry rungs a few times: never any precipitation.
function M.wander(ctx,list,at)
    local def,r=ctx.def,ctx.r
    local top=0
    for i,rung in ipairs(ctx.profile.rungs) do if rung.state.kind=="dry" then top=i end end
    key(ctx,list,0,at,1)
    local moves=math.min(math.floor(span(r,def.moves)+.5),ctx.class.max_events+1)
    local gap=math.max(TIMING.min_step_seconds*2/ctx.race_seconds,def.spacing[1])
    local t=span(r,def.first)
    for _=1,moves do
        if t>.9 then break end
        local step=rng.next(r)<.5 and -1 or 1
        if at+step<1 or at+step>top then step=-step end
        at=at+step
        key(ctx,list,t,at,span(r,def.speed))
        t=t+math.max(gap,span(r,def.spacing))
    end
end
-- Dwell times (progress) of the rungs on the way up, at the peak and on the way down. Each is at least one minimum step.
local function dwells(ctx,def,rise_steps,fall_steps)
    local r=ctx.r
    local delta=TIMING.min_step_seconds/ctx.race_seconds
    local length=span(r,def.length)
    local rise_share,hold_share=span(r,def.rise),span(r,def.hold)
    local rise,hold=length*rise_share,length*hold_share
    local fall=length*math.max(.15,1-rise_share-hold_share)
    local climbing=math.max(0,rise_steps-1)
    local falling=math.max(0,fall_steps-1)
    if climbing==0 then hold=hold+rise;rise=0 end
    rise=math.max(rise,climbing*delta);fall=math.max(fall,falling*delta);hold=math.max(hold,delta)
    return rise,hold,fall,climbing,falling,delta
end
-- Weights that give the dry (cloud build-up) steps `lead` of the climb and the precipitation steps the rest.
local function slots(ctx,def,from,peak,total)
    local rungs=ctx.profile.rungs
    local dry,wet=0,0
    for i=from+1,peak-1 do if rungs[i].state.kind=="dry" then dry=dry+1 else wet=wet+1 end end
    local lead=dry>0 and wet>0 and span(ctx.r,def.cloud_lead) or (dry>0 and 1 or 0)
    local out={}
    for i=from+1,peak-1 do
        local share=rungs[i].state.kind=="dry" and (dry>0 and lead/dry or 0) or (wet>0 and (1-lead)/wet or 0)
        out[#out+1]=total*share*(.8+.4*rng.next(ctx.r))
    end
    local sum=0
    for _,v in ipairs(out) do sum=sum+v end
    for i,v in ipairs(out) do out[i]=v*total/math.max(sum,1e-9) end
    return out
end
-- One rise / peak / fall event starting from rung `at`; returns the rung it ends on and the progress it ends at.
function M.event(ctx,list,at,begin,events)
    local def,r,profile=ctx.def,ctx.r,ctx.profile
    local peak=at
    if def.peak and next(def.peak) then
        -- A short race has no room for a five-step front: the climb from the starting state is limited by the race length (data: timing.length_classes).
        local id=ctx.force_peak and profile.rung_of[ctx.force_peak] and ctx.force_peak
            or choose(r,def.peak,ctx,at+1,at+ctx.class.max_climb) or choose(r,def.peak,ctx,at+1)
        peak=id and profile.rung_of[id] or at
    end
    local finish=choose(r,def.finish,ctx,1,peak-1)
    finish=finish and profile.rung_of[finish] or peak
    if rng.next(r)<(def.persist or 0) then finish=peak end
    local speed,intensity=span(r,def.speed),span(r,def.intensity)
    local rise,hold,fall,climbing,falling,delta=dwells(ctx,def,peak-at,peak-finish)
    local steps=slots(ctx,def,at,peak,rise)
    local total=rise+hold+(finish<peak and fall or 0)
    local start=math.max(peak>at and delta or 0,math.min(begin,TIMING.end_margin-total))       -- the first rung is held for at least one minimum step
    local t=start
    for i=at+1,peak do
        key(ctx,list,t,i,speed,intensity)
        if i<peak then t=t+math.max(delta,steps[i-at] or delta) end
    end
    if peak==at then key(ctx,list,t,at,speed,intensity) end
    local peak_at=t
    if finish<peak then
        t=t+hold
        local per=fall/math.max(1,falling)
        for i=peak-1,finish,-1 do
            key(ctx,list,t,i,speed*(.9+.2*rng.next(r)),intensity)
            if i>finish then t=t+math.max(delta,per*(.8+.4*rng.next(r))) end
        end
    end
    events[#events+1]={start=start,peak_at=peak_at,finish_at=t,peak=profile.rungs[peak].id,finish=profile.rungs[finish].id,persists=finish==peak}
    return finish,t
end
return M
