-- Development-only model assembly review; shipping configurations ignore overrides.
local M={}
local build=require "game.core.build_info"
local catalog=require "game.content.racers"
function M.apply(options)
    local driver=build.dev_config("racing.review_driver","")
    local kart=build.dev_config("racing.review_kart","")
    local coop=build.dev_config("racing.review_coop","0")=="1"
    if driver=="" and kart=="" and not coop then return options end
    assert(driver=="" or catalog.drivers[driver],"Unknown review driver: "..driver)
    assert(kart=="" or catalog.karts[kart],"Unknown review kart: "..kart)
    options.humans=options.humans or {{player_slot=1}}
    if driver~="" then options.humans[1].driver_id=driver end
    if kart~="" then options.humans[1].kart_id=kart end
    if coop then
        options.mode="coop"
        local second=catalog.entries[2]
        options.humans[2]=options.humans[2] or {player_slot=2,driver_id=second.driver,kart_id=second.kart}
    end
    return options
end
return M
