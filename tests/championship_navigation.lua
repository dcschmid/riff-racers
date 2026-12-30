local original_hash=hash
hash=hash or function(value) return value end
local state=require "game.app.state"
local flow=require "game.app.flow"
local catalog=require "game.content.catalog"
local profile=require "game.core.progression.profile"
local show,enter=flow.showcase,flow.enter
local old={};for k,v in pairs(state) do old[k]=v end
local self={}
flow.showcase=function(_,name) state.current=name end
flow.enter=function(_,name) state.current=name end
state.settings=profile.sanitize({});state.world_index=1;state.track_index=1
local manager=require "game.core.championship.manager"
local run=assert(manager.start(state.settings,"metal","daniel_stormforge","legendary_set"))
state.mode="championship";state.championship_run=run;state.current="PAUSE"
flow.command(self,"track_select")
assert(state.mode=="solo" and state.championship_run==nil and state.current=="TRACK_SELECT")
assert(manager.active(state.settings,"metal")==run and #run.results==0,"leaving for Quick Race preserves the active championship")
state.mode="championship";state.championship_run=run;state.current="PAUSE"
flow.command(self,"main_menu")
assert(state.mode=="solo" and state.championship_run==nil and state.current=="MAIN_MENU")
state.current="RESULTS";state.results_final=true;state.result={championship={instance_id=run.instance_id}}
state.result_page="results";flow.command(self,"results_next");assert(state.result_page=="performance")
flow.command(self,"results_next");assert(state.result_page=="results","Championship details never open Quick Race's next-track page")
hash=original_hash
flow.showcase,flow.enter=show,enter
for k in pairs(state) do state[k]=nil end;for k,v in pairs(old) do state[k]=v end
print("CHAMPIONSHIP NAVIGATION PASS: Pause/Track Select and Main Menu leave a resumable run and clear the next Quick Race context")
