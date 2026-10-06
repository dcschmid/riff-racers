-- Dynamic native collections in the persistent shell's world; no additional proxy/physics world.
local audio=require "game.core.audio.service"
local definitions=require "game.content.audio.banks"
local M={}
function M.new(prefix) return {prefix=prefix,loaded={},retiring={},serial=0} end
function M.cancel(state) state.serial=state.serial+1;state.pending=nil end
function M.ensure(state,bank,callback)
    if state.closed or not definitions[bank] then callback(false);return end
    state.serial=state.serial+1
    if state.loading and state.loading.bank==bank then
        state.loading.serial=state.serial;state.loading.callback=callback;state.pending=nil;return
    end
    state.pending={bank=bank,callback=callback,serial=state.serial}
    if state.loaded[bank] then state.pending=nil;callback(true) end
end
function M.release(state,bank)
    local ids=state.loaded[bank];if not ids then return end
    audio.detach(bank);go.delete(ids,true)
    state.loaded[bank]=nil;state.retiring[bank]=2
end
function M.retain(state,keep)
    for bank in pairs(state.loaded) do if not keep[bank] then M.release(state,bank) end end
end
function M.update(state)
    for bank,frames in pairs(state.retiring) do
        if frames<=0 then collectionfactory.unload(state.prefix..bank);state.retiring[bank]=nil
        else state.retiring[bank]=frames-1 end
    end
    if state.loading or state.closed or not state.pending then return end
    local request=state.pending
    if state.retiring[request.bank] then return end
    state.pending=nil
    if state.loaded[request.bank] then request.callback(true);return end
    state.loading=request
    collectionfactory.load(state.prefix..request.bank,function(_,url,ok)
        state.loading=nil
        local current=not state.closed and state.serial==request.serial
        if ok and current then
            local ids=collectionfactory.create(url)
            state.loaded[request.bank]=ids
            local object=ids[hash("/music")];local urls={}
            for component in pairs(definitions[request.bank]) do urls[component]=msg.url(nil,object,hash(component)) end
            audio.attach(request.bank,nil,urls)
        elseif ok then collectionfactory.unload(url) end
        request.callback(ok and current)
    end)
end
function M.close(state)
    state.closed=true;state.pending=nil
    for bank in pairs(state.loaded) do M.release(state,bank) end
    -- Finalization is followed by engine teardown; normal scene exits drain retirement in update.
end
return M
