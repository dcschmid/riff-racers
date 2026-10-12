local native=require "game.core.environment.native_animation"
local motion=require "game.core.environment.motion"
local presentation=require "game.core.audio.presentation"
local gimmicks=require "game.core.track.gimmicks"
local fx=require "game.core.environment.fx"
local quality=require "game.render.quality"
local M={}
local function rotation(axis,angle)
    if axis=="x" then return vmath.quat_rotation_x(angle) end
    if axis=="z" then return vmath.quat_rotation_z(angle) end
    return vmath.quat_rotation_y(angle)
end
-- Entries the quality settings may thin out or slow down; gameplay machines (presses, gates, lamps) are never touched.
local FIRE={["flame-big"]=true,["flame-core"]=true,["flame-riot"]=true,["flame-riot-core"]=true,["ember-riot"]=true}
-- Decorative machinery (gears, fans, manipulator arms): the quality tier's `deco` share of them runs, the rest stays out of view.
local DECO={["gear-wheel"]=true,["fan-rotor"]=true,["robot-arm"]=true}
function M.class(asset)
    if FIRE[asset] then return "fire" end
    if DECO[asset] then return "deco" end
    if asset and asset:find("^tf%-bolt") then return "storm" end
    if asset and asset:find("^crowd%-") then return "crowd" end
end
function M.new(config,fog,weather)
    local state={objects={},time=0,fx=fx.new(config,nil,weather)}
    for _,entry in ipairs(config or {}) do
        local p=entry.position
        local base=vmath.quat_rotation_y(entry.yaw or 0)
        local id=factory.create(entry.factory,vmath.vector3(p[1],p[2],p[3]),base)
        local model=msg.url(nil,id,"model")
        if not entry.sky then go.set(model,"fog_color",fog) end
        local item={id=id,model=model,config=entry,base=base,class=M.class(entry.asset),rank=((p[1]*7.13+p[3]*3.71)%1)}
        local c=entry.environment_animation
        if c and native.types[c.type] and sys.get_config_string("racing.native_animation","1")=="1" then
            item.native={running=false}
            if c.type=="rotate" or c.type=="sweep" then
                item.pivot=factory.create("#animation_pivot_factory",vmath.vector3(p[1],p[2],p[3]),base)
                go.set_parent(id,item.pivot,false)
                go.set_position(vmath.vector3(),id);go.set_rotation(vmath.quat(),id)
            end
        end
        state.objects[#state.objects+1]=item
    end
    return state
end
function M.reset(state)
    state.time=0
    fx.reset(state.fx)
    for _,item in ipairs(state.objects) do item.angle=nil;native.reset(item) end
end
function M.step(state,session,dt)
    local paused=session.race.paused
    if not paused then state.time=state.time+dt end
    fx.step(state.fx,session,dt)
    local energy,solo,pulse,beat=presentation.values(session)
    local q=quality.current()
    local focus=session.karts[1]
    -- Crowd animation runs at the quality's update rate (a beat of the crowd needs no more than 30 Hz).
    state.crowd_clock=(state.crowd_clock or 0)+dt
    local crowd_due=state.crowd_clock>=1/q.crowd_rate
    if crowd_due then state.crowd_clock=0 end
    local reach=(280*q.prop_distance)^2
    for _,item in ipairs(state.objects) do
        local entry=item.config; local p=entry.position; local c=entry.environment_animation
        local skip=false
        if item.class then
            local dx,dz=p[1]-focus.x,p[3]-focus.z
            local density=item.class=="crowd" and q.crowd or item.class=="deco" and (q.deco or 1) or item.class=="storm" and (q.storm or 1) or q.fire
            local shown=dx*dx+dz*dz<reach and item.rank<=density
            if not shown then
                skip=true
                if not item.hidden then item.hidden=true;go.set_scale(.001,item.id) end
            else
                item.hidden=false
                skip=item.class=="crowd" and not crowd_due
            end
        end
        -- A paused race must still reach native animations (they are cancelled by native.step), so only running frames may skip them.
        if skip and not (item.native and paused) then
        elseif item.native then
            local e=entry.group=="solo" and solo or energy
            native.step(item,paused,e,session.world.music.bpm)
            if not paused then go.set(item.model,"concert",vmath.vector4(e,pulse,entry.unlit and 1 or 0,solo)) end
        elseif c and c.type=="timed" then
            -- Visuals sample the same pure race-clock functions as the gameplay gimmicks.
            local track=session.track
            local t=session.clock.time
            if c.hazard then
                for _,h in ipairs(track.timed_hazards or {}) do
                    if h.id==c.hazard then
                        -- axis z (default): slide along the visual's facing; x: sideways; y: up/down (presses).
                        -- `travel` overrides the stroke length, `sign` flips direction (presses move down).
                        -- `lamp` lights the visual while the hazard telegraphs or is out; `fixed` keeps it in place.
                        local phase,lit=gimmicks.piston(h,t)
                        if c.lamp then
                            local level=(lit or phase>.02) and 1 or .12
                            go.set(item.model,"tint",vmath.vector4(level,level,level,1))
                            go.set(item.model,"concert",vmath.vector4(energy,pulse,1,solo))
                        end
                        if not c.fixed then
                            local extension=phase*(c.travel or h.reach)*(c.sign or 1)
                            local yaw=entry.yaw or 0
                            if c.axis=="y" then go.set_position(vmath.vector3(p[1],p[2]+extension,p[3]),item.id)
                            elseif c.axis=="x" then go.set_position(vmath.vector3(p[1]+math.cos(yaw)*extension,p[2],p[3]-math.sin(yaw)*extension),item.id)
                            else go.set_position(vmath.vector3(p[1]+math.sin(yaw)*extension,p[2],p[3]+math.cos(yaw)*extension),item.id) end
                        end
                    end
                end
            elseif c.lane then
                for _,lane in ipairs(track.pulse_lanes or {}) do
                    if lane.id==c.lane then
                        local level=gimmicks.lane_active(lane,beat) and 1 or .1
                        go.set(item.model,"tint",vmath.vector4(level,level,level,1))
                        go.set(item.model,"concert",vmath.vector4(energy,pulse,1,solo))
                    end
                end
            end
        elseif c and not paused then
            local e=entry.group=="solo" and solo or energy
            local angle,offset,intensity,scale,squash=motion.sample(c,state.time,beat,e)
            if c.type=="rotate" then
                local rate=(c.speed or 1)*(1+(c.music_gain or 0)*e)
                if c.bpm_sync then rate=rate*session.world.music.bpm/60 end
                item.angle=((item.angle or c.phase or 0)+dt*rate)%(math.pi*2)
                angle=item.angle
            end
            local axis=c.axis or "y"
            go.set_rotation(item.base*rotation(axis,angle),item.id)
            go.set_position(vmath.vector3(p[1]+(axis=="x" and offset or 0),
                p[2]+(axis=="y" and offset or 0),p[3]+(axis=="z" and offset or 0)),item.id)
            local size=(entry.scale or 1)*scale
            if intensity<=0 then size=.001 end
            if c.type=="flicker" then go.set_scale(vmath.vector3(size*squash,size,size*squash),item.id) else go.set_scale(size,item.id) end
            local color=entry.tint or {1,1,1}
            go.set(item.model,"tint",vmath.vector4(color[1]*intensity,color[2]*intensity,color[3]*intensity,1))
            go.set(item.model,"concert",vmath.vector4(e,pulse,entry.unlit and 1 or 0,solo))
        elseif entry.scale then go.set_scale(entry.scale,item.id) end
    end
end
return M
