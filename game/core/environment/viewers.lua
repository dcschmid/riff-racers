-- The karts whose surroundings must be alive (Sprint 3, AP-19): the places a camera looks at. Until AP-19 the distance rules of the scenery (life.lua: which props are shown, fx.lua: which flames and plumes
-- play) measured the distance to kart 1 only; in co-op split screen the second player's surroundings were judged by the FIRST player's position, so a prop near player 2 but far from player 1 was hidden or dead.
--   a spectator or capture target (`session.devcap_target`)  -> that kart only (as before)
--   otherwise every human kart (`session.humans[].entrant_id`)  -> in single player exactly kart 1, in co-op both
--   without humans                                              -> kart 1 (as before)
-- Pure reading; the list is a table the caller keeps and hands back, so a frame creates no garbage.
local M={}
function M.list(session,out)
    out=out or {}
    local n=0
    local karts=session.karts
    local target=session.devcap_target
    if target then
        local k=karts[target]
        if k then n=1;out[1]=k end
    else
        local humans=session.humans
        if humans then
            for _,h in pairs(humans) do
                local k=karts[h.entrant_id or 1]
                if k then n=n+1;out[n]=k end
            end
        end
        if n==0 and karts[1] then n=1;out[1]=karts[1] end
    end
    for i=#out,n+1,-1 do out[i]=nil end
    return out,n
end
-- The squared distance (in the ground plane) from the point (x, z) to the nearest viewer.
function M.d2(list,n,x,z)
    local best=1e18
    for i=1,n do
        local k=list[i]
        local dx,dz=x-k.x,z-k.z
        local d=dx*dx+dz*dz
        if d<best then best=d end
    end
    return best
end
-- The nearest viewer to (x, z) and its squared distance.
function M.nearest(list,n,x,z)
    local best,at=1e18,nil
    for i=1,n do
        local k=list[i]
        local dx,dz=x-k.x,z-k.z
        local d=dx*dx+dz*dz
        if d<best then best,at=d,k end
    end
    return at,best
end
return M
