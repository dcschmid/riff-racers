local runtime=require "game.core.preferences.runtime"
local bindings=require "game.core.preferences.bindings"
local M={physical={},buttons={}}
M.analog={}
for _,name in ipairs({"pad_left","pad_right","pad_up","pad_down","pad_throttle","pad_brake"}) do M.analog[hash(name)]=name end
for source in pairs(bindings.keys) do M.physical[hash(source)]=source end
for source in pairs(bindings.buttons) do M.buttons[hash(source)]=source end
local legacy={};for _,name in ipairs({"throttle","brake","left","right","drift","remix","recover"}) do legacy[hash(name)]=true end
function M.binding_map()
    local p=runtime.profile
    return p and p.preferences.controls.bindings or bindings.defaults
end
-- Native zero-centre values can contain one quantization step. Held-input guards
-- must use the configured neutral range, rather than waiting for exactly zero.
function M.centered(state,id)
    local name=M.analog[id];if not name then return false end
    local raw=state.raw
    if name=="pad_throttle" or name=="pad_brake" then
        local zone=runtime.get(name=="pad_throttle" and "controls.throttle_deadzone" or "controls.brake_deadzone")
        return (raw[id] or 0)<=math.max(.0001,zone)
    end
    local x=(raw[hash("pad_left")] or 0)-(raw[hash("pad_right")] or 0)
    local y=(raw[hash("pad_up")] or 0)-(raw[hash("pad_down")] or 0)
    local zone=math.max(.0001,runtime.get("controls.steering_deadzone"))
    return x*x+y*y<=zone*zone
end
function M.event(state,id,action)
    if not state.mapped then return false end
    local source=M.physical[id] or M.buttons[id]
    if source then
        if state.blocked[id] then
            if action.released or action.value==0 then state.blocked[id]=nil else return true end
        end
        state.physical[source]=action.released and 0 or action.value or (action.pressed and 1 or 0)
        local kind=M.physical[id] and "keyboard" or "gamepad"
        local target=bindings.owner(M.binding_map(),kind,source)
        if action.pressed and target=="remix" then state.boost=true end
        if action.pressed and target=="recover" then state.recover=true end
        if action.pressed and target=="pit" then state.pit=true end
        return true
    end
    return legacy[id] and action.gamepad==nil
end
local function value(state,kind,action)
    local v=0
    for _,source in ipairs(M.binding_map()[kind][action] or {}) do v=math.max(v,state.physical[source] or 0) end
    return v
end
function M.axis(value,deadzone,rescale)
    value=math.max(0,math.min(1,value))
    if value<=deadzone then return 0 end
    return rescale and (value-deadzone)/(1-deadzone) or value
end
function M.read(state,out)
    if not state.mapped then return end
    local x=state[hash("pad_left")]-state[hash("pad_right")]
    local y=(state[hash("pad_up")] or 0)-(state[hash("pad_down")] or 0)
    local deadzone=runtime.get("controls.steering_deadzone")
    -- S5-06: the travel past the dead zone fills the whole range (like the triggers' M.axis rescale), so the first steering value past the edge is near 0, not the dead zone itself.
    if x*x+y*y<=deadzone*deadzone then x=0 else x=(x<0 and -1 or 1)*math.max(0,math.abs(x)-deadzone)/math.max(.0001,1-deadzone) end
    local curve=runtime.get("controls.response")
    local power=curve=="SMOOTH" and 1.6 or curve=="QUICK" and .7 or 1
    x=(x<0 and -1 or 1)*math.abs(x)^power*runtime.get("controls.sensitivity")
    x=math.max(-1,math.min(1,x))
    local dl,dr=state[hash("menu_left")],state[hash("menu_right")]
    local kl,kr=value(state,"keyboard","left"),value(state,"keyboard","right")
    out.steer=(dl>0 or dr>0) and dl-dr or (kl>0 or kr>0) and kl-kr or x
    out.throttle=math.max(value(state,"keyboard","throttle"),M.axis(state[hash("pad_throttle")],runtime.get("controls.throttle_deadzone"),true))
    out.brake=math.max(value(state,"keyboard","brake"),M.axis(state[hash("pad_brake")],runtime.get("controls.brake_deadzone"),true))
    out.drift=math.max(value(state,"keyboard","drift"),value(state,"gamepad","drift"))>.5
end
return M
