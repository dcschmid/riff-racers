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
local OFFICIAL={{"mika_blaze","Mika Blaze"},{"daniel_stormforge","Daniel Stormforge"},{"tex_rivers","Tex Rivers"},{"nia_solara","Nia Solara"},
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

-- Assets are optional references. Mika Blaze, Daniel Stormforge, Tex Rivers, Nia Solara, Rhythm Kaur, Zoe Volt, Jax Monroe, Luca Moretti, Leo Cruz, Sage Chen, Valen Koa and Imani Reed have their own figures (all twelve); the placeholder pool was removed.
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
check(own==12,"all twelve drivers have their own model")
check(data.placeholders==nil,"the placeholder driver pool is gone")
check(not pcall(definitions.asset_id,{id="nobody",roster_index=3}),"a driver without an asset fails loudly instead of showing another character")
check(data.drivers.daniel_stormforge.driver_asset=="daniel_stormforge" and not definitions.driver("daniel_stormforge").placeholder,"Daniel Stormforge has a model of his own")
check(data.drivers.tex_rivers.driver_asset=="tex_rivers" and not definitions.driver("tex_rivers").placeholder,"Tex Rivers keeps his model")
check(data.drivers.nia_solara.driver_asset=="nia_solara" and not definitions.driver("nia_solara").placeholder,"Nia Solara keeps her model")
check(data.drivers.rhythm_kaur.driver_asset=="rhythm_kaur" and not definitions.driver("rhythm_kaur").placeholder,"Rhythm Kaur keeps her model")
check(data.drivers.zoe_volt.driver_asset=="zoe_volt" and not definitions.driver("zoe_volt").placeholder,"Zoe Volt keeps her model")
check(data.drivers.jax_monroe.driver_asset=="jax_monroe" and not definitions.driver("jax_monroe").placeholder,"Jax Monroe keeps his model")
check(data.drivers.luca_moretti.driver_asset=="luca_moretti" and not definitions.driver("luca_moretti").placeholder,"Luca Moretti keeps his model")
check(data.drivers.leo_cruz.driver_asset=="leo_cruz" and not definitions.driver("leo_cruz").placeholder,"Leo Cruz keeps his model")
check(data.drivers.sage_chen.driver_asset=="sage_chen" and not definitions.driver("sage_chen").placeholder,"Sage Chen keeps their model")
check(data.drivers.valen_koa.driver_asset=="valen_koa" and not definitions.driver("valen_koa").placeholder,"Valen Koa keeps his model")
check(data.drivers.imani_reed.driver_asset=="imani_reed" and not definitions.driver("imani_reed").placeholder,"Imani Reed keeps her model")
check(definitions.driver("nobody")==nil,"unknown ids resolve to nothing")
-- A defined kart asset wins over the placeholder pairing; a driver without any pairing gets the default kart.
-- (All twelve drivers are fixed pairs now: no free driver is left, so the check is that the fixed kart wins over a differing kart asset)
local own_kart=data.drivers.imani_reed.kart_asset
data.drivers.imani_reed.kart_asset="iron_valkyrie"
local with_kart=roster.resolve(12)[12]
data.drivers.imani_reed.kart_asset=own_kart
check(with_kart.driver=="imani_reed" and with_kart.kart=="neo_soul_kart","a fixed pair keeps its own kart whatever the kart asset says")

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
check(table.concat(names,",")=="Mika Blaze,Daniel Stormforge,Tex Rivers,Nia Solara,Rhythm Kaur,Zoe Volt,Jax Monroe,Luca Moretti,Leo Cruz,Sage Chen,Valen Koa,Imani Reed","names and order of an unshuffled field")
local pair={};for _,e in ipairs(data.race_entries) do pair[e.driver]=e.kart end
-- A driver with a finished kart of their own (`kart_asset`, Mika Blaze's Hard Rock Kart) races it; everyone else follows the pairing.
for _,e in ipairs(unseeded) do check(e.kart==(data.drivers[e.driver].kart_asset or pair[e.driver]) and data.karts[e.kart]~=nil,"karts follow the calibrated pairing or the driver's own kart") end
check(data.drivers.mika_blaze.kart_asset=="hard_rock_kart" and unseeded[1].kart=="hard_rock_kart","Mika Blaze races the Hard Rock Kart in the AI field")
check(data.drivers.daniel_stormforge.kart_asset=="iron_valkyrie" and unseeded[2].kart=="iron_valkyrie","Daniel Stormforge races the Iron Valkyrie in the AI field")
check(data.drivers.tex_rivers.kart_asset=="backroad_kart" and unseeded[3].kart=="backroad_kart","Tex Rivers races the Backroad Kart in the AI field")
check(data.drivers.nia_solara.kart_asset=="indie_pop_kart" and unseeded[4].kart=="indie_pop_kart","Nia Solara races the Indie Pop Kart in the AI field")
for seed=1,25 do check(sorted(field(participants.entries(12,nil,seed)))==OFFICIAL_SET,"every seed fields all twelve") end

-- Whoever the player picks races once, in slot 1, and leaves the AI pool.
for _,pick in ipairs(ids) do
    local e=participants.entries(12,{{driver_id=pick,kart_id="iron_valkyrie"}},731)
    check(#e==12 and sorted(field(e))==OFFICIAL_SET,pick..": still all twelve, once each")
    local want=definitions.paired_kart(pick,"iron_valkyrie")   -- every driver is a fixed pair now: the pick always gets the fixed kart
    check(e[1].driver==pick and e[1].kart==want and e[1].kart_name==data.karts[want].display_name,pick..": the player's choice")
    local ai=0;for i=2,12 do if e[i].driver~=pick then ai=ai+1 end end
    check(ai==11,pick..": eleven AI drivers, no second copy")
end
local two=participants.entries(12,{{driver_id="zoe_volt"},{driver_id="zoe_volt"}},731)
check(sorted(field(two))==OFFICIAL_SET and two[1].driver=="zoe_volt" and two[2].driver~="zoe_volt","two players cannot share a driver")
local coop=participants.entries(12,{{player_slot=1},{player_slot=2}},731)
check(coop[1].driver=="mika_blaze" and coop[2].driver=="daniel_stormforge" and sorted(field(coop))==OFFICIAL_SET,"co-op defaults are slots 01 and 02")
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
local session=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty="headliner",seed=731,humans={{player_slot=1,driver_id="sage_chen",kart_id="iron_valkyrie"}}})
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
    check(definitions.paired_kart("mika_blaze","iron_valkyrie")=="hard_rock_kart","the fixed driver always gets the fixed kart")
    check(definitions.paired_kart("mika_blaze","hard_rock_kart")=="hard_rock_kart","the fixed pair is unchanged")
    check(definitions.paired_kart("daniel_stormforge","hard_rock_kart")~="hard_rock_kart","nobody else may use the fixed kart")
    check(definitions.paired_kart("daniel_stormforge","iron_valkyrie")=="iron_valkyrie","free pairs are untouched")
    -- Tex Rivers and the Backroad Kart are the third fixed pair (true low-poly rebuild 2026-11-09)
    check(data.drivers.tex_rivers.fixed_kart=="backroad_kart" and data.karts.backroad_kart.fixed_driver=="tex_rivers","Tex Rivers and the Backroad Kart declare each other as a fixed pair")
    check(definitions.paired_kart("tex_rivers","iron_valkyrie")=="backroad_kart","Tex Rivers always gets the Backroad Kart")
    check(definitions.paired_kart("nia_solara","backroad_kart")~="backroad_kart","nobody else may use the Backroad Kart")
    -- Rhythm Kaur and the Dance Fusion Kart are another fixed pair (true low-poly rebuild 2026-11-09)
    check(data.drivers.rhythm_kaur.fixed_kart=="dance_fusion_kart" and data.karts.dance_fusion_kart.fixed_driver=="rhythm_kaur","Rhythm Kaur and the Dance Fusion Kart declare each other as a fixed pair")
    check(definitions.paired_kart("rhythm_kaur","iron_valkyrie")=="dance_fusion_kart","Rhythm Kaur always gets the Dance Fusion Kart")
    check(definitions.paired_kart("tex_rivers","dance_fusion_kart")~="dance_fusion_kart","nobody else may use the Dance Fusion Kart")
    local rhythm_field=participants.entries(12,{{driver_id="rhythm_kaur",kart_id="hard_rock_kart"}},731)
    check(rhythm_field[1].driver=="rhythm_kaur" and rhythm_field[1].kart=="dance_fusion_kart","a human Rhythm Kaur always drives the Dance Fusion Kart")
    -- Zoe Volt and the Drum & Bass Kart are the fifth fixed pair (true low-poly rebuild 2026-11-09)
    check(data.drivers.zoe_volt.fixed_kart=="drum_bass_kart" and data.karts.drum_bass_kart.fixed_driver=="zoe_volt","Zoe Volt and the Drum & Bass Kart declare each other as a fixed pair")
    check(definitions.paired_kart("zoe_volt","iron_valkyrie")=="drum_bass_kart","Zoe Volt always gets the Drum & Bass Kart")
    check(definitions.paired_kart("tex_rivers","drum_bass_kart")~="drum_bass_kart","nobody else may use the Drum & Bass Kart")
    local zoe_field=participants.entries(12,{{driver_id="zoe_volt",kart_id="hard_rock_kart"}},731)
    check(zoe_field[1].driver=="zoe_volt" and zoe_field[1].kart=="drum_bass_kart","a human Zoe Volt always drives the Drum & Bass Kart")
    -- Luca Moretti and the Italo Disco Kart are the sixth fixed pair (first build of this driver and kart, 2026-11-09)
    check(data.drivers.luca_moretti.fixed_kart=="italo_disco_kart" and data.karts.italo_disco_kart.fixed_driver=="luca_moretti","Luca Moretti and the Italo Disco Kart declare each other as a fixed pair")
    check(definitions.paired_kart("luca_moretti","iron_valkyrie")=="italo_disco_kart","Luca Moretti always gets the Italo Disco Kart")
    check(definitions.paired_kart("tex_rivers","italo_disco_kart")~="italo_disco_kart","nobody else may use the Italo Disco Kart")
    local luca_field=participants.entries(12,{{driver_id="luca_moretti",kart_id="hard_rock_kart"}},731)
    check(luca_field[1].driver=="luca_moretti" and luca_field[1].kart=="italo_disco_kart","a human Luca Moretti always drives the Italo Disco Kart")
    -- Leo Cruz and the Latin Pop Kart are the ninth fixed pair (first build of this driver and kart, 2026-11-10)
    check(data.drivers.leo_cruz.fixed_kart=="latin_pop_kart" and data.karts.latin_pop_kart.fixed_driver=="leo_cruz","Leo Cruz and the Latin Pop Kart declare each other as a fixed pair")
    check(definitions.paired_kart("leo_cruz","iron_valkyrie")=="latin_pop_kart","Leo Cruz always gets the Latin Pop Kart")
    check(definitions.paired_kart("tex_rivers","latin_pop_kart")~="latin_pop_kart","nobody else may use the Latin Pop Kart")
    local leo_field=participants.entries(12,{{driver_id="leo_cruz",kart_id="hard_rock_kart"}},731)
    check(leo_field[1].driver=="leo_cruz" and leo_field[1].kart=="latin_pop_kart","a human Leo Cruz always drives the Latin Pop Kart")
    -- Sage Chen and the Lo-fi Kart are the tenth fixed pair (first build of this driver and kart, 2026-11-10)
    check(data.drivers.sage_chen.fixed_kart=="lofi_kart" and data.karts.lofi_kart.fixed_driver=="sage_chen","Sage Chen and the Lo-fi Kart declare each other as a fixed pair")
    check(definitions.paired_kart("sage_chen","iron_valkyrie")=="lofi_kart","Sage Chen always gets the Lo-fi Kart")
    check(definitions.paired_kart("tex_rivers","lofi_kart")~="lofi_kart","nobody else may use the Lo-fi Kart")
    local sage_field=participants.entries(12,{{driver_id="sage_chen",kart_id="hard_rock_kart"}},731)
    check(sage_field[1].driver=="sage_chen" and sage_field[1].kart=="lofi_kart","a human Sage Chen always drives the Lo-fi Kart")
    -- Valen Koa and the Percussion Kart are the eleventh fixed pair (first build of this driver and kart, 2026-11-10)
    check(data.drivers.valen_koa.fixed_kart=="percussion_kart" and data.karts.percussion_kart.fixed_driver=="valen_koa","Valen Koa and the Percussion Kart declare each other as a fixed pair")
    check(definitions.paired_kart("valen_koa","iron_valkyrie")=="percussion_kart","Valen Koa always gets the Percussion Kart")
    check(definitions.paired_kart("tex_rivers","percussion_kart")~="percussion_kart","nobody else may use the Percussion Kart")
    local valen_field=participants.entries(12,{{driver_id="valen_koa",kart_id="hard_rock_kart"}},731)
    check(valen_field[1].driver=="valen_koa" and valen_field[1].kart=="percussion_kart","a human Valen Koa always drives the Percussion Kart")
    -- Imani Reed and the Neo Soul Kart are the twelfth and last fixed pair (first build of this driver and kart, 2026-11-10)
    check(data.drivers.imani_reed.fixed_kart=="neo_soul_kart" and data.karts.neo_soul_kart.fixed_driver=="imani_reed","Imani Reed and the Neo Soul Kart declare each other as a fixed pair")
    check(definitions.paired_kart("imani_reed","iron_valkyrie")=="neo_soul_kart","Imani Reed always gets the Neo Soul Kart")
    check(definitions.paired_kart("tex_rivers","neo_soul_kart")~="neo_soul_kart","nobody else may use the Neo Soul Kart")
    local imani_field=participants.entries(12,{{driver_id="imani_reed",kart_id="hard_rock_kart"}},731)
    check(imani_field[1].driver=="imani_reed" and imani_field[1].kart=="neo_soul_kart","a human Imani Reed always drives the Neo Soul Kart")
    local field=participants.entries(12,{{driver_id="tex_rivers",kart_id="hard_rock_kart"}},731)
    check(field[1].driver=="tex_rivers" and field[1].kart~="hard_rock_kart","a human who picks the fixed kart for another driver does not get it")
    local mika=0;for _,e in ipairs(field) do if e.driver=="mika_blaze" then mika=mika+1;check(e.kart=="hard_rock_kart","Mika Blaze in the AI field drives the Hard Rock Kart") end end
    check(mika==1,"Mika Blaze is in the field once")
end

print(string.format("ROSTER PASS: %d assertions: twelve official drivers, stable ids and slots, placeholders, unique fields, AI control and save fallbacks",checks))
return checks

