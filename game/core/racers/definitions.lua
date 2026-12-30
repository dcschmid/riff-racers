local data=require "game.content.racers"
local M={data=data,order={}}
-- The official roster (docs/roster.md). `drivers` holds identities only: the permanent id, the roster slot (01..12) and
-- the display name. Models live in `driver_assets`; every official driver has its own `driver_asset` (the placeholder pool was removed once the twelfth model was in).
for id,d in pairs(data.drivers) do M.order[d.roster_index]=id end       -- order[slot] = driver id
function M.available(id) local d=data.drivers[id];return d~=nil and d.available~=false end
-- The name for narrow places (name plates, tiles, the pit line): a long name declares its own short form in racers.json.
function M.short_name(id) local d=data.drivers[id];return d and (d.short_name or d.display_name) or id end
-- Model asset in use for a driver; the second value is the old placeholder flag and is always false now (kept so callers keep working).
function M.asset_id(driver)
    assert(driver.driver_asset,"driver "..tostring(driver.id).." has no driver_asset")
    return driver.driver_asset,false
end
local views={}
-- Identity merged with the visual definition of its asset: id, roster_index, display_name, available + model, factory,
-- colors, animated, motion_clips, plus asset_id and placeholder. Cached; treat as read-only.
function M.driver(id)
    local d=data.drivers[id]
    if not d then return nil end
    local view=views[id]
    if not view then
        local asset_id,placeholder=M.asset_id(d)
        view={}
        for k,v in pairs(data.driver_assets[asset_id]) do view[k]=v end
        for k,v in pairs(d) do view[k]=v end
        view.asset_id,view.placeholder=asset_id,placeholder
        views[id]=view
    end
    return view
end
-- A fixed driver/kart pair (`fixed_kart` on a driver, `fixed_driver` on a kart; owner decision 2026-11-08, docs/roster.md): the kart's cockpit and the driver's seated
-- model and clips are authored together, so the fixed driver always drives the fixed kart and nobody else may use it. Returns the kart a driver really gets.
-- `game/core/racers/roster.lua` applies it to every field it builds (player choices and the AI pairing alike); `resolve` stays a plain lookup.
function M.paired_kart(driver_id,kart_id)
    local d,k=data.drivers[driver_id],data.karts[kart_id]
    if d and d.fixed_kart then return d.fixed_kart end
    if k and k.fixed_driver and k.fixed_driver~=driver_id then return (d and d.kart_asset) or data.entries[1].kart end
    return kart_id
end
function M.resolve(entry)
    local driver,kart=M.driver(entry.driver),data.karts[entry.kart]
    assert(driver and kart,"Unknown race entry driver/kart")
    return driver,kart
end
-- The AI field's performance kart. Every AI driver is shown on its own kart (race_entries) but performs like the starter kart. Since the 19 October 2026
-- owner decision every kart's handling is the starter kart's anyway (tests/racers.lua), so this is the guard that keeps it so if a kart table ever differs again.
-- (Before that a field whose karts differed by 3% split into a fast and a slow class: four fast-kart drivers won 17 of 17 Legendary races.)
M.performance_kart=data.entries[1].kart       -- the starter kart (the old Riff Runner reference kart was removed on 2026-11-10)
function M.profile(entry,base,world,neutral)
    if neutral and entry.kart~=M.performance_kart then
        local own=M.profile(entry,base,world)
        local reference=M.profile({driver=entry.driver,kart=M.performance_kart},base,world)
        reference.weight=own.weight
        return reference
    end
    local _,kart=M.resolve(entry)
    local h=kart.handling; local t={}; local w={}
    for k,v in pairs(base) do t[k]=v end
    for k,v in pairs(world) do w[k]=v end
    t.acceleration=t.acceleration*h.acceleration
    t.steering_strength=t.steering_strength*h.steering
    t.drift_charge_rate=t.drift_charge_rate*h.drift
    t.drift_boost_duration=t.drift_boost_duration*h.boost_retention
    w.speed_multiplier=(w.speed_multiplier or 1)*h.speed
    w.grip_multiplier=(w.grip_multiplier or 1)*h.grip
    return {tuning=t,handling=w,weight=h.weight}
end
return M
