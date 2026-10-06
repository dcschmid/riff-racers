-- Garage view-model: tabs, rows, detail copy, Fans milestone, kart/profile previews and the equip rule. Pure Lua (no gui), so
-- tests/garage_model.lua covers it. Ownership and progress come from core/progression (rewards + reward_progress), never from
-- a copy kept here; the view only draws what this returns.
local rewards=require "game.core.progression.rewards"
local progress=require "game.core.progression.reward_progress"
local catalog=require "game.content.catalog"
local copy=require "game.ui.garage.copy"
local format=require "game.ui.common.format"
local M={}
M.TABS={{id="kart",label="KART",kinds={"kart_color","cosmetic_trail"}},{id="profile",label="PROFILE",kinds={"title","badge"}},
    {id="collection",label="COLLECTION"}}
M.HELP={keyboard={{"ARROWS / WASD","MOVE"},{"PGUP / PGDN","TABS"},{"ENTER","EQUIP"},{"ESC","BACK"}},
    gamepad={{"D-PAD / STICK","MOVE"},{"LB / RB","TABS"},{"A","EQUIP"},{"B","BACK"}},
    both={{"ARROWS / D-PAD","MOVE"},{"PGUP / LB","TABS"},{"ENTER / A","EQUIP"},{"ESC / B","BACK"}}}
local function tab_of(id) for i,t in ipairs(M.TABS) do if t.id==id then return t,i end end return M.TABS[1],1 end
-- Rewards the Garage can present today (others have ownership support but no equip presentation yet).
local function supported(r) return copy.KIND[r.type]~=nil end
local function kinds_of(tab)
    local set={};for _,k in ipairs(tab.kinds or {}) do set[k]=true end;return set
end
local function first_progress(reqs)
    for _,req in ipairs(reqs) do if req.progress and req.progress.fraction then return req.progress end end
    for _,req in ipairs(reqs) do if req.progress then return req.progress end end
end
-- The previewed look: the equipped rewards, with the highlighted row's own choice swapped in.
local function preview(profile,row)
    local paint,trail=rewards.equipped(profile,"kart_color"),rewards.equipped(profile,"cosmetic_trail")
    local title,badge=rewards.equipped(profile,"title"),rewards.equipped(profile,"badge")
    local p={paint=paint and paint.color,trail=trail and trail.color,title=title and title.name,badge=badge and badge.name}
    if row.kind=="kart_color" then p.paint=row.color elseif row.kind=="cosmetic_trail" then p.trail=row.color
    elseif row.kind=="title" then p.title=row.reward and row.name or nil
    elseif row.kind=="badge" then p.badge=row.reward and row.name or nil end
    return p
end
local function reward_row(profile,r,newset)
    local owned,equipped=rewards.owned(profile,r),rewards.equipped(profile,r.type)==r
    local reqs={}
    for i,req in ipairs(progress.requirements(profile,r)) do reqs[i]=copy.describe(req) end
    if #reqs==0 then reqs[1]={text=r.description or "Keep racing to unlock this reward.",met=owned} end
    return {key=r.type..":"..r.unlock_id,id=r.id,kind=r.type,kind_label=copy.KIND[r.type].label,name=r.name,blurb=r.blurb or r.description,
        effect=copy.KIND[r.type].effect,reward=r,color=r.color,owned=owned,equipped=equipped,state=equipped and "equipped" or owned and "unlocked" or "locked",
        can_equip=owned and not equipped,new=newset[r.id]==true,requirements=reqs,progress=first_progress(reqs)}
end
local function default_row(profile,kind)
    local d,equipped=copy.DEFAULT[kind],rewards.equipped(profile,kind)==nil
    return {key="default:"..kind,kind=kind,kind_label=copy.KIND[kind].label,name=d.name,blurb=d.blurb,effect=d.effect,default=true,owned=true,
        equipped=equipped,state=equipped and "equipped" or "unlocked",can_equip=not equipped,new=false,requirements={{text="Always available",met=true}}}
