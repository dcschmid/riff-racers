---
# DRAFT for the separate Astro repository (brimframe.de/devlog/). Not copied there: that repository has its own content store, image pipeline and tests.
# Copy this file to src/content/devlog/riff-racers-first-public-alpha.md, set publish to "published", fill the bracketed values and add the images in the site's own pipeline.
publish: draft
date: '[release date]'
title: The first public Alpha of Riff Racers
author: Daniel Schmid
seoTitle: 'Riff Racers: first public Alpha'
description:
  Riff Racers is now available as a free Alpha for Linux and Windows: what you can play, what I tested, what is
  known to be rough and how to send feedback.
teaser:
  Five tracks, twelve drivers and a full field of AI opponents are in the first public Alpha. It is free,
  unfinished and tested on a small number of machines.
kicker: A free, early build for Linux and Windows, and a list of what is still rough.
tags: [riff-racers, alpha, kart-racing, defold, feedback]
hero: '[hero image id: a real Alpha screenshot from media/shotlist.md]'
sources: ['[sources as the site requires: itch page, alpha docs]']
---

The first public Alpha of Riff Racers (version 0.1.0-alpha.1) is a free download for Linux and Windows. It is an early build. Some things are rough, a few are untested, and I would like to hear what you find.

## What you can play

The Alpha contains the first metal world with five tracks: Iron Chorus, Razorline Riot, Cathedral Circuit, Thunderforge and Frostfire Run. You race against eleven AI drivers, and the field uses the twelve drivers and their karts that I have shown in earlier posts. You can race single races, play the World Championship across all five tracks, or build up My Racing Career with fans, unlocks and trophies.

{{figure:[alpha-media-track-select]|[Caption: the track select of the Alpha build. Use a real capture from media/shotlist.md.]}}

The rest of the game is in the build as well: five difficulty levels, pit stops with tyre choices, rain and snow that change grip, drift boosts and the Groove meter, and Riff Rewind, which keeps the best moments of a race. Two-player local co-op is in, but I have only tried it with virtual controllers so far. The game is English only.

## What I tested, and what I did not

Before the release the build went through 22 full races with a field of twelve across all five tracks, at different difficulties and lap counts. They found a bug I want to mention: in seven-lap races on Thunderforge, two AI karts could stop at the pit wall, get reset after twenty seconds and stop at the same place again, so the race never finished. The route into the first pit bays ran too close to the wall. That is fixed, and a test now checks the pit routes of all five tracks.

I ran the Linux build on Fedora with an AMD Radeon 890M. At 1920×1080 the release build kept real-time pace on a 60 Hz display with a full field; an uncapped test of the development build ran at roughly 80 to 90 frames per second. I tested the Windows build on Windows 11 with an AMD Radeon 780M. Controllers: I tried one 8BitDo Ultimate 2C. Xbox, PlayStation and Steam Deck controllers are untested, and so is any other hardware. I have no minimum specification, because I have only measured the machines above.

## What is still rough

The full list is on the itch.io page. The ones you are most likely to notice:

- The game uses mostly one processor core. When another heavy program runs, the frame rate can drop sharply and single frames can take a long time. Closing other programs or choosing a lower graphics preset in Settings helps.
- Saved Riff Rewind highlights are tied to the exact game version, so they will not load after an update.
- The REDUCED BRIGHT EFFECTS option does not dim the particle effects on the tracks. Flash limiting works.
- On Frostfire Run, one or two AI drivers can miss the Hellfire Leap in the last lap, fall under the road and be put back on track.

## How to send feedback

The easiest way is a comment on the itch.io page. Please include the version (bottom right of the title screen, and at the top of Settings and Credits), your system, what you did and what happened. The download contains a file called `FEEDBACK.txt` with a short template and five optional questions: how the kart feels, which track you liked most and least, whether the AI drivers feel fair, how the music and sound are, and how the game ran on your computer. The game collects no data and makes no network connections, so anything I learn comes from what you write.

## How AI was used

**[The owner confirms every line; it must match the AI disclosure on the itch.io page.]** The soundtrack was generated locally with the music model ACE-Step 1.5. One interface illustration was generated with an image model. The 3D models were built in Blender with the help of an AI assistant, and the game code was written with AI coding assistants. Design, direction, selection and testing are mine.

## What comes next

**[The owner writes this section. Facts that exist today: feedback will be read first, bugs that stop a race or lose data come before anything else, and the next Alpha build will be packaged and checked again before it is uploaded. No dates and no feature promises are in the records, so none are made here.]**
