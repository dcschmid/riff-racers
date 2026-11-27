#!/usr/bin/env python3
"""S4-35: the three audio options in the REAL Settings screen of the real engine, with real key presses, and back after a restart of the engine.
Run under Xvfb (the engine of the last `./tools/defold build`):
    xvfb-run -a -s "-screen 0 1280x720x24" python3 tools/audio_pipeline/access_ui_probe.py <engine> 1280x720
It uses the helpers of Sprint 2's settings probes (read only: nothing of them is changed) and an isolated save that is removed afterwards:
  1. open Settings > AUDIO, walk to REDUCED DYNAMICS (the ninth row), step it with the right arrow, then STEREO WIDTH, then ENGINE LEVEL; every step must print a new
     SHELL_PREFERENCES line carrying the new word (the screen applies a change at once);
  2. a screenshot of the scrolled page (build/evidence/settings/<size>/access-ui-*.png);
  3. back to the main menu (the profile is saved), close the engine, start it again on the same profile: the three words come back from the file.
Prints ACCESS UI PASS on success."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'validation'))
from menu_probe import Run  # noqa: E402
from hud_shots_probe import press  # noqa: E402
from settings_probe import enter, change, shot, check  # noqa: E402
from settings_save_probe import preferences_line, clean_save  # noqa: E402
import os  # noqa: E402

STEPS = (('reduced_dynamics', 'MODERATE'), ('stereo_width', 'NARROW'), ('engine_level', '80%'))
DEFAULTS = {'reduced_dynamics': 'OFF', 'stereo_width': 'FULL', 'engine_level': '100%'}


def main(size):
    profile = 'access-ui-%s-%d' % (size, os.getpid())
    extra = ('--config=racing.boot_mode=track_select', '--config=racing.menu_window=' + size, '--config=racing.settings_probe=1')
    runs = []
    try:
        run = Run('access-ui-' + size, profile, extra)
        runs.append(run)
        enter(run)
        first = preferences_line(run, -1)
        assert first['preferences']['audio'] == {**first['preferences']['audio'], **DEFAULTS}, ('the defaults', first['preferences']['audio'])
        for _ in range(8):
            press(run, 'Down')                      # master, music, sfx, ambience, ui, menu music, dynamic music, mute when unfocused -> the ninth row
        shot('access-ui-ninth-row')
        for index, (key, word) in enumerate(STEPS):
            if index:
                press(run, 'Down')
            change(run, 'Right')
            audio = preferences_line(run, -1)['preferences']['audio']
            assert audio[key] == word, (key, audio[key], 'expected', word)
        shot('access-ui-three-changed')
        for key, word in STEPS:
            assert preferences_line(run, -1)['preferences']['audio'][key] == word
        press(run, 'Escape')
        run.wait('SHELL_STATE MAIN_MENU')
        saved = preferences_line(run, -1)
        check(run)
        run.close()
        run = Run('access-ui-%s-restart' % size, profile, extra)
        runs.append(run)
        again = preferences_line(run, 0)
        for key, word in STEPS:
            assert again['preferences']['audio'][key] == word, ('after the restart', key, again['preferences']['audio'][key], 'expected', word)
        assert again['preferences'] == saved['preferences'], 'the restart changed the saved preferences'
        run.close()
        print('ACCESS UI PASS', size, ', '.join('%s=%s' % s for s in STEPS), flush=True)
    finally:
        for r in runs:
            if r.process.poll() is None:
                r.close()
        if runs:
            clean_save(runs[0])


if __name__ == '__main__':
    main(sys.argv[2])
