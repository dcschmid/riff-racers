-- Sprint 5 S5-09: what a kart-against-kart contact takes from each kart in an AI field, against the speed the two close at. The resolver (game/core/race/contact.lua + controller.contact) removes from
-- every kart its OWN velocity along the contact normal, not the relative one. Per `significant_collision` of kind kart (one per kart and overlapping tick): `severity` = what the kart loses,
-- `impact_speed` = the closing speed of the pair. python3 tools/validation/run_lua.py tools/validation/contact_share.lua TRACK SEED  (not part of validate)
hash=hash or function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local field=require "tests.weather_field"
local catalog=require "game.content.catalog"
local overlay=require "game.core.overlay"
local events=require "game.core.audio.events"
local args=ARGS or {}
local id=args[1] or "iron_chorus"
local entry=catalog.track(id)
local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
local n,lost_sum,closing_sum,gentle,gentle_lost,contacts_seen=0,0,0,0,0,{}
local episodes=0
local last_tick={}
field.run({world=world,track=entry.runtime,difficulty="headliner",seed=tonumber(args[2]) or 731,laps=3,max_seconds=3*200,telemetry=false,on_tick=function(s,tick)
    if tick==1 then
        events.on(s.bus,"significant_collision",function(d)
            if d.kind~="kart" then return end
            n=n+1
            lost_sum=lost_sum+d.severity;closing_sum=closing_sum+d.impact_speed
            if d.impact_speed<2 and d.severity>6 then gentle=gentle+1;gentle_lost=gentle_lost+d.severity end
            local key=d.driver_id..":"..d.other_id
            if not last_tick[key] or tick-last_tick[key]>6 then episodes=episodes+1 end
            last_tick[key]=tick
        end)
    end
end})
print(string.format("CONTACT %s seed=%s events=%d episodes=%d mean_closing=%.2f mean_taken_from_the_kart=%.2f  gentle_contacts(closing<2 m/s, kart loses >6 m/s)=%d (%.0f %%) mean_lost_there=%.1f",
    id,args[2] or 731,n,episodes,closing_sum/math.max(1,n),lost_sum/math.max(1,n),gentle,100*gentle/math.max(1,n),gentle_lost/math.max(1,gentle)))
