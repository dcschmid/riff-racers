-- HUD detail level (Settings > Accessibility > HUD DETAIL). Pure Lua, presentation only: it hides readouts of the view table
-- that present.build already computed and never touches the session, the race or a saved value.
-- FULL draws everything the race can show. COMPACT keeps what steers the race (position, lap, race time, speed, map, rivals,
-- Groove, callouts, guidance) and shows the secondary readouts only while they carry news:
--   * the weather line: a state change (pulse) or a road note (WET ROAD, SLUSH, ...), not the steady "CLEAR";
--   * the pit corner: the pit machine, an assistant message (PLAN / NOW), thin or damaged rubber, not the plain "DRY 84%" line;
--   * the BEST row of the lap times: only when this race just set a new best lap.
-- Recommendations stay visible, so COMPACT never turns a pit hint into a hidden rule.
local M={LEVELS={"FULL","COMPACT"}}
function M.compact(level) return level=="COMPACT" end
-- v: the view table of one frame. compact: true to thin it out. Returns v.
function M.apply(v,compact)
    v.compact=compact and true or false
    v.times.best_hidden=false
    if not compact then return v end
    local weather=v.weather
    if weather.show and (weather.pulse or 0)<=0 and (weather.road or "")=="" then weather.show=false end
    local pit=v.pit
    if pit.show and not (pit.machine or pit.advice or pit.warn or pit.hot) then pit.show=false end
    v.times.best_hidden=not v.times.best.new
    return v
end
return M
