-- Driver stage for the championship hub and the driver select: the chosen driver (own rig, idle), their own kart when one is
-- registered, accent-coloured stage lights and, in the hub, the giant trophy on the winner's step. The GUI places its columns on the left;
-- the camera shifts the subjects into the right part of the 16:9 frame.
local actors=require "game.ui.presentation.driver_preview"
local karts=require "game.ui.presentation.kart_preview"
local camera=require "game.ui.presentation.camera"
local bridge=require "game.core.session"
local state=require "game.app.state"
local view=require "game.ui.presentation.select_view"
local podium=require "game.ui.presentation.podium"
local M={}
local ACTOR,KART,TROPHY=view.ACTOR,view.KART,view.TROPHY
local function smooth(t) t=math.max(0,math.min(1,t));return t*t*(3-2*t) end
local function accent(id) return require("game.ui.presentation.palette")[id] or {.1,.72,1} end
function M.build(self)
    self.sel={mode="driver",blend=0,id=nil}
    self.props[#self.props+1]=factory.create(self.theme.stage)
    local t=factory.create(self.theme.trophy,vmath.vector3(TROPHY.x,TROPHY.y,TROPHY.z),nil,nil,.001)
    self.props[#self.props+1]=t;self.sel.trophy=t
end
local KART_POP=.22        -- seconds for the kart to grow in after a change of driver
-- Metres this driver's kart stands left of KART.x on the driver select so that its right edge stays inside the frame (the hub keeps KART.x).
local function fit_kart(s)
    local lo,hi=karts.bounds(s.id,s.kart)
    if not lo then return 0 end
    local pos,target,fov=view.camera(s.height,0,0,true)
    return view.fit(lo,hi,KART.yaw,{KART.x,0,KART.z},pos,target,fov,view.KART_LIMIT)
end
local function set_driver(self,id)
    local s=self.sel;s.id=id
    local t0=os.clock()
    -- A rig that is still leaving goes at once; only the rig on stage starts to leave (select_view.retire): at most two rigs exist, however fast the player browses.
    for _,a in ipairs(view.retire(self.actors,.16)) do actors.delete(a) end
    if s.kart then karts.delete(s.kart);s.kart=nil end
    -- Each driver introduces themselves once with their signature gesture, then their own idle (docs/character-reactions.md): a small, calm loop that fits the
    -- personality. Only the plain standing idle when reactions are off or reduced.
    local personal=require("game.core.reactions.level").current()>=2 and "select_idle" or nil
    local a=actors.create(id,vmath.vector3(ACTOR.x,0,ACTOR.z),vmath.quat_rotation_y(ACTOR.yaw),personal,personal and "character_select")
    if a then a.appearing=0;self.actors[#self.actors+1]=a;s.height=a.height else s.height=1.85 end
    if karts.has(id) then s.kart=karts.create(id,vmath.vector3(KART.x,0,KART.z),KART.yaw);s.kart_t=0;go.set_scale(.001,s.kart.root);s.fit=fit_kart(s) end
    s.accent=accent(id);s.kart_logged=false
    s.idle_clip,s.idle_at,s.idle_logged=a and personal or nil,self.time,false
    print("SHOW_DRIVER "..id.." model="..tostring(a~=nil).." kart="..tostring(s.kart~=nil).." idle="..tostring(a and personal or "standing_idle"))
    if self.probe_clock then print(string.format("SHOW_SWITCH %s cpu_ms=%.2f actors=%d karts_live=%d",id,(os.clock()-t0)*1000,#self.actors,karts.live())) end
end
-- Probe evidence (racing.menu_probe=1): where the settled kart really is on the 1280 x 720 canvas (canvas pixels, origin bottom left);
-- margin_right < 0 means the right edge of the frame cuts the kart.
local function log_kart_frame(s,pos,target,fov)
    local lo,hi=karts.bounds(s.id,s.kart)
    if not lo then print("SHOW_KART_FRAME "..tostring(s.id).." unavailable");return end
    local rotation=go.get_world_rotation(s.kart.root);local origin=go.get_world_position(s.kart.root)
    local x0,x1,y0,y1=1e9,-1e9,1e9,-1e9
    for _,cx in ipairs({lo[1],hi[1]}) do for _,cy in ipairs({lo[2],hi[2]}) do for _,cz in ipairs({lo[3],hi[3]}) do
        local p=origin+vmath.rotate(rotation,vmath.vector3(cx,cy,cz))
        local x,y=podium.project({p.x,p.y,p.z},pos,target,fov)
        if x then x0,x1,y0,y1=math.min(x0,x),math.max(x1,x),math.min(y0,y),math.max(y1,y) end
    end end end
    print(string.format("SHOW_KART_FRAME %s x0=%.0f x1=%.0f y0=%.0f y1=%.0f margin_right=%.0f body_len=%.2f",tostring(s.id),x0,x1,y0,y1,1280-x1,hi[3]-lo[3]))
end
function M.update(self,dt,reduced)
    local s=self.sel
    -- Probe evidence: once the introduction is over, which clip is really playing (docs/character-reactions.md).
    local a=self.actors[#self.actors]
    if s.idle_clip and not s.idle_logged and self.time-s.idle_at>1.2 and a and not a.next then
        s.idle_logged=true
        if a then print(string.format("SHOW_IDLE %s requested=%s playing=%s cursor=%.2f",tostring(s.id),s.idle_clip,tostring(go.get(a.url,"animation")==hash(s.idle_clip)),go.get(a.url,"cursor"))) end
    end
    local id=state.champ_driver or "mika_blaze"
    if s.id~=id then set_driver(self,id) end
    local hub=state.champ_step~="driver"
    s.blend=s.blend+((hub and 1 or 0)-s.blend)*math.min(1,dt/.18)
    -- Kart pops in, trophy rises on the hub only.
    if s.kart then
        s.kart_t=math.min(1,(s.kart_t or 0)+dt/KART_POP);local k=smooth(s.kart_t)
        go.set_scale(.001+k,s.kart.root)
        go.set_position(vmath.vector3(KART.x-(s.fit or 0)*(1-s.blend),0,KART.z),s.kart.root)
        go.set_rotation(vmath.quat_rotation_y(KART.yaw+(reduced and 0 or math.sin(self.time*.4)*.08)),s.kart.root)
    end
    local want=hub and TROPHY.scale or .001
    s.trophy_scale=(s.trophy_scale or .001)+(want-(s.trophy_scale or .001))*math.min(1,dt/.25)
    go.set_scale(math.max(.001,s.trophy_scale),s.trophy)
    go.set_rotation(vmath.quat_rotation_y(reduced and .4 or self.time*.5),s.trophy)
    go.set_position(vmath.vector3(TROPHY.x,TROPHY.y+(s.trophy_scale-.001)*.05,TROPHY.z),s.trophy)
    s.cam_h=view.ease(s.cam_h,s.height,dt)         -- the camera follows the driver's height smoothly: no cut when the driver changes
    local pos,target,fov=view.camera(s.cam_h,s.blend,self.time,reduced)
    if self.probe_clock and s.last_target and s.logged_id~=s.id then
        -- Probe evidence: how far the camera target moved in the frame the driver changed (metres, and canvas pixels on the 720-unit canvas).
        local dx,dy,dz=target[1]-s.last_target[1],target[2]-s.last_target[2],target[3]-s.last_target[3]
        local depth=math.sqrt((pos[1]-target[1])^2+(pos[2]-target[2])^2+(pos[3]-target[3])^2)
        local ppm=360/(math.tan(fov/2)*depth)
        local _,full=view.camera(s.height,s.blend,self.time,reduced)      -- where the camera is heading: the whole move, of which the first frame takes a part
        local fx,fy,fz=full[1]-s.last_target[1],full[2]-s.last_target[2],full[3]-s.last_target[3]
        print(string.format("SHOW_CAM_JUMP %s target_m=%.3f px=%.1f full_px=%.1f height=%.3f",tostring(s.id),math.sqrt(dx*dx+dy*dy+dz*dz),math.sqrt(dx*dx+dy*dy+dz*dz)*ppm,math.sqrt(fx*fx+fy*fy+fz*fz)*ppm,s.height or 0))
    end
    s.logged_id=s.id;s.last_target={target[1],target[2],target[3]}
    if self.probe_clock and s.kart and s.kart_t==1 and not s.kart_logged and not hub then s.kart_logged=true;log_kart_frame(s,pos,target,fov) end
    camera.set(pos,target,fov)
    -- Stage light follows the driver's colour.
    local c=s.accent or {.1,.72,1}
    bridge.showcase.pools={
        {position={-2.6,3.2,4.6},radius=7.5,color=c,intensity=1.05},
        {position={3.4,2.8,3.2},radius=6.5,color=self.theme.secondary,intensity=.75},
        {position={0,4.0,.5},radius=7.5,color={1,.8,.45},intensity=.6+.5*s.blend},
        {position={0,2.6,-3},radius=9,color={.3,.2,.75},intensity=.55},
    }
end
return M
