-- S4-12: the engine curves against what the real engine's driving data showed (docs/engineering/audio-sprint-4/engine-tuning-notes.md).
--   * the gas is taken fast and let go slowly: a short lift barely dips the level, a long one still drops fully;
--   * the pitch follows the speed above the kart's top speed (boost, its decay) up to the headroom, instead of sitting at the cap; below the top speed it is the old curve;
--   * nothing a curve can produce exceeds the pitch range, or 1.0 in gain (clipping headroom), anywhere on the speed x gas x boost x air grid;
--   * speed noise around the layer thresholds does not become level flutter.
-- Pure engine.parameters, no session and no audio service.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(v,m) checks=checks+1;assert(v,m) end
local function near(a,b,tol) return math.abs(a-b)<=tol end
package.loaded["game.core.audio.service"]={voices={active={}}}
local engine=require "game.core.audio.engine"
local profile=require("game.content.audio.engines").standard
local DT=1/60
local function state() return {id=1,profile=profile,speed=0,throttle=0,low=0,high=0,pitch=1,opponents={},candidates={},candidate_cache={},selected={},frame=0} end
local function run(s,kart,frames,maximum) for _=1,frames do engine.parameters(s,kart,maximum or 25,DT) end return s end

-- 1. the profile ------------------------------------------------------------------------------------------------------------------------------------------------------------
check(profile.throttle_release>=profile.throttle_response and profile.throttle_response==.08,"the gas is let go no faster than it is taken (response "..profile.throttle_response..", release "..profile.throttle_release..")")
check(profile.throttle_release>=.2 and profile.throttle_release<=.5,"release is 0.2 to 0.5 s: below, short lifts pump the level (8.5 dips/min on the recorded lap at 0.08); above, a lift is not audible in time")
check(profile.overspeed_pitch>0 and profile.overspeed_pitch<=.15,"the over-speed pitch exists and is small")

-- 2. asymmetric gas -----------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local cruise={speed=22,throttle=1,boost_time=0,grounded=true}
    local s=run(state(),cruise,300)
    check(near(s.throttle,1,1e-3),"full gas settles at 1")
    local lifted=run(s,{speed=22,throttle=0,boost_time=0,grounded=true},12)         -- a 0.2 s lift, the median of the recorded lap
    check(lifted.throttle>=.45,string.format("a 0.2 s lift takes the gas down to %.2f (an 80 ms release would give %.2f)",lifted.throttle,math.exp(-.2/.08)))
    run(lifted,cruise,30)
    local long=run(state(),cruise,300)
    run(long,{speed=22,throttle=0,boost_time=0,grounded=true},90)
    check(long.throttle<=.01,"a lift of 1.5 s drops the gas fully")
    local rise=run(state(),{speed=22,throttle=0,boost_time=0,grounded=true},300)
    run(rise,cruise,12)
    check(rise.throttle>=.85,string.format("the gas is still taken quickly: %.2f after 0.2 s",rise.throttle))
    -- the level dip of a 0.2 s lift on the high layer, relative to the full drop of a long lift (the layer at cruise speed is the high one)
    local before=run(state(),cruise,300).high
    local dip=run(run(state(),cruise,300),{speed=22,throttle=0,boost_time=0,grounded=true},12).high
    local full=run(run(state(),cruise,300),{speed=22,throttle=0,boost_time=0,grounded=true},300).high
    check((before-dip)/(before-full)<.55,string.format("a 0.2 s lift moves the high layer by %.0f %% of a full lift (symmetric 80 ms would be %.0f %%)",100*(before-dip)/(before-full),100*(1-math.exp(-.2/.08))))
end

