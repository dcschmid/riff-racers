local definitions=require "game.core.racers.definitions"
local tuning=require "game.core.kart.tuning"
local world=require "game.worlds.metal.world"
local drivers,karts={},{}
for _,entry in ipairs(definitions.data.entries) do
    local driver,kart=definitions.resolve(entry)
    assert(not drivers[driver.id] and not karts[kart.id]); drivers[driver.id]=true; karts[kart.id]=true
    for _,value in pairs(kart.handling) do assert(value>=.9 and value<=1.1) end
end
-- Every driver can use every kart; changing driver must never change handling.
for driver in pairs(definitions.data.drivers) do
    for kart in pairs(definitions.data.karts) do
        local p=definitions.profile({driver=driver,kart=kart},tuning,world.handling)
        local q=definitions.profile({driver='kira_volt',kart=kart},tuning,world.handling)
        for key,value in pairs(p.tuning) do assert(value==q.tuning[key]) end
        assert(p.weight==q.weight and p.handling.speed_multiplier==q.handling.speed_multiplier)
    end
end
local base=definitions.profile({driver='kira_volt',kart='riff_runner'},tuning,world.handling)
for key,value in pairs(tuning) do assert(base.tuning[key]==value) end
assert(tuning.acceleration==17 and world.handling.speed_multiplier==1)
assert(not pcall(definitions.resolve,{driver='missing',kart='riff_runner'}))
print('RACERS PASS: five unique defaults, 25 free combinations, unchanged baseline, bounded profiles')
