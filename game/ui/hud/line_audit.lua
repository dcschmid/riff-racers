-- Development-only measuring tool (racing.menu_probe=1 plus racing.hud_line_audit=1; nothing loads it in normal play).
-- UI sprint 2, package 09: does the HUD stand on the racing line? Every few frames the road ahead of the player (the centre line and both
-- edges, `NEAR` metres of it) is projected through the real race camera into the HUD canvas and tested against the content boxes of the
-- clusters (layout.scrim_box for the four corners, the box of the drawn map). It prints, every INTERVAL HUD seconds:
--   HUD_LINE t=<s> frames=<n> curve_frames=<n> centre=TL:<n>,TR:<n>,BL:<n>,BR:<n>,MM:<n> edge=... curve_centre=... (frames in which at least one sample of the
--   road within NEAR metres lies inside that cluster's box; "centre" = the centre line, "edge" = either road edge; "curve_*" only while the road ahead turns by
--   more than CURVE radians within CURVE_LOOK metres)
-- The camera matrices come from camera.get_view / camera.get_projection (the world pass uses the same); the 3D view fills the window, so NDC maps linearly onto the
-- frame rectangle of common/frame.lua (the HUD canvas coordinates of the window edges). The guidance arrow (BC) is not counted: it stands above the kart on purpose.
local layout=require "game.ui.hud.layout"
local M={}
local CAMERA="main:/camera#camera"
local NEAR=70                 -- metres of road projected: the ones a driver steers by
local CURVE,CURVE_LOOK=.35,45     -- a turn of 20 degrees within 45 m counts as a curve
local EVERY=6                     -- frames between two samples
local INTERVAL=10
local STEP=2.5                 -- metres between two projected points (the nodes of a track are further apart than that)
-- `MM` is the mini-map as it is drawn (the ribbon of size 105 plus the rim of a dot: 26 .. 146 units left of the right safe edge, +-60 around the vertical middle - 8). The other names are
-- earlier or alternative places, measured on the same frames: `MM_OLD` the place it had until package 09 (size 140 at the left safe edge: 8 .. 164 x -78 .. 78), `MM_R100` the old size
-- at the new place (right safe edge, 8 .. 164 left of it). Boxes are {x0,y0,x1,y1} from the MM anchor (right safe edge, vertical middle - 8), y up; `LEFT` names the candidates that hang
-- from the left safe edge instead.
local CANDIDATES={MM={-146,-60,-26,60},MM_OLD={8,-78,164,78},MM_R100={-164,-78,-8,78}}
local LEFT={MM_OLD=true}
-- `BL` is the Groove / Riff block as it is drawn at that moment (layout.scrim: 96 units high when quiet, more with the drift label or the Groove feed); `BL_MAX` is the fixed 276 x 160 box
-- of the first measurement of package 09, kept for comparison.
local NAMES={"TL","TR","BL","BL_MAX","BR","MM","MM_R100","MM_OLD"}
local function zeros() local t={} for _,n in ipairs(NAMES) do t[n]=0 end return t end
function M.new()
    return {frames=0,tick=0,curve_frames=0,centre=zeros(),edge=zeros(),curve_centre=zeros(),curve_edge=zeros(),next_print=INTERVAL,url=msg.url(CAMERA)}
end
-- Absolute content boxes {x0,y0,x1,y1} in canvas units for a frame at HUD scale `scale`.
function M.boxes(f,scale,v)
    local a=layout.anchors(f,scale)
    local out={}
    for _,name in ipairs(NAMES) do
        local box=CANDIDATES[name] or layout.scrim_box[name:sub(1,2)]
        if name=="BL" and v then
            local cx,cy,w,h=layout.scrim("BL",0,v)
            box={cx-w/2,cy-h/2,cx+w/2,cy+h/2}
        end
        local at=CANDIDATES[name] and (LEFT[name] and {layout.edges(f).l,a.MM[2]} or a.MM) or a[name:sub(1,2)]
        out[name]={at[1]+box[1]*scale,at[2]+box[2]*scale,at[1]+box[3]*scale,at[2]+box[4]*scale}
    end
    return out
