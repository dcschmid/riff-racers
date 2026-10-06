-- Legacy world lookup retained for probes and existing callers.
local content=require "game.content.catalog"
local catalog={}
for _,world in ipairs(content.worlds) do
    catalog[world.id]={world=world.config,track=content.for_world(world.id)[1].runtime}
end
return catalog
