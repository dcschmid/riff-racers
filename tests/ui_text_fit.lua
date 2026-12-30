-- Text fits its column (UI sprint 2, package 03, follow-up). Pure Lua: widths come from the shipped Lato files (tests/font_metrics.lua, which is checked here
-- against widths the engine measured), the columns from the layout constants of the screens. A string that does not fit is shrunk to 18 units and then cut with "...":
-- these checks keep the copy short enough that this never happens on the screens listed here (docs/engineering/ui-ux-sprint-2/02-design-system.md C2.5).
hash=hash or function(v) return v end
sys=sys or {get_config_string=function(_,default) return default end,get_sys_info=function() return {system_name="Linux"} end,get_engine_info=function() return {is_debug=false} end}
if not string.unpack then print("UI TEXT FIT skipped: needs string.unpack (Lua 5.3+)") return end
local fm=require "tests.font_metrics"
local label,display=fm.measure("label"),fm.measure("display")
local checks=0
local function check(ok,message) checks=checks+1;assert(ok,message) end
local function near(a,b,e) return math.abs(a-b)<=e end

-- 1. The metric agrees with widths measured by the real engine (layout-shots, 1280 x 720, text rectangles = resource.get_text_metrics x scale), within 1 %.
local MEASURED={   -- {font, text, size in canvas units, engine width in canvas units}
    {"label","QUICK RACE",24,143.4},{"label","WORLD CHAMPIONSHIP",24,283.3},
    {"label","Every world has a rhythm. Find your racing line.",18,378.7},{"label","ARROWS / WASD",18,150.0},{"label","CONFIRM",18,83.0},
}
for _,row in ipairs(MEASURED) do
    local width=(row[1]=="label" and label or display)(row[2],row[3])
    check(near(width,row[4],row[4]*.01+.6),string.format("%s at %d: Lua metric %.1f, engine %.1f",row[2],row[3],width,row[4]))
end

