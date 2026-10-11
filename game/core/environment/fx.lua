-- Rendering 2.0 particle effects around fixed sources: embers and smoke above flames, smoke plumes, forge sparks.
-- Sources are the world's own life entries (flames, plumes, spark emitters), so a layout change moves them too.
-- Cost is bounded by quality: only sources inside the (scaled) range of the player and inside the density share
-- run, re-evaluated a few times per second. Visual only: nothing here reads or changes simulation state.
local quality=require "game.render.quality"
local M={}
local RANGE=110
local INTERVAL=.35
-- life asset -> effects spawned at its position (offset in metres above it)
local RULES={
    ["flame-big"]={embers={lift=.8},smoke={lift=2.2}},
    ["flame-riot"]={embers={lift=.8},smoke={lift=2.2}},
    ["flame-nave"]={embers={lift=.8},smoke={lift=2.2}},
    ["ember-riot"]={embers={lift=.4}},
    ["smoke-plume"]={smoke={lift=0}},
    ["ambient-sparks"]={sparks={lift=0}},
}
local DENSITY={embers="fire",smoke="smoke",sparks="sparks"}
local FACTORY={embers="#fx_embers",smoke="#fx_smoke",sparks="#fx_sparks"}
-- Stable pseudo-random rank in 0..1: the same sources always make up the same share at a given density.
local function rank(i) return (i*.6180339887)%1 end
function M.new(config,rules)
    local state={sources={},clock=0,rules=rules or RULES}
    for index,entry in ipairs(config or {}) do
        local rule=state.rules[entry.asset]
        if rule and entry.position then
            local p=entry.position;local scale=entry.scale or 1
            for kind,spec in pairs(rule) do
                local id=factory.create(FACTORY[kind],vmath.vector3(p[1],p[2]+(spec.lift or 0)*math.max(1,scale*.35),p[3]),nil,nil,math.max(.6,math.min(2.2,scale*.5)))
                local url=msg.url(nil,id,"fx")
                particlefx.stop(url)
                state.sources[#state.sources+1]={id=id,url=url,kind=kind,x=p[1],y=p[2],z=p[3],rank=rank(index*3+(kind=="smoke" and 1 or kind=="sparks" and 2 or 0)),playing=false}
            end
        end
    end
    return state
end
local function set(source,on)
    if on==source.playing then return end
    source.playing=on
    if on then particlefx.play(source.url) else particlefx.stop(source.url,{clear=false}) end
end
function M.reset(state)
    for _,source in ipairs(state.sources) do set(source,false);particlefx.stop(source.url,{clear=true}) end
    state.clock=INTERVAL
end
function M.step(state,session,dt)
    if #state.sources==0 then return end
    state.clock=state.clock+dt
    if state.clock<INTERVAL then return end
    state.clock=0
    local q=quality.current()
    local k=session.karts[1]
    local range=RANGE*q.prop_distance
    local limit=range*range
    for _,source in ipairs(state.sources) do
        local dx,dz=source.x-k.x,source.z-k.z
        local near=dx*dx+dz*dz<limit
        set(source,near and source.rank<=(q[DENSITY[source.kind]] or 1))
    end
end
return M
