-- Race Setup view-models: Race Difficulty tiers (racers, Fans, tone, preview/commit rules, copy fit) and Driving
-- Assists (rows, effect copy, toggling, kicker). Pure Lua; this does not prove the GUI renders - the engine
-- probes (assists-smoke, menu-smoke, setup-shots) do.
local content=require "game.content.catalog"
local difficulty=require "game.core.race.difficulty"
local tuning=require "game.core.kart.tuning"
local tracks=require "game.content.foundation.tracks"
local progression=require "game.content.foundation.progression"
local widgets=require "game.ui.common.widgets"
local model=require "game.ui.difficulty.model"
local assists=require "game.ui.assists.model"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function near(a,b) return math.abs(a-b)<1e-9 end

local real=content.track(content.track_ids(content.worlds[1].id)[1]).runtime
local function track(slots,max)
    local spawns={};for i=1,slots do spawns[i]={} end
    return {spawns=spawns,max_grid_size=max}
end
local function build(o) o.track=o.track or real;o.mode=o.mode or "solo";o.committed=o.committed or "headliner";return model.build(o) end

-- Tier rows follow the configured data in order, and exactly one is recommended: the project default.
local m=build({})
check(difficulty.default_id=="headliner" and difficulty.get("bogus").id==difficulty.default_id,"unknown ids resolve to the default tier")
check(m.count==#difficulty.data and #m.rows==#difficulty.data,"one row per tier")
local recommended=0
for i,d in ipairs(difficulty.data) do
    local row=m.rows[i]
    check(row.id==d.id and row.index==i and row.rank==i and row.name==string.upper(d.name),"tier "..i.." keeps data order and name")
    check(row.description==d.description and #row.description>0,"tier "..i.." shows its data description")
    check(model.TONES[row.tone],"tier "..i.." has an allowed tone")
    check(model.PRESENT[d.id] and row.feel==d.character and #row.feel>0,"tier "..d.id.." uses its configured character")
    check(row.laps==2*i+1,"tier "..d.id.." exposes its selected lap count")
    check(#row.name<=14,"tier name fits the card and the display title: "..row.name)
    check(#row.description>0,"tier has a description: "..d.id)      -- fit: measured in tests/ui_text_fit.lua
    if row.recommended then recommended=recommended+1;check(row.id==difficulty.default_id and row.tone=="core","recommended tier is the default core tier") end
end
check(recommended==1,"exactly one recommended tier")
check(m.rows[1].tone=="soft" and m.rows[m.count].tone=="elite","softest and hardest tiers keep their identity")
check(m.default==difficulty.index(difficulty.default_id) and m.committed==m.default,"default index resolves")

-- Racers come from difficulty.grid for solo, co-op and capped tracks; Fans keep results' x-format.
local solo={12,12,12,12,12}
for i,expected in ipairs(solo) do
    check(m.rows[i].racers==expected and not m.rows[i].capped and m.rows[i].note==nil,"solo racers "..expected)
    check(m.rows[i].racers==difficulty.grid(real,difficulty.data[i].id,"solo"),"racers match difficulty.grid")
end
local coop=build({mode="coop"})
for i,d in ipairs(difficulty.data) do check(coop.rows[i].racers==math.min(12,2+d.coop_ai_count),"co-op racers for "..d.id) end
-- Every production track has a full twelve-racer grid; UI selection changes neither its shared metadata nor AI data.
for _,entry in ipairs(content.tracks) do
    local original_laps=entry.runtime.laps
    for _,mode in ipairs({"solo","coop"}) do
        local rows=build({track=entry.runtime,mode=mode}).rows
        for i,d in ipairs(difficulty.data) do
            check(rows[i].racers==12 and rows[i].laps==2*i+1 and difficulty.track(entry.runtime,d.id).laps==rows[i].laps,
                entry.id.." / "..mode.." / "..d.id.." preserves twelve racers and the authored race length")
        end
    end
    check(entry.runtime.laps==original_laps,"setup never mutates the shared track laps: "..entry.id)
end
local tour=build({mode="coop",tour=true})
check(tour.tour and tour.rows[1].note=="LEG 1","a co-op tour labels the first leg")
local capped=build({track=track(7,7)})
check(capped.rows[#capped.rows].racers==7 and capped.rows[#capped.rows].capped and capped.rows[#capped.rows].requested==12
    and capped.rows[#capped.rows].note=="TRACK LIMIT","a small track caps the field and says so")
check(capped.rows[1].capped,"even Warm-Up requests the full field")
local spawn_limited=build({track=track(6,12)})
check(spawn_limited.rows[3].racers==6 and spawn_limited.rows[3].capped,"spawn slots also cap the field")
local fans={"×0.75","×1.00","×1.25","×1.50","×2.00"}
local previous_skill,previous_frac=-1,-1
for i,row in ipairs(m.rows) do
    check(row.fans==fans[i],"fans text "..fans[i])
    check(row.skill>previous_skill,"ai skill strictly increases");previous_skill=row.skill
    check(row.fans_frac>=previous_frac and row.fans_frac>0 and row.fans_frac<=1,"fans bar fraction");previous_frac=row.fans_frac
    check(row.racers_frac>0 and row.racers_frac<=1,"racer bar fraction")
end
check(near(m.rows[m.count].fans_frac,1) and near(m.rows[m.count].racers_frac,1),"the hardest tier fills both bars")
local notes={"-25% FANS EARNED","BASE FANS EARNED","+25% FANS EARNED","+50% FANS EARNED","+100% FANS EARNED"}
for i,row in ipairs(m.rows) do check(row.reward_note==notes[i],"reward note "..notes[i]);check(#row.reward_note<=18,"reward note fits the tile") end

-- A single active tier remains visible regardless of focus. Navigation changes it explicitly.
check(build({committed="bogus"}).committed==m.default and build({committed=nil}).committed>0,"an unknown committed id never yields index 0")
check(build({committed="warm_up"}).committed==1 and build({committed="legendary_set"}).committed==5,"committed index follows the setting")
check(model.preview(m,1)==m.committed and model.preview(m,5)==m.committed,"focus never creates a second difficulty preview")
check(model.preview(m,6)==m.committed and model.preview(m,8)==m.committed and model.preview(m,nil)==m.committed,"action buttons preview the committed tier")
check(model.state_label(m,m.committed,"keyboard")=="SELECTED","committed tier reads SELECTED")
check(model.state_label(m,1,"keyboard")=="" and model.state_label(m,1,"gamepad")=="","unselected tiers do not ask for a second confirmation")
for i=1,5 do
    local active=build({committed=difficulty.data[i].id})
    local down,selected=model.move(active,i,"down")
    check(down==6 and selected==nil,"every tier reaches Start with one Down")
    check(model.move(active,6,"up")==i,"Up restores the active tier")
    local focus,index=model.move(active,i,"left")
    check(focus==math.max(1,i-1) and index==focus,"Left selects immediately without wrapping")
    focus,index=model.move(active,i,"right")
    check(focus==math.min(5,i+1) and index==focus,"Right selects immediately without wrapping")
end
check(model.move(m,6,"left")==7 and model.move(m,7,"left")==8,"action row moves left toward Assists and Back")
check(model.move(m,8,"right")==7 and model.move(m,7,"right")==6,"action row moves right toward Start")
check(model.move(m,6,"right")==6 and model.move(m,8,"left")==8,"actions stop at visual edges")
check(model.move(m,3,"confirm")==nil,"Confirm is an action, not another selection step")
for _,kind in ipairs({"keyboard","gamepad","both"}) do check(#model.TIER_HELP[kind]==3,"tier help keeps the three keycaps") end
check(model.assists_line({auto_recovery=true,track_guidance=false})=="RECOVERY ON  -  GUIDANCE OFF","assists summary line")
check(model.assists_line({})=="RECOVERY ON  -  GUIDANCE ON" and model.assists_line(nil)=="RECOVERY ON  -  GUIDANCE ON","missing assists use their defaults")
local ctx=model.context({track_name="Iron Chorus",world_name="Metal",laps=3})
check(ctx[1]=="IRON CHORUS" and ctx[2]=="METAL  -  3 LAPS","track context")
check(model.context({tour=true})[1]=="CO-OP TOUR","tour context replaces the track name")

-- Driving assists.
local settings={assists={auto_recovery=true,track_guidance=false}}
local a=assists.build(settings,{origin="DIFFICULTY"})
check(a.count==#progression.assists and a.count==2 and a.from_setup and not a.tour,"one row per configured assist")
check(a.rows[1].id=="auto_recovery" and a.rows[1].on and a.rows[2].id=="track_guidance" and not a.rows[2].on,"rows follow settings in config order")
check(a.rows[1].name=="AUTO RECOVERY" and a.rows[1].chip=="ON BY DEFAULT","name and default chip come from config")
check(not assists.build(settings,{origin="SETTINGS"}).from_setup and not assists.build(settings).from_setup,"Settings origin is not the setup flow")
check(assists.build({assists={}}).rows[1].on and assists.build({assists={}}).rows[2].on,"missing assist values use their defaults")
check(assists.build(nil).rows[1].on,"missing settings use defaults")
check(assists.build(settings,{tour=true}).tour,"tour flag passes through")
for _,id in ipairs({"auto_recovery","track_guidance"}) do
    for _,on in ipairs({true,false}) do
        local text=assists.effect(id,on)
        check(#text>0,"effect copy exists: "..id.." "..tostring(on))      -- fit: measured in tests/ui_text_fit.lua
    end
    check(assists.effect(id,true)~=assists.effect(id,false),"effect copy differs per state: "..id)
end
check(assists.effect("auto_recovery",true):find(string.format("%g",tuning.recovery_timeout),1,true),"auto recovery copy quotes the real timeout")
check(assists.effect("unknown_assist",true)=="" and assists.effect("unknown_assist",false)=="","unknown assists render blank-safe")
check(assists.set(settings,"auto_recovery",false)==true and settings.assists.auto_recovery==false,"set reports a change")
check(assists.set(settings,"auto_recovery",false)==false,"set reports no change")
check(assists.flip(settings,"auto_recovery")==true and settings.assists.auto_recovery==true,"flip toggles")
check(assists.flip(settings,"nope")==false and assists.set(settings,"nope",true)==false and settings.assists.nope==nil,"unknown ids are rejected")
check(assists.set(nil,"auto_recovery",true)==false,"missing settings are rejected")
check(assists.kicker("DIFFICULTY")=="03 / SET YOUR STAGE  -  YOUR DRIVE" and assists.kicker("SETTINGS")=="YOUR DRIVE" and assists.kicker(nil)=="YOUR DRIVE","kicker follows the origin")
for _,row in ipairs(a.rows) do
    check(row.alt_effect==assists.effect(row.id,not row.on) and row.alt_effect~=row.effect,"the alternative state is previewed: "..row.id)
    check(#row.alt_effect>0,"alternative copy exists: "..row.id)      -- fit: measured in tests/ui_text_fit.lua
end
check(a.rows[1].alt_label=="IF YOU SWITCH IT OFF" and a.rows[2].alt_label=="IF YOU SWITCH IT ON","alternative label follows the state")
for _,kind in ipairs({"keyboard","gamepad","both"}) do check(#assists.ROW_HELP[kind]==3,"row help keeps the three keycaps") end
for _,line in ipairs(assists.PROMISE) do check(#line<=60,"promise copy fits the strip") end

-- Outside the setup flow the context says when a change applies (assists are snapshotted when a race starts).
local settings_assists={assists={auto_recovery=true,track_guidance=true}}
local ctx_menu=assists.context(assists.build(settings_assists,{}))
local ctx_paused=assists.context(assists.build(settings_assists,{paused=true}))
local ctx_tour=assists.context(assists.build(settings_assists,{paused=true,locked=true}))
check(ctx_menu[2]=="APPLIES TO EVERY RACE" and ctx_paused[2]=="APPLIES FROM YOUR NEXT RACE" and ctx_tour[1]=="CO-OP TOUR","assist context copy per origin")
for _,ctx in ipairs({ctx_menu,ctx_paused,ctx_tour}) do check(#ctx[1]<=24 and #ctx[2]<=40,"assist context copy fits the title row") end
check(assists.build(settings_assists,{paused=true,locked=true}).locked and not assists.build(settings_assists,{}).paused,"assist model keeps the paused and locked flags")

-- The "assists never block progression" promise holds only while no challenge asks for an assist setting.
for track_id,config in pairs(tracks) do
    for _,challenge in ipairs(config.challenges or {}) do
        check(challenge.assists==nil,"challenge "..challenge.id.." on "..track_id.." must not depend on assists")
    end
end
print("SETUP MODEL PASS: "..count.." difficulty tiers, racers/Fans, preview/commit, assists, copy fit and progression-promise assertions")
