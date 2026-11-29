-- Sprint 3 / AP-07: what a drift really looks like in the kart state (12 AI karts, analytic harness, no engine): slip curve since the start and around the end, tiers, speeds, flicker.
--   python3 tools/validation/run_lua.py tools/vfx_drift_census.lua [SECONDS] [TRACK,TRACK] [DIFFICULTY] [SEED]     (the numbers of docs/engineering/vfx-sprint-3/03-driving-effects.md section 4: 100 s per track). Read-only.
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local args=ARGS or {}
local SECONDS=tonumber(args[1]) or 150
local wanted={};for name in tostring(args[2] or "iron_chorus,razorline_riot,cathedral_of_ash,machine_reign,frostfire_run"):gmatch("[^,]+") do wanted[#wanted+1]=name end
local level,seed=args[3] or "headliner",tonumber(args[4]) or 731
local START_T={0,.05,.1,.2,.3,.5,.8,1.2,2}
local END_T={-.2,-.1,0,.05,.1,.2,.3}
local function slip_of(k) if (k.speed or 0)<3.5 then return 0 end local sx,sz=math.sin(k.yaw),math.cos(k.yaw) return math.abs((k.vx*sz-k.vz*sx)/k.speed) end
local tot={episodes=0,dur={},speed={},tier={},flick=0}
local sum_start,n_start,sum_end,n_end={},{},{},{}
for i=1,#START_T do sum_start[i]=0;n_start[i]=0 end
for i=1,#END_T do sum_end[i]=0;n_end[i]=0 end
local maxslip,slips={},{}
for _,id in ipairs(wanted) do
    local item=catalog.track(id)
    local world=catalog.world(item.world_id).config
    local track=require(item.runtime_module)
    local session=runtime.new(world,track,harness.environment(track),{difficulty=level,seed=seed,telemetry=true})
    manager.start(session.race)
    local dt=1/60
    local hist={}       -- per kart ring of (t, drifting, slip, tier, exit, speed)
    local cur={}        -- per kart open episode
    local last_end={}
    local ticks=0
    while session.race.phase~="finished" and session.race.elapsed<SECONDS and ticks<(SECONDS+30)*60 do
        runtime.step(session,nil,dt,true)
        for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
        ticks=ticks+1
        local t=session.race.elapsed
        for i,k in ipairs(session.karts) do
            local h=hist[i] or {};hist[i]=h
            local s=slip_of(k)
            h[#h+1]={t=t,d=k.drifting and true or false,s=s,tier=k.drift_tier or 0,x=k.drift_exit or 0,v=k.speed}
            if #h>400 then table.remove(h,1) end
            local e=cur[i]
            if k.drifting and not e then
                cur[i]={t0=t,v0=k.speed,tiers=0,series={}}
            end
            e=cur[i]
            if e then
                e.series[#e.series+1]={t=t-e.t0,s=s,d=k.drifting and true or false}
                if (k.drift_tier or 0)>e.tiers then e.tiers=k.drift_tier end
                if k.drifting then
                    if e.t1 and t-e.t1<.35 then tot.flick=tot.flick+1 end
                    e.t1=nil
                elseif not e.t1 then e.t1=t end
            end
            if e and e.t1 and t-e.t1>=.35 then
                -- close episode
                local dur=e.t1-e.t0
                tot.episodes=tot.episodes+1;tot.dur[#tot.dur+1]=dur;tot.speed[#tot.speed+1]=e.v0;tot.tier[#tot.tier+1]=e.tiers
                for j,tt in ipairs(START_T) do for _,p in ipairs(e.series) do if p.t>=tt and p.d then sum_start[j]=sum_start[j]+p.s;n_start[j]=n_start[j]+1;break end end end
                for j,tt in ipairs(END_T) do
                    local target=e.t1+tt
                    for _,p in ipairs(e.series) do if p.t+e.t0>=target then sum_end[j]=sum_end[j]+p.s;n_end[j]=n_end[j]+1;break end end
                end
                local m=0;for _,p in ipairs(e.series) do if p.d and p.s>m then m=p.s end end
                maxslip[#maxslip+1]=m
                last_end[i]=e.t1
                cur[i]=nil
            end
        end
    end
end
table.sort(tot.dur);table.sort(tot.speed);table.sort(maxslip)
local function q(a,f) return a[math.max(1,math.min(#a,math.floor(#a*f+.5)))] or 0 end
print(string.format("episodes %d, flicker restarts (<0.5 s after an end) %d",tot.episodes,tot.flick))
print(string.format("duration s  min %.2f  p25 %.2f  med %.2f  p75 %.2f  max %.2f",tot.dur[1] or 0,q(tot.dur,.25),q(tot.dur,.5),q(tot.dur,.75),tot.dur[#tot.dur] or 0))
print(string.format("start speed  min %.1f  med %.1f  max %.1f",tot.speed[1] or 0,q(tot.speed,.5),tot.speed[#tot.speed] or 0))
print(string.format("max slip in an episode  p10 %.2f  med %.2f  p90 %.2f  max %.2f",q(maxslip,.1),q(maxslip,.5),q(maxslip,.9),maxslip[#maxslip] or 0))
local tiers={[0]=0,0,0,0};for _,t in ipairs(tot.tier) do tiers[t]=(tiers[t] or 0)+1 end
print(string.format("highest tier reached  0:%d 1:%d 2:%d 3:%d",tiers[0],tiers[1],tiers[2],tiers[3]))
for j,tt in ipairs(START_T) do print(string.format("mean slip at %+.2f s after start: %.3f (n=%d)",tt,n_start[j]>0 and sum_start[j]/n_start[j] or 0,n_start[j])) end
for j,tt in ipairs(END_T) do print(string.format("mean slip at %+.2f s around the end: %.3f (n=%d)",tt,n_end[j]>0 and sum_end[j]/n_end[j] or 0,n_end[j])) end
