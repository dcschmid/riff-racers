-- Sprint 6 G04: the contract every timed hazard of the five tracks keeps. Nothing here is a second hazard engine: the phases come from gimmicks.extent/stage,
-- the safe line from the real gimmicks.collide, the warning from the real scene module (environment/life.lua) running without any sound API.
--   warning  from the start of the telegraph until the hazard can first hurt     active  while it can hurt     cooldown  the rest, until the next telegraph
--   (a swinging bell has no telegraph: the bell itself is the warning, and the cooldown is the pause between two low passes)
-- HAZARD_TABLE=1 luajit -e 'package.path="./?.lua;"..package.path' tests/hazard_contract.lua   prints the phase and safe-line tables.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local MIN_WARNING,MIN_COOLDOWN,MIN_LINE,ROW_GAP,STEP=1.0,.5,1.0,40,1/60          -- s, s, m of kart-centre positions, m along the road, s
local shown={}          -- what the scene module did to each object: shown[id][property]
local function record(id,property,value) shown[id]=shown[id] or {};shown[id][property]=value end
local function quat(a) return setmetatable({a=a or 0},{__mul=function(x,y) return quat(x.a+y.a) end}) end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
vmath={vector3=vec,vector4=vec,quat=quat,quat_rotation_x=quat,quat_rotation_y=quat,quat_rotation_z=quat}
go={get=function() return 0 end,set=function(url,property,v) record(url,property,v) end,set_position=function(v,id) record(id,'position',v) end,
    set_scale=function(v,id) record(id,'scale',v) end,set_rotation=function(v,id) record(id,'rotation',v) end,set_parent=function() end,animate=function() end,cancel_animations=function() end}
msg={url=function(_,id) return 'model:'..id end}
local made=0
factory={create=function() made=made+1;return made end}
particlefx={play=function() end,stop=function() end,set_constant=function() end}
sys={get_config_string=function(_,default) return default end,get_engine_info=function() return {is_debug=true} end}
package.loaded['game.render.quality']={current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,crowd=1,crowd_rate=60,deco=1,storm=1} end}
local gimmicks=require 'game.core.track.gimmicks'
local events=require 'game.core.audio.events'
local tuning=require 'game.core.kart.tuning'
local query=require 'game.core.track.query'
local life=require 'game.core.environment.life'
local TRACKS={{'iron_chorus','game.worlds.metal.'},{'razorline_riot','game.worlds.metal.razorline_riot.'},{'cathedral_of_ash','game.worlds.metal.cathedral_of_ash.'},
    {'machine_reign','game.worlds.metal.machine_reign.'},{'frostfire_run','game.worlds.metal.frostfire_run.'}}

local function phases(h)
    if h.kind=='swing' then
        local low=0
        for t=0,h.period-1e-9,STEP/4 do if gimmicks.extent(h,t)>0 then low=low+STEP/4 end end
        return {warning=0,active=low/2,cooldown=(h.period-low)/2,period=h.period}
    end
    local start=h.period-h.telegraph-h.strike-h.extended-h.retract+(h.offset or 0)          -- the telegraph begins here
    local warning,active
    for i=0,math.floor(h.period*240) do
        if gimmicks.extent(h,start+i/240)>0 then warning=warning or i/240;active=(active or 0)+1/240 end
    end
    return {warning=warning or 0,active=active or 0,cooldown=h.period-(warning or 0)-(active or 0),period=h.period,start=start}
end

