-- Presentation-only bindings. Never use the gameplay placeholder pool as a character's likeness.
local M={}
local ids={"mika_blaze","kira_pulse","tex_rivers","nia_solara","rhythm_kaur","zoe_volt","jax_monroe","luca_moretti","leo_cruz","sage_chen","valen_koa","imani_reed"}
-- Evaluated stand_idle bounds, including the existing gameplay scale. Camera framing only.
local heights={mika_blaze=1.806,kira_pulse=2.255,tex_rivers=2.159,nia_solara=1.682,rhythm_kaur=1.724,zoe_volt=1.769,jax_monroe=1.774,luca_moretti=1.822,leo_cruz=1.707,sage_chen=1.733,valen_koa=1.784,imani_reed=1.893}
for _,id in ipairs(ids) do M[id]={factory="#"..id,scale=({kira_pulse=1.3,tex_rivers=1.2})[id] or 1,
    height=heights[id],ground=0} end
return M
