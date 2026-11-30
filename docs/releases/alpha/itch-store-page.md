# Riff Racers Alpha — itch.io store page (draft)

**Status: DRAFT. Nothing has been published or uploaded.** English only (decision E-8). Text in **[brackets]** needs the owner's decision or a check in the itch.io dashboard before publishing. Every statement is backed by the Alpha scope and the test evidence (`scope-matrix.md`, `known-issues.md`, `ALPHA-05` performance report, `ALPHA-06` bundle tests). The file names, sizes and checksums are those of the **current candidate** (commit `dcc468cd`, `0.1.0-alpha.1+rc.1`) and **must be refreshed after the final rebuild**.

## Page fields (see `itch-metadata-checklist.md` for the click path)

| Field | Proposal |
|---|---|
| **Title** | **`Riff Racers`** *(owner decision 2026-11-30: keep the title; the Alpha is marked in the first line of the description, the version line and the release status "In development"; the title stays valid for the full version)* |
| **Short description / tagline** (90 characters) | `A fast arcade kart racer built around heavy music. Early free Alpha for Linux and Windows.` |
| **Release status** | In development |
| **Pricing** | No payments (free). Voluntary payments only after an explicit owner decision |
| **Genre** | Racing |
| **Tags** | Racing, Arcade, Music, 3D, Low-poly, Singleplayer, Local multiplayer, Indie *(each is true; see the checklist)* |

## Images and video (real Alpha captures, `media/`)

