-- S4-39: a voice is told a gain, a pan or a speed only when it changes (game/core/audio/service.lua). The natives are stand-ins that record every call, like the real Defold 1.14.1 per-voice functions
-- (sound.set_gain / sound.set_pan with {play_id}); the component-property fallback (go.set) of an older engine is the other path and keeps calling as before.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(v,m) checks=checks+1;assert(v,m) end
local calls,next_id
local function install(per_voice)
    calls={gain={},pan={},go={},play=0}
    next_id=100
    hash=function(s) return s end
    sound={set_group_gain=function() end,pause=function() end,stop=function() end,
        play=function() calls.play=calls.play+1;next_id=next_id+1;return next_id end}
    if per_voice then
        sound.set_gain=function(url,g,opts) calls.gain[#calls.gain+1]={url=url,g=g,id=opts and opts.play_id,opts=opts} end
        sound.set_pan=function(url,p,opts) calls.pan[#calls.pan+1]={url=url,p=p,id=opts and opts.play_id,opts=opts} end
    end
    go={set=function(url,key,value) calls.go[#calls.go+1]={url=url,key=key,value=value} end}
end
local function go_count(key) local n=0;for _,c in ipairs(calls.go) do if c.key==key then n=n+1 end end return n end

local function fresh(per_voice)
    for name in pairs(package.loaded) do if name:match("^game%.core%.audio") or name:match("^game%.content%.audio") then package.loaded[name]=nil end end
    install(per_voice)
    local audio=require "game.core.audio.service"
    local registry=require "game.content.audio.sounds"
    local bank,loop
    for id,def in pairs(registry) do if def.loop and not loop then loop=id;bank=def.bank end end
    audio.attach(bank,"/"..bank.."/",nil)
    return audio,loop
end

-- 1. the per-voice path: an equal value is not sent again, a new one is
do
    local audio,loop=fresh(true)
    local h=audio.start_loop(loop,"owner-a",{gain=.5})
    check(h,"a loop starts")
    local after_start=#calls.gain
    check(after_start==1,"a loop is told its gain once when it starts ("..after_start..")")
    audio.set_loop_gain(h,.5);audio.set_loop_gain(h,.5);audio.set_loop_gain(h,.5)
    check(#calls.gain==after_start,"the same gain three more times sends nothing (sent "..(#calls.gain-after_start)..")")
    audio.set_loop_gain(h,.6)
    check(#calls.gain==after_start+1 and calls.gain[#calls.gain].id==h.play_id,"a new gain is sent, to this voice")
    local sent=calls.gain[#calls.gain].g
    audio.set_loop_gain(h,.6)
    check(#calls.gain==after_start+1,"and then not again")
    audio.set_loop_gain(h,.5)
    check(#calls.gain==after_start+2 and math.abs(calls.gain[#calls.gain].g-sent)>1e-9,"going back to an earlier value is a change like any other")
    -- the options table of the native call is made once per voice
    local opts_a=calls.gain[#calls.gain-1].opts
    check(opts_a==calls.gain[#calls.gain].opts,"the {play_id} table is the voice's own and is not made again")
    -- pan
    local pans=#calls.pan
    audio.set_loop_pan(h,.25);audio.set_loop_pan(h,.25)
    check(#calls.pan==pans+1,"a pan is sent once, not twice")
    audio.set_loop_pan(h,-.25)
    check(#calls.pan==pans+2 and calls.pan[#calls.pan].id==h.play_id,"a new pan is sent")
    -- a NaN is never sent (as before) and never cached
    local before=#calls.gain
    audio.set_loop_gain(h,0/0);audio.set_loop_pan(h,0/0)
    check(#calls.gain==before,"a NaN gain is refused as before")
    -- pitch: the speed of the voice's own component
    local speeds=go_count("speed")
    audio.set_loop_pitch(h,1.2);audio.set_loop_pitch(h,1.2);audio.set_loop_pitch(h,1.2)
    check(go_count("speed")==speeds+1,"the same speed three times is sent once ("..(go_count("speed")-speeds)..")")
    audio.set_loop_pitch(h,1.3)
    check(go_count("speed")==speeds+2 and h.pitch==1.3,"a new speed is sent and the handle's pitch follows")
    audio.set_loop_pitch(h,9)
    check(h.pitch==2.5 and go_count("speed")==speeds+3,"a pitch beyond the range is clamped, then sent once")
    audio.set_loop_pitch(h,7)
    check(h.pitch==2.5 and go_count("speed")==speeds+3,"another value that clamps to the same speed is the same speed")
end

-- 2. a NEW voice always gets its first values, even when they equal the last voice's
do
    local audio,loop=fresh(true)
    local a=audio.start_loop(loop,"owner-1",{gain=.7})
    local sent_a=#calls.gain
    audio.stop_loop(a)
    local b=audio.start_loop(loop,"owner-2",{gain=.7})
    check(b and b~=a and b.play_id~=a.play_id,"a second voice is another voice")
    check(#calls.gain>sent_a and calls.gain[#calls.gain].id==b.play_id,"the second voice is told its gain although the first had the same one")
    check(b.applied_gain==nil or b.applied_gain==b.base_gain*b.gain*(b.access or 1),"nothing of the first voice's state is on the second")
end

-- 3. a change of the player's audio options reaches a voice that has the same requested gain (the factor changes the product)
do
    local audio,loop=fresh(true)
    local access=require "game.core.audio.access"
    local h=audio.start_loop(loop,"owner",{gain=.8})
    audio.set_loop_gain(h,.8)
    local n=#calls.gain
    h.access=(h.access or 1)*.5
    audio.set_loop_gain(h,.8)
    check(#calls.gain==n+1,"the same requested gain with another access factor is another native gain")
    check(access~=nil,"the access module is the one the service uses")
end

-- 4. the fallback path (no per-voice natives): every call goes to the component as before
do
    local audio,loop=fresh(false)
    local h=audio.start_loop(loop,"owner",{gain=.5})
    local gains=go_count("gain")
    audio.set_loop_gain(h,.5);audio.set_loop_gain(h,.5)
    check(go_count("gain")==gains+2,"without per-voice natives each call still writes the component ("..(go_count("gain")-gains)..")")
end

-- 5. the emitters (ambience.lua M.emitter_spatial): the same gain as M.spatial for every input, and the same pan wherever the gain is above zero
do
    fresh(true)
    local ambience=require "game.core.audio.ambience"
    local listener=require "game.core.audio.listener"
    local seed=12345
    local function rnd() seed=(seed*48271)%2147483647;return seed/2147483647 end
    local compared,culled=0,0
    for _=1,2000 do
        local player={x=(rnd()-.5)*400,z=(rnd()-.5)*400,yaw=rnd()*6.28-3.14,vx=0,vz=0,y=0}
        local e={position={x=(rnd()-.5)*400,y=0,z=(rnd()-.5)*400},rule={radius=20+rnd()*120,gain=1}}
        local gain,pan=ambience.emitter_spatial(player,e)
        local rgain,rpan=ambience.spatial(player,e.position,e.rule.radius)
        check(gain==rgain,"the gain of an emitter is the one M.spatial gives")
        if rgain>0 then check(pan==rpan,"and so is its pan inside the radius") else culled=culled+1;check(gain==0,"an emitter outside is silent") end
        compared=compared+1
    end
    check(culled>200 and culled<1800,"the test covers both inside and outside ("..culled.." outside of "..compared..")")
    -- inputs that are not plain numbers are answered by M.spatial as before
    local e={position={x=10,z=10},rule={radius=50}}
    for _,player in ipairs({{x=0/0,z=0},{x=1/0,z=0},{x=0},{},false}) do
        local g1,p1=ambience.emitter_spatial(player,e)
        local g2,p2=ambience.spatial(player,e.position,e.rule.radius)
        check(g1==g2 and (p1==p2 or (p1~=p1 and p2~=p2)),"a broken kart is answered like M.spatial")
    end
    check(select(1,ambience.emitter_spatial({x=0,z=0},{position={x=50,z=0},rule={radius=50}}))==0,"exactly at the radius the gain is 0")
    check(listener~=nil,"the listener model is the one the ambience uses")
end

print("AUDIO REDUNDANT CALLS PASS checks="..checks)
