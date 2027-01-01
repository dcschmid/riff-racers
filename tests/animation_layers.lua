-- game/core/racers/animation_layers.lua against a small copy of the engine's rules for animation layers (Defold 1.14.2, rig.cpp and script_model.cpp): a layer is attached by its first clip,
-- fades in, never out, and a property of a layer the model does not have is an error. The copy stops the test when a cross-fade is cut short or a layer is taken off while it still shows something else.
local names={"msg","go","model","hash","print"}
local saved={}
for _,n in ipairs(names) do saved[n]=rawget(_G,n) end
local DT=1/60
local models,defs,lines,live,trace
local hard=false                                  -- a cut is allowed: cancel, reset, close
local function fresh() models,defs,lines,live,trace={},{},{},0,{} end
local function spawn(url,bones,lacks) models[url]={bones=bones or {spine=true,neck=true,["clavicle.L"]=true,["clavicle.R"]=true},lacks=lacks or {},layers={},base={rate=1,cursor=0,age=0,blend=0}};return url end
local function track(url,options)
    local m=assert(models[url],"no such model "..tostring(url))
    if not options then return m.base,m end
    return assert(m.layers[options.key],"layer property of a layer the model does not have: "..tostring(options.key)),m
end
hash=function(v) return "#"..v end
print=function(text) lines[#lines+1]=text end
go={PLAYBACK_LOOP_FORWARD="loop",PLAYBACK_ONCE_FORWARD="once",exists=function(url) return models[url]~=nil end,
    get=function(url,property,...)
        assert(select("#",...)==0 or type((...))=="table","the engine wants a table here")
        local t=track(url,(...))
        if property=="animation" then return hash(t.clip or "") end
        return assert(t[property=="playback_rate" and "rate" or property])
    end,
    set=function(url,property,value,options) local t=track(url,options);t[property=="playback_rate" and "rate" or property]=value end}
model={get_go=function(url,bone) return assert(models[url].bones[bone],"bone not found") end,
    animation_layer=function(name,o) live=live+1;local h=1000+#defs+1;defs[#defs+1]={name=hash(name),order=o.order,bones=o.bones,id=h};defs[h]=defs[#defs];return h end,
    destroy_animation_layer=function(h) assert(defs[h]);defs[h]=nil;live=live-1 end,
    play_anim=function(url,clip,mode,o,done)
        local m=assert(models[url],"component not found")
        local def=o.layer and assert(defs[o.layer],"handle destroyed")
        if m.lacks[clip] then if not def then m.base.clip=nil end;return end                                    -- only a line in the log
        local t=def and m.layers[def.name] or m.base
        if def then
            for _,b in ipairs(def.bones) do assert(m.bones[b],"bone not found") end
            for other,l in pairs(m.layers) do assert(other==def.name or l.order~=def.order,"order taken") end
            if not m.layers[def.name] then t={order=def.order,first=true};m.layers[def.name]=t
            else assert(t.first or t.age>=t.blend-1e-6,"a cross-fade was cut short: "..tostring(t.clip).." -> "..clip);t.first=false end
            assert(mode=="loop" or done,"a clip played once without a receiver sends a message to the script")
        end
        t.clip,t.mode,t.rate,t.cursor,t.age,t.blend,t.done,t.over=clip,mode,o.playback_rate,o.offset or 0,0,o.blend_duration,done,false
        trace[#trace+1]=url.." "..(def and def.name or "base").." "..clip.." "..string.format("%.3f %.3f",t.blend,t.rate)
    end,
    cancel=function(url,o)
        local def=defs[assert(o and o.layer,"cancel without a layer stops the base too")]
        local m=assert(models[url])
        local t=m.layers[def.name]
        if t and not hard then
            assert(t.clip==m.base.clip and math.abs(t.cursor-m.base.cursor)<1e-6 and t.age>=t.blend-1e-6 and m.base.age>=m.base.blend-1e-6,"the layer still showed something else")
        end
        m.layers[def.name]=nil;trace[#trace+1]=url.." off "..def.name
    end}
local SECONDS={react_nod=.5,react_shake=.6,special=.4}
local function engine(dt)                         -- what the engine does after the scripts
    for _,m in pairs(models) do
        local function move(t)
            t.age=t.age+dt
            local c=t.cursor+dt*t.rate/(SECONDS[t.clip] or 2)
            if t.mode=="once" then
                if c>=1 and not t.over then t.over=true;local f=t.done;t.done=nil;f() end
                t.cursor=math.min(1,c)
            else t.cursor=c%1 end
        end
        move(m.base)
        for _,t in pairs(m.layers) do move(t) end
    end
end
package.loaded["game.core.racers.animation_layers"]=nil
local layers=require "game.core.racers.animation_layers"
local motion=require "game.core.racers.driver_motion"
local definitions=require "game.core.racers.definitions"
local function clips() local out={};for _,c in pairs(motion.CLIP) do out[c]={id=c,seconds=SECONDS[c] or 2} end;return out end
local function run(s,seconds) for _=1,math.ceil(seconds/DT-1e-9) do layers.step(s,DT);engine(DT) end end
local function cut(f,...) hard=true;f(...);hard=false end
local function fault(text) local n=0;for _,l in ipairs(lines) do if l:find(text,1,true) then n=n+1 end end;return n end

-- every driver offers the 24 clips of the game under their general names, and a gesture may point at a clip only this driver has
for _,id in ipairs(definitions.order) do
    local c,n=layers.clips(definitions.driver(id)),0
    for name,v in pairs(c) do n=n+1;assert(v.id==name and v.seconds>0) end
    assert(n==24,id..": "..n)
end
local own=layers.clips({clip_seconds={drive_idle=3,luca_kiss=2.5},motion_clips={react_nod="luca_kiss"}})
assert(own.react_nod.id=="luca_kiss" and own.react_nod.seconds==2.5 and own.drive_idle.seconds==3 and not own.boost)
-- the layers are listed in the order the engine evaluates them, and sharing bones is mutual
for i,d in ipairs(layers.LAYERS) do
    assert(i==1 or d.order>layers.LAYERS[i-1].order)
    for _,o in ipairs(layers.LAYERS) do assert((d.overlaps[o.name]==true)==(o.overlaps[d.name]==true),d.name.." and "..o.name) end
    for clip in pairs(d.over or {}) do assert(motion.LOOPING[clip] or motion.GUIDED[clip],clip) end
end

-- a gesture: fades in, plays once, crosses over to the base and is taken off; the base runs on all the while
fresh()
local s=layers.new(spawn("a"),clips(),"Tester")
assert(layers.base(s,"drive_idle")=="drive_idle" and models.a.base.mode=="loop")
local ok,seconds=layers.request(s,"head",{clip="react_nod",blend=.1})
assert(ok and seconds==.5 and layers.state(s,"head")=="react_nod" and models.a.layers["#head"].mode=="once")
local before=models.a.base.cursor
run(s,.2);assert(select(2,layers.state(s,"head"))=="on" and math.abs(models.a.base.cursor-before-.1)<1e-6,"the base runs on")
run(s,.35);assert(select(2,layers.state(s,"head"))=="out" and models.a.layers["#head"].clip=="drive_idle")
assert(math.abs(models.a.layers["#head"].cursor-models.a.base.cursor)<1e-6,"the leaving layer runs with the base")
run(s,.2);assert(not select(2,layers.state(s,"head")) and not models.a.layers["#head"] and models.a.base.clip=="drive_idle")
-- rate and offset
ok,seconds=layers.request(s,"head",{clip="react_nod",rate=9,offset=.5});assert(ok and math.abs(seconds-.5*.5/1.6)<1e-9);run(s,1)
-- held until it is released
assert(layers.request(s,"head",{clip="react_shake",hold=true}));run(s,5)
assert(select(2,layers.state(s,"head"))=="on");layers.release(s,"head",.1);run(s,.3);assert(not models.a.layers["#head"])

-- priority: lower and equal are refused, higher takes over as soon as the running cross-fade is done
assert(layers.request(s,"head",{clip="react_nod",priority=2,hold=true}))
assert(select(2,layers.request(s,"head",{clip="react_shake",priority=2}))=="busy" and select(2,layers.request(s,"head",{clip="react_shake"}))=="busy")
assert(layers.request(s,"head",{clip="react_shake",priority=3}) and layers.state(s,"head")=="react_nod","it waits for the fade")
assert(select(2,layers.request(s,"head",{clip="react_surprise",priority=3}))=="busy","one waits, the first one")
assert(layers.request(s,"head",{clip="react_surprise",priority=4}))
run(s,.25);assert(layers.state(s,"head")=="react_surprise");layers.release(s,"head")
run(s,.1);assert(layers.request(s,"head",{clip="react_nod"}),"a leaving layer is taken over by anyone");run(s,2);assert(not models.a.layers["#head"])

-- the base decides: steering keeps the gesture, a hit ends it with the blend of the hit, and nothing starts over a hit
assert(layers.request(s,"head",{clip="react_nod",hold=true}));run(s,.3)
layers.base(s,"steer_left",nil,nil,.4);assert(models.a.base.rate==0 and models.a.base.cursor==.4)
layers.step(s,DT);layers.cursor(s,.6);engine(DT);assert(layers.state(s,"head")=="react_nod" and models.a.base.cursor==.6)
layers.base(s,"bump_left");assert(models.a.layers["#head"].clip=="bump_left" and models.a.layers["#head"].blend==motion.BLEND.bump_left)
assert(select(2,layers.request(s,"head",{clip="react_nod"}))=="base");run(s,.1);assert(not models.a.layers["#head"])
-- the base changes again while the layer leaves: it crosses over once more; a guided clip is followed
layers.base(s,"drive_idle");assert(layers.request(s,"head",{clip="react_nod",hold=true,blend=.1}));run(s,.2);layers.release(s,"head",.2);run(s,.1)
layers.base(s,"steer_right",nil,nil,.1)
for i=1,40 do layers.step(s,DT);layers.cursor(s,.1+i*.02);engine(DT) end
assert(not models.a.layers["#head"] and models.a.base.clip=="steer_right")
-- a hit in the middle of the fade-in waits for it
layers.base(s,"drive_idle");layers.request(s,"head",{clip="react_nod"});run(s,.05);layers.base(s,"bump_right");run(s,.5);assert(not models.a.layers["#head"])
-- a waiting gesture is forgotten when the base no longer allows it
layers.base(s,"drive_idle");layers.request(s,"head",{clip="react_nod",hold=true});layers.request(s,"head",{clip="react_shake",priority=2});layers.base(s,"bump_left")
run(s,1);assert(not models.a.layers["#head"] and not s.waiting)

-- pause: both stand still, nothing starts or ends; then both go on
layers.base(s,"drive_idle");layers.request(s,"head",{clip="react_nod",rate=.5,blend=.1});run(s,.3);layers.pause(s,true)
local b,l=models.a.base.cursor,models.a.layers["#head"].cursor
run(s,3);assert(models.a.base.cursor==b and models.a.layers["#head"].cursor==l and select(2,layers.request(s,"head",{clip="react_shake",priority=9}))=="paused")
layers.base(s,"drive_idle");assert(models.a.base.rate==0,"a clip started in the pause waits")
layers.pause(s,false);assert(models.a.base.rate==1 and models.a.layers["#head"].rate==.5);run(s,1.5);assert(not models.a.layers["#head"])
-- restart out of a pause with a gesture on and another one waiting
layers.request(s,"head",{clip="react_nod",hold=true});layers.request(s,"head",{clip="react_shake",priority=2});layers.pause(s,true)
cut(layers.reset,s);assert(not models.a.layers["#head"] and not s.waiting and models.a.base.clip=="drive_idle" and models.a.base.rate==1);run(s,1);assert(not models.a.layers["#head"])

-- missing clips: known from the list, or found out when the engine did not start it; one line each, the base falls back to the idle loop
spawn("b",nil,{boost=true,special=true});local c=clips();c.special={id="special",seconds=.4};c.reverse=nil
local u=layers.new("b",c,"Tester B");layers.base(u,"drive_idle")
for _=1,3 do
    local clip,asked=layers.base(u,"boost");assert(clip=="drive_idle" and asked==false and models.b.base.clip=="drive_idle" and models.b.base.mode=="loop")
    assert(layers.base(u,"reverse")=="drive_idle" and layers.base(u,"drive_idle")=="drive_idle")
    assert(select(2,layers.request(u,"head",{clip="special"}))=="clip" and select(2,layers.request(u,"head",{clip="nobody"}))=="clip" and not models.b.layers["#head"])
end
assert(fault("boost")==1 and fault("reverse")==1 and fault("nobody")==1 and fault("special")==1,"one line for every missing clip")
layers.request(u,"head",{clip="react_nod",hold=true});run(u,.3);c.special={id="special",seconds=.4}
assert(select(2,layers.request(u,"head",{clip="special",priority=2}))=="clip" and layers.state(u,"head")=="react_nod","the running gesture stays");cut(layers.cancel,u,"head")
-- a model without the bone: this layer stays off, the rest works
local v=layers.new(spawn("c",{spine=true}),clips(),"Tester C");layers.base(v,"drive_idle")
assert(select(2,layers.request(v,"head",{clip="react_nod"}))=="layer" and fault("no bone neck")==1 and layers.base(v,"boost")=="boost")
-- layers the contract does not allow, and unknown ones
for _,name in ipairs({"body","arms","tail"}) do assert(select(2,layers.request(s,name,{clip="react_nod"}))=="layer") end

-- layers that share bones (only the test scene may use the body): never two gestures, the higher priority wins whatever the order of the calls
local all={};for i,d in ipairs(layers.LAYERS) do local o={};for k,x in pairs(d) do o[k]=x end;o.allowed=nil;all[i]=o end
local w=layers.new(spawn("d"),clips(),"Tester D",all);layers.base(w,"drive_idle")
assert(layers.request(w,"body",{clip="brake",hold=true}) and select(2,layers.request(w,"head",{clip="react_nod"}))=="busy");run(w,.3)
assert(layers.request(w,"head",{clip="react_nod",priority=2,hold=true}) and not models.d.layers["#head"]);run(w,.3)
assert(models.d.layers["#head"].clip=="react_nod" and not models.d.layers["#body"],"the body left first")
assert(layers.request(w,"arms",{clip="steer_left",hold=true}) and models.d.layers["#arms"],"arms and head share nothing")
assert(layers.request(w,"body",{clip="brake",priority=3}));run(w,.5);assert(models.d.layers["#body"] and not models.d.layers["#head"] and not models.d.layers["#arms"]);run(w,3)

-- a model that is gone: every call is harmless, before and after the object is deleted
layers.request(w,"head",{clip="react_nod"});cut(layers.close,w);assert(not models.d.layers["#head"]);models.d=nil;layers.close(w)
layers.request(v,"body",{clip="brake"});models.c=nil;layers.close(v)
for _,x in ipairs({w,v}) do layers.step(x,DT);layers.cursor(x,.2);layers.pause(x,true);layers.reset(x);layers.cancel(x,"head");layers.release(x,"head");assert(layers.base(x,"drive_idle")==nil and select(2,layers.request(x,"head",{clip="react_nod"}))=="gone") end

-- handles: one per definition, whatever the number of drivers; `shutdown` gives them back and the next gesture makes a new one
local made=live
for i=1,50 do local x=layers.new(spawn("n"),clips(),"Tester N");layers.base(x,"drive_idle");layers.request(x,"head",{clip="react_nod"});cut(layers.close,x);models.n=nil end
assert(live==made and live<=6,"handles grow: "..live)
cut(layers.shutdown);assert(live==0);assert(layers.request(s,"head",{clip="react_nod"}) and live==1);run(s,1)

-- twelve drivers at random: no error from the engine copy, never two gestures on shared bones, and a driver does exactly the same alone as among the others
local BASE={"drive_idle","steer_left","steer_right","boost","reverse","drift_left","bump_left","jump_landing","brake","seated_victory"}
local GESTURE={"react_nod","react_shake","react_surprise","drift_right"}
local LAYER={"head","head","body","arms"}
local function dice(seed) local x=seed*7919+17;return function(n) x=(x*16807)%2147483647;return x%n+1 end end
local function play(ids,frames)
    layers.shutdown();fresh();local field={}
    for _,i in ipairs(ids) do local url="k"..i;field[#field+1]={s=layers.new(spawn(url),clips(),url,all),roll=dice(i),url=url};layers.base(field[#field].s,"drive_idle") end
    local most=0
    for _=1,frames do
        for _,k in ipairs(field) do
            local roll,x=k.roll,k.s
            if roll(25)==1 then local clip=BASE[roll(#BASE)];layers.base(x,clip,nil,nil,motion.GUIDED[clip] and roll(100)/101 or nil) elseif x.cursor then layers.cursor(x,roll(100)/101) end
            if roll(20)==1 then layers.request(x,LAYER[roll(4)],{clip=GESTURE[roll(4)],priority=roll(4),rate=.5+roll(10)/10,blend=roll(4)/20-.05,hold=roll(3)==1}) end
            if roll(60)==1 then layers.release(x,LAYER[roll(4)],roll(3)/10) end
            if roll(90)==1 then layers.pause(x,not x.paused) end
            if roll(700)==1 then cut(layers.reset,x) elseif roll(500)==1 then cut(layers.cancel,x,LAYER[roll(4)]) end
            layers.step(x,DT)
            local body=x.slot.body.request~=nil
            assert(not (body and (x.slot.head.request or x.slot.arms.request)),"two gestures on the same bones")
            local n=0;for name in pairs(models[k.url].layers) do n=n+1;assert(x.slot[name:sub(2)].request or x.slot[name:sub(2)].follows,"a layer nobody knows") end
            most=math.max(most,n)
        end
        engine(DT)
    end
    for _,k in ipairs(field) do layers.pause(k.s,false);for _,n in ipairs({"body","arms","head"}) do layers.release(k.s,n) end;layers.base(k.s,"drive_idle");run(k.s,3);assert(not next(models[k.url].layers),"a layer stayed") end
    return trace,most
end
local together,most=play({1,2,3,4,5,6,7,8,9,10,11,12},6000)
assert(most==2 and live==3 and #lines==0,"two layers at most, three handles, no fault: "..most.." "..live.." "..tostring(lines[1]))
local function of(list,url) local out={};for _,l in ipairs(list) do if l:sub(1,#url+1)==url.." " then out[#out+1]=l end end;return table.concat(out,"\n"),#out end
-- (the clean-up at the end runs one driver after the other, so only the part before it is compared)
local alone=play({7},6000);local a7,b7=of(together,"k7"),of(alone,"k7");assert(#b7>2000 and a7:sub(1,#b7-400)==b7:sub(1,#b7-400),"another driver changed what this one does")
local again=play({1,2,3,4,5,6,7,8,9,10,11,12},6000);assert(table.concat(again,"\n")==table.concat(together,"\n"),"the same input, the same result")
-- a guided gesture (the rewind): it stands where it is told, also when it had to wait, and leaves only when it is released; `shown` is what the recorder writes down
layers.shutdown();fresh()
local g=layers.new(spawn("g"),clips(),"Guided");layers.base(g,"steer_left",nil,nil,.4)
assert(layers.request(g,"head",{clip="react_nod"}) and layers.shown(g,"head")=="react_nod");run(g,.3)
local _,at=layers.shown(g,"head");assert(at==models.g.layers["#head"].cursor and at>0)
layers.release(g,"head",.1);assert(layers.shown(g,"head")==nil,"what leaves is not written down");layers.cancel(g,"steering")
ok,seconds=layers.request(g,"head",{clip="react_shake",cursor=.25});assert(ok and seconds==SECONDS.react_shake)
layers.seek(g,"head",.3);run(g,.4);layers.seek(g,"head",.5);run(g,2)
assert(layers.shown(g,"head")=="react_shake" and select(2,layers.shown(g,"head"))==.5 and models.g.layers["#head"].rate==0)
cut(layers.clear,g);assert(not models.g.layers["#head"] and models.g.base.clip=="steer_left" and layers.shown(g,"head")==nil,"`clear` leaves the body alone")
layers.seek(g,"head",.1);layers.seek(g,"nothing",.1)
layers.shutdown();assert(live==0)
for _,n in ipairs(names) do rawset(_G,n,saved[n]) end
package.loaded["game.core.racers.animation_layers"]=nil
print("PASS animation_layers: "..#together.." starts and ends of twelve drivers checked")
