-- The official twelve-driver roster (docs/roster.md): permanent ids, stable slots and display names, placeholder fallbacks for
-- assets that do not exist yet, a field that never repeats a driver, AI control of everyone the player did not choose,
-- old-save fallbacks and the names shown by results and the HUD. Pure Lua; a native race is ./tools/defold smoke.
local definitions=require "game.core.racers.definitions"
local roster=require "game.core.racers.roster"
local participants=require "game.core.race.participants"
local profile=require "game.core.progression.profile"
local quality=require "game.core.ai.quality"
local difficulty=require "game.core.race.difficulty"
local personalities=require "game.content.foundation.personalities"
local standings=require "game.core.results.standings"
local triggers=require "game.ui.hud.triggers"
local sample=require "game.ui.hud.sample"
local runtime=require "game.main.runtime"
local fixtures=require "tests.fixtures"
local world=require "game.worlds.metal.world"
local data=definitions.data
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end

-- The canon. This list is the single statement of who races in Riff Racers; changing it is a design decision, not a refactor.
local OFFICIAL={{"mika_blaze","Mika Blaze"},{"kira_pulse","Kira Pulse"},{"tex_rivers","Tex Rivers"},{"nia_solara","Nia Solara"},
    {"rhythm_kaur","Rhythm Kaur"},{"zoe_volt","Zoe Volt"},{"jax_monroe","Jax Monroe"},{"luca_moretti","Luca Moretti"},
    {"leo_cruz","Leo Cruz"},{"sage_chen","Sage Chen"},{"valen_koa","Valen Koa"},{"imani_reed","Imani Reed"}}
