local model=require "game.ui.championship.setup_model"
local profile=require "game.core.progression.profile"
local manager=require "game.core.championship.manager"
local count=0
local function check(v,label) count=count+1;assert(v,label) end
local p=profile.sanitize({});local state={}
local m=model.build(state,p)
check(#m.drivers==12 and m.world.world_id=="metal" and not m.world_button,"one world has no forced world-picker step")
check(m.start==18 and m.driver_id=="mika_blaze" and m.difficulty==p.difficulty,"valid choices are ready for immediate Start")
check(model.move(m,m.start,"page_next")==m.driver_index,"one shortcut from Start to selected driver")
check(model.move(m,m.driver_index,"page_next")==m.first_tier+m.tier_index-1,"one shortcut from driver to selected tier")
check(model.move(m,m.first_tier+m.tier_index-1,"page_next")==m.start,"one shortcut to Start, without stepping through twelve cards")
for i=1,12 do
 local r=model.driver_rect(i)
 check(r.x>=60 and r.x+r.w<=714 and r.y-r.h/2>=174,"twelve cards fit above difficulty controls in the portrait grid")
 local lines=require("game.ui.common.widgets").wrap(require("game.content.driver_bios")[m.drivers[i].id].bio,58)
 check(#lines<=3,"full supplied bio fits in hero panel")
 for _,name in ipairs({"left","right","up","down","page_next","page_prev"}) do
  local next=model.move(m,i,name)
  check(next and next>=1 and next<=m.back,"keyboard/controller grid navigation stays in visible controls")
 end
end
for i=1,5 do local r=model.tier_rect(i);check(r.y-r.h/2>114 and r.x+r.w<=1210,"five tiers fit above permanent Start row") end
local run=manager.start(p,"metal","kira_pulse","legendary_set")
m=model.build({},p)
check(m.driver_id==run.driver_id and m.difficulty==run.difficulty and m.saved==19,"saved driver and difficulty are offered without reselection")
m=model.build({champ_driver="tex_rivers",champ_difficulty="warm_up"},p)
check(m.driver_id=="tex_rivers" and m.difficulty=="warm_up" and run.driver_id=="kira_pulse" and run.difficulty=="legendary_set","editing new setup never mutates a saved championship")
local saved_hash=hash;hash=hash or function(v) return v end
local navigation=require "game.ui.common.navigation"
local nav=navigation.new()
check(navigation.event(nav,hash("menu_tab"),{pressed=true})=="any","Tab remains unchanged outside opted-in screens")
nav.groups=true
check(navigation.event(nav,hash("menu_tab"),{pressed=true})=="page_next","Tab jumps sections only in championship setup")
nav.paging=true
check(navigation.event(nav,hash("pad_drift"),{pressed=true,gamepad=0})=="page_next","controller bumper jumps sections")
hash=saved_hash
print("CHAMPIONSHIP SETUP PASS: "..count.." one-screen, no-scroll, direct-start and keyboard/controller assertions")
