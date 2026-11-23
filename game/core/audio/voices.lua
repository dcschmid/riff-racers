-- Native controls are per component, so independently mixed voices never share one.
local M={active={},owners={},banks={},cooldowns={},serial=0,time=0,seed=731,
    limits={sfx=20,ambience=8,ui=2,music=3},peak=0,evictions=0,recent={},loop_started=0,loop_ended=0}
function M.random()
    M.seed=(M.seed*48271)%2147483647
    return M.seed/2147483647
end
function M.count(category)
    local n=0
    for _,h in pairs(M.active) do if not category or h.category==category then n=n+1 end end
    return n
end
function M.forget(h)
    if not h or M.active[h.serial]~=h then return end
    M.active[h.serial]=nil
    if h.loop then M.loop_ended=M.loop_ended+1 end                      -- lifecycle counters: every loop that starts must end exactly once
    if h.owner_key and M.owners[h.owner_key]==h then M.owners[h.owner_key]=nil end
end
function M.stop(h)
    if not h or M.active[h.serial]~=h then return end
    sound.stop(h.url,{play_id=h.play_id});M.forget(h)
end
function M.release_bank(bank)
    local list={};for _,h in pairs(M.active) do if h.bank==bank then list[#list+1]=h end end
    for _,h in ipairs(list) do M.stop(h) end
    M.banks[bank]=nil
    for key in pairs(M.cooldowns) do if key:sub(1,#bank+1)==bank..':' then M.cooldowns[key]=nil end end
end
function M.allocate(def,owner)
    local bank=M.banks[def.bank];if not bank then return end
    local key=owner and def.bank..':'..def.id..':'..tostring(owner)
    if key and M.owners[key] then return M.owners[key],true end
    local used={};local same=0
    for _,h in pairs(M.active) do used[h.url]=true;if h.id==def.id then same=same+1 end end
    if same>=def.max_voices then return end
    local category_full=M.count(def.category)>=M.limits[def.category]
      if category_full or M.count()>=33 then
        local victim
        for _,h in pairs(M.active) do
            if (not category_full or h.category==def.category) and h.priority<def.priority
                and (not victim or h.priority<victim.priority) then victim=h end
        end
        if not victim then return end
        M.stop(victim);used[victim.url]=nil;M.evictions=M.evictions+1
    end
    local start=math.floor(M.random()*#def.components)+1;local url
    for i=0,#def.components-1 do
          local component=def.components[(start+i-1)%#def.components+1]
          local candidate=bank.urls and bank.urls[component] or bank.prefix..component
        if not used[candidate] then url=candidate;break end
    end
    if not url then return end
    M.serial=M.serial+1
    local h={serial=M.serial,id=def.id,bank=def.bank,url=url,owner_key=key,category=def.category,
        priority=def.priority,loop=def.loop,gain=1,pitch=1,paused=bank.paused}
    M.active[h.serial]=h;if key then M.owners[key]=h end
    if h.loop then M.loop_started=M.loop_started+1 end
    M.peak=math.max(M.peak,M.count())
    return h,false
end
function M.update(dt)
    M.time=M.time+dt
    local expired={}
    for _,h in pairs(M.active) do
        if h.paused and h.expires then h.expires=h.expires+dt end
        if h.expires and h.expires<M.time then expired[#expired+1]=h end
    end
    for _,h in ipairs(expired) do M.stop(h) end
end
return M
