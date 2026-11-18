-- Driver select and show-kart preview (UI sprint 2, package 05), pure Lua:
--   1. all twelve drivers: the facts the screen shows, the registered kart, the rig, the portrait and the stage colour come from one source each and agree;
--   2. the focus graph of the screen (12 cards + SELECT + BACK): every node reachable, no dead end, Back and Select reachable from the grid;
--   3. keeping the kart inside the frame (select_view.fit) and the camera that follows the driver's height smoothly (select_view.ease);
--   4. at most two rigs on stage however fast the player browses (select_view.retire);
--   5. the scene clean-up and the BACK command in the sources (the native behaviour is checked by ./tools/defold driver-select-smoke).
hash=hash or function(v) return v end
local rules=require "game.core.championship.rules"
local hub=require "game.ui.championship.hub_model"
local info=require "game.ui.championship.driver_info"
local view=require "game.ui.presentation.select_view"
local podium=require "game.ui.presentation.podium"
local racers=require "game.content.racers"
local bios=require "game.content.driver_bios"
local palette=require "game.ui.presentation.palette"
local catalog=require "game.ui.presentation.catalog"
local karts=require "game.ui.presentation.kart_catalog"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function read(path) local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s end
local function exists(path) local f=io.open(path,"rb");if f then f:close();return true end return false end

