-- Catalog boundary and per-kart cosmetic loadouts. No GUI, engine or handling mutations.
local data=require "game.content.foundation.garage"
local roster=require "game.content.racers"
local definitions=require "game.core.racers.definitions"
local rewards=require "game.core.progression.rewards"
local M={data=data,slots=data.slots,categories=data.categories}
function M.slot(id) for _,s in ipairs(data.slots) do if s.id==id then return s end end end
function M.compatible(item,kart)
    local rule=item.compatible_with or "all"
    if rule=="all" then return true end
    for _,id in ipairs(rule) do if id==kart then return true end end
    return false
end
function M.selected(profile)
    local fallback=roster.entries[1]
    local function choice(kind,defs,id)
        local chosen=(profile.equipped or {})[kind]
        return chosen and defs[chosen] and defs[chosen].available~=false and ((profile.unlocks or {})[kind] or {})[chosen] and chosen or id
    end
    return {kart=choice("kart",roster.karts,fallback.kart),driver=choice("driver",roster.drivers,fallback.driver)}
end
function M.roster(kind)
    local list={}
    if kind~="kart" then      -- drivers keep the official roster order
        for _,id in ipairs(definitions.order) do if definitions.available(id) then list[#list+1]=definitions.driver(id) end end
        return list
    end
    for id,d in pairs(roster.karts) do list[#list+1]=d end
    table.sort(list,function(a,b)
        local starter=roster.entries[1][kind]
        if a.id==starter then return true elseif b.id==starter then return false end
        return a.display_name<b.display_name
    end)
    return list
end
function M.save_loadout(profile)
    local id=M.selected(profile).kart
    profile.garage_loadouts=profile.garage_loadouts or {}
    local look={};for kind,value in pairs(profile.garage_loadouts[id] or {}) do look[kind]=value end
    for _,s in ipairs(data.slots) do if s.category~="driver" and not s.roster then look[s.id]=profile.equipped[s.id] end end
    profile.garage_loadouts[id]=look
end
function M.choose_kart(profile,id)
    if not roster.karts[id] or not ((profile.unlocks or {}).kart or {})[id] then return false end
    M.save_loadout(profile);profile.equipped.kart=id
    local look=profile.garage_loadouts[id] or {}
    for _,s in ipairs(data.slots) do if s.category~="driver" and not s.roster then profile.equipped[s.id]=look[s.id] end end
    return true
end
function M.stats(profile,kart_id)
    local d=roster.karts[kart_id or M.selected(profile).kart]
    local h=d.handling
    return {name=d.display_name,values={{"SPEED",h.speed},{"ACCELERATION",h.acceleration},{"HANDLING",h.steering},{"DRIFT",h.drift}}}
end
function M.look(profile)
    local look=M.selected(profile)
    for _,kind in ipairs({"kart_color","wheel_style","cosmetic_trail","boost_effect"}) do
        local r=rewards.equipped(profile,kind)
        if r and M.compatible(r,look.kart) then look[kind]=r.color end
    end
    return look
end
return M
