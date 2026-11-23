-- Listener model for the positional sounds (Sprint 4, S4-13). See docs/engineering/audio-sprint-4/05-spatial-audio.md.
--
-- What this is: a plain stereo model. The listener has a position on the ground plane and the direction of the screen's right, which is taken from the CAMERA (what the player sees). The
-- position is the player's KART during the race (the chase camera sits 7 to 17 m behind it, 12 m on the recorded lap, and the mix has always been balanced from the kart) and the CAMERA while
-- the intro presenter owns the picture. A sound at a position gets
--   * a pan (-1 = left speaker, +1 = right speaker, the sound system's constant-power law) from the sideways offset of the source in the listener's frame,
--   * a distance gain (the law the game always used: (1 - d/radius)^2),
--   * for rivals optionally a gentle "behind" cue (a little quieter) and a very small Doppler shift of the pitch.
-- What it is not: HRTF, head shadowing, occlusion or any 3D audio engine. Stereo cannot tell front from behind; the model does not pretend to.
--
-- Coordinates: the ground plane is x/z, y is up (Defold, right-handed). The kart's heading is f = (sin yaw, cos yaw); screen-right is r = f x up = (-cos yaw, sin yaw), i.e. -x when the kart
-- faces +z. (Until S4-13 the pan law used +cos yaw: a source on the screen's left came out of the right speaker.)
local M={}
M.PAN_RADIUS=8          -- metres: a source closer than this pans less than its direction says (no jump at zero distance: the pan is 0 at the listener)
M.BEHIND=.2             -- the gain a source straight behind the listener loses (0 = none); front and sides are untouched
M.DOPPLER=.001          -- pitch per m/s of closing speed (0.1 % per m/s): a rival closing at 20 m/s is 2 % higher. Real Doppler at that speed would be about 6 %, so this is a hint, not an effect
M.DOPPLER_MAX=.025
M.CAMERA="/camera"

local function finite(v) return type(v)=="number" and v==v and v~=math.huge and v~=-math.huge end
local function clamp(v,low,high) return v<low and low or v>high and high or v end

function M.new() return {valid=false,source="none",x=0,z=0,rx=1,rz=0,fx=0,fz=1,vx=0,vz=0,kart=nil} end

-- Set the pose from a position and the horizontal direction of the screen's right. Anything that is not a finite, usable direction leaves the old pose alone and returns false.
function M.aim(l,x,z,rx,rz,source)
    if not (finite(x) and finite(z) and finite(rx) and finite(rz)) then return false end
    local length=math.sqrt(rx*rx+rz*rz)
    if length<.3 then return false end                  -- the right vector is (nearly) vertical: no usable horizontal direction
    rx,rz=rx/length,rz/length
    l.x,l.z,l.rx,l.rz=x,z,rx,rz
    l.fx,l.fz=rz,-rx                                    -- forward = up x right in the ground plane (right = (-fz, fx))
    l.valid,l.source=true,source or "camera"
    return true
end

function M.from_kart(l,k)
    if type(k)~="table" or not finite(k.x) or not finite(k.z) or not finite(k.yaw) then return false end
    local ok=M.aim(l,k.x,k.z,-math.cos(k.yaw),math.sin(k.yaw),"kart")
    if ok then l.vx,l.vz=finite(k.vx) and k.vx or 0,finite(k.vz) and k.vz or 0 end
    return ok
end

-- The rotation of a unit quaternion (x, y, z, w) applied to the vector (vx, vy, vz).
local function rotate(q,vx,vy,vz)
    local qx,qy,qz,qw=q.x,q.y,q.z,q.w
    local tx,ty,tz=qy*vz-qz*vy+qw*vx,qz*vx-qx*vz+qw*vy,qx*vy-qy*vx+qw*vz
    return vx+2*(qy*tz-qz*ty),vy+2*(qz*tx-qx*tz),vz+2*(qx*ty-qy*tx)
end
M.rotate=rotate

-- Camera pose: position p {x, y, z} and orientation q {x, y, z, w} as the game object holds them. The camera's local +x is the screen's right (view space), so the sideways axis is
-- read straight off the orientation and no handedness is assumed. The listener sits at the camera.
local function fields(p,q) return p.x,p.z,q.x,q.y,q.z,q.w end       -- the engine's vector3 and quat are USERDATA (not tables): only field access works on both, so it is tried, not type-checked
function M.from_camera(l,p,q)
    local ok,px,pz,qx,qy,qz,qw=pcall(fields,p,q)
    if not (ok and finite(px) and finite(pz) and finite(qx) and finite(qy) and finite(qz) and finite(qw)) then return false end
    local length=math.sqrt(qx*qx+qy*qy+qz*qz+qw*qw)
    if length<.5 then return false end
    local rx,_,rz=rotate({x=qx/length,y=qy/length,z=qz/length,w=qw/length},1,0,0)
    return M.aim(l,px,pz,rx,rz,"camera")
end

local function read(id) return go.get_world_position(id),go.get_world_rotation(id) end

-- Bring the listener up to date. The orientation is the real camera's if the engine gives its pose, else the kart's heading. The position is the kart's, unless `at_camera` (the intro
-- presenter flies the camera) says the camera is the listener. `kart` also supplies the speed (for Doppler: the camera follows the kart) and is remembered, so that M.of() can tell which
-- kart this listener belongs to. Returns the source: "camera" (camera pose), "camera+kart" (camera heading at the kart), "kart" (no camera) or nil (nothing usable). Never raises.
function M.sync(l,kart,at_camera,id)
    local ok,p,q=pcall(read,id or M.CAMERA)
    local source
    if ok and M.from_camera(l,p,q) then
        source="camera"
        if not at_camera and type(kart)=="table" and finite(kart.x) and finite(kart.z) then
            l.x,l.z=kart.x,kart.z;source="camera+kart"
        end
    elseif M.from_kart(l,kart) then source="kart"
    elseif not l.valid then return nil
    else source=l.source end
    l.source=source
    if type(kart)=="table" then
        l.kart=kart
        l.vx,l.vz=finite(kart.vx) and kart.vx or 0,finite(kart.vz) and kart.vz or 0
    end
    return source
end

-- The shared listener of the human player, kept by the audio session; sounds attached to that kart's perspective use it, everybody else gets a kart-based one.
M.main=M.new()
local scratch=M.new()
function M.of(player)
    if type(player)~="table" then return nil end
    if player.rx then return player end
    if M.main.valid and M.main.kart==player then return M.main end
    if M.from_kart(scratch,player) then scratch.kart=player;return scratch end
    return nil
end

-- distance, sideways offset (+ = the screen's right), distance along the viewing direction (+ = in front)
function M.locate(l,x,z)
    local dx,dz=x-l.x,z-l.z
    return math.sqrt(dx*dx+dz*dz),dx*l.rx+dz*l.rz,dx*l.fx+dz*l.fz
end

function M.pan(l,x,z)
    local d,lateral=M.locate(l,x,z)
    return clamp(lateral/math.max(M.PAN_RADIUS,d),-1,1)
end

-- The share of its level a source keeps for its direction: 1 in front and at the sides, 1 - behind straight behind the listener.
function M.behind_factor(l,x,z,behind)
    if not behind or behind<=0 then return 1 end
    local d,_,along=M.locate(l,x,z)
    if d<1e-6 or along>=0 then return 1 end
    return 1-behind*(-along/d)
end

-- gain, pan of a sound at `position` (x, z) for `who` (a listener, or a kart table); `behind` (0..1, default 0) takes that much off a source straight behind the listener.
function M.spatial(who,position,radius,behind)
    local l=M.of(who)
    if not l or type(position)~="table" or not finite(position.x) or not finite(position.z) or not (finite(radius) and radius>0) then return 0,0 end
    local d,lateral=M.locate(l,position.x,position.z)
    return (1-math.min(1,d/radius))^2*M.behind_factor(l,position.x,position.z,behind),clamp(lateral/math.max(M.PAN_RADIUS,d),-1,1)
end

-- The older world sounds (ambience emitters, weather, rival tyres) keep the loudness they were mixed with, measured from the PLAYER'S KART, and take only their direction from the listener: gain,
-- pan of a sound at `position` for the kart `player`. Same as M.spatial when the listener sits on the kart.
function M.ambient(player,position,radius)
    local l=M.of(player)
    if not l or type(player)~="table" or type(position)~="table" or not (finite(position.x) and finite(position.z) and finite(radius) and radius>0) then return 0,0 end
    if not (finite(player.x) and finite(player.z)) then return 0,0 end
    local dx,dz=position.x-player.x,position.z-player.z
    local d=math.sqrt(dx*dx+dz*dz)
    return (1-math.min(1,d/radius))^2,M.pan(l,position.x,position.z)
end

-- Pitch factor of a moving source (velocity vx, vz) for the listener's own velocity: closing = higher, receding = lower, small and bounded. Zero distance has no direction, so the
-- effect fades out inside PAN_RADIUS.
function M.doppler(l,x,z,vx,vz)
    if not (finite(vx) and finite(vz)) then return 1 end
    local dx,dz=x-l.x,z-l.z
    local d=math.sqrt(dx*dx+dz*dz)
    if d<1e-6 then return 1 end
    local receding=((vx-l.vx)*dx+(vz-l.vz)*dz)/math.max(d,M.PAN_RADIUS)       -- m/s along the line between them, + = moving apart
    return 1-clamp(M.DOPPLER*receding,-M.DOPPLER_MAX,M.DOPPLER_MAX)*math.min(1,d/M.PAN_RADIUS)
end
return M
