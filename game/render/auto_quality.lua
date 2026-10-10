-- AUTO quality controller: measures real frame times during racing and moves the quality pressure
-- (resolution first, then distant effects, see quality_presets.pressure) with strong hysteresis.
--   * reacts to sustained slowness only: the last 3 s and the last 1.5 s must both be slow, on three
--     evaluations in a row, so a single hitch or a short burst never lowers anything;
--   * restores quality far more slowly than it sheds it: one step after a quiet 12 s, never faster;
--   * a restore that has to be undone soon afterwards is remembered and blocked with exponential
--     back-off (this prevents 100% / 90% / 100% pumping, also under V-Sync where headroom is invisible);
--     (90 s, 225 s, 560 s, 900 s) and the same applies to raising a whole tier;
--   * a whole tier is dropped only after 10 s of trouble at maximum pressure, and raised only after
--     45 s of flawless frames at zero pressure.
-- Pure Lua: the render script feeds it frame times, tests feed it synthetic ones.
local presets=require "game.render.quality_presets"
local M={}
local WINDOW_FAST,WINDOW_RECENT,WINDOW_QUIET,EVALUATE_EVERY=3,1.5,12,.5
local WARMUP,SETTLE,PROBE=4,2.5,12
local TIER_TROUBLE,TIER_QUIET,TIER_PROBE,CONFIRM=10,45,25,3
local SLOW_FACTOR,SLOW_RATIO,AVG_FACTOR=1.25,.20,1.25
local OUTLIER=.25
local BACKOFF_START,BACKOFF_FACTOR,BACKOFF_MAX=90,2.5,900
local SIZE=4096
local STABLE=90      -- seconds of racing at one level before it is worth remembering
function M.new(q,o)
    o=o or {}
    return {q=q,budget=o.budget or 1/60,ring={},head=0,count=0,clock=0,since_change=0,warmup=WARMUP,settle=0,
        accumulated=0,hits=0,trouble=0,outliers=0,changes=0,undo={},undo_until={},
        tier_back_off=BACKOFF_START,tier_blocked_until=0,enabled=true,tier_clock=0,remembered=nil}
end
-- Frame-time budget for a target frame rate (60 FPS primary; a lower frame cap lowers the target).
function M.target(s,fps) s.budget=1/math.max(20,math.min(60,fps or 60)) end
-- Start of a race context: drop stale samples and skip loading hitches. Learned back-off survives.
function M.begin(s)
    s.head,s.count,s.accumulated,s.hits,s.trouble=0,0,0,0,0
    s.since_change,s.warmup,s.settle,s.last_improve,s.last_tier_up=0,WARMUP,0,nil,nil
end
local function clear_window(s) s.head,s.count,s.accumulated,s.hits=0,0,0,0 end
-- Statistics over the newest `seconds` of samples.
local function window(s,seconds)
    local slow,total,n,worst=0,0,0,{}
    local limit=s.budget*SLOW_FACTOR
    for i=0,s.count-1 do
        local dt=s.ring[(s.head-1-i)%SIZE+1]
        total=total+dt;n=n+1;worst[n]=dt
        if dt>limit then slow=slow+1 end
        if total>=seconds then break end
    end
    if n==0 then return {n=0,slow_ratio=0,average=0,p95=0,seconds=0} end
    table.sort(worst)
    return {n=n,slow_ratio=slow/n,average=total/n,p95=worst[math.max(1,math.ceil(n*.95))],seconds=total}
end
local function change(s,event)
    s.changes=s.changes+1;s.since_change=0;s.warmup=0;s.settle=SETTLE
    s.trouble=0;clear_window(s)
    return event
end
local function back_off(s,key)
    local n=s.undo[key] or 0
    s.undo[key]=n+1
    s.undo_until[key]=s.clock+math.min(BACKOFF_MAX,BACKOFF_START*BACKOFF_FACTOR^n)
