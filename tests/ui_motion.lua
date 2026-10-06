-- Intro/title presentation invariants. Pure Lua: easing, frame bounds, intro timeline, showcase pose.
local motion=require "game.ui.common.motion"
local frame=require "game.ui.common.frame"
local glow=require "game.ui.common.glow"
local timeline=require "game.ui.intro.timeline"
local genres=require "game.ui.intro.genres"
local pose=require "game.ui.showcase.pose"
local function near(a,b,e) return math.abs(a-b)<=(e or 1e-6) end

-- Easing endpoints; monotonic except the intended outback overshoot.
for name,ease in pairs({linear=motion.linear,inquad=motion.inquad,outquad=motion.outquad,outcubic=motion.outcubic,
        inoutsine=motion.inoutsine,smooth=motion.smooth,outexpo=motion.outexpo,inexpo=motion.inexpo,outback=motion.outback}) do
    assert(near(ease(0),0,1e-3),name.." starts at 0");assert(near(ease(1),1,1e-3),name.." ends at 1")
    if name~="outback" then
        local last=-1
        for i=0,100 do local v=ease(i/100);assert(v>=last-1e-9,name.." is monotonic");last=v end
    end
end
local peak=0;for i=0,100 do peak=math.max(peak,motion.outback(i/100)) end
assert(peak>1.05 and peak<1.2,"outback overshoots slightly")
assert(motion.seg(-1,0,1)==0 and motion.seg(2,0,1)==1 and near(motion.seg(.5,0,1),.5))
assert(near(motion.damp(0,1,0,.3),0) and motion.damp(0,1,10,.3)>.999)
for i=1,50 do local h=motion.hash(i,3);assert(h>=0 and h<1 and h==motion.hash(i,3)) end

-- Visible canvas bounds under the FIT root for common window shapes.
local function bounds(w,h) return frame.compute(w,h) end
local f=bounds(1920,1080);assert(near(f.u,1.5) and near(f.x0,0) and near(f.x1,1280) and near(f.y0,0) and near(f.y1,720))
f=bounds(2560,1080);assert(near(f.u,1.5) and f.x0<-200 and f.x1>1480 and near(f.y0,0))
f=bounds(1024,768);assert(near(f.u,.8) and near(f.x0,0) and near(f.y0,-120) and near(f.y1,840))
f=bounds(1280,800);assert(near(f.u,1) and near(f.y0,-40))
f=bounds(0,0);assert(f.w==1280 and f.h==720,"bad size falls back to the reference size")
local safe=frame.safe(bounds(2560,1080));assert(near(safe.left,bounds(2560,1080).x0+70))

