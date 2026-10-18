-- Model-only preview hierarchy. No physics/scripts, no save writes; replaced only when roster IDs change.
local pose=require "game.ui.showcase.pose"
local motion=require "game.ui.common.motion"
local effects=require "game.core.feedback.effects"
local roster=require "game.content.racers"
local definitions=require "game.core.racers.definitions"
local garage=require "game.core.progression.garage"
local bridge=require "game.core.session"
local M={}
local function url(id) return msg.url(nil,id,"model") end
local function spawn(kind,id) return factory.create("/stage_controller#garage_"..kind.."_"..id) end
function M.new(blend) return {blend=blend,paint={1,1,1,0},wheel={1,1,1,0},rotation=0,clock=0} end
local function replace(self,pv)
    if self.root then go.delete(self.root,true) end
    local kart,driver=roster.karts[pv.kart],definitions.driver(pv.driver)
    self.root=spawn("kart",pv.kart);self.driver=spawn("driver",driver.asset_id)
    go.set_parent(self.driver,self.root,false)
    go.set_position(vmath.vector3(kart.seat[1],kart.seat[2]-.28,kart.seat[3]),self.driver)
    if driver.animated then model.play_anim(url(self.driver),"garage_idle",go.PLAYBACK_LOOP_FORWARD,{blend_duration=.3}) end
    self.wheels={}
    for i,p in ipairs(kart.wheels) do
        local wheel=factory.create("/stage_controller#garage_wheel_"..(kart.wheel_factory and pv.kart or "factory"))
        go.set_parent(wheel,self.root,false);go.set_position(vmath.vector3(p[1],p[2]-.28,p[3]),wheel)
        self.wheels[i]=wheel
    end
    self.kart,self.driver_id=pv.kart,pv.driver
end
local function color(self,key,want,dt)
    local c=self[key]
    if want then
        if c[4]<.02 then c[1],c[2],c[3]=want[1],want[2],want[3]
        else for i=1,3 do c[i]=motion.damp(c[i],want[i],dt,.12) end end
    end
    c[4]=motion.damp(c[4],want and 1 or 0,dt,.12)
    return vmath.vector4(c[1],c[2],c[3],c[4]<.01 and 0 or c[4])
end
function M.update(self,dt,t,state,want)
    self.blend=math.abs(want-self.blend)<.002 and want or motion.damp(self.blend,want,dt,.22)
    local b=self.blend
    local pv=want==1 and (state.garage_preview or garage.look(state.settings)) or nil
    if pv then self.last=pv end
    if b<=0 then
        if self.root then go.set_position(vmath.vector3(0,-200,0),self.root) end
        if self.sparks then effects.advance(self.sparks,dt) end
        if bridge.showcase then bridge.showcase.shadow=nil end
        return
    end
    local shown=pv or self.last or garage.look(state.settings)
    if self.kart~=shown.kart or self.driver_id~=shown.driver then replace(self,shown) end
    local k=pose.KART
    go.set_position(vmath.vector3(k[1],k[2],k[3]),self.root)
    local scale=.001+motion.outback(motion.clamp((b-.15)/.85))
    go.set_scale(vmath.vector3(scale,scale,scale),self.root)
    self.rotation=motion.damp(self.rotation,state.garage_rotation or 0,dt,.22)
    local yaw=pose.KART_YAW+self.rotation+math.sin(t*.18)*pose.KART_SWAY
    go.set_rotation(vmath.quat_rotation_y(yaw),self.root)
    go.set(url(self.root),"paint",color(self,"paint",shown.paint or shown.kart_color,dt))
    local finish=color(self,"wheel",shown.wheel_style,dt)
    for _,id in ipairs(self.wheels) do
        go.set(url(id),"wheel_finish",finish)
        go.set_rotation(vmath.quat_rotation_x(shown.effect and math.sin(t*4)*.18 or 0),id)
    end
    bridge.showcase.shadow={position={k[1],.23,k[3]},yaw=yaw}
    if pv and pv.effect and b>.9 then
        if not self.sparks then self.sparks=effects.new(18);self.sparks.scale=2;self.sparks.life=.5 end
        local c=pv.effect_kind=="boost_effect" and (pv.boost_effect or pv.trail or {.35,.8,1}) or (pv.trail or {1,.8,.3})
        local signature=pv.effect_kind..table.concat(c,",")
        if self.effect_signature~=signature then self.effect_signature=signature;self.effect_time=0 end
        self.effect_time=self.effect_time+dt
        self.clock=self.clock+dt
        if self.clock>.09 and self.effect_time%2.8<1.8 then
            self.clock=0
            local spark={x=k[1],y=k[2]+.2,z=k[3],yaw=yaw,vx=math.sin(yaw)*28,vz=math.cos(yaw)*28}
            effects.spawn(self.sparks,spark,vmath.vector4(c[1],c[2],c[3],1),-.9)
            effects.spawn(self.sparks,spark,vmath.vector4(c[1],c[2],c[3],1),.9)
        end
    else self.effect_signature=nil end
    if self.sparks then effects.advance(self.sparks,dt) end
end
return M
