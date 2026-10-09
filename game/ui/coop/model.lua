-- Pure view-model of the co-op shell screens (Local Co-op Lobby and Co-op Mode Select): copy, states and numbers, no
-- gui calls, so it is unit-tested (tests/lobby_model.lua). Every rule quoted here is what the co-op code does
-- (docs/co-op-verification.md): Fans are one shared grant, the better finish drives trophies and unlocks, and so on.
local M={NOTICE_SECONDS=2.6}
-- One state word per card: empty, ready and lost are carried by the prompt strip instead, so nothing is said twice.
M.WORD={joined="NOT READY"}
M.PROMPT={empty="PRESS CONFIRM TO JOIN",joined="PRESS CONFIRM WHEN READY",ready="READY",lost="CONTROLLER DISCONNECTED"}
M.NOTICE={keyboard_taken="KEYBOARD CAN ONLY PLAY AS PLAYER 1, WHICH IS TAKEN",full="ALL PLAYER SLOTS ARE TAKEN"}
-- What a lost slot can do: any unassigned device may claim it with Confirm (devices.claim) or release it with Back.
M.LOST_HELP="Reconnect the controller to continue."
M.LOST_AVAILABLE="Confirm on an available device to take over, or Back to remove."
M.HELP={keyboard={{"ENTER","JOIN / READY"},{"ESC","UNREADY / LEAVE"}},gamepad={{"A","JOIN / READY"},{"B","UNREADY / LEAVE"}},
    both={{"ENTER / A","JOIN / READY"},{"ESC / B","UNREADY / LEAVE"}}}
M.SELECT_HELP={keyboard={{"ARROWS / WASD","MOVE"},{"ENTER","SELECT"},{"ESC","BACK TO LOBBY"}},
    gamepad={{"D-PAD / STICK","MOVE"},{"A","SELECT"},{"B","BACK TO LOBBY"}},
    both={{"ARROWS / WASD / D-PAD","MOVE"},{"ENTER / A","SELECT"},{"ESC / B","BACK TO LOBBY"}}}
-- The fonts hold ASCII (plus a few symbols): controller names from the OS are reduced to it, upper-cased and capped.
function M.clean(text,limit)
    text=tostring(text or ""):gsub("[^\32-\126]",""):gsub("%s+"," "):gsub("^ ",""):gsub(" $","")
    return text:upper():sub(1,limit or 28)
end
function M.label(d)
    if d.kind=="keyboard" then return "KEYBOARD" end
    local label=M.clean(d.label,24)
    return label~="" and label or "CONTROLLER"
end
-- The detected controller name when it adds something to "CONTROLLER 1".
function M.name(d)
    if d.kind=="keyboard" or not d.name or d.name=="" then return end
    local name=M.clean(d.name,28)
    if name~="" and name~=M.clean(d.label,28) then return name end
end
-- Who may join a slot: devices.join gives the keyboard slot 1 only, any controller the lowest free slot.
function M.accepts(number) return {keyboard=number==1,gamepad=true} end
-- i: {cards={devices.card(n)...}, devices={{kind,label,name,unknown,slot}...}, slots, notice={reason,at}, now}
function M.lobby(i)
    local n=i.slots or #i.cards
    local cards,ready,joined,lost={},0,0,nil
    local available=false
    for _,d in ipairs(i.devices or {}) do if not d.slot and not d.unknown and d.connected~=false then available=true end end
    for number=1,n do
        local c=i.cards[number]
        cards[number]={number=number,status=c.status,kind=c.kind,label=c.kind and M.label(c),name=M.name(c),
            word=M.WORD[c.status],prompt=M.PROMPT[c.status],accepts=M.accepts(number),
            help=c.status=="lost" and (available and M.LOST_AVAILABLE or M.LOST_HELP) or nil}
        local eligible=false
        for _,d in ipairs(i.devices or {}) do
            if d.connected~=false and not d.unknown and not d.slot and (d.kind=="gamepad" or number==1) then eligible=true end
        end
        cards[number].available=eligible
        cards[number].eligibility=eligible and "DEVICE AVAILABLE" or "CONNECT CONTROLLER"
        if c.status~="empty" then joined=joined+1 end
        if c.status=="ready" then ready=ready+1 end
        if c.status=="lost" and not lost then lost=number end
    end
    local count=ready.." / "..n.." RACERS READY"
    local status
    if lost then status={level="lost",headline="CONTROLLER DISCONNECTED",
        sub="PLAYER "..lost..(available and ": CONFIRM ON AN AVAILABLE DEVICE TO TAKE OVER" or ": RECONNECT THE CONTROLLER TO CONTINUE")}
    elseif ready==n then status={level="band",headline="BAND READY",sub=count,hint="CONFIRM TO CONTINUE"}
    elseif joined<n then status={level="waiting",headline="WAITING FOR PLAYERS",sub=count}
    else status={level="ready_up",headline="READY UP",sub=count} end
    status.can_continue=status.level=="band"
    local list={}
    for _,d in ipairs(i.devices or {}) do
        local status=d.connected==false and "DISCONNECTED" or d.unknown and "UNMAPPED" or d.slot and "IN USE - P"..d.slot or "AVAILABLE"
        list[#list+1]={kind=d.kind,label=M.label(d),name=M.name(d),unknown=d.unknown,slot=d.slot,status=status,
            owner=d.slot and ("PLAYER "..d.slot) or "AVAILABLE",connected=d.connected~=false}
    end
    if #list==1 and list[1].kind=="keyboard" then
        list[2]={kind="gamepad",label="CONTROLLER",status="NOT CONNECTED",connected=false}
    end
    local notice=i.notice and i.now and i.now-i.notice.at<M.NOTICE_SECONDS and M.NOTICE[i.notice.reason] or nil
    return {cards=cards,status=status,devices=list,notice=notice,ready=ready,joined=joined,lost=lost,slots=n}
