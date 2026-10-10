-- The per-track look tables must resolve into complete shader vectors (a bad key once broke both upgraded tracks at runtime).
local saved_vmath=vmath
vmath={vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end}
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
package.loaded["game.render.look"]=nil
local look=require "game.render.look"
local neutral=look.resolve(nil)
check(neutral.road.w==0 and neutral.cut.w==0 and neutral.zone_c[1].x==0 and neutral.hemi==0,"a track without a look is neutral")
for _,name in ipairs({"game.worlds.metal.iron_chorus_overlay","game.worlds.metal.razorline_riot.overlay"}) do
    package.loaded["game.render.look"]=nil
    look=require "game.render.look"
    local overlay=require(name)
    local resolved=look.resolve(overlay.environment.look)
    for _,key in ipairs({"shadow_tint","highlight_tint","bloom_tint","sky","ground","road","cut","cut2","tone","sun","rim"}) do
        check(type(resolved[key])=="table" and resolved[key].x~=nil and resolved[key].w~=nil,name..": "..key.." is a vector")
    end
    for i=1,4 do check(resolved.zone_a[i] and resolved.zone_b[i] and resolved.zone_c[i],name..": zone slot "..i) end
    check(resolved.road.w>0,name..": the road surface is recognised")
    check(resolved.cut.w>0 or name:find("razorline"),name..": the shortcut surface is recognised (Razorline keeps its authored deck)")
    local zones=overlay.environment.look.zones or {}
    check(#zones<=4,name..": at most four zones")
end
vmath=saved_vmath
package.loaded["game.render.look"]=nil
print("LOOK PASS: "..count.." per-track look assertions")
