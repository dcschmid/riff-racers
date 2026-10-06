local audio=require "game.core.audio.service"
local M={}
local function smooth(a,b,dt,tau) return a+(b-a)*(1-math.exp(-dt/tau)) end
function M.spatial(player,position,radius)
    local dx,dz=position.x-player.x,position.z-player.z
    local d=math.sqrt(dx*dx+dz*dz)
    local gain=(1-math.min(1,d/radius))^2
    return gain,(dx*math.cos(player.yaw)-dz*math.sin(player.yaw))/math.max(8,d)
end
function M.new(session)
    local config=session.world.audio or {}
    local state={config=config,layers={},emitters={},time=0,next_accent=8,seed=71,zone="pit",target={},nearest={}}
    for _,rule in ipairs(config.emitters or {}) do
        for _,landmark in ipairs(session.track.landmarks or {}) do
            if landmark.id:sub(1,#rule.prefix)==rule.prefix then
                state.emitters[#state.emitters+1]={rule=rule,position=landmark.position,gain=0}
            end
        end
    end
    return state
end
function M.step(state,session,dt)
    local config=state.config;state.time=state.time+dt
    local zone=session.zone[1];state.zone=zone and session.track.art_zones[zone].id or "pit"
    local target=state.target;for id in pairs(target) do target[id]=nil end
    for id,g in pairs(config.global_layers or {}) do target[id]=g end
    local count=session.mode=="coop" and 2 or 1
    for player=1,count do
        local z=session.zone[player];local name=z and session.track.art_zones[z].id or "pit"
        for id,g in pairs((config.zones or {})[name] or {}) do target[id]=(target[id] or 0)+g/count end
    end
    for id in pairs(target) do state.layers[id]=state.layers[id] or {gain=0} end
    for id,layer in pairs(state.layers) do
        layer.gain=smooth(layer.gain,target[id] or 0,dt,config.fade_seconds or .75)
        if layer.gain>.008 then
            layer.handle=audio.start_loop(id,layer) or layer.handle
            audio.set_loop_gain(layer.handle,layer.gain)
        else audio.stop_loop(layer.handle);layer.handle=nil end
    end
    local p=session.karts[1];local nearest=state.nearest
    for _,e in ipairs(state.emitters) do
        local gain,pan=M.spatial(p,e.position,e.rule.radius)
        if count==2 then local g,b=M.spatial(session.karts[2],e.position,e.rule.radius);pan=(pan*gain+b*g)/math.max(.001,gain+g);gain=(gain+g)/2 end
        e.target,e.pan=gain*e.rule.gain,pan
        nearest[_]=e
    end
    table.sort(nearest,function(a,b) return a.target>b.target end)
    for n,e in ipairs(nearest) do
        e.gain=smooth(e.gain,n<=2 and e.target or 0,dt,.3)
        if e.gain>.01 then
            e.handle=audio.start_loop(e.rule.sound,e) or e.handle
            audio.set_loop_gain(e.handle,e.gain);audio.set_loop_pan(e.handle,e.pan)
        else audio.stop_loop(e.handle);e.handle=nil end
    end
    if state.time>=state.next_accent then
        state.seed=(state.seed*48271)%2147483647
        local cues=(config.accents or {})[state.zone]
        if cues then audio.play_world(cues[state.seed%#cues+1],{gain=.65,pan=(state.seed%100/100-.5)*.8}) end
        state.next_accent=state.time+6+state.seed%600/100
    end
end
return M
