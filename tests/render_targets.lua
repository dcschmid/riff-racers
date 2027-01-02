-- The render targets of game/render/pipeline.lua and shadow.lua: how often they are made, that every old one is given back, and what happens when the driver refuses one (Sprint 6.5, package 6.5.08).
local live,made,refuse,drawn=0,0,nil,{}
graphics=setmetatable({},{__index=function(t,k) t[k]=k;return k end})
local function vector() return {x=0,y=0,z=0,w=0} end
vmath={vector4=vector,vector3=function(x,y,z) return {x=x,y=y,z=z} end,matrix4_look_at=vector,matrix4_orthographic=function() return setmetatable({},{__mul=function() return "matrix" end}) end,
    inv=function() return {m03=0,m23=0,m02=0,m22=-1} end}
render=setmetatable({TEXTURE_BIT=1,RENDER_TARGET_DEFAULT="window"},{__index=function() return function() end end})
render.constant_buffer=function() return {} end
render.render_target=function(a)
    if type(a)~="table" then error("params expected") end
    if refuse and refuse(a) then error("Unable to create render target.") end
    live,made=live+1,made+1
    return {spec=a,open=true}
end
render.delete_render_target=function(rt) assert(rt.open,"given back twice");rt.open=false;live=live-1 end
render.draw=function(predicate) drawn[#drawn+1]=predicate end
camera={get_view=vector}
local diagnostics={info={family="opengl"},target_fits=function(w,h) return w<=8192 and h<=8192 end}
package.loaded["game.render.diagnostics"]=diagnostics
package.loaded["game.render.constants"]={send=function() end}
package.loaded["game.core.session"]={steps=0}
local quiet=print;print=function(text) if not tostring(text):find("RIFF_GRAPHICS_WARNING",1,true) then quiet(text) end end
local pipeline=require "game.render.pipeline"
local shadow=require "game.render.shadow"
local checks=0
local function check(good,what) assert(good,what);checks=checks+1 end
local function tier(t) local q={render_scale=1,hdr=true,bloom=3,msaa=2,aa=1,sharpen=0};for k,v in pairs(t or {}) do q[k]=v end;return q end
-- One window size, one set of targets; dynamic resolution changes the viewport only
local pipe=pipeline.new()
for i=1,60 do local w,h,staged=pipeline.prepare(pipe,1280,800,tier({render_scale=1-i*.005}));assert(staged and w<=1280 and h<=800) end
check(made==3 and live==3,"scene and two bloom targets, made once: "..made)
check(pipe.scene_width==896 and pipe.scene_height==560,"the scale only moves the viewport")
-- A window that is dragged: a new set per size, nothing left behind
for i=1,40 do pipeline.prepare(pipe,1280+i*7,800+i*3,tier()) end
check(live==3 and made==3+40*3,"every old target is given back while the window is dragged")
check(pipe.scene.spec[graphics.BUFFER_TYPE_COLOR0_BIT].width==1560 and pipe.scene.spec[graphics.BUFFER_TYPE_DEPTH_BIT].height==920,"the scene has the size of the window")
check(pipe.bloom_w==390 and pipe.bloom_a.spec[graphics.BUFFER_TYPE_COLOR0_BIT].width==390,"the bloom chain follows")
-- Quality: another format or sample count is a new scene, another bloom level only a new chain
local before=made;local scene=pipe.scene;pipeline.prepare(pipe,1560,920,tier({bloom=4}));check(made==before+2 and pipe.scene==scene,"bloom level: the scene stays")
pipeline.prepare(pipe,1560,920,tier({bloom=4,hdr=false}));check(pipe.scene~=scene and live==3,"format: a new scene")
pipeline.prepare(pipe,1560,920,tier({bloom=0,hdr=false}));check(pipe.bloom_active==0 and live<=3,"no bloom")
pipe.enabled=false;pipeline.prepare(pipe,1560,920,tier());check(live==0 and not pipe.scene,"the direct path keeps no target")
-- The driver has no memory for a multisampled scene: one plain scene, made once, not one every frame
pipe=pipeline.new();made=0;refuse=function(p) return (p.sample_count or 1)>1 end
for _=1,30 do local _,_,staged=pipeline.prepare(pipe,1280,800,tier({msaa=4}));assert(staged) end
check(made==3 and live==3,"without multisampling the targets are made once, not every frame: "..made)
pipeline.prepare(pipe,1280,800,tier({msaa=1}));check(live==3,"another sample count is tried again")
refuse=nil;pipeline.release(pipe);check(live==0,"released")
-- No memory for the bloom chain: the scene goes on without it, nothing is tried every frame and nothing is lost
made=0;local asked=0;refuse=function(p) local small=p[graphics.BUFFER_TYPE_COLOR0_BIT].width<1280;if small then asked=asked+1 end;return small and asked%2==0 end
for _=1,30 do local _,_,staged=pipeline.prepare(pipe,1280,800,tier());assert(staged and pipe.bloom_active==0) end
check(asked<=2 and live==1,"a refused bloom chain is asked for once: "..asked.." times, "..live.." targets left")
refuse=nil;pipeline.prepare(pipe,1300,800,tier());check(pipe.bloom_active==3 and live==3,"the next window size tries again")
pipeline.release(pipe);check(live==0,"released")
-- Vulkan: Defold 1.14.2 lets the next pass wait for a target only when the target has a readable depth buffer. Without it the blur reads bloom tiles
-- NVIDIA is still writing, and every glow flickers. The other interfaces need no depth there.
local DEPTH=graphics.BUFFER_TYPE_DEPTH_BIT
pipeline.prepare(pipe,1280,800,tier());check(not pipe.bloom_a.spec[DEPTH] and not pipe.bloom_b.spec[DEPTH],"OpenGL: bloom targets hold colour only")
pipeline.release(pipe);diagnostics.info.family="vulkan";made=0
for _=1,30 do pipeline.prepare(pipe,1280,800,tier()) end
for _,key in ipairs({"bloom_a","bloom_b"}) do
    local depth,color=pipe[key].spec[DEPTH],pipe[key].spec[graphics.BUFFER_TYPE_COLOR0_BIT]
    check(depth and depth.flags==render.TEXTURE_BIT and depth.width==color.width and depth.height==color.height,"Vulkan: "..key.." has a readable depth buffer of its own size")
end
check(not pipe.scene.spec[DEPTH].flags,"the scene keeps its plain depth buffer: a multisampled one cannot be readable")
check(made==3 and live==3,"made once")
pipeline.release(pipe);made=0;refuse=function(p) return p[DEPTH] and p[DEPTH].flags end
for _=1,30 do pipeline.prepare(pipe,1280,800,tier()) end
check(pipe.bloom_active==3 and made==3 and live==3,"no readable depth buffer to be had: bloom goes on without it")
refuse=nil;pipeline.release(pipe);diagnostics.info.family="opengl";check(live==0,"released")
-- The shadow map: a map that was made anew holds nothing, so it is drawn before anyone reads it, whatever the pace says
local session={world={environment={lighting={key_dir={-.26,.86,.44}}}}}
local function view() return {camera="camera",constants={}} end
local self={shadow=shadow.new(),views={view(),view()},shadow_pred="casters"}
local hard={shadow=2,shadow_size=2048,shadow_distance=80,shadow_rate=3}
local function frame(q,split) drawn={};local on=shadow.draw(self,q,session,split);return on,#drawn end
local on,n=frame(hard);check(on and n==1,"the first map is drawn")
on,n=frame(hard);check(on and n==0,"the next frame reuses it")
on,n=frame(hard,true);check(on and n==2,"split screen makes new maps: both are drawn in the same frame, not later: "..n)
frame(hard,true);frame({shadow=0});on,n=frame(hard);check(on and n>=1,"shadows switched off and on again: "..n)
on,n=frame({shadow=2,shadow_size=1024,shadow_distance=30,shadow_rate=3});check(on and n>=1,"another size")
shadow.release(self.shadow);check(live==0,"all maps given back")
quiet("RENDER TARGETS PASS: "..checks.." checks")
