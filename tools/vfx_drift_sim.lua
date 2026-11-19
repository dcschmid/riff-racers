-- Sprint 3 / AP-07: how the drift smoke appears and runs out, old logic against new, on real drifts. A headless AI race (analytic harness, 12 karts) feeds the SAME kart states to the tyre
-- logic of a base commit and to the current game/core/racers/tyres.lua; the vertex program of game/render/wx_smoke.vp is re-computed on the CPU for the rear pair of every kart
-- (2 wheels x 40 puffs with fixed random numbers: age, existence threshold, alpha), the old one from the smoke of the moment, the new one from the trail of the moment of emission.
-- What a viewer sees of it is the summed alpha W of the puffs (the density of the cloud) and how far back along the trail the farthest visible puff is (the reach). Read-only.
--   python3 tools/validation/run_lua.py tools/vfx_drift_sim.lua [SECONDS] [TRACK,TRACK] [BASE_REF] [DIFFICULTY] [SEED]
-- BASE_REF = the commit whose tyres.lua is the "old" logic (default cd2cbc5: the last commit before AP-07). Output: one `EP` line per drift, a summary per track, and for the
-- grid of the whole run the cost counters. The vertex shader is NOT run: this is the same arithmetic on the CPU, the image evidence is in the doc.
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local new_tyres=require "game.core.racers.tyres"
local args=ARGS or {}
local SECONDS=tonumber(args[1]) or 100
local wanted={};for name in tostring(args[2] or "iron_chorus,razorline_riot,cathedral_of_ash,machine_reign,frostfire_run"):gmatch("[^,]+") do wanted[#wanted+1]=name end
local base_ref=args[3] or "cd2cbc5"
local level,seed=args[4] or "headliner",tonumber(args[5]) or 731
local pipe=assert(io.popen("git show "..base_ref..":game/core/racers/tyres.lua 2>/dev/null"))
local source=pipe:read("a");pipe:close()
assert(#source>1000,"cannot read tyres.lua of "..base_ref)
local old_tyres=assert(load(source,"old_tyres"))()
local DT=1/60
-- the particles of one kart's rear pair: r1 phase, r2 life, r3 existence threshold, r5 layer (the mesh draws them uniformly from [0,1])
local PUFFS={}
do
    local s=20261020
    local function rnd() s=(s*1103515245+12345)%2147483648 return s/2147483648 end
    for i=1,80 do PUFFS[i]={r1=rnd(),r2=rnd(),r3=rnd(),r5=rnd()} end
end
local function smoothstep(a,b,x) local t=(x-a)/(b-a) t=t<0 and 0 or t>1 and 1 or t return t*t*(3-2*t) end
local function mix(a,b,t) return a+(b-a)*t end
-- the vertex program for one puff: its existence (power) and alpha; returns the summed alpha and the farthest visible puff (m behind the wheel)
local function cloud(time,speed,power_at)
    local w,reach=0,0
    for i=1,80 do
        local p=PUFFS[i]
        local life=mix(.9,1.7,p.r2)
        local age=((time/life+p.r1)%1)*life
        local power=power_at(age)
        local exist=smoothstep(p.r3*.9,p.r3*.9+.14,power)
        if exist>=.01 then
            local k=math.min(1,age/life)
            local alpha=(1-k)^1.4*smoothstep(0,.07,k)*mix(.42,.66,power)*exist
            w=w+alpha
            if exist>.5 and alpha>.02 then local d=age*speed*.8;if d>reach then reach=d end end
        end
    end
    return w,reach
end
local function trail_power(samples)
    return function(age)
        local u=math.min(age*4,6.999)
        local j=math.floor(u)
        return mix(samples[j+1],samples[j+2],u-j)
    end
end
local function flat_power(value) return function() return value end end

local all={}
local function q(a,f) table.sort(a) return a[math.max(1,math.min(#a,math.floor(#a*f+.5)))] or 0 end
local function mean(a) local s=0 for _,v in ipairs(a) do s=s+v end return #a>0 and s/#a or 0 end
local summary_names={"start dW old","start dW new","W(+0.1)/W(+1.2) old","W(+0.1)/W(+1.2) new","W(+0.3)/W(+1.2) old","W(+0.3)/W(+1.2) new","reach +0.1 s old m","reach +0.1 s new m","W(+1.2) old","W(+1.2) new",
    "end dW old","end dW new","W(+0.2 s after end)/W(end) old","W(+0.2 s after end)/W(end) new","W(+0.5 s after end)/W(end) old","W(+0.5 s after end)/W(end) new","W(+1.0 s after end)/W(end) old","W(+1.0 s after end)/W(end) new"}
for _,id in ipairs(wanted) do
    local item=catalog.track(id)
    local world=catalog.world(item.world_id).config
    local track=require(item.runtime_module)
    local session=runtime.new(world,track,harness.environment(track),{difficulty=level,seed=seed,telemetry=true})
    manager.start(session.race)
    local n=#session.karts
    local old,new,series={}, {}, {}
    for i=1,n do old[i]=old_tyres.new();new[i]=new_tyres.new();series[i]={drift={},wo={},wn={},ro={},rn={},po={},pn={},hd={}} end
    local ticks=0
    local cost_peak,cost_active=0,0
    local tot_old,tot_new={}, {}            -- per tick: the summed alpha of the rear clouds of all karts (the fill the GPU has to blend), old and new
    local hist_new,hist_old,hist_drift={}, {}, {}      -- ticks by the number of karts with smoke in the trail (new), with smoke now (old), drifting
    for c=0,12 do hist_new[c],hist_old[c],hist_drift[c]=0,0,0 end
    while session.race.phase~="finished" and session.race.elapsed<SECONDS and ticks<(SECONDS+30)*60 do
        runtime.step(session,nil,DT,true)
        for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
        ticks=ticks+1
        local t=session.race.elapsed
        local drifting_now,smoking_old,drifting_btn=0,0,0
        local sum_o,sum_n=0,0
        for i,k in ipairs(session.karts) do
            old_tyres.step(old[i],k,DT,1);new_tyres.step(new[i],k,DT,1)
            local s=series[i]
            s.drift[ticks]=k.drifting and true or false
            local speed=k.speed or 0
            local wo,ro=cloud(t,speed,flat_power(old[i].smoke_rear))
            local wn,rn=cloud(t,speed,trail_power(new[i].trail_rear))
            s.wo[ticks],s.wn[ticks],s.ro[ticks],s.rn[ticks]=wo,wn,ro,rn
            sum_o,sum_n=sum_o+wo,sum_n+wn
            s.po[ticks],s.pn[ticks],s.hd[ticks]=old[i].smoke_rear,new[i].trail_peak,old[i].hard       -- the smoke there already was before a drift (a hard brake before the bend)
            if new[i].trail_peak>.01 then drifting_now=drifting_now+1 end
            if old[i].smoke_rear>.01 or old[i].smoke_front>.01 then smoking_old=smoking_old+1 end
            if k.drifting then drifting_btn=drifting_btn+1 end
        end
        tot_old[#tot_old+1],tot_new[#tot_new+1]=sum_o,sum_n
        hist_new[drifting_now]=hist_new[drifting_now]+1;hist_old[smoking_old]=hist_old[smoking_old]+1;hist_drift[drifting_btn]=hist_drift[drifting_btn]+1
        if drifting_now>cost_peak then cost_peak=drifting_now end
        if drifting_now>0 then cost_active=cost_active+1 end
    end
    -- episodes: a drift is merged over gaps shorter than .35 s (the census' flicker)
    local rec={};for _,name in ipairs(summary_names) do rec[name]={} end
    local episodes=0
    for i=1,n do
        local s=series[i]
        local idx=1
        while idx<=ticks do
            if s.drift[idx] then
                local first,last=idx,idx
                local j=idx
                while j<=ticks and (j-last)*DT<.35 do if s.drift[j] then last=j end j=j+1 end
                idx=last+1
                local dur=(last-first)*DT
                episodes=episodes+1
                local function at(a,sec) local x=a[first+math.floor(sec/DT+.5)] return x end
                local function dmax(a,from,to) local m=0 for f=first+math.floor(from/DT),math.min(ticks,first+math.floor(to/DT)) do local d=math.abs((a[f] or 0)-(a[f-1] or 0)) if d>m then m=d end end return m end
                local lineparts={string.format("EP %s kart %d t=%.1f dur=%.2f",id,i,first*DT,dur)}
                -- the start is judged on drifts that begin from clean tyres: no smoke of a brake still in the air (old smoke below .03, new trail below .03 a tenth of a second before)
                local clean=first>7 and s.po[first-6]<.03 and s.pn[first-6]<.03
                if clean and dur>=1.4 and first+math.floor(1.3/DT)<=ticks then
                    local wo12,wn12=at(s.wo,1.2),at(s.wn,1.2)
                    if wo12>.3 and wn12>.3 then
                        table.insert(rec["start dW old"],dmax(s.wo,0,.6));table.insert(rec["start dW new"],dmax(s.wn,0,.6))
                        table.insert(rec["W(+0.1)/W(+1.2) old"],at(s.wo,.1)/wo12);table.insert(rec["W(+0.1)/W(+1.2) new"],at(s.wn,.1)/wn12)
                        table.insert(rec["W(+0.3)/W(+1.2) old"],at(s.wo,.3)/wo12);table.insert(rec["W(+0.3)/W(+1.2) new"],at(s.wn,.3)/wn12)
                        table.insert(rec["reach +0.1 s old m"],at(s.ro,.1));table.insert(rec["reach +0.1 s new m"],at(s.rn,.1))
                        table.insert(rec["W(+1.2) old"],wo12);table.insert(rec["W(+1.2) new"],wn12)
                        lineparts[#lineparts+1]=string.format("start dW %.2f/%.2f  W(+.1)/W(+1.2) %.2f/%.2f  reach(+.1) %.1f/%.1f m",dmax(s.wo,0,.6),dmax(s.wn,0,.6),at(s.wo,.1)/wo12,at(s.wn,.1)/wn12,at(s.ro,.1),at(s.rn,.1))
                    end
                end
                -- the end is judged on drifts that are followed by nothing else that smokes (no new drift, no locked brake within the next second)
                local quiet_after=true
                for f=last+1,math.min(ticks,last+math.floor(1.05/DT)) do if s.drift[f] or s.hd[f] then quiet_after=false break end end
                if quiet_after and dur>=.8 and last+math.floor(1.05/DT)<=ticks then
                    local function rel(a,sec) local ref=a[last];if ref<.3 then return nil end return a[last+math.floor(sec/DT+.5)]/ref end
                    local o2,n2,o5,n5,o10,n10=rel(s.wo,.2),rel(s.wn,.2),rel(s.wo,.5),rel(s.wn,.5),rel(s.wo,1),rel(s.wn,1)
                    if o2 and n2 then
                        local function dm(a) local m=0 for f=last,last+math.floor(1.0/DT) do local d=math.abs((a[f+1] or 0)-(a[f] or 0)) if d>m then m=d end end return m end
                        table.insert(rec["end dW old"],dm(s.wo));table.insert(rec["end dW new"],dm(s.wn))
                        table.insert(rec["W(+0.2 s after end)/W(end) old"],o2);table.insert(rec["W(+0.2 s after end)/W(end) new"],n2)
                        table.insert(rec["W(+0.5 s after end)/W(end) old"],o5);table.insert(rec["W(+0.5 s after end)/W(end) new"],n5)
                        table.insert(rec["W(+1.0 s after end)/W(end) old"],o10);table.insert(rec["W(+1.0 s after end)/W(end) new"],n10)
                        lineparts[#lineparts+1]=string.format("end dW %.2f/%.2f  W(+.2)/W(end) %.2f/%.2f  W(+.5) %.2f/%.2f",dm(s.wo),dm(s.wn),o2,n2,o5,n5)
                    end
                end
                if #lineparts>1 then print(table.concat(lineparts,"  ")) end
            else idx=idx+1 end
        end
    end
    local function stats(h) local total,sum,mx=0,0,0 for c=0,12 do total=total+h[c];sum=sum+c*h[c];if h[c]>0 then mx=c end end local acc,p95=0,0 for c=0,12 do acc=acc+h[c];if acc>=.95*total then p95=c break end end return sum/total,p95,mx end
    local mn,pn,xn=stats(hist_new);local mo,po,xo=stats(hist_old);local md,pd,xd=stats(hist_drift)
    print(string.format("SCALE %s | karts with smoke in the trail (new) mean %.2f p95 %d max %d | smoking now (old) mean %.2f p95 %d max %d | drift button held mean %.2f p95 %d max %d",id,mn,pn,xn,mo,po,xo,md,pd,xd))
    print(string.format("FILL %s | summed alpha of all rear clouds per tick: old mean %.2f p95 %.2f max %.2f | new mean %.2f p95 %.2f max %.2f",id,mean(tot_old),q(tot_old,.95),q(tot_old,1),mean(tot_new),q(tot_new,.95),q(tot_new,1)))
    print(string.format("== %s: %.0f s, %d karts, %d drifts; most karts with smoke in the trail at once: %d; ticks with any smoke: %d of %d",id,session.race.elapsed,n,episodes,cost_peak,cost_active,ticks))
    for _,name in ipairs(summary_names) do
        local a=rec[name]
        print(string.format("SUM %s | %-34s n=%-3d mean %.3f  median %.3f  p90 %.3f",id,name,#a,mean(a),q(a,.5),q(a,.9)))
        for _,v in ipairs(a) do table.insert((all[name] or (function() all[name]={} return all[name] end)()),v) end
    end
end
print("== ALL TRACKS")
for _,name in ipairs(summary_names) do
    local a=all[name] or {}
    print(string.format("ALL | %-34s n=%-3d mean %.3f  median %.3f  p90 %.3f",name,#a,mean(a),q(a,.5),q(a,.9)))
end
