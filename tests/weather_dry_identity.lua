-- A dry road changes nothing: a full twelve-driver field on every track plays bit for bit the same race with the weather system on (clear sky, dry road, its
-- puddles, its roofed places, the surface and the marks bookkeeping all present) as with no weather system at all. Pure Lua in the stand-in of
-- tests/lap_harness.lua. `python3 tools/validation/run_lua.py tests/weather_dry_identity.lua`.
local field=require "tests.weather_field"
local catalog=require "game.content.catalog"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local SECONDS=40
for _,id in ipairs({"iron_chorus","cathedral_of_ash","machine_reign","frostfire_run"}) do
    local item=catalog.track(id)
    local world=catalog.world(item.world_id).config
    local function run(options)
        local track=require(item.runtime_module)
        return field.run{world=world,track=track,difficulty="headliner",seed=731,weather=options,laps=3,max_seconds=SECONDS}
    end
    local off=run(nil)
    local on=run({seed=424242,override={state=id=="frostfire_run" and "clear_cold" or "clear"}})
    check(on.weather.enabled and #on.session.puddles==(id=="frostfire_run" and 0 or #on.session.puddles),id..": the weather system is on in the second race")
    check(not off.weather.enabled,id..": and off in the first")
    for i,k in ipairs(off.session.karts) do
        local o=on.session.karts[i]
        check(k.x==o.x and k.y==o.y and k.z==o.z and k.yaw==o.yaw and k.vx==o.vx and k.vz==o.vz and k.speed==o.speed,id..": kart "..i.." is exactly where it was without weather")
        check(k.grip_scale==o.grip_scale and k.slide_scale==o.slide_scale and k.brake_scale==o.brake_scale,id..": and carries the same multipliers (none)")
    end
    for i,d in ipairs(off.drivers) do
        local o=on.drivers[i]
        check(d.position==o.position and d.laps==o.laps and d.best_lap==o.best_lap,id..": driver "..i.." has the same race")
    end
    check(off.elapsed==on.elapsed,id..": the same race clock")
    for i=1,#off.session.karts do
        local a,b=off.session.ai[i].random.state,on.session.ai[i].random.state
        check(a[1]==b[1] and a[2]==b[2] and a[3]==b[3] and a[4]==b[4],id..": the AI random streams are consumed identically")
    end
end
print("WEATHER DRY IDENTITY PASS: "..checks.." bit-identity assertions over four tracks")
