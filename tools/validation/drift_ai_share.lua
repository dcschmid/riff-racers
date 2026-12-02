-- Sprint 5 S5-08: how often the AI field drifts with the stick nearly centred (|steer| < 0.18, the controller's entry threshold). python3 tools/validation/run_lua.py tools/validation/drift_ai_share.lua TRACK SEED  (not part of validate)
hash=hash or function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local field=require "tests.weather_field"
local catalog=require "game.content.catalog"
local overlay=require "game.core.overlay"
local args=ARGS or {}
local id=args[1] or "iron_chorus"
local entry=catalog.track(id)
local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
local drifting,low,total_charge_low,starts=0,0,0,0
local prev={}
field.run({world=world,track=entry.runtime,difficulty="headliner",seed=tonumber(args[2]) or 731,laps=3,max_seconds=3*200,telemetry=false,on_tick=function(s,tick)
  for i,k in ipairs(s.karts) do
    if k.drifting then
      drifting=drifting+1
      if math.abs(k.visual_steer or 0)<0.18 then low=low+1 end
    end
  end
end})
print(string.format("AIDRIFT %s drifting_ticks=%d with_|steer|<0.18=%d share=%.3f",id,drifting,low,low/math.max(1,drifting)))
