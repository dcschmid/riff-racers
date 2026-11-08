local M = {}
local preferences=require "game.core.kart.input_preferences"
local names = {"throttle","brake","left","right","drift","pad_throttle","pad_brake",
    "pad_left","pad_right","pad_up","pad_down","pad_drift","pad_back","menu_left","menu_right"}
local ids={};for _,name in ipairs(names) do ids[name]=hash(name) end
local disconnected=hash("pad_disconnected")
local boost,recover=hash("remix"),hash("recover")
local pad_boost,pad_remix,pad_recover=hash("pad_confirm"),hash("pad_remix"),hash("pad_recover")
function M.new(mapped)
    local state={blocked={},controls={},mapped=mapped,physical={},raw={}}
    for _,name in ipairs(names) do state[hash(name)]=0 end
    return state
end
function M.clear(state,block)
    for source,value in pairs(state.physical) do if block and value>0 then state.blocked[hash(source)]=true end;state.physical[source]=0 end
    for _,name in ipairs(names) do
        local id=ids[name]
        if block and state[id]>0 and not (state.mapped and preferences.analog[id] and preferences.centered(state,id)) then state.blocked[id]=true end
        state[id]=0
    end
    state.boost=false;state.recover=false;state.pit=false
end
function M.accept(action) return not action.gamepad_unknown end
function M.event(state,id,action)
    if not M.accept(action) then return end
    if state.mapped and preferences.analog[id] then
        state.raw[id]=action.value or 0
        if state.blocked[id] and preferences.centered(state,id) then state.blocked[id]=nil end
    end
    if preferences.event(state,id,action) then return end
    if id==disconnected then
        state.raw={}
        for _,name in ipairs(names) do if name:sub(1,4)=="pad_" or name:sub(1,5)=="menu_" then state[hash(name)]=0;state.blocked[hash(name)]=nil end end
        for source in pairs(state.physical) do if source:sub(1,4)=="pad_" then state.physical[source]=0;state.blocked[hash(source)]=nil end end
        return
    end
    if state.blocked[id] then
        if state.mapped and preferences.analog[id] then return end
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
    out.jump=false;out.boost=state.boost;out.recover=state.recover;out.pit=state.pit
    preferences.read(state,out)
    if consume then state.boost,state.recover,state.pit=false,false,false end
    return out
end
return M