end
-- The live inputs of M.lobby, read from the device layer.
function M.snapshot()
    local devices=require "game.core.input.devices"
    local cards,list,order={},{},{}
    for number=1,devices.SLOTS do cards[number]=devices.card(number) end
    for _,d in pairs(devices.devices) do if d.connected or devices.slot_for(d) then order[#order+1]=d end end
    table.sort(order,function(a,b)
        if a.index==b.index then return (a.generation or 0)<(b.generation or 0) end
        return (a.index or -1)<(b.index or -1)
    end)
    for _,d in ipairs(order) do
        list[#list+1]={kind=d.id=="keyboard" and "keyboard" or "gamepad",label=d.label,name=d.name,
            unknown=d.unknown,slot=devices.slot_for(d),connected=d.connected}
    end
    return {cards=cards,devices=list,slots=devices.SLOTS,now=devices.clock(),notice=require("game.app.state").lobby_notice}
end
-- A slot's fixed driver and kart (coop_flow.humans), as upper-case names plus the driver accent.
function M.racer(number,racers)
    local e=racers.entries[number]
    local driver,kart=e and racers.drivers[e.driver],e and racers.karts[e.kart]
    if driver and kart then return {driver=driver.display_name:upper(),kart=kart.display_name:upper()} end
end
-- Static rules, with the numbers read from content. Each line is true of the shipped co-op code.
function M.rules(unlock_position)
    return {"Each racer keeps their own finishing place.","Fans go to your shared profile, once per race.",
        "Trophies use the better finish; top "..unlock_position.." unlocks the next track.","Challenges and Garage rewards work as in Solo."}
end
-- i: {profile, cards, ready, missing, unlock_all} (+ optional catalog/tour/config/campaign/difficulty for tests)
function M.select(i)
    local catalog=i.catalog or require "game.content.catalog"
    local tour=i.tour or require "game.core.coop.tour"
    local config=i.config or require "game.content.foundation.coop"
    local campaign=i.campaign or require "game.core.progression.campaign"
    local legs=tour.tracks("metal_world_1")
    local info=config.tours.metal_world_1
    local world=catalog.world(catalog.track(legs[1]).world_id)
    local ids=catalog.track_ids(world.id)
    local summary=campaign.summary(i.profile,ids,world.id)
    if i.unlock_all then summary.unlocked=summary.total end
    local suggested=catalog.track(ids[campaign.suggested(i.profile,ids)] or ids[1])
    local run=i.profile.coop_tours and i.profile.coop_tours.active
    local done=run and #run.legs or 0
    local upcoming=run and tour.next(run)
    local cards={
        {id="single",command="coop_single",title="SINGLE RACE",desc="Pick any unlocked track and race side by side.",meta="ONE RACE  -  SHARED FANS"},
        {id="tour",command="coop_tour",title=info.name:upper(),desc="Race all "..#legs.." tracks of the "..world.config.name.." world as a team.",
            meta=run and "STARTS A NEW TOUR  -  REPLACES YOUR SAVED ONE" or #legs.." RACES  -  TEAM RATING  -  SAVED AFTER EACH RACE",warn=run~=nil},
    }
    if upcoming then
        local diff=(i.difficulty or require "game.core.race.difficulty").get(run.difficulty)
        cards[3]={id="resume",command="coop_resume",title="RESUME TOUR  -  RACE "..(done+1).." OF "..#legs,
            desc="Next up: "..catalog.track(upcoming).name..".",meta="TEAM POINTS "..(run.team_points or 0).."  -  "..diff.name:upper()}
    end
    local stops={}
    for k=1,#legs do stops[k]={number=k,state=k<=done and "done" or k==done+1 and "next" or "open"} end
    local ratings={}
    for _,t in ipairs(info.thresholds) do ratings[#ratings+1]=t.name:upper().." "..t.points end
    local banner
    if i.missing then banner="PLAYER "..i.missing.." CONTROLLER DISCONNECTED  -  GO BACK TO THE LOBBY TO RECONNECT"
    elseif not i.ready then banner="NOT EVERY RACER IS READY  -  GO BACK TO THE LOBBY" end
    local band={}
    for number,c in ipairs(i.cards or {}) do band[number]={number=number,label=c.kind and M.label(c) or "NO DEVICE",status=c.status} end
    return {cards=cards,blocked=banner~=nil,banner=banner,band=band,rules=M.rules(campaign.config.unlock_position),
        single={track=suggested,unlocked=summary.unlocked,total=summary.total,
            caption="ANY UNLOCKED TRACK",detail=summary.unlocked.." / "..summary.total.." TRACKS UNLOCKED  -  NEXT UP  "..suggested.name:upper()},
        tour={world=world,stops=stops,caption=info.name:upper(),detail=#legs.." RACES  -  "..table.concat(ratings,"  -  ").." TEAM POINTS"}}
end
return M
