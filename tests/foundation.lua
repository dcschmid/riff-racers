local runtime=require "game.main.runtime"
local track=require "game.worlds.metal.track"
local world=require "game.worlds.metal.world"
local harness=require "tests.lap_harness"
local profile=require "game.core.progression.profile"
local score=require "game.core.scoring.score"
local events=require "game.core.audio.events"
local complete=require "game.core.results.complete"
local standings=require "game.core.results.standings"
local difficulty=require "game.core.race.difficulty"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local p=profile.sanitize{version=1,music=.4,intro_seen=true}
check(p.version==4 and p.music==.4 and p.intro_seen and p.fans==0,"v1 migration")
local corrupt=profile.sanitize{records={iron_chorus={overall=8,difficulties={headliner="bad"}}},challenges={iron_chorus=7},unlocks={title=42},fans=math.huge}
check(corrupt.fans==0 and corrupt.records.iron_chorus.overall.best_total==nil and corrupt.challenges.iron_chorus==nil,"malformed nested save sanitized")
check(p.difficulty=="headliner" and p.assists.auto_recovery,"defaults")
local s=runtime.new(world,track,harness.environment(track),{difficulty="legendary_set",seed=123})
check(#s.karts==12 and #s.race.drivers==12,"dynamic field")
local seen={}
for i,e in ipairs(s.entries) do
    check(not seen[e.entrant_id],"unique entrant IDs");seen[e.entrant_id]=true
    check(s.profiles[i].tuning.maximum_speed==s.profiles[1].tuning.maximum_speed,"difficulty shares physical speed limits")
end
local low=runtime.new(world,track,harness.environment(track),{difficulty="warm_up",seed=123})
check(low.profiles[1].tuning.acceleration==s.profiles[1].tuning.acceleration and low.profiles[1].tuning.maximum_speed==s.profiles[1].tuning.maximum_speed,"same entrant physics across difficulty")
check(low.ai_config.personalities[2].aggression<s.ai_config.personalities[2].aggression and low.ai_config.personalities[3].precision<s.ai_config.personalities[3].precision,"difficulty changes racecraft parameters")
local traits={}
for _,v in ipairs(s.ai_config.personalities) do traits[v.driver]=v end
check(traits.jax_riot.aggression>traits.miles_groove.aggression and traits.nova_pulse.consistency>traits.jax_riot.consistency,"distinct driver personalities survive seeded grid")
-- Any driver that appears twice in the field shows its second car as "<name> #2" (which driver repeats depends on the roster).
local duplicate,repeats=true,0
for _,e in ipairs(s.entries) do if e.duplicate==2 then repeats=repeats+1;duplicate=duplicate and e.display_name==e.driver_name.." #2" end end
check(duplicate and repeats>0,"duplicate display")
local restricted={spawns=track.spawns,max_grid_size=6}
check(difficulty.grid(restricted,"legendary_set")==6,"safe grid cap")
low.race.phase="racing"
for i=1,120 do runtime.step(low,{throttle=0,brake=0,steer=0,drift=false,jump=false},1/60,true) end
check(low.race.elapsed>1.9,"configured AI runs shared gameplay step")
local d,k=s.race.drivers[1],s.karts[1]
s.race.phase="racing";s.race.elapsed=5;d.valid_progress=true;d.progress=2;d.passed=2;d.laps=0
local node=20;local point=track.points[node]
k.x,k.z,k.yaw,k.speed=point.x,point.z,point.yaw,18
k.vx,k.vz=math.sin(point.yaw)*18,math.cos(point.yaw)*18
check(score.award(s,1,"jump","test_ramp")==80,"configured base award")
check(score.award(s,1,"jump","test_ramp")==0,"cooldown")
s.race.elapsed=8;d.progress=2.2
check(score.award(s,1,"jump","test_ramp")==0,"once per lap source")
k.speed=0
check(score.award(s,1,"drift")==0,"stationary farm")
k.speed=18;k.vx,k.vz=-k.vx,-k.vz
check(score.award(s,1,"drift")==0,"reverse farm")
k.vx,k.vz=-k.vx,-k.vz;d.valid_progress=false
check(score.award(s,1,"drift")==0,"invalid gate progress")
d.valid_progress=true;d.progress=2.3
check(score.award(s,1,"drift")>0 and s.scoring[1].multiplier==1.2,"style increase")
for n=1,20 do s.race.elapsed=s.race.elapsed+2;d.progress=d.progress+.1;score.award(s,1,"drift") end
check(s.scoring[1].multiplier==3,"style cap")
local before=s.scoring[1].total
events.emit(s.bus,"recovery",{driver_id=1})
check(s.scoring[1].total==before and s.scoring[1].multiplier==1.5,"forgiving recovery loss")
d.laps=0;s.race.elapsed=s.race.elapsed+5;d.progress=5
check(score.award(s,1,"jump","test_ramp")==0,"claims survive recovery")
d.laps=1
check(score.award(s,1,"jump","test_ramp")>0,"new valid lap")
score.tick(s);d.progress=4
check(score.award(s,1,"shortcut","other")==0,"reversed progress highwater")
d.progress=5.2;d.finished=true;d.finish_time=160;d.best_lap=51;d.position=1
score.tick(s);before=s.scoring[1].total
s.race.elapsed=190;events.emit(s.bus,"recovery",{driver_id=1})
check(score.award(s,1,"drift")==0 and s.scoring[1].total==before,"finish freezes telemetry")
local rows=standings.snapshot(s,true)
check(#rows==12 and rows[2].status=="dnf" and rows[2].total_time==nil,"honest DNF table")
check(rows[1].championship_points==15 and rows[2].championship_points==0,"finished-only championship points")
check(standings.time(144.811)=="2:24.811","millisecond formatting")
local launch={race_id="fixture_1",track_id="iron_chorus",world_id="metal",driver_id="kira_volt",kart_id="riff_runner"}
local result=complete.result(s,launch,p)
check(result.race_score==result.position_reward+result.riff_score+result.bonus_score,"separate score components")
check(result.position_reward==1000 and result.rating and result.progression_earned>0,"result foundation")
-- Performance ratings and Race Difficulty are different vocabularies: no rating may reuse a difficulty id or name.
do
    local taken={}
    for _,d in ipairs(require "game.content.foundation.difficulties") do taken[d.id]=true;taken[d.name:lower()]=true end
    for _,r in ipairs(require("game.content.foundation.results").ratings) do
        check(not taken[r.id] and not taken[r.name:lower()],"rating "..r.name.." reuses a difficulty name")
    end
    check(result.rating_name~=nil and not taken[result.rating_name:lower()],"a committed result names its rating with the rating vocabulary")
end
check(#result.challenges_completed>=2,"data-driven challenges")
local writes=0
check(complete.commit(result,p,function() writes=writes+1;return false end),"commit")
local fans=p.fans
check(result.save_pending and writes==1,"save failure retains earned progression")
check(result.campaign and result.campaign.position==1 and result.campaign.trophy=="gold" and p.campaign.tracks.iron_chorus.best_position==1,"commit records the best finish and trophy")
check(result.campaign.unlocked_id=="razorline_riot" and p.campaign.unlocked.razorline_riot,"first place unlocks the next track")
check(not complete.commit(result,p) and p.fans==fans,"idempotent rewards")
check(p.campaign.tracks.iron_chorus.best_position==1,"idempotent campaign")
check(p.records.iron_chorus.overall.best_total==160,"persistent record data")
check(p.records.iron_chorus.difficulties.legendary_set.best_lap==51,"difficulty records")
-- Times belong to the layout they were driven on: a rebuilt track declares a revision, older times are parked, not compared.
do
    local rec=require "game.core.progression.records"
    local layout=rec.layout("iron_chorus")
    check(layout and layout>=4,"Iron Chorus declares its layout revision")
    check(rec.layout("no_such_track")==nil and rec.layout("frostfire_run")==3,"unregistered tracks have no revision, Frostfire Run declares its rebuilt lap (3: the rescue pass)")
    check(p.records.iron_chorus.overall.layout==layout and select(1,rec.times(p.records.iron_chorus.overall,"iron_chorus"))==160,"a fresh record carries the revision and its times count")
    local old=profile.sanitize({records={iron_chorus={overall={best_total=125.4,best_lap=39.8,best_riff=9000,best_rating="electric",best_position=1},
        difficulties={headliner={best_total=125.4,best_lap=39.8,best_riff=9000,best_position=2}}},frostfire_run={overall={best_total=140,best_lap=45,layout=rec.layout("frostfire_run")}}}})
    local t,l=rec.times(old.records.iron_chorus.overall,"iron_chorus")
    check(t==nil and l==nil,"times from before the layout revision do not count on the rebuilt track")
    check(select(1,rec.times(old.records.frostfire_run.overall,"frostfire_run"))==140,"other tracks keep their stored times")
    local slow={track_id="iron_chorus",difficulty="headliner",total_time=250,best_lap=80,riff_score=1000,rating="solid",player_position=3}
    rec.apply(old,slow)
    local o=old.records.iron_chorus.overall
    check(o.best_total==250 and o.best_lap==80 and o.layout==layout,"the first race on the new layout sets the new times, however slow")
    check(o.legacy_times and o.legacy_times.best_total==125.4 and o.legacy_times.best_lap==39.8 and o.legacy_times.layout==0,"old times are parked, not deleted")
    check(o.best_riff==9000 and o.best_rating=="electric" and o.best_position==1,"score, rating and finishing place survive the revision")
    check(old.records.iron_chorus.difficulties.headliner.best_position==2,"per-difficulty progress survives the revision")
    local back=profile.sanitize(old)
    check(back.records.iron_chorus.overall.layout==layout and back.records.iron_chorus.overall.legacy_times.best_lap==39.8,"layout and parked times round-trip through the save sanitizer")
    check(select(1,rec.times(back.records.iron_chorus.overall,"iron_chorus"))==250,"after a save round trip the new times count")
    local quicker={track_id="iron_chorus",difficulty="headliner",total_time=240,best_lap=76,riff_score=500,rating="solid",player_position=4}
    rec.apply(old,quicker)
    check(old.records.iron_chorus.overall.best_total==240 and old.records.iron_chorus.overall.legacy_times.best_total==125.4,"later races improve the new times and leave the parked slot alone")
    check(profile.sanitize({records={iron_chorus={overall={best_total=100,layout=-3,legacy_times="x"}}}}).records.iron_chorus.overall.legacy_times==nil,"malformed layout data is sanitized")
end
check(p.unlocks.kart_color.iron_chorus_orange and p.unlocks.title.legendary_chorus,"prestige cosmetics")
launch.race_id="fixture_2";local next_result=complete.result(s,launch,p)
check(#next_result.challenges_completed==0,"one-time challenge reward")
local champ=require("game.core.race.championship").new("future")
check(require("game.core.race.championship").add(champ,result),"championship consumes result")
check(champ.standings.entrant_1.points==15 and champ.standings.entrant_1.wins==1,"championship points separate")
check(not require("game.core.race.championship").add(champ,result),"championship idempotency")
-- Already-completed easy challenges can qualify at higher difficulty without paying twice.
local prestige=profile.sanitize({})
prestige.challenges.iron_chorus={};prestige.challenge_difficulties.iron_chorus={}
for _,c in ipairs(require("game.content.foundation.tracks").iron_chorus.challenges) do
    prestige.challenges.iron_chorus[c.id]=true;prestige.challenge_difficulties.iron_chorus[c.id]=1
end
local challenge_result={track_id="iron_chorus",difficulty="headliner",assists={auto_recovery=true},player_position=1,
    best_lap=51,riff_score=25000,telemetry={routes={backstage_cut=true},respawns=0}}
local newly,qualifying=require("game.core.progression.challenges").evaluate(challenge_result,prestige)
check(#newly==0 and qualifying.sound_barrier==3,"higher qualification without duplicate challenge payout")
challenge_result.challenges_completed=newly;challenge_result.challenge_qualifying=qualifying
require("game.core.progression.challenges").apply(challenge_result,prestige)
require("game.core.progression.rewards").unlock(challenge_result,prestige)
check(prestige.unlocks.cosmetic_trail.chorus_cyan,"all Headliner+ prestige reward")
local list=require("game.content.foundation.tracks").iron_chorus.challenges
list[#list+1]={id="test_repeatable",display_name="Test",description="Test",condition="position",target=3,reward={fans=1},repeatable=true,assists={auto_recovery=false}}
newly=require("game.core.progression.challenges").evaluate(challenge_result,prestige)
check(#newly==0,"explicit per-challenge assist restriction")
challenge_result.assists.auto_recovery=false
newly=require("game.core.progression.challenges").evaluate(challenge_result,prestige)
check(#newly==1,"repeatable challenge condition")
list[#list]=nil
local storage={};local fail=false
sys={get_config_string=function() return "" end,get_save_file=function() return "fixture" end,
    load=function(path) if storage[path]=="corrupt" then error("invalid file") end;return storage[path] or {} end,
    save=function(path,data) if fail then error("disk unavailable") end;storage[path]=data;return true end}
profile.current=p;check(profile.save(p),"save adapter")
check(profile.load().fans==fans,"restart persistence")
local preferences=require "game.app.preferences"
profile.current.master=.6;preferences.save(profile.current)
check(profile.load().fans==fans and profile.current.master==.6,"settings save preserves progression")
storage.fixture="corrupt";check(profile.load().fans==fans,"backup recovery")
storage.fixture={version=99,fans=100};profile.load();check(not profile.save(profile.current),"future save version protected")
profile.read_only=false;profile.current=p
print("FOUNDATION PASS: "..count.." scoring, farming, grids, results, rewards, migration and persistence assertions")
