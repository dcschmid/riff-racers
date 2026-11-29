"""S4-14: who talks to the native sound API. The voice registry (game/core/audio/voices.lua, service.lua) counts every voice it starts, so the budget of sound instances is only as good as the
list of direct callers outside it. This test fixes that list: a new direct `sound.play` must be added here on purpose, with its place in the instance budget."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = re.compile(r'\bsound\.(play|stop|pause|set_gain|set_pan)\(\s*([^,)\n]*)')
SERVICE = {'game/core/audio/service.lua', 'game/core/audio/voices.lua'}
PROBE = {'game/main/voice_probe.lua', 'game/main/group_probe.lua'}          # development probes of the native API: they play the REAL components directly on purpose (S4-14, S4-33: the group is the one the component's file names)
# direct callers outside the registry, by component: the app's start pulse and pause-menu cues (one-shots), the race's music test component (one voice)
DIRECT = {
    'game/app/audio_startup.lua': {'"#pulse"'},
    'game/app/pause_flow.lua': {'"#pulse"', '"#cue"'},
    'game/app/flow.lua': {'"#pulse"'},
    'game/main/bootstrap.script': {'"#music"'},
    'game/main/shell.lua': {'"#music"'},
}
UNMANAGED_VOICES = 4          # most that can sound at once: a pulse and a cue (pause menu), the music test voice, the start pulse


def sources():
    for pattern in ('game/**/*.lua', 'game/**/*.script'):
        for path in sorted(ROOT.glob(pattern)):
            yield path.relative_to(ROOT).as_posix(), path.read_text()


class VoiceCallSites(unittest.TestCase):
    def test_direct_callers_are_the_known_few(self):
        found = {}
        for rel, text in sources():
            if rel in SERVICE or rel in PROBE:
                continue
            for _, argument in API.findall('\n'.join(line.split('--')[0] for line in text.splitlines())):
                found.setdefault(rel, set()).add(argument.strip())
        self.assertEqual(DIRECT, found, 'a direct sound.* call appeared (or went away): put it through the service or add it to DIRECT with its place in the instance budget')

    def test_the_registry_never_sends_a_bare_stop(self):
        for rel in SERVICE:
            text = '\n'.join(line.split('--')[0] for line in (ROOT / rel).read_text().splitlines())
            for line in text.splitlines():
                if 'sound.stop(' in line:
                    self.assertIn('play_id', line, f'{rel}: a stop without a play_id would end every voice of the component: {line.strip()}')

    def test_the_instance_budget(self):
        project = (ROOT / 'game.project').read_text()
        instances = int(re.search(r'max_sound_instances\s*=\s*(\d+)', project).group(1))
        voices = (ROOT / 'game/core/audio/voices.lua').read_text()
        limits = dict((k, int(v)) for k, v in re.findall(r'(\w+)=(\d+)', re.search(r'limits=\{([^}]*)\}', voices).group(1)))
        managed = sum(limits.values())
        hard_cap = int(re.search(r'M\.count\(\)>=(\d+)', voices).group(1))
        self.assertLessEqual(hard_cap, managed, 'the total cap is within the category limits')
        self.assertLess(hard_cap + UNMANAGED_VOICES, instances,
                        f'managed voices (cap {hard_cap}) plus the direct callers ({UNMANAGED_VOICES}) must stay below sound.max_sound_instances ({instances}): the engine returns a play_id even for a voice it refuses')


if __name__ == '__main__':
    unittest.main()
