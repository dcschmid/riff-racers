-- Driver stage for the championship hub and the driver select: the chosen driver (own rig, idle), their own kart when one is
-- registered, accent-coloured stage lights and, in the hub, the giant trophy on the winner's step. The GUI places its columns on the left;
-- the camera shifts the subjects into the right part of the 16:9 frame.
local actors=require "game.ui.presentation.driver_preview"
local karts=require "game.ui.presentation.kart_preview"
local camera=require "game.ui.presentation.camera"
local bridge=require "game.core.session"
local state=require "game.app.state"
local view=require "game.ui.presentation.select_view"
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
local function set_driver(self,id)
    local s=self.sel;s.id=id
    for _,a in ipairs(self.actors) do a.leaving=.16 end
    if s.kart then karts.delete(s.kart);s.kart=nil end
    -- Each driver's own idle (docs/character-reactions.md): a small, calm loop that fits the personality; plain stand_idle when reactions are off or reduced.
    local personal=require("game.core.reactions.level").current()>=2 and "select_idle" or nil
    local a=actors.create(id,vmath.vector3(ACTOR.x,0,ACTOR.z),vmath.quat_rotation_y(ACTOR.yaw),personal)
    if a then a.appearing=0;self.actors[#self.actors+1]=a;s.height=a.height else s.height=1.85 end
    if karts.has(id) then s.kart=karts.create(id,vmath.vector3(KART.x,0,KART.z),KART.yaw);s.kart_t=0;go.set_scale(.001,s.kart.root) end
    s.accent=accent(id)
    s.idle_clip,s.idle_at,s.idle_logged=a and personal or nil,self.time,false
    print("SHOW_DRIVER "..id.." model="..tostring(a~=nil).." kart="..tostring(s.kart~=nil).." idle="..tostring(a and personal or "stand_idle"))
end
function M.update(self,dt,reduced)
    local s=self.sel
    -- Probe evidence: one second after a driver appears, which clip is really playing (docs/character-reactions.md).
    if s.idle_clip and not s.idle_logged and self.time-s.idle_at>1.2 then
        local a=self.actors[#self.actors]
        s.idle_logged=true
        if a then print(string.format("SHOW_IDLE %s requested=%s playing=%s cursor=%.2f",tostring(s.id),s.idle_clip,tostring(go.get(a.url,"animation")==hash(s.idle_clip)),go.get(a.url,"cursor"))) end
    end
    local id=state.champ_driver or "mika_blaze"
    if s.id~=id then set_driver(self,id) end
    local hub=state.champ_step~="driver"
    s.blend=s.blend+((hub and 1 or 0)-s.blend)*math.min(1,dt/.18)
    -- Kart pops in, trophy rises on the hub only.
    if s.kart then
        s.kart_t=math.min(1,(s.kart_t or 0)+dt/.35);local k=smooth(s.kart_t)
        go.set_scale(.001+k,s.kart.root)
        go.set_rotation(vmath.quat_rotation_y(KART.yaw+(reduced and 0 or math.sin(self.time*.4)*.08)),s.kart.root)
    end
    local want=hub and TROPHY.scale or .001
    s.trophy_scale=(s.trophy_scale or .001)+(want-(s.trophy_scale or .001))*math.min(1,dt/.25)
    go.set_scale(math.max(.001,s.trophy_scale),s.trophy)
    go.set_rotation(vmath.quat_rotation_y(reduced and .4 or self.time*.5),s.trophy)
    go.set_position(vmath.vector3(TROPHY.x,TROPHY.y+(s.trophy_scale-.001)*.05,TROPHY.z),s.trophy)
    local pos,target,fov=view.camera(s.height,s.blend,self.time,reduced)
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
