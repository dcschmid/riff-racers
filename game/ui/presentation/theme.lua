-- Genre-neutral stage contract; worlds can override these bindings without changing scene logic.
local M={}
local neutral={key_dir={-.3,.8,.5},key_color={1,.97,.92},shade_color={.34,.36,.58},
    fill_color={.26,.29,.44},haze_warm={.25,.2,.4},haze={start=25,finish=80,max=.3},
    accent={.1,.72,1},secondary={.9,.12,.44},trophy="#trophy",stage="#stage"}
local worlds={metal={accent={.13,.75,1},secondary={1,.22,.40},trophy="#trophy_metal"}}
function M.get(id)
    local t={};for k,v in pairs(neutral) do t[k]=v end
    for k,v in pairs(worlds[id] or {}) do t[k]=v end
    return t
end
return M
