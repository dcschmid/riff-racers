-- The paginated credits book (built once, cached) and the page arithmetic the screen needs. No gui calls.
local paginate=require "game.ui.credits.paginate"
local M={}
local book
-- measure(text,size) -> width; the screen passes the real font measure, tests pass a fake one.
function M.get(measure,chapters)
    if not book then book=paginate.build(chapters or require "game.content.credits",measure) end
    return book
end
function M.reset() book=nil end
-- Clamped page turn (no wrap, so the final licenses are never skipped past). Returns the new page and whether it moved.
function M.step(total,page,delta)
    local to=math.max(1,math.min(total,page+delta))
    return to,to~=page
end
function M.chapter_of(b,page)
    return b.chapters[b.pages[page].chapter]
end
return M
