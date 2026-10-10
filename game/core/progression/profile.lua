-- Canonical profile. Preferences and race rewards mutate this same in-memory table.
local config=require "game.content.foundation.progression"
local difficulty=require "game.core.race.difficulty"
local migrations=require "game.core.progression.migrations"
local storage=require "game.core.progression.storage"
local M={VERSION=require("game.core.version").SAVE_VERSION,current=nil,pending=false,read_only=false}
local function number(v,default,lo,hi)
    return type(v)=="number" and v==v and v~=math.huge and v~=-math.huge and math.max(lo,math.min(hi,v)) or default
end
local function map(v) return type(v)=="table" and v or {} end
local function nested(v,leaf)
    local result={}
    for id,value in pairs(map(v)) do
        if type(id)=="string" then
            if leaf=="boolean" and value==true then result[id]=true
            elseif leaf=="number" and type(value)=="number" and value==value then result[id]=number(value,0,0,100)
            elseif not leaf and type(value)=="table" then result[id]=value end
        end
    end
    return result
end
function M.sanitize(data)
    data=map(data)
    local p={version=M.VERSION,master=number(data.master,1,0,1),music=number(data.music,1,0,1),sfx=number(data.sfx,1,0,1),
        ambience=number(data.ambience,1,0,1),ui=number(data.ui,1,0,1),
        deadzone=number(data.deadzone,.15,.05,.4),intro_seen=data.intro_seen==true,
        difficulty=difficulty.get(data.difficulty).id,fans=number(data.fans,0,0,1e12),
        assists=map(data.assists),unlocks=nested(data.unlocks),equipped={},
        challenges=nested(data.challenges),challenge_difficulties=nested(data.challenge_difficulties),
        records=nested(data.records),discoveries=nested(data.discoveries),awarded=nested(data.awarded,"boolean"),
        seen_rewards=nested(data.seen_rewards,"boolean")}
    for id,value in pairs(map(data.equipped)) do if type(id)=="string" and type(value)=="string" then p.equipped[id]=value end end
    p.preferences=require("game.core.preferences.schema").sanitize(data)
    p.garage_loadouts={}
    for id,look in pairs(nested(data.garage_loadouts)) do
        local clean={};for kind,value in pairs(look) do if type(kind)=="string" and type(value)=="string" then clean[kind]=value end end
        p.garage_loadouts[id]=clean
    end
    -- Additive migration: old equipped IDs are retained and become the selected kart's loadout.
    if type(data.garage_loadouts)~="table" then
        local look={};for _,kind in ipairs({"kart_color","cosmetic_trail","wheel_style","boost_effect"}) do look[kind]=p.equipped[kind] end
        local roster=require "game.content.racers";local id=p.equipped.kart
        p.garage_loadouts[id and roster.karts[id] and id or roster.entries[1].kart]=look
    end
    for id,value in pairs(p.unlocks) do p.unlocks[id]=nested(value,"boolean") end
    -- A save from before the Garage tracked what was seen counts everything it already owns as seen (no NEW flood).
    if type(data.seen_rewards)~="table" then
        for _,reward in ipairs(require("game.content.foundation.rewards")) do
            if (p.unlocks[reward.type] or {})[reward.unlock_id] then p.seen_rewards[reward.id]=true end
        end
    end
    for id,value in pairs(p.challenges) do p.challenges[id]=nested(value,"boolean") end
    for id,value in pairs(p.discoveries) do p.discoveries[id]=nested(value,"boolean") end
    for id,value in pairs(p.challenge_difficulties) do p.challenge_difficulties[id]=nested(value,"number") end
    local function record(value)
        local r={};value=map(value)
        for _,key in ipairs({"best_total","best_lap","best_riff"}) do
            if type(value[key])=="number" and value[key]>0 and value[key]<1e12 then r[key]=value[key] end
        end
        if type(value.best_rating)=="string" then r.best_rating=value.best_rating end
        if type(value.best_position)=="number" and value.best_position>=1 and value.best_position<1e3 then r.best_position=math.floor(value.best_position) end
        -- Layout revision the times were set on, and the one parked slot of times from an earlier revision (see records.lua).
        local function revision(v) return type(v)=="number" and v>=0 and v<1e6 and math.floor(v) or nil end
        r.layout=revision(value.layout)
        if type(value.total_laps)=="number" and value.total_laps>=1 and value.total_laps<=12 then r.total_laps=math.floor(value.total_laps) end
        r.totals={}
        for key,time in pairs(map(value.totals)) do
            local laps=tonumber(key)
            if laps and laps>=1 and laps<=12 and laps==math.floor(laps) and type(time)=="number" and time>0 and time<1e12 then r.totals[tostring(laps)]=time end
        end
        local old=map(value.legacy_times)
        if type(old.best_total)=="number" and old.best_total>0 and old.best_total<1e12 or type(old.best_lap)=="number" and old.best_lap>0 and old.best_lap<1e12 then
            r.legacy_times={layout=revision(old.layout) or 0}
            for _,key in ipairs({"best_total","best_lap"}) do
                if type(old[key])=="number" and old[key]>0 and old[key]<1e12 then r.legacy_times[key]=old[key] end
            end
        end
        return r
    end
    for id,value in pairs(p.records) do
        local tiers={};for key,r in pairs(nested(value.difficulties)) do tiers[key]=record(r) end
        p.records[id]={overall=record(value.overall),difficulties=tiers}
    end
    p.coop_records,p.coop_tours=require("game.core.progression.coop_save").sanitize(data,record)
    p.campaign=require("game.core.progression.campaign").sanitize(data.campaign)
    for _,a in ipairs(config.assists) do if type(p.assists[a.id])~="boolean" then p.assists[a.id]=a.default end end
    for kind,ids in pairs(config.initial_unlocks) do
        p.unlocks[kind]=map(p.unlocks[kind]);for _,id in ipairs(ids) do p.unlocks[kind][id]=true end
    end
    return p
