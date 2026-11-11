#!/usr/bin/env python3
"""Write environment.json from what the machine reports right now (nothing is typed in by hand).

Usage: collect-environment.py OUT.json [--baseline-root DIR] [--candidate-root DIR]
"""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path


def run(cmd, timeout=20):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (out.stdout.strip() or out.stderr.strip())
    except (OSError, subprocess.TimeoutExpired) as error:
        return 'unavailable: %s' % error


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def grep(text, pattern, group=1):
    match = re.search(pattern, text or '', re.M)
    return match[group].strip() if match else None


def main():
    out_path = Path(sys.argv[1])
    roots = {}
    args = sys.argv[2:]
    for i, a in enumerate(args):
        if a in ('--baseline-root', '--candidate-root'):
            roots[a[2:].split('-')[0]] = args[i + 1]
    os_release = read('/etc/os-release') or ''
    vulkan = run(['vulkaninfo', '--summary'])
    cpuinfo = read('/proc/cpuinfo') or ''
    card = Path('/sys/class/drm/card1/device')
    nvidia = run(['nvidia-smi', '--query-gpu=name,utilization.gpu,memory.used,pstate,driver_version', '--format=csv,noheader'])
    kscreen = re.sub(r'\x1b\[[0-9;]*m', '', run(['kscreen-doctor', '-o']))
    env = {
        'collected_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        'os': {'distro': grep(os_release, r'^PRETTY_NAME="?([^"\n]+)'), 'kernel': os.uname().release,
               'session_type': os.environ.get('XDG_SESSION_TYPE'), 'desktop': os.environ.get('XDG_CURRENT_DESKTOP'),
               'compositor_processes': run(['pgrep', '-a', 'kwin_wayland']).split(' ')[1] if shutil.which('pgrep') else None},
        'cpu': {'model': grep(cpuinfo, r'^model name\s*:\s*(.+)$'), 'logical_cpus': os.cpu_count(),
                'governor': read('/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor'),
                'energy_performance_preference': read('/sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference'),
                'amd_pstate': read('/sys/devices/system/cpu/amd_pstate/status'),
                'boost': read('/sys/devices/system/cpu/cpufreq/boost'),
                'scaling_max_khz': read('/sys/devices/system/cpu/cpu0/cpufreq/scaling_max_freq')},
        'igpu': {'vulkan_device': grep(vulkan, r'deviceName\s*=\s*(AMD[^\n]+)'), 'driver_info': grep(vulkan, r'driverInfo\s*=\s*(Mesa[^\n]+)'),
                 'vulkan_api': grep(vulkan, r'apiVersion\s*=\s*(\S+)'),
                 'dpm_level': read(card / 'power_dpm_force_performance_level'),
                 'sclk_levels': read(card / 'pp_dpm_sclk'),
                 'vram_total_bytes': read(card / 'mem_info_vram_total'), 'gtt_total_bytes': read(card / 'mem_info_gtt_total'),
                 'note': 'APU: the driver "VRAM" is the BIOS carve-out of system DRAM and GTT is mapped system DRAM; neither is dedicated video memory and they are never added to RSS.'},
        'dgpu': {'nvidia_smi': nvidia, 'note': 'engine log line "Vulkan device selected" in every run proves which GPU the game used'},
        'ram': {'mem_total_kib': grep(read('/proc/meminfo'), r'^MemTotal:\s+(\d+)'), 'mem_available_kib': grep(read('/proc/meminfo'), r'^MemAvailable:\s+(\d+)'),
                'swap_used_kib': str(int(grep(read('/proc/meminfo'), r'^SwapTotal:\s+(\d+)') or 0) - int(grep(read('/proc/meminfo'), r'^SwapFree:\s+(\d+)') or 0))},
        'display': {'kscreen_doctor': [l.strip() for l in kscreen.splitlines() if re.search(r'Output|Scale|Geometry|\*', l)][:6],
                    'note': 'desktop scale 1.5 turns a 1280x800 request into 1920x1200 render pixels; benchmarks therefore use a nested Xwayland'},
        'load_before': {'loadavg': read('/proc/loadavg'),
                        'top_cpu_processes': run(['ps', '-eo', 'pcpu,comm', '--sort=-pcpu']).splitlines()[1:6]},
        'tools': {k: (shutil.which(k) or 'missing') for k in ('amdgpu_top', 'wmctrl', 'mangohud', 'vulkaninfo', 'glxinfo', 'Xwayland', 'xvfb-run', 'ffprobe', 'ffmpeg', 'java')},
        'java': (run(['java', '-version']).splitlines() or [None])[0] if shutil.which('java') else None,
    }
    for side, root in roots.items():
        pin = json.loads((Path(root) / 'tools/defold-version.json').read_text())
        head = run(['git', '-C', root, 'rev-parse', 'HEAD'])
        dirty = run(['git', '-C', root, 'status', '--short']).splitlines()
        env.setdefault('trees', {})[side] = {'root': root, 'head': head, 'pin': pin, 'uncommitted_paths': dirty}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(env, indent=2) + '\n')
    print('wrote', out_path)


if __name__ == '__main__':
    main()
