-- Podium choreography (pure): who reacts to whom after the winner has been revealed, from the ACTUAL finishing order of the race or the championship table.
-- No fixed sequence and no favoured figure: each runner-up and third place asks the same profile/relationship choice as in a race (`podium_below` toward the winner,
-- or toward a related driver standing on the podium), and a second beat (`podium_follow`, mostly a respectful nod) follows after the first one has played out.
-- The winner keeps the victory performance. The result is a list of beats the scene plays with its own clock; the scene skips them when the ceremony is skipped.
local data=require "game.content.foundation.reactions"
local choice=require "game.core.reactions.choice"
local relationships=require "game.core.reactions.relationships"
local rng=require "game.core.weather.rng"
local rivalry=require "game.core.ai.rivalry"
local L=data.limits
local M={}
local X={[1]=0,[2]=-2.1,[3]=2.1}          -- podium step centres (game/ui/presentation/podium.lua SLOT); a driver faces +Z, whose left is +X
local FRAME_TIME=1/data.clips.fps
-- Gestures that go back to applause afterwards; the dejected ones stay still.
local FRIENDLY={nod=true,confident=true,gaze=true,surprise=true}
local function seed_of(podium)
    local parts={podium.kind or "race"}
    for i=1,3 do
        local s=podium.slots and podium.slots[i]
        if s then parts[#parts+1]=s.driver_id;parts[#parts+1]=math.floor((s.time or s.points or 0)*1000) end
    end
    return rng.hash((unpack or table.unpack)(parts))
end
-- The real quarrel of the race (podium.rival = {player=driver id, driver_id=rival id, peak=0..100}: a read of the rivalry record that the finish already shows as
-- "RIVAL: ..."; ui/championship/stage_data.lua). When both of the pair stand on the podium, each one's beat is aimed at the other (not at the winner) and the choice
-- is given the quarrel's level as `grudge`, which the choice already knows (sharper, no cheerful answers). Visual only: nothing is written back.
-- Returns the other driver's id, their place and the level, or nil.
local function quarrel(podium,id)
    local r=podium.rival
    if type(r)~="table" or not r.player or not r.driver_id then return nil end
    local other=id==r.player and r.driver_id or id==r.driver_id and r.player or nil
    if not other or other==id then return nil end
    for place=1,3 do
        local s=podium.slots[place]
        if s and s.driver_id==other then return other,place,rivalry.level(tonumber(r.peak) or 0) end
    end
end
-- podium: {kind="race"|"final", slots={[place]={driver_id=..}}, rival=optional}; opts: reveal (scene second at which the winner appears), level (0..3, default 3), seed.
-- Returns beats sorted by time: {place, driver, at, clip, reaction, rate, event, source, partner, relation, seconds, after}
function M.plan(podium,opts)
    opts=opts or {}
    local level=opts.level or 3
    local beats={}
    if level<=0 or not podium or not podium.slots or not podium.slots[1] then return beats end
    local seed=opts.seed or seed_of(podium)
    local reveal=opts.reveal or 2.2
    local source=podium.kind=="final" and "championship_result" or "podium_entered"
    local winner=podium.slots[1].driver_id
    for place=2,3 do
        local slot=podium.slots[place]
        if slot and slot.driver_id and slot.driver_id~=winner then
            local id=slot.driver_id
            -- the partner: the winner, unless this driver is related to the other podium driver and not to the winner
            local partner,partner_place=winner,1
            local other=podium.slots[5-place]
            if other and other.driver_id and not relationships.get(id,winner) and relationships.get(id,other.driver_id) then partner,partner_place=other.driver_id,5-place end
            local feud,feud_place,grudge=quarrel(podium,id)
            if feud then partner,partner_place=feud,feud_place end
            local stream=choice.stream(seed,id)
            local side=X[partner_place]>X[place] and 1 or -1
            local ctx={partner=partner,side=side,level=math.max(1,level),standing=true,grudge=grudge}
            local event=partner_place<place and "podium_below" or "podium_above"
            local first=choice.choose(stream,id,event,ctx)
            local memory={}
            local at=reveal+L.podium_beat
            if first and first.clip then
                at=at+first.delay
                local seconds=(data.clips.frames[first.clip]-1)*FRAME_TIME/first.rate
                beats[#beats+1]={place=place,driver=id,at=at,clip=first.clip,reaction=first.reaction,rate=first.rate,event=event,source=source,partner=partner,
                    relation=first.relation,seconds=seconds,after=FRIENDLY[first.reaction] and "victory_stand_hold" or "stand_idle"}
                memory={first.reaction}
                at=at+seconds+L.podium_follow*.4
            end
            ctx.memory=memory
            local follow=choice.choose(stream,id,"podium_follow",ctx)
            if follow and follow.clip and not (first and first.clip and first.reaction==follow.reaction) then
                local seconds=(data.clips.frames[follow.clip]-1)*FRAME_TIME/follow.rate
                beats[#beats+1]={place=place,driver=id,at=at+follow.delay,clip=follow.clip,reaction=follow.reaction,rate=follow.rate,event="podium_follow",source=source,
                    partner=partner,relation=follow.relation,seconds=seconds,after="victory_stand_hold"}
            end
        end
    end
    table.sort(beats,function(a,b) if a.at~=b.at then return a.at<b.at end;return a.place<b.place end)
    return beats
end
return M
