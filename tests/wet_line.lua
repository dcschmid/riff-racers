-- Weather change and the drying racing line (Sprint 5 S5-13): the real weather manager, the real local surface (weather/lines.lua) and the real gameplay table of a real session, stepped at 60 Hz with a
-- pack of 12 karts on the racing line. It pins what the game does today (docs/engineering/gameplay-sprint-5/03-tire-and-pitstop-strategy.md section 9): the words the HUD, the tyre panel and the
-- announcements use for the road agree with the numbers the grip comes from, one event per keyframe and none late, no step in the grip, a band is never wetter while it does not rain, the line dries
-- before the side, a compound is better where it fits, the same options give the same weather, and the weather touches no input. Measured by tools/validation/wet_line_probe.lua.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=function(s) return s end
local catalog=require "game.content.catalog"
local overlay=require "game.core.overlay"
local runtime=require "game.main.runtime"
local harness=require "tests.lap_harness"
local weather=require "game.core.weather.manager"
local lines=require "game.core.weather.lines"
local gameplay=require "game.core.weather.gameplay"
local forecast=require "game.core.pit.forecast"
local tyres=require "game.core.pit.tyres"
local events=require "game.core.audio.events"
local hud_words=require "game.ui.hud.weather"
local pit=require "game.content.foundation.pitstop"
local S=pit.surface
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function read(path) local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s end
local DT=1/60

-- 1. One road, one word. The HUD's note on the sky's road, the word of the band under the kart, the tyre panel's "road now" and the announcement when rain stops all read the same wetness and say
-- "dry" below the same line (0.25) and "damp" above it. (Before S5-13 the HUD note said WET ROAD from 0.22: up to 17 s of a race with "wet" over a road whose words said DRY.)
local function sky(wet) return {enabled=true,current_state="rain",road_wetness=wet,snow_amount=0,snow_packed=0,precipitation=0,rain_intensity=0,snow_intensity=0,gameplay=gameplay.new()} end
local disagree,seen_damp=0,false
for i=0,200 do
    local wet=i/200
    local w=sky(wet)
    local note=hud_words.describe({},w).road
    local word=lines.word(wet,0,0,0)
    local panel=forecast.now(w).road
    local said=weather.announcement({road_wetness=wet,snow_amount=0},"light_rain","cloudy")
    if (note=="")~=(word=="DRY") then disagree=disagree+1 end
    if (panel=="DRY")~=(word=="DRY") then disagree=disagree+1 end
    if (said=="WET ROAD")~=(word~="DRY") then disagree=disagree+1 end
    if word~="DRY" then seen_damp=true end
end
check(disagree==0 and seen_damp,"the HUD note, the band word, the tyre panel and the announcement agree from dry to wet: "..disagree.." disagreements")

-- 2. One grip. The grip of a kart on a road whose two bands hold the same water is the global table of that water (the local surface adds nothing of its own).
local track={length=1000,width=12,points={},ai_path={}}
for i=1,100 do track.points[i]={x=(i-1)*10,y=0,z=0,distance=(i-1)*10,width=12,length=10};track.ai_path[i]={lane=0} end
for i=0,20 do
    local wet=i/20
    local w={enabled=true,profile={ladder="rain"},road_wetness=wet,snow_amount=0,snow_packed=0,rain_intensity=0,snow_intensity=0,wet_cap=wet,snow_cap=0,cloud_amount=.2,warm=0,gameplay=gameplay.new()}
    local z=lines.build(track,w,{})
    for _,sec in ipairs(z.sec) do sec.wet[1],sec.wet[2]=wet,wet end
    local kart={track_node=10,track_distance=100,track_lateral=0,grounded=true,speed=20}
    local local_table=lines.gameplay(z,w,track,kart,lines.scratch())
    gameplay.update(w)
    check(math.abs(local_table.grip-w.gameplay.grip)<1e-12 and math.abs(local_table.brake-w.gameplay.brake)<1e-12 and local_table.dry==w.gameplay.dry,"the local table is the global table at equal water: "..wet)
end

