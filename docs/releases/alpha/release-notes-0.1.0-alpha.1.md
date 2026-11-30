## Riff Racers 0.1.0-alpha.1 — Public Alpha

**A fast arcade racer built around speed, heavy music and tracks with their own personality.** This is the first public build: early, unfinished and **free**. Expect rough edges, and please tell us what breaks.

**Play it:** https://brimframe.itch.io/riff-racers  ·  Linux and Windows (64-bit), English only.

### What is in this Alpha

- **Five tracks** in the first metal world: Iron Chorus, Razorline Riot, Cathedral Circuit, Thunderforge and Frostfire Run, each with its own look, hazards, shortcuts and music.
- **Twelve drivers, each with their own kart**, racing in a full field of 12, with **five AI difficulty levels** and rivalries that remember who bumped whom.
- **Single races, a World Championship and My Racing Career** (fans, unlocks, trophies).
- **Pit stops and tyre strategy** with changing weather (rain, snow) that affects grip.
- **Drift boost, ramps and shortcuts**: the Groove meter fills from drifts, ramp landings and clean shortcuts; spend it on Amplify.
- **Riff Rewind**: replay and keep the best moments of a race.
- **Local two-player co-op** (tested with virtual controllers only).
- **Accessibility options**: reduced motion, reduced flashes, brightness and audio settings.

### New in this build (since the internal builds)

- **Update notice** (itch.io download): the game asks itch.io once at start whether a newer version exists and shows a small main-menu notice. Nothing is downloaded automatically, no account or ID is sent, and it can be switched off in *Settings → Gameplay → UPDATE CHECK*.
- **Save safety**: a save the game must not overwrite (damaged file or one from a newer version) is announced in the main menu as *PROFILE PROTECTED*; Settings offers **RESTORE BACKUP** and **NEW PROFILE**, which keeps your old files.
- Fixed an AI respawn loop in the Thunderforge pit lane; the five ambience loops were replaced with CC0-based audio.

### Downloads

| File | Platform | SHA-256 |
|---|---|---|
| `RiffRacers-Alpha-v0.1.0-alpha.1-beta-Linux-x86_64.zip` | Linux (Ubuntu 22.04 or newer is the target) | `6f9d623feddf53a769fd4aa6dfe7b29d273da89e1dfb9887673c2c422e9ec7a3` |
| `RiffRacers-Alpha-v0.1.0-alpha.1-beta-Windows-x86_64.zip` | Windows 64-bit (not code-signed: Windows may show a warning) | `ab3994030c34096750b69f4fbda6d5a5699e15a070ae48a0f168935cce03ade8` |

Extract the ZIP completely and run `./riff-racers` (Linux) or `RiffRacers.exe` (Windows). Saves live outside the game folder, so a newer download can replace the game without touching them.

### Tested on

- **Linux:** Fedora 44, AMD Ryzen AI 9 HX 370 with Radeon 890M integrated graphics (real-time pace at 1920×1080 with a full field of 12 on a 60 Hz display).
- **Windows:** the developer's Windows 11 PC with AMD Radeon 780M integrated graphics; other versions and hardware are untested.
- **Controllers:** one 8BitDo Ultimate 2C (USB, Linux). Keyboard is the tested way to play; Xbox, PlayStation, Steam Deck and Bluetooth controllers are untested.
- No minimum specification has been measured; slower graphics cards and other systems are untested.

### Known issues

The full list with workarounds is in [known-issues](docs/releases/alpha/known-issues.md). The ones you are most likely to notice: stutter while other heavy programs run; performance measured on one computer only; English only; *REDUCED BRIGHT EFFECTS* does not dim the track particles; saved Riff Rewind highlights do not carry over to the next Alpha; the music of Cathedral Circuit starts quieter than it ends; music and sound have not been listened through carefully yet.

### Feedback

Write in the comments on the itch.io page: your version (bottom right of the title screen, or at the top of Settings and Credits), your system, what you did and what happened. `FEEDBACK.txt` in the download has a template and five optional questions.

### How AI was used

- **Music:** generated locally with the music model ACE-Step 1.5 (MIT licence).
- **Graphics:** one UI illustration (the career key art) was generated with an image model; the 3D models and animations were built in Blender from reference artwork with the help of an AI assistant.
- **Code:** the game code and tools were written with AI coding assistants.
- Sound effects come from CC0 recordings and own synthesis; design, direction, selection and testing are the developer's.

### Terms

Free to play for the Alpha. © 2026 BrimFrame, all rights reserved: please do not redistribute or modify the game. Third-party components keep their own licences (see `THIRD_PARTY_NOTICES.txt` in the download).

**Verify your download:** `sha256sum <file>` (Linux) or `Get-FileHash <file> -Algorithm SHA256` (Windows PowerShell). itch.io may repackage the ZIP; the files inside are what counts (`tools/release/verify_download.py` checks them).
