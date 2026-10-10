-- Central graphics quality state: the chosen setting (AUTO or a fixed tier), the dynamic resolution
-- choice, an optional render-scale override and the live AUTO pressure level. Every system reads
-- `current()`; nothing else owns a quality constant. Presets and adaptation steps: quality_presets.lua.
local presets=require "game.render.quality_presets"
local M={AUTO="AUTO",PERFORMANCE="PERFORMANCE",LOW="LOW",MEDIUM="MEDIUM",HIGH="HIGH",ULTRA="ULTRA",
    version=0,ORDER=presets.ORDER,tiers=presets.tiers}
local state={setting="AUTO",dynamic=true,override=0,auto_tier=presets.AUTO_START,pressure=0,cap=1}
local levels,cached
local override={}
local function copy(t) local o={};for k,v in pairs(t) do o[k]=v end;return o end
local function index_of(name) for i,n in ipairs(presets.ORDER) do if n==name then return i end end end
local function valid_tier(name) return index_of(name) and name end
function M.tier_index(name) return index_of(name) end
function M.tier_name(i) return presets.ORDER[math.max(1,math.min(#presets.ORDER,i))] end
function M.base_tier() return state.setting=="AUTO" and state.auto_tier or state.setting end
local function base_parameters()
    local p=copy(presets.tiers[M.base_tier()])
    for k,v in pairs(override) do p[k]=v end
    -- The desktop shows fewer pixels than the window has (RandR scaling): the preset 3D scale follows the real raster, not the window.
    p.render_scale=p.render_scale*state.cap;p.dyn_min=p.dyn_min*state.cap
    if state.override>0 then
        local ratio=p.dyn_min/p.render_scale
        p.render_scale=state.override;p.dyn_min=math.max(.5,math.floor(state.override*ratio*100+.5)/100)
    end
    return p
end
local function build()
    local p=base_parameters()
    levels={p}
    if state.dynamic then
        local s=p.render_scale
        while s-.05>=p.dyn_min-1e-6 do
            s=math.floor((s-.05)*100+.5)/100
            p=copy(p);p.render_scale=s;levels[#levels+1]=p
        end
    end
    if state.setting=="AUTO" then
        for step=1,presets.PRESSURE_STEPS do p=copy(p);presets.pressure(step,p);levels[#levels+1]=p end
    end
    state.pressure=math.min(state.pressure,#levels-1)
    cached=nil
end
local function changed() build();M.version=M.version+1 end
-- Development/profiling only: "msaa=1,bloom=0" forces single parameters of every tier (racing.quality_override).
function M.dev_override(text)
    override={}
    for key,value in tostring(text or ""):gmatch("([%w_]+)=([%w%.]+)") do
        override[key]=value=="true" and true or value=="false" and false or tonumber(value) or value
    end
    changed()
end
-- Fixed-tier fallback before preferences exist (diagnostics / dev config). Invalid values map to HIGH.
function M.set(value)
    value=type(value)=="string" and value:upper() or "HIGH"
    local label=(value=="AUTO" or valid_tier(value)) and value or "HIGH"
    state.setting=label;state.pressure=0;changed()
    return label
end
function M.configure(o)
    local setting=type(o.quality)=="string" and o.quality:upper() or "AUTO"
    state.setting=(setting=="AUTO" or valid_tier(setting)) and setting or "AUTO"
    state.dynamic=o.dynamic_resolution~="OFF"
    state.override=type(o.render_scale)=="number" and o.render_scale>0 and math.min(1,math.max(.5,o.render_scale/100)) or 0
    state.auto_tier=valid_tier(o.auto_tier) or presets.AUTO_START
    local top=index_of(state.auto_tier)
    if top>presets.AUTO_LAST then state.auto_tier=M.tier_name(presets.AUTO_LAST) end
    state.pressure=0;changed()
end
-- Share of the window's pixels the display really shows (1 = all). Presets scale by it; an explicit render scale does not.
function M.set_render_cap(value)
    value=math.max(.3,math.min(1,tonumber(value) or 1))
    if math.abs(value-state.cap)<.001 then return end
    state.cap=value;state.pressure=0;changed()
end
function M.render_cap() return state.cap end
function M.set_auto_tier(name)
    name=valid_tier(name);if not name or name==state.auto_tier then return end
    state.auto_tier=name;state.pressure=0;changed()
end
function M.set_pressure(n)
    n=math.max(0,math.min(#levels-1,n));if n==state.pressure then return end
    state.pressure=n;cached=nil;M.version=M.version+1
end
function M.pressure() return state.pressure end
function M.max_pressure() return #levels-1 end
function M.setting() return state.setting end
function M.dynamic() return state.dynamic end
function M.auto() return state.setting=="AUTO" end
-- Effective parameters with the AUTO pressure applied (a shared read-only table; do not mutate).
function M.current()
    if not cached then
        cached=levels[state.pressure+1]
        cached.tier=M.base_tier();cached.setting=state.setting;cached.pressure=state.pressure;cached.version=M.version
    end
    return cached
end
-- Parameters of a named tier with no adaptation (tests, tools, documentation).
function M.tier_parameters(name) return copy(presets.tiers[name]) end
-- Selected setting for a preferences profile (Settings and diagnostics share this one definition).
function M.preset(profile)
    return require("game.core.preferences.schema").get(profile,"graphics.quality")
end
function M.get() return state.setting end
build()
return M
