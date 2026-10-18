-- AI random streams: SplitMix64 (the project's pure-Lua port in core/weather/rng.lua, bit-exact to the reference), one stream per driver.
-- A stream is derived from the race seed and the driver's IDENTITY (its id string), never from the grid slot or the order the field was
-- built in: a driver makes the same decisions on the same seed wherever it starts, and one driver using a draw never moves another's.
-- Draws happen at decisions (a few per second per driver), never per physics frame.
local rng=require "game.core.weather.rng"
local M={}
-- key: a driver id (string) or, for the legacy numeric callers, an entrant number; 0 is the grid shuffle.
function M.seed(seed,key)
    return rng.new(math.floor(tonumber(seed) or 1),rng.hash("ai",key or 1))
end
function M.next(ai)
    return rng.next(ai.random)
end
-- A decision that must not depend on how many draws came before it (a route taken on a given lap): a pure function of its coordinates.
function M.choice(seed,key,lap,index)
    return rng.next(rng.new(math.floor(tonumber(seed) or 1),rng.hash("choice",key or 1,lap or 0,index or 0)))
end
return M
