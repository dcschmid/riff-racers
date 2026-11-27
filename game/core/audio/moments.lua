-- S4-31: the audio events of a presentation (the finish podium, the championship finale), bound to what is VISIBLE. Pure functions, no engine, no gui: the screens own their clock and their
-- skip, this module only says which of their moments come due.
--
-- A presentation has a clock `t` (seconds since its scene was ready: the same clock that moves the podium, the plates, the confetti) and a list of moments `{name=, at=, skip=}` (the seconds on that clock at
-- which something becomes visible: the winner steps up, the champion appears, the cup catches the light). Every moment fires ONCE, and what the show is decides whether it is heard:
--   * LIVE (mode nil): when the clock reaches it, and not more than LATE seconds after it: a moment that is already over when the clock gets there (a hitch, a screen that opens late, a clock that jumps) was
--     not seen happen, so it is consumed without a sound;
--   * SKIPPED (mode "skip": the player jumped to the final picture, the clock goes to 99): the final picture is what the player now sees, and the result is in it. The moments up to there are consumed, and
--     ONE of them is heard: the first of those that carry `skip=true` (the winner, the champion: the acknowledgement of the result itself, not its decoration). It is heard at once, whatever the clock says;
--   * REPEATED (mode "replay", or `true`: the show is shown again, a screen built again, the finale watched before): nothing is heard, ever: the result was announced the first time.
-- A moment that has fired or has been consumed stays so, whatever the clock does afterwards (a screen that rebuilds keeps its own ledger or is told `replay`).
local M={}
M.LATE=1.0
function M.new(list)
    local s={list={},done={}}
    for i,m in ipairs(list or {}) do s.list[i]={name=m.name,at=m.at,skip=m.skip and true or false} end
    return s
end
-- The moments that come due at clock `t`, in the order of the list; each is returned at most once.
function M.step(s,t,mode)
    if mode==true then mode="replay" end
    local due,announced
    for _,m in ipairs(s.list) do
        if not s.done[m.name] and t>=m.at then
            s.done[m.name]=true
            local heard
            if mode=="replay" then heard=false
            elseif mode=="skip" then heard=m.skip and not announced
            else heard=t-m.at<=M.LATE end
            if heard then due=due or {};due[#due+1]=m.name;announced=true end
        end
    end
    return due
end
-- true when every moment has fired or been consumed
function M.finished(s) for _,m in ipairs(s.list) do if not s.done[m.name] then return false end end return true end
return M
