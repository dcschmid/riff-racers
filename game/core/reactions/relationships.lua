-- Visual relationship table (docs/character-reactions.md). The six pairs are CREATIVE DRAFTS from 00_STORY_VERBINDUNGEN.md, not story canon; they only
-- shape which gesture a driver tends to show toward a particular rival. They never touch AI, grudges, scoring or physics. Any other pair of the 66 uses
-- the two drivers' own profiles.
local data=require "game.content.foundation.reactions"
local M={list=data.relationships}
local by_pair={}
for _,rel in ipairs(M.list) do
    by_pair[rel.a.."|"..rel.b]=rel
    by_pair[rel.b.."|"..rel.a]=rel
end
-- The relationship between two driver ids (either order), or nil.
function M.get(a,b) return a and b and by_pair[a.."|"..b] or nil end
-- All 66 unordered pairs of the roster, as {a,b,relationship-or-nil}; used by the tests and the debug report.
function M.matrix()
    local ids={}
    for id in pairs(data.profiles) do ids[#ids+1]=id end
    table.sort(ids)
    local out={}
    for i=1,#ids-1 do for j=i+1,#ids do out[#out+1]={ids[i],ids[j],M.get(ids[i],ids[j])} end end
    return out
end
return M
