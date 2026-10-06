"""Development/QA evidence from the selected native device, not adapter-family guesses."""
import re
import subprocess

SOFTWARE = re.compile(r'llvmpipe|lavapipe|softpipe|swiftshader|software rasterizer|swrast|Type:\s*cpu', re.I)
SELECTED = re.compile(r'Renderer:|Vulkan device selected:|Device: Vulkan|Device ID:.*Type:', re.I)


def inspect(log, opengl_os_evidence=''):
    selected = [line.strip() for line in log.splitlines() if SELECTED.search(line)]
    evidence = '\n'.join(selected)
    status = 'unverified'
    if SOFTWARE.search(evidence):
        status = 'software'
    elif re.search(r'Type:\s*(integrated_gpu|discrete_gpu)', evidence, re.I):
        status = 'hardware'
    else:
        match = re.search(r'Renderer:\s*(.+)', evidence)
        if match and match[1].strip() in opengl_os_evidence and re.search(r'Accelerated:\s*yes', opengl_os_evidence):
            status = 'hardware'
    return {'hardware': status, 'selected_device_log': selected}


def glxinfo():
    try:
        result = subprocess.run(['glxinfo', '-B'], capture_output=True, text=True, timeout=10)
        return result.stdout if result.returncode == 0 else ''
    except (OSError, subprocess.TimeoutExpired):
        return ''
