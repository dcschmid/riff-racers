local motion=require "game.core.environment.motion"
local function close(a,b) assert(math.abs(a-b)<1e-6) end
local a,o,i,s=motion.sample({type="rotate",speed=.25},4,0,0); close(a,1)
a,o=motion.sample({type="oscillate",speed=1,amplitude=.2},.25,0,0); close(o,.2)
a,o,i=motion.sample({type="pulse",bpm_sync=true,min=.4,max=1},999,.25,0); close(i,1)
a,o,i=motion.sample({type="blink",speed=1,min=.1,max=.9},.7,0,0); close(i,.1)
a,o,i,s=motion.sample({type="scroll",speed=.5,distance=4},1,0,0); close(o,2); close(i,1)
a=motion.sample({type="sweep",speed=1,amplitude=.4},.25,0,0); close(a,.4)
a,o,i=motion.sample({type="scroll",minimum_energy=.7},.5,0,.3); close(i,0)
-- Flicker: bounded stretch with an opposite squash, deterministic, and scaled by the music gain.
local lo,hi=1,1
for step=0,200 do
    a,o,i,s,q=motion.sample({type="flicker",speed=1,amplitude=.2,squash=.5},step*.037,0,0)
    lo=math.min(lo,s); hi=math.max(hi,s); close(i,1); close(q,1-.5*(s-1)); assert(s>=.8-1e-9 and s<=1.2+1e-9)
end
assert(hi>1.05 and lo<.95,'flicker actually moves')
a,o,i,s=motion.sample({type="flicker",speed=1,amplitude=.1},.13,0,0); local s2=select(4,motion.sample({type="flicker",speed=1,amplitude=.1},.13,0,0)); close(s,s2)
local calm=select(4,motion.sample({type="flicker",speed=1,amplitude=.1,music_gain=1},.13,0,0)); local loud=select(4,motion.sample({type="flicker",speed=1,amplitude=.1,music_gain=1},.13,0,1))
assert(math.abs(loud-1)>math.abs(calm-1),'music energy deepens the flicker')
assert(not pcall(motion.sample,{type="unknown"},0,0,0))
-- Cheer: a crowd or a flame near a kart gets extra energy, full gain at the entry and none at the radius (or without a `cheer` radius).
local cheer={cheer=40,cheer_gain=2}
close(motion.cheer(cheer,0),2); close(motion.cheer(cheer,10),1.5); close(motion.cheer(cheer,20),1); close(motion.cheer(cheer,40),0); close(motion.cheer(cheer,400),0)
close(motion.cheer({cheer=30},0),1.5); close(motion.cheer({},3),0)
local still=select(2,motion.sample({type="oscillate",speed=1,amplitude=.1,music_gain=1.5},.25,0,0)); local near=select(2,motion.sample({type="oscillate",speed=1,amplitude=.1,music_gain=1.5},.25,0,motion.cheer(cheer,5)))
assert(near>still*1.5,'a kart beside a crowd makes it jump higher')
local config=require "game.worlds.metal.life"
assert(#config>0) -- Allocation safety is checked against game.project by the content validator.
local ids={}
for _,entry in ipairs(config) do
    assert(not ids[entry.id]); ids[entry.id]=true
    assert(entry.factory and #entry.position==3)
    if entry.environment_animation then assert(motion.types[entry.environment_animation.type]) end
end
a,o,i=motion.sample({type="timed",hazard="x"},3,0,0); close(i,1)
print("WORLD LIFE PASS: eight motion modes, music gating and valid content")
-- Fog and concert light reach every chunk and every part that is a model of its own, and each address exists in the scene (Sprint 6.5, package 6.5.09).
do
    local scene=require "game.core.environment.scene"
    for folder,module in pairs({["game/worlds/metal"]="game.worlds.metal.track",["game/worlds/metal/razorline_riot"]="game.worlds.metal.razorline_riot.track"}) do
        local file=assert(io.open(folder.."/circuit.collection"));local text=file:read("*a");file:close()
        local track=require(module)
        local urls=scene.urls({environment={}},track)
        assert(#track.shared_parts>0 and #urls==#track.chunks+#track.shared_parts,'one address for each chunk and each shared part')
        for _,url in ipairs(urls) do
            local id=assert(url:match("^/circuit/([%w_-]+)#model$"),url)
            assert(text:find('id: "'..id..'"',1,true),id..' is not in the scene')
        end
    end
    local plain={id="plain",chunks={{id="a"}}}
    assert(#scene.urls({environment={}},plain)==1,'a track without shared parts has its chunks only')
end