-- Which warnings the scene shows for a non-swing hazard between the quiet moment before its telegraph and the last frame before it can hurt.
local function signals(track,entries,h,p)
    local parts={}
    for _,e in ipairs(entries) do if e.environment_animation and e.environment_animation.hazard==h.id then parts[#parts+1]=e end end
    shown={}
    local state=life.new(parts,vec(0,0,0,1),nil,{})
    local node=track.points[h.node]
    local session={track=track,race={paused=false,phase='racing',elapsed=20,drivers={{laps=0,finished=false,position=1}}},humans={{entrant_id=1}},
        karts={{x=node.x,z=node.z,y=node.y or 0,remix_time=0,grounded=true}},clock={time=0},world={environment={section_energy={},solo_energy={}},music={bpm=148}},section='chorus'}
    local function look(t)
        session.clock.time=t;life.step(state,session,STEP)
        local seen={}
        for i,item in ipairs(state.objects) do
            local own,model=shown[item.id] or {},shown[item.model] or {}
            local s,v=own.scale,own.position
            seen[i]={tint=model.tint and model.tint.x,size=type(s)=='table' and math.max(s.x,s.y,s.z) or s,x=v and v.x,y=v and v.y,z=v and v.z,turn=own.rotation and own.rotation.a}
        end
        return seen
    end
    if h.kind=='swing' then
        local a,b,found=look(0),look(h.period/4),{}
        for i in ipairs(parts) do if a[i].turn~=b[i].turn then found.swinging=true end end
        return found
    end
    local quiet,late,found=look(p.start-.05),look(p.start+p.warning-STEP),{}
    for i,e in ipairs(parts) do
        local c,a,b=e.environment_animation,quiet[i],late[i]
        if c.lamp and a.tint and b.tint and b.tint>a.tint*4 then found.lamp=true
        elseif c.shadow and a.size and b.size and b.size>a.size*3 then found.shadow=true
        elseif (a.size~=b.size) or a.x~=b.x or a.y~=b.y or a.z~=b.z then found.motion=true end
    end
    return found
end

-- Hazards less than ROW_GAP metres apart along the road are one row: the driver has no room to change lanes between them.
local function rows(track)
    local sorted={}
    for _,h in ipairs(track.timed_hazards or {}) do sorted[#sorted+1]=h end
    table.sort(sorted,function(a,b) return a.node<b.node end)
    local out,last={}
    for _,h in ipairs(sorted) do
        if not last or track.points[h.node].distance-track.points[last.node].distance>ROW_GAP then out[#out+1]={} end
        table.insert(out[#out],h);last=h
    end
    return out
end

-- The widest strip of lateral positions that no hazard of the row ever hits, whatever the race clock says: a line that can be held without watching the warnings.
local function safe_line(track,row)
    local half=math.huge
    for _,h in ipairs(row) do half=math.min(half,(track.points[h.node].width or track.width)/2-tuning.radius) end
    local function hit(h,lateral)
        local node=track.points[h.node]
        local struck=false
        for t=0,h.period,STEP*2 do
            local forward=h.kind=='swing' and gimmicks.swing_state(h,t) or 0          -- the worst place along the road: under the bell, or in the middle of the footprint
            local k={x=node.x+math.sin(node.yaw)*forward+math.cos(node.yaw)*lateral,z=node.z+math.cos(node.yaw)*forward-math.sin(node.yaw)*lateral,
                y=(node.y or 0)+.28,vx=0,vz=0,speed=0,yaw=node.yaw,grounded=true}
            local session={karts={k},track={points=track.points,width=track.width,shoulder=track.shoulder,timed_hazards={h}},clock={time=t},hazard_hits={{}},bus=events.new()}
            events.on(session.bus,'hazard_hit',function() struck=true end)
            gimmicks.collide(session,1)
            if struck then return true end
        end
        return false
    end
    local best,run,from,line=0,0
    for i=0,math.floor(half*20) do
        local lateral=-half+i*.1
        local clear=true
        for _,h in ipairs(row) do if hit(h,lateral) then clear=false;break end end
        if not clear then run=0
        else
            if run==0 then from=lateral end
            run=run+.1
            if run>best then best,line=run,{from,lateral} end
        end
    end
    return best,line
end

local checks=0
local function violations(track,entries,out,table_out)
    local function expect(ok,who,rule) checks=checks+1;if not ok then out[#out+1]=who..':'..rule end end
    for _,h in ipairs(track.timed_hazards or {}) do
        local p=phases(h)
        local found=signals(track,entries,h,p)
        if h.kind=='swing' then expect(found.swinging,h.id,'bell does not move')
        else
            expect(p.warning>=MIN_WARNING,h.id,'warning too short')
            expect(found.lamp or found.shadow,h.id,'no lamp or shadow')
        end
        expect(p.active>0,h.id,'never active')
        expect(p.cooldown>=MIN_COOLDOWN,h.id,'cooldown too short')
        if table_out then
            local names={};for name in pairs(found) do names[#names+1]=name end;table.sort(names)
            table_out[#table_out+1]=string.format('| %s | %s | %.2f | %.2f | %.2f | %.2f | %s |',h.id,h.kind or 'piston',p.warning,p.active,p.cooldown,p.period,table.concat(names,', '))
        end
    end
    for _,row in ipairs(rows(track)) do
        local width,line=safe_line(track,row)
        local ids={};for _,h in ipairs(row) do ids[#ids+1]=h.id end
        expect(width>=MIN_LINE,ids[1],'no safe line')
        if table_out then table_out[#table_out+1]=string.format('ROW %s: safe %.1f m%s',table.concat(ids,' + '),width,line and string.format(' (lateral %.1f..%.1f)',line[1],line[2]) or '') end
    end
    return out
end

-- Open gap (G04 report), not an accepted design: the gargoyles warn only with a pilot flame that grows from 5 to 9 % of the jet. Remove the lines once fixed.
local KNOWN={'cathedral_of_ash/gargoyle_1:no lamp or shadow','cathedral_of_ash/gargoyle_2:no lamp or shadow'}
local found={}
for _,entry in ipairs(TRACKS) do
    local id,prefix=entry[1],entry[2]
    local track,table_out=require(prefix..'track'),os.getenv('HAZARD_TABLE') and {} or nil
    query.prepare(track)
    for _,v in ipairs(violations(track,require(prefix..'life'),{},table_out)) do found[#found+1]=id..'/'..v end
    if table_out then print('== '..id);print(table.concat(table_out,'\n')) end
end
table.sort(found)
assert(table.concat(found,'\n')==table.concat(KNOWN,'\n'),'hazard contract:\n'..table.concat(found,'\n'))

-- The indicators indicate: each broken copy of a real hazard is reported under its own name.
local track,entries=require 'game.worlds.metal.track',require 'game.worlds.metal.life'
local function broken(change,parts)
    local h={};for k,v in pairs(track.timed_hazards[1]) do h[k]=v end
    change(h)
    return table.concat(violations({points=track.points,width=track.width,shoulder=track.shoulder,timed_hazards={h}},parts or entries,{}),'\n')
end
local function reports(text,rule,label) checks=checks+1;assert(text:find(rule,1,true),label..' is not reported: '..text) end
reports(broken(function(h) h.telegraph=.3 end),'warning too short','a short telegraph')
reports(broken(function(h) h.period=h.telegraph+h.strike+h.extended+h.retract+.05 end),'cooldown too short','a hazard without pause')
reports(broken(function(h) h.reach=40 end),'no safe line','a hazard over the whole road')
reports(broken(function() end,{}),'no lamp or shadow','a hazard without any warning object')
print('HAZARD CONTRACT PASS: '..checks..' checks, '..#KNOWN..' known gaps')
