-- Pit stop strategy of one AI driver (arcade, individual, never a fixed box lap). Extends the driver's
-- resolved personality (game/core/ai/quality.lua) instead of replacing it: the calibrated fields the field
-- is tuned on (risk, patience, composure, nerve) plus the race seed decide when a driver asks for the lane,
-- so twelve drivers spread their stops across the race instead of all stopping on one lap. It never sets a
-- speed, grip or bonus: it only decides, and the shared machine (game/core/pit/manager.lua) serves driver
-- and player alike. A driver knows only what a player can know: the road state (ai.weather), its own
-- rubber (kart.tyres), the running order and the lap count - never a hidden forecast.
-- Answers ride the driver's own output table (`ai.pit`): runtime hands it to the machine like the player's
-- button. The service notice (manager -> M.noticed) records the stop for stint planning and a second stop.
local tyres=require "game.core.pit.tyres"
local random=require "game.core.ai.random"
local strategy=require "game.core.pit.strategy"
local data=require "game.content.foundation.pitstop"
local S=data.strategy
local M={}
-- The rubber a driver is willing to keep driving on: a bold driver rides worn tyres toward the flag, a
-- careful one stops on still-good rubber (continuous condition 0..1, never a cliff).
local function threshold(p)
    return 0.20+0.34*(1-p.risk)*(0.6+0.4*p.composure)
end
-- One decision per decision_interval (never per frame): ask for the lane, or keep racing. A driver never
-- stops on the last laps (no time pays the lane back), never early in a short race (Warm-Up asks nothing),
-- and never twice inside a stint. A first stop comes when its planned stint is spent; a second when the
-- road breaks under it - undercut, late stop and no-stop fall out of these numbers on their own.
function M.think(ai,kart,track,p,laps,lap)
    if not S.enabled or not S.ai_strategy_enabled then return end
    if not track.pitlane or laps<S.last_lap_lockout+1 then return end      -- the closing laps belong to the track
    if laps<=3 then return end       -- Warm-Up asks nothing of its drivers: a short race is run on one set
    local t=kart.tyres
    if not t then return end
    local wet,snow=tyres.road(ai.weather)
    local want=math.min(1-tyres.lose(t),tyres.fit(t.compound,wet,snow))   -- what the rubber+road leaves it
    local need=threshold(p)
    local last=ai.pit_lap
    if last and lap-last<2 then return end                                -- one stint is at least two laps
    local stint=laps*(S.late_stop_bias+2*S.window_variance*(random.choice(ai.seed or 1,"stint:"..tostring(ai.key),0,0)-.5))
    -- First stop: the planned stint is spent (or the road broke under the compound: an honest weather call).
    if want>need and (lap<(last or stint)) then return end
    ai.pit=true
end
-- The production decision: the strategic model of core/pit/strategy.lua (wear, damage, believed weather, gaps, traffic after the stop,
-- temperament, rivalry) on its slow clock. Sets the same `ai.pit` request the baseline above sets and remembers the reason for the stop's
-- record. `think` stays as the baseline for the numeric configs and the contract tests.
function M.decide(session,id,kart,ai,p)
    if not session.pit_log or not session.race.drivers[id].progress or not session.race.track.checkpoints then
        return M.think(ai,kart,session.track,p,session.race.track.laps or 1,session.race.drivers[id].laps or 0)
    end
    local plan=strategy.think(session,id,kart,ai,p)
    if plan then ai.pit=true;ai.pit_reason=plan.reason;ai.pit_compound=plan.compound end
end
-- The machine reports its finished stops here (manager, at the release): the stint baseline moves and the
-- next stop is planned from fresh rubber. No speed, no bonus - a record of what happened.
function M.noticed(ai,lap)
    ai.pit_done=(ai.pit_done or 0)+1
    ai.pit_lap=lap
end
return M
