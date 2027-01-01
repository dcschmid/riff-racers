-- Optional content from local packages (Defold 1.14.2 archive manifest, `<name>.zip` with a label `<name>.json` beside it).
-- Nothing here downloads, sells or unlocks anything: a package is there and fits, or the game goes on without it.
--
-- Why a label beside the package: the engine only notices a file it cannot open. It mounts a package with a damaged file inside, one that was made for another
-- state of the game and even one of Defold 1.14.1. So everything is checked BEFORE the engine sees the file; after the mount only the name inside is compared.
-- The pieces are compared with hash() (64 bit): that finds damage, it is no protection against somebody who wants to cheat.
local M={FORMAT=1,PRIORITY=10,PIECE=1048576}
-- hash() stops at the first zero byte, so zeros are written as two other bytes first. 16 ms for each MB (a CRC-32 in Lua: 100 ms, zlib: 50 ms; no crypt, no ffi
-- in the engine). A large package is checked piece by piece over several frames, or in native code.
local WITHOUT_ZERO={["\0"]="\1\2",["\1"]="\1\1"}
function M.sum(piece) return hash_to_hex(hash((piece:gsub("[%z\1]",WITHOUT_ZERO)))) end
local function read(path)
    local f=io.open(path,"rb");if not f then return end
    local s=f:read("*a");f:close();return s
end
local function object(text)
    local ok,t=pcall(json.decode,text or "");return ok and type(t)=="table" and t or nil
end
-- -> "ok" | "missing" | "damaged" | "incompatible", reason, label. `base` = {api=number, engine=sha1}
function M.check(folder,name,base)
    local path=folder.."/"..name
    local there=sys.exists(path..".zip")
    local label=object(read(path..".json"))
    if not there and not label then return "missing","no package" end
    if not there then return "missing","label without package" end
    if not label or label.id~=name then return "damaged","label" end
    if label.format~=M.FORMAT then return "incompatible","label format "..tostring(label.format) end
    if label.engine~=base.engine then return "incompatible","made for another engine" end
    if label.base_api~=base.api then return "incompatible","made for game content "..tostring(label.base_api)..", this is "..tostring(base.api) end
    local f=io.open(path..".zip","rb")
    if not f or f:seek("end")~=label.size or type(label.pieces)~="table" then if f then f:close() end;return "damaged","size" end
    f:seek("set")
    local i,good=0,true
    for piece in function() return f:read(M.PIECE) end do
        i=i+1;if M.sum(piece)~=label.pieces[i] then good=false;break end
    end
    f:close()
    if not good or i~=#label.pieces then return "damaged","content" end
    return "ok",nil,label
end
-- done(status, reason): "ready" or one of the words above, or "failed" with the engine's result. Never raises an error.
function M.mount(folder,name,base,done)
    local status,reason,label=M.check(folder,name,base)
    if status~="ok" then return done(status,reason) end
    local result=liveupdate.add_mount(name,"zip:"..folder.."/"..name..".zip",M.PRIORITY,function(_,_,_,r)
        if r~=liveupdate.LIVEUPDATE_OK then return done("failed","engine "..tostring(r)) end
        local inside=object(sys.load_resource("/worlds/"..name.."/pack.json"))
        if not inside or inside.id~=label.id or inside.version~=label.version then
            liveupdate.remove_mount(name);return done("damaged","label and package do not belong together")
        end
        done("ready")
    end)
    if result~=liveupdate.LIVEUPDATE_OK then done("failed","engine "..tostring(result)) end
end
function M.is_mounted(name)
    for _,m in ipairs(liveupdate.get_mounts()) do if m.name==hash(name) then return true end end
    return false
end
-- The caller unloads the world first: what is already loaded stays in memory, but nothing more can be read.
function M.unmount(name) return liveupdate.remove_mount(name)==liveupdate.LIVEUPDATE_OK end
return M
