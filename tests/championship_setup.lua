-- Driver grid navigation and the championship navigation groups. Pure Lua; the hub itself is tested in championship_hub.lua.
local hub=require "game.ui.championship.hub_model"
local count=0
local function check(v,label) count=count+1;assert(v,label) end
for i=1,12 do
 for _,name in ipairs({"left","right","up","down"}) do
  local to=hub.grid_move(i,name)
  check(to>=1 and to<=13,"grid navigation stays inside the twelve cards and Select")
 end
 check(hub.grid_move(hub.grid_move(i,"left"),"right")==i,"left then right returns to the same card "..i)
 check(((i-1)%4==0 and hub.grid_move(i,"left")==i+3) or ((i-1)%4~=0 and hub.grid_move(i,"left")==i-1),"left wraps inside its row")
end
check(hub.grid_move(2,"up")==13 and hub.grid_move(10,"down")==13,"first row up and last row down reach Select")
check(hub.grid_move(13,"up")==12 and hub.grid_move(13,"down")==13,"Select leaves the grid upward only")
check(hub.grid_move(5,"up")==1 and hub.grid_move(5,"down")==9,"vertical moves step by one row")
local saved_hash=hash;hash=hash or function(v) return v end
local navigation=require "game.ui.common.navigation"
local nav=navigation.new()
check(navigation.event(nav,hash("menu_tab"),{pressed=true})=="any","Tab remains unchanged outside opted-in screens")
nav.groups=true
check(navigation.event(nav,hash("menu_tab"),{pressed=true})=="page_next","Tab jumps sections only in championship setup")
nav.paging=true
check(navigation.event(nav,hash("pad_drift"),{pressed=true,gamepad=0})=="page_next","controller bumper jumps sections")
hash=saved_hash
print("CHAMPIONSHIP SETUP PASS: "..count.." driver-grid and keyboard/controller navigation assertions")
