-- Export actual sampler poses for mesh-clearance QA (no Defold dependency).
hash=function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require "game.main.runtime"
local intro=require "game.core.race.intro"
local catalog=require "game.content.catalog"
for _,entry in ipairs(catalog.tracks) do
    local world=require("game.core.overlay").apply(catalog.world(entry.world_id).config,entry.overlay)
    local seen={}
    for seed=1,240 do
        local session=runtime.new(world,entry.runtime,{surface=function() return "road" end,ground=function() return 0,0 end},{difficulty="headliner",seed=seed,intro="show"})
        local key=session.entries[1].grid_slot..":"..seed%4
        if not seen[key] then
        seen[key]=true
        for fog=0,1 do
        session.weather.atmosphere={visibility_factor=fog==1 and .5 or 1}
        session.intro=intro.new(session)
        for frame=0,156 do
            local p=session.intro
            intro.step(p,frame==0 and 0 or 1/20)
            print(string.format("POSE,%s,%d,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f",entry.id,seed,p.t,p.out.x,p.out.y,p.out.z,p.out.tx,p.out.ty,p.out.tz))
        end
        end
        end
    end
end
