"""Shared QA artifacts, pinned upstream tooling and owned process lifecycle."""
import hashlib
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class Blocked(RuntimeError):
    pass


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, default=str) + '\n')


def fetch(pin_path):
    pin = json.loads(Path(pin_path).read_text())
    target = ROOT / '.cache/qa' / (pin['name'].replace('/', '-') + '-' + pin['version'] + '.zip')
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest() != pin['sha256']:
        with urllib.request.urlopen(pin['url'], timeout=90) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != pin['sha256']:
            raise RuntimeError('Upstream archive checksum differs: ' + pin['name'])
        target.write_bytes(data)
    return target


def wrapper():
    archive = fetch(ROOT / 'tools/automation-bridge.json')
    pin = json.loads((ROOT / 'tools/automation-bridge.json').read_text())
    dest = ROOT / '.cache/qa' / ('bridge-python-' + pin['version'] + '-' + pin['sha256'][:12])
    if dest.exists():
        sys.path.insert(0, str(dest))
        from automation_bridge import editor, engine
        return editor, engine
    with zipfile.ZipFile(archive) as source:
        # Extract exactly the official matching wrapper. Never mix versions or edit it.
        prefix = source.namelist()[0] + 'automation_bridge/automation-bridge-python/'
        with tempfile.TemporaryDirectory(dir=dest.parent) as temporary:
            staging = Path(temporary) / 'wrapper'
            for name in source.namelist():
                if name.startswith(prefix) and not name.endswith('/'):
                    relative = Path(name[len(prefix):])
                    if relative.is_absolute() or '..' in relative.parts:
                        raise RuntimeError('Unsafe wrapper archive path')
                    out = staging / relative
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(source.read(name))
            try:
                staging.rename(dest)
            except FileExistsError:
                pass  # another QA process installed the same verified version
    sys.path.insert(0, str(dest))
    from automation_bridge import editor, engine
    return editor, engine


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def tool_path(name):
    found = shutil.which(name)
    if found:
        return found
    for directory in ('.cache/ui-qa/bin', '.cache/ui-qa/xvfb/usr/bin'):
        candidate = ROOT / directory / name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def poll(predicate, timeout=60, message='state was not reached'):
    deadline = time.monotonic() + timeout
    while True:
        value = predicate()
        if value:
            return value
        if time.monotonic() >= deadline:
            raise TimeoutError(message)
        time.sleep(.05)  # bounded condition polling; never an assumed gameplay delay


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def isolated_command(command, width=1280, height=720, real_display=False):
    try:
        available = subprocess.run(['unshare', '-rn', 'true'], capture_output=True).returncode == 0
    except FileNotFoundError:
        available = False
    if not available:
        raise Blocked('unshare -rn unavailable: refusing to expose the debug engine on the LAN')
    prefix = ['unshare', '-rn', 'sh', '-c', 'ip link set lo up && exec "$@"', 'qa']
    if real_display:
        return [*prefix, *map(str, command)]
    xvfb = tool_path('xvfb-run')
    if not xvfb:
        raise Blocked('xvfb-run unavailable')
    return [*prefix,
            str(xvfb), '-a', '-s', f'-screen 0 {width}x{height}x24', *map(str, command)]


def run_logged(command, log, **kwargs):
    extra_env = kwargs.pop('extra_env', {})
    qa_path = os.pathsep.join(str(ROOT / p) for p in ('.cache/ui-qa/bin', '.cache/ui-qa/xvfb/usr/bin'))
    with Path(log).open('w') as output:
        output.write('COMMAND: ' + json.dumps(list(map(str, command))) + '\n')
        output.flush()
        timeout = kwargs.pop('timeout', None)
        process = subprocess.Popen(command, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, start_new_session=True,
                                   env={**os.environ, 'PATH': qa_path + os.pathsep + os.environ.get('PATH', ''),
                                        'ALSOFT_DRIVERS': 'null', **extra_env}, **kwargs)
        try:
            return subprocess.CompletedProcess(command, process.wait(timeout=timeout))
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            raise
