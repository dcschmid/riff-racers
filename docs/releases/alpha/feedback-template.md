# Riffcharged Racing Alpha — Feedback template

Player-facing text (English, see decision E-8). The same text ships as `FEEDBACK.txt` in every download; this file is the master for the itch.io page ("How to report a problem") and for triage. **Change both together** (`FEEDBACK.txt` is the file in the repository root).

## Feedback channel

- **Where:** the comments / community section of the itch.io page **https://brimframe.itch.io/riffcharged-racing**.
- **Status: to be checked before release.** The page exists (public, development log, no download yet). Whether comments or the community tab are **enabled** could not be confirmed from outside; the owner must check the itch.io dashboard (Edit game → Community → Comments / Discussion board) and test with a second account. Until then the channel is *planned*, not *reachable*.
- No e-mail address, no contact form and no telemetry are used. Reporting is voluntary and needs no personal data.

## Bug report (copy, fill in what you know)

```
Version:        (title screen, bottom right, e.g. "Alpha v0.1.0-alpha.1+rc.1"; or build-info.txt)
System:         Windows 10/11 or Linux (distribution + version)
Hardware:       graphics card, processor, memory (if known)
Display:        resolution, window or fullscreen
Input:          keyboard / mouse / controller (which)
Track / mode:   Quick Race, World Championship, Career, Co-op / track name
Steps:          1. ...  2. ...  3. ...
Expected:       ...
Actual:         ...
How often:      every time / sometimes / once
Optional:       screenshot, short video, log (read it first and remove anything private)
```

Where to find version and logs: see `FEEDBACK.txt` ("Where are logs and saves"). Version, platform, build ID and commit are also in `build-info.txt` and, on Linux, in the startup log (`startup.*/primary.log` or `startup.*/primary.native/log.txt`, line `RIFF_BUILD …`).

## Five playtest questions

1. **Driving** — Does the kart feel good to steer, drift and boost? What feels off?
2. **Tracks** — Which track did you like best and least, and why?
3. **Opponents** — Do the AI drivers feel fair? Too easy, too hard, too silly?
4. **Audio** — Are music and sound too loud, too quiet, repetitive, or great?
5. **Performance** — Did it run smoothly? Which hardware, and what stuttered?

Answering is optional; a few words are enough.

## Text for the itch.io page (proposal)

> **Found a bug or have an opinion?** Please write it in the comments below. Tell me your version (bottom right of the title screen), your system and what you did before it happened. A template and five optional questions are in `FEEDBACK.txt` inside the download. Riffcharged Racing collects no data; you only share what you write. This is an early alpha: please also read the Known issues.

(Since the Stable Audio ambience beds were replaced on 2026-11-30, no "Powered by Stability AI" notice is needed on the page or in the game.)
