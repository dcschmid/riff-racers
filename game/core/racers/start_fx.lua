-- Reuses the licensed smoke effect at exhaust scale. Three sources are allocated before presentation;
-- six emitters fit in the twelve slots reserved by environment/fx.lua. No collision objects.
local quality=require "game.render.quality"
local M={}
function M.new(view)
    local state={sources={}}
    for i=1,math.min(3,#view.entries) do
        local visual=view.entries[i]
        local id=factory.create("#fx_smoke",vmath.vector3(0,-100,0),nil,nil,.18)
        go.set_parent(id,view.objects[i],false)
        local rear=visual.anchors[3]
        go.set_position(vmath.vector3(0,.35,(rear and rear[3] or -1)-.4),id)
        local url=msg.url(nil,id,"fx");particlefx.stop(url,{clear=true})
        state.sources[i]={url=url,playing=false}
    end
    return state
end
function M.reset(state)
    for _,source in ipairs(state.sources) do
        particlefx.stop(source.url,{clear=true});source.playing=false
    end
end
function M.step(state,session)
    local p=session.intro
    local rev=p and not p.finished and p.rev or 0
    local density=quality.current().particles or 1
    for i,source in ipairs(state.sources) do
        local on=rev>.1 and not session.race.paused and (i==1 or density>=1)
        if on~=source.playing then
            source.playing=on
            if on then particlefx.play(source.url) else particlefx.stop(source.url,{clear=true}) end
        end
    end
end
return M
