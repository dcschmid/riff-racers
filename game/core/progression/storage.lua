-- Desktop sys.save is atomic in pinned Defold. Web writes are staged in its virtual FS.
local M={}
function M.read(path)
    local ok,data=pcall(sys.load,path)
    if not ok or type(data)~="table" then return nil,"error" end
    if next(data)==nil then
        -- Distinguish a real empty/unreadable file from an absent save when supported.
        if sys.exists and sys.exists(path) then return nil,"error" end
        return {},"missing"
    end
    return data,"ok"
end
function M.write(path,data)
    local web=sys.get_sys_info and sys.get_sys_info().system_name=="HTML5"
    local destination=web and path..".staging" or path
    local ok,saved=pcall(sys.save,destination,data)
    if not ok or not saved then return false,"save write failed" end
    if web then
        local verified=M.read(destination)
        if not verified or verified.version~=data.version then return false,"staged save verification failed" end
        local moved,reason=os.rename(destination,path)
        if not moved then return false,"staged save rename failed: "..tostring(reason) end
    end
    return true
end
return M
