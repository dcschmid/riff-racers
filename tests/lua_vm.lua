-- game/core/lua_vm.lua: the limits of the Lua compiler are set where there is one, and a platform without it (HTML5: plain Lua 5.1) is left alone. The gain itself is an engine measurement (game/main/lua_profile.lua).
local limits=require "game.core.lua_vm"
local n=0
local function check(c,msg) n=n+1;assert(c,msg) end
local real_jit,real_opt=rawget(_G,"jit"),package.loaded["jit.opt"]
local seen
-- the collector is set on every platform, before anything about the compiler
local real_gc,asked=collectgarbage,{}
collectgarbage=function(what,value) if what=="setpause" or what=="setstepmul" then asked[what]=value;return 200 end return real_gc(what,value) end
rawset(_G,"jit",{status=function() return true end})
package.loaded["jit.opt"]={start=function(...) seen={...} end}
check(limits.apply()==true,"with a compiler the limits are set")
check(seen[1]=="maxtrace="..limits.maxtrace and seen[2]=="maxmcode="..limits.maxmcode,"both limits reach it as LuaJIT options")
check(limits.maxtrace>=12000 and limits.maxtrace<=65535,"room for twice the 6000 traces of a race, inside LuaJIT's 16 bit trace number")
check(limits.maxmcode>=8192,"at least 8 MiB of machine code")
package.loaded["jit.opt"]={start=function() error("unknown option") end}
check(limits.apply()==false,"a compiler that refuses the option does not stop the game")
-- Macs with an Apple processor (Defold issue 14186): one large area for the machine code, because the system may refuse the place for a second one
local function options(os_name,arch,refuse)
    local list={}
    rawset(_G,"jit",{os=os_name,arch=arch})
    package.loaded["jit.opt"]={start=function(...) for i=1,select("#",...) do local o=select(i,...);if refuse and o:find(refuse,1,true) then error("unknown option") end;list[#list+1]=o end end}
    return limits.apply(),table.concat(list," ")
end
local applied,given=options("OSX","arm64")
check(applied and given:find("sizemcode="..limits.sizemcode,1,true) and given:find("maxtrace=",1,true),"a Mac with an Apple processor gets the large area")
for _,other in ipairs({{"OSX","x64"},{"Linux","x64"},{"Linux","arm64"},{"Windows","x64"}}) do
    local _,plain=options(other[1],other[2]);check(not plain:find("sizemcode",1,true),"not "..other[1].." "..other[2])
end
applied,given=options("OSX","arm64","sizemcode");check(applied and given:find("maxmcode=",1,true),"refusing the area does not lose the limits")
check(limits.sizemcode*1024>=(limits.keep+7600)*1450 and limits.sizemcode<=limits.maxmcode/2 and limits.sizemcode<65536,"it holds the longest session between two clean-ups (1.4 KiB per trace), a second one stays allowed, and both lie within the reach of an ARM jump")
package.loaded["jit.opt"]=nil
check(limits.apply()==false,"no option module: nothing happens")
-- the store is emptied only while a race loads and only when it holds more than `keep` traces
local real_util,flushed,held=package.loaded["jit.util"],0,0
rawset(_G,"jit",{flush=function() flushed=flushed+1 end})
package.loaded["jit.util"]={traceinfo=function(number) return number<=held and {} or nil end}
held=limits.keep-1;check(limits.tidy()==false and flushed==0,"a store with room is kept: the code of the last race runs on")
held=limits.keep;check(limits.tidy()==true and flushed==1,"a full one is emptied once")
check(limits.keep>=8000 and limits.keep+8000<=limits.maxtrace,"one race (up to 7600 traces) fits below the mark, and one more fits between the mark and the limit")
package.loaded["jit.util"]=nil
local real_preload=package.preload["jit.util"];package.preload["jit.util"]=nil
check(limits.tidy()==false and flushed==1,"without the counter nothing is emptied")
package.preload["jit.util"]=real_preload;package.loaded["jit.util"]=real_util
rawset(_G,"jit",nil)
check(limits.tidy()==false,"no compiler: nothing to empty")
check(limits.apply()==false,"no compiler: nothing happens")
check(asked.setpause==limits.pause and asked.setstepmul==limits.stepmul,"the collector is set, also without a compiler")
check(limits.pause>100 and limits.pause<200,"a new collection starts before the memory has doubled, and never runs without a pause")
collectgarbage=real_gc
rawset(_G,"jit",real_jit);package.loaded["jit.opt"]=real_opt
local source=assert(io.open("game/app/controller.script")):read("*l")
check(source:find('require("game.core.lua_vm").apply()',1,true)==1,"it is the first line of the application")
local boot=assert(io.open("game/main/bootstrap.script")):read("*a")
check(boot:find('function init(self)\n    require("game.core.lua_vm").tidy()',1,true)~=nil,"it is emptied at the start of loading a race, nowhere else")
print("LUA VM PASS: "..n.." checks")
