-- The per-track look tables must resolve into complete shader vectors (a bad key once broke both upgraded tracks at runtime).
local saved_vmath=vmath
vmath={vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end}
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
package.loaded["game.render.look"]=nil
local look=require "game.render.look"
local neutral=look.resolve(nil)
check(neutral.road.w==0 and neutral.cut.w==0 and neutral.zone_c[1].x==0 and neutral.hemi==0,"a track without a look is neutral")
for _,name in ipairs({"game.worlds.metal.iron_chorus_overlay","game.worlds.metal.razorline_riot.overlay","game.worlds.metal.cathedral_of_ash.overlay"}) do
    package.loaded["game.render.look"]=nil
    look=require "game.render.look"
    local overlay=require(name)
    local resolved=look.resolve(overlay.environment.look)
    for _,key in ipairs({"shadow_tint","highlight_tint","bloom_tint","sky","ground","road","cut","cut2","tone","sun","rim"}) do
        check(type(resolved[key])=="table" and resolved[key].x~=nil and resolved[key].w~=nil,name..": "..key.." is a vector")
    end
    for i=1,4 do check(resolved.zone_a[i] and resolved.zone_b[i] and resolved.zone_c[i],name..": zone slot "..i) end
    check(resolved.road.w>0,name..": the road surface is recognised")
    check(resolved.cut.w>0 or name:find("razorline") or name:find("cathedral"),name..": the shortcut surface is recognised (Razorline and the Cathedral keep their authored decks)")
    local zones=overlay.environment.look.zones or {}
    check(#zones<=4,name..": at most four zones")
end
-- Cathedral Circuit: its own look, darker than the festival and not black: a lifted blue hemisphere and shadows, a recognised stone road, cool key light.
do
    package.loaded["game.render.look"]=nil
    look=require "game.render.look"
    local overlay=require "game.worlds.metal.cathedral_of_ash.overlay"
    local source=overlay.environment.look
    local resolved=look.resolve(source)
    local iron=require("game.worlds.metal.iron_chorus_overlay").environment.look
    check(source and source.exposure<=iron.exposure+.1 and source.hemi>=.25,"the Cathedral has its own look: dark but with a real hemisphere light (hemi "..tostring(source.hemi)..")")
    local luma=function(c) return c[1]*.3+c[2]*.5+c[3]*.2 end
    check(luma(source.sky_light)>=.18 and luma(source.ground_light)>=.14,"ambient sky and ground light keep shadows readable")
    check(luma(source.road_color)>=.2,"the stone road is recognised and not black")
    check(source.sky_light[3]>source.sky_light[1] and overlay.environment.lighting.key_color[3]>overlay.environment.lighting.key_color[1],"cool blue night: sky and key light lean blue")
    check(overlay.environment.lighting.shade_color[3]>=.3,"shadows are blue-violet, not black")
    check(source.vignette<=.25 and source.bloom_threshold<=.2,"vignette and bloom stay within the shared limits")
end
vmath=saved_vmath
package.loaded["game.render.look"]=nil
print("LOOK PASS: "..count.." per-track look assertions")
