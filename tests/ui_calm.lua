-- REDUCED STAGE FLASHES and REDUCED MOTION reach the screens that animate by themselves (UI sprint 2, package 17).
-- The reduction contract of the shell: no full-screen flash, no beat pulse, no slide, no wobble, no glide of the focus halo.
-- Pure Lua over a recording fake of `gui`: every screen module here derives its values from a clock, so a plain host can sample them.
hash=hash or function(v) return v end
local calls
local function reset() calls={pos={},color={},size={},scale={}} end
reset()
local function series(map,node) local s=map[node];if not s then s={};map[node]=s end;return s end
gui=setmetatable({PIVOT_W=1,PIVOT_E=2,TYPE_TEXT=3},{__index=function(_,name)
    if name=="set_position" then return function(node,v) local s=series(calls.pos,node);s[#s+1]={v.x,v.y} end end
    if name=="set_color" then return function(node,v) local s=series(calls.color,node);s[#s+1]=v.w end end
    if name=="set_size" then return function(node,v) local s=series(calls.size,node);s[#s+1]=v.y end end
    if name=="set_scale" then return function(node,v) local s=series(calls.scale,node);s[#s+1]=v.x end end
    return function() return {} end
end})
vmath={vector3=function(x,y,z) return {x=x,y=y,z=z} end,vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end}
local motion=require "game.ui.common.motion"
local schema=require "game.core.preferences.schema"
local runtime=require "game.core.preferences.runtime"
local timeline=require "game.ui.intro.timeline"
local genres=require "game.ui.intro.genres"
local hero=require "game.ui.results.hero"
local banner=require "game.ui.results.banner"
local field=require "game.ui.results.field"
local panels=require "game.ui.results.panels"
local upnext=require "game.ui.results.upnext"
local controls=require "game.ui.common.controls"
local content=require "game.ui.credits.content"
local n=0
local function check(c,msg) n=n+1;assert(c,msg) end
local function profile(flashes,reduced)
    local p={}
    schema.set(p,"accessibility.reduced_flashing",flashes);schema.set(p,"accessibility.reduced_motion",reduced)
    runtime.use(p);motion.set_reduced(reduced)
end
-- Number of times a sampled value turns round: 0 or 1 for an envelope, many for a beat.
local function turns(values)
    local count,last=0,nil
    for i=2,#values do
        local d=values[i]-values[i-1]
        if math.abs(d)>1e-9 then
            if last and (d>0)~=(last>0) then count=count+1 end
            last=d
        end
    end
    return count
end
local function range(a,b,step) local out={};for x=a,b,step do out[#out+1]=x end return out end
-- The samples taken at e0..e1 of a series recorded every .01 s from e=0: the stretch where the reward envelope only decays.
local function slice(s,e0,e1) local out={};for i=math.floor(e0*100+.5)+1,math.floor(e1*100+.5)+1 do out[#out+1]=s[i] end return out end

-- The two options stay apart: calm.flashes() = REDUCED STAGE FLASHES, calm.motion() = REDUCED MOTION, calm() = either one.
local calm_module=require "game.ui.common.calm"
for _,mode in ipairs({{false,false,false,false,false},{true,false,true,false,true},{false,true,false,true,true},{true,true,true,true,true}}) do
    profile(mode[1],mode[2])
    check(calm_module.flashes()==mode[3] and calm_module.motion()==mode[4] and calm_module()==mode[5],
        "flashes="..tostring(mode[1]).." motion="..tostring(mode[2]).." reads as "..tostring(calm_module.flashes())..", "..tostring(calm_module.motion())..", either "..tostring(calm_module()))
end

-- Intro: the full-screen flash is a brightness change (REDUCED STAGE FLASHES); the light sweep and the logo slam move (REDUCED MOTION, and the sweep also lights: either).
local function intro_light(flashes,reduced)
    profile(flashes,reduced)
    local flash,sweep=0,0
    for _,t in ipairs(range(0,timeline.TOTAL,.01)) do
        local s=timeline.sample(t,calm_module.flashes());flash=math.max(flash,s.flash);if s.sweep then sweep=sweep+1 end
    end
    local slam=timeline.sample(timeline.LOGO_AT+.01,calm_module.flashes()).logo_scale
    return flash,sweep,slam
end
local flash,sweep,slam=intro_light(false,false)
check(flash>.3 and sweep>10 and slam>1.3,"without a reduction the intro keeps its flash, sweep and slam")
flash,sweep,slam=intro_light(true,false)
check(flash==0 and sweep==0,"REDUCED STAGE FLASHES: no flash and no sweep")
check(slam>1.3,"REDUCED STAGE FLASHES alone keeps the slam of the logo (it is movement)")
flash,sweep,slam=intro_light(false,true)
check(flash>.3,"REDUCED MOTION alone keeps the flash (it is a brightness change; REDUCED STAGE FLASHES owns it)")
check(sweep==0 and slam<=1.0001,"REDUCED MOTION: no sweep and no slam")
flash,sweep,slam=intro_light(true,true)
check(flash==0 and sweep==0 and slam<=1.0001,"both options: nothing")
-- REDUCED MOTION also removes the kick of the logo and the sideways entry of the genre label; REDUCED STAGE FLASHES leaves them.
profile(false,true)
for _,t in ipairs(range(timeline.LOGO_AT,timeline.LOGO_AT+1,.01)) do check(timeline.sample(t,false).logo_kick==0,"no logo kick") end
for _,def in ipairs(genres.list) do
    for _,lt in ipairs(range(0,.95,.01)) do
        local dx,dy,scale=genres.label(def,lt);check(dx==0 and dy==0 and math.abs(scale-1)<1e-9,def.name.." label stays in place at "..lt)
    end
end
profile(true,false)
check(genres.label(genres.list[1],0)~=0,"REDUCED STAGE FLASHES leaves the label's sideways entry")
profile(false,false)
local dx=genres.label(genres.list[1],0);check(dx~=0,"unreduced label still enters from the side")

-- Results: the waveform and the trophy shine hold one level when calm; a beat remains for everyone else.
local function hero_run(calm,flashes)
    reset()
    local P={calm=calm,flashes=flashes,accent={1,1,1,1},wave_accent={1,1,1},tone={1,1,1,1},bars={},pos={},pos_scale={x=1,y=1},pos_w=100,line={},kicker={},
        tg={},glow={},shine={},label={},bg={}}
    for i=1,36 do P.bars[i]={base=60,node={}} end
    local tl={position={.3,.9},trophy={.5,1.1},badges={.9,1.4},stats={.9,1.4}}
    for _,e in ipairs(range(0,3,.01)) do hero.update(P,e,tl) end
    return P
end
local P=hero_run(false,false)
check(turns(slice(calls.color[P.shine],.6,1.4))>=3,"the shine beats while the finish is revealed")
check(turns(slice(calls.size[P.bars[7].node],1.0,1.7))>=3,"the waveform beats while the finish is revealed")
P=hero_run(true,true)
check(turns(slice(calls.color[P.shine],.6,1.4))==0,"the calm shine only fades after the reward")
check(turns(slice(calls.size[P.bars[7].node],1.0,1.7))==0,"the calm waveform only settles after the reward")
P=hero_run(true,false)   -- REDUCED MOTION alone: the bars (movement) settle, the shine (brightness) still beats
check(turns(slice(calls.size[P.bars[7].node],1.0,1.7))==0 and turns(slice(calls.color[P.shine],.6,1.4))>=3,"REDUCED MOTION stills the bars, not the shine")
P=hero_run(false,true)   -- the shine holds with REDUCED STAGE FLASHES; the bars are stilled by calm() (either option), which is off in this call
check(turns(slice(calls.color[P.shine],.6,1.4))==0,"REDUCED STAGE FLASHES stills the shine")
local function banner_run(calm)
    reset()
    local P={kind="world",strong=true,h=100,calm=calm,tone={1,1,1,1},bars={},glow={},g={}}
    for i=1,16 do P.bars[i]={base=20,node={}} end
    local tl={banner={.2,.8}}
    for _,e in ipairs(range(0,3,.01)) do banner.update(P,e,tl) end
    return P
end
P=banner_run(false);check(turns(slice(calls.size[P.bars[3].node],.3,1.3))>=3,"the banner bars beat")
P=banner_run(true);check(turns(slice(calls.size[P.bars[3].node],.3,1.3))==0,"the calm banner bars only settle")

-- Slides: with REDUCED MOTION no layer is ever displaced; unreduced they do slide in.
local function slide(update,reduced)
    reset();profile(false,reduced)
    local tl={field={0,1},stats={0,1},fans={0,1},track={0,1}}
    local P={head={},rows={{},{},{}},sg={},fans={},track={}}
    for _,e in ipairs(range(0,2,.02)) do
        if update=="field" then field.update(P,e,tl)
        elseif update=="panels" then panels.update(P,e,tl)
        else upnext.update(P,{},e,tl) end
    end
    local far=0
    for _,s in pairs(calls.pos) do for _,p in ipairs(s) do far=math.max(far,math.abs(p[1]),math.abs(p[2])) end end
    return far
end
for _,name in ipairs({"field","panels","upnext"}) do
    check(slide(name,false)>5,name.." slides in without the option")
    check(slide(name,true)==0,name.." does not slide with REDUCED MOTION")
end

-- The focus halo of the shell buttons: it breathes (REDUCED STAGE FLASHES holds it) and glides (REDUCED MOTION makes it jump).
local function cursor(reduced,flashes)
    reset();profile(flashes,reduced)
    local c={node={},a={1,1,1},x=0,y=0,w=10,h=10,ready=false}
    local first={bx=100,by=100,bw=200,bh=40};local second={bx=700,by=500,bw=200,bh=40}
    controls.cursor_update(c,first,.016,0,1)
    controls.cursor_update(c,second,.016,.5,1)
    return c,series(calls.color,c.node)
end
local c,alphas=cursor(false,false)
check(c.x<700+100-1 and c.x>200,"the halo glides towards the new button (x="..c.x..")")
check(math.abs(alphas[1]-alphas[2])>1e-6,"the halo breathes for everyone else")
c,alphas=cursor(true,false);check(c.x==800 and c.y==500,"REDUCED MOTION: the halo jumps to the focused button")
check(math.abs(alphas[1]-alphas[2])>1e-6,"REDUCED MOTION alone leaves the breathing (a brightness change)")
c,alphas=cursor(false,true)
check(math.abs(alphas[1]-alphas[2])<1e-9,"REDUCED STAGE FLASHES: the halo does not breathe")
check(c.x<800-1,"REDUCED STAGE FLASHES alone leaves the glide (movement)")
profile(false,false)

-- Backdrop equalizer: stands still when calm.
local function eq(flashes,reduced)
    reset();profile(flashes,reduced or false)
    local v={eq={{node={},h=30},{node={},h=40},{node={},h=20}}}
    for _,t in ipairs(range(0,9,.1)) do controls.eq_update(v,t) end
    return v
end
for _,mode in ipairs({{true,false},{false,true},{true,true}}) do
    local v=eq(mode[1],mode[2]);for _,bar in ipairs(v.eq) do check(turns(calls.size[bar.node])==0,"either option: the backdrop bars never change height") end
end
local v=eq(false,false);check(turns(calls.size[v.eq[2].node])>=3,"the backdrop bars move for everyone else")

-- Race HUD: the wrong-way warning pulses its alpha at 2.5 Hz; the word, its symbol and its place carry the warning, so calm holds it steady.
local callouts=require "game.ui.hud.callouts"
local function wrong_way(flashes,reduced)
    profile(flashes,reduced or false)
    local q=callouts.new()
    callouts.push(q,{kind="wrong_way",priority=65,sticky=true,pulse=2.5,title="WRONG WAY",tag="TURN AROUND"})
    local alpha={}
    for _=1,200 do callouts.step(q,.01);alpha[#alpha+1]=callouts.view(q).main.alpha end
    return alpha
end
check(turns(slice(wrong_way(false),.5,1.9))>=4,"the wrong-way warning pulses for everyone else")
check(turns(slice(wrong_way(true),.5,1.9))==0,"REDUCED STAGE FLASHES: the wrong-way warning holds a steady alpha")
check(wrong_way(true)[150]>.99,"the calm warning is fully visible, not dimmed to its low point")
check(turns(slice(wrong_way(false,true),.5,1.9))>=4,"the pulse of a warning is a brightness change: REDUCED MOTION leaves it")

-- REDUCED BRIGHT EFFECTS reaches the light of every menu screen (it was wired into Credits alone): half the haze, beams, dust and arcs.
local ambience=require "game.ui.main_menu.ambience"
local title_ambience=require "game.ui.title.ambience"
local function light(module,bright,build)
    reset();profile(false,false)
    local p={};schema.set(p,"accessibility.reduced_brightness",bright);runtime.use(p)
    local function nodes(count) local t={};for i=1,count do t[i]={} end return t end
    local self={f={x0=0,x1=1280,y0=0,y1=720,vw=1280,vh=720},amb=build(nodes),carry={}}
    module.update(self,10,1)
    local sum=0;for _,s in pairs(calls.color) do sum=sum+s[#s] end
    return sum
end
local menu=function(nodes) return {haze=nodes(3),beams=nodes(5),dust=nodes(16),arcs=nodes(3)} end
local full,soft=light(ambience,false,menu),light(ambience,true,menu)
check(full>0 and math.abs(soft/full-.5)<1e-6,string.format("the menu light is halved with REDUCED BRIGHT EFFECTS (%.3f -> %.3f)",full,soft))
check(math.abs(light(ambience,true,menu)-.5*light(ambience,false,menu))<1e-6,"the same on a second pass")
profile(false,false)

-- Credits: a notice file that cannot be loaded must not raise; the reader says so and names the file.
profile(false,false)
sys={load_resource=function() return nil,"missing" end}
local screen={measure=function(text,size) return #text*size*.5 end}
local lines
check(pcall(function() lines=content.legal_lines(screen,"assets/licenses/gone.txt") end),"a missing notice does not raise")
check(#lines>=2 and lines[1]:find("COULD NOT BE LOADED",1,true),"the reader says the notice could not be loaded")
check(table.concat(lines,"\n"):find("gone.txt",1,true),"the reader names the missing file")
sys={load_resource=function() return "first line\n\nthird line","" end}
lines=content.legal_lines(screen,"x.txt");check(lines[1]=="first line" and lines[2]=="" and lines[3]=="third line","a present notice keeps its line order")
lines=content.detail_lines(screen,{name="Broken"})
check(#lines>=4,"an entry without creator, use, license or sources still reads")
for _,line in ipairs(lines) do check(type(line)=="string","every reader line is text") end
profile(false,false)
print("UI CALM PASS: "..n.." reduction assertions (intro flash/sweep/slam, results beat, slides, focus halo, backdrop bars, credits notice)")
