// riff_window: asks the window manager for a real fullscreen state (EWMH _NET_WM_STATE_FULLSCREEN) on Linux / X11.
//
// Defold 1.13.1+ implements display.fullscreen as a borderless window of monitor size and never sets the window manager's
// fullscreen state, so panels, task bars and compositor effects stay active. This module sends the standard client message
// to the root window; it needs no engine patch and no game.project setting. Any other platform (or a missing X server / window
// manager) reports "unavailable" and the game keeps the borderless window.
//
//   riff_window.available()                -> boolean   an EWMH window manager that supports fullscreen is running
//   riff_window.set_fullscreen(flag,title) -> ok, info  ask for / remove the fullscreen state (title = window title, fallback lookup)
//   riff_window.is_fullscreen(title)       -> boolean|nil  the window's current _NET_WM_STATE (nil: unknown)
#define MODULE_NAME "riff_window"
#include <dmsdk/sdk.h>

#if defined(DM_PLATFORM_LINUX)
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <string.h>
#include <unistd.h>

namespace {
const char* g_Method = "";

// Windows of the root's _NET_CLIENT_LIST: ours is the one with our PID, or (fallback) our window title.
Window FindOwnWindow(Display* d, Window root, const char* title)
{
    Atom list = XInternAtom(d, "_NET_CLIENT_LIST", True);
    if (list == None) return 0;
    Atom pid_atom = XInternAtom(d, "_NET_WM_PID", True);
    Atom type; int format; unsigned long count = 0, after = 0; unsigned char* data = 0;
    if (XGetWindowProperty(d, root, list, 0, 8192, False, XA_WINDOW, &type, &format, &count, &after, &data) != Success || !data) return 0;
    Window* windows = (Window*)data;
    Window by_pid = 0, by_name = 0;
    const unsigned long mine = (unsigned long)getpid();
    for (unsigned long i = 0; i < count; ++i)
    {
        if (pid_atom != None)
        {
            Atom t; int f; unsigned long n = 0, a = 0; unsigned char* value = 0;
            if (XGetWindowProperty(d, windows[i], pid_atom, 0, 1, False, XA_CARDINAL, &t, &f, &n, &a, &value) == Success && value)
            {
                if (n == 1 && *(unsigned long*)value == mine) by_pid = windows[i];
                XFree(value);
            }
        }
        if (!by_name && title && *title)
        {
            char* name = 0;
            if (XFetchName(d, windows[i], &name) && name)
            {
                if (strcmp(name, title) == 0) by_name = windows[i];
                XFree(name);
            }
        }
    }
    XFree(data);
    g_Method = by_pid ? "pid" : (by_name ? "title" : "none");
    return by_pid ? by_pid : by_name;
}

bool Supported(Display* d, Window root)
{
    Atom check = XInternAtom(d, "_NET_SUPPORTING_WM_CHECK", True);
    Atom supported = XInternAtom(d, "_NET_SUPPORTED", True);
    Atom fullscreen = XInternAtom(d, "_NET_WM_STATE_FULLSCREEN", False);
    if (check == None || supported == None) return false;
    Atom type; int format; unsigned long count = 0, after = 0; unsigned char* data = 0;
    if (XGetWindowProperty(d, root, check, 0, 1, False, XA_WINDOW, &type, &format, &count, &after, &data) != Success || !data) return false;
    XFree(data);
    data = 0;
    if (XGetWindowProperty(d, root, supported, 0, 4096, False, XA_ATOM, &type, &format, &count, &after, &data) != Success || !data) return false;
    bool found = false;
    for (unsigned long i = 0; i < count && !found; ++i) found = ((Atom*)data)[i] == fullscreen;
    XFree(data);
    return found;
}

int QueryFullscreen(Display* d, Window window)
{
    Atom state = XInternAtom(d, "_NET_WM_STATE", True);
    Atom fullscreen = XInternAtom(d, "_NET_WM_STATE_FULLSCREEN", False);
    if (state == None) return -1;
    Atom type; int format; unsigned long count = 0, after = 0; unsigned char* data = 0;
    if (XGetWindowProperty(d, window, state, 0, 64, False, XA_ATOM, &type, &format, &count, &after, &data) != Success) return -1;
    int result = 0;
    if (data)
    {
        for (unsigned long i = 0; i < count; ++i) if (((Atom*)data)[i] == fullscreen) result = 1;
        XFree(data);
    }
    return result;
}
}

