# Demo release checklist

Candidate/version: ____  Channel: ____  Commit/build ID: ____
Tester/date/hardware/browser: ____  Evidence directory: ____

Record PASS/FAIL/UNTESTED in [platform-test-matrix.md](platform-test-matrix.md).
Build success is not gameplay/input/audio QA. Public Windows release requires a
real Windows machine; Wine does not satisfy that gate.

- [ ] Clean committed candidate; canonical game/save versions reviewed.
- [ ] `./scripts/build-release.sh <version> <channel>` completes for all targets.
- [ ] `./tools/defold build`, `smoke`, `input-smoke` succeed after integration changes.
- [ ] Every catalog track starts, finishes and returns to Results; AI finishes.
- [ ] Results/rewards, difficulty, assists, campaign/unlocks and retry behave correctly.
- [ ] Keyboard navigation/driving; Xbox controller; PS controller; disconnect/reconnect.
- [ ] Music/SFX/ambience/UI audible; volume settings persist; web first gesture unlocks audio.
- [ ] Fresh save, populated existing save, restart and application-folder replacement.
- [ ] Migration when relevant: backup, sequential steps, disk/write failure, future schema.
- [ ] Windowed/fullscreen, resize, 1280×720, 1920×1080 and 2560×1440 where supported.
- [ ] Linux extracted ZIP launch outside repository; executable permissions, Vulkan/OpenGL,
      audio libraries, normal graphics drivers; Ubuntu 22.04 baseline test.
- [ ] Real Windows extracted ZIP: launch, Vulkan/OpenGL, controller, audio, save and display.
- [ ] HTML5 over HTTP(S): loader/WASM/chunks, keyboard, audio gesture, browser gamepad,
      save/reload, fullscreen, embedded hosting; Firefox and Chromium minimum.
- [ ] Browser storage denied/private mode has understandable behavior; no crash/data wipe.
- [ ] Stable ignores F1/cheats/direct boot/fixtures even with hostile runtime config flags.
- [ ] Package names/version/channel/build-info correct; ZIP opens; licenses/notices included.
- [ ] SHA-256 verification succeeds; manifest filenames/sizes/hashes match packages.
- [ ] Bob reports and `sizes.json` reviewed for regressions (especially music/textures).
- [ ] Changelog and human release notes reviewed; known issues and save compatibility stated.
- [ ] Matrix/evidence names candidate identity; no physical-device checks inferred from mocks.
- [ ] No secrets/private signing keys/generated packages staged in Git.
- [ ] Developer explicitly approves tag/public upload after all required gates.

Current demo profile: Metal World 1 — Iron Chorus, Razorline Riot, Cathedral of Ash,
Machine Reign, Frostfire Run. The catalog determines the track list/count in tools.
