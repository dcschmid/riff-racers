-- In-race HUD palette and copy. Pure data and colour maths (no gui/vmath), so a plain Lua host can test it.
-- State colours are fixed across worlds so a state always reads the same; the world accent only decorates
-- (underlines, flank bars, the equalizer stub, kickers). Colours are {r,g,b,a} tables; game.ui.hud.ui converts.
local view=require "game.ui.common.view"
local M={}
M.white=view.white
M.muted=view.muted
M.cyan=view.accent
M.ink=view.ink
M.gold={1,.82,.46,1}
M.trophy={gold=M.gold,silver={.8,.86,.95,1},bronze={.84,.52,.29,1}}   -- same hues as ui/common/icons.colors
M.warm={1,.55,.16,1}      -- Groove building
M.ready={.35,.85,1,1}     -- Amplify ready
M.amplify={1,.3,.85,1}    -- Amplify active
M.warn={1,.38,.3,1}       -- lost place, wrong way, final lap
M.good={.5,.95,.65,1}     -- improved time
M.dim={.34,.36,.5,.55}    -- empty meter segment
M.pip_off={.22,.24,.3,.8}
M.tiers={{1,.72,.2,1},{.3,.85,1,1},{1,.25,.85,1}}
M.scrim={.024,.032,.07}   -- navy backing behind the corner clusters
M.scrim_alpha=.18
M.fallback_accent={1,.5,.15,1}
local function mix(a,b,t) return {a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t,a[3]+(b[3]-a[3])*t,a[4] or 1} end
M.mix=mix
-- World accent: keep the hue, bring the brightest channel to 1 and lift very dark accents to a readable luma.
function M.accent(env)
    local a=env and env.accent
    if type(a)~="table" or not a[1] then return M.fallback_accent end
    local top=math.max(a[1],a[2],a[3],.001)
    local c={a[1]/top,a[2]/top,a[3]/top,1}
    local luma=.2126*c[1]+.7152*c[2]+.0722*c[3]
    if luma<.30 then c=mix(c,{1,1,1,1},(.30-luma)/(1-luma)) end
    return c
end
-- Small text needs more luminance than a bar does.
function M.accent_text(a) return mix(a,{1,1,1,1},.35) end
function M.alpha(c,a) return {c[1],c[2],c[3],a} end
M.copy={
    final_lap="FINAL LAP",final="FINAL",wrong_way="WRONG WAY",turn_around="TURN AROUND",recovered="BACK ON TRACK",
    stuck="STUCK",auto_recovery="AUTO RECOVERY",gained="POSITION GAINED",lost="POSITION LOST",
    new_best_lap="NEW BEST LAP",new_best_time="NEW BEST TIME",finish="FINISH",place="PLACE",
    off_track="OFF TRACK",ready="READY",follow="FOLLOW THE ROUTE",hold="HOLD THE LINE",
    build_riff="BUILD THE RIFF",paused="PAUSED",resume="ENTER TO RESUME",start="PRESS ENTER / START TO RACE",
    time="TIME",lap="LAP",best="BEST",checkpoint="CHECKPOINT",kmh="KM/H",go="GO!",finished="FIN",
    -- Finish card: one trophy line per podium tier, a chip when the stored best changes, a crowd line for every result.
    new_best="NEW BEST",trophy_upgraded="TROPHY UPGRADED",
    trophy={gold="GOLD TROPHY",silver="SILVER TROPHY",bronze="BRONZE TROPHY"},
    crowd={gold="THE CROWD GOES WILD",silver="THE CROWD IS ROARING",bronze="THE CROWD IS WITH YOU",none="KEEP THE RIFF GOING"},
}
return M