static int Available(lua_State* L)
{
    Display* d = XOpenDisplay(NULL);
    bool ok = d && Supported(d, DefaultRootWindow(d));
    if (d) XCloseDisplay(d);
    lua_pushboolean(L, ok);
    return 1;
}

static int SetFullscreen(lua_State* L)
{
    const bool on = lua_toboolean(L, 1) != 0;
    const char* title = luaL_optstring(L, 2, "");
    Display* d = XOpenDisplay(NULL);
    if (!d) { lua_pushboolean(L, 0); lua_pushstring(L, "no X display"); return 2; }
    Window root = DefaultRootWindow(d);
    if (!Supported(d, root)) { XCloseDisplay(d); lua_pushboolean(L, 0); lua_pushstring(L, "window manager does not support fullscreen"); return 2; }
    Window window = FindOwnWindow(d, root, title);
    if (!window) { XCloseDisplay(d); lua_pushboolean(L, 0); lua_pushstring(L, "game window not found"); return 2; }
    XEvent event;
    memset(&event, 0, sizeof(event));
    event.xclient.type = ClientMessage;
    event.xclient.window = window;
    event.xclient.message_type = XInternAtom(d, "_NET_WM_STATE", False);
    event.xclient.format = 32;
    event.xclient.data.l[0] = on ? 1 : 0;   // _NET_WM_STATE_ADD / _NET_WM_STATE_REMOVE
    event.xclient.data.l[1] = (long)XInternAtom(d, "_NET_WM_STATE_FULLSCREEN", False);
    event.xclient.data.l[2] = 0;
    event.xclient.data.l[3] = 1;            // source indication: normal application
    Status sent = XSendEvent(d, root, False, SubstructureRedirectMask | SubstructureNotifyMask, &event);
    XFlush(d);
    XCloseDisplay(d);
    lua_pushboolean(L, sent != 0);
    lua_pushstring(L, g_Method);
    return 2;
}

static int IsFullscreen(lua_State* L)
{
    const char* title = luaL_optstring(L, 1, "");
    Display* d = XOpenDisplay(NULL);
    if (!d) { lua_pushnil(L); return 1; }
    Window window = FindOwnWindow(d, DefaultRootWindow(d), title);
    int state = window ? QueryFullscreen(d, window) : -1;
    XCloseDisplay(d);
    if (state < 0) lua_pushnil(L); else lua_pushboolean(L, state);
    return 1;
}
#else
static int Available(lua_State* L) { lua_pushboolean(L, 0); return 1; }
static int SetFullscreen(lua_State* L) { lua_pushboolean(L, 0); lua_pushstring(L, "unsupported platform"); return 2; }
static int IsFullscreen(lua_State* L) { lua_pushnil(L); return 1; }
#endif

static const luaL_reg Module_methods[] =
{
    {"available", Available},
    {"set_fullscreen", SetFullscreen},
    {"is_fullscreen", IsFullscreen},
    {0, 0}
};

static dmExtension::Result Initialize(dmExtension::Params* params)
{
    luaL_register(params->m_L, MODULE_NAME, Module_methods);
    lua_pop(params->m_L, 1);
    return dmExtension::RESULT_OK;
}

static dmExtension::Result Finalize(dmExtension::Params* params) { return dmExtension::RESULT_OK; }

static dmExtension::Result Register(HExtension extension)
{
    ExtensionSetInitializeFn(extension, Initialize);
    ExtensionSetFinalizeFn(extension, Finalize);
    return dmExtension::RESULT_OK;
}

DM_DECLARE_EXTENSION(RiffWindow, Register, 0)
