-- Adapter over the existing installed content and championship definitions. No planned worlds are installed here.
local catalog=require "game.content.catalog"
local cups=require "game.content.foundation.championships"
local M={}
function M.get(world_id)
    local world=catalog.world(world_id)
    if not world then return end
    for id,c in pairs(cups) do
        if c.world_id==world_id and c.enabled==true then
            local valid=#c.races==5
            for _,track_id in ipairs(c.races) do
                local track=catalog.track(track_id)
                valid=valid and track and track.world_id==world_id and track.proxy~=nil
            end
            if valid then return {id=id,world_id=world_id,name=c.name,world_name=world.config.name,
                genre=c.genre,track_ids=c.races,trophy_id=c.trophy_id,trophy_name=c.trophy_name,presentation_art=c.presentation_art} end
        end
    end
end
function M.available()
    local out={}
    for _,w in ipairs(catalog.worlds) do local c=M.get(w.id);if c then out[#out+1]=c end end
    return out
end
return M