-- 2. Settings: every row label shrinks to at most 18 units inside its 245 unit column and every second line fits 247 units at 18 (settings/widgets.lua).
local model=require "game.ui.settings.model"
local available=function() return true end
for _,category in ipairs(model.categories) do
    check(label(category.sub,18)<=490,"the category line under the title fits the options panel: "..category.sub)
    for tab=1,(category.id=="controls" and #model.tabs or 1) do
        for _,paused in ipairs({false,true}) do
            for _,d in ipairs(model.rows(category.id,tab,available,paused,false)) do
                check(label(d.label,18)<=245,category.id.." row label does not fit: "..d.label)
                if d.sub then check(label(d.sub,18)<=247,category.id.." second line does not fit: "..d.sub) end
            end
        end
    end
end
-- 3. HUD pit assistant (hud/w_pit.lua): the first line is a value-tier line that shrinks to PIT_LINE_W and is never cut, so every string it can show must fit that
-- width at 18 units, the floor; the second line is 18 units wide at most PIT_LINE_W. The strings: the machine words, "BOX nn / <driver>", the advisor's messages
-- (read from the source file so a new message cannot hide), the rubber line and the next-set line.
local hud_layout=require "game.ui.hud.layout"
local present=require "game.ui.hud.present"
local tyres=require "game.core.pit.tyres"
local pitstop=require "game.content.foundation.pitstop"
local drivers=require "game.content.racers".drivers
local width=hud_layout.PIT_LINE_W
local lines={"HOLD - LANE BUSY","CHIEF CHECK","SERVICE 100%","SERVICE COMPLETE"}
for _,word in pairs(present.PIT_WORDS) do lines[#lines+1]=word;lines[#lines+1]="BOX 07 / "..word end
for _,driver in pairs(drivers) do lines[#lines+1]="BOX 07 / "..string.upper(driver.short_name or driver.display_name) end
for _,compound in ipairs({"dry","wet","snow"}) do lines[#lines+1]=tyres.label(compound).." TYRES RECOMMENDED" end
local advisor=assert(io.open("game/core/pit/advisor.lua","rb")):read("a")
local literal=0
for text in advisor:gmatch('text="([^"]+)"') do lines[#lines+1]=text;literal=literal+1 end
check(literal>=5,"the advisor's literal messages were found in the source ("..literal..")")
lines[#lines+1]=assert(pitstop.assistant.damage_text,"damage_text")
local widest,widest_text=0
for _,text in ipairs(lines) do
    local w=label(text,18)
    if w>widest then widest,widest_text=w,text end
    check(w<=width,string.format('pit line "%s" is %.0f units at 18, the band line is %d',text,w,width))
end
local subs={}
for _,compound in ipairs({"dry","wet","snow"}) do
    subs[#subs+1]="NEXT SET "..tyres.label(compound);subs[#subs+1]="FITTING "..tyres.label(compound)
    subs[#subs+1]=tyres.label(compound).." 100% / DAMAGED";subs[#subs+1]="990 M  -  EST. REJOIN P10-12"
end
for _,text in ipairs(subs) do check(label(text,18)<=width,string.format('pit second line "%s" is %.0f units, the band line is %d',text,label(text,18),width)) end
check(widest>=250,"the check really sees the widest message ("..widest_text..", "..math.floor(widest)..")")
-- UI sprint 2, package 10: the kicker row (OPTIONAL / ADVICE on the left, the pit button's own word on the right), the rubber gauge and the hints. Every word a binding can produce must fit.
local hud_keys=require "game.ui.hud.keys"
local gauge=hud_layout.PIT_GAUGE
local gap=gauge.gap
local kick_widest,hint_widest,hint_word=0,0
for _,word in ipairs(hud_keys.all_words()) do
    local row=label(present.PIT_HINTS.optional,18)+gap+label(word..": "..present.PIT_HINTS.pit,18)
    check(row<=width,string.format('kicker row "OPTIONAL ... %s: PIT" is %.0f units, the line is %d',word,row,width))
    kick_widest=math.max(kick_widest,row)
    for _,tail in ipairs({present.PIT_HINTS.cancel,present.PIT_HINTS.change}) do
        local alone=label(word..": "..tail,18)
        check(alone<=width,string.format('pit hint "%s: %s" is %.0f units, the line is %d',word,tail,alone,width))
        if alone>hint_widest then hint_widest,hint_word=alone,word..": "..tail end
    end
end
check(kick_widest>=250,"the kicker check really sees the widest binding word ("..math.floor(kick_widest)..")")
check(label(present.PIT_HINTS.advice,18)<=width and label(present.PIT_HINTS.optional,18)<=120,"the status words fit their node")
-- the rubber text beside the gauge shrinks into PIT_LINE_W - gauge - gap; the widest steady line is a damaged set of the longest compound name
local beside=width-gauge.width-gap
for _,compound in ipairs({"dry","wet","snow"}) do
    for _,level in ipairs({"DAMAGED","SERIOUS"}) do
        local text=tyres.label(compound).." 100% / "..level
        check(label(text,18)*1.02<=beside,string.format('steady rubber line "%s" is %.1f units (+2 %% margin), %.1f remain beside the gauge',text,label(text,18),beside))
    end
end
-- the one row backing of the plain line stays inside the bottom-right extent for the widest line
local rowband=hud_layout.PIT_ROW_BAND
local widest_plain=0
for _,compound in ipairs({"dry","wet","snow"}) do for _,level in ipairs({"DAMAGED","SERIOUS"}) do widest_plain=math.max(widest_plain,label(tyres.label(compound).." 100% / "..level,18)) end end
check(-(widest_plain+gauge.gap+gauge.width+rowband.pad_l)>=hud_layout.extent.BR[1],string.format("the backing of the widest plain rubber line ends at %.1f, the bottom-right extent at %d",-(widest_plain+gauge.gap+gauge.width+rowband.pad_l),hud_layout.extent.BR[1]))
check(hud_layout.PIT_ROWS.line+rowband.h/2<=hud_layout.extent.BR[4],"the plain line's backing lies inside the bottom-right extent")
-- the second row: gauge, its percentage, the estimate (the longest one a 12 car field can produce)
local second=gauge.width+gauge.pct_gap+label("100%",18)+gap+label("EST. REJOIN P10-12",18)
check(second*1.01<=width,string.format("gauge + percentage + estimate are %.1f units (+1 %% margin), the line is %d",second,width))
-- the tyre damage callout: the cause is the title (display font, shrunk into 260 units), the level the sub line
local damage_source=assert(io.open("game/core/pit/damage.lua","rb")):read("a")
local causes=0
for line in damage_source:gmatch("[^\n]+") do
    if line:find("M.hurt(",1,true) and not line:find("function M.hurt",1,true) then
        for cause in line:gmatch('"([%l ]+)"') do
            causes=causes+1
            -- the cause is the title of the callout (display font, 0.9 x 56 units, shrunk into 260 units but never below the minimum text height, hud/ui.lua put)
            local width=display(cause:upper(),56*.9)
            check(260/math.max(width,260)>=require("game.ui.common.tokens").type.min/(.9*56),"damage cause does not fit the callout title: "..cause)
        end
    end
end
check(causes>=7,"the damage causes were found in the source ("..causes..")")
check(hud_layout.PIT_BAND.x0==-(width+14) and hud_layout.extent.BR[1]==-280,"the band (280) and the bottom-right extent agree with the line width")

-- 4. Running text wraps on measured widths into a fixed number of lines and must never be cut ("..."): every real description fits the box it is drawn in.
local layout=require "game.ui.common.layout"
local words=require "game.ui.credits.wrap"
local function whole(text,size,width,max,name)
    local lines=layout.paragraph(words.lines,text,size,width,max,label)
    check(#lines<=max and table.concat(lines," ")==text:gsub("%s+"," "),string.format('%s is cut in %d lines of %d units: "%s"',name,max,width,text))
    return lines
end
local assists=require "game.ui.assists.model"
local panel_box=require("game.ui.assists.panel").BOX
for _,on in ipairs({true,false}) do
    for _,row in ipairs(assists.build({assists={auto_recovery=on,track_guidance=on}},{}).rows) do
        whole(row.description,panel_box.card.size,panel_box.card.w,panel_box.card.lines,"assist card "..row.id)
        whole(row.effect,panel_box.effect.size,panel_box.effect.w,panel_box.effect.lines,"assist effect "..row.id)
        whole(row.alt_effect,panel_box.alt.size,panel_box.alt.w,panel_box.alt.lines,"assist alternative "..row.id)
    end
end
local catalog=require "game.content.catalog"
local select_layout=require "game.ui.track_select.layout"
for _,track in ipairs(catalog.tracks) do
    whole(track.description,18,select_layout.panel_w-44,4,"track description "..track.id)
    whole("Finish "..track.name.." in the top 5 to unlock",18,select_layout.panel_w-103,2,"locked reason after "..track.id)
end
-- the status panel of the track stage: two single lines of 311 units at 18 (track_select/track.lua), neither may be cut
for _,track in ipairs(catalog.tracks) do
    for _,text in ipairs({"Top 5 unlocks "..track.name..".","BEST FINISH 12TH  -  BRONZE","Perfect run. Gold trophy earned.","Win for the Gold trophy.","Top 5 earns a trophy."}) do
        check(label(text,18)<=select_layout.panel_w-103,string.format('track status "%s" is %.0f units, the column is %d',text,label(text,18),select_layout.panel_w-103))
    end
end
for _,world in ipairs(catalog.worlds) do whole(world.description,18,select_layout.panel_w,3,"world description") end
for _,tier in ipairs(require("game.core.race.difficulty").data) do whole(tier.description,22,require("game.ui.difficulty.layout").detail.w-48,2,"difficulty "..tostring(tier.id)) end
-- 5. Package 06 copy. The track stage's lap line names the tier ("LEGENDARY SET  /  11 LAPS", 20 units, 445 wide in track.lua); every difficulty card carries a
-- character word at 18 units inside its 224 unit card (16 padding each side); every lock hint the model can produce, in every progress state (the track before the
-- first lock finished 5th, the earlier ones gold), fits the status panel in two lines and the card caption in one line.
local difficulty=require "game.core.race.difficulty"
local difficulty_layout=require "game.ui.difficulty.layout"
for _,tier in ipairs(difficulty.data) do
    local line=string.upper(tier.name).."  /  "..tier.lap_count.." LAPS"
    check(label(line,20)<=445,string.format('lap line "%s" is %.0f units, the column is 445',line,label(line,20)))
    check(label(tier.character,18)<=difficulty_layout.tiers.w-32,string.format('character word "%s" is %.0f units, the card has %d',tier.character,label(tier.character,18),difficulty_layout.tiers.w-32))
    check(label("7 LAPS  /  SELECTED",18)<=difficulty_layout.tiers.w-32 and label("11 LAPS  /  SELECTED",18)<=difficulty_layout.tiers.w-32,"the SELECTED caption still fits the card")
end
do
    local select_model=require "game.ui.track_select.model"
    local campaign=require "game.core.progression.campaign"
    local progression_profile=require "game.core.progression.profile"
    local ids=catalog.track_ids("metal")
    local seen=0
    for k=1,#ids-1 do
        local profile=progression_profile.sanitize({})
        for i=1,k do campaign.apply(profile,{track_id=ids[i],player_position=i==k and 5 or 1},ids) end
        for _,row in ipairs(select_model.build({world_index=1,track_index=1},profile,catalog,false).rows) do
            if row.locked then
                seen=seen+1
                whole(row.detail,18,select_layout.panel_w-103,2,"lock hint in the status panel, locked track "..row.index.." after "..k.." raced")
                check(label(row.detail,18)<=select_layout.card.w-52,string.format('lock hint "%s" is %.0f units, the card line has %d',row.detail,label(row.detail,18),select_layout.card.w-52))
            end
        end
    end
    check(seen>=#ids-1,"the loop really saw locked tracks ("..seen..")")
end
-- 6. Package 06 follow-up: the five track names stand under their tiles at 18 units. A name is one line, or two lines split at a space (never inside a word) when it is
-- wider than tile + gap (track_select/layout.lua name_lines, label metric as the engine measures it); every line, drawn in the narrower display face, fits tile + gap,
-- and the lines of two neighbouring names keep 6 units between them (names are centred on tiles one pitch apart and may stand over the gap). The strip, its two name
-- lines and the BACK button sit above the help bar.
do
    local rail_layout=require "game.ui.track_select.layout"
    local count=#catalog.track_ids("metal")
    local tile_width=rail_layout.tile(count)
    local pitch=tile_width+rail_layout.rail_gap
    local names=catalog.for_world("metal")
    local widest,seen_two={}, 0
    for i,track in ipairs(names) do
        local lines=rail_layout.name_lines(track.name,count,label)
        check(#lines<=2 and table.concat(lines," ")==string.upper(track.name),"track name is changed by the wrap: "..track.name)
        if #lines==2 then seen_two=seen_two+1 end
        widest[i]=0
        for _,line in ipairs(lines) do
            local width=display(line,18)
            check(width<=pitch,string.format('name line "%s" is %.0f units, tile + gap is %.1f',line,width,pitch))
            widest[i]=math.max(widest[i],width)
        end
    end
    check(seen_two>=1,"the two-line case is really exercised (CATHEDRAL CIRCUIT)")
    check(#rail_layout.name_lines("Thunderforge",count,label)==1,"a long single word stays on one line")
    for i=1,#names-1 do
        check((widest[i]+widest[i+1])/2+6<=pitch,string.format('names "%s" and "%s" come closer than 6 units (%.1f of %.1f)',names[i].name,names[i+1].name,(widest[i]+widest[i+1])/2+6,pitch))
    end
    check(rail_layout.rail_top-rail_layout.rail_bottom>0 and rail_layout.rail_bottom>=64,"the strip and its name lines stay above the help bar band (y 60)")
    local card=rail_layout.card
    check(card.y-card.h/2-4>rail_layout.rail_top,"the card frame ends above the strip")
    check(math.abs(card.w/card.h-16/9)<.001,"the card stays 16:9")
    check(rail_layout.rail_x-rail_layout.rail_w/2>=480-.5 and rail_layout.rail_x+rail_layout.rail_w/2<=1228+.5,"the strip stays right of the left column and inside the right margin")
end
local results_layout=require "game.ui.results.layout"
local pages=require "game.ui.results.pages"
for _,hint in ipairs({string.format(pages.copy.hint_next,5),string.format(pages.copy.hint_final,5),pages.copy.cleared}) do
    whole(hint,26,results_layout.next_card.w-140-18,3,"results hint (card)")
    whole(hint,18,results_layout.next_card.w-36,2,"results hint (below the card)")
end

-- 6. Package 07: the grid's tyre panels (hud/w_tyres.lua, two corner clusters of 280 units). Every string the presenter can produce sits in a column and is
-- never cut: at 18 units, the floor, each must fit the `maxw` of its node. The sky words come from the weather content, the road words from forecast.now, the
-- compound names from the tyre data, the driver and kart names from the roster; the percentages are the widest the forecast prints (95) and the widest grip
-- loss (the tyre model cannot lose more than `fit_loss`, 22 points).
local words=present.TYRE_WORDS
local weather_states=require("game.content.foundation.weather").states
local roads={"DRY","DAMP","WET","SNOW","PACKED SNOW"}
local function fits(text,size,column,name) check(label(text,size)<=column,string.format('%s "%s" is %.0f units at %d, the column is %d',name,text,label(text,size),size,column)) end
local widest_now,widest_text=0
for _,state in pairs(weather_states) do
    local text="NOW  "..state.label
    fits(text,18,240,"sky line")
    if label(text,18)>widest_now then widest_now,widest_text=label(text,18),text end
end
for _,road in ipairs(roads) do
    local text="ROAD  "..road
    fits(text,18,240,"road line")
    if label(text,18)>widest_now then widest_now,widest_text=label(text,18),text end
end
check(widest_now>=120,"the check really sees the widest sky or road line ("..widest_text..")")
for _,name in ipairs({"EARLY","MID","LATE"}) do
    for _,text in ipairs({"DRY","RAIN?","RAIN","SNOW?","SNOW"}) do fits(name.." "..text.." ~95%",18,222,"forecast chip") end
end
fits(words.sure,18,240,"confidence line");fits(words.unsure,18,240,"confidence line")
fits(words.head,18,130,"tyre title");fits(words.lock,18,120,"lock note");fits(words.hint,18,228,"hint line")
-- one card row (262 units, 218 between the left and the right text): line one is the compound name and the state tag, line two what it is for and the grip
local widest_name,widest_tag,widest_suits,widest_grip=0,math.max(label(words.recommended,18),label(words.selected,18)),0,math.max(label(words.best,18),label(present.tyre_grip({loss=22}),18),label(present.tyre_grip({loss=99}),18))
for _,compound in ipairs({"dry","wet","snow"}) do
    local name=display(tyres.label(compound),.34*56)
    check(name<=76,string.format('compound name %s is %.0f units, the label column is 76',tyres.label(compound),name))
    fits(words.suits[compound],18,120,"what it is for")
    widest_name,widest_suits=math.max(widest_name,name),math.max(widest_suits,label(words.suits[compound],18))
end
fits(words.best,18,100,"grip line");fits(present.tyre_grip({loss=22}),18,100,"grip line");fits(present.tyre_grip({loss=99}),18,100,"grip line")
fits(words.recommended,18,150,"state tag");fits(words.selected,18,150,"state tag")
check(widest_name+widest_tag+12<=218,string.format("line one: name %.0f + tag %.0f + a 12 unit gap fit the 218 units of a card row",widest_name,widest_tag))
check(widest_suits+widest_grip+12<=218,string.format("line two: suits %.0f + grip %.0f + a 12 unit gap fit the 218 units of a card row",widest_suits,widest_grip))
-- the driver and kart line of the start card (420 units at 18)
local roster=require "game.content.racers"
local widest_who,widest_name=0
for _,driver in pairs(roster.drivers) do
    for _,kart in pairs(roster.karts) do
        local text=string.upper(driver.display_name.."  /  "..kart.display_name)
        if label(text,18)>widest_who then widest_who,widest_name=label(text,18),text end
    end
end
check(widest_who<=420,string.format('the driver and kart line "%s" is %.0f units, the column is 420',widest_name,widest_who))
-- 7. Package 07 follow-up: the wait on the grid (START RACE row of the right panel: the counter word in the title, the button label and its key) and the co-op strip
-- (ui/coop/tyres.lua: a head, a hint, two cards of name + grip over the state).
for seconds=0,10 do fits(present.tyre_auto(seconds),18,160,"auto-start word") end
check(display(words.start,.34*56)<=130,string.format('START RACE is %.0f units at the button label size, the column is 130',display(words.start,.34*56)))
fits(words.start_key,18,100,"start key")
check(label(words.head,18)+label(present.tyre_auto(10),18)+12<=222,"the title and the counter word do not run into each other")
check(display(words.start,.34*56)+label(words.start_key,18)+12<=222,"the button label and its key fit one row")
local coop_width=require("game.ui.coop.hud_layout").tyre_w
fits(string.format("P2  %s  /  %s",words.head,words.lock),18,250,"co-op head");fits(words.hint,18,210,"co-op hint")
check(label(string.format("P2  %s  /  %s",words.head,words.lock),18)+label(words.hint,18)+12<=coop_width-56,"the co-op head and hint share one row")
for _,compound in ipairs({"dry","wet","snow"}) do check(display(tyres.label(compound),.3*56)<=76,"co-op compound name fits") end
fits(words.recommended,18,150,"co-op state tag");fits(present.tyre_grip({loss=22}),18,100,"co-op grip")
check(76+label(present.tyre_grip({loss=22}),18)+12<=240-50 and label(words.recommended,18)+12<=240-50,"a co-op card row fits")
-- 8. Package 08: the championship hub's card (ui/championship/hub_card.lua: 560 wide, text columns 520, place 100, points 230 at the display size 38), the route cards
-- (224 wide, label column 200, a state word at the top right next to "RACE 0N"), the primary action's sub line (490), the new-series question (dialog: title 422, body 446).
local hub_model=require "game.ui.championship.hub_model"
local select_model=require "game.ui.track_select.model"
local results_rules=require "game.core.championship.rules"
local names={}
for _,driver in pairs(require("game.content.racers").drivers) do names[#names+1]=string.upper(driver.short_name or driver.display_name) end
local widest_name,widest_name_width=nil,0
for _,n in ipairs(names) do if label(n,18)>widest_name_width then widest_name,widest_name_width=n,label(n,18) end end
local max_points=results_rules.maximum(5)
for races=0,5 do
    for _,position in ipairs({1,2,12}) do
        for _,gap in ipairs({0,1,max_points}) do
            local m={total=5,run={completed=races==5},series={races=races,position=position,points=max_points,ordinal=select_model.ordinal(position),gap=gap,count=12,
                leader_name=widest_name,leader_points=max_points,second_name=widest_name,ahead=gap}}
            local st=hub_model.standing(m)
            fits(st.kicker,18,520,"standing kicker");fits(st.line,18,520,"standing line");fits(st.kept,18,520,"kept line")
            if races==5 then fits(st.line,18,490,"finale primary sub line") end       -- WATCH THE FINALE carries the line under its label (column 490)
            check(display(st.place,38)<=100,string.format('place "%s" is %.0f units at 38, the column is 100',st.place,display(st.place,38)))
            check(display(st.points,38)<=230,string.format('points "%s" is %.0f units at 38, the column is 230',st.points,display(st.points,38)))
        end
    end
end
for kind,n in pairs(hub_model.BLOCKED) do fits(n.title,18,520,"notice title "..kind);fits(n.line,18,520,"notice line "..kind);fits(n.sub,18,490,"primary sub "..kind) end
fits(hub_model.DAMAGED.title,18,520,"damaged title");fits(hub_model.DAMAGED.line,18,520,"damaged line");fits(hub_model.DAMAGED.line2,18,520,"damaged line two");fits(hub_model.DAMAGED.sub,18,490,"damaged sub")
for position=1,12 do fits(select_model.ordinal(position).."  /  +"..(results_rules.points[position] or 0).." PTS",18,200,"route card result") end
for _,text in ipairs({"DNF  /  +0 PTS","DSQ  /  +0 PTS","NEXT RACE","LATER","ON HOLD"}) do fits(text,18,200,"route card state") end
check(label("RACE 05",18)+label("DONE",18)+12<=200,"the race number and the DONE word share the top row of a route card")
fits("SERIES STANDING  /  NO RACE FINISHED YET",18,520,"standing kicker");fits("THE FIRST RACE STARTS THE POINT COUNT",18,520,"standing line")
for _,copy in ipairs({{"Replace damaged progress?",{"The saved series for this world can't be read.","Your new driver and difficulty start at zero points.","Your career records and trophies stay saved."}},
        {"Replace saved progress?",{"This series can't be continued any more.","Your new driver and difficulty start at zero points.","Your career records and trophies stay saved."}}}) do
    check(label(copy[1],34)<=422,string.format('question title "%s" is %.0f units at 34, the column is 422',copy[1],label(copy[1],34)))
    for _,line in ipairs(copy[2]) do fits(line,18,446,"question line") end
end
-- the secondary buttons of the hub (18 units, the display font, 18 units of padding each side) fit the width hub_model.secondary_layout gives them
local hub_profile=require "game.core.progression.profile"
local hub_seeds=require "game.app.campaign_probe"
for _,spec in ipairs({"","valid","partial:2","done","damaged","roster","tracks"}) do
    for _,seen in ipairs({false,true}) do
        local q=hub_profile.sanitize({});if spec~="" then hub_seeds.seed_series(q,spec) end
        local run=q.championships.active.metal;if run then run.ceremony_seen=seen end
        local mm=hub_model.build({},q)
        local widths=hub_model.secondary_layout(mm.secondary,560)
        for i,s in ipairs(mm.secondary) do
            check(display(s.label,18)+36<=widths[i],string.format('hub button "%s" needs %.0f units, its width is %d',s.label,display(s.label,18)+36,widths[i]))
        end
    end
end
-- 9. Package 09: the core values of the race HUD at their widest. The TIME / LAP / BEST rows (hud/w_times.lua) keep their numerals clear of the label column for every clock the HUD can show:
-- the numerals never change size, the label column yields (layout.times_label_x) and stays inside the TR extent; the OFF TRACK hint of a three-digit speed (hud/w_speed.lua) stays inside the
-- bottom-right cluster. The digits of the display font are 32.5 units wide at size 56, the 6 is 8 % narrower (29.9): a row only gets wider when the minutes gain a second digit, and the whole
-- part is right-aligned, so a narrower digit never moves the point.
local hud_derive=require "game.ui.hud.derive"
local T=hud_layout.TIMES
local FRAC=.78                                  -- w_times.lua: the ".cc" is drawn at this share of the whole part
local label_words={time="TIME",lap="LAP",best="BEST"}
for digit=0,9 do check(display(tostring(digit),56)<=display("0",56)+.01,"no digit is wider than the 0 ("..digit..")") end
check(hud_layout.extent.TR[1]==T.reach,"the TR extent reaches the furthest the label column may slide")
for _,row in ipairs({{key="time",scale=.98},{key="lap",scale=.6},{key="best",scale=.6}}) do
    local label_width=label(label_words[row.key],18)
    local frac_width=display(".00",56*row.scale*FRAC)
    for minutes=0,59 do      -- the race clock has no hour; a race of 60 minutes is not a case the game can produce
        local whole=hud_derive.clock_parts(minutes*60+59.99)
        local whole_width=display(whole,56*row.scale)
        local x=hud_layout.times_label_x(whole_width,frac_width,label_width)
        local numerals_left=-(whole_width+frac_width+T.pin)
        check(x+label_width+T.gap<=numerals_left+1e-6,string.format("%s row at %s: the label column (x %.1f, %.1f wide) must end %d units before the numerals at %.1f",row.key,whole,x,label_width,T.gap,numerals_left))
        check(x>=T.reach-1e-6 and x<=T.label_x,string.format("%s row at %s: the label column at %.1f stays between %d and %d",row.key,whole,x,T.reach,T.label_x))
        if minutes<10 or row.key~="time" then check(x==T.label_x,string.format("%s row at %s does not move the label column",row.key,whole)) end
    end
end
-- the measured defect: unmoved, the label column of 10:00 would sit under the numerals
check(-(display("10:00",56*.98)+display(".00",56*.98*FRAC)+T.pin)<T.label_x+label("TIME",18)+T.gap,"unmoved, 10:00 would overlap the TIME label (the defect the slide removes)")
local speed_numerals=display("999",56*1.5)      -- w_speed.lua NUM_SCALE: the widest three-digit speed (no 6 in it); a speed can not reach four digits
check(-4-speed_numerals-hud_layout.OFF_GAP-label("OFF TRACK",hud_layout.TEXT.value)>=hud_layout.extent.BR[1]-1,"the OFF TRACK hint of a three-digit speed stays inside the bottom-right cluster")
-- Package 12: the finish card (ui/championship/finish_card.lua): every sentence the series margin can say, the result line with the longest gap to the winner, and the standing
-- line of the last place with the longest movement. The card text column is 222 units (232 for the lines that have no right neighbour).
do
    local finish_model=require "game.ui.championship.finish_model"
    local rules=require "game.core.championship.rules"
    local top=rules.maximum(5)        -- no driver can have more points than five wins
    for lead=0,top do
        for _,leader in ipairs({true,false}) do fits(finish_model.series_line(leader,lead),18,232,"series margin") end
    end
    fits("3:54.700   +1:02.300",18,222,"result line (longest gap)")
    fits("SERIES #12 / "..top.." PTS",18,222,"standing line")
    for from=1,12 do for position=1,12 do
        local move=finish_model.move_line(from,position)
        if move then fits(move,18,232,"movement line") else check(from==position,"an unchanged place has no movement line") end
    end end
    fits("+"..(rules.points[1] or 25).." SERIES POINTS",19,232,"series points")
    -- Every real driver name on the finish screen: the headline (40 units, 330 wide), the podium plates (22 units; the player's own plate only 130 wide beside the YOU tag, so a long
    -- name may shrink, but never below the 18 unit floor, which would cut it with "...") and the table rows (18 units, 190 / 250 wide).
    local definitions=require "game.core.racers.definitions"
    for _,id in ipairs(definitions.order) do
        local d=definitions.driver(id)
        if d then
            local name=string.upper(d.display_name)
            check(display(name,40)*32/40<=330,"headline name too wide: "..name)       -- (a long name shrinks, but stays the largest line of the block)
            name=string.upper(definitions.short_name(id))
            check(display(name,22)<=176,"plate name too wide: "..name)
            check(display(name,22)*18/22<=130,"the player's own plate shrinks this name below the 18 unit floor: "..name)
            fits(d.display_name,18,190,"race table name");fits(d.display_name,18,250,"series table name")
        end
    end
    -- The Quick Race exit row (finish_model.exit_row): the label starts after the focus arrow (x + 17, about 15 wide) and ends inside its button, for every exit the
    -- results model can offer (RACE AGAIN, DIFFICULTY, TRACK SELECT, NEXT TRACK or WORLD SELECT, the details page, MAIN MENU). A seventh button (reserved for a Riff Rewind
-- exit, package 14) does NOT fit beside the arrow at 18 units: that row needs its own layout then, which is why this test stops at the six the screen has.
    do
        local results_model=require "game.ui.results.model"
        local labels={}
        for _,cp in ipairs({{next_id="x",next_open=true},{completed=true},{}}) do
            for _,page in ipairs({"podium","results"}) do
                local set={};for _,b in ipairs(results_model.buttons(cp,page)) do set[#set+1]=b.label end
                labels[#labels+1]=set
            end
        end
        for _,set in ipairs(labels) do
            for extra=0,0 do
                local row=finish_model.exit_row(#set+extra)
                for i,label_ in ipairs(set) do
                    local g=row[i]
                    check(g.pad>=17+14+5,string.format("the padding of %s leaves room for the focus arrow (pad %d)",label_,g.pad))
                    check(display(label_,g.size)+g.pad+6<=g.w,string.format('exit "%s" is %.0f units at %d, the button is %.0f wide with %d of padding (%d buttons)',label_,display(label_,g.size),g.size,g.w,g.pad,#set+extra))
                end
            end
        end
        fits("FULL RESULTS",18,262-finish_model.EXIT.pad-6,"FULL RESULTS button")
    end
    -- The side column under the card (finish_model.SIDE): FULL RESULTS (which becomes CLOSE TABLES) and the saved highlights, 216 wide so that they end left of the podium's
    -- second step (x 285); the label starts after the focus arrow like every skin button.
    do
        local side=finish_model.SIDE
        check(side.x+side.w<=284,"the side buttons end left of the podium's second step (x 285), not "..(side.x+side.w))
        check(side.pad>=17+14+5,"the side buttons leave room for the focus arrow")
        for _,label_ in ipairs({"FULL RESULTS","CLOSE TABLES","SAVED HIGHLIGHTS"}) do
            check(display(label_,side.size)+side.pad+6<=side.w,string.format('side button "%s" is %.0f units at %d, the button is %d wide with %d of padding',label_,display(label_,side.size),side.size,side.w,side.pad))
        end
        -- The rival lines (finish_model.rival): the longest real name as the rival, every wording of the detail, for every pair of places. The column is 198 units
        -- (x 82 to the podium step at 285, minus a margin).
        local names={}
        for _,id in ipairs(definitions.order) do local d=definitions.driver(id);if d then names[#names+1]={id=id,name=d.display_name} end end
        for _,rival in ipairs(names) do
            for you=1,12 do for other=1,12 do if you~=other then
                for _,status in ipairs({"finished","dnf","dsq"}) do for _,yours in ipairs({"finished","dnf"}) do
                    local result={driver_id="me",rival={driver_id=rival.id},standings={{driver_id="me",position=you,status=yours},{driver_id=rival.id,driver_name=rival.name,position=other,status=status}}}
                    local r=finish_model.rival(result)
                    fits(r.title,18,198,"rival title");fits(r.detail,18,198,"rival detail")
                end end
            end end end
        end
    end
    -- The call plate of a close finish (finish_call, package 13): the title in the display font at 30 units and the detail at 18 inside the plate's 360 units, with every
    -- label Riff Rewind can give it and the longest margin the two limits allow; the plate stays right of the winner's name column (x 60 to 390).
    do
        local finish_call=require "game.ui.championship.finish_call"
        local close_finish=require "game.ui.championship.close_finish"
        local rewind=require "game.core.rewind.config"
        local width=finish_call.W-40
        for _,title in ipairs({rewind.labels.photo,rewind.labels.finish}) do
            check(display(title,30)<=width,string.format('call title "%s" is %.0f units at 30, the plate has %d',title,display(title,30),width))
        end
        local longest=string.format("%.3f",rewind.close_finish_seconds-.001)
        for _,detail in ipairs({"WIN BY "..longest.." S","2ND PLACE BY "..longest.." S","SAME FINISHING TIME"}) do fits(detail,18,width,"call detail") end
        check(finish_call.X>=60+330+40 and finish_call.X+finish_call.W<=1220,"the plate sits between the winner's name column and the right margin")
        check(close_finish.margin(rewind.close_finish_seconds-.001)==longest,"the longest margin is the one measured here")
    end
    fits(finish_model.footer("CHAMPIONSHIP FINALE",true),18,1160,"finish footer (tables open)");fits(finish_model.footer("CHAMPIONSHIP FINALE",false),18,1160,"finish footer")
end

-- Riff Rewind (package 14): the words of the four screens in their columns. The panel's rows (label at 24, the two racers and the lap at 18) are measured with the
-- longest labels the configuration has and the two longest driver names of the roster; the playback bar's three buttons and its help line must not touch.
do
    local rewind_model=require "game.ui.rewind.model"
    local config=require "game.core.rewind.config"
    local W=rewind_model.WORDS
    -- playback bar (screen.lua playback): buttons of 230 / 130 / 230 units with 16 units of padding, the help line right of x 690
    fits(W.next,20,230-32,"playback NEXT");fits(W.finish,20,230-32,"playback FINISH");fits(W.pause,20,130-32,"playback PAUSE");fits(W.stop,20,230-32,"playback END")
    for i,text in ipairs(rewind_model.HINT) do fits(text,18,1220-690,"playback help line "..i) end
    -- decision screens: the left column ends at the panel (x 640), the footer runs over the width
    fits(W.skip_note,18,540,"offer note");fits(W.save_note,18,540,"offer note 2")
    for mode,list in pairs(rewind_model.PROMPT) do for i,text in ipairs(list) do fits(text,18,1160,mode.." footer "..i) end end
    fits("MANAGE SAVED HIGHLIGHTS",23,510-48,"save question button")
    fits("SAVE HIGHLIGHTS",28,510-48,"save button")
    fits(W.empty,28,1100,"library empty");fits(W.empty_note,22,1100,"library empty note")
    fits(W.arm,20,220-48,"library armed DELETE");fits(W.delete,20,220-48,"library DELETE")
    -- panel rows: x 70 (label, name) to the seconds column (x 1186 right aligned, 60 wide) inside the 570 wide panel
    local widest=0
    for _,text in pairs(config.labels) do widest=math.max(widest,label(text,24)) end
    check(widest<=570-70-24-70,string.format("the longest highlight label is %.0f units at 24, the row has %d",widest,570-70-24-70))
    local names={}
    for _,id in ipairs(require("game.core.racers.definitions").order) do
        names[#names+1]=string.upper(require("game.core.racers.definitions").short_name(id))
    end
    table.sort(names,function(a,b) return label(a,18)>label(b,18) end)
    local line="LAP 11"
    fits(names[1].." / "..names[2].." / "..line,18,570-70-24-70,"panel racers line")
    -- the result line and the track line of the left column; the longest track name of the catalog
    local longest=""
    for _,track in ipairs(require("game.content.catalog").tracks) do if label(track.name,22)>label(longest,22) then longest=track.name end end
    fits("RESULT / P12 / 9999.999 s",30,540,"offer result line");fits(string.upper(longest).." / 6 HIGHLIGHTS",25,540,"offer track line")
    fits("SAVED SETS  8 OF 8",20,540,"save library line")
    -- library rows: a track name, the clips and a date in the 890 wide button
    fits(longest.." / 6 CLIPS / 2026-11-16 08:45",20,890-48,"library row")
    check(rewind_model.about(60*6)=="ABOUT 360 SECONDS" and label("ABOUT 360 SECONDS",18)<=570-52-label("THE EDIT",18)-20,"the title row holds the title and the estimate")
end

-- Demo finale recap (package 15): the five stage rows, the season tiles, the trophy line and the finale's controls in the columns of ceremony_model.RECAP. Names and words
-- are the longest the data can produce: every track of the catalog, every driver of the roster, every difficulty name, the longest points, a 12th place.
do
    local cm=require "game.ui.championship.ceremony_model"
    local R,W=cm.RECAP,cm.WORDS
    local definitions=require "game.core.racers.definitions"
    fits(W.recap,20,330-48,"finale recap button");fits(W.close,20,330-48,"finale close button")
    for _,open in ipairs({false,true}) do for _,running in ipairs({false,true}) do fits(cm.footer(open,running),18,1160,"finale footer") end end
    for _,track in ipairs(require("game.content.catalog").tracks) do fits(string.upper(track.name),21,R.name_w,"recap stage name") end
    local widest=W.nobody
    for _,id in ipairs(definitions.order) do
        local d=definitions.driver(id)
        if d then local line=W.winner.."  "..string.upper(d.display_name);if label(line,18)>label(widest,18) then widest=line end end
    end
    fits(widest,18,R.name_w,"recap winner line");fits(W.winner.."  "..W.you,18,R.name_w,"recap own winner line");fits(W.nobody,18,R.name_w,"recap no winner line")
    for _,word in ipairs({"12TH","DNF","DSQ","1ST"}) do check(display(word,22)<=R.result_w,string.format('recap result "%s" is %.0f units at 22, the column is %d',word,display(word,22),R.result_w)) end
    local top=require("game.content.foundation.results").championship_points[1]
    fits("+"..top.." PTS",18,R.result_w,"recap stage points")
    local tile=(R.w-2*R.tile_gap)/3
    for _,n in ipairs({0,5,top*5}) do check(display(tostring(n),28)<=tile-28,"a season number of "..n.." fits its tile") end
    for _,word in ipairs({W.wins,W.podiums,W.points}) do fits(word,18,math.floor(tile-28),"recap tile label") end
    fits(W.season,19,R.w-12,"recap season header");fits(W.stages,19,R.result_x-12,"recap stages header")
    fits(string.upper(require("game.core.championship.worlds").get("metal").trophy_name).." EARNED",21,R.w-36,"trophy title")
    fits("ALREADY IN YOUR TROPHY ROOM",18,R.w-36,"trophy line (held)")
    for _,d in ipairs(require("game.core.race.difficulty").data) do fits("WIN THE TITLE ON "..string.upper(d.name).." TO EARN IT",18,R.w-36,"trophy line (open)") end
    -- The rows, the tiles and the trophy panel stand inside the overlay (y 142 to 642) one under the other without touching, and each row's three zones do not overlap.
    check(R.top+R.h/2<=620-8-4,"the first row is under the header line (text at y 620, 8 units of glyph below its centre)")
    check(R.top-4*R.pitch-R.h/2>R.season_y+10,"the season header is under the fifth row")
    check(R.tile_y+R.tile_h/2<R.season_y-8,"the tiles are under the season header")
    check(R.trophy_y+R.trophy_h/2<R.tile_y-R.tile_h/2-4,"the trophy panel is under the tiles")
    check(R.trophy_y-R.trophy_h/2>=142+24,"the trophy panel keeps 24 units from the overlay's bottom edge")
    check(R.h<=R.pitch-2 and R.thumb.x+R.thumb.w<R.name_x and R.name_x+R.name_w<=R.result_x and R.result_x+R.result_w<=R.w,"thumbnail, name and result do not overlap inside a 550 wide row")
    check(R.thumb.h<=R.h-8,"the thumbnail sits inside its row")
    check(R.x+R.w<640-1 and R.x>=60,"the recap column stays left of the overlay's divider and inside the margin")
end
print("UI TEXT FIT "..checks.." checks passed")