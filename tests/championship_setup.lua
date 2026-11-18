-- Driver grid navigation (12 cards, Select, Back; the whole focus graph is in ui_driver_select.lua) and the championship navigation groups. Pure Lua; the hub itself is tested in championship_hub.lua.
local hub=require "game.ui.championship.hub_model"
local count=0
local function check(v,label) count=count+1;assert(v,label) end
for i=1,12 do
 for _,name in ipairs({"left","right","up","down"}) do
  local to=hub.grid_move(i,name)
  check(to>=1 and to<=14,"grid navigation stays inside the twelve cards, Select and Back")
 end
 check(hub.grid_move(hub.grid_move(i,"left"),"right")==i,"left then right returns to the same card "..i)
 check(((i-1)%4==0 and hub.grid_move(i,"left")==i+3) or ((i-1)%4~=0 and hub.grid_move(i,"left")==i-1),"left wraps inside its row")
end
check(hub.grid_move(3,"up")==13 and hub.grid_move(11,"down")==13,"first row up and last row down reach Select on the right half of the grid")
check(hub.grid_move(2,"up")==14 and hub.grid_move(10,"down")==14,"first row up and last row down reach Back on the left half of the grid (package 05)")
check(hub.grid_move(13,"up")==12 and hub.grid_move(13,"down")==13 and hub.grid_move(13,"left")==14,"Select leaves the grid upward and reaches Back to its left")
check(hub.grid_move(5,"up")==1 and hub.grid_move(5,"down")==9,"vertical moves step by one row")
local saved_hash=hash;hash=hash or function(v) return v end
local navigation=require "game.ui.common.navigation"
local nav=navigation.new()
check(navigation.event(nav,hash("menu_tab"),{pressed=true})=="any","Tab remains unchanged outside opted-in screens")
nav.groups=true
check(navigation.event(nav,hash("menu_tab"),{pressed=true})=="page_next","Tab jumps sections only in championship setup")
nav.paging=true
check(navigation.event(nav,hash("pad_drift"),{pressed=true,gamepad=0})=="page_next","controller bumper jumps sections")
-- Package 15: the finale's footer names Y / TAB for its recap, so exactly those two keys (and the bumpers and Page keys, which paging gives) must open it there and nowhere else.
nav=navigation.new()
check(navigation.event(nav,hash("pad_recover"),{pressed=true,gamepad=0})=="any" and navigation.event(nav,hash("menu_tab"),{pressed=true})=="any","Y and Tab do nothing on a screen that did not opt in")
nav.tabs=true
check(navigation.event(nav,hash("menu_tab"),{pressed=true})=="page_next","Tab opens the panel of an opted-in screen")
check(navigation.event(nav,hash("pad_recover"),{pressed=true,gamepad=0})=="page_next","Y (TOP FACE) opens it on the controller")
check(navigation.event(nav,hash("pad_confirm"),{pressed=true,gamepad=0})=="confirm" and navigation.event(nav,hash("back"),{pressed=true})=="back","Confirm and Back keep their meaning on that screen")
nav.paging=true
check(navigation.event(nav,hash("pad_remix"),{pressed=true,gamepad=0})=="page_prev" and navigation.event(nav,hash("page_down"),{pressed=true})=="page_next","bumpers and Page keys page there too")
hash=saved_hash
print("CHAMPIONSHIP SETUP PASS: "..count.." driver-grid and keyboard/controller navigation assertions")
