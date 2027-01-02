-- The scene of tools/driver_sync.py: the twelve pairs on a fixed drive, moved by game/core/racers/view.lua exactly as in a race. Only the race itself is replaced by made-up karts.
-- Everything is read at the start of the next picture, before the view moves anything: these are the bones and wheels of the picture that was just drawn.
local view=require "game.core.racers.view"
local motion=require "game.core.racers.driver_motion"
local definitions=require "game.core.racers.definitions"
local events=require "game.core.audio.events"
local facts=require "facts"
local M={}
local V=vmath.vector3
local DT=1/60
local mode,folder=sys.get_config_string("sync.mode","check"),sys.get_config_string("sync.pictures","")
local dt,faults=DT,0
local function out(...) print("SYNC\t"..table.concat({...},"\t")) end
local function check(name,good,text) if not good then faults=faults+1 end;out(good and "PASS" or "FAIL",name,text or "") end
local function num(v,n) return string.format("%."..(n or 3).."f",v) end
local function picture(name) print("SHOT "..name);msg.post("main:/loader#script","shot");coroutine.yield() end

-- The drive: name, seconds, what the kart does. s = seconds since the part began. steer > 0 is left. `hit` and `rival` are events at its first picture.
local function wave(s) return .5+.35*math.sin(s*6) end
local DRIVE={
    {"neutral",.8},{"full left",.9,steer=function() return 1 end},{"from left to right",.9,steer=function() return -1 end},{"neutral",.7},
    {"half left, always moving",1.2,steer=wave},{"half right, always moving",1.2,steer=function(s) return -wave(s) end},
    {"drift left",.9,steer=function() return .8 end,drift=true},{"out of the drift, left",.5,steer=function() return .8 end},{"drift right",.9,steer=function() return -.8 end,drift=true},{"neutral",.6},
    {"jump",.9,air=true},{"landing",.7},{"jump while steering",.8,air=true,steer=function() return .9 end},{"landing while steering",.6,steer=function() return .9 end},{"neutral",.6},
    {"boost",.7,boost=true},{"boost while steering",.7,boost=true,steer=function() return -1 end},{"neutral",.7},
    {"hit from the left",.8,hit=1},{"hit from the right while steering left",.8,hit=-1,steer=function() return 1 end},{"neutral",.6},
    {"braking",.8,accel=-14},{"reverse",.8,speed=-3},{"accelerating",.9,accel=12,speed=0},{"rammed by a rival",2.6,rival=true},{"neutral",.5}}
