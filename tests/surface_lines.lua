-- Local road state (game/core/weather/lines.lua): the racing line and the side of the road keep their own water,
-- snow and ice; the grip a kart feels comes from ITS band, continuously, identically for every kart.
local lines=require "game.core.weather.lines"
local gameplay=require "game.core.weather.gameplay"
local tyres=require "game.core.pit.tyres"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end

local function track()
    local t={length=1000,width=12,points={},ai_path={}}
    for i=1,100 do
        t.points[i]={x=(i-1)*10,y=0,z=0,distance=(i-1)*10,width=12,length=10}
        t.ai_path[i]={lane=0}
    end
    return t
end
local function weather(over)
    local w={enabled=true,profile={ladder="rain"},road_wetness=0,snow_amount=0,snow_packed=0,rain_intensity=0,snow_intensity=0,
        wet_cap=0,snow_cap=0,cloud_amount=.2,warm=0,gameplay=gameplay.new()}
    for k,v in pairs(over or {}) do w[k]=v end
    return w
end
local function run(z,w,seconds,trafficked,t,kart)
    for _=1,math.floor(seconds*60) do
        if trafficked then lines.touch(z,t,kart,1/60) end
        lines.step(z,w,1/60)
    end
end

local t=track()
-- 1. a dry road builds a dry surface, and its table is the dry one
local w=weather()
local z=lines.build(t,w,{})
check(z,"a weather race has a local surface")
local scratch=lines.scratch()
local kart={track_node=10,track_distance=100,track_lateral=0,grounded=true,speed=20}
local g=lines.gameplay(z,w,t,kart,scratch)
check(g.dry,"a dry road is dry under every kart")
check(lines.build(t,{enabled=false},{})==nil,"no weather, no surface")

-- 2. rain: the line collects less water than the side, both stay inside the global cap
w=weather({rain_intensity=.6,wet_cap=.85,cloud_amount=.9,road_wetness=0})
z=lines.build(t,w,{})
run(z,w,12,false,t,kart)
local line,side=z.sec[3].wet[1],z.sec[3].wet[2]
check(line>0.05 and side>line,"rain wets the side faster than the line: "..line.." vs "..side)
check(side<=.85+1e-9 and line<=.85+1e-9,"neither band passes the cap of the sky")
kart.track_lateral=0
local on=lines.gameplay(z,w,t,kart,scratch).grip
kart.track_lateral=5
local beside=lines.gameplay(z,w,t,kart,lines.scratch()).grip
check(on>beside,"the wetter side grips less than the line: "..on.." vs "..beside)

-- 3. the lateral blend is continuous: no step in grip across the edge of the line
local previous,jump=nil,0
for step=0,100 do
    kart.track_lateral=step*.06
    local grip=lines.gameplay(z,w,t,kart,lines.scratch()).grip
    if previous then jump=math.max(jump,math.abs(grip-previous)) end
    previous=grip
end
check(jump<.01,"grip changes smoothly across the edge of the line: "..jump)

-- 4. sun after the rain: traffic dries the line much sooner than the side
for _,sec in ipairs(z.sec) do sec.wet[1],sec.wet[2]=.8,.8 end
w.rain_intensity,w.wet_cap,w.cloud_amount=0,0,.1
kart.track_lateral=0
local wet_kart={track_node=10,track_distance=100,track_lateral=0,grounded=true,speed=22}
local quiet=lines.build(t,w,{});for _,sec in ipairs(quiet.sec) do sec.wet[1],sec.wet[2]=.8,.8 end
run(quiet,w,90,false,t,wet_kart)
local busy=lines.build(t,w,{});for _,sec in ipairs(busy.sec) do sec.wet[1],sec.wet[2]=.8,.8 end
-- twelve karts per lap pass a 45 m section (each stays about 1.8 s): one kart every 7.5 s
for tick=1,90*60 do
    if tick%450==1 then lines.touch(busy,t,wet_kart,1.8) end
    lines.step(busy,w,1/60)
