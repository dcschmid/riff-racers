# riff_window (native extension)

Asks the window manager for a real fullscreen state on Linux/X11 (EWMH `_NET_WM_STATE_FULLSCREEN`).

Defold 1.13.1+ implements `display.fullscreen` as a borderless window of monitor size and never sets the window manager's fullscreen
state, so panels and task bars stay active and, on scaled desktops (KDE/Xwayland, RandR fractional scaling), the window can disagree
with the screen. This module sends the standard client message to the root window; no engine patch, no `game.project` change.

```lua
riff_window.available()                 -- boolean: an EWMH window manager that supports fullscreen is running
riff_window.set_fullscreen(flag, title) -- ok, info: add/remove the fullscreen state ("pid"/"title" = how the window was found, or the reason)
riff_window.is_fullscreen(title)        -- boolean or nil (unknown)
```

Other platforms compile a stub that answers "unavailable". The Lua side is `game/core/preferences/wm_fullscreen.lua` and
`game/core/preferences/display.lua`; the player-facing option is Settings > Graphics > DISPLAY MODE.
