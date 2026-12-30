"""QA-only X11 window lookup; stale WM entries must not hide the owned game window."""
import os
import re
import subprocess


def find_window(process_group):
    root = subprocess.run(['xprop', '-root', '_NET_CLIENT_LIST'], capture_output=True, text=True, timeout=3)
    for window in re.findall(r'0x[0-9a-fA-F]+', root.stdout):
        props = subprocess.run(['xprop', '-id', window, '_NET_WM_PID', '_NET_WM_NAME', 'WM_NAME'],
                               capture_output=True, text=True, timeout=3)
        pid = re.search(r'_NET_WM_PID\(CARDINAL\) = (\d+)', props.stdout)
        title = re.search(r'(?m)^(?:_NET_WM_NAME|WM_NAME)\([^)]*\) = "RIFFCHARGED RACING"$', props.stdout)
        if props.returncode or not pid or not title:
            continue
        try:
            if os.getpgid(int(pid[1])) == process_group:
                return window
        except ProcessLookupError:
            continue
    return None
