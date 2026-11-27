-- S4-31: the audio events of a presentation (the finish podium, the championship finale), bound to what is VISIBLE. Pure functions, no engine, no gui: the screens own their clock and their
-- skip, this module only says which of their moments come due.
--
-- A presentation has a clock `t` (seconds since its scene was ready: the same clock that moves the podium, the plates, the confetti) and a list of moments `{name=, at=}` (the seconds on that clock at which
-- something becomes visible: the winner steps up, the champion appears, the cup catches the light). Every moment fires ONCE:
--   * when the clock reaches it, and not more than LATE seconds after it: a moment that is already over when the clock gets there (a hitch, a screen that opens late, a clock that jumps) was not seen
--     happen, so it is consumed without a sound;
--   * never when the show is `skipped`: a skip jumps to the final picture (the clock goes to 99 or the screen is built final), every moment up to there is consumed silently, exactly as the staged
--     result pages consume their cues (ui/results/cues.lua `step`: "Skipping consumes due entries without replaying them");
--   * never again: a moment that has fired or has been consumed stays so, whatever the clock does afterwards (a screen that rebuilds keeps its own ledger or is told `skipped`).
local M={}
M.LATE=1.0
function M.new(list)
    local s={list={},done={}}
    for i,m in ipairs(list or {}) do s.list[i]={name=m.name,at=m.at} end
    return s
end
-- The moments that come due at clock `t`, in the order of the list; each is returned at most once and only if the show is not skipped and the moment is not stale.
function M.step(s,t,skipped)
    local due
    for _,m in ipairs(s.list) do
        if not s.done[m.name] and t>=m.at then
            s.done[m.name]=true
            if not skipped and t-m.at<=M.LATE then due=due or {};due[#due+1]=m.name end
        end
    end
    return due
end
-- true when every moment has fired or been consumed
function M.finished(s) for _,m in ipairs(s.list) do if not s.done[m.name] then return false end end return true end
return M
