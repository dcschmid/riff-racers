# Task Report: G05 — Lighting/Audio/VFX-Integrationsvertrag

**Worktree/Branch:** `~/dev/github/riff-racers`, `0.3.0-alpha.1`  
**Start/End:** 2026-12-07  
**Status:** `PASS`; die Beobachtung an den fallenden Steinen ist im Nachtrag (Abschnitt 6) behoben  
**Baseline commit:** `6c1dfd1faaa9d049ea54145fb17848833f27c064`  
**Final commit:** `7cd5974ba4ebfb6b744e1f0e7f41ed5948a75925` (Vertrag), `24873b852b5046ed91bf9fd6aa773bac8be8033e` (Steinschlag-Lampen); nach `origin` gepusht, kein Pull Request

## 1. Ist-Zustand und Beleg
| Bereich (Herkunft) | Besitzer im Repo | Daten je Strecke |
|---|---|---|
| Licht (Rendering 2.0), nur Shader-Pools | `game/render/lighting.lua`, `shadow.lua` | `lighting.lua`/`overlay.lua`, `light_pools` |
| Szene, Warnoptik, Publikum (Sprint 3) | `game/core/environment/life.lua` | `life.json` |
| Partikel (Sprint 3) | `environment/fx.lua`, `life.lua`, `racers/start_fx.lua` | `game/content/foundation/vfx.json` |
| Barrierefreiheit (Sprint 3) | `environment/comfort.lua` | – |
| Ton und Stimmen (Sprint 4) | `game/core/audio/service.lua`, `voices.lua` | `game/content/audio` |
| Atmo und Hazard-Töne (Sprint 4) | `game/core/audio/ambience.lua` | `content/audio/worlds/<strecke>.lua` |
| Takt | `audio/clock.lua`, `audio/presentation.lua` | `world.music` (BPM, Abschnitte) |

- Der „Beat“ ist die Renn-Uhr mal BPM. Kein Spiel- oder Grafikcode liest die Tonwiedergabe (nur zwei Entwicklungsproben).
- Der Takt steuert Licht, Emissive, Publikum, HUD-Puls und als einzige Spielmechanik die Boost-Spuren (`gimmicks.lua`).
- Musikstimmung ändert die Helligkeit leuchtender Warnlampen, nicht ob und wann sie leuchten.
- **Sprint 14/15/17:** Im Paket nur als Themen genannt (Tag/Nacht, Renntag-Atmosphäre, adaptive Musik; `00_MASTER_AGENT_PROMPT.md`, `ART_DIRECTION/01`). Im Repo keine Spezifikation: Schnittstellen `UNKNOWN`.

## 2. Genaue Änderungen
| Datei | Inhalt | SHA-256 (Anfang) |
|---|---|---|
| `docs/av-contract.md` (neu) | der Vertrag | `699944d18b15418f` |
| `tests/test_av_contract.py` (neu) | Besitzerlisten für Ton, Rückkanal, Partikel, Takt, Lichtrig; keine Engine-Lichter | `394d334a9523ac5d` |
| `tests/hazard_contract.lua` | jede Warnung gleich bei leiser und lauter Musik; Lampe hell ≥ 4× dunkel | `aa6b71c36217403b` |
| `tools/validation/warning_shots.py` (neu) | Nachtaufnahmen Ruhe/Warnung mit Messwert | `8091ecba35bbd48a` |
| `docs/validation.md` | eine Zeile zum Hazard-Vertrag | `a8925d0c89467084` |

Kein Spielcode, keine Strecke, kein Asset, kein `game.project`, keine neue Musiksynchronisation. Kein Blender-Aufruf.

**Regel für Sprint-6-Deko:** vorhandene Datenschalter (`bpm_sync`, Licht `music={energy,pulse}`) sind erlaubt; neuer Code, der Takt, Abschnitte oder Ton liest, nicht.

## 3. Tests (nie erfinden)
| Test | Input → Expected → Actual | Ergebnis |
|---|---|---|
| Warnung unabhängig von Musik | 60 BPM/leise gegen 190 BPM/Remix → identische Lampen, Schatten, Bewegung → identisch, alle 35 Hazards | PASS (227 Prüfungen) |
| Gegenprobe | Lampe im Speicher an die Musik gekoppelt → Test meldet es → „warning follows the music“ | PASS (`g05-negative.lua`) |
| Lampenkontrast | lauteste Energie aller Strecken → ≥ 4× → 4,4× | PASS |
| Keine doppelte Logik | Aufrufer je Bereich → genau die Besitzerliste → so | PASS (3 Tests) |
| Gegenprobe | zweite Datei mit `sound.play` → gefunden, Kommentar nicht → so | PASS |
| Volle Prüfung / Build | `./tools/validate`, `./tools/defold build` | PASS: 518 Lua-Dateien, 1540 Python-Tests; Build Exit 0 |
| Nachtlesbarkeit | 14 Warnaufbauten, 1280×720, Xvfb, Ruhe/Warnung aus etwa 30 m | siehe unten (`sheet.png`) |
| 1280×800, 12 Karts, fahrendes Rennen, Ton in der Engine | – | `NOT_RUN` |
| Smoke | – | `NOT_RUN` (kein Spielcode geändert) |

