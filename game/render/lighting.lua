-- Per-frame shader light data for the stylized world: key/fill/haze palette, the 6
-- nearest practical light pools and twelve oriented kart contact shadows.
-- Reads the shared session bridge; no gameplay state is modified.
local bridge=require "game.core.session"
local presentation=require "game.core.audio.presentation"
local quality=require "game.render.quality"
local depth=require "game.core.environment.depth"
local M={}
local POOLS,KARTS=6,12
local far=vmath.vector4(0,-1000,0,1)
local dark=vmath.vector4(0,0,0,0)
local function v4(t,w) return vmath.vector4(t[1],t[2],t[3],w or t[4] or 1) end
-- How much of its light a pool gives now, 0..1. A pool tied to standing water is only there for the glint of the wet road shader: `puddle` = the node of the puddle it belongs to (Cathedral
-- Circuit, Razorline Riot), it shines as far as that puddle is filled. A dry road, or a quality tier without road reflections, has no glint.
local function shine(anchor,session,reflecting)
    local rule=anchor.rule
    if rule.puddle then
        local p=reflecting and anchor.puddle and session.puddles and session.puddles[anchor.puddle]
        return p and p.fill or 0
    end
    return 1
end

local function build(session)
    local rig=session.world.environment.lighting
    local anchors={}
    for _,item in ipairs(session.track.landmarks or {}) do
        local rule=item.asset and rig.rules[item.asset]
        if rule and item.position then
            local yaw=item.yaw or 0; local c,s=math.cos(yaw),math.sin(yaw)
            local o=rule.offset; local p=item.position
            anchors[#anchors+1]={x=p.x+o[1]*c+o[3]*s,y=(p.y or 0)+o[2],z=p.z-o[1]*s+o[3]*c,rule=rule}
        end
    end
    for _,pool in ipairs(rig.pools or {}) do
        anchors[#anchors+1]={x=pool.position[1],y=pool.position[2],z=pool.position[3],rule=pool}
    end
    -- Track-authored pools (generated beside the scenery, so they move with the layout).
    for _,pool in ipairs(session.track.light_pools or {}) do
        anchors[#anchors+1]={x=pool.position[1],y=pool.position[2],z=pool.position[3],rule=pool}
    end
    -- The track's atmosphere profile may add light pools for its glazed bays (Sprint 3, AP-14, game/core/environment/depth.lua): ranked with all the others, no music entry.
    for _,pool in ipairs(depth.accents(session.track)) do
        anchors[#anchors+1]={x=pool.position[1],y=pool.position[2],z=pool.position[3],rule=pool}
    end
    if rig.boost_pad then
        local points=session.track.points
        for _,pad in ipairs(session.track.boost_pads or {}) do
            local p=points[pad.node]
            anchors[#anchors+1]={x=pad.x or p.x,y=(pad.y or p.y or 0)+rig.boost_pad.height,z=pad.z or p.z,rule=rig.boost_pad}
        end
    end
    for i,a in ipairs(anchors) do
        a.pos=vmath.vector4(a.x,a.y,a.z,a.rule.radius)
        a.color=v4(a.rule.color,a.rule.intensity)
        a.priority=a.rule.priority or 1
        a.phase=i*1.618
        if a.rule.puddle then for index,p in ipairs(session.puddles or {}) do if p.node==a.rule.puddle then a.puddle=index end end end
    end
    local state={session=session,rig=rig,anchors=anchors,order={},
        pool_pos={},pool_col={},pool_own={},kart_pos={},kart_dir={}}
    for i=1,POOLS do state.pool_pos[i]=far; state.pool_col[i]=dark end
    for i=1,KARTS do state.kart_pos[i]=far; state.kart_dir[i]=vmath.vector4(0,1,1,1) end
    return state
end

function M.init(constants)
    -- Static palette defaults remain valid before a session exists.
    constants.pool_pos={far,far,far,far,far,far}
    constants.pool_col={dark,dark,dark,dark,dark,dark}
    constants.grid=vmath.vector4(0,0,0,0)
    constants.kart_pos={}
    for i=1,KARTS do constants.kart_pos[i]=far end
    local direction=vmath.vector4(0,1,1,1)
    constants.kart_dir={}
    for i=1,KARTS do constants.kart_dir[i]=direction end
end

local function by_distance(a,b) return a.distance<b.distance end
function M.apply(self,constants,inverse_view,player_slot)
    local camera=vmath.vector3(inverse_view.m03,inverse_view.m13,inverse_view.m23)
    constants.cam_world=vmath.vector4(camera.x,camera.y,camera.z,1)
    local session=bridge.presentation or bridge.current
    if not session then
        local stage=bridge.showcase
        if not stage then return end
        local rig=stage.rig
        constants.key_dir=v4(rig.key_dir,0);constants.key_color=v4(rig.key_color)
        constants.shade_color=v4(rig.shade_color);constants.fill_color=v4(rig.fill_color)
        constants.haze_warm=v4(rig.haze_warm)
        constants.haze=vmath.vector4(rig.haze.start,rig.haze.finish,rig.haze.max,0)
        local positions,colors={},{ }
        for i=1,POOLS do
            local p=stage.pools[i]
            positions[i]=p and v4(p.position,p.radius) or far
            colors[i]=p and v4(p.color,p.intensity*(1+.04*math.sin(stage.time*2))) or dark
        end
        constants.pool_pos=positions;constants.pool_col=colors
        constants.grid=vmath.vector4(stage.shadow and 1 or 0,0,0,0)
        if stage.shadow then
            local s=stage.shadow
            constants.kart_pos[1]=v4(s.position)
            constants.kart_dir[1]=vmath.vector4(math.sin(s.yaw),math.cos(s.yaw),1.48,.88)
        end
        return
    end
    if not session.world.environment.lighting then return end
    local state=self.lighting
    if not state or state.session~=session then state=build(session); self.lighting=state
        local rig=state.rig
        local k=vmath.normalize(vmath.vector3(rig.key_dir[1],rig.key_dir[2],rig.key_dir[3]))
        constants.key_dir=vmath.vector4(k.x,k.y,k.z,0)
        constants.key_color=v4(rig.key_color,1)
        constants.shade_color=v4(rig.shade_color,1)
        constants.fill_color=v4(rig.fill_color,1)
        constants.haze_warm=v4(rig.haze_warm)
        constants.haze=vmath.vector4(rig.haze.start,rig.haze.finish,rig.haze.max,0)
    end
    -- Rank pools around a point ahead of the player so upcoming lamps fade in early.
    -- Landmark priority divides distance: focal sources are chosen from farther away. A pool that shines less stands further back, one that gives no light takes no slot from a torch:
    -- the order is continuous, so nothing pops when the first puddle fills.
    local energy,_,pulse=presentation.values(session)
    local time=session.clock.time or 0
    local participant=player_slot and session.humans[player_slot]
    local player=session.karts[session.devcap_target or (participant and participant.entrant_id) or 1]
    local ahead=state.rig.focus_ahead or 0
    local fx=player.x+math.sin(player.yaw)*ahead
    local fz=player.z+math.cos(player.yaw)*ahead
    local order=state.order
    local tier=quality.current()
    local reflecting=(tier.reflections or 1)>=1
    for i,a in ipairs(state.anchors) do
        local dx,dz=a.x-fx,a.z-fz
        a.shine=shine(a,session,reflecting)
        a.distance=a.shine>0 and math.min(1e6,math.sqrt(dx*dx+dz*dz)/(a.priority*a.shine)) or 1e6; order[i]=a
    end
    table.sort(order,by_distance)
    -- The next-ranked pool fades the last one in: switching never pops on screen.
    -- Quality light budget: only the nearest `lights` pools are evaluated per pixel (fewer on lower tiers).
    local budget=math.max(1,math.min(POOLS,tier.lights))
    local cutoff=order[budget+1] and order[budget+1].distance or 1e6
    for i=1,POOLS do
        local a=order[i]
        if i>budget then state.pool_pos[i]=far;state.pool_col[i]=dark
        elseif a then
            local fade=math.min(1,math.max(0,(cutoff-a.distance)/8))
            -- Restrained life: stage pools breathe with section energy/beat, furnaces flicker.
            local music=a.rule.music
            local level=music and (1-music.energy+music.energy*math.min(1.4,energy)+music.pulse*pulse) or 1
            if a.rule.flicker and not require("game.core.preferences.runtime").get("accessibility.reduced_flashing") then level=level*(1+a.rule.flicker*math.sin(time*11+a.phase)*math.sin(time*4.3+a.phase*2)) end
            state.pool_pos[i]=a.pos
            local own=state.pool_own[i]                -- the colour of the slot, one vector for the whole race
            if not own then own=vmath.vector4();state.pool_own[i]=own end
            own.x,own.y,own.z,own.w=a.color.x,a.color.y,a.color.z,a.color.w*fade*level*a.shine
            state.pool_col[i]=own
        end
    end
    constants.pool_pos=state.pool_pos; constants.pool_col=state.pool_col
    local shadow=state.rig.shadow
    for i=1,KARTS do
        local k=session.karts[i]
        if k then
            -- each kart keeps its own two vectors, rewritten every frame (the constant buffer copies them)
            local at,facing=state.kart_pos[i],state.kart_dir[i]
            if at==far then
                at=vmath.vector4(0,0,0,1);state.kart_pos[i]=at
                facing=vmath.vector4(0,1,shadow.half_length,shadow.half_width);state.kart_dir[i]=facing
            end
            at.x,at.y,at.z=k.x,k.y+shadow.ground_offset,k.z
            facing.x,facing.y=math.sin(k.yaw),math.cos(k.yaw)
        end
    end
    constants.grid=vmath.vector4(#session.karts,0,0,0)
    constants.kart_pos=state.kart_pos; constants.kart_dir=state.kart_dir
end
return M
