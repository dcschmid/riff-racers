-- The emitter-based effects around the weather: a track's own always-on rain or snow (used when the weather system is off: probes, menus) and the ambient
-- fire / smoke / spark effects together stay under the engine's emitter cap. The dynamic weather (rain, snow, spray, splashes, tyre marks) is drawn on the GPU:
-- see tests/weather_gpu.lua. The Defold API is mocked (as in tests/fx_budget.lua). `python3 tools/validation/run_lua.py tests/weather_fx.lua`.
local saved={}
for _,name in ipairs({"vmath","factory","msg","go","particlefx"}) do saved[name]=_G[name] end
local saved_quality=package.loaded["game.render.quality"]
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return {a=a} end}
local live=0
local sets=0
factory={create=function(url,pos) return {url=url,pos=pos,scale=1} end}
msg={url=function(_,id) return id end}
go={set_position=function(p,id) id.pos=p end,set_scale=function(s,id) id.scale=s end}
particlefx={
    play=function(u) if not u.on then u.on=true;live=live+1 end end,
    stop=function(u) if u.on then u.on=false;live=live-1 end end,
    set_constant=function(u,emitter,name,value) assert(name=="tint","only the tint is driven");sets=sets+1;u.tint_w=value.w end}
local tier={prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1}
package.loaded["game.render.quality"]={current=function() return tier end}
package.loaded["game.core.environment.fx"]=nil
local fx=require "game.core.environment.fx"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function weather(rain,snow,wet,snowy)
    return {enabled=true,rain_intensity=rain,snow_intensity=snow,road_wetness=wet,snow_amount=snowy or 0,spray_intensity=math.max(wet,(snowy or 0)*.7)}
end
local function playing(state) local n=0;for _,c in ipairs(state.copies) do if c.playing then n=n+1 end end;return n end
-- what the engine draws: the tint that was sent, or the material default (1) before one was
local function strengths(state) local sum=0;for _,c in ipairs(state.copies) do if c.playing then sum=sum+(c.url.tint_w or 1) end end;return sum end

-- The track's own always-on rain: unchanged while the weather system is off, never touches the tint, scaled by the quality tier.
do
    local old=fx.new({},nil,{rain=.5})
    fx.step(old,{karts={{x=0,y=0,z=0}}},1/60)
    check(playing(old.rain)==2,"without the weather system the track's own rain is unchanged")
    check(old.rain.copies[1].url.tint_w==nil,"and it never touches the tint")
    local snow=fx.new({},nil,{snow=1})
    fx.step(snow,{karts={{x=0,y=0,z=0}}},1/60)
    check(playing(snow.snow)==3,"a track's own snow plays its emitters")
    local follow={karts={{x=40,y=2,z=-30}}}
    fx.step(old,follow,1/60)
    check(old.rain.copies[1].id.pos.x==40 and old.rain.copies[1].id.pos.z==-30 and old.rain.copies[1].id.pos.y>2,"the rain rides above the followed kart")
    tier.rain=0
    local none=fx.new({},nil,{rain=1})
    fx.step(none,{karts={{x=0,y=0,z=0}}},1/60)
    check(playing(none.rain)==0,"a tier without rain plays none of the old emitters")
    tier.rain=1
end

-- Emitter budget: the ambient effects and a track's own precipitation stay under the 64 emitters of the engine.
do
    local config={}
    for i=1,40 do config[#config+1]={asset="flame-big",position={i*2.5,0,0},scale=1} end
    local state=fx.new(config,nil,{rain=1})
    local session={karts={{x=0,y=0,z=0}}}
    for _=1,3 do fx.step(state,session,1) end
    local ambient=0
    for _,source in ipairs(state.sources) do if source.playing then ambient=ambient+1 end end
    local emitters=ambient*2+playing(state.rain)
    check(emitters<=60,"ambient effects and the track's rain stay inside the engine cap ("..emitters..")")
    check(ambient>=20,"the ambient effects use most of what is left ("..ambient..")")
    check(fx.SPRAY_SLOTS==nil,"the wheel spray no longer takes emitters from the budget (it is drawn on the GPU)")
end
for name,value in pairs(saved) do _G[name]=value end
package.loaded["game.render.quality"]=saved_quality
package.loaded["game.core.environment.fx"]=nil
print("WEATHER FX PASS: "..checks.." emitter assertions")
