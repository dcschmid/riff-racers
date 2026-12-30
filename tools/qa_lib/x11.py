"""Read geometry of the owned game window without requiring a window manager."""
import ctypes as c
import ctypes.util
import re
import subprocess


def owned_window(pid):
    x = c.CDLL(ctypes.util.find_library('X11'))
    dpy, window = c.c_void_p, c.c_ulong
    x.XOpenDisplay.argtypes = [c.c_char_p]
    x.XOpenDisplay.restype = dpy
    x.XDefaultRootWindow.argtypes = [dpy]
    x.XDefaultRootWindow.restype = window
    x.XQueryTree.argtypes = [dpy, window, c.POINTER(window), c.POINTER(window),
                            c.POINTER(c.POINTER(window)), c.POINTER(c.c_uint)]
    x.XFetchName.argtypes = [dpy, window, c.POINTER(c.c_char_p)]
    x.XGetGeometry.argtypes = [dpy, window, c.POINTER(window), c.POINTER(c.c_int), c.POINTER(c.c_int),
                              c.POINTER(c.c_uint), c.POINTER(c.c_uint), c.POINTER(c.c_uint), c.POINTER(c.c_uint)]
    x.XFree.argtypes = [c.c_void_p]
    x.XCloseDisplay.argtypes = [dpy]
    display = x.XOpenDisplay(None)
    if not display:
        raise RuntimeError('X11 display unavailable')
    try:
        root, parent, children, count = window(), window(), c.POINTER(window)(), c.c_uint()
        assert x.XQueryTree(display, x.XDefaultRootWindow(display), c.byref(root), c.byref(parent), c.byref(children), c.byref(count))
        try:
            for i in range(count.value):
                current, title = children[i], c.c_char_p()
                if not x.XFetchName(display, current, c.byref(title)):
                    continue
                name = title.value
                x.XFree(title)
                if name != b'RIFFCHARGED RACING':
                    continue
                props = subprocess.check_output(['xprop', '-id', hex(current), '_NET_WM_PID'], text=True, timeout=3)
                if not re.search(r'= ' + str(pid) + r'\b', props):
                    continue
                width, height, border, depth, px, py = c.c_uint(), c.c_uint(), c.c_uint(), c.c_uint(), c.c_int(), c.c_int()
                assert x.XGetGeometry(display, current, c.byref(root), c.byref(px), c.byref(py), c.byref(width), c.byref(height), c.byref(border), c.byref(depth))
                return {'id': hex(current), 'pid': pid, 'width': width.value, 'height': height.value}
        finally:
            x.XFree(children)
    finally:
        x.XCloseDisplay(display)
    raise RuntimeError('Owned game window was not found')
