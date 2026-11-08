-- Shell integration only. Race simulation and result ownership remain with the existing flow.
local state=require "game.app.state"
local manager=require "game.core.championship.manager"
local worlds=require "game.core.championship.worlds"
local preferences=require "game.app.preferences"
local M={}
local function notice(text) state.error=text;state.revision=state.revision+1 end
local function saved()
    if not preferences.save(state.settings) then notice("Saving unavailable. Retry before continuing.");return false end
    state.error=nil;return true
end
local function continue(self,flow)
    local run=manager.active(state.settings,state.champ_world)
    if not run then return end
    if run.completed then flow.showcase(self,"CHAMPIONSHIP_STANDINGS");return end
    local w=worlds.get(run.world_id)
    if not w then notice("This world's content is currently unavailable.");return end
    for i,id in ipairs(w.track_ids) do if id~=run.track_ids[i] then notice("The saved series requires its original track configuration.");return end end
    if not saved() then return end
    local roster=require "game.core.racers.definitions"
    for _,id in ipairs(run.driver_ids) do
        if not roster.available(id) then notice("This series requires its original driver roster. Start a new championship.");return end
    end
    local catalog=require "game.content.catalog"
    for i,world in ipairs(catalog.worlds) do if world.id==run.world_id then state.world_index=i end end
    for i,track in ipairs(catalog.for_world(run.world_id)) do if track.id==manager.next(run) then state.track_index=i end end
    state.mode="championship";state.championship_run=run;state.tour_run=nil;state.tour_pending=nil
    flow.launch(self,false)
end
local function start(self,flow,replace)
    local old=manager.active(state.settings,state.champ_world)
    local recovery=state.settings.championships.recovery[state.champ_world]
    if (old and not old.completed or recovery) and not replace then state.champ_step="confirm";flow.showcase(self,"CHAMPIONSHIP_SETUP");return end
    -- Save a fresh instance before launching. Roll back a failed start; previous active data and records survive.
    local championships,career=require("game.core.championship.save").sanitize(state.settings)
    local run,err=manager.start(state.settings,state.champ_world,state.champ_driver,state.champ_difficulty,replace)
    if not run then notice(err);return end
    state.settings.championships.recovery[state.champ_world]=nil
    if not saved() then state.settings.championships=championships;state.settings.career=career;return end
    continue(self,flow)
