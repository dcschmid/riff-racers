-- In-race HUD palette and copy. Pure data and colour maths (no gui/vmath), so a plain Lua host can test it.
-- State colours are fixed across worlds so a state always reads the same; the world accent only decorates
-- (underlines, flank bars, the equalizer stub, kickers). Colours are {r,g,b,a} tables; game.ui.hud.ui converts.
local core=require "game.ui.common.tokens"
local M={}
M.white=core.text.primary
M.muted=core.text.secondary
M.cyan=core.action.primary
M.ink=core.surface.base
M.gold=core.action.focus
M.trophy={gold=M.gold,silver={.8,.86,.95,1},bronze={.84,.52,.29,1}}   -- same hues as ui/common/icons.colors
M.warm={1,.55,.16,1}      -- Groove building
M.ready={.35,.85,1,1}     -- Amplify ready
M.amplify={1,.3,.85,1}    -- Amplify active
M.warn=core.action.danger       -- lost place, wrong way, final lap
M.good=core.status.success.color     -- improved time (the shared status green)
M.dim={.34,.36,.5,.55}    -- empty meter segment
M.pip_off={.22,.24,.3,.8}
M.tiers={{1,.72,.2,1},{.3,.85,1,1},{1,.25,.85,1}}
M.scrim=core.surface.base   -- navy backing behind the corner clusters
M.scrim_alpha=.80
M.scrim_layers={M.scrim_alpha}
M.pool_alpha=.34          -- the soft pool of shadow behind a corner cluster (it has no edge, so it can be stronger than a plate would be)
M.fallback_accent=core.action.primary
local function mix(a,b,t) return {a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t,a[3]+(b[3]-a[3])*t,a[4] or 1} end
M.mix=mix
-- Halfway between the muted and the primary text role: for names and units that sit over the live 3D scene (the rival names, the speed unit). The muted role measured
-- 4.4:1 against the median background around them in the layout audit (docs/engineering/ui-ux-sprint-2/02-design-system.md C8); this one is above 5.
M.soft=mix(M.muted,M.white,.5)
-- Compatibility helpers use the same contrast-safe derivation as the shell theme.
local theme=require "game.ui.common.theme"
function M.accent(env) return theme.accent(env and env.accent,M.fallback_accent) end
function M.accent_text(a) return theme.text(a) end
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
    -- Rivalry (docs/rivalry.md): shown only when an AI racer's memory of YOU escalates to rival or beyond (level 3-5), or cools down.
    tyre_damage="TYRES",      -- the tag of the tyre damage callout (the cause is its title, the level its sub line)
    rivalry="RIVALRY",rivalry_sub={[3]="IS NOW A RIVAL",[4]="HOLDS A GRUDGE",[5]="WANTS PAYBACK"},calms=" CALMS DOWN",
}
return M
