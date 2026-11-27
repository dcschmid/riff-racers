-- S4-33: the group controls of the mix. The REAL audio service (game/core/audio/service.lua) and the REAL registry against an independent model of what the engine's group table must hold, driven by
-- random sequences of everything the game does to a group: the five sliders (also nonsense values), the focus, banks attached and released, a preview, the reset of the settings, a mute and its undoing.
--   python3 tools/validation/run_lua.py tests/audio_group_stress.lua
-- The model is written from the documented contract (docs/engineering/audio-sprint-4/audio-bus-map.md), not from the service's code:
--   master    = the slider, 0 while the window has no focus and `audio.mute_unfocused` is on
--   music, ui = the slider (pushed at once, whatever is attached)
--   sfx, ambience = the slider, pushed at once only while an attached bank carries a sound of that group; a bank that is attached carries the slider's value to the engine the moment it is attached
-- Development only: with the global GROUP_STRESS_STEPS the length of the random run can be set.
hash=function(value) return value end
msg={url=function(_,object,component) return object..'#'..component end}
go={set=function() end,delete=function() end}
local native={}                       -- the engine's group table: what the last set_group_gain wrote
local writes=0
local play_id,plays=0,{}
sound={set_group_gain=function(group,value) writes=writes+1;native[group]=value end,
    get_group_gain=function(group) return native[group] end,
    play=function(url,options,callback) play_id=play_id+1;plays[#plays+1]={url=url,options=options,id=play_id,callback=callback};return play_id end,
    stop=function() end,pause=function() end,set_gain=function() end,set_pan=function() end}
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number" and math.abs(a-b)<=1e-12,(why or "").." ("..tostring(a).." / "..tostring(b)..")") end

local service=require 'game.core.audio.service'
local registry=require 'game.content.audio.sounds'
local voices=service.voices
local GROUPS={"master","music","sfx","ambience","ui"}
local SLIDERS={"master","music","sfx","ambience","ui"}

-- 1. the routing of the registry: every sound has a bus and a known group; the groups a bank carries are the ones the contract says ---------------------------------------------------------------------------------
local carried={}                      -- bank -> set of groups, from the registry alone
local group_count={}
do
    local known={master=true,music=true,sfx=true,ambience=true,ui=true}
    for id,def in pairs(registry) do
        local group=def.group or def.category
        check(known[group] and group~="master","the group of "..id.." is one of the four sound groups: "..tostring(group))
        carried[def.bank]=carried[def.bank] or {}
        carried[def.bank][group]=true
        group_count[group]=(group_count[group] or 0)+1
        if def.category~="music" then
            check(def.bus~=nil,"every non-music sound has a bus: "..id)
        end
        -- the budget category and the mixer group differ only for the crowd's one-shots (sfx budget, ambience mix)
        if group~=def.category then
            check(def.bus=="crowd" and def.category=="sfx" and group=="ambience" and not def.loop,"only the crowd's one-shots are mixed away from their budget class: "..id)
        end
    end
    check(carried.ui.ui and carried.ui.ambience and not carried.ui.sfx,"the ui bank carries ui and the podium cheer's ambience, no sfx")
    check(carried.race.sfx and carried.race.ambience,"the race bank carries sfx and the rain's ambience")
    check(carried.iron_chorus.ambience and not carried.iron_chorus.sfx,"a world bank carries ambience only")
    check(carried.metal_world_1.ambience and not carried.metal_world_1.sfx,"a world bank carries ambience only")
    for _,id in ipairs({"crowd_start_swell","crowd_last_lap_swell","crowd_finish_swell","crowd_podium_cheer"}) do
        check(registry[id].group=="ambience" and registry[id].category=="sfx","the crowd's one-shot "..id.." is mixed in ambience and counted in the sfx budget")
    end
end

-- 2. the contract's own cases, one by one -------------------------------------------------------------------------------------------------------------------------------------------------------------------
local function reset_engine() for k in pairs(native) do native[k]=nil end end
local function fresh()
    reset_engine()
    for _,bank in ipairs({"ui","race","iron_chorus","metal_world_1"}) do service.detach(bank) end
    for _,c in ipairs(SLIDERS) do service.volumes[c]=1 end
    service.focused=true
end
do
    -- defaults: every slider starts at 1 (the schema's defaults)
    fresh()
    for _,c in ipairs(SLIDERS) do close(service.volumes[c],1,"default of "..c) end
    local schema=io.open("game/core/preferences/schema.lua"):read("*a")
    for _,c in ipairs(SLIDERS) do check(schema:find('add%("audio","'..c..'","slider"[^\n]*,1,{min=0,max=1,step=.05}%)')~=nil,"the schema's default of "..c.." is 1 on 0..1 in steps of 0.05") end

    -- a slider is clamped to 0..1
    service.set_category_volume("music",-3);close(service.volumes.music,0,"below 0 is 0")
    service.set_category_volume("music",7);close(service.volumes.music,1,"above 1 is 1")
    close(native.music,1,"and the group got it")
    service.set_category_volume("music",.35);service.set_category_volume("music",0/0);close(service.volumes.music,.35,"NaN keeps the stored level");close(native.music,.35,"and the engine never gets it")
    check(not pcall(service.set_category_volume,"engines",.5),"a bus is not a slider: setting 'engines' is refused")
    check(not pcall(service.set_category_volume,"nonsense",.5),"an unknown group is refused")

    -- music and ui reach the engine at once, whatever is attached
    fresh()
    service.set_category_volume("music",.4);service.set_category_volume("ui",.3)
    close(native.music,.4,"music, nothing attached");close(native.ui,.3,"ui, nothing attached")

    -- sfx and ambience wait for a bank that carries them, and a bank brings the stored value along
    fresh()
    service.set_category_volume("sfx",.5);service.set_category_volume("ambience",.25)
    check(native.sfx==nil and native.ambience==nil,"nothing attached: sfx and ambience are not pushed (the engine does not know the groups yet)")
    service.attach("race","main:/main#",{})
    close(native.sfx,.5,"the race bank carries the stored sfx");close(native.ambience,.25,"and the stored ambience (the rain)")
    service.set_category_volume("sfx",.75);close(native.sfx,.75,"now a slider move reaches the engine")
    service.detach("race")
    service.set_category_volume("sfx",.1)
    close(native.sfx,.75,"after the bank is gone the move waits (the engine keeps the old value, harmless: nothing plays)")
    service.attach("iron_chorus","main:/main#",{})
    close(native.ambience,.25,"a world bank pushes ambience")
    check(native.sfx==.75,"and does not touch sfx")
    service.attach("race","main:/main#",{})
    close(native.sfx,.1,"the next race bank brings the stored value")

    -- the podium cheer: the ui bank carries ambience, so the ambience slider reaches a menu scene
    fresh()
    service.set_category_volume("ambience",.6)
    service.attach("ui","app:/app#",{})
    close(native.ambience,.6,"the ui bank (always attached) pushes ambience: the podium cheer follows the ambience slider")
    service.set_category_volume("ambience",.2);close(native.ambience,.2,"and the slider moves it")

    -- master: the focus gate
    fresh()
    service.set_category_volume("master",.7);close(native.master,.7,"master")
    service.focus_gain(false);close(native.master,0,"no focus: master is 0")
    service.set_category_volume("master",.4);close(native.master,0,"a slider move while unfocused does not unmute")
    service.focus_gain(true);close(native.master,.4,"focus back: master is the slider")
    service.focus_gain(true);close(native.master,.4,"and again")

    -- reset: all sliders to 1 brings every pushed group to 1
    fresh()
    service.attach("ui","app:/app#",{});service.attach("race","main:/main#",{})
    for i,c in ipairs(SLIDERS) do service.set_category_volume(c,.1*i) end
    for _,c in ipairs(SLIDERS) do service.set_category_volume(c,1) end
    for _,g in ipairs(GROUPS) do close(native[g],1,"after the reset "..g.." is 1") end

    -- preview: apply_group pushes a stored value for a group no bank carries yet, and says so
    fresh()
    service.volumes.sfx=.35
    check(service.apply_group("sfx")==true,"apply_group pushes")
    close(native.sfx,.35,"the preview's group now holds the slider")
    check(service.apply_group("engines")==false,"apply_group of a bus is refused")
end

-- 3. mute and its undoing: a group at 0 starts nothing a player could hear through play_ui, and a restore brings every sound back ------------------------------------------------------------------------------------
do
    fresh()
    local urls={};for id,def in pairs(registry) do if def.bank=="ui" then urls[id]="ui#"..id end end
    service.attach("ui","app:/app#",urls)
    service.ui_gate=require("game.core.audio.ui_cue").new()
    local clock=0
    local function advance(dt) clock=clock+dt;service.update(dt);for _,p in ipairs(plays) do if not p.done and p.callback then p.done=true;p.callback(nil,nil,{play_id=p.id}) end end end
    local function heard(id,options) local before=#plays;local h=service.play_ui(id,options);advance(1.5);return #plays>before end
    check(heard("navigate"),"ui and ambience at 1: the click sounds")
    check(heard("crowd_podium_cheer"),"the cheer sounds")
    service.set_category_volume("ui",0)
    check(not heard("navigate"),"ui at 0: the click starts no voice")
    check(heard("crowd_podium_cheer"),"ui at 0: the podium cheer is mixed in ambience and still sounds (S4-32 muted it by the wrong slider)")
    service.set_category_volume("ui",1);service.set_category_volume("ambience",0)
    check(heard("navigate"),"ambience at 0: the click sounds")
    check(not heard("crowd_podium_cheer"),"ambience at 0: the podium cheer starts no voice: the Ambience slider carries the crowd")
    service.set_category_volume("ambience",1);service.set_category_volume("master",0)
    check(not heard("navigate") and not heard("crowd_podium_cheer"),"master at 0: nothing starts")
    service.set_category_volume("master",1);service.focus_gain(false)
    check(not heard("navigate") and not heard("crowd_podium_cheer"),"no focus: nothing starts")
    service.focus_gain(true)
    check(heard("navigate") and heard("crowd_podium_cheer"),"everything back: both sound")
    -- the sfx slider is not the ui's: a click is not muted by sfx 0
    service.set_category_volume("sfx",0)
    check(heard("navigate"),"sfx at 0: the click sounds")
    service.set_category_volume("sfx",1)
end

-- 3b. the solo switch (development only, racing.audio_solo): the voices of the other buses run with a gain of 0, the named bus sounds as ever ------------------------------------------------------------------------------
do
    fresh()
    local urls={};for id,def in pairs(registry) do if def.bank=="ui" then urls[id]="ui#"..id end end
    service.attach("ui","app:/app#",urls)
    service.ui_gate=require("game.core.audio.ui_cue").new()
    local function advance(dt) service.update(dt);for _,p in ipairs(plays) do if not p.done and p.callback then p.done=true;p.callback(nil,nil,{play_id=p.id}) end end end
    local function gain_of(id)
        local before=#plays;service.play_ui(id,{exact=true});advance(1.5)
        check(#plays==before+1,id.." started (a solo run starts every voice: only its gain is 0)")
        return plays[#plays].options.gain
    end
    check(service.solo==nil,"no switch, no solo (a release never has one)")
    check(gain_of("navigate")>0,"without the switch a click has its gain")
    service.solo={engines=true}
    close(gain_of("navigate"),0,"solo=engines: the ui click runs at gain 0")
    close(gain_of("crowd_podium_cheer"),0,"solo=engines: the crowd's cheer runs at gain 0")
    service.solo={ui=true}
    check(gain_of("navigate")>0,"solo=ui: the click sounds")
    close(gain_of("crowd_podium_cheer"),0,"solo=ui: the cheer (bus crowd) does not")
    service.solo={crowd=true}
    check(gain_of("crowd_podium_cheer")>0,"solo=crowd: the cheer sounds")
    close(gain_of("navigate"),0,"solo=crowd: the click does not")
    service.solo=nil
end

-- 4. the random storm: against the model ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local Model={}
Model.__index=Model
function Model.new()
    return setmetatable({vol={master=1,music=1,sfx=1,ambience=1,ui=1},focused=true,banks={},pushed={}},Model)
end
local function clamp(v) return math.max(0,math.min(1,v)) end
function Model:carried(group)
    for bank in pairs(self.banks) do if carried[bank] and carried[bank][group] then return true end end
    return false
end
function Model:set(c,v)
    if v~=v then return end          -- NaN keeps the stored level (the service refuses it)
    self.vol[c]=clamp(v)
    if c=="master" then self.pushed.master=self.focused and self.vol.master or 0
    elseif c=="music" or c=="ui" then self.pushed[c]=self.vol[c]
    elseif self:carried(c) then self.pushed[c]=self.vol[c] end
end
function Model:focus(on) self.focused=on;self.pushed.master=on and self.vol.master or 0 end
function Model:attach(bank) self.banks[bank]=true;for group in pairs(carried[bank]) do self.pushed[group]=self.vol[group] end end
function Model:detach(bank) self.banks[bank]=nil end
function Model:apply_group(c) self.pushed[c]=self.vol[c] end
function Model:expected(group)
    if group=="master" then return self.pushed.master end
    return self.pushed[group]
end

local seed=20261127
local function random() seed=(seed*48271)%2147483647;return seed/2147483647 end
local function pick(list) return list[1+math.floor(random()*#list)] end
local VALUES={0,0,.05,.1,.25,.5,.75,.95,1,1,-1,2,1e9,-1e9,0/0}
local BANKS={"ui","race","iron_chorus","metal_world_1"}
local STEPS=GROUP_STRESS_STEPS or 200000
local ops={set=0,focus=0,attach=0,detach=0,preview=0,reset=0,apply=0}
do
    fresh()
    local model=Model.new()
    -- the first attach of the shell: the ui bank
    service.attach("ui","app:/app#",{});model:attach("ui")
    for step=1,STEPS do
        local r=random()
        if r<.40 then
            local c,v=pick(SLIDERS),random()<.5 and pick(VALUES) or random()
            service.set_category_volume(c,v);model:set(c,v);ops.set=ops.set+1
        elseif r<.55 then
            local on=random()<.5
            service.focus_gain(on);model:focus(on);ops.focus=ops.focus+1
        elseif r<.70 then
            local bank=pick(BANKS)
            service.attach(bank,"main:/main#",{});model:attach(bank);ops.attach=ops.attach+1
        elseif r<.82 then
            local bank=pick(BANKS)
            if bank~="ui" then service.detach(bank);model:detach(bank);ops.detach=ops.detach+1 end
        elseif r<.90 then
            local c=pick({"sfx","ambience","music","ui","master"})
            local ok=service.apply_group(c)
            check(ok==true,"apply_group of a slider group works")
            -- the preview pushes the STORED value; master keeps its focus gate (S4-33: apply_group used to write the slider and could unmute an unfocused window)
            if c~="master" then model:apply_group(c) else model.pushed.master=model.focused and model.vol.master or 0 end
            ops.preview=ops.preview+1
        elseif r<.96 then
            -- the settings' reset: preferences.apply writes all five sliders (a missing one is 1)
            for _,c in ipairs(SLIDERS) do service.set_category_volume(c,1);model:set(c,1) end
            ops.reset=ops.reset+1
        else
            -- preferences.apply(data) with a partial table: the missing sliders are 1
            local data={}
            for _,c in ipairs(SLIDERS) do if random()<.5 then data[c]=random() end end
            for _,c in ipairs({"master","music","sfx","ambience","ui"}) do local v=data[c] or 1;service.set_category_volume(c,v);model:set(c,v) end
            ops.apply=ops.apply+1
        end
        -- after EVERY step: the engine's table, the stored sliders and the model agree
        for _,g in ipairs(GROUPS) do
            local want=model:expected(g)
            if want==nil then check(native[g]==nil,"step "..step..": "..g.." was never pushed and the engine has no value for it")
            else close(native[g],want,"step "..step..": "..g) end
        end
        for _,c in ipairs(SLIDERS) do close(service.volumes[c],model.vol[c],"step "..step..": the stored "..c) end
        -- no group is ever above 1 or below 0 in the engine, and master's gate holds
        for _,g in ipairs(GROUPS) do if native[g] then check(native[g]>=0 and native[g]<=1,"step "..step..": "..g.." stays in 0..1") end end
        if not model.focused then close(native.master,0,"step "..step..": no focus means master 0") end
    end
    -- a group a bank carries is never stale AFTER an attach
    fresh()
    service.set_category_volume("sfx",.33);service.set_category_volume("ambience",.44)
    service.attach("race","main:/main#",{})
    close(native.sfx,.33,"the race bank's sfx");close(native.ambience,.44,"the race bank's ambience")
end

-- 5. the writes to the engine are bounded: a slider move is at most ONE write per group (no storm of set_group_gain) ------------------------------------------------------------------------------------------------
do
    fresh()
    service.attach("ui","app:/app#",{});service.attach("race","main:/main#",{})
    local before=writes
    for i=1,1000 do service.set_category_volume("music",(i%20)/20) end
    check(writes-before==1000,"one write per slider move: "..(writes-before))
    before=writes
    for i=1,100 do service.focus_gain(i%2==0) end
    check(writes-before==100,"one write per focus change")
end

if GROUP_STRESS_TABLE then
    print("# S4-33 routing counts per group (registry):")
    for _,g in ipairs({"sfx","ambience","ui","music"}) do print(g,group_count[g] or 0) end
end
print(string.format("GROUP STRESS PASS: %d checks, %d random steps (set %d, focus %d, attach %d, detach %d, preview %d, reset %d, apply %d)",checks,STEPS,ops.set,ops.focus,ops.attach,ops.detach,ops.preview,ops.reset,ops.apply))
