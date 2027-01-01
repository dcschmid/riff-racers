-- Explicit opt-in only. Eight bounded files; no video, telemetry or automatic writes.
local C=require "game.core.rewind.config"
local M={slots=8,max_bytes=6*1024*1024}
local function path(slot)
    local fixture=require("game.core.build_info").dev_config("racing.preferences","")
    local prefix=fixture~="" and fixture:gsub("[^%w_-]","").."-" or ""
    return sys.get_save_file("riff-racers",prefix.."rewind-v1-"..slot..".json")
end
M.path=path
function M.fingerprint(track)
    local values={track.id,tostring(track.width)}
    local function points(list)
        for _,p in ipairs(list or {}) do
            values[#values+1]=string.format("%.4f,%.4f,%.4f,%.4f",p.x or 0,p.y or 0,p.z or 0,p.width or 0)
        end
    end
    points(track.points)
    for _,g in ipairs(track.checkpoints or {}) do values[#values+1]=tostring(g.node) end
    for _,r in ipairs(track.shortcuts or {}) do values[#values+1]=r.id;points(r.points) end
    for _,r in ipairs(track.ramps or {}) do values[#values+1]=(r.id or "")..":"..tostring(r.node)..":"..tostring(r.impulse) end
    if track.pitlane then points(track.pitlane.points) end
    return table.concat(values,";")
end
local function checksum(text)
    local a,b=1,0
    for i=1,#text do a=(a+text:byte(i))%65521;b=(b+a)%65521 end
    return b*65536+a
end
local function read(slot)
    local f=io.open(path(slot),"rb");if not f then return end
    local size=f:seek("end");f:seek("set")
    if not size or size>M.max_bytes then f:close();return end
    local text=f:read("*a");f:close()
    local ok,envelope=pcall(json.decode,text)
    if not ok or type(envelope)~="table" or envelope.version~=C.version or type(envelope.payload)~="string" or envelope.checksum~=checksum(envelope.payload) then return end
    local decoded,data=pcall(json.decode,envelope.payload)
    if decoded then local valid,accepted=pcall(M.valid,data);if valid and accepted then return data end end
end
local function finite(n) return type(n)=="number" and n==n and math.abs(n)<1e15 end
function M.valid(d)
    if type(d)~="table" or d.version~=C.version or type(d.track_id)~="string" or type(d.entries)~="table" or #d.entries<1 or #d.entries>12 or type(d.clips)~="table" or #d.clips>6 or #d.clips==0 then return false end
    if type(d.date)~="string" or #d.date>32 or type(d.fingerprint)~="string" then return false end
    if d.game_version~=require("game.core.version").GAME_VERSION then return false end
    local defs=require("game.core.racers.definitions")
    if not finite(d.seed) or not d.difficulty or require("game.core.race.difficulty").get(d.difficulty).id~=d.difficulty then return false end
    if d.mode~="solo" and d.mode~="coop" then return false end
    for _,e in ipairs(d.entries) do
        if type(e)~="table" or not defs.available(e.driver) or not defs.data.karts[e.kart] then return false end
    end
    for _,c in ipairs(d.clips) do
        if type(c)~="table" or not C.labels[c.kind] or not finite(c.time) or not finite(c.driver) or c.driver%1~=0 or not d.entries[c.driver] or type(c.frames)~="table" or #c.frames<2 or #c.frames>150 then return false end
        if not finite(c.score) or c.score<0 or c.score>100 then return false end
        if c.other and (not finite(c.other) or c.other%1~=0 or not d.entries[c.other]) then return false end
        if not finite(c.lap) or c.lap<1 or c.lap%1~=0 then return false end
        local prev=-1
        for _,f in ipairs(c.frames) do
            if type(f)~="table" or not finite(f.t) or f.t<=prev or not finite(f.clock) or type(f.k)~="table" or #f.k~=#d.entries or type(f.weather)~="table" then return false end
            if f.weather.enabled then
                for _,key in ipairs({"seed","road_wetness","snow_amount","rain_intensity","snow_intensity","ambient_darkness","haze","cloud_amount","precipitation"}) do if not finite(f.weather[key]) then return false end end
            end
            if f.weather.atmosphere and type(f.weather.atmosphere)~="table" then return false end
            if f.weather.atmosphere then
                for _,key in ipairs({"fog_density","fog_start_distance","fog_end_distance","haze_amount","fog_height","fog_height_falloff","ground_fog_amount","wind_x","wind_z","wind_strength","wind_gust_intensity","elapsed"}) do if not finite(f.weather.atmosphere[key]) then return false end end
            end
            if f.puddles then
                if type(f.puddles)~="table" or #f.puddles>512 then return false end
                for _,value in ipairs(f.puddles) do if not finite(value) or value<0 or value>1 then return false end end
            end
            prev=f.t
            for _,k in ipairs(f.k) do
                if type(k)~="table" then return false end
                for j=1,14 do if not finite(k[j]) then return false end end
                for _,j in ipairs({17,20,22,23}) do if k[j]~=nil and not finite(k[j]) then return false end end
                if k[21]~=nil and type(k[21])~="string" then return false end
                if k[24] then
                    if type(k[24])~="table" then return false end
                    for j=1,3 do if not finite(k[24][j]) then return false end end
                end
                if k[16] then
                    if type(k[16])~="table" or type(k[16][1])~="string" then return false end
                    for j=2,5 do if not finite(k[16][j]) then return false end end
                end
                if k[18] and k[18]~="" and (type(k[18])~="string" or not finite(k[19]) or k[19]<0 or k[19]>1) then return false end
                if k[25]~=nil and (type(k[25])~="string" or not finite(k[26]) or k[26]<0 or k[26]>1) then return false end
                if k[15]~="dry" and k[15]~="wet" and k[15]~="snow" then return false end
            end
        end
    end
    return true
end
function M.list()
    local out={}
    for slot=1,M.slots do
        local data=read(slot)
        if data then out[#out+1]={slot=slot,track_id=data.track_id,date=data.date,clips=#data.clips}
        else
            local file=io.open(path(slot),"rb")
            if file then file:close();out[#out+1]={slot=slot,track_id="UNAVAILABLE",date="INCOMPATIBLE / DAMAGED",clips=0,invalid=true} end
        end
    end
    return out
end
function M.save(s)
    if sys.get_sys_info and sys.get_sys_info().system_name=="HTML5" then return false,"Saving highlights is unavailable on this platform." end
    local d={version=C.version,track_id=s.track.id,world_id=s.world.id,entries=s.entries,
        seed=s.seed,mode=s.mode,difficulty=s.difficulty.id,
        fingerprint=M.fingerprint(s.track),game_version=require("game.core.version").GAME_VERSION,clips=s.rewind.clips,date=os.date("%Y-%m-%d %H:%M")}
    if not M.valid(d) then return false,"Highlights are unavailable." end
    local encoded,payload=pcall(json.encode,d)
    if not encoded then return false,"Could not encode highlights." end
    local ok,text=pcall(json.encode,{version=C.version,payload=payload,checksum=checksum(payload)})
    if not ok or #text>M.max_bytes then return false,"Highlight file exceeds the storage limit." end
    local slot
    for i=1,M.slots do local f=io.open(path(i),"rb");if f then f:close() else slot=i;break end end
    if not slot then return false,"Highlight library is full. Delete a saved set first." end
    local staging=path(slot)..".tmp"
    local f=io.open(staging,"wb");if not f then return false,"Highlight storage is unavailable." end
    local written=f:write(text);local closed=f:close()
    if not written or not closed then os.remove(staging);return false,"Could not write highlights." end
    local moved=os.rename(staging,path(slot));if not moved then os.remove(staging);return false,"Could not finish saving highlights." end
    return true
end
function M.load(slot) if type(slot)~="number" or slot%1~=0 or slot<1 or slot>M.slots then return end;return read(slot) end
function M.delete(slot) if type(slot)=="number" and slot%1==0 and slot>=1 and slot<=M.slots then return os.remove(path(slot)) end end
return M