- **Cover:** `media/cover-630x500.jpg`, a 630×500 crop of the real Razorline Riot picture (no text added; check the size the dashboard asks for).
- **Screenshots, in this order** (alt text and captions are in `media/shots.json`): `gameplay-razorline-riot-bridge`, `gameplay-iron-chorus-start-grid`, `gameplay-frostfire-run-ice-tunnel`, `gameplay-thunderforge-rain`, `gameplay-cathedral-circuit-moon`, `gameplay-release-driving`, `ui-pre-race-grid`, `ui-driver-select`, `ui-championship-hub`, `ui-podium`, `gameplay-riff-rewind-replay`, `ui-racing-career`. All from `media/screenshots/`.
- **Teaser:** `build/alpha09/teaser/riff-racers-alpha-teaser.mp4` (44.6 s, with the game's sound; owner decision 2026-11-30); upload it to a video host the owner chooses and add the link only after confirming it. Details: `media/teaser/README.md`.
- No concept art, no key art and no render is presented as gameplay.

## Description (paste into the page)

**Riff Racers is a fast arcade racing game built around speed, heavy music and tracks with their own personality.**

> **Public Alpha (v0.1.0-alpha.1).** This is an early, unfinished test build, not the finished game. Expect rough edges. Please play it, break it and tell me what you think.
>
> **This Alpha is a free demo of Riff Racers.** **[Optional second sentence, owner decides: "A full version is planned and will be paid." Leave it out until the price and the plan are decided.]**

### What is in this Alpha

- **Five tracks** in the first metal world: Iron Chorus, Razorline Riot, Cathedral Circuit, Thunderforge and Frostfire Run, each with its own look, hazards, shortcuts and music.
- **Twelve drivers, each with their own kart**, racing in a full field of 12.
- **Single races, a World Championship, and My Racing Career** (fans, unlocks, trophies).
- **Five difficulty levels** for the AI opponents, with rivalries that remember who bumped whom.
- **Pit stops and tyre strategy**, with changing weather (rain, snow) that affects grip.
- **Drift boost, ramps and shortcuts.** Drifts, ramp landings and clean shortcuts fill the Groove meter; spend it on Amplify for a short extra boost.
- **Riff Rewind:** replay and keep the best moments of a race.
- **Local two-player co-op** (tested with virtual controllers only).
- **Accessibility options:** reduced motion, reduced flashes, brightness and audio settings.
- English only. Keyboard, mouse (menus) and controller are supported; keyboard is the tested way to play.

### How to play

| Action | Keyboard | Controller |
|---|---|---|
| Accelerate / brake | W / S or Up / Down | triggers |
| Steer | A / D or Left / Right | left stick |
| Drift | Space | see Settings → CONTROLS |
| Pit stop request | T | see Settings → CONTROLS |
| Restart / recover | R / Backspace | see Settings → CONTROLS |
| Menus | arrows or WASD, Enter, Esc | D-pad, A, B |

Everything can be changed in **Settings → CONTROLS**.

### Downloads and installing

- **Linux (64-bit):** download the Linux ZIP, extract it completely, open a terminal in the `RiffRacers` folder and run `./riff-racers`. Ubuntu 22.04 or newer is the target; you need working graphics drivers.
- **Windows (64-bit):** download the Windows ZIP, extract it completely (do not run it from inside the ZIP) and start `RiffRacers.exe`. The file is not code-signed, so Windows may show a warning. The Windows build was tested by the developer on Windows 11 with AMD Radeon 780M integrated graphics. **[Repeat the test on the final build.]**
- **Your save:** saves live outside the game folder, so a new download or the itch app can replace the game without touching them. If the game cannot read or must not overwrite a save (damaged file, or a save from a newer version), it says PROFILE PROTECTED, leaves your files untouched and offers RESTORE BACKUP for a damaged one; see the install notes.
- **Update notice:** the game asks itch.io once at start whether a newer version exists and shows a small notice in the main menu (nothing is downloaded automatically; no account, no ID; itch.io sees your IP address as for any download). Switch it off in Settings → Gameplay → UPDATE CHECK.
- Saved games and settings are stored outside the game folder, so you can replace the folder with a newer build. `FEEDBACK.txt` inside the download tells you where logs and saves are.

### If it does not start

- **Linux, message "could not access a hardware-accelerated graphics driver":** install or update your graphics driver. You can try `./riff-racers --backend=opengl` for the OpenGL path. The game needs an X11 or XWayland session (it was tested through XWayland).
- **Linux, "permission denied":** the file must be executable: `chmod +x riff-racers RIFFRACERS.x86_64` (extracting with the system archive tool keeps this).
- **Windows, warning when starting:** the file is not code-signed; choose "More info" and then "Run anyway" only if you trust the download. Update your graphics driver if the window stays black.
- **Windows, `log.txt`** next to `RiffRacers.exe` shows what the game did (rewritten at every start); copy it right after a problem.

### Tested systems

- **Linux:** Fedora 44, AMD Ryzen AI 9 HX 370 with Radeon 890M integrated graphics. In an 80-second test of the release build at 1920×1080 with a full field of 12 the game kept real-time pace on a 60 Hz display (no slow-down). Uncapped tests of the development build reached about 80–90 fps at 1920×1080 and about 110–130 fps at 1280×720 on the LOW quality preset.
- **Windows:** tested by the developer on a real Windows 11 PC with AMD Radeon 780M integrated graphics; other Windows versions and hardware are untested.
- **Controllers:** one 8BitDo Ultimate 2C (USB, Linux). Xbox, PlayStation, Steam Deck and Bluetooth controllers are untested.
- No minimum specification has been measured. Slower graphics cards, processors and other operating systems are untested.

### Known issues

*(paste the table from `known-issues.md`; keep it identical)*

### Feedback

Please write in the **comments** below: your version (bottom right of the title screen, or at the top of Settings and Credits), your system, what you did and what happened. A template and five optional questions are in `FEEDBACK.txt` inside the download. **[Check that comments or the discussion board are enabled on this page.]**

The five questions: How does the kart feel? Which track did you like best or least? Are the AI drivers fair? How are music and sound? How did it run on your computer?

### How AI was used

*(the owner confirms every line; this matches the "Generative AI disclosure" fields on the page, see `itch-metadata-checklist.md` §4)*

- **Music:** the soundtrack was generated locally with the music model ACE-Step 1.5 (MIT licence).
- **Graphics:** one UI illustration (the career key art) was generated with an image model; the 3D models and animations were built in Blender from reference artwork with the help of an AI assistant. **[The files also contain two unused character cut-outs made from AI-generated concept art; mention them or remove them.]**
- **Code:** the game code and tools were written with AI coding assistants.
- Sound effects come from CC0 recordings and own synthesis; design, direction, selection and testing are mine.

### Terms

Free to play for the Alpha. © 2026 BrimFrame, all rights reserved: please do not redistribute or modify the game. Third-party components keep their own licences (see `THIRD_PARTY_NOTICES.txt` in the download).

### Credits

Riff Racers is made by BrimFrame (Daniel Schmid) with Defold and Blender. Full credits are in the game (Settings → CREDITS).
