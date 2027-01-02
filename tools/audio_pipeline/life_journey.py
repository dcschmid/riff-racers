#!/usr/bin/env python3
"""S4-37: the audio lifecycle of the whole game, in the REAL shell of the real engine, with real key presses.

Run under Xvfb (the engine of the last `./tools/defold build`), once per journey:
    xvfb-run -a -s "-screen 0 1280x720x24" python3 tools/audio_pipeline/life_journey.py <engine> <journey> [--cycles N]
    python3 tools/audio_pipeline/life_journey.py <engine> <journey> --display nested     # the real presentation path, no xvfb-run (a private Xwayland)
Both modes: a private network namespace (the engine service listens on every interface), the Radeon driver only, the engine's resource registry written to <label>.res.jsonl at every quiet point.
    journeys:  boot     the cold start: intro, title, main menu, settings, credits, quit
               tour     the scene-change loop over the five tracks of the world, twice (--cycles 10): track select, race, pause, resume, retry, leave, the next track
               endurance the same loop on ONE track, N times (--cycles 8): what grows when nothing new is loaded
               finish   a real finished race (autoplay): the finish, the Riff Rewind offer and replay, the results, the retry, the way out
It uses the key sequences of Sprint 2's own probes (tools/validation/menu_probe.py and menu_finish_probe.py: read only, nothing of them is changed) and the development recorder of the audio
(game/core/audio/life.lua, `racing.audio_life=flood`): AUDIO_LIFE lines at every screen, at its quiet point, and the engine-side instance count. Every engine log lands in build/s437/<journey>.log;
tools/audio_pipeline/life_report.py turns them into docs/engineering/audio-sprint-4/audio-lifecycle-log.csv and the checks of 13-qa-results.md. An isolated save profile is removed afterwards.
"""
import argparse
import json
import os
import re
import signal
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import NestedX, SERVICE_RE, ensure_private_netns  # noqa: E402
from audio_pipeline import baseline  # noqa: E402
from audio_pipeline.life_report import parse_resources, resource_summary  # noqa: E402

# the engine's service (the web profiler: /resources_data) listens on EVERY interface: the whole journey runs inside a private network namespace (the project's rule for debug engines)
ensure_private_netns([sys.executable, *sys.argv])
os.environ['DM_SERVICE_PORT'] = 'dynamic'
# only the Radeon (the reference GPU of the game): the NVIDIA card is the owner's, shared with other programs, and is never opened by a journey (it used to be: S4-37 ran its first journeys on it)
os.environ['VK_DRIVER_FILES'] = os.environ['VK_ICD_FILENAMES'] = baseline.RADEON_ICD
os.environ['RIFF_NO_DIALOG'] = '1'


def _terminate(*_):
    raise SystemExit(143)                           # so the `finally` blocks run: engine, nested display and save profile are cleaned up


signal.signal(signal.SIGTERM, _terminate)
NESTED = None
if '--display' in sys.argv and sys.argv[sys.argv.index('--display') + 1] == 'nested':
    # the real presentation path: a private Xwayland (never the owner's desktop). Needs a Wayland session and an unlocked screen (a locked screen runs a nested window at 1 fps); the keys go by XTest to it.
    state = baseline.machine_state()
    if not state['ok']:
        raise SystemExit('BLOCKED: the screen is locked or off (%s): a nested game window runs at 1 fps' % state)
    NESTED = NestedX(1280, 720)
    os.environ['DISPLAY'] = NESTED.display
    os.environ.pop('WAYLAND_DISPLAY', None)
OUT = ROOT / 'build/s437'
OUT.mkdir(parents=True, exist_ok=True)
os.environ.setdefault('RIFF_SHELL_EVIDENCE', str(OUT / 'shots'))
engine_argument = sys.argv[1] if len(sys.argv) > 1 else None
import menu_probe as fixture  # noqa: E402  (needs xvfb-run: it opens the display)
from menu_probe import Run, tap, reach_live_race, main_focus, key  # noqa: E402
from pause_probe import focus as pause_focus  # noqa: E402
from hud_shots_probe import clean  # noqa: E402

fixture.OUT = OUT
os.environ['ALSOFT_DRIVERS'] = 'null'
QUIET = 4.6        # the recorder's quiet point (2.5 s) plus the flood (0.85 s) plus a margin


LABEL = {'name': None}


def start(label, profile, extra=()):
    # the real mixer (OpenAL Soft with its `null` driver: nothing reaches the speakers, but time and the end of every sound are real) instead of Defold's own null device, whose natural ends are not reported
    (OUT / ((LABEL['name'] or label) + '.res.jsonl')).unlink(missing_ok=True)
    run = Run(LABEL['name'] or label, profile, ('--config=racing.audio_life=flood', '--config=sound.device=default', *extra))
    fixture.run = run
    return run


