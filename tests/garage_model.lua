-- Garage data and view-model: profile-derived reward progress (parity with the commit-time unlock rules), seen/NEW persistence,
-- per-difficulty best finish, requirement copy, tabs, equip rules, previews, challenge collection and the profile line.
-- Pure Lua; this does not prove the GUI renders - ./tools/defold garage-shots does.
local profile=require "game.core.progression.profile"
local rewards=require "game.core.progression.rewards"
local progress=require "game.core.progression.reward_progress"
local records=require "game.core.progression.records"
local challenges=require "game.core.progression.challenges"
local difficulty=require "game.core.race.difficulty"
local tracks=require "game.content.foundation.tracks"
local model=require "game.ui.garage.model"
local copy=require "game.ui.garage.copy"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function ids(list) local out={};for _,r in ipairs(list) do out[#out+1]=r.id end;table.sort(out);return table.concat(out,",") end
local function row_of(m,key) for _,r in ipairs(m.rows) do if r.key==key then return r end end end
local ORANGE,CYAN,HEADLINER,LEGEND,BADGE="kart_color:iron_chorus_orange","cosmetic_trail:chorus_cyan","title:iron_chorus_headliner","title:legendary_chorus","badge:rising_fan"

-- A finished race as the commit path sees it, applied to a profile without the reward check (that is the variable under test).
local function race(p,o)
    local r={track_id=o.track or "iron_chorus",difficulty=o.difficulty,player_position=o.position,total_time=100,best_lap=o.best_lap or 70,
        riff_score=o.riff or 1000,rating="x",assists={auto_recovery=true,track_guidance=true},
        telemetry={routes=o.routes or {},respawns=o.respawns or 9}}
    r.challenges_completed,r.challenge_qualifying=challenges.evaluate(r,p)
    challenges.apply(r,p);records.apply(p,r);p.fans=p.fans+(o.fans or 0)
    return r
end
local function commit_unlocks(script)
    local p=profile.sanitize({});local got={}
    for _,o in ipairs(script) do for _,r in ipairs(rewards.unlock(race(p,o),p)) do got[#got+1]=r end end
    return p,ids(got)
end
local function derived_unlocks(script)
    local p=profile.sanitize({})
    for _,o in ipairs(script) do race(p,o) end
    return p,ids(rewards.sync(p))
end

-- Parity: the profile-only rules unlock exactly what the commit-time rules unlock, for every authored reward.
local best={position=1,routes={backstage_cut=true},riff=24000,respawns=0,best_lap=50}
local function with(base,o) local r={};for k,v in pairs(base) do r[k]=v end;for k,v in pairs(o) do r[k]=v end;return r end
local scenarios={
    {name="nothing",script={{difficulty="warm_up",position=5}}},
    {name="encore finish in last place",script={{difficulty="encore",position=8}}},
    {name="legendary win",script={with(best,{difficulty="legendary_set"})}},
    {name="legendary second place",script={with(best,{difficulty="legendary_set",position=2})}},
    {name="headliner sweep",script={with(best,{difficulty="headliner"})}},
    {name="warm-up sweep is not Headliner+",script={with(best,{difficulty="warm_up"})}},
    {name="500 Fans on another track",script={{track="razorline_riot",difficulty="warm_up",position=6,fans=600}}},
    {name="podium then separate sweep",script={{difficulty="headliner",position=3},with(best,{difficulty="encore"})}},
}
for _,s in ipairs(scenarios) do
    local _,by_commit=commit_unlocks(s.script)
    local _,by_profile=derived_unlocks(s.script)
    check(by_commit==by_profile,s.name..": commit '"..by_commit.."' vs profile '"..by_profile.."'")
end
local _,legend=derived_unlocks(scenarios[3].script)
check(legend:find("legendary_title") and legend:find("iron_chorus_paint") and legend:find("headliner_trail") and legend:find("iron_chorus_title"),"a legendary win proves paint, both titles and the trail")
local fresh=profile.sanitize({})
check(#rewards.sync(fresh)==0 and ids(rewards.sync(fresh))=="","a fresh profile owns nothing")

-- Sync writes ownership once, is idempotent, and never revokes a stored unlock (old saves without best_position).
local p=profile.sanitize({});race(p,with(best,{difficulty="legendary_set"}))
local first=rewards.sync(p);check(#first>=4 and #rewards.sync(p)==0,"sync is idempotent")
check(p.unlocks.title.legendary_chorus and rewards.stored(p,rewards.data[4]),"derived ownership is stored once")
local legacy=profile.sanitize({unlocks={title={legendary_chorus=true}},records={iron_chorus={overall={best_total=90},difficulties={legendary_set={best_total=90}}}}})
check(rewards.owned(legacy,rewards.data[4]) and #rewards.sync(legacy)>=1 and rewards.stored(legacy,rewards.data[4]),"a stored unlock survives without per-difficulty placement")
local unplaced=profile.sanitize({records={iron_chorus={overall={best_total=90},difficulties={legendary_set={best_total=90}}}}})
check(not rewards.owned(unplaced,rewards.data[4]),"an unplaced legendary record does not prove the win")
local req=progress.requirements(unplaced,rewards.data[4])[1]
check(req.kind=="position" and req.raced and req.best==nil and not req.met,"raced but placement unknown is reported honestly")

-- Records and saves: best_position keeps the best place, sanitises bad data, and seen_rewards seeds from older saves.
local q=profile.sanitize({});race(q,{difficulty="headliner",position=4});race(q,{difficulty="headliner",position=2});race(q,{difficulty="headliner",position=6})
check(q.records.iron_chorus.difficulties.headliner.best_position==2 and q.records.iron_chorus.overall.best_position==2,"best finish only improves")
local dirty=profile.sanitize({records={iron_chorus={overall={best_position=0},difficulties={headliner={best_position=2.7},encore={best_position="1"},warm_up={best_position=5000}}}}})
check(dirty.records.iron_chorus.difficulties.headliner.best_position==2 and dirty.records.iron_chorus.difficulties.encore.best_position==nil
    and dirty.records.iron_chorus.difficulties.warm_up.best_position==nil and dirty.records.iron_chorus.overall.best_position==nil,"best_position sanitised")
local old=profile.sanitize({version=3,fans=900,unlocks={badge={rising_fan=true},title={legendary_chorus=true}}})
check(old.seen_rewards.first_fans_badge and old.seen_rewards.legendary_title and #rewards.unseen(old)==0,"an older save does not flood with NEW")
local explicit=profile.sanitize({unlocks={badge={rising_fan=true}},seen_rewards={}})
check(ids(rewards.unseen(explicit))=="first_fans_badge","an explicit empty seen list keeps rewards NEW")
local junk=profile.sanitize({seen_rewards={first_fans_badge=true,[5]=true,bogus="yes"}})
check(junk.seen_rewards.first_fans_badge and junk.seen_rewards.bogus==nil,"seen_rewards sanitised")
check(rewards.mark_seen(explicit,rewards.data[1]) and not rewards.mark_seen(explicit,rewards.data[1]) and #rewards.unseen(explicit)==0,"mark_seen is idempotent")
local round=profile.sanitize(explicit);check(round.seen_rewards.first_fans_badge and profile.sanitize(round).seen_rewards.first_fans_badge,"seen_rewards round trip")
local migrated=profile.sanitize(profile.sanitize({fans=3}));check(next(migrated.seen_rewards)==nil,"a fresh profile has an empty seen list")

-- Fresh profile: defaults are equipped, everything else shows what to do, and the Fans goal is visible.
local m=model.build(fresh)
check(m.fresh and m.owned==0 and m.total==5 and m.fans==0 and #m.tabs==3 and m.tab=="kart","fresh header numbers")
check(#m.rows==4 and m.rows[1].default and m.rows[1].equipped and m.rows[1].name=="Factory Paint" and m.rows[1].state=="equipped","default paint is equipped")
check(m.rows[3].default and m.rows[3].equipped and m.rows[3].name=="Standard Sparks","default trail is equipped")
local orange=row_of(m,ORANGE)
check(orange.state=="locked" and not orange.can_equip and orange.kind_label=="KART COLOR" and orange.blurb:find("orange"),"orange is a locked kart color with a description")
check(orange.requirements[1].text=="Finish Iron Chorus on Encore or higher" and orange.progress.text=="Not finished yet","orange requirement and progress")
check(orange.effect:find("kart body") and orange.effect:find("every race") and m.helper:find("do not change kart performance"),"where it is used and the no-performance promise")
local head=model.header(m)
check(head.fans=="0" and head.rewards=="0 / 5","fresh header: Fans and rewards owned / total")
check(model.header({fans=1503,owned=3,total=5}).fans=="1,503" and model.header({fans=1503,owned=3,total=5}).rewards=="3 / 5","the header formats Fans with a thousands separator and rewards as owned / total")
check(model.header({fans=1234567,owned=5,total=5}).fans=="1,234,567","millions get separators too")
local where={};for _,kind in ipairs({"kart_color","cosmetic_trail","title","badge"}) do where[kind]=copy.KIND[kind].effect end
check(where.kart_color:find("Garage") and where.cosmetic_trail:find("boost sparks") and where.title:find("main menu") and where.badge:find("Player Card"),"every reward kind says where it is used")
local trail=row_of(m,CYAN);local tr=trail.requirements[1]
check(trail.kind_label=="COSMETIC TRAIL" and tr.text=="Complete every Iron Chorus challenge on Headliner or higher" and #tr.items==#tracks.iron_chorus.challenges
    and tr.progress.text=="0 / 5 challenges" and trail.effect:find("boost sparks"),"trail requirement lists the real challenges")
check(m.milestone and m.milestone.target==500 and m.milestone.current==0 and m.milestone.fraction==0 and m.milestone.name=="Rising Fan" and m.milestone.kind_label=="BADGE","next Fan milestone")
check(m.fans_info:find("Higher difficulty") and copy.FRESH:find("Race to earn Fans"),"Fans explanation and fresh-profile line")
local pm=model.build(fresh,{tab="profile"})
check(#pm.rows==5 and pm.rows[1].name=="No Title" and pm.rows[1].equipped and pm.rows[4].name=="No Badge","profile defaults")
check(row_of(pm,HEADLINER).requirements[1].text=="Complete the Iron Chorus challenge: First Headliner" and row_of(pm,HEADLINER).requirements[1].detail,"title requirement uses the real challenge")
check(row_of(pm,LEGEND).requirements[1].text=="Win Iron Chorus on Legendary Set" and row_of(pm,LEGEND).progress.text=="Not raced on Legendary Set yet","legendary requirement")
check(row_of(pm,BADGE).progress.text=="0 / 500 Fans" and row_of(pm,BADGE).progress.fraction==0,"badge Fans progress")

-- Mid progress: Fans progress, a derived unlock (no stored entry yet) and equip/preview/NEW.
local mid=profile.sanitize({fans=340});race(mid,{difficulty="encore",position=8})
local mm=model.build(mid)
check(mm.milestone.fraction==.68 and mm.milestone.current==340 and mm.fans==340,"Fan milestone progress")
orange=row_of(mm,ORANGE)
check(orange.owned and orange.state=="unlocked" and orange.can_equip and orange.requirements[1].met and mm.owned==1 and not mm.fresh,"a profile that already qualifies shows unlocked")
check(row_of(mm,ORANGE).preview.paint and orange.preview.paint[1]==1 and orange.preview.trail==nil,"selecting the color previews it on the kart")
check(model.equip(mid,orange)=="equipped" and mid.equipped.kart_color=="iron_chorus_orange" and rewards.stored(mid,rewards.data[3]),"equip stores the derived unlock and the choice")
mm=model.build(mid);check(row_of(mm,ORANGE).state=="equipped" and row_of(mm,ORANGE).equipped and not row_of(mm,ORANGE).can_equip and not mm.rows[1].equipped,"orange is marked equipped")
check(model.equip(mid,row_of(mm,ORANGE))=="already","equipping twice is a no-op")
check(model.equip(mid,row_of(mm,CYAN))=="locked" and mid.equipped.cosmetic_trail==nil,"a locked reward cannot be equipped")
check(model.equip(mid,mm.rows[1])=="equipped" and mid.equipped.kart_color==nil and model.build(mid).rows[1].equipped,"the default entry restores factory paint")
check(row_of(model.build(mid),ORANGE).preview.paint~=nil and model.build(mid).rows[1].preview.paint==nil,"previews follow the highlighted row")

-- Previews combine the highlighted choice with what is already equipped.
local full=profile.sanitize({fans=900});race(full,with(best,{difficulty="legendary_set"}));rewards.sync(full)
model.equip(full,row_of(model.build(full),ORANGE))
model.equip(full,row_of(model.build(full,{tab="profile"}),LEGEND));model.equip(full,row_of(model.build(full,{tab="profile"}),BADGE))
local fm=model.build(full)
local cyan=row_of(fm,CYAN)
check(cyan.preview.paint[1]==1 and cyan.preview.trail[3]==1 and fm.milestone==nil and fm.owned==5,"a trail preview keeps the equipped paint; all milestones reached")
check(model.player(full).title=="Legendary Chorus" and model.player(full).badge=="Rising Fan" and model.profile_line(full)=="Legendary Chorus  /  Rising Fan","player card and profile line")
check(model.player(full,{title="Iron Chorus Headliner"}).title=="Iron Chorus Headliner","player card previews a highlighted title")
local badge_only=profile.sanitize({fans=900});rewards.sync(badge_only);model.equip(badge_only,row_of(model.build(badge_only,{tab="profile"}),BADGE))
check(model.profile_line(badge_only)=="Rising Fan" and model.profile_line(fresh)=="","no stray separator when only a badge is equipped")
local stale=profile.sanitize({equipped={title="legendary_chorus",kart_color="no_such"}})
check(model.build(stale,{tab="profile"}).rows[1].equipped and model.build(stale).rows[1].equipped and model.profile_line(stale)=="","equipped rewards that are not owned are ignored")

-- NEW: unseen rewards are flagged per row and per tab until marked seen; the screen can pass its own set.
local fresh_unlock=profile.sanitize({});local res=race(fresh_unlock,{difficulty="encore",position=2});rewards.unlock(res,fresh_unlock)
local nm=model.build(fresh_unlock)
check(row_of(nm,ORANGE).new and nm.tabs[1].new>=1 and nm.tabs[2].new==1 and nm.tabs[3].new==0 and not row_of(nm,CYAN).new,"new rewards are flagged per row and tab")
check(not row_of(model.build(fresh_unlock,{new={}}),ORANGE).new,"the screen can hold a NEW flag set of its own")
rewards.mark_seen(fresh_unlock,rewards.data[3]);rewards.mark_seen(fresh_unlock,rewards.data[2])
check(not row_of(model.build(fresh_unlock),ORANGE).new and model.build(fresh_unlock).tabs[1].new==0,"viewing clears NEW")

-- Collection: one row per track with real challenges, completion from the profile, and which rewards each one feeds.
local cm=model.build(full,{tab="collection"})
check(#cm.rows==5 and cm.rows[1].name=="Iron Chorus" and cm.rows[1].state=="complete" and cm.rows[1].count==5,"collection lists every track's challenges")
check(cm.rows[1].effect:find("Iron Chorus Headliner") and cm.rows[1].effect:find("Chorus Cyan"),"Iron Chorus challenges name the rewards they feed")
check(cm.rows[2].effect:find("Pays Fans only") and cm.rows[2].state=="progress" and cm.rows[2].count==0,"tracks without a Garage reward say so")
local lines=cm.rows[1].requirements[1].items
check(#lines==5 and lines[1].met and lines[1].text=="First Headliner" and lines[1].tier=="Legendary Set","challenge lines show the best tier")
check(cm.rows[1].blurb:find("100 Fans") and not cm.rows[1].can_equip and model.equip(full,cm.rows[1])=="none","collection rows are information only")

-- Copy and helpers.
check(copy.ordinal(1)=="1st" and copy.ordinal(2)=="2nd" and copy.ordinal(3)=="3rd" and copy.ordinal(4)=="4th" and copy.ordinal(11)=="11th" and copy.ordinal(22)=="22nd","ordinals")
local top=difficulty.index("legendary_set")
check(copy.describe({kind="difficulty",track="iron_chorus",min=top,best=0,met=false}).text=="Finish Iron Chorus on Legendary Set","no 'or higher' on the top difficulty")
check(copy.describe({kind="position",track="iron_chorus",min=3,position=3,raced=false,met=false}).text=="Finish Iron Chorus in the top 3 on Headliner or higher","podium wording")
check(model.step_tab("kart",1)=="profile" and model.step_tab("kart",-1)=="collection" and model.step_tab("collection",1)=="kart" and model.tab_index("nope")==1,"tab stepping wraps")
for _,kind in ipairs({"keyboard","gamepad","both"}) do check(#model.HELP[kind]==4,"four footer words for "..kind) end
for _,r in ipairs(rewards.data) do
    check(r.blurb and #r.blurb<=80 and copy.KIND[r.type],"reward "..r.id.." answers what it is")
    check(#progress.requirements(fresh,r)>0,"reward "..r.id.." has a derivable requirement")
end
print("GARAGE MODEL PASS: "..count.." derived progress, parity, saves, NEW, requirements, equip, previews and collection assertions")
