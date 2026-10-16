-- Repeatable full-field tuning using the project's existing analytic/Bullet stand-in.
-- Run: python3 tools/validation/run_lua.py tests/competitive_report.lua [track] [difficulty] [seed]
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local telemetry=require "game.core.race.telemetry"
local events=require "game.core.audio.events"
local args=ARGS or {}
-- Optional bounded racecraft diagnostics; no production controller hooks/logging.
local craft={}
if args[5]=="racecraft" then
    local traffic=require "game.core.ai.traffic"
    local original=traffic.think
    traffic.think=function(ai,kart,track,node,p,time,ideal,curve)
        local passing=ai.state=="OVERTAKE"
        local other
        if passing then for n=1,ai.near_count do if ai.near[n].id==ai.target then other=ai.near[n];break end end end
        local timeout=passing and time>ai.commit_until+require("game.content.foundation.ai").pass_timeout
          local aborted=ai.stats.passes_aborted or 0
          original(ai,kart,track,node,p,time,ideal,curve)
          if passing and (ai.stats.passes_aborted or 0)>aborted then
            local reason=not other and "lost_target" or timeout and "timeout" or ai.jump_approach and "jump" or other.closing<-.8 and other.forward>4 and "lost_advantage" or "occupied_or_narrow"
            local row=craft[ai.id] or {};craft[ai.id]=row;row[reason]=(row[reason] or 0)+1
        end
    end
end
local ids={"iron_chorus","razorline_riot","machine_reign","frostfire_run","cathedral_of_ash"}
local modes={"warm_up","headliner","legendary_set"}
for _,id in ipairs(args[1] and {args[1]} or ids) do
    local item=catalog.track(id)
    local world=catalog.world(item.world_id).config
    for _,mode in ipairs(args[2] and {args[2]} or modes) do
        local track=require(item.runtime_module)
        local session=runtime.new(world,track,harness.environment(track),{difficulty=mode,seed=tonumber(args[3]) or 731,telemetry=true})
        if args[4] then session.track.laps=tonumber(args[4]) end -- bounded tuning run, never a production race format
        if args[5]=="solo" or args[5]=="routes" or args[5]=="main" then
            for i=2,#session.karts do session.race.drivers[i].finished=true;session.karts[i].x=2000+i*20;session.karts[i].z=2000 end
        end
        if args[5]=="routes" or args[5]=="main" then
            for lap=0,session.track.laps-1 do for _,r in ipairs(session.track.shortcuts or {}) do session.ai[1].plan[r.id..":"..lap]=args[5]=="routes" end end
        end
        if args[5] then
            for _,name in ipairs({"special_route_enter","special_route_complete","special_route_failed","recovery","jump","land"}) do
                events.on(session.bus,name,function(data)
                    local id=tonumber(args[6]) or 1
                    if data.driver_id==id then local k=session.karts[id];print(string.format("TRACE %s route=%s reason=%s t=%.2f node=%d speed=%.2f x=%.2f z=%.2f y=%.2f",name,data.route_id or "none",data.reason or "none",session.race.elapsed,session.race.drivers[id].node,k.speed,k.x,k.z,k.y)) end
                end)
            end
        end
        manager.start(session.race)
        local began=os.clock()
        for tick=1,session.track.laps*130*60 do
            runtime.step(session,nil,1/60,true)
            for i,k in ipairs(session.karts) do
                harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i)
            end
            if session.race.phase=="finished" then break end
        end
        print(string.format("FIELD track=%s difficulty=%s finished=%s elapsed=%.2f cpu=%.2f",id,mode,tostring(session.race.phase=="finished"),session.race.elapsed,os.clock()-began))
        telemetry.report(session)
          if args[5]=="racecraft" then for i,row in pairs(craft) do
              local reasons={};for name,n in pairs(row) do reasons[#reasons+1]=name.."="..n end;table.sort(reasons)
              print("RACECRAFT id="..i.." "..table.concat(reasons," "))
          end end
        for i,d in ipairs(session.race.drivers) do
            local laps={};for _,v in ipairs(d.lap_times) do laps[#laps+1]=string.format("%.2f",v) end
            print("LAPS id="..i.." values="..table.concat(laps,",").." node="..d.node.." next="..d.next_gate)
        end
        assert(session.race.phase=="finished","field failed to finish: "..id.." "..mode)
    end
end
