"""Sprint 6 G05: one owner per kind of light, effect and sound (docs/av-contract.md).

A new module that talks to the engine's sound or particle API, follows the musical tempo, reads the light rig or reads what the audio is
doing would be a second copy of an existing system, or tie something to the music that must not be. Extend the owner instead; a deliberate
new owner is added here and in the document.
"""
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ('.lua', '.script', '.gui_script', '.render_script')

OWNERS = {
    'sound playback': (r'\bsound\.(play|stop|pause|set_gain|set_pan|set_group_gain)\b', {
        'core/audio/service.lua', 'core/audio/voices.lua',                          # every race and world sound
        'main/bootstrap.script', 'main/shell.lua',                                  # the race music component
        'app/audio_startup.lua', 'app/flow.lua', 'app/pause_flow.lua',              # menu pulse and UI cue
        'main/group_probe.lua', 'main/voice_probe.lua', 'core/audio/life.lua'}),    # development probes and recorder
    'audio read-back': (r'\bsound\.get_\w+', {'app/music_menu_probe.lua', 'main/group_probe.lua'}),
    'particles': (r'\bparticlefx\.(play|stop|set_constant)\b', {
        'core/environment/fx.lua', 'core/environment/life.lua', 'core/racers/start_fx.lua', 'main/devcap.lua'}),
    'musical tempo': (r'\.bpm\b|\bpresentation\.values\b', {
        'core/audio/clock.lua', 'core/audio/presentation.lua',                      # the clock and the one source of energy and pulse
        'core/environment/life.lua', 'core/environment/native_animation.lua', 'render/lighting.lua', 'ui/hud/present.lua',
        'core/track/gimmicks.lua'}),                                                # pulse boost lanes
    'light rig': (r'environment\.lighting|\blight_pools\b', {
        'render/lighting.lua', 'render/shadow.lua', 'main/photo.lua', 'ui/showcase/stage.script'}),
}


def callers(root, pattern):
    """Game code (not the data under content/ and worlds/) that uses `pattern` outside a line comment."""
    found = set()
    for path in root.rglob('*'):
        name = path.relative_to(root)
        if path.suffix in SOURCES and name.parts[0] not in ('content', 'worlds'):
            if re.search(pattern, re.sub(r'--.*', '', path.read_text(encoding='utf-8'))):
                found.add(name.as_posix())
    return found


class AvContract(unittest.TestCase):
    def test_every_use_has_its_owner(self):
        for concern, (pattern, owners) in OWNERS.items():
            with self.subTest(concern):
                found = callers(ROOT / 'game', pattern)
                self.assertEqual(found - owners, set(), 'a second %s module: extend an owner (docs/av-contract.md)' % concern)
                self.assertEqual(owners - found, set(), 'no longer uses %s: remove it from the list' % concern)

    def test_no_engine_light_components(self):
        self.assertEqual([p.name for p in (ROOT / 'game').rglob('*.light')], [], 'lights are shader pools (render/lighting.lua)')

    def test_a_second_user_is_found_and_a_comment_is_not(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'core').mkdir()
            (root / 'core/rogue.lua').write_text('local function go_off() sound.play("#boom") end\n')
            (root / 'core/note.lua').write_text('-- sound.play("#boom") is what the service does\nreturn {}\n')
            self.assertEqual(callers(root, OWNERS['sound playback'][0]), {'core/rogue.lua'})


if __name__ == '__main__':
    unittest.main()