end
local dry_line,dry_side,quiet_line=busy.sec[3].wet[1],busy.sec[3].wet[2],quiet.sec[3].wet[1]
check(dry_line<dry_side-.1,"a driven line dries well ahead of the side: "..dry_line.." vs "..dry_side)
check(dry_line<quiet_line,"traffic is what dries the line, the sun alone is slower: "..dry_line.." vs "..quiet_line)
check(dry_side>0,"the side is still damp when the line is dry")
-- compounds: SPEED fits the dried line, RAIN the soaked side
local line_state=lines.state(busy,t,10,20,0,{})
local side_state=lines.state(busy,t,10,20,6,{})
check(line_state.wet<side_state.wet,"the state under a kart follows its band")

-- 5. a roofed section gets no rain
local roofed=lines.build(t,weather({rain_intensity=.7,wet_cap=.9,cloud_amount=.9}),{})
roofed.sec[5].roof=1
w=weather({rain_intensity=.7,wet_cap=.9,cloud_amount=.9})
run(roofed,w,60,false,t,kart)
check(roofed.sec[5].wet[2]<1e-6 and roofed.sec[6].wet[2]>.2,"rain does not fall under a roof")

-- 6. snow: traffic clears and packs the line; the side keeps loose snow; shaded spots freeze in the cold
w=weather({profile={ladder="snow"},snow_cap=.6,snow_intensity=.5,cloud_amount=.9})
-- the ice belongs to the track that paints it (Sprint 6 F05-T14): this one has it in one section, another cold track without an entry never freezes
local spots=require("game.content.foundation.pitstop").surface.ice.spots
t.id="surface_lines";spots[t.id]={7.5/22}
z=lines.build(t,w,{})
check(z.count==22 and z.sec[8].spot and not z.sec[7].spot and not z.sec[9].spot,"one spot of the data is one section")
spots[t.id]=nil
for _,s in ipairs(lines.build(t,w,{}).sec) do check(not s.spot,"no entry for the track, no ice") end
run(z,w,120,false,t,kart)
for _,sec in ipairs(z.sec) do sec.traffic=.9 end
w.snow_intensity=0
run(z,w,15,false,t,kart)
local sec=z.sec[4]
check(sec.packed[1]>sec.packed[2],"traffic packs the line first: "..sec.packed[1].." vs "..sec.packed[2])
run(z,w,105,false,t,kart)
check(sec.snow[1]<sec.snow[2],"traffic clears snow from the line: "..sec.snow[1].." vs "..sec.snow[2])
check(sec.snow[1]>0,"it clears, it does not sweep: a thin packed layer stays")
local ice_max=0
for _,s in ipairs(z.sec) do if s.spot then ice_max=math.max(ice_max,s.ice) end end
check(ice_max>.5,"shaded spots freeze on a cold track: "..ice_max)
for _,s in ipairs(z.sec) do if not s.spot then check(s.ice==0,"ice only forms in its spots") end end
w.warm=.8
run(z,w,60,false,t,kart)
local melted=0
for _,s in ipairs(z.sec) do if s.spot then melted=math.max(melted,s.ice) end end
check(melted<ice_max,"a thaw melts the ice")
-- a rain track never freezes
local rainy=lines.build(t,weather({rain_intensity=.5,wet_cap=.8,cloud_amount=.9}),{})
run(rainy,weather({rain_intensity=.5,wet_cap=.8,cloud_amount=.9}),60,false,t,kart)
for _,s in ipairs(rainy.sec) do check(s.ice==0,"ice needs a cold track") end

-- 7. a locked road (developer override) is the global table
w=weather({road_wetness=.5,wet_cap=.5,lock={wetness=.5}})
w.gameplay=gameplay.new();gameplay.update(w)
z=lines.build(t,w,{})
check(lines.gameplay(z,w,t,kart,scratch)==w.gameplay,"a locked road is the same everywhere")

-- 8. fit follows the band: the dried line is a SPEED road, the soaked side a RAIN road
local dry_g={dry=true,term=0,snow_share=0}
local wet_g={dry=false,term=.7,snow_share=0}
check(tyres.fit("dry",tyres.road(dry_g))>tyres.fit("wet",tyres.road(dry_g)),"SPEED fits a dry line")
check(tyres.fit("wet",tyres.road(wet_g))>tyres.fit("dry",tyres.road(wet_g)),"RAIN fits a wet side")
print(string.format("SURFACE LINES PASS: %d assertions",count))
