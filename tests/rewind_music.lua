-- Extends tests/music.lua's existing native audio fixture in the same Lua chunk.
local function settle_rewind()
    for _=1,4 do
        step(.01)
        while #callbacks>0 do complete(table.remove(callbacks,1)) end
        step(1)
    end
end
scope='shell';music.init('app:/app#','metal')
music.play_menu_music('metal','rewind');settle_rewind()
local selected=registry.worlds.metal.rewind_music or registry.worlds.metal.results_music
assert(music.state.current.id==selected,'Rewind must use its cue or the licensed result-bed fallback')
schema.set(profile,'audio.menu_music',false);step(.1);step(.1)
assert(music.state.mix>0,'menu-music preference must not silence race highlights')
music.restart_music();settle_rewind()
assert(music.state.current.id==selected,'audio restart lost the Rewind music route')
local before=music.duck_time;audio.music_hook('duck',{reason='pit_service',active=false});step(.01)
assert(music.duck_time<=before,'ending a replay must not leave an accidental timed duck')
scope='shell';music.finalize()
print('REWIND MUSIC PASS licensed cue routing, menu preference independence, restart and clean duck release')
