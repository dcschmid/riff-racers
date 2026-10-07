-- Garage preview kart on the showcase stage: model-only game objects declared in metal.collection (the race prototypes carry
-- race scripts and physics, so they are not spawned in a menu). Everything here is presentation: the kart idles on the stage
-- floor, its satin paint eases toward the previewed colour, and a small spark pool shows the previewed boost-spark colour.
-- Reads state.garage_preview, written by the Garage screen; it never touches the profile or a race session.
local pose=require "game.ui.showcase.pose"
local motion=require "game.ui.common.motion"
local effects=require "game.core.feedback.effects"
local M={}
local MODEL="/garage_kart#model"
local DRIVER="/garage_driver#model"
local WHEELS={"/garage_wheel_1","/garage_wheel_2","/garage_wheel_3","/garage_wheel_4"}
-- An animated player driver relaxes in the Garage (garage_idle); static drivers have no clips to play.
local function driver_idle(self)
    if self.driver_idle then return end
    self.driver_idle=true
    local roster=require "game.content.racers"
    local entry=roster.entries[1];local driver=entry and roster.drivers[entry.driver]
    if driver and driver.animated then model.play_anim(DRIVER,"garage_idle",go.PLAYBACK_LOOP_FORWARD,{blend_duration=.3}) end
end
local STANDARD_SPARK={1,.8,.3}
local SPEED=70 -- fake forward speed so the sparks stream backwards like a boost
local SIDE,LIFT=1.0,.35 -- sparks start outside the wheels and above the floor so the body never hides them
function M.new(blend)
    return {blend=blend,paint={1,1,1,0},sparks=nil,clock=0}
end
local function ease_paint(self,dt,want)
    local k=self.paint
    if want then
        if k[4]<.02 then k[1],k[2],k[3]=want[1],want[2],want[3]
        else for i=1,3 do k[i]=motion.damp(k[i],want[i],dt,.12) end end
    end
    k[4]=motion.damp(k[4],want and 1 or 0,dt,.12)
    go.set(MODEL,"paint",vmath.vector4(k[1],k[2],k[3],k[4]<.01 and 0 or k[4]))
end
-- dt: frame time, t: stage clock, want: 1 inside the Garage. Returns nothing; self.blend is the eased camera/visibility blend.
function M.update(self,dt,t,state,want)
    self.blend=math.abs(want-self.blend)<.002 and want or motion.damp(self.blend,want,dt,.22)
    local b=self.blend
    local preview=want==1 and state.garage_preview or nil
    if preview then self.last=preview end
    if b<=0 then
        go.set_position(vmath.vector3(0,-200,0),"/garage_kart")
        if self.sparks then effects.advance(self.sparks,dt) end
        return
    end
    driver_idle(self)
    local scale=.001+motion.outback(motion.clamp((b-.15)/.85))
    local k=pose.KART
    go.set_position(vmath.vector3(k[1],k[2],k[3]),"/garage_kart")
    go.set_scale(vmath.vector3(scale,scale,scale),"/garage_kart")
    local yaw=pose.KART_YAW+math.sin(t*.45)*pose.KART_SWAY
    go.set_rotation(vmath.quat_rotation_y(yaw),"/garage_kart")
    local spin=(t*1.4)%(2*math.pi)
    for _,id in ipairs(WHEELS) do go.set_rotation(vmath.quat_rotation_x(spin),id) end
    local shown=preview or self.last
    ease_paint(self,dt,shown and shown.paint)
    if not self.sparks then self.sparks=effects.new(18);self.sparks.scale=2.4 end
    if preview and preview.show~=false and b>.9 then
        self.clock=self.clock+dt
        if self.clock>=.04 then
            self.clock=0
            local c=preview.trail or STANDARD_SPARK
            local color=vmath.vector4(c[1],c[2],c[3],1)
            local kart={x=k[1],y=k[2]+LIFT,z=k[3],yaw=yaw,vx=math.sin(yaw)*SPEED,vz=math.cos(yaw)*SPEED}
            effects.spawn(self.sparks,kart,color,-SIDE);effects.spawn(self.sparks,kart,color,SIDE)
        end
    end
    effects.advance(self.sparks,dt)
end
return M
