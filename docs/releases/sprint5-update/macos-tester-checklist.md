# Riff Racers 0.2.0-alpha.1 — macOS test sheet (for a tester with a real Mac)

*(English on purpose: this sheet is meant to be handed to an outside tester. The project documents are German.)*

**What this is:** an early alpha. The Mac builds were made on Linux and have **never been started on a Mac**. We need to know whether they open, run and save. **Please report honestly; "it did not open" is a useful result.** Do not turn Gatekeeper off, do not run `xattr -c`/`-cr`, do not use `sudo`.

Send back: this sheet filled in, a screenshot of any macOS warning, the text of any crash report (Console > Crash Reports, or `~/Library/Logs/DiagnosticReports/`), and the output of the three read-only commands in step 3.

| Field | Your answer |
|---|---|
| Mac model and chip (Apple menu > About This Mac) | |
| macOS version (e.g. 15.x) | |
| Which download (Intel or Apple Silicon) and from where (itch.io app, itch.io website in a browser, a file sent to you) | |
| Controller (model, wired or Bluetooth) or "keyboard only" | |

## Steps (mark PASS / FAIL / NOT TRIED and add a line if something looks wrong)

| # | Step | Result |
|---|---|---|
| 1 | Download the build **the way a player would** and unpack it. Pick the right one: Intel Macs use the Intel download, Apple Silicon Macs (M1 or newer) the Apple Silicon download. | |
| 2 | Before opening: read `README.txt` next to the app. Is the warning about the missing Apple signature visible and understandable? | |
| 3 | In Terminal (read-only commands): `xattr -l "RIFF RACERS.app"`, `codesign -dv --verbose=2 "RIFF RACERS.app"`, `spctl --assess -vv "RIFF RACERS.app"`. Paste the full output. | |
| 4 | Open `RIFF RACERS.app` with a double-click in Finder. What does macOS say? (screenshot) | |
| 5 | If macOS blocks it: follow only the README steps (macOS 15 and newer: System Settings > Privacy & Security > "Open Anyway"; older macOS: Control-click > Open). Did that work? How many steps? | |
| 6 | The game window opens. Is there a Dock icon with the Riff Racers icon (and in Finder)? | |
| 7 | Title screen and main menu: picture sharp, text readable, audio audible (music and effects)? | |
| 8 | Settings: change one value, leave, come back. Is it still changed? | |
| 9 | Quick Race with any driver and kart, World 1: finish at least one lap. Does the car steer, brake and accelerate with keyboard? | |
| 10 | Same with the controller (if you have one): menus, driving, pause. | |
| 11 | Frame rate feels (smooth / sometimes stutters / unplayable) at the default window. Fullscreen on and off. | |
| 12 | Quit from the pause menu or the main menu. Start again: are your settings and any progress still there? | |
| 13 | Anything else: crash, freeze, black screen, wrong colours, no sound. (Attach the crash report.) | |

## How we will read it

* **PASS for an architecture** only if steps 4 to 12 work on a real Mac of that architecture and the Gatekeeper behaviour matches the README.
* Anything else is a bug report with your macOS version and chip. No result is a failure of yours.
