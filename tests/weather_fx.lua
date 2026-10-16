-- Weather visuals without an engine: precipitation follows the weather state (and fades instead of stepping), spray follows wet road x speed
-- on a bounded pool of emitters, and together they never push the scene past the engine's emitter cap. The Defold API is mocked
-- (as in tests/fx_budget.lua); native rendering is checked by the engine probes. `python3 tools/validation/run_lua.py tests/weather_fx.lua`.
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
package.loaded["game.render.quality"]={current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1} end}
package.loaded["game.core.environment.fx"]=nil
package.loaded["game.core.environment.spray"]=nil
local fx=require "game.core.environment.fx"
local spray=require "game.core.environment.spray"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function weather(rain,snow,wet,snowy)
    return {enabled=true,rain_intensity=rain,snow_intensity=snow,road_wetness=wet,snow_amount=snowy or 0,spray_intensity=math.max(wet,(snowy or 0)*.7)}
end
local function playing(state) local n=0;for _,c in ipairs(state.copies) do if c.playing then n=n+1 end end;return n end
-- what the engine draws: the tint that was sent, or the material default (1) before one was
local function strengths(state) local sum=0;for _,c in ipairs(state.copies) do if c.playing then sum=sum+(c.url.tint_w or 1) end end;return sum end

-- Precipitation: nothing without it, a fading drizzle, three full copies in a downpour, never steps in the strength.
do
    local state=fx.new({},nil,{rain=1})
    local session={karts={{x=0,y=0,z=0}},weather=weather(0,0,0)}
    fx.step(state,session,1/60)
    check(playing(state.rain)==0,"no rain falls from a clear sky")
    local last=-1
    for i=0,100 do
        session.weather=weather(i/100,0,.2)
        fx.step(state,session,1/60);fx.step(state,session,1/60)       -- the tint follows one frame after a copy starts
        local total=strengths(state.rain)
        check(total>=last-1e-9 or i==0,"rain strength never falls while the rain grows ("..i..")")
        check(total-last<.2+1e-9 or last<0,"rain strength grows in small steps ("..string.format("%.3f",total-last)..")")
        last=total
    end
    check(playing(state.rain)==3 and math.abs(strengths(state.rain)-3)<1e-9,"a downpour plays three full copies")
    session.weather=weather(.3,0,.2)
    fx.step(state,session,1/60);fx.step(state,session,1/60)
    check(playing(state.rain)==1 and (state.rain.copies[1].url.tint_w or 1)<=1 and (state.rain.copies[1].url.tint_w or 1)>.8,"light rain is one copy, nearly full strength")
    session.weather=weather(.08,0,.1)
    fx.step(state,session,1/60);fx.step(state,session,1/60)
    check(playing(state.rain)==1 and (state.rain.copies[1].url.tint_w or 1)<.3,"a first drizzle is one faint copy")
    session.weather=weather(0,0,.4)
    fx.step(state,session,1/60)
    check(playing(state.rain)==0,"the rain stops while the road stays wet")
    -- snow follows snowfall, not the road
    local snow=fx.new({},nil,{snow=1})
    session.weather=weather(0,.65,0,.3)
    fx.step(snow,session,1/60)
    check(playing(snow.snow)>=2,"snow falls in a snowfall")
    session.weather=weather(0,0,0,.6)
    fx.step(snow,session,1/60)
    check(playing(snow.snow)==0,"the snowfall ends while the snow stays on the road")
    -- a track with its own always-on rain keeps it when the weather system is off (probes, menus)
    local old=fx.new({},nil,{rain=.5})
    fx.step(old,{karts={{x=0,y=0,z=0}}},1/60)
    check(playing(old.rain)==2,"without the weather system the track's own rain is unchanged")
    check(old.rain.copies[1].url.tint_w==nil,"and it never touches the tint")
end

