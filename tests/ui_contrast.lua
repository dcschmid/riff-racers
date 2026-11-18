-- WCAG 2.x contrast of the shared UI palettes (UI/UX sprint 2, G2): normal text 4.5:1, large text / UI outlines 3:1.
-- Pure colour maths over the data-only token modules, so a regression in a palette fails here and not in a screenshot.
local core=require "game.ui.common.tokens"
local setup=require "game.ui.common.setup.tokens"
local hud=require "game.ui.hud.tokens"
local n=0
local function check(c,msg) n=n+1;assert(c,msg) end
local function lin(c) return c<=0.03928 and c/12.92 or ((c+0.055)/1.055)^2.4 end
local function lum(c) return .2126*lin(c[1])+.7152*lin(c[2])+.0722*lin(c[3]) end
local function ratio(a,b)
    local la,lb=lum(a),lum(b)
    if la<lb then la,lb=lb,la end
    return (la+.05)/(lb+.05)
end
-- Known values (sanity of the maths itself): white on black is 21:1, equal colours are 1:1.
check(math.abs(ratio({1,1,1},{0,0,0})-21)<1e-6,"white on black is 21:1")
check(math.abs(ratio({.3,.3,.3},{.3,.3,.3})-1)<1e-9,"equal colours are 1:1")

local NORMAL,LARGE=4.5,3.0
local function atleast(fg,bg,min,what)
    local r=ratio(fg,bg)
    check(r>=min,string.format("%s contrast %.2f:1 is below %.1f:1",what,r,min))
end

-- Core roles: every text role on every surface it is drawn on.
local surfaces={base=core.surface.base,panel=core.surface.panel,raised=core.surface.raised}
for sname,surface in pairs(surfaces) do
    for tname,text in pairs(core.text) do atleast(text,surface,NORMAL,"core text."..tname.." on "..sname) end
    for aname,action in pairs(core.action) do atleast(action,surface,NORMAL,"core action."..aname.." on "..sname) end
end
-- A disabled button's label: the idle and the focused look both reach 4.5:1 over their own fill (the fill is nearly opaque; package 17, C-04).
atleast(core.state.disabled.label[1],core.state.disabled.box[1],NORMAL,"disabled button label (idle)")
atleast(core.state.disabled.label[2],core.state.disabled.box[2],NORMAL,"disabled button label (focused)")
-- Disabled text keeps a lower rank than secondary text but must stay readable (locked tracks carry explanations).
atleast(core.text.disabled,core.surface.raised,NORMAL,"disabled text on raised")
check(lum(core.text.disabled)<lum(core.text.secondary) and lum(core.text.secondary)<lum(core.text.primary),
    "text ranks stay primary > secondary > disabled")

-- Setup / pre-race palette (Core skin uses the neutral variant on panel surfaces).
for _,bg in ipairs({"navy","ink"}) do
    for _,name in ipairs({"white","pale","muted","locked","gold"}) do
        atleast(setup[name],setup[bg],NORMAL,"setup "..name.." on "..bg)
    end
end
for _,name in ipairs({"white","pale","muted","locked","gold"}) do
    atleast(setup.neutral[name],setup.neutral.navy,NORMAL,"setup.neutral "..name.." on panel")
    atleast(setup.neutral[name],setup.neutral.ink,NORMAL,"setup.neutral "..name.." on base")
end
-- Compatibility view palette on the shell ink.
for name,colour in pairs(core.view) do
    if name~="ink" then atleast(colour,core.view.ink,NORMAL,"view "..name.." on ink") end
end
-- Race HUD: state colours over the scrim colour that backs every corner cluster. The scrim is a soft pool (it has no plate), so this is
-- the best case; the colours themselves must still carry >= 4.5:1 against the darkest surface they are built on.
for _,name in ipairs({"white","muted","soft","cyan","gold","warn","good","warm","ready","amplify"}) do
    atleast(hud[name],hud.scrim,NORMAL,"hud "..name.." on scrim")
end
for i,tier in ipairs(hud.tiers) do atleast(tier,hud.scrim,LARGE,"hud groove tier "..i.." on scrim") end
print("UI CONTRAST PASS: "..n.." WCAG contrast assertions")