local ids={};for slot,row in ipairs(OFFICIAL) do ids[slot]=row[1] end
local function sorted(set) local out={};for id in pairs(set) do out[#out+1]=id end;table.sort(out);return table.concat(out,",") end
local function set_of(list,key) local out={};for _,e in ipairs(list) do out[key and e[key] or e]=true end;return out end
local OFFICIAL_SET=sorted(set_of(ids))

local defined=0;for _ in pairs(data.drivers) do defined=defined+1 end
check(defined==12 and #definitions.order==12,"exactly twelve drivers are defined")
for slot,row in ipairs(OFFICIAL) do
    local d=data.drivers[row[1]]
    check(d and definitions.order[slot]==row[1],"slot "..slot.." belongs to "..row[1])
    check(d.id==row[1] and d.roster_index==slot and d.display_name==row[2] and d.available==true,row[1].." identity")
    check(definitions.driver(row[1]).display_name==row[2],"the merged view keeps the identity")
end

-- Assets are optional references. Mika Blaze, Kira Pulse, Tex Rivers, Nia Solara, Rhythm Kaur and Zoe Volt have their own figures; everyone else shows a generic placeholder that exists.
local own=0
for _,id in ipairs(definitions.order) do
    local driver=definitions.driver(id)
    local asset=data.driver_assets[driver.asset_id]
    check(asset and driver.factory==asset.factory and driver.model==asset.model,id.." resolves to an existing figure")
    check(driver.id==id and driver.display_name==data.drivers[id].display_name,"the asset never overrides identity")
    if data.drivers[id].driver_asset then own=own+1 end
    check(driver.placeholder==(data.drivers[id].driver_asset==nil),id.." placeholder flag")
end
check(definitions.driver("mika_blaze").asset_id=="mika_blaze" and not definitions.driver("mika_blaze").placeholder,"Mika Blaze keeps her model")
check(own>=6 and definitions.driver("jax_monroe").placeholder,"a driver without an asset falls back to the placeholder pool")
check(data.drivers.kira_pulse.driver_asset=="kira_pulse" and not definitions.driver("kira_pulse").placeholder,"Kira Pulse keeps her model")
check(data.drivers.tex_rivers.driver_asset=="tex_rivers" and not definitions.driver("tex_rivers").placeholder,"Tex Rivers keeps his model")
check(data.drivers.nia_solara.driver_asset=="nia_solara" and not definitions.driver("nia_solara").placeholder,"Nia Solara keeps her model")
check(data.drivers.rhythm_kaur.driver_asset=="rhythm_kaur" and not definitions.driver("rhythm_kaur").placeholder,"Rhythm Kaur keeps her model")
check(data.drivers.zoe_volt.driver_asset=="zoe_volt" and not definitions.driver("zoe_volt").placeholder,"Zoe Volt keeps her model")
check(definitions.driver("nobody")==nil,"unknown ids resolve to nothing")
-- A defined kart asset wins over the placeholder pairing; a driver without any pairing gets the default kart.
-- (Mika Blaze, Kira Pulse and Tex Rivers are fixed pairs, so a free driver is used for this check)
local own_kart=data.drivers.nia_solara.kart_asset
data.drivers.nia_solara.kart_asset="static_spark"
local with_kart=roster.resolve(12)[4]
data.drivers.nia_solara.kart_asset=own_kart
check(with_kart.driver=="nia_solara" and with_kart.kart=="static_spark","a driver's own kart asset is used")

-- The field: every driver exactly once, official names, calibrated kart pairing, human slots first.
local function field(entries)
    local seen,names={},{}
    for _,e in ipairs(entries) do
        check(not seen[e.driver],"driver "..e.driver.." appears once");seen[e.driver]=true
        check(e.display_name==data.drivers[e.driver].display_name and e.driver_name==e.display_name,"entry names come from the roster")
        check(e.personality_variant==nil and e.duplicate==nil,"no variant or duplicate bookkeeping")
        names[#names+1]=e.display_name
    end
    return seen,names
end
local entries=participants.entries(12,nil,731)
check(#entries==12 and sorted(field(entries))==OFFICIAL_SET,"twelve different racers, the official roster")
check(entries[1].driver=="mika_blaze","the default player is Mika Blaze")
local unseeded=participants.entries(12)
local names={};for i,e in ipairs(unseeded) do names[i]=e.display_name end
check(table.concat(names,",")=="Mika Blaze,Kira Pulse,Tex Rivers,Nia Solara,Rhythm Kaur,Zoe Volt,Jax Monroe,Luca Moretti,Leo Cruz,Sage Chen,Valen Koa,Imani Reed","names and order of an unshuffled field")
local pair={};for _,e in ipairs(data.race_entries) do pair[e.driver]=e.kart end
-- A driver with a finished kart of their own (`kart_asset`, Mika Blaze's Hard Rock Kart) races it; everyone else follows the pairing.
for _,e in ipairs(unseeded) do check(e.kart==(data.drivers[e.driver].kart_asset or pair[e.driver]) and data.karts[e.kart]~=nil,"karts follow the calibrated pairing or the driver's own kart") end
check(data.drivers.mika_blaze.kart_asset=="hard_rock_kart" and unseeded[1].kart=="hard_rock_kart","Mika Blaze races the Hard Rock Kart in the AI field")
check(data.drivers.kira_pulse.kart_asset=="pulse_kart" and unseeded[2].kart=="pulse_kart","Kira Pulse races the Pulse Kart in the AI field")
check(data.drivers.tex_rivers.kart_asset=="backroad_kart" and unseeded[3].kart=="backroad_kart","Tex Rivers races the Backroad Kart in the AI field")
check(data.drivers.nia_solara.kart_asset=="indie_pop_kart" and unseeded[4].kart=="indie_pop_kart","Nia Solara races the Indie Pop Kart in the AI field")
for seed=1,25 do check(sorted(field(participants.entries(12,nil,seed)))==OFFICIAL_SET,"every seed fields all twelve") end

-- Whoever the player picks races once, in slot 1, and leaves the AI pool.
for _,pick in ipairs(ids) do
    local e=participants.entries(12,{{driver_id=pick,kart_id="ironclad"}},731)
    check(#e==12 and sorted(field(e))==OFFICIAL_SET,pick..": still all twelve, once each")
    local want=definitions.paired_kart(pick,"ironclad")   -- a free pick keeps its kart, the fixed pair (Mika Blaze) always gets hers
    check(e[1].driver==pick and e[1].kart==want and e[1].kart_name==data.karts[want].display_name,pick..": the player's choice")
    local ai=0;for i=2,12 do if e[i].driver~=pick then ai=ai+1 end end
    check(ai==11,pick..": eleven AI drivers, no second copy")
end
local two=participants.entries(12,{{driver_id="zoe_volt"},{driver_id="zoe_volt"}},731)
check(sorted(field(two))==OFFICIAL_SET and two[1].driver=="zoe_volt" and two[2].driver~="zoe_volt","two players cannot share a driver")
local coop=participants.entries(12,{{player_slot=1},{player_slot=2}},731)
check(coop[1].driver=="mika_blaze" and coop[2].driver=="kira_pulse" and sorted(field(coop))==OFFICIAL_SET,"co-op defaults are slots 01 and 02")
check(not pcall(participants.entries,12,{{driver_id="kira_volt"}},731),"a retired placeholder name is not a driver")
check(not pcall(participants.entries,12,{{kart_id="missing"}},731),"an unknown kart fails loudly")

-- Smaller fields (fixture grid, capped tracks) never repeat a driver either.
local small=participants.entries(5,{{driver_id="leo_cruz"}},731)
check(#small==5 and small[1].driver=="leo_cruz",small[1].driver)
field(small)
local starters=participants.entries(5)
-- The starter entries keep the calibrated pairing; a driver with a kart of their own (`kart_asset`) races that kart instead.
for i,e in ipairs(starters) do check(e.driver==data.entries[i].driver and e.kart==(data.drivers[e.driver].kart_asset or data.entries[i].kart),"fixture grid is the starter entries") end
local seven=participants.entries(7,{{driver_id="mika_blaze"}},9)
field(seven);check(#seven==7,"capped grid")
-- An unavailable driver is out of the field; the roster cannot be over-subscribed.
data.drivers.zoe_volt.available=false
local eleven=roster.resolve(11)
local ok_unavailable=sorted(field(eleven)):find("zoe_volt")==nil and #eleven==11
local oversubscribed=pcall(roster.resolve,12)
local picked=roster.resolve(12-1,{{driver_id="zoe_volt"}})[1].driver
data.drivers.zoe_volt.available=true
check(ok_unavailable and not oversubscribed and picked~="zoe_volt","unavailable drivers do not race")

-- Every driver has exactly one calibrated AI profile under their id.
local personality_ids={};for id in pairs(personalities) do personality_ids[id]=true end
check(sorted(personality_ids)==OFFICIAL_SET,"one AI profile per official driver")
local config=quality.config(world.ai,difficulty.get("headliner"),entries,731)
local identities={}
for i,p in ipairs(config.personalities) do check(p.identity==entries[i].driver and not identities[p.identity],"AI profile follows the driver id");identities[p.identity]=true end

-- A race: twelve racers, the player on the chosen driver, eleven AI drivers that actually drive.
local session=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty="headliner",seed=731,humans={{player_slot=1,driver_id="sage_chen",kart_id="riff_runner"}}})
check(#session.karts==12 and #session.entries==12 and #session.race.drivers==12,"twelve racers")
check(sorted(field(session.entries))==OFFICIAL_SET and session.entries[1].driver=="sage_chen","no second Sage Chen")
local ai=0;for _,p in ipairs(session.participants) do if p.type=="ai" then ai=ai+1 end end
check(ai==11 and #session.humans==1 and session.participants[1].type=="human","one human, eleven AI")
session.race.phase="racing"
for _=1,300 do runtime.step(session,nil,1/60,true) end
local moving=0;for i=2,12 do if session.karts[i].speed>1 then moving=moving+1 end end
check(moving==11,"all eleven AI drivers drive, moving "..moving)
local rows=standings.snapshot(session)
local shown={};for _,r in ipairs(rows) do shown[#shown+1]=r.driver_name;check(r.driver_id and r.driver_name==data.drivers[r.driver_id].display_name,"results show the roster name") end
check(#rows==12 and #shown==12,"twelve result rows")

-- HUD names: the same display names, in roster order.
local hud=sample.session({drivers=12})
for i,id in ipairs(ids) do check(triggers.name_of(hud,i)==OFFICIAL[i][2]:upper(),"HUD name of slot "..i) end

-- Old saves: retired placeholder ids are ignored, everything official is unlocked from the start.
local legacy=profile.sanitize({equipped={driver="kira_volt"},unlocks={driver={kira_volt=true,driver_01=true}}})
check(legacy.equipped==nil,"the removed Garage loadout of an old save is dropped")
for _,id in ipairs(ids) do check(legacy.unlocks.driver[id]==true,id.." is unlocked") end
-- Solo has no selection screen: the player is the first starter driver on that driver's own kart.
local player=roster.default_player()
check(player.driver=="mika_blaze" and player.kart=="hard_rock_kart" and data.karts[player.kart]~=nil,"the default player is Mika Blaze on the Hard Rock Kart")

-- Mika Blaze and the Hard Rock Kart are a fixed pair (owner decision 2026-11-08): the kart's cockpit and the driver's seated clips are authored together.
do
    local definitions=require "game.core.racers.definitions"
    local d=data.drivers.mika_blaze;local k=data.karts.hard_rock_kart
    check(d.fixed_kart=="hard_rock_kart" and k.fixed_driver=="mika_blaze","Mika Blaze and the Hard Rock Kart declare each other as a fixed pair")
    check(definitions.paired_kart("mika_blaze","riff_runner")=="hard_rock_kart","the fixed driver always gets the fixed kart")
    check(definitions.paired_kart("mika_blaze","hard_rock_kart")=="hard_rock_kart","the fixed pair is unchanged")
    check(definitions.paired_kart("kira_pulse","hard_rock_kart")~="hard_rock_kart","nobody else may use the fixed kart")
    check(definitions.paired_kart("kira_pulse","pulse_kart")=="pulse_kart","free pairs are untouched")
    -- Tex Rivers and the Backroad Kart are the third fixed pair (true low-poly rebuild 2026-11-09)
    check(data.drivers.tex_rivers.fixed_kart=="backroad_kart" and data.karts.backroad_kart.fixed_driver=="tex_rivers","Tex Rivers and the Backroad Kart declare each other as a fixed pair")
    check(definitions.paired_kart("tex_rivers","ironclad")=="backroad_kart","Tex Rivers always gets the Backroad Kart")
    check(definitions.paired_kart("nia_solara","backroad_kart")~="backroad_kart","nobody else may use the Backroad Kart")
    local field=participants.entries(12,{{driver_id="tex_rivers",kart_id="hard_rock_kart"}},731)
    check(field[1].driver=="tex_rivers" and field[1].kart~="hard_rock_kart","a human who picks the fixed kart for another driver does not get it")
    local mika=0;for _,e in ipairs(field) do if e.driver=="mika_blaze" then mika=mika+1;check(e.kart=="hard_rock_kart","Mika Blaze in the AI field drives the Hard Rock Kart") end end
    check(mika==1,"Mika Blaze is in the field once")
end

print(string.format("ROSTER PASS: %d assertions: twelve official drivers, stable ids and slots, placeholders, unique fields, AI control and save fallbacks",checks))
return checks

