#!/usr/bin/env python3
"""Sprint 3 / AP-23: the long run. ONE engine process, the real shell route, many races: Quick Race on every track, repeated; pause and resume; restart (RETRY); full 3-lap races to the flag with the
results and the way back; leaving to the track select and to the main menu and coming back; twelve karts every time (the Quick Race field), the AI's own pit stops. After every step the driver takes a
SNAPSHOT: the engine's counters (profile census every few seconds: particle effects, game object instances, models, factories, draw calls, memory), the Lua heap and the number of listeners on every
event of the race bus (FX_BUS), the components that exist in the scene graph, the engine process' RSS/PSS (and the GPU memory the amdgpu driver reports for it), the new ERROR/WARNING lines. The report
(tools/vfx_soak_report.py) turns that into the verdict: constant counts at the same moment of every cycle, no growth of the memory, no stacked listeners, no effect that lives on after the race.

  tools/vfx_soak_run.py run --out DIR [--plan standard|rain|snow|drivers] [--driver ID] [--census 5] [--start-cycle N]

Keys go to the PRIVATE nested display only (tools/dev_lib/xkeys.py refuses :0/:1); a locked screen blocks the run (it would throttle the engine to 1 fps).
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, host_facts, write_json  # noqa: E402
from dev_lib.capture_studio import screenshot  # noqa: E402
from vfx_lifecycle_run import Driver  # noqa: E402
from vfx_baseline import RADEON_ICD, machine_state  # noqa: E402

# the five tracks in the order of the game; a cycle = one visit of the race with a list of things done in it
TRACKS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']
STALE_RMSE = 0.28             # a picture of a track that is farther than this (RMSE, 0..1) from the FIRST picture of the same track is not that track's (measured: right pictures 0.10 to 0.20, wrong ones 0.34 to 0.35)
FINISH_LIMIT = 900            # wall seconds to wait for the flag of a 3-lap race (the field needs 230 to 330 s)

PLANS = {
    # every track once with the full set of interruptions, one track twice in a row, two complete races, a trip to the main menu in between
    'standard': [
        dict(track='iron_chorus', hold=25, pauses=2, retries=2, leave='track_select'),
        dict(track='razorline_riot', hold=25, pauses=2, retries=2, leave='track_select'),
        dict(track='cathedral_of_ash', hold=25, pauses=2, retries=2, leave='track_select'),
        dict(track='machine_reign', hold=25, pauses=2, retries=2, leave='track_select'),
        dict(track='frostfire_run', hold=25, pauses=2, retries=2, leave='track_select'),
        dict(track='frostfire_run', hold=20, pauses=1, retries=1, leave='main_menu'),                              # the same track again, then out to the main menu and back in
        dict(track='iron_chorus', difficulty='warm_up', finish=True, after='retry', hold=20, pauses=1, leave='track_select'),   # to the flag, results, RETRY from the results, pause, leave
        dict(track='cathedral_of_ash', difficulty='warm_up', finish=True, after='track_select', leave=None),            # to the flag, results, back to the track select
        dict(track='razorline_riot', hold=25, pauses=1, retries=1, leave='track_select'),                            # a track again after two complete races
        dict(track='machine_reign', hold=25, pauses=1, retries=1, leave='main_menu'),
    ],
    'rain': [
        dict(track='iron_chorus', hold=30, pauses=1, retries=2, leave='track_select'),
        dict(track='razorline_riot', hold=30, pauses=1, retries=1, leave='track_select'),
        dict(track='machine_reign', hold=30, pauses=1, retries=1, leave='track_select'),
        dict(track='iron_chorus', hold=30, pauses=1, retries=1, leave='main_menu'),
    ],
    'snow': [
        dict(track='frostfire_run', hold=30, pauses=1, retries=2, leave='track_select'),
        dict(track='frostfire_run', hold=30, pauses=1, retries=1, leave='track_select'),
        dict(track='cathedral_of_ash', hold=30, pauses=1, retries=1, leave='track_select'),
        dict(track='frostfire_run', hold=30, pauses=1, retries=1, leave='main_menu'),
    ],
    # THE LEAK TEST: the five tracks three times in a row, each visit with a pause, a resume and a RETRY, and back out. The first visit of a track pays for loading it (the engine keeps what it loaded), the SECOND and the THIRD
    # must be equal: growth from the second to the third visit of the same track is a leak (rule R6 of tools/vfx_soak_report.py)
    'repeat': [dict(track=t, hold=10, pauses=1, retries=1, leave='track_select') for _ in range(3) for t in TRACKS],
    # the cleanest leak test: ONE track ten times (the first visit pays for loading it, nine more must not add anything)
    'same': [dict(track='cathedral_of_ash', hold=8, pauses=0, retries=0, leave='track_select') for _ in range(10)],
    # the OpenGL rescue path of the release (`--backend opengl`): the same steps on the two tracks with the most particle work
    'gl': [
        dict(track='iron_chorus', hold=20, pauses=1, retries=1, leave='track_select'),
        dict(track='frostfire_run', hold=20, pauses=1, retries=1, leave='main_menu'),
    ],
    # one long race with the weather on: the AI's own pit stops (tyre wear, the wrong compound), the pit crew, to the flag, results, back out
    'pits': [
        dict(track='iron_chorus', difficulty='encore', finish=True, after='track_select', limit=1500, checks=6, check_every=100, leave=None),
    ],
    # Sprint 5 / S5-36: THE LONG RACE: legendary set (11 laps, twelve karts, the AI's own stops) with the weather on, to the flag, results, RETRY from the results, a different track straight after
    's536_long': [
        dict(track='iron_chorus', difficulty='legendary_set', finish=True, after='retry', limit=2700, checks=8, check_every=100, hold=20, pauses=1, leave='track_select'),
        dict(track='frostfire_run', difficulty='warm_up', finish=True, after='track_select', limit=900, leave=None),
    ],
    # Sprint 5 / S5-36: RETRY WHILE A KART IS IN THE PIT LANE (the lane holds a bay and a request), then a different track, then the same again: restart, track change and leaving with a lane in use
    's536_pit_restart': [
        dict(track='iron_chorus', difficulty='legendary_set', retry_in_pit=2, hold=10, leave='track_select'),
        dict(track='razorline_riot', difficulty='legendary_set', retry_in_pit=1, hold=10, leave='track_select'),
        dict(track='iron_chorus', difficulty='legendary_set', retry_in_pit=1, hold=10, leave='main_menu'),
    ],
    # `--all-drivers`: one cycle per engine, the track is the driver's (the plan keeps the cycle of the track `--tracks` names)
    'drivers': [dict(track=t, hold=15, pauses=1, retries=1, leave='track_select') for t in TRACKS],
}

PROBLEM_KINDS = (('shader', re.compile(r'shader|glsl|spir-?v|pipeline|material', re.I)), ('factory', re.compile(r'factory|max_count|collection proxy|resource', re.I)),
                 ('particle', re.compile(r'particle', re.I)), ('script', re.compile(r'ERROR:SCRIPT|lua|stack traceback', re.I)), ('graphics', re.compile(r'vulkan|graphics|swapchain|validation', re.I)))
IGNORED = ('SOCKET: Unknown result code 19',)


def classify_problem(line):
    for name, pattern in PROBLEM_KINDS:
        if pattern.search(line):
            return name
    return 'other'


def log_problems(text):
    """ERROR/WARNING lines (the harmless private-namespace socket line and the pad notices are not problems), each with its kind."""
    out = []
    for line in text.splitlines():
        if re.match(r'(ERROR|WARNING|FATAL)', line) and not any(i in line for i in IGNORED) and 'gamepad' not in line.lower():
            out.append(dict(kind=classify_problem(line), line=line[:300]))
    return out


def process_memory(pid):
    """RSS and PSS of the engine process in KiB (smaps_rollup), and the GPU memory the amdgpu driver reports for it (fdinfo, once per DRM client); NOT MEASURED values are None."""
    out: dict = dict(rss=None, pss=None, pss_anon=None, pss_file=None, vram=None, gtt=None)
    try:
        for line in Path('/proc/%d/smaps_rollup' % pid).read_text().splitlines():
            key, _, rest = line.partition(':')
            if key == 'Rss':
                out['rss'] = int(rest.split()[0])
            elif key == 'Pss':
                out['pss'] = int(rest.split()[0])
            elif key == 'Pss_Anon':
                out['pss_anon'] = int(rest.split()[0])
            elif key == 'Pss_File':
                out['pss_file'] = int(rest.split()[0])
    except OSError:
        return out
    clients = {}
    try:
        for fd in Path('/proc/%d/fdinfo' % pid).iterdir():
            text = fd.read_text(errors='replace')
            if 'drm-driver:\tamdgpu' not in text and 'drm-driver: amdgpu' not in text:
                continue
            fields = dict(re.findall(r'^(drm-[\w-]+):\s*(.+)$', text, re.M))
            client = fields.get('drm-client-id')
            row = {}
            for name in ('drm-memory-vram', 'drm-memory-gtt'):
                m = re.match(r'(\d+)\s*KiB', fields.get(name, ''))
                if m:
                    row[name] = int(m.group(1))
            if client is not None and row:
                clients[client] = row
    except OSError:
        pass
    if clients:
        out['vram'] = sum(r.get('drm-memory-vram', 0) for r in clients.values())
        out['gtt'] = sum(r.get('drm-memory-gtt', 0) for r in clients.values())
    return out


class Soak(Driver):
    def __init__(self, engine, out):
        super().__init__(engine, out)
        self.snapshots = []
        self.problems_seen = 0
        self.cycle = None
        self.census = '5'
        self.t0 = time.time()
        self.lock_logged = False
        self.lock_waits = 0
        self.first_picture = {}

    def lock_ok(self, limit=7200):
        """A locked screen throttles the nested display to 1 fps and invalidates the timing of the run: wait for the unlock (the race is paused by nothing, but nothing is measured in that time)."""
        started = time.time()
        while not machine_state()['screen_ok']:
            if time.time() - started > limit:
                raise Blocked('screen locked for %d s' % limit)
            if not self.lock_logged:
                self.step('screen locked, waiting for the unlock')
                self.lock_logged = True
                self.lock_waits += 1
            time.sleep(15)
        self.lock_logged = False

    def scene_safe(self):
        try:
            return self.scene_counts()
        except Exception as error:  # noqa: BLE001 - the scene graph is not offered in every state: that is a missing number, not a failure
            return dict(error=repr(error)[:120])

    # -- measurement
    def latest_census(self):
        text = self.engine.log()
        heads = list(re.finditer(r'FX_CENSUS (\d+) wall=([\d.]+) phase=(\w+) elapsed=([\d.]+) paused=(\w+)', text))
        if not heads:
            return None
        head = heads[-1]
        tail = text[head.end():]
        row: dict = dict(n=int(head[1]), phase=head[3], elapsed=float(head[4]), paused=head[5])
        bus = re.search(r'FX_BUS %s lua_kb=(\d+) total=(\d+) pits=(\d+) (\{.*\})' % head[1], tail)
        if bus:
            row.update(lua_kb=int(bus[1]), listeners=int(bus[2]), pits=int(bus[3]), by_event=json.loads(bus[4]) if bus[4] != '[]' else {})
        for key, value in re.findall(r"'(rmtp_\w+)': ([\d.]+)\s*$", tail, re.M):
            row.setdefault(key, float(value))
        return row

    def fresh_census(self, wait=None, strict=False):
        """The census row that is printed AFTER now (a row printed before an action says nothing about it). `strict`: None when no new row comes (the census runs inside the race collection only, so a menu has none)."""
        before = self.latest_census()
        number = before['n'] if before else 0
        deadline = time.monotonic() + (wait if wait is not None else float(self.census) * 2 + 6)
        while time.monotonic() < deadline:
            row = self.latest_census()
            if row and row['n'] > number and 'rmtp_ParticleFx' in row:
                return row
            time.sleep(.5)
        return None if strict else self.latest_census()

    def snapshot(self, label, settle=0.0, menu=False, **facts):
        self.lock_ok()
        if settle:
            time.sleep(settle)
        row = self.fresh_census(wait=1.5, strict=True) if menu else self.fresh_census()
        log = self.engine.log()
        problems = log_problems(log)
        shot: dict = dict(label=label, cycle=self.cycle, wall=round(time.time() - self.t0, 1), census=row, mem=process_memory(self.engine.proc.pid), scene=self.scene_safe(),
                    new_problems=problems[self.problems_seen:], problems_total=len(problems), alive=self.engine.alive(), **facts)
        self.problems_seen = len(problems)
        self.snapshots.append(shot)
        c: dict = row or {}
        print('%s %-28s cycle=%s phase=%-9s fx=%s go=%s models=%s listeners=%s lua=%sk rss=%s MiB pss=%s MiB new_problems=%d %s' % (
            time.strftime('%H:%M:%S'), label, self.cycle, c.get('phase'), c.get('rmtp_ParticleFx'), c.get('rmtp_GOInstances'), c.get('rmtp_Model'), c.get('listeners'), c.get('lua_kb'),
            shot['mem']['rss'] // 1024 if shot['mem']['rss'] else None, shot['mem']['pss'] // 1024 if shot['mem']['pss'] else None, len(shot['new_problems']), facts or ''), flush=True)
        return shot

    # -- the shell
    def to_track_view(self, s):
        """The track view of the track stage. The shell takes no key before its first view is up: a Return pressed at once was taken as `back` and the shell went to the main menu (found on 2026-11-22 by a
        repeat run on the baseline, 43 s in; the Riff Rewind capture had met the same race). So: wait for the first view, let it settle, press, and press again when the view does not come."""
        views = re.findall(r'SHELL_VIEW TRACK_SELECT (\w+)', self.text())
        if views and views[-1] == 'track':
            return
        if not views:
            self.wait(r'SHELL_VIEW TRACK_SELECT', 0, 90, 'the first view of the track stage')
        time.sleep(2.0)
        for _ in range(3):
            self.tap('Return')
            try:
                self.wait(r'SHELL_VIEW TRACK_SELECT track', s, 8)
                return
            except TimeoutError:
                if 'SHELL_STATE MAIN_MENU' in self.text(s):
                    raise RuntimeError('the shell left the track stage for the main menu')
        raise TimeoutError('the track view did not come up after three presses')

    def route(self, track, difficulty=None):
        s = self.mark()
        self.to_track_view(s)
        self.select_track(track)
        self.tap('Return')
        self.wait(r'SHELL_STATE DIFFICULTY', s, 20)
        time.sleep(.7)
        if difficulty:
            ladder = ['warm_up', 'opening_act', 'headliner', 'encore', 'legendary_set']
            entered = re.findall(r'SHELL_DIFFICULTY_SCREEN committed=\d+ id=(\w+)', self.text(s))
            current = entered[-1] if entered else None
            for _ in range(8):
                if current == difficulty:
                    break
                if current not in ladder:
                    raise RuntimeError('the difficulty screen did not name the committed difficulty')
                m = self.mark()
                self.tap('Left' if ladder.index(current) > ladder.index(difficulty) else 'Right', .5)
                changed = re.findall(r'SHELL_DIFFICULTY (\w+)', self.text(m))      # a card is committed by moving onto it
                current = changed[-1] if changed else current
            else:
                raise RuntimeError('could not select the difficulty ' + difficulty)
        self.tap('Down')
        self.tap('Return')
        self.wait(r'RACE_INTRO phase=fly', s, 120, 'the opening after loading')
        return s

    def results_choose(self, command):
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            text = self.text()
            actions = re.findall(r'SHELL_RESULT_ACTIONS (.+)', text)
            focus = re.findall(r'SHELL_FOCUS RESULTS (\d+)', text)
            if actions and focus:
                names = actions[-1].split('|')
                if command not in names:
                    raise RuntimeError('result action %s not offered (%s)' % (command, names))
                now = int(focus[-1]) - 1
                if now == names.index(command):
                    return
                self.tap('Right', .3)
            else:
                time.sleep(.1)
        raise TimeoutError('results action not reached: ' + command)

    def finish_race(self, since, limit=FINISH_LIMIT):
        """Wait for the flag (the field drives itself), take the Riff Rewind offer's one-press SKIP when it comes, and be on the results podium."""
        self.wait(r'SHELL_STATE RACE_FINISH', since, limit, 'the flag')
        self.wait(r'SHELL_RESULTS_FINAL', since, 90, 'the results commit')
        deadline = time.monotonic() + 8
        offered = False
        while time.monotonic() < deadline:
            body = self.text(since)
            if 'SHELL_STATE REWIND_OFFER' in body[body.rfind('SHELL_STATE RACE_FINISH'):]:
                offered = True
                time.sleep(.6)
                self.tap('Escape')
                break
            if 'SHELL_RESULT_PAGE podium' in body:
                break
            time.sleep(.1)
        self.wait(r'SHELL_RESULT_PAGE podium', since, 60, 'the podium')
        self.wait(r'SHELL_REVEAL ready', since, 40, 'the podium reveal')
        return offered

    def skip_to_race(self, since):
        """Leave the opening with Esc WHILE IT RUNS. An Esc that arrives after the opening has ended opens the pause menu of the race (found by this package's first soak run: a census wait before the skip
        let the opening run out, the key paused the race at second 6, and the driver then waited for a race that stood still). The driver now takes no measurement between the opening and the skip, presses the key
        only while the log says the opening is running, and checks afterwards that no pause was opened."""
        time.sleep(.8)
        body = self.text(since)
        if 'RACE_INTRO phase=racing' not in body and 'RACE_INTRO phase=countdown' not in body:
            m = self.mark()
            self.tap('Escape')
            self.wait(r'RACE_INTRO phase=racing', m, 60, 'racing after the skip')
        else:
            self.wait(r'RACE_INTRO phase=racing', since, 60, 'racing after the opening')
        time.sleep(1.0)
        if 'SHELL_STATE PAUSE' in self.text(since):
            raise RuntimeError('the key that skips the opening opened the pause menu of the race')

    def pause_open(self):
        """Esc opens the pause menu only in a running race; in a paused game it is `back` and resumes (that is how the first soak run lost track of its race). Refuse to press it when the game is not in RACE."""
        states = re.findall(r'SHELL_STATE (\w+)', self.text())
        if not states or states[-1] != 'RACE':
            raise RuntimeError('pause requested while the shell is in %s, not in RACE' % (states[-1] if states else None))
        super().pause_open()

    def hold_racing(self, seconds):
        """Let the race run `seconds` of RACE time, read from census rows printed after the call (a row printed before it belongs to an earlier moment: the first version of this driver waited for a stale clock).
        A race that is paused although the driver did not pause it is a finding, not something to wait out."""
        first = self.fresh_census(strict=True)
        if first is None or first['phase'] != 'racing':
            raise RuntimeError('no census row of a running race: %s' % (first,))
        start = first['elapsed']
        deadline = time.monotonic() + seconds * 3 + 40
        while time.monotonic() < deadline:
            self.lock_ok()
            row = self.fresh_census(strict=True)
            if row is None:
                continue
            if row['paused'] == 'true':
                raise RuntimeError('the race is paused (elapsed %.2f) although the driver did not pause it' % row['elapsed'])
            if row['phase'] == 'racing' and row['elapsed'] - start >= seconds:
                return
        raise TimeoutError('the race did not advance %s s in %d s of wall time (from %.2f)' % (seconds, seconds * 3 + 40, start))

    def lane_in_use(self, since=0):
        """Karts that are in the pit lane right now: the lane's own debug trail (RIFF_PIT state=PIT_ENTRY ... state=RACING released) counted from `since`; a restart rebuilds the session, so the count restarts with the mark."""
        text = self.text(since)
        return len(re.findall(r'RIFF_PIT state=PIT_ENTRY', text)) - len(re.findall(r'RIFF_PIT state=RACING released', text))

    def wait_lane_busy(self, since, limit=900, states=('PIT_SERVICING', 'PIT_STOPPED', 'PIT_RELEASE', 'PIT_EXIT', 'PIT_APPROACH')):
        """Race on (checking the race clock, never pausing) until a kart sits in the lane in one of `states`, then return that state. A race that does not open its lane inside `limit` wall seconds is a finding."""
        deadline = time.monotonic() + limit
        while time.monotonic() < deadline:
            self.lock_ok()
            if self.lane_in_use(since) > 0:
                seen = re.findall(r'RIFF_PIT state=(PIT_\w+)', self.text(since))
                if seen and seen[-1] in states:
                    return seen[-1]
            time.sleep(.4)
        raise TimeoutError('no kart in the pit lane within %d s of wall time' % limit)

    def leave(self, how):
        """From a running race: Pause -> TRACK SELECT (YES); `main_menu` goes on with Esc to the main menu."""
        self.pause_open()
        s = self.pause_command('track_select', None)
        self.wait(r'SHELL_STATE TRACK_SELECT', s, 60, 'track select after leaving')
        time.sleep(1.5)
        if how == 'main_menu':
            self.to_main_menu()

    def to_main_menu(self):
        s = self.mark()
        self.tap('Escape')
        try:
            self.wait(r'SHELL_STATE MAIN_MENU', s, 6, 'the main menu')
        except TimeoutError:
            self.tap('Escape')
            self.wait(r'SHELL_STATE MAIN_MENU', s, 20, 'the main menu (second Esc)')
        time.sleep(1.5)

    def from_main_menu(self):
        s = self.mark()
        self.tap('Return')                                   # the first entry of the main menu: Quick Race
        self.wait(r'SHELL_STATE TRACK_SELECT', s, 40, 'track select from the main menu')
        time.sleep(1.0)

    def run_cycle(self, index, spec):
        track = spec['track']
        self.cycle = index
        self.step('cycle %d start' % index, **{k: v for k, v in spec.items()})
        s = self.route(track, spec.get('difficulty'))
        self.skip_to_race(s)
        self.snapshot('racing +0', track=track, settle=3.0)
        if spec.get('finish'):
            self.hold_racing(40)
            self.snapshot('racing +40 s', track=track)
            for n in range(1, spec.get('checks', 0) + 1):          # a long race: look at the effects and the pit stops now and then
                self.hold_racing(spec.get('check_every', 120))
                self.snapshot('racing check %d' % n, track=track)
            offered = self.finish_race(s, spec.get('limit', FINISH_LIMIT))
            self.snapshot('results podium', track=track, rewind_offer=offered, settle=2.0)
            if spec.get('after') == 'retry':
                s2 = self.mark()
                self.results_choose('retry')
                self.tap('Return')
                self.wait(r'RACE_INTRO phase=fly', s2, 120, 'the opening after RETRY from the results')
                self.skip_to_race(s2)
                self.snapshot('after results RETRY', track=track, settle=3.0)
                if spec.get('pauses'):
                    self.pause_resume(track, spec['pauses'])
                self.hold_racing(spec.get('hold', 20))
                self.snapshot('racing after results RETRY', track=track)
                self.leave(spec.get('leave') or 'track_select')
            elif spec.get('after') == 'track_select':
                s2 = self.mark()
                self.results_choose('results_tracks')                  # the results page offers `results_tracks` (back to the track select), `main_menu`, `retry`, `next_track` ...
                self.tap('Return')
                self.wait(r'SHELL_STATE TRACK_SELECT', s2, 60, 'track select from the results')
                time.sleep(1.5)
            self.snapshot('menu after cycle', track=track, settle=2.0, menu=True)
            return
        for n in range(1, spec.get('retry_in_pit', 0) + 1):
            mark = self.mark()
            state = self.wait_lane_busy(mark)
            self.pause_open()                                         # the pause menu stops the race; the lane keeps its state (bay, request, service) under it
            busy_at_retry = self.lane_in_use(mark)
            self.step('RETRY with the lane in use', retry_in_pit=n, state=state, karts_in_lane=busy_at_retry)
            again = self.pause_command('retry', None)
            self.wait(r'RACE_INTRO phase=fly', again, 60, 'the opening after RETRY in the pit lane')
            self.skip_to_race(again)
            time.sleep(3.0)
            self.snapshot('restart in pit %d racing +3' % n, track=track, retry_state=state, karts_in_lane=busy_at_retry, lane_in_use_after=self.lane_in_use(again))
            self.hold_racing(6)
        self.hold_racing(spec.get('hold', 20))
        self.snapshot('racing +%d s' % spec.get('hold', 20), track=track)
        self.pause_resume(track, spec.get('pauses', 0))
        for retry in range(1, spec.get('retries', 0) + 1):
            self.pause_open()
            s2 = self.pause_command('retry', None)
            self.wait(r'RACE_INTRO phase=fly', s2, 60, 'the opening after RETRY')
            self.skip_to_race(s2)
            shot = self.out / ('c%02d_%s_restart%d.png' % (index, track, retry))
            time.sleep(3.0)
            # the engine's counters FIRST: a picture that has to be taken again (an old display buffer, up to three more times) takes up to ten seconds of race time, and R7 compares the restart with the
            # first start at the same race moment (a repeat run of 2026-11-22 took this snapshot at race second 17 instead of 7: 6 effects against 20 at another moment of the same race)
            taken = self.snapshot('restart %d racing +3' % retry, track=track)
            taken['picture'] = shot.name
            taken['picture_facts'] = self.picture(shot, track)
            self.hold_racing(8)
        self.snapshot('before leaving', track=track)
        self.leave(spec.get('leave') or 'track_select')
        self.snapshot('menu after cycle', track=track, settle=2.0, menu=True)
        if spec.get('leave') == 'main_menu':
            self.snapshot('main menu', track=track, settle=2.0, menu=True)
            self.from_main_menu()

    def picture(self, path, track):
        """A screenshot of the nested display, checked: the display sometimes hands back an OLD buffer (found in this package: the picture of a third visit showed the previous track, minimap included, while the engine
        log, the scene graph and the HUD clock said otherwise). The first picture of a track is the reference; a later one that is farther from it than STALE_RMSE is taken again (up to three more times)."""
        facts = dict(attempts=0, rmse=None, verified=track not in self.first_picture)
        for attempt in range(1, 5):
            screenshot(self.engine, path, (1280, 720))
            facts['attempts'] = attempt
            if track not in self.first_picture:
                self.first_picture[track] = path.with_name(path.stem + '_ref.png')
                self.first_picture[track].write_bytes(path.read_bytes())
                return facts
            out = subprocess.run(['compare', '-metric', 'RMSE', str(self.first_picture[track]), str(path), 'null:'], capture_output=True, text=True).stderr
            m = re.search(r'\(([\d.]+)\)', out)
            facts['rmse'] = float(m.group(1)) if m else None
            if facts['rmse'] is not None and facts['rmse'] <= STALE_RMSE:
                facts['verified'] = True
                return facts
            time.sleep(2.0)
        return facts

    def pause_resume(self, track, times):
        for n in range(1, times + 1):
            self.pause_open()
            time.sleep(6.0)
            self.snapshot('paused %d' % n, track=track)
            self.pause_focus('resume')
            self.tap('Return')
            time.sleep(2.0)
            self.hold_racing(5)
            self.snapshot('resumed %d' % n, track=track)


