import subprocess, sys
HEAD = "package.path='./?.lua;'..package.path\nmath.atan2=math.atan2 or function(y,x) return math.atan(y,x) end\nlocal t=require 'game.worlds.metal.track'\n"
CASES = [
    ('gate 5 narrowed to 2 m', 'lap_integrity', "t.checkpoints[5].span={-1,1}"),
    ('gate order not enforced', 'lap_integrity', "local m=require 'game.core.race.manager';local p=m.progress;m.progress=function(r,id,...) local d=r.drivers[id];p(r,id,...)\n local q=require 'game.core.track.query';local a,b,c,e,y=...\n for k,g in ipairs(r.track.checkpoints) do if k~=d.last_gate and q.crossed(g,a,b,c,e,y) then d.next_gate=k;p(r,id,a,b,c,e,y) end end end"),
    ('recovery 60 m ahead', 'lap_integrity', "local m=require 'game.core.race.manager';local f=m.recovery_spawn;m.recovery_spawn=function(r,id,k) local s=f(r,id,k);s.x,s.z=s.x+math.sin(s.yaw)*60,s.z+math.cos(s.yaw)*60;return s end"),
    ('recovery behind a barrier', 'recovery_zones', "local m=require 'game.core.race.manager';local f=m.recovery_spawn;m.recovery_spawn=function(r,id,k) local s=f(r,id,k);s.x,s.z=s.x+math.cos(s.yaw)*30,s.z-math.sin(s.yaw)*30;return s end"),
    ('hazard reaching a respawn', 'recovery_zones', "local h=t.timed_hazards[1];h.node=t.respawns[3].node;h.reach=14"),
    ('overpass gate after a ramp', 'lap_integrity', "local q=require 'game.core.track.query';local p=q.prepare;q.prepare=function(tr) p(tr);if tr.id=='iron_chorus' then tr.checkpoints[17].layered=true end;return tr end"),
]
for name, module, code in CASES:
    src = HEAD + code + "\nrequire 'tests.%s'" % module
    done = subprocess.run([sys.executable, '-B', '-c', "import sys;sys.path.insert(0,'tools/validation');import lua;sys.exit(lua.run(sys.stdin.read()))"], input=src, capture_output=True, text=True, timeout=500)
    last = (done.stdout + done.stderr).strip().splitlines()[-1]
    print('%-28s exit %d | %s' % (name, done.returncode, last[:170]))
