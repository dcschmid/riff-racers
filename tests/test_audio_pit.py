import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/validation'))
from lua import run

class PitMusicHooks(unittest.TestCase):
    def test_two_humans_share_duck_and_ai_never_holds_it(self):
        self.assertEqual(run('''
local hooks={}
package.loaded['game.core.audio.service']={play_world=function() end,music_hook=function(name,data)
    assert(name=='duck' and data.reason=='pit_service');hooks[#hooks+1]=data.active
end}
local pit=require 'game.core.audio.pit'
local function kart() return {x=0,z=0,pit={state='PIT_SERVICING',service=0,duration=3}} end
local session={karts={kart(),kart(),kart()},participants={{type='human'},{type='human'},{type='ai'}}}
local state={}
pit.step(state,session);assert(#hooks==1 and hooks[1]==true)
pit.step(state,session);assert(#hooks==1,'steady service duplicated hook')
session.karts[1].pit.state='RACING';pit.step(state,session)
assert(#hooks==1,'first human release cleared second human service')
session.karts[2].pit.state='RACING';pit.step(state,session)
assert(#hooks==2 and hooks[2]==false,'AI service kept human music ducked')
pit.step(state,session);assert(#hooks==2,'steady release duplicated hook')
print('PIT MUSIC HOOK PASS two humans, AI exclusion, release and idempotency')
'''),0)
