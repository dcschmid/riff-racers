-- Optional worlds and saves (Sprint 6.5, package 6.5.18): progress in a world that is not installed (any more, or not yet again) survives every load and every save, and a world
-- that is not installed never turns up in a menu. The plan for optional worlds: docs/engineering/defold-1.14.2/dlc-packages.md.
hash=hash or function(v) return v end
local count=0
local function check(ok,message) count=count+1;if not ok then error(message,2) end end
local function clone(v) if type(v)~="table" then return v end local r={};for k,x in pairs(v) do r[k]=clone(x) end;return r end
local function same(a,b)
    if type(a)~="table" or type(b)~="table" then return a==b end
    for k,v in pairs(a) do if not same(v,b[k]) then return false end end
    for k in pairs(b) do if a[k]==nil then return false end end
    return true
end
local files={}
sys={get_config_string=function(_,default) return default end,get_save_file=function(app,name) return app.."/"..name end,get_sys_info=function() return {system_name="Linux"} end,
    exists=function(path) return files[path]~=nil end,load=function(path) return clone(files[path]) or {} end,save=function(path,data) files[path]=clone(data);return true end}
local PATH="riff_racers/preferences"
local profile=require "game.core.progression.profile"
local manager=require "game.core.championship.manager"
local worlds=require "game.core.championship.worlds"
local career=require "game.core.progression.career"
local campaign=require "game.core.progression.campaign"
local catalog=require "game.content.catalog"

-- A profile of somebody who played the optional world: built by the real code in the metal world, then renamed to ids this game does not know.
local NAMES={metal="world_06",metal_world_1="world_06_cup"}
for i,id in ipairs(catalog.track_ids("metal")) do NAMES[id]="world_06_track_"..i end
local function renamed(v)
    if type(v)=="string" then return NAMES[v] or v end
    if type(v)~="table" then return v end
    local out={};for k,x in pairs(v) do out[NAMES[k] or k]=renamed(x) end;return out
end
for _,id in pairs(NAMES) do check(catalog.world(id)==nil and catalog.track(id)==nil,"the test id "..id.." is not installed") end
local source=profile.sanitize({})
check(manager.start(source,"metal","mika_blaze","headliner"),"a championship starts")
source.campaign.tracks.iron_chorus={best_position=1,trophy="gold"};source.campaign.unlocked.razorline_riot=true;source.campaign.worlds.metal={complete=true,perfect=false}
source.records.iron_chorus={overall={best_total=93.5,best_lap=30.25},difficulties={headliner={best_total=95}}}
source.seen_intros.iron_chorus=true;source.challenges.iron_chorus={first_win=true}
local bucket=career.bucket(source,"metal","headliner");bucket.attempts=3;bucket.completed=2;bucket.titles=1;bucket.races=10;bucket.race_wins=4;bucket.podiums=7
local extra=renamed(source)
local p=profile.sanitize({fans=321})
for _,key in ipairs({"records","seen_intros","challenges"}) do for id,v in pairs(extra[key]) do p[key][id]=v end end
p.championships.active.world_06=extra.championships.active.world_06;p.championships.sequence=extra.championships.sequence;p.career.worlds.world_06=extra.career.worlds.world_06
p.campaign.tracks.world_06_track_1=extra.campaign.tracks.world_06_track_1;p.campaign.unlocked.world_06_track_2=true;p.campaign.worlds.world_06=extra.campaign.worlds.world_06

local function holds(q,when)
    local run=q.championships.active.world_06
    check(run and run.world_id=="world_06" and #run.track_ids==5 and run.track_ids[1]=="world_06_track_1" and run.driver_id=="mika_blaze",when..": the championship in progress is kept")
    check(next(q.championships.recovery or {})==nil,when..": it is not taken for a damaged one")
    check(q.career.worlds.world_06 and q.career.worlds.world_06.headliner.titles==1 and q.career.worlds.world_06.headliner.race_wins==4,when..": the career of the world is kept")
    check(q.campaign.tracks.world_06_track_1.best_position==1 and q.campaign.unlocked.world_06_track_2==true and q.campaign.worlds.world_06.complete==true,when..": trophies and unlocked tracks are kept")
    check(q.records.world_06_track_1.overall.best_total==93.5 and q.records.world_06_track_1.difficulties.headliner.best_total==95,when..": the best times are kept")
    check(q.seen_intros.world_06_track_1==true and q.challenges.world_06_track_1.first_win==true and q.fans==321,when..": intros, challenges and fans are kept")
end
check(profile.save(p),"the profile is written");holds(files[PATH],"on disk")
local first
for round=1,3 do                                          -- three sessions without the world: load, play something else, save
    local q=profile.load();check(not profile.read_only,"session "..round..": the profile is not protected");holds(q,"session "..round)
    check(profile.save(q),"session "..round.." is written")
    first=first or clone(files[PATH])                     -- the first session fills in the defaults of a hand-made profile
end
check(same(files[PATH],first),"more sessions without the world change nothing in the file")
local q=profile.load()
check(manager.start(q,"metal","mika_blaze","headliner") and q.championships.active.world_06 and q.championships.active.metal,"a championship in an installed world leaves the other one alone")
holds(q,"with a second championship")

-- What the menus see: installed worlds only, and no error for an unknown id.
check(worlds.get("world_06")==nil and #worlds.available()==#catalog.worlds,"only installed worlds are offered")
check(manager.start(q,"world_06","mika_blaze","headliner")==nil or not manager.start(q,"world_06","mika_blaze","headliner"),"no championship starts in a world that is not installed")
holds(q,"after the refused start")
local all=career.overview(q)
check(all.titles>=1 and career.overview(q,nil,"metal").titles==0,"titles of the missing world still count in the total, not in another world")
check(#catalog.for_world("world_06")==0 and #catalog.track_ids("world_06")==0 and campaign.summary(q,{}, "world_06"),"an unknown world is an empty list, not an error")
local menu=require "game.ui.main_menu.model"
check(type(menu)=="table","the main menu model loads")
-- The world comes back: its run is a normal one again.
local saved=clone(files[PATH]);local back={};for a,b in pairs(NAMES) do back[b]=a end;NAMES=back
local again=profile.sanitize(renamed(saved))
check(again.championships.active.metal and manager.next(again.championships.active.metal)=="iron_chorus" and campaign.best(again,"iron_chorus")==1,"installed again: championship and trophies are there")
print("OPTIONAL WORLDS PASS "..count.." checks")
