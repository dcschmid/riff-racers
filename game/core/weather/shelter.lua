-- Sheltered places: a roofed hall, a nave, a tunnel. Rain and snow do not fall there and the road stays drier. A place is an oriented box in the
-- world (data: foundation/weather.json "shelter", the same description the look uses for its interior volumes); the factor 0..1 is 1 inside and
-- falls off over `fade` metres at its ends, so a kart drives out of the roof into the rain instead of through a wall of it.
local data=require "game.content.foundation.weather"
local M={}
local function smooth(low,high,x)
    local t=(x-low)/(high-low)
    t=t<0 and 0 or t>1 and 1 or t
    return t*t*(3-2*t)
end
function M.build(track_id)
    local list={}
    for _,box in ipairs(data.shelter and data.shelter[track_id] or {}) do
        list[#list+1]={x=box.x,z=box.z,sin=math.sin(box.yaw),cos=math.cos(box.yaw),half=box.length/2,wide=box.width/2,ymin=box.ymin,ymax=box.ymax,fade=box.fade or 6}
    end
    return list
end
-- 0 in the open, 1 under the roof, for a kart at (x, y, z).
function M.factor(list,x,y,z)
    local best=0
    for _,b in ipairs(list) do
        if y>=b.ymin and y<=b.ymax then
            local dx,dz=x-b.x,z-b.z
            local u=dx*b.sin+dz*b.cos
            local v=dx*b.cos-dz*b.sin
            local f=(1-smooth(b.half-b.fade,b.half,math.abs(u)))*(1-smooth(b.wide-b.fade*.35,b.wide,math.abs(v)))
            if f>best then best=f end
        end
    end
    return best
end
-- Once per step: the sheltered share around the followed kart, eased so a roof does not switch the rain on and off.
function M.step(session,dt)
    local w,list=session.weather,session.shelter
    if not list or #list==0 then return end
    local k=session.karts[1]
    local target=M.factor(list,k.x,k.y,k.z)
    local s=w.shelter or 0
    w.shelter=s+(target-s)*math.min(1,dt*2.5)
end
return M
