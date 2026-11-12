-- Development only (Sprint 6, racing.devtools=1 and racing.devtools_perf=1): wall-clock frame-time sampler. It reads the clock once per frame and prints
-- one `RR_PERF {json}` line per window (frames, average, p50/p95/p99/max in milliseconds, effective fps), so a recording, a debugger or a scene can be
-- compared by the numbers the player's frame loop really had. No allocation per frame after the first window; nothing here touches game state.
local M={}
M.WINDOW=5
local function percentile(sorted,fraction) return sorted[math.max(1,math.min(#sorted,math.ceil(#sorted*fraction)))] end
local function ms(v) return math.floor(v*100000+.5)/100 end
function M.new(clock,log,extra)
    return {clock=clock,log=log,extra=extra,samples={},n=0,last=nil,window_start=clock(),windows=0}
end
function M.step(p)
    local now=p.clock()
    if p.last then p.n=p.n+1;p.samples[p.n]=now-p.last end
    p.last=now
    if now-p.window_start<M.WINDOW or p.n<2 then return end
    local sorted={}
    local total=0
    for i=1,p.n do sorted[i]=p.samples[i];total=total+p.samples[i] end
    table.sort(sorted)
    p.windows=p.windows+1
    local fields=string.format('"window":%d,"frames":%d,"span_s":%.2f,"avg_ms":%s,"p50_ms":%s,"p95_ms":%s,"p99_ms":%s,"max_ms":%s,"fps":%.2f,"w":%.3f',
        p.windows,p.n,now-p.window_start,ms(total/p.n),ms(percentile(sorted,.5)),ms(percentile(sorted,.95)),ms(percentile(sorted,.99)),ms(sorted[#sorted]),p.n/total,now)
    local extra=p.extra and p.extra() or ""
    p.log("RR_PERF {"..fields..(extra~="" and ","..extra or "").."}")
    p.n=0;p.window_start=now
end
return M
