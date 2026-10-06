-- Persistent shell overlay; F1 uses the existing menu/race debug flag.
local view=require "game.ui.common.view"
local diagnostics=require "game.render.diagnostics"
local quality=require "game.render.quality"
local state=require "game.app.state"
local bridge=require "game.core.session"
local M={}
local function text_lines(self)
    local d=diagnostics;local info=d.info or {}
    local lines={"Graphics Backend: "..(info.family or "unknown"),
        "API: "..(info.version_major or "?").."."..(info.version_minor or "?"),
        string.format("Window: %dx%d | Render: %dx%d",d.window_width,d.window_height,d.render_width,d.render_height),
        "Fullscreen (configured): "..(d.fullscreen and "yes" or "no"),
        string.format("FPS: %.1f | Frame: %.2f ms",self.fps or 0,self.ms or 0),
        "Registered: "..table.concat(d.adapters or {},", "),"Quality: "..quality.get(),
        "Physical GPU: "..d.hardware,"Max texture 2D: "..((info.limits or {}).max_texture_size_2d or "?")}
    for _,name in ipairs(d.feature_names) do
        local value=d.supports(name)
        lines[#lines+1]=name..": "..(value==nil and "unknown" or value and "yes" or "no")
    end
    for i=1,2 do
        local v=d.views[i]
        lines[#lines+1]=v and string.format("P%d viewport: %d,%d %dx%d",i,v.x,v.y,v.width,v.height) or "P"..i.." viewport: inactive"
    end
    lines[#lines+1]="World passes: "..(d.count or 0).." | Draw calls / triangles: unavailable"
    if require("game.core.audio.music_debug").enabled() then
        local m=require("game.core.audio.music").debug()
        lines[#lines+1]=string.format("Music: %s %.1fs | Banks: %d",m.cue,m.time,m.resident_banks)
    end
    return lines
end
function M.new()
    return {started=socket.gettime(),last=socket.gettime(),frames=0,next=0}
end
function M.update(self)
    local now=socket.gettime();self.frames=self.frames+1
    if now<self.next then return end
    local elapsed=now-self.last
    self.fps=self.frames/math.max(elapsed,.001);self.ms=elapsed*1000/math.max(self.frames,1)
    self.frames=0;self.last=now;self.next=now+.5
    diagnostics.poll_status()
    local enabled=diagnostics.debug==true and (state.debug==true or (bridge.current and bridge.current.debug==true)) or false
    if enabled~=self.enabled and require("game.core.build_info").dev_config("racing.graphics_probe","0")=="1" then
        print(string.format("RIFF_GRAPHICS_PANEL_STATE debug=%s menu=%s race=%s",tostring(diagnostics.debug),tostring(state.debug),tostring(bridge.current and bridge.current.debug)))
        if enabled then print("RIFF_GRAPHICS_PANEL_VISIBLE") end
        self.enabled=enabled
    end
    if enabled and not self.panel then
        self.panel=view.new();view.box(self.panel,964,420,604,584,{.02,.025,.05,.94})
        self.labels={}
        for i=1,20 do self.labels[i]=view.text(self.panel,678,688-(i-1)*28,"",16) end
        for _,node in ipairs(self.panel.nodes) do gui.set_layer(node,"graphics") end
    end
    if self.panel then
        gui.set_enabled(self.panel.root,enabled==true)
        if enabled then for i,line in ipairs(text_lines(self)) do gui.set_text(self.labels[i],line) end end
    end
    if diagnostics.hardware=="software" and not self.warning then
        self.warning=view.new();self.warning_until=now+15
        view.box(self.warning,640,80,1240,72,{.12,.04,.025,.98})
        view.text(self.warning,640,92,"Riff Racers could not access a hardware-accelerated graphics driver.",21,nil,true)
        view.text(self.warning,640,64,"Please update or install your GPU drivers.",21,nil,true)
        for _,node in ipairs(self.warning.nodes) do gui.set_layer(node,"graphics") end
    end
    if self.warning and now>self.warning_until then gui.set_enabled(self.warning.root,false) end
end
function M.delete(self)
    if self.panel then view.delete(self.panel) end
    if self.warning then view.delete(self.warning) end
end
return M
