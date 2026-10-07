# Changelog

Human-written release notes. Versions identify application builds; save schemas
are documented separately. No release has been published by this preparation.

## 0.1.0 — demo candidate (unreleased)

### Added

- Linux-based release packaging for Linux x86_64, Windows x86_64 and HTML5.
- Canonical application/save versions, dev/beta/stable channels and title build label.
- SHA-256 package checksums, release manifest, build reports and size visibility.
- Protected sequential save migrations and bounded migration/recovery backups.
- Release checklist, QA matrix and distribution/updater/CI documentation.
- Garage: KART / PROFILE / COLLECTION tabs, a live 3D kart preview with paint and boost-spark preview, a detail card that says what each
  reward is, how to unlock it (with real progress) and what equipping does, a Fans milestone card, NEW markers, and a Player Card for
  the equipped title and badge. Rewards are cosmetic only. Unlocks are derived from the saved progression; saves stay compatible.
- Results flow: one finish card (FINISH, the place at hero size, Gold / Silver / Bronze trophy, NEW BEST / TROPHY UPGRADED, a crowd line), then three
  pages: RESULTS (with a persistent BEST FINISH line), PERFORMANCE & REWARDS (difficulty, score, rating, Fans, challenges, `NEW BADGE`-style reward
  cards and the one-time NEW TRACK UNLOCKED reveal) and WHAT'S NEXT (NEXT TRACK, RETRY, TRACK SELECT, MAIN MENU).

- Local Co-op lobby ("BUILD YOUR BAND") redesigned around player cards: one state per card (join prompt, NOT READY, a locked-in READY
  with border pulse and check, CONTROLLER DISCONNECTED), a kart silhouette tinted with the equipped Garage paint, driver and kart names,
  P1 cyan / P2 ember identity, a shared status (WAITING FOR PLAYERS / READY UP / BAND READY / CONTROLLER DISCONNECTED) with a CONTINUE chip,
  a CONNECTED DEVICES panel, lobby keycaps, join/ready/leave/band sounds, and a notice when the keyboard cannot join.
- Co-op Mode Select ("YOUR NEXT SET") shows each mode as a card (what it is, how it is structured), a preview of the focused mode (track
  or the five-race tour path with its Bronze/Silver/Gold targets), the band's devices and a short "how co-op counts" strip; a lost
  controller disables the modes and points back to the lobby.

### Changed

- Riff Runner rebuilt as the first premium stylized kart: red/white/black/orange hero design with the `01` hood
  panel, equalizer side graphic, speaker pods, gold dampers, glowing twin exhausts, a crowned bucket seat and an
  octagonal steering wheel, plus its own wider hero wheel (per-kart wheel model and radius). Mika Blaze's seat fit
  was verified across all driving clips. See `docs/riff-runner-premium-rebuild.md`.
- Refined all five kart bodies and seated drivers, shared wheels and trackside figures with
  distinct anime street silhouettes, open cockpits, lower rear wings and music-tech trim.
  Garage paint preserves seats, trim and stripes.

- Co-op lobby: Back from an unassigned device releases a lost slot instead of exiting; Continue is held 0.2 s after the last racer
  readies; an unjoined controller can no longer drive Co-op Select (it may still reclaim a lost slot there); BACK TO LOBBY plays the back
  sound; Back from the co-op Single Race world stage returns to Co-op Select, so joined devices are kept.

- Performance ratings are now Rough Mix / Solid / Electric / Showstopper / Chart Topper, so they no longer share names with the Race Difficulties.
  Saves stay compatible (old stored ratings keep their order).
- The finish coast before results is 1.9 s (was 1.2 s) so the finish card can play in full.
- Garage header shows Fans with thousands separators and `rewards owned / total`; kart colors and trails show a swatch.

- Public channels disable developer boot paths, shortcuts, cheats and debug overlays.
- HTML5 starts music through the browser's first user interaction.

### Known issues

- Real Windows QA, physical controller QA and Ubuntu 22.04 baseline hardware QA
  remain required before claiming public support. See the platform matrix.
- Browser save persistence depends on available storage and a stable hosting origin.
- Firefox audio after reload requires a click inside the game; Enter alone did not
  activate sound in the tested browser.
- Fullscreen coverage on a scaled X11 desktop remains unverified; physical-mode
  activation passed. Other display modes need the maintained platform checks.

Existing demo content: Metal World 1 — Iron Chorus, Razorline Riot, Cathedral of Ash,
Machine Reign and Frostfire Run. This release engineering change does not claim
those existing tracks as newly implemented gameplay.
