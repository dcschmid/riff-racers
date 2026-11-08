local controller=require "game.core.kart.controller"
local tuning=require "game.core.kart.tuning"
local weather=require "game.core.weather.manager"
local gameplay=require "game.core.weather.gameplay"
local fixtures=require "tests.fixtures"
local handling={speed_multiplier=1,grip_multiplier=1}
local function drive(k,input,ticks,w)
    for _=1,ticks do
        k.grip_scale,k.yaw_scale=nil,nil
        if w then gameplay.apply(k,w.gameplay) end
        controller.step(k,input,tuning,handling,fixtures.flat(),1/60,function() end)
    end
end
local function new() return controller.new({x=0,y=.28,z=0,yaw=0}) end
return function()
    describe("Vehicle and weather",function()
        test("acceleration speed ceiling braking and finite state",function()
            local k=new();drive(k,{throttle=1,brake=0,steer=0},600)
            assert_greater_than(k.speed,20);assert_less_than(k.speed,30)
            drive(k,{throttle=0,brake=1,steer=0},30);assert_less_than(k.speed,20)
            assert_equal(k.speed,k.speed)
        end)
        test("drift charges and release provides the existing boost",function()
            local k=new();drive(k,{throttle=1,brake=0,steer=0},240)
            drive(k,{throttle=1,brake=0,steer=.6,drift=true},110)
            assert_true(k.drifting);assert_greater_than(k.charge,1.5)
            drive(k,{throttle=1,brake=0,steer=.6,drift=false},1)
            assert_greater_than(k.boost_time,0);assert_equal(k.charge,0)
        end)
        test("wall response removes inward velocity",function()
            local k=new();k.vx=-10;k.vz=4;controller.contact(k,1,0,.5,tuning)
            assert_equal(k.vx,0);assert_less_than(k.vz,4)
        end)
        test("dry weather leaves deterministic handling identical",function()
            local a,b=new(),new();local input={throttle=1,brake=0,steer=.2}
            drive(a,input,300);drive(b,input,300,weather.disabled())
            assert_equal(a.x,b.x);assert_equal(a.z,b.z);assert_equal(a.speed,b.speed)
        end)
        for _,row in ipairs({{"iron_chorus","heavy_rain"},{"frostfire_run","heavy_snow"}}) do
            test(row[2].." affects shared road grip",function()
                local w=weather.new(row[1],{seed=731,laps=3,override={state=row[2],wetness=1,snow=row[2]=="heavy_snow" and 1 or 0}})
                local k=new();gameplay.apply(k,w.gameplay)
                assert_equal(w.current_state,row[2]);assert_less_than(k.grip_scale,1)
                drive(k,{throttle=1,brake=0,steer=.2},120,w)
                assert_equal(k.speed,k.speed);assert_greater_than(k.speed,0)
            end)
        end
    end)
end
