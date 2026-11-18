-- Shared UI kit (UI sprint 2, package 01), pure Lua: token consistency, value pins for everything that moved onto tokens, button/status
-- contrast, the banner's clock-derived motion (also under REDUCED MOTION) and world capability (decoration varies, Core roles cannot).
-- Native behaviour (focus, disabled, dialog, rebuild without node growth) is checked by ./tools/defold ui-kit-shots.
local core=require "game.ui.common.tokens"
local theme=require "game.ui.common.theme"
local color=require "game.ui.common.theme_color"
local banner=require "game.ui.common.banner"
local buttons=require "game.ui.common.buttons"
local motion=require "game.ui.common.motion"
local status=require "game.ui.common.status"
local catalog=require "game.content.catalog"
local hud=require "game.ui.hud.tokens"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function same(a,b)
    if type(a)~="table" or type(b)~="table" then return a==b end
    for k,v in pairs(a) do if not same(v,b[k]) then return false end end
    for k in pairs(b) do if a[k]==nil then return false end end
    return true
end
local function valid(c)
    if type(c)~="table" or #c<3 or #c>4 then return false end
    for i=1,#c do if type(c[i])~="number" or c[i]~=c[i] or c[i]<0 or c[i]>1 then return false end end
    return true
end
-- Composite of a translucent fill over a backdrop, as the player sees it.
local function over(fill,back)
    local a=fill[4] or 1
    return {fill[1]*a+back[1]*(1-a),fill[2]*a+back[2]*(1-a),fill[3]*a+back[3]*(1-a),1}
end

-- 1. Every colour token is a well-formed colour.
for name,s in pairs(core.state) do
    for _,key in ipairs({"box","label"}) do for i,c in ipairs(s[key]) do check(valid(c),"state."..name.."."..key..i.." is a colour") end end
end
check(valid(core.state.disabled.bar),"state.disabled.bar is a colour")
for name,f in pairs(core.fill) do check(valid(f),"fill."..name.." is a colour") end
for name,s in pairs(core.status) do check(valid(s.color),"status."..name.." is a colour") end

-- 2. What moved onto tokens kept its old value (the pins are the literals the code carried before package 01).
check(same(core.state.idle.box,{{.07,.09,.15,.86},{.2,.29,.43,1}}),"idle button fill unchanged")
check(same(core.state.idle.label,{core.view.muted,core.view.white}),"idle button label unchanged")
check(same(core.state.disabled.box,{{.06,.07,.11,.8},{.11,.13,.19,.95}}),"disabled button fill unchanged")
check(same(core.state.disabled.label,{{.46,.5,.6,1},{.5,.54,.64,1}}),"disabled button label (raised from {.4,.44,.54} for 4.5:1, UI sprint 2 package 17, C-04)")
check(same(core.state.disabled.bar,{.4,.44,.54,1}),"disabled button bar unchanged")
check(same(core.fill.glass,{.05,.065,.11,.9}),"controls table glass unchanged")
check(same(core.fill.card,{.07,.09,.15,.92}),"card fill unchanged")
check(same(core.fill.dialog,{.05,.065,.11,.93}),"dialog fill unchanged")
check(same(core.fill.strip,{.06,.1,.14,.92}),"tip strip fill unchanged")
check(core.line.edge==4,"accent edge width unchanged")
check(same(hud.good,{.5,.95,.65,1}),"HUD green unchanged")
check(hud.good==core.status.success.color,"the HUD green is the shared success colour")
check(buttons.secondary.box[1]==core.surface.panel and buttons.primary.box[1]==core.action.primary,"button roles are built from Core roles")

-- 3. Button roles: label on box, idle and focused, over the darkest and the brightest backdrop a box can sit on.
local backdrops={core.surface.base,{1,1,1,1}}
for role,palette in pairs({primary=buttons.primary,secondary=buttons.secondary,danger=buttons.danger,selection=buttons.selection}) do
    for step=1,2 do
        for _,back in ipairs(backdrops) do
            local fill=over(palette.box[step],back)
            local ratio=color.contrast(palette.label[step],fill)
            check(ratio>=4.5,string.format("%s button label %s over %s is %.2f:1",role,step==1 and "idle" or "focused",back[1]==1 and "white" or "base",ratio))
        end
    end
end
-- The disabled look is deliberately dimmer than every enabled one. WCAG 1.4.3 exempts an inactive component, but a disabled button stays focusable and its label
-- names the thing the player cannot do yet, so it keeps the full 4.5:1 (package 17, C-04; it was 3.79:1 idle). Values: docs/engineering/ui-ux-sprint-2/02-design-system.md.
local off_idle=color.contrast(core.state.disabled.label[1],over(core.state.disabled.box[1],core.surface.base))
local off_focus=color.contrast(core.state.disabled.label[2],over(core.state.disabled.box[2],core.surface.base))
local idle=color.contrast(core.state.idle.label[1],over(core.state.idle.box[1],core.surface.base))
check(off_idle>=4.5 and off_focus>=4.5,string.format("disabled label keeps 4.5:1 (%.2f idle, %.2f focused)",off_idle,off_focus))
check(off_idle<idle,"disabled is dimmer than idle")

