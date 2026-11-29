-- One record per native voice. Defold 1.14.1 facts this registry is built on (measured in the real engine, docs/engineering/audio-sprint-4/voice-lifecycle-test-results.md):
--   * sound.play returns a numeric play_id EVEN WHEN the engine cannot play the sound (all `sound.max_sound_instances` used: it logs ERROR:GAMESYS and returns a number), so an id is a claim,
--     not proof: the managed voices stay below the instance limit (the total cap in `allocate` is 33 of 48, whatever the category limits add up to) and the count is checked in tests;
--   * a play_id addresses exactly one voice: sound.stop/set_gain/set_pan with {play_id} touch that voice only, stale or unknown ids are silent no-ops, and a stop is answered by one
--     `sound_stopped` callback with the same id some 80 to 100 ms later; a bare sound.stop(url) (no id) would stop EVERY voice of the component, so it is never sent;
--   * go.set on a component property reaches every voice playing on it (also a quiet second one), and a component keeps its last values for the next voice;
--   * a stop sent while the component is PAUSED waits until it resumes (the voice keeps its instance, no answer), hence M.stop resumes a paused voice's component first.
-- Each voice has a component of its own while it lives (allocate), which is what makes the component-level speed property safe.
-- `ambience` is 11 since the follow-up of S4-25 (8 before): the profile of a metal world has up to 7 loops, a one-shot needs one, and the weather brings up to 3 (the rain's light and heavy loop while they crossfade,
-- the high wind): with 8, 380 starts were refused in a lap of Thunderforge in rain 0.6 (4.6 s wait for a layer), 391 in the Cathedral. The category limits add up to 36, the hard total of 33 voices does not change:
-- an effect or a UI sound that finds the total full takes the voice of the lowest ambience loop (priority 10 to 15 against 60 and up).
-- `ui` is 3 since S4-32 (2 before): a button that is answered by a screen change makes TWO UI voices at once (the confirmation and the screen swish, 0.4 s each) and the screen that opens plays its own chime
-- 10 ms later (the result of a race: `race_results`): with 2 the chime was refused by the category in every finish that was reached by a press (measured in the engine: the Riff Rewind offer answered, the saved highlights).
local M={active={},owners={},running={},banks={},cooldowns={},serial=0,time=0,seed=731,
    limits={sfx=20,ambience=11,ui=3,music=3},peak=0,peak_by_category={sfx=0,ambience=0,ui=0,music=0},evictions=0,recent={},loop_started=0,loop_ended=0,
    stopping={},stop_unconfirmed=0,unconfirmed_by={},stale_callbacks=0,play_failures=0,stop_failures=0,
    denied={no_bank=0,paused=0,same_sound=0,category_full=0,no_component=0},denied_by={}}      -- why a start was refused (the caller gets nil): counted, shown in the debug line
function M.random()
    M.seed=(M.seed*48271)%2147483647
    return M.seed/2147483647
end
function M.count(category)
    local n=0
    for _,h in pairs(M.active) do if not category or h.category==category then n=n+1 end end
    return n
end
function M.forget(h)
    if not h or M.active[h.serial]~=h then return end
    M.active[h.serial]=nil
    if h.loop then M.loop_ended=M.loop_ended+1 end                      -- lifecycle counters: every loop that starts must end exactly once
    if h.owner_key and M.owners[h.owner_key]==h then M.owners[h.owner_key]=nil end
    local by_owner=M.running[h.id]
    if by_owner and h.owner~=nil and by_owner[h.owner]==h then by_owner[h.owner]=nil end
end
-- The registry is cleaned first, whatever the engine does. Only a voice with a numeric play_id is stopped, and only by that id.
function M.stop(h)
    if not h or M.active[h.serial]~=h then return end
    local id=h.play_id
    local paused=h.paused
    M.forget(h)
    -- A stop sent to a PAUSED component is not carried out until the component resumes: the voice keeps its sound instance and answers nothing (measured, 6 of 6 voices). Releasing a paused
    -- bank (a race restarted or left from the pause menu) would strand them, so the component is resumed first; stop and resume are messages to the same component and keep their order.
    if paused and type(id)=="number" then pcall(sound.pause,h.url,false) end
    if type(id)=="number" and pcall(sound.stop,h.url,{play_id=id}) then M.stopping[id]={time=M.time,sound=h.id,bank=h.bank,paused=paused}
    else M.stop_failures=M.stop_failures+1 end
end
-- The answer to a stop we sent (`sound_stopped`): true once, then the id is forgotten.
function M.confirm(id)
    if M.stopping[id] then M.stopping[id]=nil;return true end
    return false