end
local function loaded(s,w,seconds)
    return w.n>=4 and w.seconds>=seconds*.8 and (w.slow_ratio>=SLOW_RATIO or w.average>s.budget*AVG_FACTOR)
end
local function tier_probe_failed(s)
    if s.last_tier_up and s.since_change<=TIER_PROBE then
        s.tier_back_off=math.min(BACKOFF_MAX*2,s.tier_back_off*BACKOFF_FACTOR)
        s.tier_blocked_until=s.clock+s.tier_back_off
    end
    s.last_tier_up=nil
end
function M.sample(s,dt)
    if not s.enabled or dt<=0 then return nil end
    if dt>OUTLIER then -- alt-tab, loading or capture hitch: never a verdict, unless it never stops (a very slow device)
        s.outliers=s.outliers+1;s.streak=(s.streak or 0)+1
        if s.streak<8 then return nil end
        dt=OUTLIER
    else s.streak=0 end
    s.clock=s.clock+dt;s.since_change=s.since_change+dt;s.tier_clock=s.tier_clock+dt
    if s.warmup>0 then s.warmup=s.warmup-dt;return nil end
    if s.settle>0 then s.settle=s.settle-dt;return nil end
    s.head=s.head%SIZE+1;s.ring[s.head]=dt;s.count=math.min(SIZE,s.count+1)
    s.accumulated=s.accumulated+dt
    if s.accumulated<EVALUATE_EVERY then return nil end
    s.accumulated=0
    local q=s.q
    if q.auto() and s.tier_clock>=STABLE and s.remembered~=q.base_tier() then
        s.remembered=q.base_tier()
        return {kind="stable",tier=q.base_tier()}
    end
    local pressure,max=q.pressure(),q.max_pressure()
    if loaded(s,window(s,WINDOW_FAST),WINDOW_FAST) and loaded(s,window(s,WINDOW_RECENT),WINDOW_RECENT) then
        s.hits=s.hits+1
        if s.hits<CONFIRM then return nil end
        if pressure<max then
            if s.last_improve and s.since_change<=PROBE then back_off(s,s.last_improve) end
            s.last_improve=nil;tier_probe_failed(s)
            q.set_pressure(pressure+1)
            return change(s,{kind="pressure",from=pressure,to=pressure+1})
        end
        s.trouble=s.trouble+EVALUATE_EVERY
        local top=q.tier_index(q.base_tier())
        if q.auto() and s.trouble>=TIER_TROUBLE and top>presets.AUTO_FIRST then
            tier_probe_failed(s)
            local from=q.base_tier();q.set_auto_tier(q.tier_name(top-1));s.tier_clock=0
            return change(s,{kind="tier",from=from,to=q.base_tier()})
        end
        return nil
    end
    s.hits,s.trouble=0,0
    local quiet=window(s,WINDOW_QUIET)
    local calm=quiet.seconds>=WINDOW_QUIET*.95 and quiet.slow_ratio<=.01
    if pressure>0 and calm and s.since_change>=WINDOW_QUIET and (s.undo_until[pressure-1] or 0)<=s.clock then
        s.last_improve=pressure-1
        q.set_pressure(pressure-1)
        return change(s,{kind="pressure",from=pressure,to=pressure-1})
    end
    if pressure==0 and q.auto() and calm and s.since_change>=TIER_QUIET and s.clock>=s.tier_blocked_until then
        local top=q.tier_index(q.base_tier())
        if top<presets.AUTO_LAST then
            local from=q.base_tier();q.set_auto_tier(q.tier_name(top+1));s.last_tier_up=true;s.tier_clock=0
            return change(s,{kind="tier",from=from,to=q.base_tier()})
        end
    end
end
function M.snapshot(s)
    local w=window(s,WINDOW_FAST)
    return {average_ms=w.average*1000,p95_ms=w.p95*1000,slow_ratio=w.slow_ratio,outliers=s.outliers,changes=s.changes,
        pressure=s.q.pressure(),tier=s.q.base_tier(),samples=w.n}
end
return M
