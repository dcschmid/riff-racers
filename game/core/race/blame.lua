-- Conservative fault attribution for one kart-against-kart contact (docs/rivalry.md). Pure: no session, no randomness, no racer is special.
-- A collision callback only says that two karts touched; it never says who caused it. The only evidence used here is track-local motion in the
-- half second BEFORE the first touch: where the karts were relative to each other and how fast each one was moving sideways toward the other.
-- When the evidence is thin the answer is "nobody": an ambiguous contact is ordinary racing and does not create a grudge of its own.
--   s.fwd   metres kart b is ahead of kart a along the track (negative: b is behind)
--   s.lat   b's lateral position minus a's
--   s.a/.b  {move=metres per second moved sideways toward the other kart (negative: away), overlap=true if it was alongside before the touch,
--            recent=true if that kart was in a contact with a third kart in the last C.cascade_window seconds (a pile-up)}
--   s.window seconds of motion behind `move`
-- Returns offender ("a" | "b" | nil), confidence (0..1) and a reason.
local C=require "game.content.foundation.rivalry"
local M={}
local function toward(side) return math.max(0,side.move or 0) end
function M.evaluate(s)
    local fwd=s.fwd or 0
    local a,b=toward(s.a),toward(s.b)
    local window=s.window or C.window
    local behind=fwd>0 and "a" or "b"                  -- the kart whose nose is nearer the other one
    local front=behind=="a" and "b" or "a"
    local rear_side,front_side=s[behind],s[front]
    local alongside=math.abs(fwd)<C.side_forward or (rear_side.overlap and math.abs(fwd)<C.overlap_forward)
    -- A pile-up: one of the two karts had just been in a contact with somebody else, so it stopped, swerved or was shunted for a reason the other could not
    -- foresee. Only the first contact of a chain is anyone's fault.
    if s.a.recent or s.b.recent then return nil,0,"pile-up" end
    if not alongside then
        -- Nose into tail (in line) or into the rear quarter (offset): the kart behind has to avoid the one in front of it, unless the one in front
        -- moved across its path in the last half second.
        local cut=toward(front_side)*window
        if cut>=C.cut_in then
            if toward(rear_side)*window<C.min_move and cut>=C.cut_in_clear then return front,C.cut_in_confidence,"cut in front" end
            return nil,0,"converging"
        end
        local inline=math.abs(s.lat or 0)<C.inline_lateral
        return behind,inline and C.rear_confidence or C.quarter_confidence,inline and "rear end" or "rear quarter"
    end
    -- Side by side: whoever closed the gap sideways is the one who made it. Two karts that held their lines made nothing; a similar move by
    -- both is a shared incident.
    local total=a+b
    if total*window<C.min_move then return nil,0,"held lines" end
    local confidence=math.abs(a-b)/total
    local mover=a>b and "a" or "b"
    if confidence<C.min_confidence or math.max(a,b)<C.min_rate then return nil,0,"mutual" end
    return mover,confidence,"moved across"
end
return M
