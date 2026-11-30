# ALPHA-08 — itch.io metadata checklist and hand-off

Status: **hand-off, nothing prepared on itch.io.** There is **no authorised access** to the itch.io dashboard (no credentials, no butler login; none were used or requested). The page `https://brimframe.itch.io/riff-racers` already exists and is **public** (title "Riff Racers by BrimFrame", development log, "Currently in development", tag Free, no download); a read-only look at it on 2026-11-30 found no download and no visible comments section. **No draft or restricted page exists, so there is no draft link.** Text for the fields: [itch-store-page.md](itch-store-page.md). Install notes: [install-notes.md](install-notes.md).

## 1. Click path (owner, in the itch.io dashboard)

1. Dashboard → **Riff Racers** → **Edit game**.
2. Fill the fields of §2 from `itch-store-page.md` (do **not** click Save & view page as public until step 9).
3. **Uploads** (§3): add the two ZIPs **only at release approval**; an upload on a public page is visible at once. To stage safely either (a) create a separate **draft or restricted** test project for the Alpha and copy it over later, or (b) set this page's **Visibility** to *Restricted* only if hiding the development log for a while is acceptable. *(Which of these options the dashboard offers could not be checked without access.)*
4. **Generative AI disclosure** (§4).
5. **Community:** enable **Comments** (or the discussion board) and test with a second account.
6. Upload **cover image and screenshots** (§6, blocked on ALPHA-09).
7. Read the page once as a visitor (use *View page* as draft/restricted).
8. Check §7 (pre-publication list) with every item ticked.
9. Change visibility to **Public** only after the owner's explicit GO.

## 2. Field table

| Field | Value (proposal) | Evidence / note | Check |
|---|---|---|---|
| Title | **`Riff Racers`** (unchanged) | **owner decision 2026-11-30:** keep the title; the Alpha is marked in the first line, version line and release status; URL unchanged | done |
| Project URL | keep `https://brimframe.itch.io/riff-racers` | existing page; a URL change breaks the devlog links | owner |
| Short description (90 chars) | `A fast arcade kart racer built around heavy music. Early free Alpha for Linux and Windows.` | **[drop "and Windows" if the Windows download is withheld]** | owner |
| Classification | Games | | owner |
| Kind of project | Downloadable | | owner |
| Release status | **In development** | the page already says so | owner |
| Pricing | **No payments** (free) | **decided by the owner 2026-11-30: the Alpha/demo is free; payment comes later** (for the full version, separate decision; the later paid version is a new decision and needs its own page text and terms). itch treats any price as a minimum and offers donations on free projects: leave donations off | owner confirms the setting in the dashboard |
| Genre | Racing | existing page is already under Racing | owner |
| Tags (up to 10) | Racing, Arcade, Music, 3D, Low-poly, Singleplayer, Local multiplayer, Indie | see §5 | owner |
| Custom noun | *(leave empty: "game")* | | owner |
| Languages | **English only** | E-8; itch asks not to tick languages the game does not have | owner |
| Inputs | Keyboard, Mouse (menus), Gamepad *(one tested)* | scope matrix: keyboard READY, controller LIMITED | owner |
| Accessibility / content notes | reduced motion and flash options exist; **[mention]** | `scope-matrix.md` | owner |
| Community | Comments | **owner states 2026-11-30: comments are switched on** (not checked by me; no access) | owner |
| AI disclosure | see §4 | **owner states 2026-11-30: all AI disclosure fields are filled in** (the answers were not shown to me; keep the page text "How AI was used" identical to the form) | owner |
| Links | only `https://brimframe.itch.io/riff-racers`; **[optional]** the studio site `https://riff-racers.brimframe.de` (from the website configuration, **live state not checked**) | no invented links | owner |

## 3. Uploads and manifest

Current candidate, from `manifests/release.json` (commit `dcc468cd`, `0.1.0-alpha.1+rc.1`, channel `beta`, distribution `itch`). **Refresh after the final rebuild.**

| itch.io platform flag | File (from the manifest) | Bytes | SHA-256 | butler channel (dry run) |
|---|---|---:|---|---|
| Linux | `RiffRacers-Alpha-v0.1.0-alpha.1-beta-Linux-x86_64.zip` | 148 098 489 | `49e35056a3b8d021c948f82e4d2856c4a4d0af6029800121256a1da843d763cb` | `$ITCH_TARGET:linux-beta` |
| Windows | `RiffRacers-Alpha-v0.1.0-alpha.1-beta-Windows-x86_64.zip` | 141 765 453 | `3196a3897c48f18d4217875936cbef76ea1e08a3f2d85061337e57754115214d` | `$ITCH_TARGET:windows-beta` |

- **Dry run (executed 2026-11-30, nothing uploaded; from ALPHA-12 on the script pushes folders to channels `windows`/`linux`, see [itch-deploy-runbook.md](itch-deploy-runbook.md)):** `./scripts/publish-itch.sh 0.1.0-alpha.1 beta` printed exactly the two `butler push … --userversion 0.1.0-alpha.1` commands above; the tool refuses packages whose checksum or size differs from the manifest and builds that are not `--distribution itch`. Publishing needs `ITCH_TARGET=<owner>/riff-racers`, `butler` and an explicit `--publish`; **not done**.
- Mark the Linux file for **Linux only** and the Windows file for **Windows only**; the channel names make itch detect the platform, check the flags after upload. No macOS, no web, no launcher in these ZIPs (E-4).
- The file names carry both "alpha" and "beta" (decision E-10); shorten only together with the manifest and `packaging.py`.
- **Windows file:** the real-Windows test was accepted by the owner on 2026-11-30 (details not recorded); repeat it on the final build. Tested on **Windows 11, AMD Radeon 780M iGPU** (owner, 2026-11-30); the page names this system.

