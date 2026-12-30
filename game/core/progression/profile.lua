-- Canonical profile. Preferences and race rewards mutate this same in-memory table.
local config=require "game.content.foundation.progression"
local difficulty=require "game.core.race.difficulty"
local migrations=require "game.core.progression.migrations"
local storage=require "game.core.progression.storage"
local M={VERSION=require("game.core.version").SAVE_VERSION,current=nil,pending=false,read_only=false,error_kind=nil,recovery_available=false}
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
-- Slot 02 of the roster was Kira Pulse on the Pulse Kart until 0.3.0. A profile from then keeps everything it holds about that slot (unlocks, statistics, a
-- championship in progress) under the names of its successor.
M.RENAMED={kira_pulse="daniel_stormforge",pulse_kart="iron_valkyrie"}
function M.renamed(value)
    if type(value)=="string" then return M.RENAMED[value] or value end
    if type(value)~="table" then return value end
    local out={}
    for key,item in pairs(value) do
        local name=M.RENAMED[key]
        if not name then out[key]=M.renamed(item) elseif value[name]==nil then out[name]=M.renamed(item) end
    end
    return out
end
function M.sanitize(data)
    data=M.renamed(map(data))
    local p={version=M.VERSION,master=number(data.master,1,0,1),music=number(data.music,1,0,1),sfx=number(data.sfx,1,0,1),
        ambience=number(data.ambience,1,0,1),ui=number(data.ui,1,0,1),
        deadzone=number(data.deadzone,.15,.05,.4),intro_seen=data.intro_seen==true,
        difficulty=difficulty.get(data.difficulty).id,fans=number(data.fans,0,0,1e12),
        assists=map(data.assists),unlocks=nested(data.unlocks),
        challenges=nested(data.challenges),challenge_difficulties=nested(data.challenge_difficulties),
        records=nested(data.records),discoveries=nested(data.discoveries),awarded=nested(data.awarded,"boolean"),
        seen_intros=nested(data.seen_intros,"boolean")}
    p.preferences=require("game.core.preferences.schema").sanitize(data)
    for id,value in pairs(p.unlocks) do p.unlocks[id]=nested(value,"boolean") end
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
    p.championships,p.career=require("game.core.championship.save").sanitize(data)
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
    M.read_only=false;M.error=nil;M.error_kind=nil;M.recovery_available=false;M.recovery_source=nil
    -- kind: "newer" (a higher schema), "invalid" (no schema number), "unreadable" (damaged or unreadable file), "migration" (an upgrade step or its backup or commit failed).
    local function protect(reason,kind)
        M.read_only=true;M.error=reason;M.error_kind=kind;print("SAVE PROTECTED: "..reason.."; original retained, writes disabled")
    end
    if status=="error" then
        -- The last good copy: the recovery copy, else the copy made before the last upgrade (a write that died while the upgrade replaced the file leaves exactly that one).
        local source=path..".backup"
        local backup,backup_status=storage.read(source)
        if backup_status~="ok" then
            local older,older_status=storage.read(path..".migration-backup")
            if older_status=="ok" then backup,backup_status,source=older,older_status,path..".migration-backup" end
        end
        data=backup or {};M.recovery_available=backup_status=="ok";M.recovery_source=M.recovery_available and source or nil
        protect("primary save unreadable; using recovery copy if available","unreadable")
    elseif status=="missing" then
        local backup,backup_status=storage.read(path..".backup")
        if backup_status=="ok" then data=backup
        elseif backup_status=="error" then protect("recovery save unreadable","unreadable") end
    end
    data=data or {}
    if next(data)~=nil and not M.read_only then
        local schema=migrations.schema(data)
        if not schema then protect("unsupported save schema","invalid")
        elseif schema>M.VERSION then protect("unsupported save schema","newer")
        elseif schema<M.VERSION then
            local backed,reason=storage.write(path..".migration-backup",data)
            if not backed then protect("migration backup failed: "..tostring(reason),"migration")
            else
                local migrated,error=migrations.run(data,M.VERSION)
                if not migrated then protect(error,"migration")
                else
                    local clean=M.sanitize(migrated)
                    local written,why=storage.write(path,clean)
                    if written then data=clean else protect("migration commit failed: "..tostring(why),"migration") end
                end
            end
        end
    end
    M.current=M.sanitize(data);M.pending=M.read_only
    return M.current