-- 1. Twelve drivers, one source each.
local grid=rules.grid()
check(#grid==12,"the grid lists twelve drivers")
local seen={}
local atlas=read("game/ui/championship/art.atlas")
local collection=read("game/ui/presentation/show.collection")
for i,id in ipairs(grid) do
    check(not seen[id],id.." is listed once");seen[id]=true
    local d=racers.drivers[id];local k=racers.karts[d.fixed_kart]
    local facts=info.info(id)
    check(facts.name==d.display_name and facts.number==d.roster_index,id..": name and number come from racers.json")
    check(d.roster_index==i,id..": the card position is its roster number")
    check(facts.kart==k.display_name and facts.own_kart,id..": the kart shown is its own registered kart")
    check(facts.title~="" and facts.genre~="" and facts.style~="" and bios[id].bio~="","\""..id.."\" has title, genre, style and bio")
    check(facts.has_model and catalog[id] and catalog[id].height,id..": its own rig is on the presentation stage")
    check(karts[id] and karts[id].kart_id==d.fixed_kart and #karts[id].wheels==4,id..": the show kart is the registered kart with four wheels")
    check(palette[id],id..": stage colour")
    check(atlas:find(id.."_head",1,true),id..": portrait in the card atlas")
    check(collection:find("/game/ui/presentation/"..id:gsub("_","-")..".factory",1,true),id..": rig factory in the presentation collection")
    check(collection:find("k_"..d.fixed_kart.."_body",1,true) and collection:find("k_"..d.fixed_kart.."_st",1,true),id..": kart factories in the presentation collection")
    check(exists("game/ui/presentation/"..id:gsub("_","-")..".model"),id..": rig model file")
end
check(not info.info("no_such_driver"),"an unknown id has no facts")

-- 2. The focus graph: cards 1..12, SELECT 13, BACK 14.
for i=1,14 do
    for _,name in ipairs({"left","right","up","down"}) do
        local to=hub.grid_move(i,name);check(to>=1 and to<=14,"move "..name.." from "..i.." stays on the screen")
    end
end
for i=1,12 do check(hub.grid_move(hub.grid_move(i,"left"),"right")==i,"left then right returns to card "..i) end
local function reach(from)
    local at={[from]=true};local frontier={from}
    while #frontier>0 do
        local nxt={}
        for _,i in ipairs(frontier) do for _,name in ipairs({"left","right","up","down"}) do
            local to=hub.grid_move(i,name);if not at[to] then at[to]=true;nxt[#nxt+1]=to end
        end end
        frontier=nxt
    end
    local n=0;for _ in pairs(at) do n=n+1 end return n
end
for i=1,14 do check(reach(i)==14,"every node is reachable from "..i) end
check(hub.grid_move(1,"up")==14 and hub.grid_move(2,"up")==14 and hub.grid_move(3,"up")==13 and hub.grid_move(4,"up")==13,"up from the first row: left half Back, right half Select")
check(hub.grid_move(9,"down")==14 and hub.grid_move(10,"down")==14 and hub.grid_move(11,"down")==13 and hub.grid_move(12,"down")==13,"down from the last row: left half Back, right half Select")
check(hub.grid_move(13,"left")==14 and hub.grid_move(14,"right")==13 and hub.grid_move(13,"up")==12 and hub.grid_move(14,"up")==9,"Select and Back lead to each other and back into the grid")
check(hub.grid_move(5,"up")==1 and hub.grid_move(5,"down")==9,"vertical moves step by one row")

-- 3a. The kart inside the frame. A kart box of the usual size (length about 3.2 m, wheels included) in the driver-select camera.
local pos,target,fov=view.camera(1.8,0,0,true)
local K=view.KART
local function right_edge(lo,hi,dx)
    local c,s=math.cos(K.yaw),math.sin(K.yaw);local edge=-1e9
    for _,x in ipairs({lo[1],hi[1]}) do for _,y in ipairs({lo[2],hi[2]}) do for _,z in ipairs({lo[3],hi[3]}) do
        local px=podium.project({K.x+dx+x*c+z*s,y,K.z-x*s+z*c},pos,target,fov);if px and px>edge then edge=px end
    end end end
    return edge
end
local usual_lo,usual_hi={-.95,0,-1.5},{.95,.95,1.7}
local shift=view.fit(usual_lo,usual_hi,K.yaw,{K.x,0,K.z},pos,target,fov,view.KART_LIMIT)
check(right_edge(usual_lo,usual_hi,0)>view.KART_LIMIT and shift>0,"the usual kart stands too far right at the shipped position and needs a shift")
check(math.abs(right_edge(usual_lo,usual_hi,-shift)-view.KART_LIMIT)<1.5,"after the shift the kart's right edge is on the limit (within 1.5 px)")
check(shift<1.2,"the shift stays below 1.2 m (the kart does not run into the driver)")
local small=view.fit({-.6,0,-.8},{.6,.5,.8},K.yaw,{.3,0,K.z},pos,target,fov,view.KART_LIMIT)
check(small==0,"a kart that already fits is not moved")
local longer=view.fit({-.95,0,-1.7},{.95,.95,1.9},K.yaw,{K.x,0,K.z},pos,target,fov,view.KART_LIMIT)
check(longer>shift,"a longer kart needs a larger shift")
check(view.KART_LIMIT<=1280-24,"the limit leaves at least the 24 px margin")
-- every shipped kart: its wheel positions alone (a lower bound of its box) already show the limit is in reach of the shift
for id,k in pairs(karts) do
    local lo,hi={1e9,0,1e9},{-1e9,.9,-1e9}
    for _,w in ipairs(k.wheels) do lo[1]=math.min(lo[1],w[1]-.2);hi[1]=math.max(hi[1],w[1]+.2);lo[3]=math.min(lo[3],w[3]-.27);hi[3]=math.max(hi[3],w[3]+.27) end
    local s=view.fit(lo,hi,K.yaw,{K.x,0,K.z},pos,target,fov,view.KART_LIMIT)
    check(s>=0 and s<1.2,id..": the fit shift is sane ("..string.format("%.2f",s).." m)")
end

-- 3b. The camera follows the driver's height smoothly.
check(view.ease(nil,1.8,.016)==1.8,"the first value is taken as it is")
local h=2.255;local steps=0
while math.abs(h-1.682)>.001 and steps<200 do h=view.ease(h,1.682,1/60);steps=steps+1;check(h>=1.682-1e-9,"no overshoot") end
check(steps>10 and steps<60,"the camera settles in a few tenths of a second ("..steps.." frames at 60 fps)")
check(view.ease(2.255,1.682,1)==1.682,"a very slow frame lands on the target")
local function target_of(height) local _,t=view.camera(height,0,0,true);return t end
local from,to=target_of(2.255),target_of(1.682)
local full=math.sqrt((from[2]-to[2])^2)
local first=view.ease(2.255,1.682,1/60)
check(math.abs(target_of(first)[2]-from[2])<.2*full,"the first frame after a change moves less than a fifth of the way")
check(full>.2,"the heights of the roster differ enough to make easing necessary ("..string.format("%.2f",full).." m)")

-- 4. Rigs on stage while browsing fast: a switch every 0.1 s, the leaving timer 0.16 s.
local actors={}
local peak=0
for step=1,24 do
    local gone=view.retire(actors,.16)
    for _,a in ipairs(gone) do check(a.leaving,"only a rig that was already leaving is removed") end
    actors[#actors+1]={id=step}
    for _,a in ipairs(actors) do if a.leaving then a.leaving=a.leaving-.1 end end
    for i=#actors,1,-1 do if actors[i].leaving and actors[i].leaving<=0 then table.remove(actors,i) end end
    peak=math.max(peak,#actors)
end
check(peak<=2,"at most two rigs exist while browsing (peak "..peak..")")
local one={};view.retire(one,.16);check(#one==0,"nothing to retire on an empty stage")
local pair={{leaving=.05},{}};local gone=view.retire(pair,.16)
check(#gone==1 and gone[1].leaving==.05 and #pair==1 and pair[1].leaving==.16,"a leaving rig goes, the one on stage starts leaving")

-- 5. Sources: the scene removes the show kart when it is rebuilt, the screen has a BACK command the flow accepts.
local scene=read("game/ui/presentation/scene.script")
local clear=scene:match("local function clear%(self%).-\nend")
check(clear and clear:find("self.sel.kart",1,true) and clear:find("kart_preview",1,true),"scene clear() deletes the hub / driver-select kart")
local screen=read("game/ui/championship/driver_select.lua")
check(screen:find('"champ_driver_cancel"',1,true) and screen:find("BACK  /  KEEP",1,true),"the screen has a BACK button naming the driver it keeps")
check(read("game/app/championship_flow.lua"):find("champ_driver_cancel=current==\"CHAMPIONSHIP_SETUP\" and state.champ_step==\"driver\"",1,true),"the flow accepts the cancel command on the driver step")
check(screen:find("self.focus>12",1,true),"Up from SELECT or BACK returns to the card of the driver on stage")

print("UI DRIVER SELECT "..count)