-- Generated light textures: exact size, premultiplied, zero on every guarded edge.
for kind,size in pairs({glow={64,64},beam={32,64},ramp={128,2}}) do
    local w,h,bytes=glow.build(kind);assert(w==size[1] and h==size[2] and #bytes==w*h*4,kind.." buffer size")
    for i=0,w*h-1 do local r,_,_,a=bytes:byte(i*4+1,i*4+4);assert(r==a,kind.." premultiplied") end
end
local w,h,bytes=glow.build("glow")
assert(bytes:byte(((h/2)*w+w/2)*4+1)>200,"glow is bright in the centre")
for x=0,w-1 do assert(bytes:byte(x*4+1)==0 and bytes:byte(((h-1)*w+x)*4+1)==0,"glow edge rows are 0") end
for y=0,h-1 do assert(bytes:byte(y*w*4+1)==0 and bytes:byte((y*w+w-1)*4+1)==0,"glow edge columns are 0") end
w,h,bytes=glow.build("ramp");assert(bytes:byte(1)>240 and bytes:byte((w-1)*4+1)<8,"ramp fades left to right")

-- Intro timeline: ordered genre hits, bounded values, a logo that settles at scale 1.
assert(timeline.TOTAL>=5 and timeline.TOTAL<=8,"intro is 5-8 s")
assert(#genres.list==4 and genres.list[1].name=="METAL" and genres.list[4].name=="FUNK")
assert(near(timeline.GENRE_END,timeline.COLLAPSE_START,1e-9),"collapse starts when the last genre ends")
local seen,last_genre={},0
local function unit(v,label) assert(v>=-1e-9 and v<=1+1e-9,label.." in 0..1: "..tostring(v)) end
for i=0,math.floor(timeline.TOTAL*100) do
    local s=timeline.sample(i/100)
    if s.genre then assert(s.genre>=last_genre,"genres play in order");last_genre=s.genre;seen[s.genre]=true
        local dx,dy,scale,alpha=genres.label(genres.list[s.genre],s.lt);unit(alpha,"label alpha");assert(scale>.5 and scale<2)
        unit(s.hit,"hit") end
    unit(s.alpha,"alpha");unit(s.reveal,"reveal");unit(s.span,"span");unit(s.underline,"underline");unit(s.tag,"tag")
    unit(s.fade,"fade");unit(s.hint,"hint");unit(s.glow,"glow");unit(s.logo_alpha,"logo alpha");assert(s.flash<=.36,"flash stays subtle")
end
for i=1,#genres.list do assert(seen[i],"genre "..i.." is shown") end
local first=timeline.sample(0);assert(first.alpha==0 and first.logo_alpha==0,"starts dark")
local final=timeline.sample(timeline.TOTAL)
assert(near(final.logo_scale,1,1e-6) and final.underline==1 and final.tag==1 and final.fade==1 and final.logo_alpha==1)
assert(timeline.sample(.5).hint==0 and timeline.sample(1.6).hint==1,"skip hint appears after about a second")
for _,def in ipairs(genres.list) do
    local _,_,_,gone=genres.label(def,.95);assert(gone==0,def.name.." label leaves cleanly")
    for i=1,40 do local v=def.bar((i-1)/39*2-1,i,3.3);assert(v>=0 and v<=1.001,def.name.." bar height range") end
end

-- Showcase pose: menus keep the original orbit; the title centres the stage at +K NDC and stays in frame.
local original=pose.base(12.5);local pos,_,fov=pose.camera(12.5,0,16/9)
assert(near(pos[1],original[1]) and near(pos[2],original[2]) and near(pos[3],original[3]) and near(fov,math.rad(60)))
assert(pose.target({current="TITLE"})==1 and pose.target({current="TITLE",title_leaving=true})==0 and pose.target({current="MAIN_MENU"})==0)
local boxes={{-17,17,0,17,-11,11},{-16,16,0,14,8.5,11.5},{-21.3,-18.7,0,11,4.7,7.3},{18.7,21.3,0,11,4.7,7.3}}
for _,aspect in ipairs({16/9,16/10,4/3,21/9,32/9}) do
    for _,t in ipairs({0,9,22,45,70,90}) do
        local p,target,vfov=pose.camera(t,1,aspect)
        local cx=pose.project(p,target,vfov,aspect,pose.TARGET)
        assert(near(cx,pose.K,1e-6),"stage centre sits at +K NDC for aspect "..aspect)
        local lo,hi,top,bottom=9,-9,-9,9
        for index,b in ipairs(boxes) do
            for _,x in ipairs({b[1],b[2]}) do for _,y in ipairs({b[3],b[4]}) do for _,z in ipairs({b[5],b[6]}) do
                local nx,ny,depth=pose.project(p,target,vfov,aspect,{x,y,z})
                assert(depth>1,"stage is in front of the camera")
                lo,top,bottom=math.min(lo,nx),math.max(top,ny),math.min(bottom,ny)
                -- Stage and portal must fit; the towers may crop at the right screen edge.
                if index<=2 then hi=math.max(hi,nx) elseif index==4 then assert(nx<=1.45,"right tower mostly visible") end
            end end end
        end
        assert(hi<=1.0 and lo>=-.45 and top<=.8 and bottom>=-.8,string.format("stage framing aspect=%.2f t=%d x[%.2f,%.2f] y[%.2f,%.2f]",aspect,t,lo,hi,bottom,top))
    end
end

-- Garage pose: only GARAGE targets it, a zero blend leaves the menu/title camera untouched, and the kart centre lands in the
-- canvas column between the reward list and the detail card for every window shape (the GUI canvas fits the window width
-- when narrower than 16:9 and its height when wider, so the horizontal placement is canvas relative).
assert(pose.garage_target({current="GARAGE"})==1 and pose.garage_target({current="MAIN_MENU"})==0 and pose.garage_target({current="TITLE"})==0)
do
    local p0,t0,f0=pose.camera(7,0,16/9);local p1,t1,f1=pose.garage_blend(p0,t0,f0,7,0,16/9)
    assert(p1==p0 and t1==t0 and f1==f0,"zero garage blend returns the menu camera")
    local centre=pose.kart_centre()
    for _,aspect in ipairs({16/9,16/10,4/3,21/9,32/9}) do
        for _,t in ipairs({0,13,41,88}) do
            local gp,gt,gf=pose.garage(t,aspect)
            local nx,ny,depth=pose.project(gp,gt,gf,aspect,centre)
            local canvas_x=nx*math.max(1,aspect/pose.WIDE)
            assert(depth>3 and near(canvas_x,pose.GARAGE_K,1e-6) and near(ny,pose.GARAGE_KY,1e-6),string.format("kart centre placement aspect=%.2f",aspect))
            -- The kart, swaying through its full +-KART_SWAY, stays inside the centre column and above the caption strip.
            local lo,hi,top,bottom=9,-9,-9,9
            for step=-4,4 do
                local yaw=pose.KART_YAW+step/4*pose.KART_SWAY
                local c,s=math.cos(yaw),math.sin(yaw)
                for _,corner in ipairs({{-.8,-1.1},{.8,-1.1},{-.8,1.2},{.8,1.2}}) do
                    for _,y in ipairs({-.28,.9}) do
                        local wx,wz=corner[1]*c+corner[2]*s,-corner[1]*s+corner[2]*c
                        local px,py=pose.project(gp,gt,gf,aspect,{pose.KART[1]+wx,pose.KART[2]+y,pose.KART[3]+wz})
                        px=px*math.max(1,aspect/pose.WIDE)
                        lo,hi,top,bottom=math.min(lo,px),math.max(hi,px),math.max(top,py),math.min(bottom,py)
                    end
                end
            end
            assert(lo>=-.38 and hi<=.34 and top<=.45 and bottom>=-.4,string.format("kart stays in the centre column aspect=%.2f x[%.2f,%.2f] y[%.2f,%.2f]",aspect,lo,hi,bottom,top))
        end
    end
end

-- Prompt wording follows the active device; with none known it depends on connected controllers.
hash=hash or function(v) return v end
local view=require "game.ui.common.view"
local devices=require "game.core.input.devices"
devices.reset()
assert(view.input_kind({device="gamepad"})=="gamepad" and view.input_kind({device="keyboard"})=="keyboard")
assert(view.input_kind({})=="keyboard","no controller and no input yet -> keyboard words")
devices.pads[0]={connected=true,unknown=false}
assert(view.input_kind({})=="both","connected pad (index 0) and no input yet -> both")
assert(view.input_kind({device="keyboard"})=="keyboard","observed keyboard input wins")
devices.pads[0].unknown=true;assert(view.input_kind({})=="keyboard","unmapped pads are ignored")
devices.pads[0]={connected=false};assert(view.input_kind({})=="keyboard","disconnected pads are ignored")
devices.reset()