-- 4. Status roles: distinct words and colours (never colour alone), readable on every surface a banner sits on.
local kinds={"info","success","warning","danger"}
local words,seen={},{}
for _,kind in ipairs(kinds) do
    local s=core.status[kind]
    check(s~=nil and type(s.word)=="string" and s.word~="" and s.word==s.word:upper(),kind.." has an upper-case kicker word")
    check(not words[s.word],"kicker words are unique");words[s.word]=true
    for other,c in pairs(seen) do
        local d=math.abs(c[1]-s.color[1])+math.abs(c[2]-s.color[2])+math.abs(c[3]-s.color[3])
        check(d>=.45,kind.." and "..other.." differ clearly in colour")
    end
    seen[kind]=s.color
    for _,back in ipairs({core.surface.base,{0,0,0,1},{1,1,1,1},{1,0,0,1}}) do
        local glass=over(core.fill.glass,back)
        check(color.contrast(s.color,glass)>=4.5,string.format("%s text on glass over %.0f/%.0f/%.0f",kind,back[1]*255,back[2]*255,back[3]*255))
    end
end
check(core.status.warning.color~=core.action.focus,"warning is not the focus colour")
check(color.contrast(core.text.primary,over(core.fill.glass,{1,1,1,1}))>=4.5 and color.contrast(core.text.secondary,over(core.fill.glass,{1,1,1,1}))>=4.5,
    "banner text is readable on glass even over a white backdrop")
-- status.lua's own vocabulary maps onto kit kinds.
check(banner.kind("normal")==core.status.info and banner.kind("warning")==core.status.warning,"profile status kinds map to kit kinds")
check(banner.kind("success")==core.status.success and banner.kind("danger")==core.status.danger,"kit kinds map to themselves")
check(banner.kind("nonsense")==core.status.info and banner.kind(nil)==core.status.info,"an unknown kind falls back to info")
for _,store in ipairs({{read_only=true},{pending=true},{}}) do
    for _,recent in ipairs({true,false}) do
        local title,line,kind=status.save(store,recent)
        check(type(title)=="string" and type(line)=="string" and banner.kind(kind)~=nil,"every save status can be shown as a banner")
    end
end
check(banner.height("x")==banner.H2 and banner.height(nil)==banner.H1 and banner.H1>=core.type.caption+8,"banner heights hold 18-unit text")

-- 5. Banner motion is a pure function of the clock, bounded, monotonic, and collapses to the shared 80 ms fade under REDUCED MOTION.
motion.set_reduced(false)
check(banner.phase(-1)==0 and banner.phase(0)==0,"a banner starts invisible")
check(banner.phase(banner.FADE_IN)==1 and banner.phase(60)==1,"and stays visible without a ttl")
local last=0
for i=0,32 do
    local k=banner.phase(banner.FADE_IN*i/32)
    check(k>=last and k>=0 and k<=1,"fade-in is monotonic and bounded");last=k
end
check(banner.FADE_IN>=.15 and banner.FADE_OUT<=.3,"durations stay inside the 150-300 ms shell window")
check(banner.phase(4,4)==1 and banner.phase(4+banner.FADE_OUT,4)==0 and banner.phase(60,4)==0,"a toast fades out at its ttl and stays gone")
local mid=banner.phase(4+banner.FADE_OUT/2,4);check(mid>0 and mid<1,"and is half-way in between")
check(banner.phase(.001,4)<1,"a toast that is shown shorter than it fades in never exceeds its fade")
motion.set_reduced(true)
check(banner.phase(motion.REDUCED_FADE)==1,"reduced motion: fully visible after 80 ms")
check(banner.phase(4+motion.REDUCED_FADE,4)==0,"reduced motion: gone 80 ms after the ttl")
check(motion.travel(-banner.SLIDE)==0,"reduced motion: no slide")
motion.set_reduced(false)

-- 6. World capability: decoration comes from data, Core roles cannot be themed, tokens name no world.
local fixture={themes={default={},red={accent={1,0,0},secondary={1,.4,0},background={.1,0,0}},
    blue={accent={0,0,1},secondary={0,.5,1},background={0,0,.12}},dark={accent={.01,.01,.02},background={0,0,0}},
    mint={accent={.15,1,.5},secondary={.6,.3,1},background={.02,.11,.06}}},
    worlds={metal="red",test_a="blue",test_b="dark",test_c="mint"}}
local resolved={theme.resolve(),theme.resolve(catalog.world("metal")),
    theme.resolve("metal",nil,fixture),theme.resolve("test_a",nil,fixture),theme.resolve("test_b",nil,fixture),theme.resolve("test_c",nil,fixture)}
for i,t in ipairs(resolved) do
    for _,back in ipairs({core.surface.base,{0,0,0,1},{1,1,1,1}}) do
        local glass=over(core.fill.glass,back)
        check(color.contrast(t.accent_text,glass)>=4.5,"world "..i..": accent text on glass")
        check(color.contrast(t.accent,glass)>=3,"world "..i..": accent edge on glass")
    end
    check(t.status==nil and t.state==nil and t.fill==nil and t.line==nil and t.type==nil,"a resolved world carries no Core role")
end
check(resolved[1].id=="default" and resolved[2].id=="metal" and resolved[3].id=="red","the sample worlds resolve to different profiles")
for _,key in ipairs({"status","state","fill","line","type","space","text","surface","action"}) do
    check(not theme.validate({themes={default={},bad={[key]=core[key] or {1,0,0}}},worlds={}}),"a theme cannot set "..key)
end
local function strings(tbl,out)
    for _,v in pairs(tbl) do
        if type(v)=="string" then out[#out+1]=v:lower() elseif type(v)=="table" then strings(v,out) end
    end
    return out
end
local text=table.concat(strings(core,{})," ")
for _,world in ipairs(catalog.worlds) do
    check(not text:find(world.id:lower(),1,true),"tokens do not name the world "..world.id)
end
print("UI KIT "..count.." checks passed")
