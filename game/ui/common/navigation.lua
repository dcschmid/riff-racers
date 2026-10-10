-- Repeat state belongs to its source device; another device cannot release it.
local input=require "game.core.kart.input"
local M={}
local directions={throttle="up",brake="down",left="left",right="right",pad_up="up",pad_down="down",
    menu_up="up",menu_down="down",pad_left="left",pad_right="right",menu_left="left",menu_right="right"}
local names={start="confirm",drift="confirm",pad_confirm="confirm",pad_start="confirm",back="back",pad_back="back",click="confirm"}
local direction_ids={};for key,value in pairs(directions) do direction_ids[hash(key)]=value end
local name_ids={};for key,value in pairs(names) do name_ids[hash(key)]=value end
-- Screens opt into paging. Credits adds section bumpers and wheel scrolling;
-- elsewhere unused bindings stay "any", preserving intro/title prompts.
local paging={pad_remix="page_prev",pad_drift="page_next",page_up="page_prev",page_down="page_next"}
local paging_ids={};for key,value in pairs(paging) do paging_ids[hash(key)]=value end
local credits={pad_remix="section_prev",pad_drift="section_next",wheel_up="wheel_up",wheel_down="wheel_down"}
local credits_ids={};for key,value in pairs(credits) do credits_ids[hash(key)]=value end
local garage={garage_category="page_next",pad_remix="page_prev",pad_drift="page_next",page_up="kart_prev",page_down="kart_next",
    pad_recover="kart_next",remix="rotate_left",garage_rotate="rotate_right"}
local garage_ids={};for key,value in pairs(garage) do garage_ids[hash(key)]=value end
local function source(action) return action.gamepad~=nil and "gamepad:"..action.gamepad or "keyboard" end
local function key(id,action) return source(action)..":"..tostring(id) end
function M.new() return {held={},down={},blocked={},presses={},device="keyboard",source="keyboard"} end
function M.clear(self,reset)
    self.held={};self.blocked={}
    if reset then self.down={};self.presses={} else for id in pairs(self.down) do self.blocked[id]=true end end
end
-- Confirm aliases share a release gate per device. Track across screen changes so the
-- press that opens a lobby cannot also join, and keep other devices independent.
function M.press(self,id,action,group)
    if not group then return false end
    local k=source(action)..":"..group
    local held=self.presses[k]
    if action.released then
        if held then held[id]=nil;if not next(held) then self.presses[k]=nil end end
        return false
    end
    if not action.pressed then return false end
    local fresh=not held
    held=held or {};held[id]=true;self.presses[k]=held
    return fresh
end
function M.observe(self,id,action)
    if direction_ids[id] then
              local k=key(id,action)
              local active=not action.released and (action.value or 0)>=.55
              self.down[k]=active or nil
              if not active then self.blocked[k]=nil end
              return
    end
end
function M.event(self,id,action)
    if not input.accept(action) then return end
    if id==hash("pad_disconnected") then
        local prefix=source(action)..":"
        for k in pairs(self.held) do if k:sub(1,#prefix)==prefix then self.held[k]=nil;self.down[k]=nil;self.blocked[k]=nil end end
        for k in pairs(self.presses) do if k:sub(1,#prefix)==prefix then self.presses[k]=nil end end
        return
    end
    M.observe(self,id,action)
    local direction=direction_ids[id]
    if direction then
              local k=key(id,action)
              local value=action.released and 0 or (action.value or 0)
              local active=value>=.55
              local held=self.held[k]
              if self.blocked[k] then return end
              if active and not held then
                  self.source=source(action);self.device=action.gamepad~=nil and "gamepad" or "keyboard"
                  self.held[k]={direction=direction,time=0,next=.32,source=self.source};return direction
              end
              if not active then self.held[k]=nil end
              return
    end
    if action.pressed then
          self.source=source(action);self.device=action.gamepad~=nil and "gamepad" or "keyboard"
          if name_ids[id] then return name_ids[id] end
        if self.settings and id==hash("garage_category") then return "page_next" end
        if self.garage and garage_ids[id] then return garage_ids[id] end
        if self.credits and credits_ids[id] then return credits_ids[id] end
        if self.paging and paging_ids[id] then return paging_ids[id] end
        return "any"
    end
end
function M.update(self,dt)
    for _,held in pairs(self.held) do
        held.time=held.time+dt
          if held.source==self.source and held.time>=held.next then held.next=held.time+.1;return held.direction end
    end
end
return M