def run(args):
    plan = PLANS[args.plan]
    if args.tracks:
        wanted = args.tracks.split(',')
        plan = [c for c in plan if c['track'] in wanted]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    configs = ['racing.boot_mode=track_select', 'racing.menu_probe=1', 'racing.intro_probe=1', 'racing.unlock_all=1', 'racing.input_debug=1', 'racing.autoplay=1', 'racing.devtools=1',
               'racing.race_seed=731', 'racing.preferences=dev-soak-' + args.plan, 'racing.profile_census=%s' % args.census, 'racing.menu_window=1280x720', 'sound.device=null']
    configs += list(args.extra or [])                                  # more engine configurations (a development switch of one part of the sprint, for a same-build A/B)
    if args.driver:
        configs.append('racing.review_driver=' + args.driver)
    if args.plan in ('rain', 'snow', 'pits', 's536_long', 's536_pit_restart'):
        configs += ['racing.weather=on', 'racing.weather_preset=' + (args.preset or ('heavy_snow' if args.plan == 'snow' else 'heavy_rain')), 'racing.graphics_quality=MEDIUM']
    project = Path(args.project) if args.project else None            # a game tree built elsewhere (the baseline of the comparison): the same engine binary, the same steps
    result: dict = dict(plan=args.plan, driver=args.driver, backend=args.backend, extra=list(args.extra or []), project=str(project) if project else 'build/default (the tree under test)', cycles=plan, errors=[], configs=configs)
    code = 0
    env = {'VK_DRIVER_FILES': RADEON_ICD, 'VK_ICD_FILENAMES': RADEON_ICD} if args.backend == 'vulkan' else {}
    with Engine(out, configs=configs, size=(1280, 720), backend=args.backend, env=env, project=project) as engine:
        d = Soak(engine, out)
        d.census = args.census
        d.t0 = time.time()
        try:
            d.wait(r'SHELL_STATE TRACK_SELECT', 0, 90, 'track select')
            d.cycle = 0
            time.sleep(1.0)
            d.snapshot('start (track select)', settle=2.0, menu=True)
            for index, spec in enumerate(plan, 1):
                if index < args.start_cycle:
                    continue
                d.run_cycle(index, spec)
            d.snapshot('end', settle=2.0, menu=True)
            d.step('sequence done')
        except Blocked:
            raise
        except Exception as error:  # noqa: BLE001 - a step that cannot be done is a result
            result['errors'].append(repr(error))
            d.step('FAILED', error=repr(error))
            try:
                d.snapshot('after failure')
            except Exception as again:  # noqa: BLE001
                result['errors'].append('snapshot after failure: ' + repr(again))
            code = 1
        result['timeline'] = d.timeline
        result['snapshots'] = d.snapshots
        log = engine.log()
        result['alive_at_end'] = engine.alive()
        result['exit_code'] = None if engine.alive() else engine.proc.returncode
    result['log_problems'] = log_problems(log)
    result['host'] = {k: host_facts(log)[k] for k in ('gpu', 'graphics_backend', 'engine_version')}
    result['wall_seconds'] = round(time.time() - d.t0, 1)
    result['lock_waits'] = d.lock_waits
    write_json(out / 'soak-run.json', result)
    print('snapshots %d errors %s log problems %d wall %.0f s' % (len(d.snapshots), result['errors'], len(result['log_problems']), result['wall_seconds']))
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('run')
    p.add_argument('--out', required=True)
    p.add_argument('--plan', default='standard', choices=sorted(PLANS))
    p.add_argument('--driver')
    p.add_argument('--preset')
    p.add_argument('--tracks')
    p.add_argument('--census', default='5')
    p.add_argument('--extra', nargs='*', help='more engine configurations, e.g. racing.cap_fx_arena_off=1')
    p.add_argument('--backend', default='vulkan', choices=('vulkan', 'opengl'))
    p.add_argument('--project', help='path of a built game.projectc of another tree (default: build/default of this tree)')
    p.add_argument('--start-cycle', type=int, default=1)
    p.add_argument('--all-drivers', action='store_true', help='one engine per driver of the roster (the human is that driver), each on another track, under OUT/<driver id>')
    args = parser.parse_args()
    try:
        ensure_private_netns([sys.executable, *sys.argv])
        if args.all_drivers:
            roster = list(json.loads((ROOT / 'game/content/racers.json').read_text())['drivers'])
            codes = []
            base_out = Path(args.out)
            for index, driver in enumerate(roster):
                args.driver, args.out, args.tracks = driver, str(base_out / driver), TRACKS[index % len(TRACKS)]
                print('== driver %d/%d %s on %s' % (index + 1, len(roster), driver, args.tracks), flush=True)
                codes.append(run(args))
            sys.exit(max(codes))
        sys.exit(run(args))
    except Blocked as blocked:
        print('BLOCKED:', blocked)
        sys.exit(2)


if __name__ == '__main__':
    main()
