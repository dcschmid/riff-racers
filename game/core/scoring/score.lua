local config=require "game.content.foundation.scoring"
local query=require "game.core.track.query"
local M={config=config}
function M.new()
    return {total=0,actions=0,level=1,multiplier=1,claims={},cooldowns={},watermarks={},highwater=0,
        last_action=0,last_decay=0,respawns=0,collisions=0,routes={},events={},boosts={}}
end
function M.loss(s,levels)
    s.level=math.max(1,s.level-levels);s.actions=config.style.actions[s.level]
    s.multiplier=config.style.levels[s.level]
end
function M.valid(session,id)
    local d,k=session.race.drivers[id],session.karts[id]
    if not d or d.finished or session.race.phase~="racing" or session.race.paused then return false end
    local node=query.nearest(session.track,k.x,k.z,k.y);local p=session.track.points[node]
    local forward=k.vx*math.sin(p.yaw)+k.vz*math.cos(p.yaw)
    return d.valid_progress and forward>math.max(2,k.speed*.35)
end
function M.award(session,id,event,source,units)
    local s=session.scoring[id];local c=config.events[event]
    if not c or s.frozen or not M.valid(session,id) then return 0 end
    local d,k=session.race.drivers[id],session.karts[id]
    local t=session.race.elapsed;local progress=d.progress or d.passed
    if k.speed<c.min_speed or progress+0.001<s.highwater then return 0 end
    if t-(s.cooldowns[event] or -100)<c.cooldown then return 0 end
    local key=event..":"..d.laps..":"..tostring(source or math.floor(progress/config.progress_step))
    if s.claims[key] then return 0 end
    if progress-(s.watermarks[event] or -1)<config.progress_step then return 0 end
    local base=c.base_points*math.min(3,math.max(1,units or 1))
    local multiplier=s.multiplier
    local points=math.floor(base*multiplier+.5)
    s.claims[key]=true;s.cooldowns[event]=t;s.watermarks[event]=progress
    s.highwater=math.max(s.highwater,progress);s.total=s.total+points
    s.events[event]=(s.events[event] or 0)+1;s.actions=s.actions+1;s.last_action=t;s.last_decay=t
    for i,threshold in ipairs(config.style.actions) do if s.actions>=threshold then s.level=i end end
    s.multiplier=config.style.levels[s.level]
    if session.debug_scoring then print(string.format("RIFF event=%s base=%d awarded=%d total=%d style=%.1f",event,base,points,s.total,multiplier)) end
    return points
end
function M.tick(session)
    for i,s in ipairs(session.scoring) do
        local d=session.race.drivers[i]
        if not s.frozen then
            s.highwater=math.max(s.highwater,d.progress or 0)
            local time=session.race.elapsed
            if time-s.last_action>config.style.inactivity and time-s.last_decay>config.style.decay_interval then
                M.loss(s,1);s.last_decay=time
            end
            if d.finished then s.frozen=true end
        end
    end
end
return M
