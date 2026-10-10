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
local garage=require "game.core.progression.garage"
local campaign=require "game.core.progression.campaign"
local catalog=require "game.content.catalog"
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
    campaign.apply(p,r,catalog.track_ids("metal"),"metal")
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
local best={position=1,routes={backstage_cut=true},riff=25000,respawns=0,best_lap=50}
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

-- Real collections: defaults and existing roster access are counted, locked cosmetics are previewable.
local m=model.build(fresh)
local n,owned=0,0
for _,t in ipairs(m.tiles) do n=n+t.total;owned=owned+t.owned end
check(#m.tabs==4 and #m.tiles==#garage.slots and m.total==n and m.owned==owned,"catalog drives all totals")
check(m.rows[1].default and m.rows[1].equipped and m.rows[1].name=="Factory Paint","factory default")
local orange=row_of(m,ORANGE)
check(orange.state=="locked" and not orange.can_equip and orange.preview.paint,"locked paint still previews")
check(orange.requirements[1].text=="Finish Iron Chorus on Encore or higher","legacy Orange requirement unchanged")
check(model.equip(fresh,orange)=="locked" and not fresh.equipped.kart_color,"locked preview never persists")
check(m.milestone.target==500 and m.milestone.name=="Rising Fan","original first Fans reward preserved")
local md=model.build(fresh,{tab="driver"})
check(#md.rows==#garage.roster("driver") and md.rows[1].equipped,"all existing drivers retained")
for _,r in ipairs(md.rows) do check(r.owned and r.roster_id,"starter drivers were not retroactively locked") end
local mk=model.build(fresh,{tab="kart",slot="kart"})
for _,r in ipairs(mk.rows) do check(r.owned and r.preview.kart==r.roster_id,"all real karts have preview IDs") end
local trail=row_of(model.build(fresh,{tab="effects"}),CYAN)
check(trail.requirements[1].text=="Complete every Iron Chorus challenge on Headliner or higher" and #trail.requirements[1].items==#tracks.iron_chorus.challenges,"legacy trail challenge rule stays exact")
check(trail.preview.effect and not m.rows[1].preview.effect,"effect previews run only for effect slots")

-- Fans now offer a visible goal above the supplied 9,515 profile.
local mid=profile.sanitize({fans=9515});rewards.sync(mid)
local mm=model.build(mid)
check(mm.milestone.name=="Neon Pulse" and mm.milestone.target==10000 and mm.milestone.fraction==.9515,"motivating next milestone")
local neon=row_of(mm,"kart_color:neon_pulse")
check(neon.state=="locked" and model.equip(mid,neon)=="locked","milestone below threshold refuses equip")
mid.fans=10000;check(#rewards.sync(mid)>0,"threshold grants reward once")
neon=row_of(model.build(mid),"kart_color:neon_pulse")
check(model.equip(mid,neon)=="equipped" and mid.equipped.kart_color=="neon_pulse","earned paint persists")
local before=garage.stats(mid)
local wheel=row_of(model.build(mid,{tab="accessories"}),"wheel_style:neon_ring")
check(model.equip(mid,wheel)=="equipped" and garage.look(mid).wheel_style,"real wheel finish equip")
for i,v in ipairs(garage.stats(mid).values) do check(v[2]==before.values[i][2],"cosmetics never change base handling") end
local rebuilt=profile.sanitize(mid)
check(rebuilt.equipped.kart_color=="neon_pulse" and rebuilt.equipped.wheel_style=="neon_ring","save round trip preserves equips")

-- Additive loadouts adopt legacy choices, stay independent per kart, and preserve unknown future IDs.
local legacy_look=profile.sanitize({version=4,unlocks={kart_color={iron_chorus_orange=true}},equipped={kart_color="iron_chorus_orange"}})
check(legacy_look.garage_loadouts.riff_runner.kart_color=="iron_chorus_orange","legacy equipped paint adopted")
check(garage.choose_kart(legacy_look,"ironclad") and legacy_look.equipped.kart_color==nil,"new kart uses factory default")
check(garage.choose_kart(legacy_look,"riff_runner") and legacy_look.equipped.kart_color=="iron_chorus_orange","return restores legacy paint")
local loaded=profile.sanitize(legacy_look)
check(garage.selected(loaded).kart=="riff_runner" and loaded.equipped.kart_color=="iron_chorus_orange","loadout survives restart")
check(not garage.choose_kart(loaded,"missing") and garage.selected(loaded).kart=="riff_runner","unknown kart never replaces valid selection")
local unknown=profile.sanitize({garage_loadouts={future_kart={livery="future_item"}},equipped={title="future_title"}})
check(unknown.garage_loadouts.future_kart.livery=="future_item" and unknown.equipped.title=="future_title","future IDs round trip without loss")
check(garage.compatible({compatible_with={"riff_runner"}},"riff_runner") and not garage.compatible({compatible_with={"riff_runner"}},"ironclad"),"compatibility rules")

local selected_legacy=profile.sanitize({equipped={kart="ironclad",kart_color="iron_chorus_orange"},unlocks={kart_color={iron_chorus_orange=true}}})
check(selected_legacy.garage_loadouts.ironclad.kart_color=="iron_chorus_orange","legacy nonstarter kart keeps its own look")
loaded.garage_loadouts.riff_runner.future_slot="future_item";garage.save_loadout(loaded)
check(loaded.garage_loadouts.riff_runner.future_slot=="future_item","editing a known slot keeps future slots")
local boost_preview=model.build(mid,{tab="effects",slot="boost_effect"}).rows[1].preview
check(boost_preview.effect_kind=="boost_effect" and trail.preview.effect_kind=="cosmetic_trail","effect preview distinguishes boost and trail")
-- Profile default previews must explicitly clear a title/badge, with no save write.
local titled=profile.sanitize({fans=15000});rewards.sync(titled)
local title_rows=model.build(titled,{tab="driver",slot="title"})
model.equip(titled,row_of(title_rows,"title:encore"))
local default_preview=model.build(titled,{tab="driver",slot="title"}).rows[1].preview
check(default_preview.title==false and titled.equipped.title=="encore","No Title previews correctly without equipping")
check(model.profile_line(titled)=="Encore","main-menu profile copy follows equipped title")

-- All track wins and world trophies are authoritative, including sticky world flags.
local gold=profile.sanitize({fans=15000})
for _,id in ipairs(catalog.track_ids("metal")) do rewards.unlock(race(gold,with(best,{track=id,difficulty="legendary_set"})),gold) end
local all=rewards.sync(gold)
check(model.build(gold).owned==model.build(gold).total and model.build(gold).milestone==nil,"full real catalog can be earned")
check(gold.unlocks.kart_color.stage_gold and gold.unlocks.wheel_style.championship_rims,"world perfect and complete rewards")
local sticky=profile.sanitize({campaign={worlds={metal={perfect=true}}}});rewards.sync(sticky)
check(sticky.unlocks.kart_color.stage_gold,"world reward stays earned when tracks are later appended")
local earned=rewards.unseen(gold);check(#earned>0,"unlock flow has unread rewards")
for _,r in ipairs(earned) do rewards.mark_seen(gold,r) end
check(#rewards.unseen(profile.sanitize(gold))==0,"seen flags persist")
for _,r in ipairs(rewards.data) do
 check(r.blurb and #r.blurb<=80 and copy.KIND[r.type],"reward describes its real use")
 check(#progress.requirements(fresh,r)>0,"every reward has an exact deterministic rule")
end
check(model.step_tab("kart",1)=="driver" and model.step_tab("kart",-1)=="effects","four-category wrap")
for _,kind in ipairs({"keyboard","gamepad","both"}) do check(#model.HELP[kind]==5,"device-aware footer") end
print("GARAGE MODEL PASS: "..count.." reward parity, legacy saves, loadouts, previews, roster, NEW and stats assertions")
