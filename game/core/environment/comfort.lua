-- The effects' view of the accessibility settings (Sprint 3, AP-20; docs/engineering/vfx-sprint-3/07-accessibility.md). The SETTINGS belong to Sprint 2 (game/core/preferences/schema.lua: `accessibility.reduced_flashing`,
-- `reduced_motion`, `reduced_brightness`; the menus that set them are the UI's); this module is the ONE place where the visual effects read them, and the one place that says what each setting does to them:
-- It follows the reduction contract of Sprint 2 (game/ui/common/calm.lua, docs/engineering/ui-ux-sprint-2/05-accessibility.md 7.1): what only changes in brightness follows REDUCED STAGE FLASHES, what only moves follows
-- REDUCED MOTION, what does both follows EITHER (`calm()`):
--   flashing    REDUCED STAGE FLASHES  only brightness: the peak of the lightning bolts, the beat pulse of decorative flames, light flicker, the calm of the spark cues (gate.lua)
--   motion      REDUCED MOTION         only motion: the banners' extra sway (cheer.lua `flutter`), the crowd's group reactions (crowd.lua), the steam and ash puffs and the extra sources (fx.lua)
--   either      calm()                 both: the arena's swell (cheer.lua), the density of the decorative embers, smoke and sparks (fx.lua), the confetti (effects.lua) - the same place Sprint 2 puts its confetti
--   brightness  REDUCED BRIGHT EFFECTS read by the render path (game/render/preferences.lua: the shader's `comfort`, the bloom); nothing of it here
-- What no setting ever touches: the warnings of enemies and hazards, the feedback of obstacles (collisions, scrapes: calmer but never below the weakest standard cue, gate.lua), the signals of driving (jump takeoff, boost pad, hazard hit,
-- pit release, press strike: the gate's `signal` profiles), the road, the karts, the tyre smoke and the drift read-out (not effects of this module). Default and fallback: without the preferences module, without a profile, with any key unknown to the schema: NOTHING is reduced (the full effects).
-- A single master switch is prepared and costs nothing until Sprint 2 adds it: `accessibility.reduced_visual_effects`, when the schema has it and it is on, counts as all three at once.
local M={}
M.FLASH=.4            -- the share of a decorative flash that is left under `flashing` (the swell's `calm` and the gate profiles use the same .4 or .5)
M.PARTICLES=.5        -- the share of the decorative particles that is left under either setting
M.KEYS={flashing="accessibility.reduced_flashing",motion="accessibility.reduced_motion",brightness="accessibility.reduced_brightness"}
M.MASTER="accessibility.reduced_visual_effects"
local override
-- For tests and for a front end that is not the preferences menu: `{flashing=bool,motion=bool,brightness=bool}` replaces what the preferences say for the keys it names; nil takes it away.
function M.override(settings) override=settings end
local function runtime() return package.loaded["game.core.preferences.runtime"] or select(2,pcall(require,"game.core.preferences.runtime")) end
local function ask(prefs,key)
    local ok,value=pcall(prefs.get,key)
    return ok and value==true
end
local function read(field)
    if override and override[field]~=nil then return override[field]==true end
    local prefs=runtime()
    if type(prefs)~="table" or type(prefs.get)~="function" then return false end
    if ask(prefs,M.KEYS[field]) then return true end
    -- the master switch: asked only when the schema has it (an unknown key would raise)
    local schema=package.loaded["game.core.preferences.schema"]
    if schema and schema.by_id and schema.by_id[M.MASTER] then return ask(prefs,M.MASTER) end
    return false
end
function M.flashing() return read("flashing") end
function M.motion() return read("motion") end
function M.brightness() return read("brightness") end
-- Either of the two that calm the arena's swell.
function M.calm() return read("flashing") or read("motion") end
-- The factor on a decorative flash (1 = as designed) and on the decorative particles.
function M.flash_scale() return read("flashing") and M.FLASH or 1 end
function M.particle_share() return (read("flashing") or read("motion")) and M.PARTICLES or 1 end
return M
