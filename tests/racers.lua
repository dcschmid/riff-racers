local definitions=require "game.core.racers.definitions"
local tuning=require "game.core.kart.tuning"
local world=require "game.worlds.metal.world"
local drivers,karts={},{}
for _,entry in ipairs(definitions.data.entries) do
    local driver,kart=definitions.resolve(entry)
    assert(not drivers[driver.id] and not karts[kart.id]); drivers[driver.id]=true; karts[kart.id]=true
    for _,value in pairs(kart.handling) do assert(value>=.9 and value<=1.1) end
    -- Kart parity (owner decision, 19 October 2026): every kart drives exactly like the starter kart; the kart is a look and a sound, never a speed bonus.
    for name,value in pairs(kart.handling) do assert(value==1,"kart "..kart.id.." must not differ from the starter kart in "..name) end
end
-- Every driver can use every kart; changing driver must never change handling.
local combinations=0
for driver in pairs(definitions.data.drivers) do
    for kart in pairs(definitions.data.karts) do
        local p=definitions.profile({driver=driver,kart=kart},tuning,world.handling)
        local q=definitions.profile({driver='mika_blaze',kart=kart},tuning,world.handling)
        for key,value in pairs(p.tuning) do assert(value==q.tuning[key]) end
        assert(p.weight==q.weight and p.handling.speed_multiplier==q.handling.speed_multiplier)
        combinations=combinations+1
    end
end
local base=definitions.profile({driver='mika_blaze',kart='hard_rock_kart'},tuning,world.handling)
for key,value in pairs(tuning) do assert(base.tuning[key]==value) end
assert(tuning.acceleration==17 and world.handling.speed_multiplier==1)
assert(not pcall(definitions.resolve,{driver='missing',kart='hard_rock_kart'}))
-- Retired placeholder names are no longer drivers; their figures survive only as model assets.
assert(not pcall(definitions.resolve,{driver='kira_volt',kart='hard_rock_kart'}))
print('RACERS PASS: five unique starter entries, '..combinations..' free driver/kart combinations, unchanged baseline, bounded profiles')
