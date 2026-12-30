-- Presentation-only bindings of the twelve drivers on the show stage (models: tools/asset_import/show_presentation.py).
local M={}
-- Height of the standing pose in metres (hair and hats included). Camera framing only.
local heights={mika_blaze=1.813,daniel_stormforge=1.662,tex_rivers=1.864,nia_solara=1.596,rhythm_kaur=1.67,zoe_volt=1.728,jax_monroe=1.817,luca_moretti=1.756,leo_cruz=1.732,sage_chen=1.724,valen_koa=1.852,imani_reed=1.712}
for id,height in pairs(heights) do M[id]={factory="#"..id,scale=1,height=height} end
return M
