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

- Razorline Riot V2 (full rebuild of the second Metal track; Iron Chorus untouched). A new 1.9 km, 371-node clockwise lap in seven sections: Riot
  Arena (RIFF RACERS gantry, scaffold stands with a packed crowd, burner pylons), Knife Alley (six rapid direction changes between riot walls), Razor Bridge
  (an 8 m raised steel deck with W-piers and A-frame arches), Core Pit (a roofed tunnel with six telegraphed hanging presses), Catwalk Cut (a narrow raised
  shortcut over the infield, Groove reward `catwalk`), a twin-ramp Riot Kicker on the start straight, Driftwall Ring (three big sweepers along a painted wall) and Riot Finale. 29 new original kit
  modules, a layered flame and a dusk sky with a moon and a gothic skyline. Bot laps (engine): normal 77.95 s, expert 69.47 s, 0 recoveries; pace
  bands, challenges (`dive_deep` now asks for the Catwalk, `breakneck_pace` under 72 s) and `record_layout` 2 follow the new lap, so the old 45 s
  personal bests no longer block NEW BEST. Test tooling: the lap harness notes the reason of a failed route; `presentation.json` items may now
  name a `track` to be loaded by that race collection only.
- Iron Chorus V5 (final polish, validation and freeze; Iron Chorus is the frozen benchmark track for the other four). Chevron boards point into the
  bend (the glyphs were mirrored), every flame stands on a visible burner tower with the layered animated flame (12 baked torch flames and two
  ground jets replaced), the jump monoliths and landing stands stand on the terrain instead of floating, the Speaker Jump plateau has piers, speaker
  towers vary in size and heading, and the blue light at the finale no longer whites out the road. Race code: a kart bumped across a gate plane
  between two steps is now credited (in traffic it used to cost a whole lap; all tracks), and personal-best times are tied to a track layout
  revision (`record_layout`), so the 40 s lap of an old save no longer blocks NEW BEST on the 78 s circuit; additive save fields, no schema change.
  Bot laps are unchanged (normal 78.0 s, expert 63.8 s); 1.39 M triangles, 1015 colliders, 229 of 256 model components.
- Iron Chorus V4 (quality, art, layout and gameplay pass; other tracks untouched). Layout: 1.96 km with a loading spiral that carries the
  guitar bridge 13 m up and over the Amp Canyon exit, the first overpass in the game (`track.crossings`, height-aware `query.nearest`
  and gate crossing; the validator still rejects flat overlaps). Art: fan stands where every fan is a person with head, hair, torso, arms and
  legs in nine poses, a much larger Main Stage with roof truss, burners, skull pedestal and detailed rear, a varied Amp Canyon (guitar amp
  stacks, subwoofer walls with line arrays, PA towers, leaning stacks, gateway gantries), a guitar bridge you can read as a guitar, a forge with
  silos, pipe bridges, ladle crane and conveyor, a backstage with racks, cases, wagons and truss lights, a finish gantry, and layered flames
  (new `flicker` motion) on braced burner towers. Safety: shortcut corridor mouths are sealed, `tests/test_containment.py` proves the road is
  closed, and an off-track watchdog (`game/core/track/offtrack.lua`) puts a lost racer back on the road with no checkpoint credit.
  Bot laps (real Bullet): novice 85.2 s, normal 78.0 s, expert 63.8 s. Challenge calibration (Sound Barrier 70 s, Keep the Groove 23300) follows.
- Iron Chorus rebuilt from scratch as the quality benchmark for the other tracks: a 1.84 km, 344-node ring around the Main
  Stage in seven sections (Festival Arena, Amp Canyon, Guitar Bridge, Steelworks, Backstage, Speaker Jump, Main Stage Finale)
  in bright stylized daylight. New layout with elevation (guitar bridge 9 m, jump plateau 4 m), five deterministic forge presses,
  a slag belt, two walled shortcut corridors (Amp Cut, Backstage Cut with a real crate slalom), a twin-ramp Speaker Jump and 17
  checkpoints; 57 new original Blender kit assets (LED-wall Main Stage, packed stands, light masts, banners, giant guitar, forge
  walls, containers, crates and more), a daylight sky and overlay lighting. Routes `solo_bridge` and `maintenance_corridor`
  became `backstage_cut` and `amp_cut`; Iron Chorus challenges are recalibrated from real-engine bot laps. The legacy Iron Chorus
  layout generator was removed in favour of the generic track spec; the circuit model capacity is 256 and the smoke timeout 600 s.
  Bot laps (not human playtests): see `docs/worlds/iron-chorus.md`.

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
