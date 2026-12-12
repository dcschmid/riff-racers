-- Break the scene in memory so a lamp's level follows the music; the contract must report it. Usage: luajit negative.lua
package.path="./?.lua;"..package.path
local source=assert(io.open('game/core/environment/life.lua')):read('*a')
local changed,n=source:gsub('local level=%(lit or phase>%.02%) and 1 or %.12','local level=(lit or phase>.02) and energy or .12*energy')
assert(n==1,'mutation did not apply')
package.preload['game.core.environment.life']=function() return assert(loadstring(changed,'life'))() end
local ok,why=pcall(dofile,'tests/hazard_contract.lua')
assert(not ok and tostring(why):find('warning follows the music',1,true),'not reported: '..tostring(why))
print('NEGATIVE PASS: a lamp that follows the music is reported; first line: '..tostring(why):match('hazard contract:%s*([^\n]*)'))
