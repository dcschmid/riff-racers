"""Bounded, optional native diagnostics for an owned engine before script readiness."""
import os
import shutil
import subprocess
from .common import write_json


def capture(process, out, label, text, elapsed):
    # Never attach to a healthy racing sample. The caller excludes diagnosed
    # runs from performance results even if the engine subsequently recovers.
    if process.poll() is not None or 'SHELL_SAVE_PATH ' in text or 'RENDER_BENCHMARK_WARMUP ' in text:
        return False
    data = {'pid': process.pid, 'phase': 'before_script_readiness', 'elapsed_seconds': elapsed,
            'log_tail': text[-4000:], 'timing_sample_excluded': True}
    try:
        result = subprocess.run(['ps', '-L', '-p', str(process.pid), '-o', 'pid,lwp,pcpu,stat,wchan:30,comm'],
                                capture_output=True, text=True, timeout=3)
        (out / (label + '-threads.txt')).write_text(result.stdout + result.stderr)
    except (OSError, subprocess.TimeoutExpired) as error:
        data['process_diagnostic_error'] = str(error)
    debugger = shutil.which('gdb')
    if debugger and process.poll() is None:
        try:
            with (out / (label + '-startup-stack.log')).open('w') as stream:
                result = subprocess.run([debugger, '-q', '-nx', '-batch',
                    '-iex', 'set debuginfod enabled off', '-ex', 'set pagination off',
                    '-ex', 'thread apply all bt 35', '-p', str(process.pid)],
                    stdout=stream, stderr=subprocess.STDOUT, timeout=15,
                    env={**os.environ, 'DEBUGINFOD_URLS': ''})
            data['debugger_exit_code'] = result.returncode
        except (OSError, subprocess.TimeoutExpired) as error:
            data['debugger_error'] = str(error)
    else:
        data['debugger'] = 'unavailable or owned process already exited'
    write_json(out / (label + '-startup-diagnostic.json'), data)
    return True