end
function M.command(self,command,flow)
    if type(command)~="string" then return false end
    local current=state.current
    local allowed={champ_start=current=="CHAMPIONSHIP_SETUP" and state.champ_step=="setup",
        champ_restart=current=="CHAMPIONSHIP_SETUP" and state.champ_step=="confirm",
        champ_standings=current=="RESULTS",champ_ceremony=current=="CHAMPIONSHIP_STANDINGS" or current=="RESULTS" or current=="CHAMPIONSHIP_SETUP",
        champ_table=current=="CHAMPIONSHIP_SETUP",champ_driver_select=current=="CHAMPIONSHIP_SETUP" and state.champ_step=="setup",
        champ_driver_pick=current=="CHAMPIONSHIP_SETUP" and state.champ_step=="driver",champ_driver_cancel=current=="CHAMPIONSHIP_SETUP" and state.champ_step=="driver",
        champ_finish=current=="CHAMPIONSHIP_CEREMONY",champ_done=current=="CHAMPIONSHIP_CEREMONY",
        champ_continue=current=="CHAMPIONSHIP_STANDINGS" or current=="MAIN_MENU"}
    if allowed[command]==false then return true end
    local value=command:match("^champ_world:(.+)$")
    if value then
        if current~="CHAMPIONSHIP_SETUP" or state.champ_step~="world" then return true end
        if not worlds.get(value) then return true end
        state.champ_world=value;state.champ_step="setup";flow.showcase(self,"CHAMPIONSHIP_SETUP");return true
    end
    value=command:match("^champ_driver:(.+)$")
    if value then
        if current~="CHAMPIONSHIP_SETUP" or (state.champ_step~="setup" and state.champ_step~="driver") or not require("game.core.racers.definitions").available(value) then return true end
        if state.champ_driver~=value then require("game.ui.championship.audio").play("driver_selected") end
        state.champ_driver=value;return true end
    value=command:match("^champ_difficulty:(.+)$")
    if value then
        if current~="CHAMPIONSHIP_SETUP" or state.champ_step~="setup" or require("game.core.race.difficulty").index(value)==0 then return true end
        state.champ_difficulty=value;return true end
    value=command:match("^champ_resume:(.+)$")
    if value then state.champ_world=value;continue(self,flow);return true end
    value=command:match("^career_world:(.+)$")
    if value then state.career_world=value;state.career_trophy=nil;flow.showcase(self,"CAREER");return true end
    value=command:match("^career_trophy:(.+)$")
    if value then
        if current~="CAREER" or require("game.core.race.difficulty").index(value)==0 then return true end
        state.career_trophy=value;flow.showcase(self,"CAREER");return true
    end
    value=command:match("^career_filter:(.*)$")
    if value then state.career_filter=value~="all" and value or nil;state.revision=state.revision+1;return true end
    if command=="championship" then
        state.error=nil;state.champ_step="setup";state.mode="solo"
        local m=require("game.ui.championship.hub_model").build(state,state.settings)
        if m.world then state.champ_world=m.world.world_id;state.champ_driver=m.driver_id;state.champ_difficulty=m.difficulty end
        flow.showcase(self,"CHAMPIONSHIP_SETUP")
    elseif command=="career" then state.career_world=nil;state.career_trophy=nil;state.error=nil;flow.showcase(self,"CAREER")
    elseif command=="career_overview" then state.career_world=nil;state.career_trophy=nil;flow.showcase(self,"CAREER")
    elseif command=="career_trophy_back" and current=="CAREER" then state.career_trophy=nil;flow.showcase(self,"CAREER")
    elseif command=="champ_driver_select" then
        local m=require("game.ui.championship.hub_model").build(state,state.settings)
        if m.locked then return true end
        state.champ_driver_prev=state.champ_driver or m.driver_id;state.champ_driver=state.champ_driver_prev
        state.champ_step="driver";flow.showcase(self,"CHAMPIONSHIP_SETUP")
    elseif command=="champ_driver_pick" then state.champ_step="setup";flow.showcase(self,"CHAMPIONSHIP_SETUP")
    elseif command=="champ_driver_cancel" then
        state.champ_driver=state.champ_driver_prev or state.champ_driver;state.champ_step="setup";flow.showcase(self,"CHAMPIONSHIP_SETUP")
    elseif command=="champ_table" then
        local r=manager.active(state.settings,state.champ_world)
        if r then flow.showcase(self,"CHAMPIONSHIP_STANDINGS") end
    elseif command=="champ_worlds" and current=="CHAMPIONSHIP_SETUP" then
        state.champ_step="world";flow.showcase(self,"CHAMPIONSHIP_SETUP")
    elseif command=="champ_back" then
        if state.champ_step=="world" then state.champ_step="setup";flow.showcase(self,"CHAMPIONSHIP_SETUP")
        else flow.showcase(self,"MAIN_MENU") end
    elseif command=="champ_cancel" then state.champ_step="setup";flow.showcase(self,"CHAMPIONSHIP_SETUP")
    elseif command=="champ_start" then start(self,flow,false)
    elseif command=="champ_restart" and state.champ_step=="confirm" then start(self,flow,true)
    elseif command=="champ_continue" then continue(self,flow)
    elseif command=="champ_next" and current=="RESULTS" then
        if state.results_final and state.result and state.result.championship and not state.result.championship_error and saved() then
            state.champ_world=state.result.world_id;continue(self,flow)
        end
    elseif command=="champ_standings" then
        if not state.results_final or not state.result or not state.result.championship then return true end
        if state.result.championship_error then notice(state.result.championship_error);return true end
        if not saved() then return true end
        state.champ_world=state.result.world_id;flow.showcase(self,"CHAMPIONSHIP_STANDINGS")
    elseif command=="champ_ceremony" then
        if current=="RESULTS" and state.result and state.result.championship then state.champ_world=state.result.world_id end
        local r=manager.active(state.settings,state.champ_world)
        if r and r.completed and saved() then state.ceremony_skip=r.ceremony_seen;flow.showcase(self,"CHAMPIONSHIP_CEREMONY") end
    elseif command=="champ_classification" and current=="CHAMPIONSHIP_CEREMONY" then flow.showcase(self,"CHAMPIONSHIP_STANDINGS")
    elseif command=="champ_done" then
        local r=manager.active(state.settings,state.champ_world)
        if r then r.ceremony_seen=true end
        if saved() then state.error=nil;state.champ_step="setup";state.mode="solo";flow.showcase(self,"CHAMPIONSHIP_SETUP") end
    elseif command=="champ_finish" then
        local r=manager.active(state.settings,state.champ_world)
        if r then r.ceremony_seen=true end
        if saved() then state.career_world=state.champ_world;state.career_trophy=nil;flow.showcase(self,"CAREER") end
    else return false end
    return true
end
return M
