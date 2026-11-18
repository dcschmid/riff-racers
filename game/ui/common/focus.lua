-- Focus model for the menus (UI sprint 2, package 02). Pure Lua, no gui calls, no input: a screen describes what is on it as a list of
-- items and asks this module where focus goes. view.lua feeds it the buttons of a screen (view.items), the pilots feed it through view.move.
--
--   item = {id=<string>, disabled=bool, hidden=bool, explain=bool}
--     hidden             never takes focus
--     disabled           skipped by default (nothing to do there); explain=true keeps it focusable so the player can read why it is
--                        unavailable (the existing LOCKED / AVAILABLE AFTER THIS RACE rows), it still never returns a command
--   resolve(items,want)  the index to focus first: `want` (an id or an index) when that item can take focus, otherwise the first that can
--   step / row           neighbours: up/down with wrap, left/right inside a run without wrap; both skip what cannot take focus
--   new()                a context for what lives longer than one build: the modal stack (opener ids)
--   open / close         a modal (dialog) remembers the item that opened it; close returns that id, the caller resolves it against the
--                        rebuilt list, so a changed list still restores a sensible focus (the nearest item that can take it)
--   double_tap           two Confirms closer than DOUBLE_TAP are one intention: a screen that was just entered ignores the second, so a double tap
--                        cannot choose a row of a menu the player has not seen yet (the router records the last two Confirm times)
--   carried              that verdict plus "the screen is young" (CARRY_AGE since state.entered_at): what the starting screens drop
--   mashed               carried or "right after the last swallowed press": what a screen with a reveal (the race finish) drops, so a mash cannot start the next race unseen
local M={DOUBLE_TAP=.4,CARRY_AGE=.6}
function M.focusable(item)
    if type(item)~="table" or item.hidden then return false end
    return not item.disabled or item.explain==true
end
local function usable(items,i) return i and items[i]~=nil and M.focusable(items[i]) end
-- The focusable item closest to `index`: the following one first, then the preceding one. nil when nothing can take focus.
function M.nearest(items,index)
    index=index or 1
    for i=math.max(1,index),#items do if M.focusable(items[i]) then return i end end
    for i=math.min(#items,index),1,-1 do if M.focusable(items[i]) then return i end end
end
-- want: an id (string), an index (number) or nil.
function M.resolve(items,want)
    if type(want)=="string" then
        for i,item in ipairs(items) do if item.id==want then want=i;break end end
        if type(want)=="string" then want=nil end
    end
    if usable(items,want) then return want end
    return M.nearest(items,1)
end
-- One step up/down (delta -1/+1) from `from` with wrap. `from` may sit on an item that cannot take focus (the list changed under it).
function M.step(items,from,delta)
    local n=#items
    if n==0 then return nil end
    from=from or (delta>0 and 0 or n+1)
    for k=1,n do
        local i=(from-1+delta*k)%n+1
        if M.focusable(items[i]) then return i end
    end
end
-- Left/right inside [first,last] without wrap. nil when `from` is outside the run (the key does not belong to it); at an edge the focus stays.
function M.row(items,from,delta,first,last)
    if not from or from<first or from>last then return end
    local i=from+delta
    while i>=first and i<=last do
        if M.focusable(items[i]) then return i end
        i=i+delta
    end
    return from
end
function M.new() return {stack={}} end
function M.open(ctx,opener) ctx.stack[#ctx.stack+1]=opener end
function M.close(ctx) return table.remove(ctx.stack) end
function M.depth(ctx) return #ctx.stack end
-- A double tap that crossed a screen change: `double` (the router's verdict for this Confirm) and the screen was entered less than CARRY_AGE ago.
-- Screens that start something on Confirm (the main menu, Race Setup, Difficulty) drop such a Confirm; later in the screen's life a quick
-- second Confirm is a deliberate one and passes.
function M.carried(double,entered_at,now) return double==true and entered_at~=nil and now~=nil and now>=entered_at and now-entered_at<M.CARRY_AGE end
-- A Confirm that is the rest of a mashed one: it is the second half of a double tap (`double`, the router's verdict) and either the screen is young
-- (`young`, the double tap that brought the player here) or it follows within the double-tap window of `last`, the time of the previous Confirm this screen
-- swallowed or used to skip. The window moves with every swallowed press, so a steady mash is swallowed whole and a press after a pause is deliberate.
function M.mashed(double,young,last,now) return double==true and (young==true or M.double_tap(last,now)) end
-- Pointer over item `hit` (an index, nil over empty space): the index that takes the focus, or nil when nothing changes (no item, already focused,
-- or one that cannot take focus). Hover only moves the focus; choosing is the click.
function M.hover(items,current,hit)
    if hit and hit~=current and M.focusable(items[hit]) then return hit end
end
-- prev/now: times of the previous and the current Confirm (nil prev: none before).
function M.double_tap(prev,now) return prev~=nil and now~=nil and now>=prev and now-prev<M.DOUBLE_TAP end
return M
