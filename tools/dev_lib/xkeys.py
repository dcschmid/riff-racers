"""XTest key presses and window resize for the PRIVATE nested display of ./tools/dev (never the owner's desktop: refuses display :0 style names
unless explicitly allowed). Same approach as tools/validation/menu_probe.py (libX11 + libXtst via ctypes, no extra package)."""
import ctypes as c
import ctypes.util
import time

from .common import Blocked


class XSession:
    def __init__(self, display):
        if display in (':0', ':1') or not display.startswith(':'):
            raise Blocked('refusing to inject keys into display %s: only the private nested display is allowed' % display)
        self.x = c.CDLL(ctypes.util.find_library('X11'))
        self.xt = c.CDLL(ctypes.util.find_library('Xtst'))
        dpy = c.c_void_p
        self.x.XOpenDisplay.argtypes, self.x.XOpenDisplay.restype = [c.c_char_p], dpy
        self.x.XKeysymToKeycode.argtypes, self.x.XKeysymToKeycode.restype = [dpy, c.c_ulong], c.c_uint
        self.x.XStringToKeysym.argtypes, self.x.XStringToKeysym.restype = [c.c_char_p], c.c_ulong
        self.x.XFlush.argtypes = [dpy]
        self.x.XDefaultRootWindow.argtypes, self.x.XDefaultRootWindow.restype = [dpy], c.c_ulong
        self.x.XQueryTree.argtypes = [dpy, c.c_ulong, c.POINTER(c.c_ulong), c.POINTER(c.c_ulong), c.POINTER(c.POINTER(c.c_ulong)), c.POINTER(c.c_uint)]
        self.x.XFetchName.argtypes = [dpy, c.c_ulong, c.POINTER(c.c_char_p)]
        self.x.XResizeWindow.argtypes = [dpy, c.c_ulong, c.c_uint, c.c_uint]
        self.x.XSync.argtypes = [dpy, c.c_int]
        self.xt.XTestFakeKeyEvent.argtypes = [dpy, c.c_uint, c.c_int, c.c_ulong]
        self.display = self.x.XOpenDisplay(display.encode())
        if not self.display:
            raise Blocked('cannot open X display ' + display)

    def key(self, name, hold=.08):
        code = self.x.XKeysymToKeycode(self.display, self.x.XStringToKeysym(name.encode()))
        if not code:
            raise ValueError('unknown key ' + name)
        self.xt.XTestFakeKeyEvent(self.display, code, 1, 0)
        self.x.XFlush(self.display)
        time.sleep(hold)
        self.xt.XTestFakeKeyEvent(self.display, code, 0, 0)
        self.x.XFlush(self.display)

    def game_window(self, title=b'RIFFCHARGED RACING'):
        root, parent, children, count = c.c_ulong(), c.c_ulong(), c.POINTER(c.c_ulong)(), c.c_uint()
        self.x.XQueryTree(self.display, self.x.XDefaultRootWindow(self.display), c.byref(root), c.byref(parent), c.byref(children), c.byref(count))
        for i in range(count.value):
            name = c.c_char_p()
            if self.x.XFetchName(self.display, children[i], c.byref(name)) and name.value == title:
                return children[i]
        raise RuntimeError('game window not found')

    def resize(self, width, height):
        self.x.XResizeWindow(self.display, self.game_window(), width, height)
        self.x.XSync(self.display, 0)
