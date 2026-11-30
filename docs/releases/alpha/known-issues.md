# Riff Racers Alpha — Known issues

Build: **Alpha v0.1.0-alpha.1** (release candidate +rc.1) · Linux and Windows (x86-64) · English only.
This list contains only things that were observed and checked. If you find something that is not listed, please report it (see `FEEDBACK.txt` in the download, or the comments on the itch.io page).

## Platform status

- **Linux:** tested on one machine (Fedora 44, AMD Radeon 890M). Not yet tested on Ubuntu 22.04 hardware or other graphics cards.
- **Windows:** the download has been tested by the developer on a real Windows PC (Windows 11, AMD Radeon 780M integrated graphics); other Windows versions and hardware are untested. If it does not start for you, please tell me your Windows version and graphics card.
- **Controllers:** tested with one 8BitDo Ultimate 2C (USB, Linux). Xbox, PlayStation and other controllers, Bluetooth, and Steam Deck are **untested**. Keyboard and mouse are the tested way to play.

## Known issues

| # | What you may notice | Impact | Workaround |
|---|---|---|---|
| 1 | **Stutter when other heavy programs run.** The game uses mostly one processor core. With another heavy program running (for example a local AI model), frame rates dropped from ~120 to ~60 fps and single frames took up to 0.4 s in a test. | Short freezes, uneven driving | Close heavy programs while playing. Settings → GRAPHICS → choose a lower quality (PERFORMANCE or LOW). |
| 2 | **Performance is measured on one computer only** (fast integrated graphics, 12 drivers: about 80–90 fps at 1920×1080 and about 110–130 fps at 1280×720 on the LOW preset). Slower graphics cards and processors were not tested. | Lower frame rates on weaker hardware | Settings → GRAPHICS → PERFORMANCE or LOW. Please tell me your hardware and how it ran. |
| 3 | **Only English.** There is no German or other language option. | — | — |
| 4 | **REDUCED BRIGHT EFFECTS does not dim the track particle effects.** Flash limiting (REDUCED STAGE FLASHES) works. | Bright effects stay bright for light-sensitive players | Use REDUCED STAGE FLASHES and REDUCED MOTION. |
| 5 | **Frostfire Run, last lap:** one or two AI drivers can miss the Hellfire Leap, fall under the road and are put back on track. | AI position jumps in the last lap | None needed; the race finishes normally. |
| 6 | **Pit lane (Thunderforge, Frostfire Run):** the route of AI karts into the first two bays has a sharp bend at the pit wall corner. How it looks in the game was not judged. | May look slightly odd | None. |
| 7 | **Saved Riff Rewind highlights are tied to the exact game version.** After you install a newer build, highlights saved with this one will not load. | Saved highlights are lost on update | Watch or export what you want to keep before updating. |
| 8 | **Music and sound have not been listened through carefully yet.** One known case: the music of Cathedral Circuit ("Into the Cathedral") starts about 16 dB quieter than it ends, so the volume jumps when it repeats after about 3 minutes. | Audio may be uneven | Lower the volume in Settings → AUDIO (for example the QUIET preset). Please report anything that sounds wrong. |
| 9 | **On some laptops the keyboard module appears as a "gamepad without a button map"** and the game shows "No controller mapping". | A notice appears | Ignore it, or use the keyboard only. (Seen on a Framework Laptop 16.) |
| 10 | **Track name:** the third track is called "Cathedral Circuit" in the game; "Into the Cathedral" is the name of its music and of the devlog post. | Names differ between pages | None. |

## Not tested yet (so we do not know)

- Readability of the HUD text over the race picture (a measuring tool reports low contrast for some texts, but it is unreliable over the moving 3D picture and no person has judged it).
- Other Windows versions and hardware, Ubuntu 22.04, other Linux distributions, NVIDIA and Intel graphics.
- Xbox, PlayStation, Nintendo-style controllers, Steam Deck, Bluetooth controllers, hot-plugging while racing on real hardware.
- Resolutions above 1920×1080 (for example 2560×1440), ultrawide screens.
- Long races (7 laps or more) with heavy rain or snow, on all tracks, from start to finish with the final build.
- Two-player co-op on real controllers.
- Listening to the full soundtrack on speakers and headphones.

Last updated: 2026-11-30.
