-- Scalar arrays: no engine userdata, asset copies, simulation references or frames.
local M={}
M.fields={"x","y","z","yaw","pitch","roll","speed","visual_steer","vx","vz","brake","boost_time"}
local roads={"road_wetness","snow_amount","snow_packed"}
local pits={"state","bay","stop","s","service","duration","due","fitted"}
function M.capture(s)
    local f={t=s.race.elapsed,k={},clock=s.clock.time,weather={}}
    for i,k in ipairs(s.karts) do
        local a={}
        for j,key in ipairs(M.fields) do a[j]=k[key] or 0 end
        a[13]=k.grounded and 1 or 0;a[14]=k.drifting and 1 or 0
        a[17]=k.remix_time or 0
        a[16]=false;a[18]=k.rewind_clip or "";a[19]=k.rewind_cursor or 0
        a[15]=k.tyres and k.tyres.compound or "dry"
        a[20]=k.drift_tier or 0;a[21]=k.surface or "road";a[22]=k.airtime or 0;a[23]=k.throttle or 0
        a[24]=k.road_local and {k.road_local.road_wetness or 0,k.road_local.snow_amount or 0,k.road_local.snow_packed or 0} or false
        if k.rewind_gesture then a[25],a[26]=k.rewind_gesture,k.rewind_gesture_cursor or 0 end        -- the gesture on the driver's head layer, only while there is one
        if k.pit then a[16]={};for j,key in ipairs(pits) do a[16][j]=k.pit[key] or (j==1 and "RACING" or 0) end end
        f.k[i]=a
    end
    local weather=s.weather or {}
    for key,value in pairs(weather) do if type(value)=="number" or type(value)=="boolean" or type(value)=="string" then f.weather[key]=value end end
    if weather.atmosphere then
        f.weather.atmosphere={}
        for key,value in pairs(weather.atmosphere) do if type(value)=="number" or type(value)=="boolean" or type(value)=="string" then f.weather.atmosphere[key]=value end end
    end
    f.puddles={}
    for i,p in ipairs(s.puddles or {}) do f.puddles[i]=p.fill or 0 end
    f.section=s.section
    return f
end
local function lerp(a,b,t) return a+(b-a)*t end
function M.apply(a,b,t,out)
    if type(a)~="table" or type(b)~="table" or type(a.k)~="table" or type(b.k)~="table" or type(a.weather)~="table" or type(b.weather)~="table" or #a.k~=#b.k then return false end
    for i,x in ipairs(a.k) do
        local y=b.k[i];local k=out.karts[i]
        if type(x)~="table" or type(y)~="table" or not k or #x<15 or #y<15 then return false end
        for j=1,12 do if type(x[j])~="number" or type(y[j])~="number" or x[j]~=x[j] or y[j]~=y[j] then return false end end
        -- Recoveries are discontinuities, never interpolate a kart through the circuit.
        local blend=((x[1]-y[1])^2+(x[3]-y[3])^2>100) and 0 or t
        for j,key in ipairs(M.fields) do
            local delta=y[j]-x[j]
            if j==4 then delta=(delta+math.pi)%(2*math.pi)-math.pi end
            k[key]=x[j]+delta*blend
        end
        k.drift_tier=x[20] or 0;k.surface=x[21] or "road";k.airtime=x[22] or 0;k.throttle=x[23] or 0
        k.remix_time=x[17] or 0;k.rewind_clip=x[18]~="" and x[18] or nil
        local cursor=x[19] or 0
        if x[18]==y[18] and y[19] then
            if y[19]>=cursor then cursor=lerp(cursor,y[19],t)
            elseif cursor-y[19]>.5 then cursor=(cursor+(y[19]+1-cursor)*t)%1 end
        end
        k.rewind_cursor=cursor
        k.rewind_gesture,k.rewind_gesture_cursor=x[25],x[26]
        if x[25] and x[25]==y[25] and y[26]>=x[26] then k.rewind_gesture_cursor=lerp(x[26],y[26],t) end
        k.grounded=x[13]==1;k.drifting=x[14]==1;k.tyres=k.tyres or {};k.tyres.compound=x[15]
        if x[24] then
            k.road_local=k.road_local or {}
            for j,key in ipairs(roads) do
                k.road_local[key]=lerp(x[24][j],y[24] and y[24][j] or x[24][j],t)
            end
        else k.road_local=nil end
        if x[16] then
            k.pit=k.pit or {};for j,key in ipairs(pits) do k.pit[key]=x[16][j] end
            if y[16] and x[16][1]==y[16][1] then k.pit.service=lerp(x[16][5] or 0,y[16][5] or 0,t) end
        else k.pit=nil end
    end
    out.clock.time=lerp(a.clock,b.clock,t);out.race.elapsed=lerp(a.t,b.t,t)
    for key,value in pairs(a.weather) do
        if type(value)=="table" then
            out.weather[key]=out.weather[key] or {}
            for k,v in pairs(value) do out.weather[key][k]=v end
        elseif type(value)=="number" and type(b.weather[key])=="number" then out.weather[key]=lerp(value,b.weather[key],t)
        else out.weather[key]=value end
    end
    if a.puddles then
        for i,value in ipairs(a.puddles) do
            if out.puddles and out.puddles[i] then out.puddles[i].fill=lerp(value,b.puddles and b.puddles[i] or value,t) end
        end
    end
    out.section=a.section or "intro"
    return true
end
return M
