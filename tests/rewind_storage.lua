local storage=require 'game.core.rewind.storage'
local snapshot=require 'game.core.rewind.snapshot'
local defs=require 'game.core.racers.definitions'
local r=defs.data.race_entries[1]
local track={id='test',width=10,points={{x=0,z=0}}}
local s={seed=2147483647,mode='solo',difficulty={id='warm_up'},entries={r},track=track,world={id='test'},weather={enabled=true,seed=4294967295,road_wetness=0,snow_amount=0,rain_intensity=0,snow_intensity=0,ambient_darkness=0,haze=0,cloud_amount=0,precipitation=0},clock={time=1},race={elapsed=1},karts={{x=0,y=0,z=0,yaw=0,grounded=true}}}
local a=snapshot.capture(s);s.race.elapsed=2;s.clock.time=2;local b=snapshot.capture(s)
s.rewind={clips={{kind='jump',score=70,time=1,driver=1,lap=1,frames={a,b}}}}
local files,encoded={},{}
local writes=0
sys={get_save_file=function(_,name) return '/virtual/'..name end}
json={encode=function(d) local key='json-'..(#encoded+1);encoded[#encoded+1]=d;encoded[key]=d;return key end,decode=function(t) assert(encoded[t]);return encoded[t] end}
local realio=io;local remove,rename=os.remove,os.rename
io={open=function(path,mode)
    if mode=='rb' and not files[path] then return nil end
    local file={path=path,mode=mode}
    function file:seek() return #files[self.path] end
    function file:read() return files[self.path] end
    function file:write(text) files[self.path]=text;writes=writes+1;return self end
    function file:close() return true end
    return file
end}
os.rename=function(a,b) files[b]=files[a];files[a]=nil;return true end
os.remove=function(a) local exists=files[a]~=nil;files[a]=nil;return exists end
assert(writes==0 and #storage.list()==0)
assert(storage.save(s));assert(writes==1 and #storage.list()==1)
assert(storage.load(1).seed==2147483647 and storage.load(1).clips[1].frames[1].k[1][1]==0)
local first=files[storage.path(1)]
local envelope=encoded[first];local sum=envelope.checksum;envelope.checksum=sum+1
assert(not storage.load(1),'payload checksum mismatch safely rejected');envelope.checksum=sum
for _=2,8 do assert(storage.save(s)) end
assert(not storage.save(s) and files[storage.path(1)]==first,'full library never overwrites')
assert(storage.delete(1) and #storage.list()==7)
files[storage.path(1)]='damaged'
assert(not storage.load(1) and storage.list()[1].invalid,'damaged files can be deleted')
assert(storage.delete(1))
local d=encoded[1];d.version=999;assert(not storage.valid(d));d.version=1
do      -- the gesture on the driver's head layer: optional, a name and a place between 0 and 1
    local k=d.clips[1].frames[1].k[1];local was={k[25],k[26]}
    for _,bad in ipairs({{7,.5},{'react_nod'},{'react_nod',1.5},{'react_nod',0/0}}) do k[25],k[26]=bad[1],bad[2];assert(not storage.valid(d),'a broken gesture is rejected') end
    k[25],k[26]='react_nod',.5;assert(storage.valid(d),'a recorded gesture is accepted');k[25],k[26]=was[1],was[2]
end
d.clips[1].frames[1].k[1][1]=0/0;assert(not storage.valid(d),'nonfinite snapshots rejected')
io=realio;os.remove=remove;os.rename=rename
print('Rewind storage: opt-in writes, bounded library, load, delete, no overwrite, corrupt/version/nonfinite rejection passed')