## 4. Generative AI disclosure (itch.io "Generative AI disclosure")

itch.io asks to tag projects that contain materials produced by generative AI (fields: Graphics, Sound, Text & Dialog, Code) and states that the tag follows from the disclosure form (<https://itch.io/docs/creators/quality-guidelines>, announcement <https://itch.io/t/4309690/generative-ai-disclosure-tagging>). The announcement's own answer on code: if code from a language model is inserted into the project, the project contains content from generative AI. Traditional game AI, procedural generation and dynamic music are **not** generative AI in this sense (the AI opponents, weather and Groove system need no disclosure).

| Category | Answer | Verified basis |
|---|---|---|
| **Sound** | **Yes** | the soundtrack (21 music files) was generated with ACE-Step 1.5 (`registry`, `rights-inventory.md` L20). The five ambience loops formerly generated with Stable Audio were replaced (CC0 recordings plus own synthesis) |
| **Graphics** | **Yes** | the career key art `assets/processed/ui/metal-career-banner.png` was generated with the image model MOSS (`metal-career-banner.json`, Local Image AI Service); reference and concept art used during modelling is AI-generated, and **two unused cut-outs of such concept art are in the files** (`presentation/concept/imani_reed*.png`); the 3D models were built in Blender with an AI assistant driving the Blender MCP from reference artwork (`docs/3d-asset-pipeline.md`) |
| **Text & Dialog** | **[owner]** | the in-game texts and this page are written for the project; whether AI assisted the writing is the owner's to state. If any text was drafted with an AI assistant, answer Yes |
| **Code** | **Yes** | the repository is developed with AI coding assistants (`CLAUDE.md`, `AGENTS.md`, commit trailers) |

The honest short statement for the page is in the "How AI was used" section of the draft. The owner confirms every line; the **logo** is user-supplied artwork whose origin I do not know (`assets/licenses/RIFF-LOGO.txt`): if it is AI-generated, it belongs under Graphics as well (already "Yes").

## 5. Tags: what is true

| Tag | True because | Evidence |
|---|---|---|
| Racing, Arcade | arcade kart racing, simplified handling | game design, README |
| Music | the soundtrack and the Groove/Remix system drive the game | design, `credits` |
| 3D | 3D tracks, karts and drivers | assets |
| Low-poly | stylised low-poly models (art direction "Premium Stylized Low-Poly") | `docs/art-style.md` |
| Singleplayer | single races, championship, career | scope matrix |
| Local multiplayer | two-player local co-op exists (**tested with virtual controllers only**, scope row LIMITED) | `scope-matrix.md`; drop the tag if the owner prefers to wait for a real two-controller test |
| Indie | solo studio BrimFrame | itch page text |

Not proposed (no basis): Multiplayer (online), Controller-exclusive; Anime and Heavy Metal only if the owner judges that visitors will find them true (the art-style document says "Anime Racing", the music of Metal World 1 is metal). itch.io prohibits unrelated tags to gain visibility.

## 6. Images (ALPHA-09 delivered them; the owner chooses)

Real Alpha captures are in [media/](media/): 39 JPEGs (`media/screenshots/`, list and alt texts in `media/shots.json`, coverage in `media/shotlist.md`), a cover crop `media/cover-630x500.jpg` and a 44.6 s teaser (not in Git, `media/teaser/README.md`). Order and cover are proposed in `itch-store-page.md`. Rules: only real Alpha captures; the career key art is an AI illustration and is **not** used; no concept art as gameplay. The pictures of four tracks and of the finish flow come from the development engine of the same content (stated in `shotlist.md`); take the settings and credits pictures again from the final build (they show the version line from A7-04).

## 7. Pre-publication list (the owner checks and ticks)

- [ ] **Payment setting** is "No payments" (owner decision 2026-11-30: free now, payment later for the full version); no voluntary-payment option is switched on.
- [ ] **Windows file:** real-Windows test on the **final** build done; page names Windows 11 + AMD Radeon 780M (or whatever the final test used).
- [ ] **Labels:** Alpha / In development / "unfinished" visible in the first screen of text.
- [x] **AI disclosure** form filled in by the owner (2026-11-30); [ ] the "How AI was used" text on the page matches the form.
- [x] **Comments enabled** (owner, 2026-11-30); [ ] tested with a second account.
- [ ] **File names, sizes and SHA-256** on the page equal the final manifest (after the final rebuild).
- [ ] **Known issues** on the page equal `known-issues.md`.
- [ ] **Terms** line ("all rights reserved") matches `LICENSE.txt` in the download.
- [ ] **Tags** are all true (§5); languages: English only.
- [x] **Images** are real Alpha captures from ALPHA-09 (delivered); [ ] the owner picks cover, order and teaser.
- [ ] **Rights:** the remaining REVIEW sounds (10) and the two concept cut-outs are decided; no notice about Stability AI is needed any more.
- [ ] **Controller wording** is "tested with an 8BitDo Ultimate 2C on Linux", nothing broader.
- [ ] No claim of performance beyond `performance-report.md`.
- [ ] Final rebuild on the final commit done and the bundles re-verified (`docs/releases.md`, "Alpha builds").
- [ ] **GO from the owner** before the visibility is set to Public or `butler push --publish` is run.