end
local function collection_rows(profile)
    local rows={}
    for _,world in ipairs(catalog.worlds) do
        for _,id in ipairs(catalog.track_ids(world.id)) do
            local items,count=progress.challenges(profile,id,0)
            if #items>0 then
                local lines,feeds,fans={},{},nil
                for i,item in ipairs(items) do
                    lines[i]={text=item.name,detail=item.description,met=item.met,tier=item.tier>0 and copy.difficulty_name(item.tier) or nil}
                    fans=(i==1 or fans==(item.reward or {}).fans) and (item.reward or {}).fans or false
                end
                for _,r in ipairs(rewards.data) do
                    local c=r.condition or {}
                    if supported(r) and c.track==id and (c.challenge or c.all_challenges) then feeds[#feeds+1]=r.name.." ("..copy.KIND[r.type].label:lower()..")" end
                end
                local name=copy.track_name(id)
                rows[#rows+1]={key="track:"..id,kind="challenges",kind_label="CHALLENGES",name=name,owned=true,equipped=false,can_equip=false,
                    state=count==#items and "complete" or "progress",count=count,total=#items,new=false,
                    blurb=fans and string.format("Finish all %d %s challenges. Each pays %d Fans the first time.",#items,name,fans) or "Finish every "..name.." challenge for Fans.",
                    effect=#feeds>0 and table.concat(feeds,", ").."." or "Pays Fans only. No Garage reward is tied to this track yet.",
                    requirements={{text="Challenges",items=lines,met=count==#items,progress={text=count.." / "..#items.." challenges",fraction=count/#items}}},
                    progress={text=count.." / "..#items.." challenges",fraction=count/#items}}
            end
        end
    end
    return rows
end
-- The next unowned reward gated by Fans, or nil when none is left.
local function milestone(profile)
    local best
    for _,r in ipairs(rewards.data) do
        local f=supported(r) and (r.condition or {}).fans
        if f and not rewards.owned(profile,r) and (not best or f<best.condition.fans) then best=r end
    end
    if not best then return end
    local target=best.condition.fans
    return {reward=best,name=best.name,kind_label=copy.KIND[best.type].label,current=profile.fans,target=target,fraction=math.min(1,profile.fans/target)}
end
-- opts.tab: tab id (default "kart"); opts.new: set of reward ids shown as NEW (default: owned rewards not yet seen).
function M.build(profile,opts)
    opts=opts or {}
    local newset=opts.new
    if not newset then newset={};for _,r in ipairs(rewards.unseen(profile)) do newset[r.id]=true end end
    local tab=tab_of(opts.tab)
    local rows={}
    if tab.id=="collection" then rows=collection_rows(profile)
    else
        for _,kind in ipairs(tab.kinds) do
            rows[#rows+1]=default_row(profile,kind)
            for _,r in ipairs(rewards.data) do if r.type==kind then rows[#rows+1]=reward_row(profile,r,newset) end end
        end
    end
    local tabs,owned,total={},0,0
    for i,t in ipairs(M.TABS) do tabs[i]={id=t.id,label=t.label,new=0} end
    for _,r in ipairs(rewards.data) do
        if supported(r) then
            total=total+1;if rewards.owned(profile,r) then owned=owned+1 end
            for i,t in ipairs(M.TABS) do if kinds_of(t)[r.type] and newset[r.id] then tabs[i].new=tabs[i].new+1 end end
        end
    end
    for _,row in ipairs(rows) do row.preview=preview(profile,row) end
    return {tab=tab.id,tabs=tabs,rows=rows,fans=profile.fans,owned=owned,total=total,fresh=owned==0,milestone=milestone(profile),
        helper=copy.DISCLAIMER,fans_info=copy.FANS_INFO,player=M.player(profile)}
end
-- Header numbers as the screen shows them: Fans with thousands separators, rewards owned / total.
function M.header(m) return {fans=format.thousands(m.fans),rewards=m.owned.." / "..m.total} end
function M.tab_index(id) local _,i=tab_of(id);return i end
-- Neighbouring tab id with wrapping; step is -1 or 1.
function M.step_tab(id,step) local _,i=tab_of(id);return M.TABS[(i-1+step)%#M.TABS+1].id end
-- Title and badge as they appear on the Player Card; pv (a row preview) replaces them entirely, so a default row shows none.
function M.player(profile,pv)
    if pv then return {title=pv.title,badge=pv.badge,fans=profile.fans} end
    local title,badge=rewards.equipped(profile,"title"),rewards.equipped(profile,"badge")
    return {title=title and title.name,badge=badge and badge.name,fans=profile.fans}
end
-- "TITLE  /  BADGE" for the main menu, with no stray separator when only one is equipped.
function M.profile_line(profile)
    local p,parts=M.player(profile),{}
    if p.title then parts[#parts+1]=p.title end
    if p.badge then parts[#parts+1]=p.badge end
    return table.concat(parts,"  /  ")
end
-- Equips the row's choice (a default row clears the slot). Returns "equipped", "already", "locked" or "none".
function M.equip(profile,row)
    if row.kind=="challenges" then return "none" end
    if row.equipped then return "already" end
    if row.default then profile.equipped[row.kind]=nil;return "equipped" end
    rewards.sync(profile)
    if not rewards.stored(profile,row.reward) then return "locked" end
    profile.equipped[row.kind]=row.reward.unlock_id;rewards.mark_seen(profile,row.reward)
    return "equipped"
end
return M
