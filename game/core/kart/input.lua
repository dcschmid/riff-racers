local M = {}
local names = {"throttle","brake","left","right","drift","pad_throttle","pad_brake",
    "pad_left","pad_right","pad_drift","pad_back","menu_left","menu_right"}
local ids={};for _,name in ipairs(names) do ids[name]=hash(name) end
local disconnected=hash("pad_disconnected")
local boost,recover=hash("remix"),hash("recover")
local pad_boost,pad_remix,pad_recover=hash("pad_confirm"),hash("pad_remix"),hash("pad_recover")
function M.new()
    local state={blocked={},controls={}}
    for _,name in ipairs(names) do state[hash(name)]=0 end
    return state
end
function M.clear(state,block)
    for _,name in ipairs(names) do
        local id=ids[name]
        if block and state[id]>0 then state.blocked[id]=true end
        state[id]=0
    end
    state.boost=false;state.recover=false
end
function M.accept(action) return not action.gamepad_unknown end
function M.event(state,id,action)
    if not M.accept(action) then return end
    if id==disconnected then
        for _,name in ipairs(names) do if name:sub(1,4)=="pad_" then state[hash(name)]=0 end end
        return
    end
    if state.blocked[id] then
        if action.released or action.value==0 then state.blocked[id]=nil else return end
    end
    if state[id] ~= nil then state[id]=action.released and 0 or math.max(0,math.min(1,action.value or 1)) end
    if action.pressed then
        if id==boost or id==pad_boost or id==pad_remix then state.boost=true end
        if id==recover or id==pad_recover then state.recover=true end
    end
end
function M.read(state,consume)
    local out=state.controls
    local dl,dr=state[ids.menu_left],state[ids.menu_right]
    local left=math.max(state[ids.left],state[ids.pad_left])
    local right=math.max(state[ids.right],state[ids.pad_right])
    out.steer=(dl>0 or dr>0) and dl-dr or left-right
    out.throttle=math.max(state[ids.throttle],state[ids.pad_throttle])
    out.brake=math.max(state[ids.brake],state[ids.pad_brake])
    out.drift=math.max(state[ids.drift],state[ids.pad_drift],state[ids.pad_back])>.5
    out.jump=false;out.boost=state.boost;out.recover=state.recover
    if consume then state.boost=false;state.recover=false end
    return out
end
return M
