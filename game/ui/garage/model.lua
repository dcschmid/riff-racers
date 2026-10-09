-- Pure Garage view-model. Catalog owns categories, compatibility and presentation metadata.
local rewards=require "game.core.progression.rewards"
local progress=require "game.core.progression.reward_progress"
local garage=require "game.core.progression.garage"
local copy=require "game.ui.garage.copy"
local format=require "game.ui.common.format"
local M={TABS=garage.categories}
M.HELP={keyboard={{"ARROWS / WASD","NAVIGATE"},{"TAB","CATEGORY"},{"PGUP / PGDN","KART"},{"ENTER","EQUIP"},{"ESC","BACK"}},
 gamepad={{"D-PAD / STICK","NAVIGATE"},{"LB / RB","CATEGORY"},{"Y","KART"},{"A","EQUIP"},{"B","BACK"}},
 both={{"ARROWS / D-PAD","NAVIGATE"},{"TAB / LB / RB","CATEGORY"},{"PGUP / Y","KART"},{"ENTER / A","EQUIP"},{"ESC / B","BACK"}}}
local function first_progress(reqs)
 for _,r in ipairs(reqs) do if r.progress and r.progress.fraction then return r.progress end end
 for _,r in ipairs(reqs) do if r.progress then return r.progress end end
end
local function row(profile,r,newset)
 local s=garage.slot(r.type);local owned=rewards.owned(profile,r);local equipped=rewards.equipped(profile,r.type)==r
 local reqs={};for i,req in ipairs(progress.requirements(profile,r)) do reqs[i]=copy.describe(req) end
 local compatible=garage.compatible(r,garage.selected(profile).kart)
 return {key=r.type..":"..r.unlock_id,id=r.id,kind=r.type,kind_label=s.kind_label,name=r.name,blurb=r.blurb,
 effect=s.effect,reward=r,color=r.color,rarity=r.rarity or "SPECIAL",owned=owned,equipped=equipped,
 state=equipped and "equipped" or owned and "unlocked" or "locked",can_equip=owned and not equipped and compatible,
 compatible=compatible,new=newset[r.id]==true,requirements=reqs,progress=first_progress(reqs)}
end
local function default_row(profile,s)
 local d=s.default;local equipped=rewards.equipped(profile,s.id)==nil
 return {key="default:"..s.id,kind=s.id,kind_label=s.kind_label,name=d.name,blurb=d.blurb,effect=d.effect,
 default=true,rarity="STANDARD",owned=true,equipped=equipped,state=equipped and "equipped" or "unlocked",
 can_equip=not equipped,new=false,requirements={{text="Always available",met=true}}}
end
local function roster_rows(profile,s,newset)
 local rows={};local chosen=garage.selected(profile)[s.id]
 for _,d in ipairs(garage.roster(s.id)) do
  local owned=((profile.unlocks or {})[s.id] or {})[d.id]==true
  local reqs={{text="Available from the start",met=owned}};local reward
  for _,r in ipairs(rewards.data) do if r.type==s.id and r.unlock_id==d.id then
   reward=r;owned=rewards.owned(profile,r);reqs={};for i,req in ipairs(progress.requirements(profile,r)) do reqs[i]=copy.describe(req) end
  end end
  local equipped=chosen==d.id
  rows[#rows+1]={key=s.id..":"..d.id,id=reward and reward.id,roster_id=d.id,kind=s.id,kind_label=s.kind_label,name=d.display_name,
   blurb=s.id=="driver" and (d.personality:gsub("_"," ").." / "..table.concat(d.affinity," + ")) or "A distinct kart silhouette and base handling profile.",
   effect=s.effect,reward=reward,color=d.colors and d.colors.accent,owned=owned,equipped=equipped,rarity="STANDARD",
   state=equipped and "equipped" or owned and "unlocked" or "locked",can_equip=owned and not equipped,requirements=reqs,new=reward and newset[reward.id]==true or false}
 end
 return rows
