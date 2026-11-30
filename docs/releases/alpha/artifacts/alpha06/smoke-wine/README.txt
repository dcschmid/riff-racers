Windows bundle (dcc468cd, 0.1.0-alpha.1+rc.1) run under Wine 11.21 (Staging) in an isolated prefix (WINARCH win64, WINEDLLOVERRIDES=mmdevapi=d to keep the game silent).
Wine is NOT Windows. Vulkan goes through Wine's winevulkan to the host Radeon (RADV); audio, XInput, Defender and the real Windows loader/driver stack were not exercised.
Flow (real key presses, 1280x720): title -> menus -> Iron Chorus race -> drive 40 s -> F1/End/Delete (inert) -> pause -> main menu -> quit (exit code 0).
Race clock 0:09.26 -> 0:29.28 -> 0:49.28 over 2 x 20 s wall time (real time). Save written to %APPDATA%\riff_racers\ of the prefix; the application folder was not modified.
The only Wine error lines are the consequence of the deliberately disabled audio device (mmdevapi).
