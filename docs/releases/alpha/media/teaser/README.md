# ALPHA-09 teaser (44.6 s)

**Status: made, not published.** The video files are **not in Git** (65 MB each); they are at `build/alpha09/teaser/` (ignored) and have to be kept or re-made with `make_teaser.py`.

| File | Size | SHA-256 |
|---|---:|---|
| `riff-racers-alpha-teaser.mp4` (with the game's own sound) | 65 667 663 B | `df2e4b3ea04f794fa204e95536fa0ecbde3c4c6d01fe5cf805df8f20deca2fe7` |
| `riff-racers-alpha-teaser-silent.mp4` (same picture, no sound) | 64 687 190 B | `73d07c84c90f1cb7aebc31b3ed43433c58132cb84ad01971effa33328610e510` |
| `poster.jpg` (frame at 17 s, in this folder) | | `5a75c56eeb354bc8195e38a1c6d08181b34a641c9576b24963ecc34f08071dd5` |

1920×1080, 60 fps, H.264 (OpenH264, 14 Mbit/s), AAC 192 kb/s, loudness about −16.8 LUFS, true peak −1.2 dBFS.

## Content

3.5 s title card (logo, "PUBLIC ALPHA", "Free early build for Linux and Windows") → six real gameplay clips of 6.5 s each (Iron Chorus, Razorline Riot, Cathedral Circuit, Thunderforge, Frostfire Run, Iron Chorus) with the track name at the top and "ALPHA FOOTAGE / EARLY BUILD" at the bottom → 4.5 s end card ("Free Alpha for Linux and Windows", "BrimFrame"). 0.35 s cross-fades. **No URL is on the end card**: the owner confirms the link first; then `make_teaser.py --url <text>` renders a version with it.

## What is real

- **Footage:** real in-game recordings of the game running on the Radeon 890M (GStreamer capture of the compositor's PipeWire stream, 1920×1080, 60 fps). The development engine drives with the game's AI in the player's kart (`--autoplay`), because the release engine cannot play itself and a fresh profile has only Iron Chorus unlocked. The HUD, tracks, karts, weather, effects and sound are the game's own; no developer overlay; no rendered or edited scenes; no concept art.
- **Sound:** the game's own audio of each recording (soundtrack, engines, ambience, crowd), captured through OpenAL's wave file, aligned to the picture by the two start times, cross-faded and normalised. **Nothing was played over speakers.**
- **Rights and approval:** every sound in the footage is part of the Alpha's audio. The licence rows of that audio are CLEAR except 10 REVIEW sounds that the owner approved on 2026-11-30; the five replaced ambience loops were listened to and approved by the owner. **The soundtrack as a whole has not been approved by ear** (hearing A-20/A-21 stays open). **Owner decision 2026-11-30: the teaser is used with sound** (`riff-racers-alpha-teaser.mp4`); the silent copy stays as a spare. No third-party music or sound was added.
- **Fonts and logo:** Lato Bold (OFL-1.1, in the game); the Riff Racers logo (owner-supplied artwork).

## Not done

No music bed from another source, no voice-over, no cinematic (Sprint 12 is not pulled forward), no clip from the Windows build.
