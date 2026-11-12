"""Shared helpers of the Sprint 6 developer tools (./tools/dev): isolated engine launch, logs, hashing.

Everything that starts a Defold DEBUG engine goes through here, because the engine service of every Defold debug engine
listens on 0.0.0.0 (measured with `ss -ltn`, docs/engineering/sprint-6/05-engine-http-recording.md) and the service has
`/post/@system/run_script`. The tools therefore run the engine and their own client inside one private network namespace
(`unshare -rn`, only loopback), the same way tools/qa does. Nothing is ever exposed on the LAN.
"""
import fcntl
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERVICE_RE = re.compile(r'Engine service started on port (\d+)')


class Blocked(RuntimeError):
    """A prerequisite is missing (exit code 2): never reported as a pass."""


def utc_stamp():
    return datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True, default=str) + '\n')


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def in_private_netns():
    """True when the process can see loopback only (a fresh `unshare -rn` namespace)."""
    try:   # /proc/net/dev follows the process's own namespace; /sys/class/net would still show the host's interfaces
        names = [line.split(':')[0].strip() for line in Path('/proc/self/net/dev').read_text().splitlines()[2:]]
        return names == ['lo']
    except OSError:
        return False


def ensure_private_netns(argv):
    """Re-execute `argv` inside a private network namespace unless already in one."""
    if in_private_netns():
        return
    try:
        usable = subprocess.run(['unshare', '-rn', 'true'], capture_output=True).returncode == 0
    except FileNotFoundError:
        usable = False
    if not usable:
        raise Blocked('unshare -rn unavailable: refusing to start a debug engine whose service listens on every interface')
    os.execvp('unshare', ['unshare', '-rn', 'sh', '-c', 'ip link set lo up && exec "$@"', 'dev', *argv])


def engine_path(variant='debug'):
    path = ROOT / 'build/engines' / variant / 'combined/x86_64-linux/dmengine'
    if not path.is_file():
        raise Blocked('%s engine missing (%s): run ./tools/defold build%s' % (variant, path, '' if variant == 'debug' else ' --variant ' + variant))
    return path


def project_file():
    path = ROOT / 'build/default/game.projectc'
    if not path.is_file():
        raise Blocked('game.projectc missing: run ./tools/defold build')
    return path


def acquire_engine_lock(path=None):
    """One developer-tool engine at a time on this machine: two nested Xwayland/engine runs disturbed each other (docs/engineering/sprint-6/12-open-issues.md S6-5)."""
    path = Path(path) if path else ROOT / 'build/dev/.engine.lock'
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open('a')
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        raise Blocked('another ./tools/dev engine is already running (lock %s); run the tools one after the other' % path)
    return handle


