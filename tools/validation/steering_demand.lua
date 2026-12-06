-- Sprint 5 S5-06: how much of each track needs a steering value BELOW the analog dead zone (0.2) at 80 % of the top speed (estimate from the node polyline, per node: heading change over node length).
-- python3 tools/validation/run_lua.py tools/validation/steering_demand.lua   (not part of validate)
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=hash or function(v) return v end
local catalog=require "game.content.catalog"
local query=require "game.core.track.query"
local tuning=require "game.core.kart.tuning"
local T=tuning
for _,item in ipairs(catalog.tracks) do
    local ok,track=pcall(require,item.runtime_module)
    if ok then
        query.prepare(track)
        local pts=track.points;local n=#pts
        local total,gentle,mid,tight=0,0,0,0
        for i=1,n do
            local a,b,c=pts[(i-2)%n+1],pts[i],pts[i%n+1]
            local h1=math.atan2(b.x-a.x,b.z-a.z);local h2=math.atan2(c.x-b.x,c.z-b.z)
            local d=h2-h1;while d>math.pi do d=d-2*math.pi end while d<-math.pi do d=d+2*math.pi end
            local len=math.sqrt((c.x-b.x)^2+(c.z-b.z)^2)
            local v=0.8*T.maximum_speed
            local ratio=math.min(1,v/T.maximum_speed)
            local curve=T.steering_low_speed+(T.steering_high_speed-T.steering_low_speed)*ratio
            local per_steer=T.steering_strength*curve
            local omega=math.abs(d)/(len/v)
            local steer=omega/per_steer
            total=total+len
            if steer>0.01 and steer<0.2 then gentle=gentle+len elseif steer>=0.2 and steer<=1 then mid=mid+len elseif steer>1 then tight=tight+len end
        end
        print(string.format("%-22s length=%7.0f needs_steer_0.01-0.2=%5.1f%% 0.2-1.0=%5.1f%% >1.0=%5.1f%%",item.id,total,100*gentle/total,100*mid/total,100*tight/total))
    end
end
