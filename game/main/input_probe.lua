-- Optional engine integration telemetry; never enabled in ordinary gameplay.
local M={}
function M.new() return {accelerated=false,charged=false} end
function M.step(probe,session,controls,dt,life)
    if session.race.paused and life then
        if not probe.frozen then
            probe.frozen={}
            for _,item in ipairs(life.objects) do
                local a=item.native
                if a and a.target then
                    probe.frozen[#probe.frozen+1]={target=a.target,property=a.property,value=go.get(a.target,a.property)}
                end
            end
        else
            for _,saved in ipairs(probe.frozen) do
                local value=go.get(saved.target,saved.property)
                local delta=type(value)=="number" and math.abs(value-saved.value) or vmath.length(value-saved.value)
                assert(delta<.00001,"Paused native scenery moved")
            end
            if not probe.pause_verified then probe.pause_verified=true;print("INPUT_PROBE_WORLD_PAUSE") end
        end
    else probe.frozen=nil end
    local k=session.karts[1]
    if (probe.last_charge or 0)>.5 and k.charge==0 then
        print("INPUT_CHARGE_DROP",k.surface,k.drifting,k.speed,controls.drift,k.x,k.z)
    end
    probe.last_charge=k.charge
    probe.time=(probe.time or 0)+dt
    if probe.time>.25 and controls.drift then
        probe.time=0
        print("INPUT_DRIFT_TRACE",k.speed,k.grounded,k.charge,controls.steer,session.race.phase)
    end
    if not probe.accelerated and k.speed>10 then
        -- Isolate charged keyboard drift from grid traffic/barriers on slow probe hosts.
        -- Opt-in test placement uses real road/Bullet/controller, no handling overrides.
        local node=tonumber(require("game.core.build_info").dev_config("racing.input_probe_node","0")) or 0
        if node>0 then
            local spawn=require("game.core.track.query").spawn(session.track,node,0)
            k.x,k.y,k.z,k.yaw=spawn.x,spawn.y,spawn.z,spawn.yaw
            k.vx,k.vz=math.sin(spawn.yaw)*k.speed,math.cos(spawn.yaw)*k.speed
            print("INPUT_PROBE_CLEAR_STRAIGHT "..node)
        end
        probe.accelerated=true; print('INPUT_PROBE_ACCELERATED')
    end
    if not probe.drift_started and k.drifting then
        probe.drift_started=true; print('INPUT_PROBE_DRIFT_STARTED')
    end
    if not probe.charged and k.drifting and k.charge>.65 then
        probe.charged=true; print('INPUT_PROBE_DRIFT_CHARGED')
    end
end
return M
