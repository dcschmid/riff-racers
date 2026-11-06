-- Only historical schemas. Add exactly one sequential step when SAVE_VERSION changes.
local M={steps={}}
local function clone(value)
    if type(value)~="table" then return value end
    local result={};for key,item in pairs(value) do result[key]=clone(item) end;return result
end
M.steps={
    [1]=function(data) -- Preferences-only -> progression/rewards/records.
        data.fans=data.fans or 0;data.assists=data.assists or {};data.records=data.records or {}
        data.unlocks=data.unlocks or {};data.challenges=data.challenges or {};data.version=2;return data
    end,
    [2]=function(data) -- Cooperative records remain distinct from solo records.
        data.coop_records=data.coop_records or {};data.coop_tours=data.coop_tours or {};data.version=3;return data
    end,
    [3]=function(data) -- Sequential campaign progression and trophies.
        data.campaign=data.campaign or {};data.version=4;return data
    end,
    [4]=function(data) -- Independent world series and bounded personal career records.
        data.championships=data.championships or {};data.career=data.career or {};data.version=5;return data
    end,
}
function M.schema(data)
    if data.version==nil then return 1 end -- Historical unversioned preferences.
    local v=data.version
    if type(v)~="number" or v<1 or v~=math.floor(v) or v==math.huge then return nil end
    return v
end
function M.run(data,target)
    local current=M.schema(data)
    if not current then return nil,"invalid save version" end
    if current>target then return nil,"save belongs to a newer game schema" end
    local result=clone(data)
    while current<target do
        local step=M.steps[current]
        if not step then return nil,"missing migration from v"..current end
        local ok,changed=pcall(step,result)
        if not ok or type(changed)~="table" or changed.version~=current+1 then
            return nil,"migration v"..current.." failed: "..tostring(changed)
        end
        result=changed;current=current+1
    end
    return result
end
return M
