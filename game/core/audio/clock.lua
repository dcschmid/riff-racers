local events = require "game.core.audio.events"
local M = {}
function M.new(config) return {config=config, time=0, beat=-1, section=nil} end
function M.step(clock, dt, bus)
    clock.time = clock.time+dt
    local beat = math.floor(clock.time*clock.config.bpm/60)
    if beat ~= clock.beat then
        clock.beat = beat
        events.emit(bus,"beat",{index=beat})
        local sections = clock.config.sections
        local section = sections[math.floor(beat/clock.config.beats_per_section)%#sections+1]
        if section ~= clock.section then
            clock.section=section
            events.emit(bus,"music_section",{section=section})
        end
    end
end
return M
