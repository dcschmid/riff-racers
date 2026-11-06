-- Opt-in debug fixture. Never registers content, changes preferences or runs in release builds.
local build=require "game.core.build_info"
local core=require "game.ui.common.tokens"
local M={}
local cached,mode
local function rgba(c)
    return string.format("%02x%02x%02x%02x",math.floor(c[1]*255+.5),math.floor(c[2]*255+.5),
        math.floor(c[3]*255+.5),math.floor((c[4] or 1)*255+.5))
end
local function palette(p)
    if not p then return nil end
    return {box={rgba(p.box[1]),rgba(p.box[2])},label={rgba(p.label[1]),rgba(p.label[2])},bar=rgba(p.bar)}
end
function M.mode() return build.dev_config("racing.ui_theme_probe","") end
function M.definitions()
    local current=M.mode()
    if current=="" or current=="metal" then return nil end
    if current==mode then return cached end
    mode=current
    cached={themes={default={}},worlds={metal="default"}}
    if current=="alternate" then
        cached.themes.qa={accent={.15,1,.5},secondary={.75,.42,1},background={.025,.10,.06},
            motif="waveform",ambience=.5,track_accents=false,ui_cues={confirm={pitch=1.08,gain=.7}}}
        cached.worlds.metal="qa"
    elseif current=="invalid" then
        cached.themes.invalid={accent={0/0,0,0},focus={1,0,0}};cached.worlds.metal="invalid"
    end
    return cached
end
function M.report(self,screen)
    if M.mode()=="" or not self.ui_theme then return end
    local buttons={}
    for _,b in ipairs(self.buttons or {}) do
        buttons[#buttons+1]={command=b.command,x=b.bx,y=b.by,w=b.bw,h=b.bh,disabled=b.disabled==true,palette=palette(b.palette)}
    end
    print("UI_THEME "..json.encode({screen=screen,id=self.ui_theme.id,accent=self.ui_theme.accent,
        background=self.ui_theme.background,motif=self.ui_theme.motif,buttons=buttons,focus=self.focus or 0,race=self.race,
        primary=core.action.primary,warning=core.action.danger,focus_color=core.action.focus}))
end
return M