local LONG=0;for _,p in ipairs(DRIVE) do LONG=LONG+p[2] end
local function part(t) for i,p in ipairs(DRIVE) do if t<p[2] then return p,t,i end;t=t-p[2] end;local p=DRIVE[#DRIVE];return p,p[2],#DRIVE end
local function ground(s,long) return s<long and 5*s*(long-s)*1.2 or 0 end

local fields={}
-- A field of pairs with a clock of its own (`late` shifts the drive) on the spots `at`.
local function field(names,at,late)
    local entries={};for i,n in ipairs(names) do entries[i]={driver=n,kart=definitions.driver(n).fixed_kart} end
    local f={names=names,at=at,late=late or {},part={},joints={},clip={},since={},karts={},state=view.new(vmath.vector4(.08,.105,.185,1),entries,1),t=0}
    for i,n in ipairs(names) do
        local e=f.state.entries[i]
        f.karts[i]={x=0,z=0,y=0,yaw=0,speed=10,visual_steer=0,roll=0,grounded=true,boost_time=0,drifting=false,surface="road",brake=0}
        local own={column=model.get_go(e.kart_url,"steering_column"),chassis=model.get_go(e.kart_url,"chassis"),steer=model.get_go(e.kart_url,"steer_fl"),pelvis=model.get_go(e.driver_url,"pelvis"),head=model.get_go(e.driver_url,"head"),L={},R={}}
        for _,side in ipairs({"L","R"}) do for _,finger in ipairs({"index","middle","ring","pinky","thumb"}) do for j=1,2 do table.insert(own[side],model.get_go(e.driver_url,finger.."_0"..j.."."..side)) end end end
        f.joints[i],f.since[i]=own,0
    end
    f.session={karts=f.karts,race={phase="racing",paused=false,drivers={}},bus=events.new(),humans={}}
    view.reset(f.state);fields[#fields+1]=f
    return f
end
local function drop(f) for i,o in ipairs(fields) do if o==f then table.remove(fields,i);break end end;for _,root in ipairs(f.state.objects) do go.delete(root,true) end end
local function drive(f)
    for i,k in ipairs(f.karts) do
        local p,s,n=part(math.max(0,f.t-(f.late[i] or 0)))
        local first=f.part[i]~=n;f.part[i]=n
        k.visual_steer=p.steer and p.steer(s) or 0;k.drifting=p.drift or false;k.boost_time=p.boost and 1 or 0
        if p.speed and first then k.speed=p.speed elseif p.accel then k.speed=math.max(1,k.speed+p.accel*dt) elseif not p.speed then k.speed=k.speed+(12-k.speed)*math.min(1,dt*1.5) end
        k.grounded=not p.air;k.y=p.air and ground(s,p[2]) or 0;k.vy=p.air and 6*(p[2]-2*s) or 0
        k.brake=p.accel and p.accel<0 and .5 or 0
        if first and p.hit then
            -- a wall on that side: the normal points from the wall to the kart (x is the kart's left)
            events.emit(f.session.bus,"wall_contact",{driver_id=i,impact_speed=6,nx=-p.hit,nz=0})
        elseif first and p.rival then events.emit(f.session.bus,"significant_collision",{driver_id=i,kind="kart",other_id=i%#f.karts+1,severity=.5,impact_speed=5}) end
    end
    view.step(f.state,f.session,dt)
    for i,root in ipairs(f.state.objects) do
        local at,k=f.at[i],f.karts[i]
        go.set_position(V(at.x,at.y+k.y+view.lift(f.state,i),0),root);go.set_rotation(vmath.quat_rotation_y(at.w or 0)*vmath.quat_rotation_x(view.pitch(f.state,i)),root)
        local clip=f.state.entries[i].motion.clip
        if clip~=f.clip[i] then f.before=f.before or {};f.before[i]=f.clip[i];f.clip[i],f.since[i]=clip,0 else f.since[i]=f.since[i]+dt end
    end
    f.t=f.t+dt
end

local function yaw(q) return 2*math.atan2(q.y,q.w) end
local function turn(a,b) return math.abs((math.deg(a-b)+180)%360-180) end
-- Distance of a point from the middle line of the rim (a closed line in the space of the steering column), metres.
local function from_rim(p,line)
    local best=1e9
    for i=1,#line do
        local a,b=line[i],line[i%#line+1];local dx,dy,dz=b[1]-a[1],b[2]-a[2],b[3]-a[3];local px,py,pz=p.x-a[1],p.y-a[2],p.z-a[3]
        local t=math.max(0,math.min(1,(px*dx+py*dy+pz*dz)/math.max(1e-12,dx*dx+dy*dy+dz*dz)));px,py,pz=px-t*dx,py-t*dy,pz-t*dz
        best=math.min(best,px*px+py*py+pz*pz)
    end
    return math.sqrt(best)
end
-- What one pair looks like in the picture that was just drawn.
local function read(f,i)
    local own,e,fact=f.joints[i],f.state.entries[i],facts.drivers[f.names[i]]
    local into=vmath.inv(go.get_world_transform(own.column));local r={}
    for _,side in ipairs({"L","R"}) do
        local best=1e9
        for _,id in ipairs(own[side]) do local p=go.get_world_position(id);best=math.min(best,from_rim(into*vmath.vector4(p.x,p.y,p.z,1),fact.rim)) end
        r[side]=best*1000
    end
    r.grip={};for _,side in ipairs({"L","R"}) do local p=go.get_world_position(own[side][1]);local q=into*vmath.vector4(p.x,p.y,p.z,1);r.grip[side]=V(q.x,q.y,q.z) end
    r.bone=yaw(go.get_rotation(own.steer));r.wheel=e.drawn_wheel or 0
    r.cursor=math.abs(go.get(e.driver_url,"cursor")-go.get(e.kart_url,"cursor"))
    r.clip,r.kart=go.get(e.driver_url,"animation"),go.get(e.kart_url,"animation")
    local seat=vmath.inv(go.get_world_transform(own.chassis))*go.get_world_transform(own.pelvis);r.seat=V(seat.m03,seat.m13,seat.m23)
    return r
end
-- The turn of the front wheels about the vertical axis, out of the rotation the view gave the model (yaw, then spin).
local function wheel_yaw(f) for _,e in ipairs(f.state.entries) do local q=go.get_rotation(e.wheels[1]);local x=vmath.rotate(q,V(1,0,0));e.drawn_wheel=math.atan2(-x.z,x.x) end end
local function grid(n,wide,dx,dy,w) local at={};for i=1,n do local c,r=(i-1)%wide,math.floor((i-1)/wide);at[i]={x=(c-(wide-1)/2)*dx,y=-r*dy,z=0,w=w} end;return at end

local function synchron()
    local names=definitions.order;local f=field(names,grid(12,12,4,0))
    local seats,worst,order={},{},{}
    local lag,lag_at,same,cursor,slip,lock,lock_at,slide,slide_at=0,"",true,0,0,0,"",0,""
    local grips,slides={},{}
    local even,was_even=0,false          -- slides and the turn of the front wheels only count in pictures of the usual length: a busy computer makes some longer, and then everything moves further
    local count,last_own=0,false
    for _=1,math.ceil(LONG/DT) do
        drive(f);local p,_,n=part(f.t-dt);local spin={}
        for i,e in ipairs(f.state.entries) do spin[i]=e.front_spin end
        local own=math.abs(dt-DT)<DT*.05
        coroutine.yield();wheel_yaw(f);count=count+1;was_even=own and last_own;last_own=own;if was_even then even=even+1 end
        for i,name in ipairs(names) do
            local r,e=read(f,i),f.state.entries[i]
            local leave=facts.drivers[name].leave[f.clip[i]]
            local was=f.before and f.before[i];local blending=f.since[i]<(motion.BLEND[f.clip[i]] or .1)+.035
            if blending and was then leave=(leave or "")..(facts.drivers[name].leave[was] or "") end
            local key=p[1]..(blending and " (crossing over)" or "")
            local w=worst[key];if not w then w={mm=0,n=n+(blending and .5 or 0)};worst[key]=w;order[#order+1]=key end
            for _,side in ipairs({"L","R"}) do if not (leave and leave:find(side)) and r[side]>w.mm then w.mm,w.who=r[side],name..", "..(was or "?").." > "..f.clip[i] end end
            local off=turn(r.bone,r.wheel);if off>lag then lag,lag_at=off,p[1]..", "..name end
            same=same and (r.clip==r.kart or (motion.is_reaction(f.clip[i]) and r.kart==hash("drive_idle")));cursor=math.max(cursor,r.cursor)
            -- (up to half a degree is left of the table of 65 cursors a kart has for its steering: Jax' clip hardly turns just before full lock)
            if was_even and motion.GUIDED[f.clip[i]] and f.clip[i]~="jump_airborne" and f.since[i]>motion.BLEND[f.clip[i]]+.06 then
                local off=turn(r.bone,math.rad(definitions.data.karts[definitions.driver(name).fixed_kart].steer.lock)*e.motion.steer);if off>lock then lock,lock_at=off,p[1]..", "..name end
            end
            -- how far a hand slides along the rim from one picture to the next (seen from the steering wheel)
            for _,side in ipairs({"L","R"}) do
                local key=i..side;local last=grips[key];grips[key]=r.grip[side]
                if last and was_even and not (leave and leave:find(side)) then local d=vmath.length(r.grip[side]-last)*1000;local w=slides[p[1]] or 0;slides[p[1]]=math.max(w,d);if d>slide then slide,slide_at=d,p[1]..", "..name..", "..(was or "?").." > "..f.clip[i] end end
            end
            if not blending and f.clip[i]=="drive_idle" then seats[i]=seats[i] or r.seat;slip=math.max(slip,vmath.length(r.seat-seats[i])*1000) end
        end
    end
    for _,p in ipairs(DRIVE) do if slides[p[1]] then out("SLIDE",p[1],num(slides[p[1]],1).." mm a picture");slides[p[1]]=nil end end
    local all,cross=0,0
    for _,key in ipairs(order) do local w=worst[key];out("HANDS",key,num(w.mm,1).." mm",w.who);if key:find("crossing") then cross=math.max(cross,w.mm) else all=math.max(all,w.mm) end end
    check("hands stay on the rim in every clip that holds it",all<60,"at most "..num(all,1).." mm from finger joint to the middle of the rim")
    check("and while one clip crosses over to the next",cross<60,"at most "..num(cross,1).." mm")
    check("driver and kart play the same clip at the same place",same and cursor<1e-4,"cursor apart by at most "..num(cursor,6))
    check("front wheels stand where the steering says",lock<.6,"off by at most "..num(lock,2).." deg in a steering clip ("..lock_at..")")
    check("enough even pictures to tell",even>count*.7,num(even/count*100,0).." %")
    check("no hand jumps along the rim",slide<45,"at most "..num(slide,1).." mm from one picture to the next ("..slide_at..")")
    check("the seat holds",slip<1,"pelvis moves in the kart by "..num(slip).." mm in drive_idle")
    check("front wheels and steering bone in the same picture",lag<.05,"apart by at most "..num(lag,2).." deg ("..lag_at..")")
    out("DROVE",num(f.t,1).." s",count.." pictures of twelve pairs")
    drop(f);coroutine.yield()
end
local function independent()
    -- the same pair four times: two in one field on different drives, and each of the two drives once more in a field of its own
    for _,name in ipairs({"mika_blaze","valen_koa"}) do
        local both=field({name,name},{{x=0,y=0},{x=4,y=0}},{0,3.3});local one,two=field({name},{{x=0,y=0}},{0}),field({name},{{x=4,y=0}},{3.3})
        local url=both.state.entries[1].driver_url
        local apart,moved=0,0
        for n=1,math.ceil((LONG+3.3)/DT) do
            drive(both);drive(one);drive(two)
            if n%50==0 then go.set(url,"tint",vmath.vector4(n%100/50,.2,.9,1)) end
            coroutine.yield()
            for side=1,2 do
                local f=side==1 and one or two
                for _,b in ipairs({"column","steer","pelvis","head"}) do
                    apart=math.max(apart,vmath.length(go.get_world_position(both.joints[side][b])-go.get_world_position(f.joints[1][b]))*1000,turn(yaw(go.get_rotation(both.joints[side][b])),yaw(go.get_rotation(f.joints[1][b]))))
                end
                for _,h in ipairs({"L","R"}) do for j,id in ipairs(both.joints[side][h]) do apart=math.max(apart,vmath.length(go.get_world_position(id)-go.get_world_position(f.joints[1][h][j]))*1000) end end
            end
            moved=math.max(moved,vmath.length(go.get_world_position(both.joints[1].L[1])+V(4,0,0)-go.get_world_position(both.joints[2].L[1]))*1000)
        end
        check("two of "..name.." do not influence each other",apart<1e-3 and moved>50,"each like alone: "..num(apart,5).." mm or deg; the two differ by up to "..num(moved,0).." mm")
        drop(both);drop(one);drop(two);coroutine.yield()
    end
end

local function look(from,at) local z=vmath.normalize(from-at);local x=vmath.normalize(vmath.cross(V(0,1,0),z));go.set_position(from,"camera");go.set_rotation(vmath.quat_basis(x,vmath.cross(z,x),z),"camera") end
local function lens(fov) go.set("camera#camera","fov",fov) end
local function make(way,name,at) local id=factory.create("#"..way.."_"..name,at);return id,msg.url(nil,id,"model") end
local function skin()
    msg.post("@render:","background",{color=vmath.vector4(0,0,0,1)});lens(.075);look(V(18,3.5,72),V(0,-.35,0))
    for i,pose in ipairs(facts.poses) do
        for _,way in ipairs({"gpu","inst","still","plain","cpu"}) do
            local made={}
            for j,name in ipairs(definitions.order) do
                local at=V(((j-1)%6-2.5)*1.7,j>6 and -2.6 or 0,0)
                local id,url=make(way=="still" and "still"..i or "n_"..(way=="plain" and "gpu" or way),name,at);made[j]=id
                if way~="still" then
                    model.play_anim(url,pose[1],go.PLAYBACK_LOOP_FORWARD,{blend_duration=0,playback_rate=0});go.set(url,"cursor",pose[2])
                    if way=="plain" or way=="cpu" then local none={};for n=1,48 do none[n]=0 end;model.set_blend_weights(url,none) end
                end
            end
            for _=1,4 do coroutine.yield() end;picture(way..i)
            for _,id in ipairs(made) do go.delete(id,true) end;coroutine.yield()
        end
    end
    -- constants of one model stay with it: one Mika alone, then a second, tinted one beside it
    msg.post("@render:","background",{color=vmath.vector4(.16,.17,.22,1)});lens(.3);look(V(0,1.2,9),V(0,1,0))
    local function mika(x) local id,url=factory.create("#drivers_mika_blaze",V(x,0,0));url=msg.url(nil,id,"model");model.play_anim(url,"drive_idle",go.PLAYBACK_LOOP_FORWARD,{blend_duration=0,playback_rate=0});return id,url end
    local a=mika(-.8);for _=1,4 do coroutine.yield() end;picture("alone")
    local b,url=mika(.8);go.set(url,"tint",vmath.vector4(.3,1,.3,1));go.set(url,"cursor",.5);for _=1,4 do coroutine.yield() end;picture("beside")
    go.delete(a,true);go.delete(b,true)
    -- small parts close to the edge of the picture: Luca's glasses, with and without leaving out what the engine takes for outside
    for _,c in ipairs({{"drive_idle",V(.35,1.02,1.15),V(0,.96,.05)},{"victory_jubilation",V(.5,1.9,2.2),V(0,1.75,0)}}) do
        local id,url=make("gpu","luca_moretti",V(0,0,0));model.play_anim(url,c[1],go.PLAYBACK_LOOP_FORWARD,{blend_duration=0,playback_rate=0});go.set(url,"cursor",.3);lens(.5);look(c[2],c[3])
        for _,on in ipairs({true,false}) do msg.post("@render:","frustum",{on=on});for _=1,4 do coroutine.yield() end;picture("glasses-"..c[1]..(on and "-game" or "-all")) end
        go.delete(id,true)
    end
end
local function pictures()
    local f=field(definitions.order,grid(12,6,1.9,2.6,.45));local turned=grid(12,6,1.9,2.6,math.pi-.4)
    local front=f.at;lens(.085);look(V(0,42,52),V(0,-.75,0))        -- from above, into the cockpits
    local wanted={["full left"]=.6,["from left to right"]=.7,["half left, always moving"]=.5,["drift left"]=.6,["drift right"]=.6,["jump"]=.6,["landing"]=.08,["jump while steering"]=.05,["boost while steering"]=.5,["hit from the left"]=.2,["reverse"]=.5,["neutral"]=.5}
    local done={}
    while f.t<LONG do
        local p,s=part(f.t);drive(f)
        if wanted[p[1]] and not done[p[1]] and s>=wanted[p[1]] then
            done[p[1]]=true
            for _,way in ipairs({{"front",front},{"behind",turned}}) do
                for i,root in ipairs(f.state.objects) do local a=way[2][i];go.set_position(V(a.x,a.y,0),root);go.set_rotation(vmath.quat_rotation_y(a.w),root) end
                picture(p[1]:gsub("[, ]+","-").."-"..way[1])
            end
        end
        coroutine.yield()
    end
end
local function cost()
    msg.post("main:/loader#script","fast");lens(.5)
    local function run(s) local from,n=socket.gettime(),0;repeat coroutine.yield();n=n+1 until socket.gettime()-from>=s;return (socket.gettime()-from)/n*1000 end
    local function lot(names,ways)
        local sum,list={},{}
        for round=1,5 do
            for _,way in ipairs(ways) do
                local made={}
                for j,name in ipairs(names) do
                    local wide=#names>12 and 12 or 6
                    local id,url=(way=="shipped" or way=="not in view") and factory.create("#drivers_"..name,V(((j-1)%wide-(wide-1)/2)*.9,-math.floor((j-1)/wide)*1.5,0)) or make(way,name,V(((j-1)%wide-(wide-1)/2)*.9,-math.floor((j-1)/wide)*1.5,0))
                    url=msg.url(nil,id,"model");model.play_anim(url,"drive_idle",go.PLAYBACK_LOOP_FORWARD,{offset=j/#names});made[j]=id
                end
                if way=="not in view" then look(V(0,0,14),V(0,0,40)) else look(V(0,-.5,#names>12 and 18 or 11),V(0,#names>12 and -2 or -.5,0)) end
                run(.2);list[way]=list[way] or {};table.insert(list[way],run(.8))
                for _,id in ipairs(made) do go.delete(id,true) end;run(.05)
            end
        end
        for _,way in ipairs(ways) do table.sort(list[way]);out("COST",#names.." drivers"..(names[1]==names[2] and ", all the same" or ""),way,num(list[way][3]).." ms a picture","("..num(list[way][1]).." to "..num(list[way][5])..")") end
    end
    lot(definitions.order,{"not in view","shipped","cpu","inst"})
    local same={};for i=1,48 do same[i]="mika_blaze" end
    lot(same,{"not in view","shipped","cpu","inst"})
end
local function checks() synchron();independent();out(faults==0 and "ALL PASS" or "FAULTS "..faults);sys.exit(faults==0 and 0 or 1) end
local MODES={check=checks,skin=skin,drive=pictures,cost=cost}
function M.new()
    msg.post("camera#camera","acquire_camera_focus")
    return {co=coroutine.create(function() for _=1,5 do coroutine.yield() end;MODES[mode]();sys.exit(0) end)}
end
function M.update(self,step)
    dt=step
    if step<=0 or coroutine.status(self.co)=="dead" then return end
    local ok,e=coroutine.resume(self.co)
    if not ok then out("FAIL","a Lua error",debug.traceback(self.co,tostring(e)));sys.exit(1) end
end
function M.late() for _,f in ipairs(fields) do view.late(f.state) end end
return M