### Nachtlesbarkeit: geänderte Pixel im Fenster des Warnobjekts (Helligkeit um mehr als 32/255)
| Strecke | Hazard | Warnobjekt | Pixel |
|---|---|---|---|
| Iron Chorus | forge_press_a1 | gate-lamp | 4886 |
| Iron Chorus | stage_jet_1 | iron-beacon | 6688 |
| Iron Chorus | canyon_lift_1 | iron-beacon | 2752 |
| Razorline | core_press_a1 | gate-lamp | 3336 |
| Razorline | alley_jet_1 | razor-beacon | 1788 |
| Cathedral | ruin_fall_1 | cath-rubble-shadow | 306 |
| Cathedral | gargoyle_1 | cath-beacon-lamp | 3279 |
| Thunderforge | arc_climb | tf-beacon | 2872 |
| Thunderforge | rockfall_1 | tf-beacon | 7142 |
| Thunderforge | steam_vent_1 | tf-beacon | 3748 |
| Thunderforge | hammer_1 | tf-beacon | 3795 |
| Frostfire | ice_fall_1 | ff-beacon-lamp | 5732 |
| Frostfire | lava_vent_1 | ff-beacon-lamp | 4063 |
| Frostfire | steam_vent_1 | ff-beacon-lamp | 4375 |

Alle 13 Lampen-Aufbauten schalten auf dem Bogen klar sichtbar um. Die Zahlen sind ein Unterschiedsmaß, keine Note; Fenstergrößen variieren. Iron Chorus ist taghell, die anderen vier sind Nachtstrecken. Das Glockenpendel hat keine Warnstufe und ist nicht dabei. Ein erster Durchlauf war für Thunderforge falsch (die Kamera fuhr mit dem auf einem Boost anrollenden Kart); das Werkzeug stellt sie jetzt fest auf, alle Aufnahmen sind neu.

## 4. Regressions-/Release-Schutz
- Unverändert: KI, Rivalitäten, Physik, Audio, Licht, `game.project`.
- FPS/Tris/Drawcalls: nicht betroffen, nicht gemessen.
- Rollback: neue Dateien löschen, `tests/hazard_contract.lua` und `docs/validation.md` zurücksetzen.

## 5. Offene Punkte und Entscheidung
- **Beobachtung:** `ruin_fall_1/2` (Cathedral) sind die einzigen Warnaufbauten ohne Lampe. Der Bodenschatten ist sichtbar, ändert aber nur rund 300 Pixel (Lampen 1800–7100). Dazu wackelt der Stein oben, außerhalb des gemessenen Fensters. Empfehlung: Warnpfosten wie an den Wasserspeiern. Nicht gebaut.
- Akzeptanzkriterien: keine doppelte Audio-/VFX-Logik JA (Aufrufer-Prüfung); Warnsystem unabhängig von Musik JA; Nachtlesbarkeit JA für die Lampen, Bewertung des Schattens offen.
- Folgetask (nur Empfehlung): Lampe an den fallenden Steinen. G06 nicht begonnen.

## 6. Nachtrag 2026-12-07: Warnpfosten an den fallenden Steinen
Der Inhaber hat die Empfehlung aus Abschnitt 5 beauftragt.

- Je ein Warnpfosten vor `ruin_fall_1` und `ruin_fall_2`, gleiche Bauart wie an den Wasserspeiern (`cath-beacon-lamp`, 8 m vor der Trefferfläche). Er leuchtet während Warnung und Fall; Schatten und wackelnder Stein bleiben.
- `tools/asset_import/tracks/cathedral_hazards.py`: eine gemeinsame Funktion für beide Hazard-Arten. Erzeugt: `life.json`, `life.lua`. Die zwei Wasserspeier-Pfosten sind unverändert, `track.json` auch.
- `tools/validation/warning_shots.py` hat zusätzlich `--all` (jeder Hazard, nicht nur jede Bauart); SHA-256 neu `b5688df07e1060c3`.

| Test | Ergebnis |
|---|---|
| Nachtaufnahmen Cathedral, alle vier Hazards, 1280×720 | PASS: Pixel `ruin_fall_1` 3899, `ruin_fall_2` 4030 (vorher rund 300 am Schatten), Wasserspeier 3279/2484 (`G05_evidence/stone-lamp/`, `stone-lamp-before-after.png`) |
| `./tools/validate` / Build / Smoke | PASS (1540 Python-Tests; Smoke fährt Iron Chorus, nicht Cathedral) |
| 1280×800, 12 Karts, fahrendes Rennen | `NOT_RUN` |

- Nachtlesbarkeit damit: alle Hazards mit Warnstufe haben eine Lampe.
- Rollback (nicht ausgeführt): `git revert 24873b85`.
- Commit: `24873b852b5046ed91bf9fd6aa773bac8be8033e`.

