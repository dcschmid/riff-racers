-- Physical sources map only gameplay actions. Navigation / pause / restart remain reserved.
local M={actions={"throttle","brake","left","right","drift","remix","recover","pit"},pad_actions={"drift","remix","recover","pit"}}
M.labels={throttle="ACCELERATE",brake="BRAKE / REVERSE",left="STEER LEFT",right="STEER RIGHT",drift="DRIFT",remix="REMIX",recover="RECOVER",pit="PIT STOP"}
M.defaults={keyboard={throttle={"key_w","key_up"},brake={"key_s","key_down"},left={"key_a","key_left"},right={"key_d","key_right"},
    drift={"key_space"},remix={"key_q"},recover={"key_backspace"},pit={"key_t"}},
    gamepad={drift={"pad_drift","pad_back"},remix={"pad_remix","pad_confirm"},recover={"pad_recover"},pit={"pad_west"}}}
M.keys={};for c in ("abcdefghijklmnopqstuvwxyz"):gmatch(".") do M.keys["key_"..c]=c:upper() end
for _,k in ipairs({"up","down","left","right","space","backspace","lshift","lctrl"}) do M.keys["key_"..k]=k:upper() end
M.buttons={pad_drift="RB",pad_remix="LB",pad_back="RIGHT FACE",pad_confirm="BOTTOM FACE",pad_recover="TOP FACE",pad_west="LEFT FACE"}
local function sources(kind) return kind=="keyboard" and M.keys or M.buttons end
function M.sanitize(controls)
    local original=type(controls)=="table" and controls.bindings or nil
    local out={}
    for kind,defaults in pairs(M.defaults) do
        out[kind]={};local used={};local input=type(original)=="table" and original[kind]
        for _,action in ipairs(kind=="keyboard" and M.actions or M.pad_actions) do
            local list=type(input)=="table" and input[action];local clean={}
            if type(list)=="table" then
                for _,key in ipairs(list) do if sources(kind)[key] and not used[key] then clean[#clean+1]=key;used[key]=true end end
            end
            out[kind][action]=clean
        end
        -- Reserve validated custom sources first, then fill missing actions without conflicts.
        for _,action in ipairs(kind=="keyboard" and M.actions or M.pad_actions) do
            local list=out[kind][action]
            if #list==0 then
                for _,key in ipairs(defaults[action]) do if not used[key] then list[#list+1]=key;used[key]=true end end
                if #list==0 then
                    local ordered={};for key in pairs(sources(kind)) do ordered[#ordered+1]=key end;table.sort(ordered)
                    for _,key in ipairs(ordered) do if not used[key] then list[1]=key;used[key]=true;break end end
                end
            end
        end
    end
    return out
end
function M.owner(bindings,kind,key)
    for action,list in pairs(bindings[kind]) do for _,source in ipairs(list) do if source==key then return action end end end
end
function M.assign(bindings,kind,action,key,swap)
    if not sources(kind)[key] then return false,"unsupported" end
    local conflict=M.owner(bindings,kind,key)
    if conflict==action then return false,"unchanged" end
    if conflict and not swap then return false,conflict end
    local old=bindings[kind][action][1]
    bindings[kind][action]={key}
    if conflict then
        local list={};for _,v in ipairs(bindings[kind][conflict]) do if v~=key then list[#list+1]=v end end
        table.insert(list,1,old);bindings[kind][conflict]=list
    end
    return true
end
function M.caption(bindings,kind,action)
    local list={};for _,key in ipairs(bindings[kind][action]) do list[#list+1]=sources(kind)[key] end
    return table.concat(list," / ")
end
return M