-- A whole race of weather, no karts: the manager and the local surface at 60 Hz with a pack on the racing line.
local PACK,GAP=12,1.5
local function race(id,opts,tail)
    local entry=catalog.track(id)
    local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
    local session=runtime.new(world,entry.runtime,harness.environment(entry.runtime),{difficulty="headliner",seed=731,weather=opts})
    local w,z,t=session.weather,session.surface,session.track
    local lap=weather.lap_seconds(t)
    local race_seconds=lap*opts.laps
    local changes={}
    events.on(session.bus,"weather_change",function(d) changes[#changes+1]={t=session.t or 0,from=d.from,to=d.to} end)
    local pick
    for i,sec in ipairs(z.sec) do if sec.roof==0 and not sec.spot and i>z.count*.3 then pick=i;break end end
    local distance=((pick-.5)/z.count)*z.length
    local node=lines.node_at(t,distance)
    local lane=t.ai_path[node] and t.ai_path[node].lane or 0
    local half=math.max(.8,S.band*(t.points[node].width or t.width)*.5)
    local on={track_node=node,track_distance=distance,track_lateral=lane,grounded=true,speed=25}
    local beside={track_node=node,track_distance=distance,track_lateral=lane+2.3*half,grounded=true,speed=25}
    local s_on,s_side=lines.scratch(),lines.scratch()
    local pack={}
    for i=1,PACK do pack[i]={grounded=true,speed=25,track_lateral=0} end
    local out={changes=changes,keys=w.timeline.keyframes,race_seconds=race_seconds,rows={},step=0,second=0,wetter_dry=0,reach={},w=w}
    local ring,last,last_line={},nil,nil
    local next_key,peak,rain_end=2,0,nil
    local speed=z.length/lap
    for tick=1,math.floor((race_seconds+(tail or 0))*60) do
        local now=tick*DT
        session.t=now
        weather.step(w,DT,math.min(1,now/race_seconds))
        for i=1,PACK do
            local d=(now*speed-(i-1)*GAP*speed)%z.length
            local n=lines.node_at(t,d)
            local k=pack[i]
            k.track_node,k.track_distance,k.track_lateral=n,d,t.ai_path[n] and t.ai_path[n].lane or 0
            lines.touch(z,t,k,DT)
        end
        lines.step(z,w,DT)
        local g_on=lines.gameplay(z,w,t,on,s_on).grip
        local g_side=lines.gameplay(z,w,t,beside,s_side).grip
        if last then out.step=math.max(out.step,math.abs(g_on-last[1]),math.abs(g_side-last[2])) end
        last={g_on,g_side}
        ring[tick%61]={g_on,g_side}
        if tick>61 then local old=ring[(tick+1)%61];out.second=math.max(out.second,math.abs(g_on-old[1]),math.abs(g_side-old[2])) end
        local sec=z.sec[pick]
        if last_line and w.rain_intensity<.001 and sec.wet[1]>last_line+1e-9 then out.wetter_dry=out.wetter_dry+1 end
        last_line=sec.wet[1]
        while w.timeline.keyframes[next_key] do
            local key=w.timeline.keyframes[next_key]
            local kt=key.progress*race_seconds
            local following=w.timeline.keyframes[next_key+1]
            if w.current_state==key.state and now>=kt then out.reach[#out.reach+1]={state=key.state,lag=now-kt};next_key=next_key+1
            elseif following and now>=following.progress*race_seconds then out.reach[#out.reach+1]={state=key.state};next_key=next_key+1
            else break end
        end
        if w.rain_intensity>peak then peak=w.rain_intensity end
        if peak>0 and not rain_end and w.rain_intensity<.02 and peak>.05 and now>60 then rain_end=now end
        if tick%60==0 then
            local line_word,side_word=lines.words(z,distance)
            local note=hud_words.describe({},w).road
            if line_word~=side_word then note="x" elseif line_word=="ICE" then note="x" end        -- a differing pair is named in full; only equal words use the sky's note
            out.rows[#out.rows+1]={t=now,line=sec.wet[1],side=sec.wet[2],lw=line_word,sw=side_word,note=note,rain=w.rain_intensity,
                dry_on=tyres.scale(tyres.new("dry"),s_on.gameplay),wet_on=tyres.scale(tyres.new("wet"),s_on.gameplay),dry_side=tyres.scale(tyres.new("dry"),s_side.gameplay),wet_side=tyres.scale(tyres.new("wet"),s_side.gameplay),
                g_on=g_on,g_side=g_side}
        end
    end
    out.rain_end=rain_end
    return out
end
local function after(rows,from,pick) for _,row in ipairs(rows) do if row.t>=from and pick(row) then return row.t-from end end end

local cases={{"machine_reign","clearing_rain",5},{"iron_chorus","light_shower",5},{"machine_reign","rain_front",6}}
local first
for index,c in ipairs(cases) do
    local r=race(c[1],{seed=c[3],scenario=c[2],laps=5},index==1 and 900 or 0)
    local label=c[1].." "..c[2].." seed "..c[3]
    -- 3. one event per keyframe, none late, none overtaken
    check(#r.changes==#r.keys-1,label..": one weather_change per keyframe, no double event ("..#r.changes.." events, "..(#r.keys-1).." keyframes)")
    for i,e in ipairs(r.changes) do
        check(e.from~=e.to,label..": an event changes the state")
        if i>1 then check(e.t-r.changes[i-1].t>=10,label..": two events are never closer than 10 s") end
    end
    for _,rr in ipairs(r.reach) do check(rr.lag and rr.lag<=12,label..": the state of a keyframe shows within 12 s ("..rr.state.." "..tostring(rr.lag)..")") end
    -- 4. no step in the grip, drying is monotone
    check(r.step<.003,string.format("%s: no step in the grip, the largest per tick is %.5f",label,r.step))
    check(r.second<.012,string.format("%s: the grip moves by at most %.4f in a second",label,r.second))
    check(r.wetter_dry==0,label..": the line is never wetter while it does not rain")
    -- 5. the display and the grip say the same: no "wet road" note over a dry road, no silence over a damp one
    local lie,mute=0,0
    for _,row in ipairs(r.rows) do
        if row.note~="x" then
            if row.note~="" and row.lw=="DRY" and row.sw=="DRY" then lie=lie+1 end
            if row.note=="" and (row.lw~="DRY" or row.sw~="DRY") then mute=mute+1 end
        end
    end
    check(lie==0 and mute==0,label..": the road note never contradicts the road words ("..lie.." wet over dry, "..mute.." silent over damp)")
    if index==1 then first=r end
end

-- 6. the line dries before the side, and it dries for a reason: after the rain ends the line is under 0.25 first, the side later, and the dry set takes over on the line before it does beside it
local r=first
check(r.rain_end,"the first case rains and stops")
local line_damp=after(r.rows,r.rain_end,function(row) return row.line<.25 end)
local side_damp=after(r.rows,r.rain_end,function(row) return row.side<.25 end)
check(line_damp and side_damp and line_damp<side_damp,"the line is no longer damp before the side is ("..tostring(line_damp).." s against "..tostring(side_damp).." s)")
check(side_damp>=60,"and the side takes a minute or more: the drying is no step ("..tostring(side_damp).." s)")
local flip_on=after(r.rows,r.rain_end,function(row) return row.dry_on>=row.wet_on end)
local flip_side=after(r.rows,r.rain_end,function(row) return row.dry_side>=row.wet_side end)
check(flip_on and flip_side and flip_on<flip_side,"the dry set is as good as the rain set on the line before it is beside it ("..tostring(flip_on).." s against "..tostring(flip_side).." s)")
local last=r.rows[#r.rows]
check(last.line==0 and last.side==0 and last.lw=="DRY" and last.sw=="DRY" and last.note=="","the road is dry again at the end of the tail")

-- 7. a compound is better where it fits: the dry set on a nearly dry road, the rain set on a wet one, the crossover between 0.4 and 0.6 of water; the frost set is never the best on rain
local cross
for i=0,100 do
    local wet=i/100
    local w={road_wetness=wet,snow_amount=0,snow_packed=0,rain_intensity=0,snow_intensity=0,gameplay=gameplay.new()}
    gameplay.update(w)
    local d,wt,sn=tyres.scale(tyres.new("dry"),w.gameplay),tyres.scale(tyres.new("wet"),w.gameplay),tyres.scale(tyres.new("snow"),w.gameplay)
    if not cross and wt>d then cross=wet end
    check(sn<=math.max(d,wt)+1e-12,"the frost set is never the best set on a rain road: "..wet)
    if wet<=.3 then check(d>wt,"the dry set beats the rain set on a nearly dry road: "..wet) end
    if wet>=.7 and wet<=.9 then check(wt>d,"the rain set beats the dry set on a wet road: "..wet) end
end
check(cross and cross>=.4 and cross<=.6,"the rain set first beats the dry set between 0.4 and 0.6 of water: "..tostring(cross))

-- 8. the same options give the same weather (a restart), another seed another weather; the weather has no hold on the input
local a=race("machine_reign",{seed=5,scenario="rain_front",laps=3},0)
local b=race("machine_reign",{seed=5,scenario="rain_front",laps=3},0)
local equal=#a.rows==#b.rows
for i,x in ipairs(a.rows) do local y=b.rows[i];if not y or x.line~=y.line or x.side~=y.side or x.g_on~=y.g_on then equal=false end end
check(equal and #a.changes==#b.changes,"the same options, the same weather, sample for sample")
local c=race("machine_reign",{seed=6,scenario="rain_front",laps=3},0)
check(#c.keys~=#a.keys or c.keys[3].progress~=a.keys[3].progress,"another weather seed, another weather")
local names={"atmosphere","debug","gameplay","ladder","lines","manager","profile","puddles","response","rng","scenario","shelter","surface","timeline"}
for _,name in ipairs(names) do
    local text=read("game/core/weather/"..name..".lua"):gsub("%-%-[^\n]*","")
    for _,token in ipairs({"input","device","gamepad","keyboard","participant","player_slot","controller"}) do
        check(not text:find(token,1,true),"weather/"..name..".lua mentions no "..token)
    end
end
for _,name in ipairs({"manager","service","advisor","damage","tyres"}) do
    local fh=io.open("game/core/pit/"..name..".lua","rb")
    if fh then
        local text=fh:read("*a");fh:close()
        check(not text:find("session.weather%s*=") and not text:find("weather.step",1,true),"game/core/pit/"..name..".lua does not set or step the weather")
    end
end
print(string.format("WET LINE PASS: %d assertions",count))