end
local function inside(x,y,r) return x>=r[1] and x<=r[3] and y>=r[2] and y<=r[4] end
-- World point to HUD canvas coordinates, or nil behind the camera / outside the screen.
local function project(view,proj,f,x,y,z)
    local c=proj*view*vmath.vector4(x,y,z,1)
    if c.w<=.1 then return nil end
    local nx,ny=c.x/c.w,c.y/c.w
    if nx<-1 or nx>1 or ny<-1 or ny>1 then return nil end
    return f.x0+(nx*.5+.5)*(f.x1-f.x0),f.y0+(ny*.5+.5)*(f.y1-f.y0)
end
function M.step(a,session,id,f,scale,clock,v)
    a.tick=a.tick+1
    local race,track=session.race,session.track
    local d,k=race.drivers[id],session.karts[id]
    if a.tick%EVERY==0 and race.phase=="racing" and not race.paused and d and k and not d.finished and d.node and track.points then
        local view,proj=camera.get_view(a.url),camera.get_projection(a.url)
        local boxes=M.boxes(f,scale,v)
        local points=track.points
        local n=#points
        local half=(track.width or 24)/2
        local hit_centre,hit_edge=zeros(),zeros()
        local start=points[d.node]
        local yaw0=start.yaw or 0
        local curve=false
        local walked=0
        local prev=start
        for step=1,n do
            local p=points[(d.node+step-1)%n+1]
            local length=math.sqrt((p.x-prev.x)^2+(p.z-prev.z)^2)
            local pieces=math.max(1,math.ceil(length/STEP))
            for piece=1,pieces do
                local u=piece/pieces
                local at=walked+length*u
                if at>NEAR then break end
                local x,z,y=prev.x+(p.x-prev.x)*u,prev.z+(p.z-prev.z)*u,(prev.y or 0)+((p.y or 0)-(prev.y or 0))*u+.3
                local rx,rz=math.cos(p.yaw or 0),-math.sin(p.yaw or 0)       -- the right-hand side of the road (core/track/query.lua lane offset)
                for lane=-1,1 do
                    local cx,cy=project(view,proj,f,x+rx*lane*half,y,z+rz*lane*half)
                    if cx then
                        for _,name in ipairs(NAMES) do
                            if inside(cx,cy,boxes[name]) then
                                if lane==0 then hit_centre[name]=hit_centre[name]+1 else hit_edge[name]=hit_edge[name]+1 end
                            end
                        end
                    end
                end
            end
            walked=walked+length
            prev=p
            if walked>CURVE_LOOK and walked>NEAR then break end
            if walked<=CURVE_LOOK and p.yaw then
                local turn=math.abs((p.yaw-yaw0+math.pi)%(2*math.pi)-math.pi)
                if turn>CURVE then curve=true end
            end
        end
        -- control: the player's own kart must project onto the spot where the chase camera shows it (checked against a screenshot, see the probe notes)
        a.kart_x,a.kart_y=project(view,proj,f,k.x,(start.y or 0)+.5,k.z)
        a.frames=a.frames+1
        if curve then a.curve_frames=a.curve_frames+1 end
        for _,name in ipairs(NAMES) do
            if hit_centre[name]>0 then a.centre[name]=a.centre[name]+1;if curve then a.curve_centre[name]=a.curve_centre[name]+1 end end
            if hit_centre[name]+hit_edge[name]>0 then a.edge[name]=a.edge[name]+1;if curve then a.curve_edge[name]=a.curve_edge[name]+1 end end
        end
    end
    if clock>=a.next_print then
        a.next_print=clock+INTERVAL
        local function row(t) local out={} for _,name in ipairs(NAMES) do out[#out+1]=name..":"..t[name] end return table.concat(out,",") end
        print(string.format("HUD_LINE t=%d frames=%d curve_frames=%d centre=%s edge=%s curve_centre=%s curve_edge=%s kart=%d,%d",math.floor(clock),a.frames,a.curve_frames,
            row(a.centre),row(a.edge),row(a.curve_centre),row(a.curve_edge),a.kart_x or -1,a.kart_y or -1))
    end
end
return M