-- 3. over-speed pitch ---------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local previous,strict_from,at_one,at_cap
    for step=0,24 do
        local speed_norm=step*.05
        local s=run(state(),{speed=speed_norm*25,throttle=.5,boost_time=0,grounded=true},600)
        if previous then check(s.pitch>=previous-1e-9,"the pitch never falls when the speed rises ("..speed_norm..")") end
        previous=s.pitch
        if step==20 then at_one=s.pitch end
        if step==24 then at_cap=s.pitch end
        if speed_norm<=1 then
            local old=profile.base_pitch+(profile.high_speed_pitch-profile.base_pitch)*speed_norm+.06*s.throttle
            check(near(s.pitch,old,1e-6),"up to the top speed the pitch is the old curve ("..speed_norm..")")
        end
    end
    check(at_cap-at_one>=profile.overspeed_pitch*.95,string.format("from the top speed to the headroom the pitch rises by %.3f (over-speed %.2f)",at_cap-at_one,profile.overspeed_pitch))
    local beyond=run(state(),{speed=60,throttle=.5,boost_time=0,grounded=true},600)
    check(near(beyond.pitch,at_cap,1e-6),"beyond the headroom the pitch does not keep rising (a wild speed value changes nothing)")
end

-- 4. everything stays inside its range, for EVERY engine profile (standard, light, heavy): the grid of speed x gas x boost x air ---------------------------------------------------
do
    local profiles=require("game.content.audio.engines")
    local count=0
    for name,p in pairs(profiles) do
        count=count+1
        local max_pitch,max_gain,min_pitch=0,0,math.huge
        for step=0,24 do
            for gas=0,4 do
                for flags=0,3 do
                    local s=state();s.profile=p
                    local kart={speed=step*.05*25,throttle=gas/4,boost_time=flags%2,grounded=flags<2}
                    run(s,kart,600)
                    max_pitch=math.max(max_pitch,s.pitch,s.pitch*.96);min_pitch=math.min(min_pitch,s.pitch)
                    max_gain=math.max(max_gain,s.low,s.high)
                end
            end
        end
        check(min_pitch>=p.base_pitch-1e-9 and max_pitch<=1.9,string.format("%s: the pitch stays between %.2f and %.2f (the playback speed the sound system accepts is 0.5 to 2.5)",name,min_pitch,max_pitch))
        check(max_gain<=1,string.format("%s: no layer gain exceeds 1.0 (largest %.3f): the two layers keep their clipping headroom",name,max_gain))
    end
    check(count>=3,"standard, light and heavy exist ("..count.." profiles)")
end

-- 5. speed noise around the thresholds does not become level flutter ---------------------------------------------------------------------------------------------------------
do
    local seed=4242
    local function rnd() seed=(seed*1103515245+12345)%2147483648;return seed/2147483648*2-1 end
    for _,center in ipairs{.3,.6,.93,1.0} do
        local calm,noisy=state(),state()
        run(calm,{speed=center*25,throttle=.5,boost_time=0,grounded=true},300);run(noisy,{speed=center*25,throttle=.5,boost_time=0,grounded=true},300)
        local worst_calm,worst_noisy=0,0
        for frame=1,600 do
            local before_low,before_high=calm.low,calm.high
            engine.parameters(calm,{speed=center*25,throttle=.5,boost_time=0,grounded=true},25,DT)
            worst_calm=math.max(worst_calm,math.abs(calm.low-before_low),math.abs(calm.high-before_high))
            before_low,before_high=noisy.low,noisy.high
            local jitter=(frame%3==1) and rnd()*.06*25 or 0        -- +-6 % of the top speed, a new value every third frame (20 Hz), as the recording is
            engine.parameters(noisy,{speed=center*25+jitter,throttle=.5,boost_time=0,grounded=true},25,DT)
            worst_noisy=math.max(worst_noisy,math.abs(noisy.low-before_low),math.abs(noisy.high-before_high))
        end
        -- the bound is the measured worst case (0.028 per frame at 0.30, where the square-root fade-in of the high layer is steepest, and 0.070 at 0.93, where the low layer fades out the same way) plus a margin; in level terms the noise adds 0.06 dB of modulation
        -- (tools/audio_pipeline/engine_tuning.py, engine-tuning-notes.md), so the equal-power law is kept
        check(worst_calm<1e-9 and worst_noisy<.08,string.format("speed noise of +-6 %% at %.2f moves a layer by at most %.4f per frame (the smoothing absorbs it)",center,worst_noisy))
    end
end

print("AUDIO ENGINE CURVES PASS: "..checks.." checks")