end
function M.path()
    local suffix=sys.get_config_string("racing.preferences","")
    return sys.get_save_file("riff_racers",suffix~="" and suffix or "preferences")
end
function M.load()
    local path=M.path();local data,status=storage.read(path)
    M.read_only=false;M.error=nil
    local function protect(reason)
        M.read_only=true;M.error=reason;print("SAVE PROTECTED: "..reason.."; original retained, writes disabled")
    end
    if status=="error" then
        data=storage.read(path..".backup") or {};protect("primary save unreadable; using recovery copy if available")
    elseif status=="missing" then
        local backup,backup_status=storage.read(path..".backup")
        if backup_status=="ok" then data=backup
        elseif backup_status=="error" then protect("recovery save unreadable") end
    end
    data=data or {}
    if next(data)~=nil and not M.read_only then
        local schema=migrations.schema(data)
        if not schema or schema>M.VERSION then protect("unsupported save schema")
        elseif schema<M.VERSION then
            local backed,reason=storage.write(path..".migration-backup",data)
            if not backed then protect("migration backup failed: "..tostring(reason))
            else
                local migrated,error=migrations.run(data,M.VERSION)
                if not migrated then protect(error)
                else
                    local clean=M.sanitize(migrated)
                    local written,why=storage.write(path,clean)
                    if written then data=clean else protect("migration commit failed: "..tostring(why)) end
                end
            end
        end
    end
    M.current=M.sanitize(data);M.pending=M.read_only
    return M.current
end
function M.save(data)
    M.current=data or M.current
    if M.read_only or not M.current then M.pending=true;return false end
    M.current.version=M.VERSION
    local ok,reason=storage.write(M.path(),M.current)
    M.pending=not ok
    if ok then
        local backed,why=storage.write(M.path()..".backup",M.current)
        if not backed then print("SAVE WARNING: recovery copy failed: "..tostring(why)) end
    else print("SAVE ERROR: "..tostring(reason)) end
    return not M.pending
end
return M
