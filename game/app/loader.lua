-- Exactly one collection proxy is loaded. A changed request is handled after unload.
local M={}
function M.new() return {loaded=nil,pending=nil,busy=false,wanted=nil} end
local function load(self)
    if not self.wanted then self.busy=false; return end
    self.pending=self.wanted;self.busy=true
    msg.post(self.pending.proxy,"async_load")
end
function M.request(self,scene)
    self.wanted=scene
    if self.busy then return end
    if self.loaded and scene and self.loaded.proxy==scene.proxy then
        msg.post("@render:","active_camera",{url=scene.camera});return "ready"
    end
    self.busy=true
    msg.post("@render:","active_camera",{clear=true})
    if self.loaded then
        msg.post(self.loaded.proxy,"disable");msg.post(self.loaded.proxy,"final");msg.post(self.loaded.proxy,"unload")
    else load(self) end
end
function M.message(self,id,sender)
    if id==hash("proxy_loaded") and self.pending and sender==msg.url(self.pending.proxy) then
        local loaded=self.pending;self.pending=nil;self.loaded=loaded
        if not self.wanted or self.wanted.proxy~=loaded.proxy then
            msg.post(loaded.proxy,"unload")
        else
            msg.post(loaded.proxy,"init");msg.post(loaded.proxy,"enable");self.busy=false
            -- A proxy retains its time scale across unload/reload after pause/results.
            msg.post(loaded.proxy,"set_time_step",{factor=1,mode=0})
            msg.post("@render:","active_camera",{url=loaded.camera})
            return loaded.kind
        end
    elseif id==hash("proxy_unloaded") then
        self.loaded=nil;load(self)
    end
end
return M
