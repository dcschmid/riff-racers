local M = {}
function M.clamp(x, lo, hi) return math.max(lo, math.min(hi, x)) end
function M.angle(x) return (x + math.pi) % (2 * math.pi) - math.pi end
function M.atan2(y, x) return math.atan2(y, x) end
function M.distance(x, z, a, b) return math.sqrt((x-a)^2 + (z-b)^2) end
return M
