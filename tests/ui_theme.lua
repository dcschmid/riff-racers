-- Theme safety, content extensibility and presentation/gameplay separation in a plain Lua host.
local theme=require "game.ui.common.theme"
local color=require "game.ui.common.theme_color"
local core=require "game.ui.common.tokens"
local data=require "game.content.ui_themes"
local catalog=require "game.content.catalog"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function same(a,b) return a[1]==b[1] and a[2]==b[2] and a[3]==b[3] end
check(theme.validate(data,catalog.worlds),"production definitions reference registered worlds")
local neutral=theme.resolve()
check(neutral.id=="default" and neutral.motif=="waveform","global default is genre-neutral")
check(same(neutral.accent,core.action.primary),"default uses Core cyan")
local metal=theme.resolve(catalog.world("metal"))
check(metal.id=="metal" and metal.motif=="stage","registered Metal decoration")
check(not same(metal.accent,neutral.accent),"world decoration differs")
local fixture={themes={default={},test={accent={.15,1,.5},secondary={.6,.3,1},background={.02,.11,.06},
    ambience=0,motif="waveform",track_accents=false}},worlds={metal="test"}}
check(theme.validate(fixture,catalog.worlds),"another profile needs data only, no new screen/world")
local alternate=theme.resolve("metal",{accent={1,0,0}},fixture)
check(alternate.id=="test" and alternate.accent[2]==1 and alternate.ambience==0,"explicit profile wins; zero atmosphere is valid")
fixture.themes.test.track_accents=true
local tracked=theme.resolve("metal",{accent={1,0,0}},fixture)
check(tracked.accent[1]==1 and not same(tracked.accent,alternate.accent),"track colour opt-in")
check(theme.resolve({id="metal"}).id==theme.resolve("metal").id,"catalog and session world shapes share one ID mapping")
check(theme.resolve("unregistered").id=="default","unmapped world fallback")
check(theme.resolve("metal",nil,{themes={default={}},worlds={metal="missing"}}).id=="default","unknown profile fallback")
for _,bad in ipairs({{focus={1,0,0}},{font="other"},{layout="other"},{warning={1,0,0}},
        {accent={0/0,0,0}},{accent={math.huge,0,0}},{accent={-1,0,0}},{accent={1,0,0,.2}},
        {accent={1,0,0,1,2}},{background={0,0}},{motif="unregistered"},{ambience=-1},{ambience=1.1},
        {track_accents="yes"}}) do
    local invalid={themes={default={},bad=bad},worlds={metal="bad"}}
    check(not theme.validate(invalid),"invalid/forbidden role rejected")
    check(theme.resolve("metal",nil,invalid).id=="default","invalid profile cannot override Core")
end
check(not theme.validate({themes={},worlds={}}),"default required")
check(not theme.validate({themes={default={}},worlds={unknown="default"}},catalog.worlds),"mapping typo rejected")
check(not theme.validate({themes={default={}},worlds={metal="absent"}}),"missing profile rejected")
check(same(theme.resolve(nil,nil,{themes={default={focus={1,0,0}}},worlds={}}).accent,neutral.accent),"invalid default uses hard Core fallback")
-- Check both dark UI surfaces and the maximum allowed decorative backdrop luminance.
for _,raw in ipairs({{1,0,0},{0,1,0},{0,0,1},{0,0,0},{.002,.001,.001},{1,1,0},{.4,.1,.8}}) do
    for _,bg in ipairs({{1,1,1},{1,0,0},{0,1,0},{0,0,1},core.surface.base}) do
        local c=color.accent(raw);local back=color.background(bg)
        check(color.luminance(back)<=.035,"background luminance bounded")
        for _,surface in ipairs({back,core.surface.base,core.surface.panel,core.surface.raised,color.mix({1,1,1},core.surface.base,.80)}) do
            check(color.contrast(c,surface)>=3,"decorative accent contrast")
            check(color.contrast(color.text(c,back),surface)>=4.5,"accent text contrast")
        end
    end
end
neutral.accent[1]=0;neutral.background[1]=1;metal.colors[2][2]=0
check(core.action.primary[1]==93/255 and core.surface.base[1]==12/255,"resolved tables cannot mutate Core")
check(data.themes.metal.secondary[2]==.48,"resolved tables cannot mutate source definitions")
-- Catalog presentation lookup never changes content selection, configuration or launch rules.
local worlds=catalog.worlds
local a={id="a",proxy="#a",showcase_camera="a:/camera#camera"}
local b={id="b",proxy="#b",showcase_camera="b:/camera#camera"}
catalog.worlds={a,b,{id="no-showcase"}}
check(catalog.showcase(2)==b,"selected registered showcase")
check(catalog.showcase(3)==a and catalog.showcase(99)==a,"missing showcase fallback")
catalog.worlds={{id="no-showcase"}};check(catalog.showcase(1)==nil,"no showcase is safe")
catalog.worlds=worlds
local difficulty=require "game.core.race.difficulty"
for i,id in ipairs({"warm_up","opening_act","headliner","encore","legendary_set"}) do
    local rule=difficulty.get(id)
    check(rule.lap_count==i*2+1,"race laps preserved")
end
print("UI_THEME "..count.." checks passed")
