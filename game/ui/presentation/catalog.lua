-- Presentation-only bindings. Never use the gameplay placeholder pool as a character's likeness.
local M={}
local ids={"mika_blaze","kira_pulse","tex_rivers","nia_solara","rhythm_kaur","zoe_volt","jax_monroe"}
-- Evaluated stand_idle bounds, including the existing gameplay scale. Camera framing only.
local heights={mika_blaze=1.806,kira_pulse=2.255,tex_rivers=2.159,nia_solara=1.696,rhythm_kaur=1.724,zoe_volt=1.769,jax_monroe=1.845}
for _,id in ipairs(ids) do M[id]={factory="#"..id,scale=({kira_pulse=1.3,tex_rivers=1.2})[id] or 1,
    height=heights[id],ground=id=="jax_monroe" and -.023 or 0} end
return M