end
-- What the registry holds, for tests and the debug line: every number should be 0 except `active` and `loops`.
function M.audit()
    local report={active=0,loops=0,without_play_id=0,duplicate_components=0,duplicate_owners=0,stopping=0,unconfirmed_stops=M.stop_unconfirmed,
        stale_callbacks=M.stale_callbacks,play_failures=M.play_failures,stop_failures=M.stop_failures}
    local components,keys={},{}
    for _,h in pairs(M.active) do
        report.active=report.active+1
        if h.loop then report.loops=report.loops+1 end
        if type(h.play_id)~="number" then report.without_play_id=report.without_play_id+1 end
        if components[h.url] then report.duplicate_components=report.duplicate_components+1 end
        components[h.url]=true
        if h.owner_key then
            if keys[h.owner_key] then report.duplicate_owners=report.duplicate_owners+1 end
            keys[h.owner_key]=true
        end
    end
    for _ in pairs(M.stopping) do report.stopping=report.stopping+1 end
    return report
end
function M.release_bank(bank)
    local list={};for _,h in pairs(M.active) do if h.bank==bank then list[#list+1]=h end end
    for _,h in ipairs(list) do M.stop(h) end
    M.banks[bank]=nil
    for key in pairs(M.cooldowns) do if key:sub(1,#bank+1)==bank..':' then M.cooldowns[key]=nil end end
end
-- `priority` (optional) overrides the sound's own for this one voice; `def` is the registry entry itself, nothing is copied (a refused start must not allocate)
function M.allocate(def,owner,priority,id)
    id=id or def.id
    local bank=M.banks[def.bank];if not bank then M.denied.no_bank=M.denied.no_bank+1;return end
    local key=owner and def.bank..':'..id..':'..tostring(owner)
    if key and M.owners[key] then return M.owners[key],true end
    local used={};local same=0
    for _,h in pairs(M.active) do used[h.url]=true;if h.id==id then same=same+1 end end
    if same>=def.max_voices then M.denied.same_sound=M.denied.same_sound+1;M.denied_by["same_sound:"..id]=(M.denied_by["same_sound:"..id] or 0)+1;return end
    local category_full=M.count(def.category)>=M.limits[def.category]
      if category_full or M.count()>=33 then
        local victim
        for _,h in pairs(M.active) do
            if (not category_full or h.category==def.category) and h.priority<(priority or def.priority)
                and (not victim or h.priority<victim.priority) then victim=h end
        end
        if not victim then M.denied.category_full=M.denied.category_full+1;M.denied_by["category_full:"..id]=(M.denied_by["category_full:"..id] or 0)+1;return end
        M.stop(victim);used[victim.url]=nil;M.evictions=M.evictions+1
    end
    local start=math.floor(M.random()*#def.components)+1;local url
    for i=0,#def.components-1 do
          local component=def.components[(start+i-1)%#def.components+1]
          local candidate=bank.urls and bank.urls[component] or bank.prefix..component
        if not used[candidate] then url=candidate;break end
    end
    if not url then M.denied.no_component=M.denied.no_component+1;return end
    M.serial=M.serial+1
    local h={serial=M.serial,id=id,bank=def.bank,url=url,owner_key=key,category=def.category,
        priority=priority or def.priority,loop=def.loop,gain=1,pitch=1,paused=bank.paused,owner=owner}
    M.active[h.serial]=h;if key then M.owners[key]=h;M.running[id]=M.running[id] or {};M.running[id][owner]=h end
    if h.loop then M.loop_started=M.loop_started+1 end
    M.peak=math.max(M.peak,M.count())
    M.peak_by_category[def.category]=math.max(M.peak_by_category[def.category] or 0,M.count(def.category))
    return h,false
end
function M.update(dt)
    M.time=M.time+dt
    local expired={}
    for _,h in pairs(M.active) do
        if h.paused and h.expires then h.expires=h.expires+dt end
        if h.expires and h.expires<M.time then expired[#expired+1]=h end
    end
    for _,h in ipairs(expired) do M.stop(h) end
    for id,stop in pairs(M.stopping) do                  -- a stop whose answer never came (3 s): counted by sound, the voice is long out of the registry
        if M.time-stop.time>3 then
            M.stopping[id]=nil;M.stop_unconfirmed=M.stop_unconfirmed+1
            local key=stop.sound..(stop.paused and "(paused)" or "");M.unconfirmed_by[key]=(M.unconfirmed_by[key] or 0)+1
        end
    end
end
return M
