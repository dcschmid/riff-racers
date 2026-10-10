-- Rendering 2.0 quality presets and the AUTO controller: pure logic, synthetic frame times.
local presets=require "game.render.quality_presets"
local quality=require "game.render.quality"
local auto=require "game.render.auto_quality"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end

-- 1. Presets: complete, ordered, matching the documented direction.
local order=presets.ORDER
check(#order==5 and order[1]=="PERFORMANCE" and order[5]=="ULTRA","five fixed tiers")
local keys={}
for k in pairs(presets.tiers.HIGH) do keys[#keys+1]=k end
for _,name in ipairs(order) do
    for _,k in ipairs(keys) do check(presets.tiers[name][k]~=nil,name.." defines "..k) end
end
local previous
for _,name in ipairs(order) do
    local p=presets.tiers[name]
    if previous then
        for _,k in ipairs({"render_scale","dyn_min","shadow_distance","lights","particles","crowd","crowd_rate","bloom","atmosphere","msaa"}) do
            check(p[k]>=previous[k],name.." does not drop "..k)
        end
    end
    check(p.dyn_min<=p.render_scale and p.render_scale<=1,name.." dynamic range is inside the scale")
    previous=p
end
check(presets.tiers.PERFORMANCE.render_scale==.70 and presets.tiers.LOW.render_scale==.80 and presets.tiers.MEDIUM.render_scale==.90
    and presets.tiers.HIGH.render_scale==1 and presets.tiers.ULTRA.render_scale==1,"render scale direction")
check(presets.tiers.PERFORMANCE.crowd<=.4 and presets.tiers.HIGH.crowd==1 and presets.tiers.ULTRA.crowd_rate>presets.tiers.HIGH.crowd_rate,"crowd density direction")

-- 2. Resolved state.
quality.configure({quality="AUTO",dynamic_resolution="AUTO",render_scale=0,auto_tier="MEDIUM"})
check(quality.auto() and quality.base_tier()=="MEDIUM" and quality.current().render_scale==.90,"AUTO starts on its learned tier")
check(quality.max_pressure()==3+presets.PRESSURE_STEPS,"MEDIUM: three resolution steps (.90 .85 .80 .75) plus the effect steps")
local scales={}
for level=0,quality.max_pressure() do quality.set_pressure(level);scales[#scales+1]=quality.current().render_scale end
check(scales[1]==.90 and scales[4]==.75 and scales[#scales]==.75,"resolution is shed first and bottoms out at the dynamic minimum")
quality.set_pressure(4);check(quality.current().particles<presets.tiers.MEDIUM.particles,"distant particles follow resolution")
quality.set_pressure(5);check(quality.current().shadow_distance<presets.tiers.MEDIUM.shadow_distance,"then shadow distance")
quality.set_pressure(6);check(quality.current().lights==3,"then the light budget")
quality.set_pressure(7);check(quality.current().crowd_rate<presets.tiers.MEDIUM.crowd_rate,"then crowd update rate")
quality.set_pressure(8);check(quality.current().prop_distance<presets.tiers.MEDIUM.prop_distance,"then distant scenery")
check(presets.tiers.MEDIUM.lights==4 and presets.tiers.MEDIUM.particles==.70,"adaptation never mutates the preset table")
quality.configure({quality="HIGH",dynamic_resolution="OFF",render_scale=0})
check(quality.max_pressure()==0 and quality.current().render_scale==1 and not quality.auto(),"a fixed tier with dynamic resolution OFF never adapts")
quality.configure({quality="ULTRA",dynamic_resolution="AUTO"})
check(quality.max_pressure()==2 and quality.current().render_scale==1,"a fixed tier with dynamic resolution AUTO only moves resolution (.90 minimum)")
quality.configure({quality="LOW",dynamic_resolution="OFF",render_scale=75})
check(quality.current().render_scale==.75 and quality.current().dyn_min<.75,"an explicit render scale overrides the preset")
quality.configure({quality="bogus",auto_tier="ULTRA"})
check(quality.setting()=="AUTO" and quality.base_tier()=="HIGH","unknown values fall back; AUTO never selects ULTRA")
check(quality.set("low")=="LOW" and quality.set("invalid")=="HIGH" and quality.set("auto")=="AUTO","legacy fixed-tier setter keeps its contract")

-- A desktop that shows fewer pixels than the window has (RandR scaling 1.6): presets follow the real raster, an explicit scale does not.
quality.configure({quality="HIGH",dynamic_resolution="OFF",render_scale=0})
quality.set_render_cap(.625);check(math.abs(quality.current().render_scale-.625)<1e-6,"preset 3D scale follows the display raster")
quality.configure({quality="MEDIUM",dynamic_resolution="AUTO",render_scale=0});check(math.abs(quality.current().render_scale-.5625)<1e-6 and quality.current().render_scale>=.3,"every tier is scaled by the cap")
quality.configure({quality="HIGH",dynamic_resolution="OFF",render_scale=100});check(quality.current().render_scale==1,"an explicit render scale ignores the cap")
quality.set_render_cap(1);quality.configure({quality="HIGH",dynamic_resolution="OFF",render_scale=0});check(quality.current().render_scale==1 and quality.render_cap()==1,"cap 1 changes nothing")
-- 3. AUTO controller on synthetic frame sequences.
local function new_controller(tier,opts)
    quality.configure({quality="AUTO",dynamic_resolution=(opts and opts.dynamic) or "AUTO",auto_tier=tier or "MEDIUM"})
    return auto.new(quality)
end
local function run(s,seconds,frame,keep_stable)
    local t,events=0,{}
    while t<seconds do
        local dt=type(frame)=="function" and frame(t,s) or frame
        local event=auto.sample(s,dt);t=t+dt
        if event and (event.kind~="stable" or keep_stable) then events[#events+1]=event end
    end
    return events
end
-- Flawless frames: no shedding; AUTO may only try one tier upward after 45 s, then stays.
local s=new_controller("MEDIUM");local events=run(s,200,1/60)
check(#events==1 and events[1].kind=="tier" and events[1].to=="HIGH" and quality.pressure()==0,"flawless frames earn exactly one slow upgrade")
-- A single hitch and a short burst are ignored.
s=new_controller("MEDIUM");local n=0
events=run(s,60,function(t) n=n+1;if n==500 then return .12 end;if t>20 and t<20.5 then return 1/30 end;return 1/60 end)
check(#events==0 or (#events==1 and events[1].kind=="tier"),"hitch and half-second burst do not lower quality")
check(quality.pressure()==0,"no pressure from a hitch")
-- Sustained overload: resolution first, one step at a time, then the effect steps, then the tier.
s=new_controller("HIGH");events=run(s,300,1/30)
check(#events>=2 and events[1].kind=="pressure" and events[1].to==1,"first reaction is a single pressure step")
local last=0
for _,e in ipairs(events) do if e.kind=="pressure" then check(e.to==e.from+1,"one step at a time") end end
local dropped=false
for _,e in ipairs(events) do if e.kind=="tier" and e.to=="MEDIUM" then dropped=true end end
check(dropped and quality.base_tier()~="HIGH","a tier is dropped only after maximum pressure keeps failing")
-- No oscillation: a GPU whose cost follows resolution, with V-Sync quantisation.
local function gpu(cost60)
    return function(_,state)
        local p=quality.current()
        local ms=cost60*(p.render_scale^2)*(1-.04*math.min(quality.pressure(),8))
        local frame=1/60
        if ms>16.67 then frame=math.ceil(ms/16.67)/60 end
        return frame+((state.clock*977)%1)*.0004
    end
end
for _,cost in ipairs({14,19,24,30,40}) do
    s=new_controller("MEDIUM");events=run(s,900,gpu(cost))
    local reversals,direction=0,0
    for _,e in ipairs(events) do
        local d=((e.kind=="pressure" and e.to>e.from) or (e.kind=="tier" and quality.tier_index(e.to)>quality.tier_index(e.from))) and 1 or -1
        if direction~=0 and d~=direction then reversals=reversals+1 end
        direction=d
    end
    local limit=cost>=40 and 26 or 12 -- the 40 ms device walks down the whole ladder once: many steps, no reversals
    check(#events<=limit,"cost "..cost..": at most "..limit.." quality changes in 15 minutes, got "..#events)
    check(reversals<=8,"cost "..cost..": at most 8 direction reversals, got "..reversals)
end
-- A device that never reaches the budget at all ends on the lowest tier.
s=new_controller("HIGH");run(s,1200,.4)
check(quality.base_tier()=="PERFORMANCE","a hopelessly slow device settles on PERFORMANCE")
-- The level AUTO ends on is only reported as stable after 90 s of racing at it, once per level (a short run never changes a profile).
s=new_controller("MEDIUM");events=run(s,60,1/60,true)
local stable=false;for _,e in ipairs(events) do if e.kind=="stable" then stable=true end end
check(not stable,"60 s of racing is too short to be remembered")
events=run(s,100,1/60,true)
local reports=0;for _,e in ipairs(events) do if e.kind=="stable" then reports=reports+1;check(e.tier=="MEDIUM" or e.tier=="HIGH","the stable event names the level") end end
check(reports>=1,"a level held for 90 s of racing is reported")
-- Menus and loading screens are not representative: nothing happens before begin()/warm-up completes.
s=new_controller("MEDIUM");auto.begin(s);events=run(s,3.5,1/20)
check(#events==0,"the warm-up window never judges")
auto.target(s,30);check(math.abs(s.budget-1/30)<1e-9,"a lower frame cap lowers the target")
print("GRAPHICS QUALITY PASS: "..count.." preset, adaptation and hysteresis assertions")