class NestedX:
    """A private Xwayland so a QA window never lands on the owner's desktop and no key reaches it (see memory feedback_runs_on_this_machine)."""

    def __init__(self, width=1280, height=720):
        n = 130 + (os.getpid() % 800)
        while Path('/tmp/.X11-unix/X%d' % n).exists():
            n += 1
        self.display = ':%d' % n
        self.proc = subprocess.Popen(['Xwayland', self.display, '-geometry', '%dx%d' % (width, height), '-noreset', '-ac'],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        deadline = time.monotonic() + 15
        while not Path('/tmp/.X11-unix/X%d' % n).exists():
            if time.monotonic() > deadline or self.proc.poll() is not None:
                raise Blocked('Xwayland did not come up (needs a running Wayland session)')
            time.sleep(.1)

    def close(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()


class Engine:
    """One owned engine process. Never kills anything it did not start (kill by exact PID/process group only)."""

    def __init__(self, out_dir, variant='debug', configs=(), size=(1280, 720), display='nested', backend='vulkan', env=None, engine_bin=None, project=None):
        self.out = Path(out_dir)
        self.out.mkdir(parents=True, exist_ok=True)
        self.variant, self.configs, self.size, self.backend = variant, list(configs), size, backend
        self.display_mode, self.extra_env = display, env or {}
        self.engine_bin, self.project = engine_bin, project
        self.log_path = self.out / 'engine.log'
        self.proc = self.x = self.port = None
        self.started_at = None
        self.lock = None

    def command(self):
        cmd = [str(self.engine_bin or engine_path(self.variant)), '--graphics-adapter=' + self.backend, '--config=display.fullscreen=0',
               '--config=racing.menu_window=%dx%d' % self.size]
        cmd += ['--config=' + c for c in self.configs]
        return cmd + [str(self.project or project_file())]

    def start(self, wait_service=True, timeout=90):
        self.lock = acquire_engine_lock()
        try:
            return self._start(wait_service, timeout)
        except BaseException:           # never leave an engine, its display or the lock behind when start-up fails
            self.stop()
            raise

    def _start(self, wait_service, timeout):
        env = {**os.environ, 'ALSOFT_DRIVERS': 'null', 'DM_SERVICE_PORT': 'dynamic', **self.extra_env}
        if self.display_mode == 'nested':
            self.x = NestedX(*self.size)
            env['DISPLAY'] = self.x.display
            env.pop('WAYLAND_DISPLAY', None)
        self.started_at = time.monotonic()
        with self.log_path.open('w') as stream:
            self.proc = subprocess.Popen(self.command(), stdout=stream, stderr=subprocess.STDOUT, env=env, cwd=ROOT, start_new_session=True)
        if wait_service and self.variant == 'debug':
            self.port = int(self.wait_for(SERVICE_RE, timeout).group(1))
        return self

    def log(self):
        return self.log_path.read_text(errors='replace') if self.log_path.exists() else ''

    def wait_for(self, pattern, timeout=60, message=None):
        regex = re.compile(pattern) if isinstance(pattern, str) else pattern
        deadline = time.monotonic() + timeout
        while True:
            found = regex.search(self.log())
            if found:
                return found
            if self.proc.poll() is not None:
                raise RuntimeError('engine exited (%s) before %s' % (self.proc.returncode, message or regex.pattern))
            if time.monotonic() > deadline:
                raise TimeoutError(message or ('engine log never matched ' + regex.pattern))
            time.sleep(.1)

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def stop(self, timeout=10):
        code = None
        if self.proc is not None and self.proc.poll() is None:
            os.killpg(self.proc.pid, signal.SIGTERM)
            try:
                self.proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                os.killpg(self.proc.pid, signal.SIGKILL)
                self.proc.wait()
        if self.proc is not None:
            code = self.proc.returncode
        if self.x:
            self.x.close()
        if self.lock:
            self.lock.close()
            self.lock = None
        return code

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()


def git(*args):
    try:
        return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ''


def host_facts(log_text=''):
    """Environment facts safe to publish: no user name, no home path, no tokens, no host name."""
    os_name = ''
    try:
        for line in Path('/etc/os-release').read_text().splitlines():
            if line.startswith('PRETTY_NAME='):
                os_name = line.split('=', 1)[1].strip('"')
    except OSError:
        pass
    gpu = re.search(r'Vulkan device selected: (.+)', log_text) or re.search(r'OpenGL.*?renderer[:=] *(.+)', log_text)
    engine = re.search(r'Defold Engine ([\d.]+) \((\w+)\)', log_text)
    build = re.search(r'RIFF_BUILD (.+)', log_text)
    return {'os': os_name, 'kernel': os.uname().release, 'machine': os.uname().machine,
            'gpu': gpu.group(1).strip() if gpu else 'NOT MEASURED (not in the engine log)',
            'graphics_backend': 'vulkan' if 'ADAPTER_FAMILY_VULKAN' in log_text else 'opengl' if 'ADAPTER_FAMILY_OPENGL' in log_text else 'unknown',
            'engine_version': engine.group(1) if engine else 'unknown', 'engine_sha': engine.group(2) if engine else 'unknown',
            'build': build.group(1).strip() if build else 'unknown'}


def log_problems(text):
    """ERROR/WARNING lines that are not the known harmless private-namespace socket noise."""
    return [line for line in text.splitlines()
            if re.match(r'(ERROR|WARNING):', line) and 'SOCKET: Unknown result code 19' not in line]