end
-- What the player is told while the profile is protected (nil when it is not): the reason in plain words and that nothing is saved. Two lengths, because the Settings status line
-- holds about 40 characters and a main-menu banner caption about 45: `line` for Settings, `short` for the menu. The longer explanation is in install-notes.md and FEEDBACK.txt.
local LINE={newer="Newer save: nothing is saved.",invalid="Unknown version: nothing is saved.",migration="Not upgraded: nothing is saved.",
    unreadable="Damaged save: nothing is saved.",recoverable="Damaged save: restore the last copy."}
local SHORT={newer="Newer save: nothing is saved this session.",invalid="Unknown save version: nothing is saved.",migration="Save not upgraded: nothing is saved.",
    unreadable="Damaged save: nothing is saved.",recoverable="Damaged save: restore it in Settings."}
function M.protection()
    if not M.read_only then return nil end
    local kind=M.error_kind or "unreadable"
    local restore=kind=="unreadable" and M.recovery_available
    local key=restore and "recoverable" or kind
    return {kind=kind,title="PROFILE PROTECTED",line=LINE[key] or LINE.unreadable,short=SHORT[key] or SHORT.unreadable,can_restore=restore}
end
-- A copy of the damaged primary file next to it before it is replaced (raw bytes; sys.load cannot read it). Replaceable in tests. True when there is nothing to keep or the copy is made.
function M.keep_damaged(path)
    local source=io.open(path,"rb");if not source then return true end
    local bytes=source:read("*a");source:close()
    local target=io.open(path..".damaged-"..tostring(os.time()),"wb");if not target then return false end
    local ok=target:write(bytes);target:close();return ok~=nil
end
-- The deliberate recovery option for a damaged save: keep the damaged file, put the last good copy in its place and load again. Only offered (protection().can_restore) when the
-- primary file is unreadable and the recovery copy reads fine. Returns true, or false and why; on any failure nothing was replaced.
function M.restore_backup()
    if not (M.read_only and M.error_kind=="unreadable" and M.recovery_available) then return false,"nothing to restore" end
    local path=M.path()
    local backup,status=storage.read(M.recovery_source or path..".backup")
    if status~="ok" then return false,"recovery copy unreadable" end
    if not M.keep_damaged(path) then return false,"could not keep the damaged file" end
    local ok,why=storage.write(path,backup)
    if not ok then return false,why end
    M.load()
    return not M.read_only
end
-- Whether a file exists, and the rename that keeps a file's bytes; replaceable in tests. (Rename, not copy: nothing is read back, nothing can be half-written.)
function M.exists(path) local f=io.open(path,"rb");if f then f:close();return true end;return false end
function M.move(from,to) return os.rename(from,to)==true end
-- The deliberate way out of a protected profile (a newer save, an unknown version, a failed upgrade, a damaged file): the profile, its recovery copy and its upgrade backup are
-- RENAMED to <name>.kept-<time> (never deleted, never overwritten) and the game starts a new, empty profile. If any rename fails, the ones already done are undone and nothing changed.
-- Only available while protected. Returns true, or false and why.
function M.start_new()
    if not M.read_only then return false,"nothing to replace" end
    local path=M.path();local stamp=tostring(os.time())
    local moved={}
    for _,suffix in ipairs({"",".backup",".migration-backup"}) do
        local from=path..suffix
        if M.exists(from) then
            local to,n=from..".kept-"..stamp,0
            while M.exists(to) do n=n+1;to=from..".kept-"..stamp.."-"..n end
            if not M.move(from,to) then
                for i=#moved,1,-1 do M.move(moved[i][2],moved[i][1]) end
                return false,"could not keep "..from
            end
            moved[#moved+1]={from,to}
        end
    end
    M.load()
    return not M.read_only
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