end
function M.tab_index(id) for i,t in ipairs(M.TABS) do if t.id==id then return i end end;return 1 end
function M.step_tab(id,step) return M.TABS[(M.tab_index(id)-1+step)%#M.TABS+1].id end
function M.step_slot(id,step)
 local index=1;for i,s in ipairs(garage.slots) do if s.id==id then index=i end end
 return garage.slots[(index-1+step)%#garage.slots+1]
end
local function preview(profile,r)
 local p=garage.look(profile);p.paint=p.kart_color;p.trail=p.cosmetic_trail
 if r.kind=="kart_color" then p.paint=r.color elseif r.kind=="cosmetic_trail" then p.trail=r.color
 elseif r.kind=="wheel_style" or r.kind=="boost_effect" then p[r.kind]=r.color
 elseif r.kind=="kart" or r.kind=="driver" then p[r.kind]=r.roster_id end
 local player=M.player(profile)
 p.title=player.title;p.badge=player.badge
 if r.kind=="title" then p.title=r.reward and r.name or false end
 if r.kind=="badge" then p.badge=r.reward and r.name or false end
 p.effect=r.kind=="cosmetic_trail" or r.kind=="boost_effect";p.effect_kind=r.kind
 return p
end
function M.build(profile,opts)
 opts=opts or {};local tab=M.TABS[M.tab_index(opts.tab)].id
 local newset=opts.new or {};if not opts.new then for _,r in ipairs(rewards.unseen(profile)) do newset[r.id]=true end end
 local selected=garage.slot(opts.slot)
 if not selected or selected.category~=tab then for _,s in ipairs(garage.slots) do if s.category==tab then selected=s;break end end end
 local rows={}
 if selected.roster then rows=roster_rows(profile,selected,newset) else
  rows[1]=default_row(profile,selected)
  for _,r in ipairs(rewards.data) do if r.type==selected.id then rows[#rows+1]=row(profile,r,newset) end end
 end
 if not selected.roster then table.sort(rows,function(a,b)
  if a.default then return true elseif b.default then return false end
  return (a.reward.sort_order or 0)<(b.reward.sort_order or 0)
 end) end
 local tabs,tiles,owned,total={},{},0,0
 for i,t in ipairs(M.TABS) do tabs[i]={id=t.id,label=t.label,new=0} end
 for _,s in ipairs(garage.slots) do
  local n,c,new=s.default and 1 or 0,s.default and 1 or 0,0
  if s.roster then for _,d in ipairs(garage.roster(s.id)) do n=n+1;if ((profile.unlocks or {})[s.id] or {})[d.id] then c=c+1 end end end
  for _,r in ipairs(rewards.data) do if r.type==s.id then
   if not s.roster then n=n+1;if rewards.owned(profile,r) then c=c+1 end end
   if newset[r.id] then new=new+1 end
  end end
  tiles[#tiles+1]={id=s.id,label=s.label,category=s.category,icon=s.icon,owned=c,total=n,new=new}
  for _,t in ipairs(tabs) do if t.id==s.category then t.new=t.new+new end end
  owned,total=owned+c,total+n
 end
 local milestone
 for _,r in ipairs(rewards.data) do local f=(r.condition or {}).fans
  if f and not rewards.owned(profile,r) and (not milestone or f<milestone.target) then
   milestone={reward=r,name=r.name,kind_label=garage.slot(r.type).kind_label,current=profile.fans,target=f,fraction=math.min(1,profile.fans/f)}
  end
 end
 for _,r in ipairs(rows) do r.preview=preview(profile,r) end
 return {tab=tab,slot=selected.id,tabs=tabs,tiles=tiles,rows=rows,fans=profile.fans,owned=owned,total=total,
 fresh=profile.fans==0,milestone=milestone,helper="Cosmetics express your style. Kart base handling stays the same.",player=M.player(profile),stats=garage.stats(profile)}
end
function M.header(m) return {fans=format.thousands(m.fans),rewards=m.owned.." / "..m.total} end
function M.player(profile,pv)
 if pv then return {title=pv.title or nil,badge=pv.badge or nil,fans=profile.fans} end
 local t,b=rewards.equipped(profile,"title"),rewards.equipped(profile,"badge")
 return {title=t and t.name,badge=b and b.name,fans=profile.fans}
end
function M.profile_line(profile)
 local p,parts=M.player(profile),{};if p.title then parts[#parts+1]=p.title end;if p.badge then parts[#parts+1]=p.badge end
 return table.concat(parts,"  /  ")
end
function M.equip(profile,r)
 if r.equipped then return "already" end
 if not r.owned then return "locked" end
 if r.reward and not garage.compatible(r.reward,garage.selected(profile).kart) then return "incompatible" end
 if r.kind=="kart" then return garage.choose_kart(profile,r.roster_id) and "equipped" or "locked" end
 if r.kind=="driver" then profile.equipped.driver=r.roster_id;return "equipped" end
 if r.default then profile.equipped[r.kind]=nil
 else
  rewards.sync(profile);if not rewards.stored(profile,r.reward) then return "locked" end
  profile.equipped[r.kind]=r.reward.unlock_id;rewards.mark_seen(profile,r.reward)
 end
 garage.save_loadout(profile);return "equipped"
end
return M
