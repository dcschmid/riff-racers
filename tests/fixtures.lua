-- Synthetic stadium-loop tracks for engine tests: independent of any authored circuit.
-- A loop of two straights and two semicircles, with optional height profile, hazards, zones and routes.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local M={}
local function smooth(f) return f*f*(3-2*f) end

-- opts: length (straight), radius, step, width, rise (metres climbed on the first straight and
-- lost again on the back straight), hazards, grip_zones, conveyors, boost_pads, shortcuts, speed
function M.loop(opts)
    opts=opts or {}
    local L,R,step=opts.length or 140,opts.radius or 45,opts.step or 6
    local points,function_y={},nil
    local total=2*L+2*math.pi*R
    local function add(x,z,s)
        local y=nil
        if opts.rise then
            local f=s/total
            -- climb over the first 0.3 of the lap, hold, descend over 0.5..0.8
            local h=f<.3 and smooth(f/.3) or f<.5 and 1 or f<.8 and 1-smooth((f-.5)/.3) or 0
            y=math.floor(opts.rise*h*1000+.5)/1000
        end
        points[#points+1]={x=x,z=z,speed=opts.speed or 22,width=opts.width or 14,y=y}
    end
    local s=0
    for d=0,L-step/2,step do add(0,d,s); s=s+step end                      -- north straight
    local arc_n=math.max(4,math.floor(math.pi*R/step))
    for i=0,arc_n-1 do                                                      -- east semicircle (right turn)
        local th=math.pi-(i+.5)/arc_n*math.pi
        add(R+R*math.cos(th),L+R*math.sin(th),s); s=s+math.pi*R/arc_n
    end
    for d=0,L-step/2,step do add(2*R,L-d,s); s=s+step end                  -- south straight
    for i=0,arc_n-1 do
        local th=-(i+.5)/arc_n*math.pi
        add(R+R*math.cos(th),R*math.sin(th),s); s=s+math.pi*R/arc_n
    end
    local n=#points
    local gates={}
    for k,node in ipairs({1,math.floor(n*.25),math.floor(n*.5),math.floor(n*.75)}) do gates[k]={id="gate_"..k,order=k,node=node} end
    local spawns={}
    for k=1,12 do spawns[k]={id="driver_"..k,node=n-math.floor((k-1)/2)%3,lane=((k-1)%2==0 and -1 or 1)*(k>6 and 4.9 or 2.1)} end
    local respawns={}
    for i=1,n,7 do respawns[#respawns+1]={id="respawn_"..i,node=i,kind="interval"} end
    for _,g in ipairs(gates) do respawns[#respawns+1]={id="gate_r"..g.node,node=g.node,kind="gate"} end
    table.sort(respawns,function(a,b) return a.node<b.node end)
    local dedup,last={},nil
    for _,r in ipairs(respawns) do if r.node~=last then dedup[#dedup+1]=r end; last=r.node end
    local track={id=opts.id or "fixture",world_id="metal",laps=opts.laps or 2,max_grid_size=12,width=opts.width or 14,shoulder=4,
        points=points,checkpoints=gates,finish="gate_1",spawns=spawns,boost_pads=opts.boost_pads or {},ramps=opts.ramps or {},
        landing_zones={},timed_hazards=opts.hazards or {},pulse_lanes={},shortcuts=opts.shortcuts or {},respawns=dedup,
        music_triggers={},remix_triggers={},art_zones={{id="a",name="A",nodes={1,n},idea="x"}},
        grip_zones=opts.grip_zones,conveyors=opts.conveyors}
    return track,n
end

-- A minimal ground environment for pure kart tests: flat terrain at `base`.
function M.flat(base)
    return {surface=function() return "road" end,ground=function() return base or 0,0 end}
end

return M
