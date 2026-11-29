-- How hard the tyres slide, as the SOUND follows it (Sprint 4, S4-17). Pure: no engine call, nothing read back by the simulation.
--
-- Until this package the drift loop was a switch: it started at once at 0.4 when the drift button took hold (k.drifting), stood at one level per boost tier whatever the kart did, and was cut
-- from 0.5 to 0.7 to nothing when the button went up (or flickered). Measured on real AI laps: the level had no relation to the slide (correlation -0.22 .. -0.61 on two tracks, -0.01 on the
-- third), a drift that hardly slid sounded as full as one that did, and a button that flickered off and on stopped and restarted the voice.
--
-- This model turns what the game already knows into ONE continuous level, 0..1, with a memory:
--   * the slide  |sideways speed| / speed  (the same ratio the tyre smoke uses; the sound and the smoke share the numbers of game/core/racers/tyres.lua: DRIFT_SLIP_FROM, DRIFT_SLIP_FULL,
--     DRIFT_FLOOR, DRIFT_TIER), so what is seen as a thick veil is heard as a hard slide;
--   * the boost tier (0..3) and the speed (nothing below a crawl);
--   * HOLD: a drift that flickers off and on again (the census of the smoke saw gaps of 0.1 s; real AI laps show gaps under 0.35 s) is one drift: the target ramps down over HOLD instead of
--     dropping, so the voice runs through the gap and nothing starts twice;
--   * UP / DOWN: the level follows its target with these time constants (fast in, slower out), so a drift swells and dies away; the loop is stopped only after it has been silent for LINGER.
-- Nothing is heard on a straight: no drift, no hold, no level.
local tyres=require "game.core.racers.tyres"
local M={}
M.FROM,M.FULL,M.FLOOR=tyres.DRIFT_SLIP_FROM,tyres.DRIFT_SLIP_FULL,tyres.DRIFT_FLOOR
M.TIER=tyres.DRIFT_TIER                 -- gain by boost tier 0..3: the longer a drift is held, the harder it sounds
M.SPEED_FROM,M.SPEED_FULL=3,15          -- m/s: nothing below the first, the full level from the second (the smoke's own ramp: tyres.SMOKE_FROM/SMOKE_FULL)
M.HOLD=.35                              -- s
M.UP,M.DOWN=.12,.16                     -- s: time constants of the level (a swell of about .3 s, a release of about .5 s; a jump of the target moves the level by at most 13 % in one frame)
M.TIER_TAU=.12                          -- s: how fast the level of the boost tier follows a new tier (it was a step of 0.1 in one frame)
M.SILENT,M.LINGER=.01,.4                -- a loop below SILENT is kept running (silent) for LINGER before it is stopped
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local function smooth01(x) x=x<0 and 0 or x>1 and 1 or x return x*x*(3-2*x) end
-- The sideways slide of a kart as a share of its speed: its velocity across the nose (0 below 3.5 m/s, and for a kart table without velocity: a fixture, a probe).
function M.slide_of(k)
    local speed=k.speed or 0
    if speed<3.5 or type(k.vx)~="number" or type(k.vz)~="number" or type(k.yaw)~="number" then return 0 end
    return math.abs(k.vx*math.cos(k.yaw)-k.vz*math.sin(k.yaw))/speed
end
-- The level a drift has at this slide, tier and speed.
function M.intensity(slide,tier,speed)
    local share=M.FLOOR+(1-M.FLOOR)*smooth01((slide-M.FROM)/(M.FULL-M.FROM))
    return (M.TIER[tier] or 1)*share*clamp((speed-M.SPEED_FROM)/(M.SPEED_FULL-M.SPEED_FROM),0,1)
end
function M.new() return {level=0,target=0,hold=0,tier=0,tier_level=0,idle=0,active=false,pressed=false,started=false,ended=false,resumed=false,drifts=0,resumes=0,last=0} end
-- One step. `k` is the kart (read only); `enabled` is false while the race is not running for it (countdown, finished): everything fades out at once.
-- Sets s.started / s.ended / s.resumed for this step only: a drift began, its sound has run out, a drift came back inside the hold.
function M.step(s,dt,k,enabled)
    local grounded=k.grounded~=false
    local drifting=enabled and k.drifting and grounded and true or false
    s.started,s.ended,s.resumed=false,false,false
    if drifting then
        if not s.pressed then                               -- the button (and the grip of a drift) took hold: a new drift, or the same one coming back inside the hold
            s.drifts=s.drifts+1
            if s.active then s.resumed=true;s.resumes=s.resumes+1 else s.started=true;s.active=true end
        end
        s.pressed=true
        s.hold=M.HOLD;s.tier=k.drift_tier or 0
        s.last=M.intensity(M.slide_of(k),s.tier,k.speed or 0)
        s.target=s.last
    else
        s.pressed=false
        if not enabled or not grounded then s.hold=0 else s.hold=math.max(0,s.hold-dt) end
        -- the memory: the last target ramps down to nothing over HOLD (a flicker costs a dip, not a restart; a release is a short decay of its own)
        s.target=s.hold>0 and s.last*s.hold/M.HOLD or 0
        if s.active and s.hold<=0 then s.active=false;s.ended=true end
    end
    s.level=s.level+(s.target-s.level)*(1-math.exp(-dt/(s.target>s.level and M.UP or M.DOWN)))
    s.tier_level=s.tier_level+(((drifting or s.hold>0) and s.tier or 0)-s.tier_level)*(1-math.exp(-dt/M.TIER_TAU))
    if s.level>M.SILENT or s.target>0 then s.idle=0 else s.idle=s.idle+dt end
    return s.level
end
-- Should the drift loop run: while it is audible, and for LINGER after it has gone silent if it is already running.
function M.keep(s,running) return s.level>M.SILENT or (running and s.idle<M.LINGER) end
return M
