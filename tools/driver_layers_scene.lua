-- The scene of tools/driver_layers.py: game/core/racers/animation_layers.lua with the real drivers in the engine. Checks (default) or a demonstration to look at (layers.mode=demo).
-- Most checks compare two drivers in the same place: both get the same base clips, only the first one gestures. What a layer must not touch has to be equal in both, in every picture.
local layers=require "game.core.racers.animation_layers"
local motion=require "game.core.racers.driver_motion"
local definitions=require "game.core.racers.definitions"
local M={}
local V=vmath.vector3
local DT=1/60
local dt,live,faults=DT,{},0
local held,low,high                               -- results that only count when every picture was a sixtieth of a second long; the shortest and the longest one
local function out(...) print("LAYERS\t"..table.concat({...},"\t")) end
local function check(name,good,text)
    if held then held[#held+1]={name,good,text};return end
    if not good then faults=faults+1 end
    out(good and "PASS" or "FAIL",name,text or "")
end
-- Checks that count pictures need even ones. A busy computer leaves some out: then the whole lot is measured again, whatever it said.
local function even(f)
    for try=1,8 do
        held,low,high={},DT,DT;f()
        local results=held;held=nil
        if high-low<DT*.02 then for _,v in ipairs(results) do check(v[1],v[2],v[3]) end;return end
        out("AGAIN",string.format("pictures of %.4f to %.4f s, try %d",low,high,try))
    end
    check("even pictures",false,"the computer is too busy for these checks")
end
local function num(v) return string.format("%.3f",v) end
-- One picture: every driver does its step, then the engine moves. `each` is called after it with what stands now.
local function frames(n,each)
    for i=1,n do
        for _,x in ipairs(live) do layers.step(x.s,dt) end
        coroutine.yield()
        if held then low,high=math.min(low,dt),math.max(high,dt) end
        if each then each(i) end
    end
end
local function seconds(t,each) frames(math.ceil(t/DT),each) end

-- a driver, without a kart: what moves where is read from the bones
local free={};for i,d in ipairs(layers.LAYERS) do local o={};for k,v in pairs(d) do o[k]=v end;o.allowed=nil;free[i]=o end         -- the same layers, all allowed (only here)
local READ={"pelvis","chest","hand.L","hand.R","foot.L","foot.R","neck","head"}
local function spawn(id,options)
    options=options or {}
    local x={id=id,go=factory.create("#d_"..id,options.at or V())}
    x.url=msg.url(nil,x.go,"model");x.bone={}
    for _,b in ipairs(READ) do x.bone[b]=model.get_go(x.url,b) end
    x.s=layers.new(x.url,options.clips or layers.clips(definitions.driver(id)),id,options.layers)
    live[#live+1]=x
    return x
end
local function forget(x) for i,o in ipairs(live) do if o==x then table.remove(live,i);return end end end
local function remove(...) for _,x in ipairs({...}) do layers.close(x.s);go.delete(x.go);forget(x) end;frames(2) end
local function angle(a,b) return math.deg(2*math.asin(math.min(1,math.sqrt(math.max(0,(a.x*b.w-a.w*b.x-a.y*b.z+a.z*b.y)^2+(a.y*b.w-a.w*b.y-a.z*b.x+a.x*b.z)^2+(a.z*b.w-a.w*b.z-a.x*b.y+a.y*b.x)^2))))) end
local function away(a,b,bones) local most=0;for _,n in ipairs(bones) do most=math.max(most,vmath.length(go.get_world_position(a.bone[n])-go.get_world_position(b.bone[n]))*1000) end;return most end
local REST={"pelvis","chest","hand.L","hand.R","foot.L","foot.R"}
local function head(a,b) return angle(go.get_world_rotation(a.bone.head),go.get_world_rotation(b.bone.head)) end
-- Most the head of `a` turns against `b` from one picture to the next, and how far it was away at most.
local function watch(a,b)
    local w={step=0,most=0,body=0,last=head(a,b)}
    w.look=function() local h=head(a,b);w.step=math.max(w.step,math.abs(h-w.last));w.most=math.max(w.most,h);w.last=h;w.body=math.max(w.body,away(a,b,REST)) end
    return w
end
local function both(a,b,f,...) layers[f](a.s,...);layers[f](b.s,...) end
local function idle(a,b) both(a,b,"base","drive_idle");frames(20) end
local function attached(x,layer) return (pcall(go.get,x.url,"animation",{key=hash(layer)})) end
local function none(x) return not (attached(x,"head") or attached(x,"body") or attached(x,"arms")) end

local function drivers()
    local worst,turn,step,quiet=0,1e9,0,true
    for _,id in ipairs(definitions.order) do
        local a,b=spawn(id),spawn(id);idle(a,b)
        local w=watch(a,b)
        local ok=layers.request(a.s,"head",{clip="react_gaze_left"})
        seconds(2,w.look)
        both(a,b,"base","steer_left",nil,nil,0);ok=layers.request(a.s,"head",{clip="react_nod"}) and ok
        local i=0;seconds(1.6,function() w.look();i=i+1;both(a,b,"cursor",.5+.49*math.sin(i*.11)) end)
        quiet=quiet and ok and w.last<1e-3 and none(a);worst=math.max(worst,w.body);turn=math.min(turn,w.most);step=math.max(step,w.step)
        out("DRIVER",id,"body off mm "..num(worst),"head turned deg "..num(w.most),"per picture "..num(w.step));remove(a,b)
    end
    check("12 drivers: gesture over idling and over steering, the base goes on",quiet and worst<.01 and turn>5,"body off at most "..num(worst).." mm, head turned at least "..num(turn).." deg, at most "..num(step).." deg per picture")
end
local function ways()
    local a,b=spawn("mika_blaze"),spawn("mika_blaze");idle(a,b)
    local function held() idle(a,b);layers.request(a.s,"head",{clip="react_gaze_left",hold=true});seconds(.65) end
    held();local w=watch(a,b);layers.release(a.s,"head");seconds(.5,w.look);local soft=w.step
    check("release fades",w.last<1e-3 and none(a),num(soft).." deg per picture at most, from "..num(w.most))
    held();w=watch(a,b);layers.cancel(a.s,"head");seconds(.2,w.look)
    check("cancel cuts at once",w.last<1e-3 and none(a) and w.step>3*soft,num(w.step).." deg in one picture")
    -- a hit takes the head along with its own, short blend
    held();w=watch(a,b);both(a,b,"base","bump_left");seconds(.15,w.look);check("a hit ends the gesture",w.last<1e-3 and none(a),"over after "..num(.15).." s, "..num(w.step).." deg per picture")
    check("no gesture over a hit",select(2,layers.request(a.s,"head",{clip="react_nod"}))=="base" and none(a))
    -- the base changes while the layer is leaving, and while it fades in
    held();w=watch(a,b);layers.release(a.s,"head",.3);seconds(.1,w.look);both(a,b,"base","drift_left");seconds(1,w.look);check("base changes while a gesture leaves",w.last<1e-3 and none(a) and w.step<9,num(w.step).." deg per picture")
    idle(a,b);w=watch(a,b);layers.request(a.s,"head",{clip="react_surprise"});seconds(.06,w.look);both(a,b,"base","steer_right",nil,nil,.3);seconds(.06,w.look);both(a,b,"base","bump_right");seconds(.7,w.look);check("base changes while a gesture fades in",w.last<1e-3 and none(a) and w.step<9,num(w.step).." deg per picture")
    -- one gesture after another: the next waits for the cross-fade
    idle(a,b);w=watch(a,b);layers.request(a.s,"head",{clip="react_gaze_left"});seconds(.1,w.look);local early=layers.request(a.s,"head",{clip="react_gaze_right",priority=2});seconds(3,w.look)
    check("a more important gesture takes over",early and w.last<1e-3 and none(a),num(w.step).." deg per picture")
    -- a clip played once: the engine reports the end, at the speed asked for
    for _,rate in ipairs({1,1.5}) do
        idle(a,b);local _,long=layers.request(a.s,"head",{clip="react_nod",rate=rate});local n,ended=0
        seconds(2.5,function() n=n+1;if not ended and select(2,layers.state(a.s,"head"))=="out" then ended=n end end)
        check("played once at rate "..rate,ended and math.abs(ended*DT-long)<.04 and none(a),"expected "..num(long).." s, left after "..num((ended or 0)*DT).." s")
    end
    remove(a,b)
end
local function independent()
    -- the base stands still, so the head shows the gesture alone: the same gesture 17 pictures later must be the same picture by picture
    local a,b,c,d=spawn("mika_blaze"),spawn("mika_blaze"),spawn("mika_blaze"),spawn("mika_blaze")
    for _,x in ipairs({a,b,c,d}) do layers.base(x.s,"drive_idle",0) end;frames(30)
    local A,C,still={},{},0
    local function rotation(x) return go.get_world_rotation(x.bone.head) end
    local first=rotation(d)
    layers.request(a.s,"head",{clip="react_nod"});layers.request(b.s,"head",{clip="react_shake",hold=true})
    frames(130,function(i)
        A[i]=rotation(a);C[i]=rotation(c);still=math.max(still,angle(first,rotation(d)))
        if i==17 then layers.request(c.s,"head",{clip="react_nod"}) elseif i==40 then layers.cancel(b.s,"head") end
    end)
    local most,moved=0,0;for i=1,110 do most=math.max(most,angle(A[i],C[i+17]));moved=math.max(moved,angle(A[i],first)) end
    check("four Mikas do not influence each other",most<.01 and still<.01 and moved>5 and none(b),"same gesture 17 pictures later differs by "..string.format("%.5f",most).." deg, the fourth moves by "..string.format("%.5f",still).." deg")
    remove(a,b,c,d)
end
local function overlap()
    local a,b=spawn("leo_cruz",{layers=free}),spawn("leo_cruz",{layers=free});idle(a,b)
    layers.request(a.s,"arms",{clip="steer_left",hold=true});layers.request(a.s,"head",{clip="react_gaze_left",hold=true});seconds(.5)
    local c=go.get(a.url,"cursor");layers.cancel(a.s,"head");frames(2)
    check("only the named layer is taken off",attached(a,"arms") and not attached(a,"head") and go.get(a.url,"cursor")>c and go.get(a.url,"animation")==hash("drive_idle"));both(a,b,"reset")
    -- body and head share bones: whoever is more important stays, in both orders of the calls, and the pose is that of the winner alone
    local w=watch(a,b)
    layers.request(a.s,"body",{clip="drift_left",hold=true});seconds(.4,w.look);local low=layers.request(a.s,"head",{clip="react_gaze_left",hold=true})
    local high=layers.request(a.s,"head",{clip="react_gaze_left",hold=true,priority=2});seconds(.3,w.look)
    check("head over body: the body leaves first",not low and high and attached(a,"head") and not attached(a,"body"),num(w.step).." deg per picture");both(a,b,"reset");frames(30)
    layers.request(a.s,"head",{clip="react_gaze_left",hold=true});seconds(.3);w=watch(a,b);high=layers.request(a.s,"body",{clip="drift_left",hold=true,priority=2});seconds(.3,w.look)
    check("body over head: the head leaves first",high and attached(a,"body") and not attached(a,"head"),num(w.step).." deg per picture");both(a,b,"reset");frames(30)
    remove(a,b)
end
local function pause()
    local a,b=spawn("jax_monroe"),spawn("jax_monroe");idle(a,b)
    layers.request(a.s,"head",{clip="react_shake",rate=.7});seconds(.5);both(a,b,"pause",true);frames(2)
    local p,q,body=go.get_world_position(a.bone["hand.L"]),go.get_world_rotation(a.bone.head),0
    local cursor=go.get(a.url,"cursor",{key=hash("head")})
    seconds(1,function() body=math.max(body,vmath.length(go.get_world_position(a.bone["hand.L"])-p)*1000,angle(go.get_world_rotation(a.bone.head),q)) end)
    check("pause holds base and layer",body<1e-3 and go.get(a.url,"cursor",{key=hash("head")})==cursor,"moved by "..string.format("%.5f",body))
    local w=watch(a,b);both(a,b,"pause",false);seconds(.1,w.look);local on=go.get(a.url,"cursor",{key=hash("head")})>cursor;seconds(2.2,w.look)
    check("and both go on",on and w.last<1e-3 and none(a) and w.body<.01,num(w.step).." deg per picture")
    -- restart out of the pause, in every stage of a gesture, many times
    local bad=0
    for i=1,60 do
        layers.request(a.s,"head",{clip="react_surprise",hold=i%2==0});frames(i%23);if i%3==0 then layers.release(a.s,"head") end;frames(i%7)
        both(a,b,"pause",true);frames(3);both(a,b,"reset");frames(16)
        if not none(a) or head(a,b)>1e-3 or away(a,b,REST)>.01 or go.get(a.url,"playback_rate")~=1 then bad=bad+1 end
    end
    check("60 restarts out of the pause",bad==0,bad.." with something left over");remove(a,b)
end
local function missing()
    local clips=layers.clips(definitions.driver("mika_blaze"));clips.ghost={id="ghost",seconds=1};clips.boost=nil
    local a,b=spawn("mika_blaze",{clips=clips}),spawn("mika_blaze");idle(a,b)
    local first,second=layers.base(a.s,"ghost"),layers.base(a.s,"boost");layers.base(b.s,"drive_idle");layers.base(a.s,"drive_idle");seconds(.5)
    check("missing base clip: the idle loop instead",first=="drive_idle" and second=="drive_idle" and go.get(a.url,"animation")==hash("drive_idle") and away(a,b,REST)<.01)
    clips.ghost={id="ghost",seconds=1}         -- as if it had never been asked for
    local why=select(2,layers.request(a.s,"head",{clip="ghost"}));check("missing gesture: refused, no layer",why=="clip" and none(a),"reason "..tostring(why))
    layers.request(a.s,"head",{clip="react_gaze_left",hold=true});clips.ghost={id="ghost",seconds=1};seconds(.3)
    check("missing gesture: the running one stays",select(2,layers.request(a.s,"head",{clip="ghost",priority=5}))=="clip" and layers.state(a.s,"head")=="react_gaze_left" and go.get(a.url,"animation",{key=hash("head")})==hash("react_gaze_left"))
    local kart=factory.create("#k_mika_blaze");local s=layers.new(msg.url(nil,kart,"model"),clips,"a kart")
    layers.base(s,"drive_idle");check("a skeleton without the bone: this layer stays off",select(2,layers.request(s,"head",{clip="react_nod"}))=="layer" and layers.base(s,"brake")=="brake");layers.close(s);go.delete(kart);remove(a,b)
end
local function resident() local f=io.open("/proc/self/statm");local _,r=f:read("*n","*n");f:close();return r*4/1024 end
local function probe() local h=model.animation_layer("probe",{order=99});model.destroy_animation_layer(h);return h%65536 end
local function coming()
    -- What the engine keeps of a driver that is gone grows and shrinks in steps, with and without gestures alike: compare the MEMORY lines of a run with layers.gestures=0.
    local gestures=sys.get_config_string("layers.gestures","1")=="1"
    local function rounds(n)
        for round=1,n do
            local field={}
            for i,id in ipairs(definitions.order) do local x=spawn(id);field[i]=x;layers.base(x.s,"drive_idle");if gestures then layers.request(x.s,"head",{clip="react_shake",hold=i%2==0}) end end
            frames(round%9+1)
            for i,x in ipairs(field) do
                if i%3==0 then layers.close(x.s) end;go.delete(x.go);if i%3==1 then layers.close(x.s) end;forget(x)      -- closed before, after or never
            end
            frames(1)
        end
        collectgarbage();collectgarbage();return resident(),collectgarbage("count"),probe()
    end
    local m,l,h=rounds(50);local m2,l2,h2=rounds(350)
    check("4,800 drivers came and went",h2==h and l2-l<200,"layer handles "..h.." -> "..h2..", Lua "..num(l2-l).." KB more");out("MEMORY",gestures and "with gestures" or "without",num(m2-m).." MB more after 4,200 drivers")
    local field={};for i,id in ipairs(definitions.order) do field[i]=spawn(id);layers.base(field[i].s,"drive_idle") end;frames(5)
    local function often(n) for _=1,n do for _,x in ipairs(field) do layers.request(x.s,"head",{clip="react_nod"});layers.cancel(x.s,"head") end end;collectgarbage();collectgarbage();return resident() end
    often(500);m=resident();for _=1,20 do often(1000);frames(1) end;local more=resident()-m
    check("240,000 times a layer on and off",more<9 and none(field[1]),num(more).." MB more");remove(unpack(field))         -- (a layer takes about 5 KB: a leak would be a gigabyte)
end
local function random()
    -- twelve pairs, everything at random and as fast as the engine can (pictures of uneven length)
    local BASE={"drive_idle","steer_left","steer_right","boost","reverse","drift_left","drift_right","bump_left","jump_landing","brake","accelerate"}
    local GESTURE={"react_gaze_left","react_gaze_right","react_nod","react_shake","react_surprise","react_confident","react_disappointed"}
    math.randomseed(7);local roll=math.random
    local field={};for i,id in ipairs(definitions.order) do local a,b=spawn(id),spawn(id);field[i]={a,b};both(a,b,"base","drive_idle") end
    msg.post("main:/loader#script","fast",{on=true,factor=6});frames(5)
    local most,accepted,time,n=0,0,0,0
    while time<120 do
        for _,p in ipairs(field) do
            local a,b=p[1],p[2]
            if roll(40)==1 then local c=BASE[roll(#BASE)];both(a,b,"base",c,nil,nil,motion.GUIDED[c] and roll() or nil) elseif a.s.cursor and not a.s.paused then both(a,b,"cursor",math.min(.9999,math.max(0,a.s.cursor+roll()*.1-.05))) end
            if roll(25)==1 and layers.request(a.s,"head",{clip=GESTURE[roll(7)],priority=roll(4),rate=.5+roll(),hold=roll(4)==1,blend=roll()*.3}) then accepted=accepted+1 end
            if roll(80)==1 then layers.release(a.s,"head") end
            if roll(150)==1 then both(a,b,"pause",not a.s.paused) end
            if roll(900)==1 then both(a,b,"reset") end
        end
        frames(1);time=time+dt;n=n+1
        for _,p in ipairs(field) do most=math.max(most,away(p[1],p[2],REST)) end
    end
    msg.post("main:/loader#script","fast",{on=false});frames(5)
    for _,p in ipairs(field) do both(p[1],p[2],"pause",false);layers.release(p[1].s,"head");both(p[1],p[2],"base","drive_idle") end
    seconds(2);local left,turned=0,0;for _,p in ipairs(field) do if not none(p[1]) then left=left+1 end;turned=math.max(turned,head(p[1],p[2])) end
    check("12 drivers at random",most<.01 and left==0 and turned<1e-3,num(time).." s of driving, "..n.." pictures, "..accepted.." gestures: body off at most "..num(most).." mm, layers left "..left)
    for _,p in ipairs(field) do remove(p[1],p[2]) end
end
local function cost()
    local field={};for i,id in ipairs(definitions.order) do local x=spawn(id,{at=V((i-6)*1.2,0,-4)});field[i]=x;layers.base(x.s,"steer_left",nil,nil,.1);layers.request(x.s,"head",{clip="react_nod",hold=true}) end
    frames(30);live={}
    collectgarbage();collectgarbage("stop")
    local function bare(x,c) go.set(x.url,"cursor",c) end                                   -- what the game does without the controller
    local function full(x,c) layers.cursor(x.s,c);layers.step(x.s,1e-9) end
    local function lot(f,n) local lua,t=collectgarbage("count"),socket.gettime();for i=1,n do for _,x in ipairs(field) do f(x,i%90/100) end end;return collectgarbage("count")-lua,(socket.gettime()-t)/n*1000 end
    lot(bare,200);lot(full,200);local lua,t=lot(bare,2000);local lua2,t2=lot(full,2000);collectgarbage("restart")
    check("the controller leaves no garbage",math.abs(lua2-lua)<1,num(lua2-lua).." KB in 2,000 pictures of twelve drivers ("..num(lua).." KB are go.set itself); "..num(t2).." ms a picture, "..num(t).." of them go.set")
    -- the engine's share: the same twelve without and with the layer, in turns
    msg.post("main:/loader#script","fast",{on=true,factor=1})
    local sum={0,0};local function run() local from=socket.gettime();for _=1,600 do coroutine.yield() end;return (socket.gettime()-from)/600*1000 end
    for _=1,5 do for way=1,2 do for _,x in ipairs(field) do if way==1 then layers.cancel(x.s,"head") else layers.request(x.s,"head",{clip="react_nod",hold=true}) end end;run();sum[way]=sum[way]+run()/5 end end
    msg.post("main:/loader#script","fast",{on=false});frames(5)
    out("COST","a picture with twelve drivers",num(sum[1]).." ms without, "..num(sum[2]).." ms with twelve head layers")
    for _,x in ipairs(field) do live[#live+1]=x end;remove(unpack(field))
end

local VIEW={side=V(3.2,1.3,.3),front=V(0,1.5,3.4),hero=V(1.5,1.55,1.9),close=V(.55,1.3,1.35)}
local function look(from,at) local z=vmath.normalize(from-at);local x=vmath.normalize(vmath.cross(V(0,1,0),z));return vmath.quat_basis(x,vmath.cross(z,x),z) end
local function demo()
    local id,view=sys.get_config_string("layers.driver","mika_blaze"),sys.get_config_string("layers.view","hero")
    local at=V(0,view=="close" and 1.02 or 1,0);go.set_position(VIEW[view],"camera");go.set_rotation(look(VIEW[view],at),"camera")
    local x,kart=spawn(id),factory.create("#k_"..id);local k=msg.url(nil,kart,"model")
    local steer=definitions.data.karts[definitions.driver(id).fixed_kart].steer
    local function base(clip,cursor) layers.base(x.s,clip,nil,nil,cursor);model.play_anim(k,motion.kart_clip(clip),go.PLAYBACK_LOOP_FORWARD,{blend_duration=motion.BLEND[clip],playback_rate=cursor and 0 or 1});if cursor then go.set(k,"cursor",cursor) end end
    local now,lock,side,label=0,0,nil,""
    local function go_on(t,to)                    -- `to`: the lock to steer to, positive = left
        seconds(t,function(i)
            now=now+DT
            if to then
                lock=lock+math.max(-DT*2.5,math.min(DT*2.5,to-lock));local c=motion.steer_cursor(lock>=0 and steer.left or steer.right,math.abs(lock))
                local want=lock>=0 and "steer_left" or "steer_right";if side~=want then side=want;base(want,c) else layers.cursor(x.s,c);go.set(k,"cursor",c) end
            end
            if i%6==0 then local g,stage=layers.state(x.s,"head");print(string.format("SHOT %.2f %s lock=%.2f head=%s %s",now,x.s.clip,to and lock or 0,g or "-",stage or "-"));msg.post("main:/loader#script","shot");coroutine.yield() end
        end)
    end
    local function gesture(clip,more) more=more or {};more.clip=clip;print("DEMO "..clip,layers.request(x.s,"head",more)) end
    repeat
        now=0;base("drive_idle");go_on(.5);gesture("react_gaze_left");go_on(1.6)
        go_on(.5,.8);gesture("react_gaze_right");go_on(1.6,.8);go_on(.5,-.8);gesture("react_nod");go_on(1.3,-.8);go_on(.4,0);side=nil
        base("boost");gesture("react_surprise");go_on(1.4);base("drive_idle");go_on(.3);gesture("react_shake",{hold=true});go_on(.6);base("bump_left");go_on(.62);base("drive_idle");go_on(.5)
    until sys.get_config_string("layers.pictures","")~=""
    sys.exit(0)
end
local function checks()
    local only=","..sys.get_config_string("layers.only","drivers,ways,independent,overlap,pause,missing,coming,random,cost")..","
    for _,f in ipairs({{"drivers",drivers},{"ways",ways,true},{"independent",independent,true},{"overlap",overlap,true},{"pause",pause,true},{"missing",missing},{"coming",coming},{"random",random},{"cost",cost}}) do
        if only:find(","..f[1]..",",1,true) then if f[3] then even(f[2]) else f[2]() end end
    end
    msg.post("main:/loader#script","finished",{faults=faults})
end
function M.new()
    live,faults,dt={},0,DT
    msg.post("camera#camera","acquire_camera_focus");msg.post("@render:","clear_color",{color=vmath.vector4(.16,.17,.22,1)})
    return {co=coroutine.create(sys.get_config_string("layers.mode","check")=="demo" and demo or checks)}
end
function M.update(self,step)
    dt=step
    if step<=0 or coroutine.status(self.co)=="dead" then return end
    local ok,e=coroutine.resume(self.co)
    if not ok then out("FAIL","a Lua error",debug.traceback(self.co,tostring(e)));sys.exit(1) end
end
return M