SEEN = {'seq': 0}


def record_resources(run, shell):
    """What the ENGINE has loaded right now (its own resource registry), one line per quiet point in <label>.res.jsonl: a sound resource that survives a scene change shows here, however small."""
    found = SERVICE_RE.search(run.log.read_text())
    if not found:
        raise RuntimeError('the engine service did not start (no resource listing)')
    data = urllib.request.urlopen('http://127.0.0.1:%s/resources_data' % found.group(1), timeout=15).read()
    line = {'seq': SEEN['seq'], 'shell': shell, **resource_summary(parse_resources(data))}
    with open(run.log.with_suffix('.res.jsonl'), 'a') as stream:
        stream.write(json.dumps(line) + '\n')


def snapshot_after(run, tag, shell, timeout=30):
    """Wait for the recorder's next `tag` snapshot (its quiet point, its flood) of this screen, newer than the last one seen."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for seq, found, screen in re.findall(r'AUDIO_LIFE seq=(\d+) tag=(\w+) t=\S+ shell=(\w+)', run.log.read_text()):
            if int(seq) > SEEN['seq'] and found == tag and screen == shell:
                SEEN['seq'] = int(seq)
                return
        if run.process.poll() is not None:
            raise RuntimeError('the engine ended while waiting for the %s snapshot' % tag)
        time.sleep(.1)
    raise RuntimeError('no %s snapshot of %s within %d s' % (tag, shell, timeout))


def dwell(run, shell, flood=True, extra=.3):
    """Stay on this screen until the recorder has had its quiet point and, on a screen where it floods, its engine-side count: a key press during the flood would be answered by a sound the flood
    leaves no instance for (the first run of the boot journey showed exactly that: a refused screen swish that never answers its stop is the probe's own doing)."""
    snapshot_after(run, 'quiet', shell)
    record_resources(run, shell)
    if flood:
        snapshot_after(run, 'flood', shell)
    time.sleep(extra)


def pause_menu(run):
    tap('Escape')
    run.wait('SHELL_STATE PAUSE')
    dwell(run, 'PAUSE')


def confirm_yes(run, command):
    pause_focus(run, command, tap)
    tap('Return')
    run.wait('SHELL_CONFIRM ' + command)
    tap('Right')
    tap('Return')


def track_view(run, timeout=30):
    """Until the track select shows the TRACKS: the latest `SHELL_VIEW TRACK_SELECT <stage>` line says so (the wait of the probe's own helper only looks forward from its cursor, and the line may already be behind it)."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        stages = re.findall(r'SHELL_VIEW TRACK_SELECT (\w+)', run.log.read_text())
        if stages and stages[-1] == 'track':
            return
        time.sleep(.1)
    raise RuntimeError('the track select never showed the tracks')


def to_race(run, track_steps=0, world=False):
    """The track select -> DIFFICULTY -> the live race. `world`: the screen still shows the worlds (a cold start into the track select), otherwise it is on the tracks already (after a race, or from the main
    menu). `track_steps` presses Right to race on another track."""
    if world:
        tap('Return')                               # the world
    track_view(run)
    time.sleep(.6)
    for _ in range(track_steps):
        tap('Right')
    tap('Return')
    run.wait('SHELL_STATE DIFFICULTY')
    time.sleep(.6)                                  # a Confirm within 0.6 s of a screen change is a double tap and is dropped (UI sprint 2, package 02)
    tap('Return')
    reach_live_race(run)


def from_main_menu_to_track_select(run):
    main_focus(run, 'play', tap)
    tap('Return')
    run.wait('SHELL_STATE TRACK_SELECT')
    track_view(run)
    time.sleep(.6)


def boot(profile, saves):
    """The cold start: the intro, the title, the main menu, settings and credits, the way out."""
    run = start('boot', profile)
    saves.append(run)
    run.wait('SHELL_STATE INTRO')
    dwell(run, 'INTRO')                                      # the intro plays for a while: its recorded state is the intro's
    tap('Escape')
    run.wait('SHELL_STATE TITLE')
    dwell(run, 'TITLE')
    tap('Return')
    run.wait('SHELL_STATE MAIN_MENU')
    dwell(run, 'MAIN_MENU')
    main_focus(run, 'settings', tap)
    tap('Return')
    run.wait('SHELL_STATE SETTINGS')
    dwell(run, 'SETTINGS')
    tap('Escape')
    run.wait('SHELL_STATE MAIN_MENU')
    dwell(run, 'MAIN_MENU')
    main_focus(run, 'credits', tap)
    tap('Return')
    run.wait('SHELL_STATE CREDITS')
    dwell(run, 'CREDITS')
    tap('Escape')
    run.wait('SHELL_STATE MAIN_MENU')
    dwell(run, 'MAIN_MENU')
    main_focus(run, 'quit', tap)
    tap('Return')
    run.wait('SHELL_MAIN_DIALOG quit')
    time.sleep(.5)
    tap('Right')
    tap('Return')
    run.process.wait(timeout=20)
    return run


def cycles(profile, saves, count, same_track=False, label='tour'):
    """The scene-change loop. One cycle: the main menu, track select, a race on another track each time, pause (twice), resume, retry, leave to the track select, leave to the main menu."""
    run = start(label, profile, ('--config=racing.boot_mode=track_select', '--config=engine.max_time_step=0.05', '--config=racing.unlock_all=1'))          # every track selectable (QA switch): each cycle races another one
    saves.append(run)
    run.wait('SHELL_STATE TRACK_SELECT')
    run.wait('SHELL_SCENE showcase')
    dwell(run, 'TRACK_SELECT')
    for k in range(count):
        print('cycle %d of %d' % (k + 1, count), flush=True)
        to_race(run, track_steps=0 if same_track else 1, world=(k == 0))          # the tour: every cycle the next track of the world (they wrap), five tracks, then again
        dwell(run, 'RACE', flood=False)             # the race runs: engines, rivals, the ambience, the soundtrack
        pause_menu(run)                             # PAUSE 1
        tap('Escape')
        run.wait('SHELL_STATE RACE')                # resume
        dwell(run, 'RACE', flood=False)
        pause_menu(run)                             # PAUSE 2
        confirm_yes(run, 'retry')                   # a restart from the pause menu
        reach_live_race(run)
        dwell(run, 'RACE', flood=False)
        pause_menu(run)
        confirm_yes(run, 'track_select')            # leave to the track select
        run.wait('SHELL_STATE TRACK_SELECT')
        run.wait('SHELL_SCENE showcase')
        dwell(run, 'TRACK_SELECT')
        if k % 2 == 1:                              # every second cycle goes all the way out to the main menu and back
            tap('Escape')
            run.wait('SHELL_STATE MAIN_MENU')
            dwell(run, 'MAIN_MENU')
            from_main_menu_to_track_select(run)
            dwell(run, 'TRACK_SELECT')
    tap('Escape')
    run.wait('SHELL_STATE MAIN_MENU')
    dwell(run, 'MAIN_MENU')
    return run


def finish(profile, saves):
    """A real finished race: autoplay, the finish, the Riff Rewind offer (accepted: the replay plays), the results, a retry, the way out."""
    run = start('finish', profile, ('--config=racing.boot_mode=track_select', '--config=racing.autoplay=1', '--config=engine.max_time_step=0.05'))
    saves.append(run)
    run.wait('SHELL_STATE TRACK_SELECT')
    run.wait('SHELL_SCENE showcase')
    tap('Return')
    tap('Return')
    run.wait('SHELL_STATE DIFFICULTY')
    tap('Left')
    tap('Left')
    run.wait('SHELL_DIFFICULTY warm_up')
    tap('Return')
    run.wait('SHELL_STATE RACE\n', 120)
    run.wait('SHELL_RACE_PHASE racing', 60)
    dwell(run, 'RACE', flood=False)
    run.wait('SHELL_STATE RACE_FINISH', 1200)
    time.sleep(2.0)
    text_after = lambda marker: marker in run.log.read_text()[run.cursor:]            # noqa: E731
    deadline = time.monotonic() + 30
    offered = False
    while time.monotonic() < deadline:
        if text_after('SHELL_STATE REWIND_OFFER'):
            offered = True
            break
        if text_after('SHELL_RESULT_PAGE podium'):
            break
        time.sleep(.2)
    print('rewind offer: %s' % offered, flush=True)
    if offered:
        dwell(run, 'REWIND_OFFER')                  # the offer screen: quiet point
        tap('Return')                               # accept: the replay of the highlights
        run.wait('SHELL_STATE REWIND_PLAY', 30)
        dwell(run, 'REWIND_PLAY')
        tap('Escape')                               # leave the replay
        run.wait('SHELL_STATE REWIND_SAVE', 30)     # the question whether to keep the highlights
        dwell(run, 'REWIND_SAVE')
        tap('Escape')                               # no: back to the results
    run.wait('SHELL_RESULT_PAGE podium', 60)
    dwell(run, 'RESULTS')
    run.wait('SHELL_REVEAL ready', 30)              # a Confirm during the reveal only fast-forwards it
    time.sleep(.5)
    from results_shots_probe import choose
    choose(run, 'retry')
    tap('Return')
    reach_live_race(run)
    dwell(run, 'RACE', flood=False)
    pause_menu(run)
    confirm_yes(run, 'main_menu')
    run.wait('SHELL_STATE MAIN_MENU')
    dwell(run, 'MAIN_MENU')
    return run


def endurance(profile, saves, count):
    """The same track every cycle: what grows when nothing new is loaded."""
    return cycles(profile, saves, count, same_track=True, label='endurance')


def abort(profile, saves, count):
    """Leaving where nothing has settled yet (Sprint 6.5): Back during the loading of a race, a little later every time (0 to 1.75 s after the load began), so that it meets the load, the intro and the first
    moment of the race; then one race restarted `count` times as fast as the menus allow."""
    run = start('abort', profile, ('--config=racing.boot_mode=track_select', '--config=engine.max_time_step=0.05', '--config=racing.unlock_all=1'))
    saves.append(run)
    run.wait('SHELL_STATE TRACK_SELECT')
    run.wait('SHELL_SCENE showcase')
    dwell(run, 'TRACK_SELECT')
    met = {}
    for k in range(count):
        if k == 0:
            tap('Return')                           # the world
        track_view(run)
        time.sleep(.6)
        tap('Right')
        tap('Return')
        run.wait('SHELL_STATE DIFFICULTY')
        time.sleep(.6)
        tap('Return')
        run.wait('SHELL_STATE RACE_LOADING')
        time.sleep((k % 8) * .25)
        tap('Escape')
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            later = re.findall(r'SHELL_STATE (TRACK_SELECT|RACE)\n', run.log.read_text()[run.cursor:])
            if later:
                break
            time.sleep(.05)
        if not later:
            raise RuntimeError('Back during the loading led nowhere within 60 s')
        where = later[0]
        met[where] = met.get(where, 0) + 1
        print('abort %d of %d: Back %.2f s after the load began ended in %s' % (k + 1, count, (k % 8) * .25, where), flush=True)
        if where == 'RACE':                         # the load was faster than the key: the intro was skipped, and the race is left at once
            reach_live_race(run)
            tap('Escape')
            run.wait('SHELL_STATE PAUSE')
            confirm_yes(run, 'track_select')
        run.wait('SHELL_STATE TRACK_SELECT')
        run.wait('SHELL_SCENE showcase')
        dwell(run, 'TRACK_SELECT')
    to_race(run)
    for k in range(count):
        print('restart %d of %d' % (k + 1, count), flush=True)
        tap('Escape')
        run.wait('SHELL_STATE PAUSE')
        confirm_yes(run, 'retry')
        reach_live_race(run)
    pause_menu(run)
    confirm_yes(run, 'track_select')
    run.wait('SHELL_STATE TRACK_SELECT')
    run.wait('SHELL_SCENE showcase')
    dwell(run, 'TRACK_SELECT')
    print('Back met %s' % met)
    return run


JOURNEYS = {'boot': boot, 'finish': finish}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('engine')
    parser.add_argument('journey', choices=('boot', 'tour', 'finish', 'endurance', 'abort'))
    parser.add_argument('--cycles', type=int, default=10)
    parser.add_argument('--display', choices=('xvfb', 'nested'), default='xvfb', help='xvfb (default, run under xvfb-run: software rasteriser) or nested (a private Xwayland and the Radeon driver)')
    parser.add_argument('--label', help='name of the log (default: the journey): a run on another build is kept under its own name')
    args = parser.parse_args()
    LABEL['name'] = args.label
    profile = 'life-%s-%d' % (args.journey, os.getpid())
    saves = []
    try:
        if args.journey == 'tour':
            run = cycles(profile, saves, args.cycles, label='tour')
        elif args.journey == 'endurance':
            run = endurance(profile, saves, args.cycles)
        elif args.journey == 'abort':
            run = abort(profile, saves, args.cycles)
        else:
            run = JOURNEYS[args.journey](profile, saves)
        errors = [line for line in run.log.read_text().splitlines() if 'ERROR:SCRIPT' in line or 'ERROR:RESOURCE' in line]
        print('journey %s done, %d script errors in the log %s' % (args.journey, len(errors), run.log))
        return 1 if errors else 0
    finally:
        for r in saves:
            if r.process.poll() is None:
                r.close()
            clean(r)
        if NESTED:
            NESTED.close()


if __name__ == '__main__':
    sys.exit(main())