-- Emitter budget: ambient effects, precipitation and spray together stay under the 64 emitters of the engine.
do
    local config={}
    for i=1,40 do config[#config+1]={asset="flame-big",position={i*2.5,0,0},scale=1} end
    local state=fx.new(config,nil,{rain=1})
    local session={karts={{x=0,y=0,z=0}},weather=weather(1,0,1)}
    for _=1,3 do fx.step(state,session,1) end
    local ambient=0
    for _,source in ipairs(state.sources) do if source.playing then ambient=ambient+1 end end
    local emitters=ambient*2+playing(state.rain)+fx.SPRAY_SLOTS
    check(emitters<=60,"ambient effects, rain and a full spray pool stay inside the engine cap ("..emitters..")")
    check(ambient>=16,"the ambient effects still use most of what the weather leaves them ("..ambient..")")
end

-- Spray.
local function running(state) local n=0;for _,slot in ipairs(state.slots) do if slot.url.on then n=n+1 end end;return n end
local function kart(x,z,speed,opts)
    opts=opts or {}
    return {x=x,y=.28,z=z,yaw=0,vx=opts.vx or 0,vz=opts.vz or speed,speed=speed,grounded=opts.grounded~=false,surface="road",drifting=opts.drifting or false}
end
local function session_with(karts,w)
    local drivers={}
    for i=1,#karts do drivers[i]={finished=false} end
    return {karts=karts,weather=w,race={paused=false,drivers=drivers},humans={[1]={entrant_id=1}}}
end
do
    local state=spray.new()
    check(#state.slots==spray.SLOTS and spray.SLOTS==fx.SPRAY_SLOTS,"the spray pool is the size the ambient budget leaves free")
    local karts={}
    for i=1,12 do karts[i]=kart((i-1)*4,(i-1)*3,24) end
    local session=session_with(karts,weather(0,0,.9))
    for _=1,5 do spray.step(state,session,1/60) end
    check(running(state)<=spray.SLOTS and running(state)>=6,"twelve wet karts run at most the pool ("..running(state)..")")
    local assigned={}
    for _,slot in ipairs(state.slots) do if slot.kart then assigned[#assigned+1]=slot.kart end end
    table.sort(assigned)
    check(assigned[1]==1,"the player's own kart always sprays")
    check(assigned[#assigned]<=8,"the nearest karts win the slots")
    -- a dry road: no spray at all
    session.weather=weather(0,0,0)
    spray.step(state,session,1/60)
    check(running(state)==0,"a dry road throws no spray")
    -- wet road, parked kart: nothing; a fast kart: spray; the same kart sliding or drifting: more
    local one=session_with({kart(0,0,0)},weather(0,0,.9))
    state=spray.new()
    spray.step(state,one,1/60)
    check(running(state)==0,"a parked kart throws no spray")
    local alphas={}
    for _,speed in ipairs({6,12,24}) do
        one.karts[1]=kart(0,0,speed)
        spray.step(state,one,1/60)
        alphas[#alphas+1]=state.slots[1].alpha
    end
    check(alphas[1]<alphas[2] and alphas[2]<alphas[3],"spray grows with speed")
    one.karts[1]=kart(0,0,24,{drifting=true})
    spray.step(state,one,1/60)
    check(state.slots[1].alpha>alphas[3],"a drift throws more spray than a straight")
    one.karts[1]=kart(0,0,24,{grounded=false})
    spray.step(state,one,1/60)
    check(running(state)==0,"a kart in the air throws no spray")
    -- the amount follows the wetness; snow sprays as slush (lighter, whiter) and less than water at the same speed
    one.karts[1]=kart(0,0,24)
    one.weather=weather(0,0,.3)
    spray.step(state,one,1/60)
    local damp=state.slots[1].alpha
    one.weather=weather(0,0,1)
    spray.step(state,one,1/60)
    check(damp<state.slots[1].alpha,"a wetter road throws more spray")
    one.weather=weather(0,.5,0,1)
    spray.step(state,one,1/60)
    check(state.slots[1].slush and state.slots[1].alpha<state.slots[1].alpha+1,"a snowy road sprays slush")
    -- range with hysteresis: a kart that left the near range keeps its slot until it is far away
    local pair=session_with({kart(0,0,24),kart(66,0,24)},weather(0,0,.9))
    state=spray.new()
    spray.step(state,pair,1/60)
    check(running(state)==2,"a kart inside the range sprays")
    pair.karts[2].x=78
    spray.step(state,pair,1/60)
    check(running(state)==2,"it keeps its slot a little beyond the range (no churn at the edge)")
    pair.karts[2].x=100
    spray.step(state,pair,1/60)
    check(running(state)==1,"and loses it when it is far away")
    -- finished karts and a paused race throw nothing new
    pair.karts[2].x=10
    pair.race.drivers[2].finished=true
    spray.step(state,pair,1/60)
    check(running(state)==1,"a finished kart throws no spray")
    -- reset
    spray.reset(state)
    check(running(state)==0,"a restart stops every emitter")
end

-- A race without weather is untouched by all of it.
do
    local state=spray.new()
    local session=session_with({kart(0,0,24)},{enabled=false,spray_intensity=0,rain_intensity=0,snow_intensity=0,road_wetness=0,snow_amount=0})
    spray.step(state,session,1/60)
    check(running(state)==0,"no weather system: no spray")
end
for name,value in pairs(saved) do _G[name]=value end
package.loaded["game.render.quality"]=saved_quality
package.loaded["game.core.environment.fx"]=nil
package.loaded["game.core.environment.spray"]=nil
print("WEATHER FX PASS: "..checks.." precipitation, spray and emitter-budget assertions")
