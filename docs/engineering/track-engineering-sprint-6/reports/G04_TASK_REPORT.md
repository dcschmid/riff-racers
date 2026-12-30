# Task Report: G04 — Hazard-Contract und Warnsequenzen

**Worktree/Branch:** `~/dev/github/riff-racers`, `0.3.0-alpha.1`  
**Start/End:** 2026-12-07  
**Status:** `PASS`; der Warnbefund an den Wasserspeiern ist im Nachtrag (Abschnitt 6) behoben  
**Baseline commit:** `57129d9541df1098adb0d6e2d762bcdcb892371b`  
**Final commit:** `77d024dfe1bcf8d02a406e242f5ca80ab2becd9c` (nach `origin` gepusht, kein Pull Request)

## 1. Ist-Zustand und Beleg
| Teil | Datei | Befund |
|---|---|---|
| Zustände | `game/core/track/gimmicks.lua` (`piston`, `stage`, `swing_state`, `extent`) | idle → telegraph → strike → extended → retract; Pendel als eigene Bewegung; alles nur aus der Renn-Uhr |
| Arten in den Daten | `track.json` / `timed_hazards` | `press`, `piston`, `burst`, `swing` (35 Hazards). `gate`/`doom` kann der Code, keine Strecke nutzt sie |
| Treffer | `gimmicks.collide`, Aufruf `game/main/runtime.lua:276` | Ereignis `hazard_hit` einmal je Berührung |
| Collision-Layer | `game/core/kart/kart.collisionobject`, `game/core/track/bullet.lua` | Hazards haben **kein** Bullet-Objekt, nur Lua-Geometrie. Bullet kennt `ground`, `wall`, `kart` |
| Sichtwarnung | `game/core/environment/life.lua` | Lampe, wachsender Schatten, Wackeln/Fallen, Kriechen der Presse, Flamme/Säule, schwingende Glocke. Nie durch Qualitätsstufe ausgedünnt |
| Tonwarnung | `game/core/audio/ambience.lua` (bis 120 m, Musik-Duck) | Pressen und Bursts haben eine Warnstufe, Pistons nicht, die Glocke läutet erst am tiefsten Punkt. Abklingzeiten (6 s) schlucken je nach Strecke Warnungen |
| HUD-Warnung | `game/ui` | keine vorhanden |
| KI | `game/core/ai` | liest `extent` |

**Ohne Ton:** Die Sichtwarnung hängt nicht am Audio. Der Test fährt `life.lua` ganz ohne Sound-API. Barrierefreiheits-Einstellungen dimmen keine Warnlampen (`tests/vfx_comfort.lua`).

## 2. Genaue Änderungen
- `tests/hazard_contract.lua` (neu, 175 Zeilen, SHA-256 `040f41a3fc9e68fed2509ca3d5b50d521d6e2354f5be01b352505df4a7183929`)
- `tools/validation/lua_modules.py`: Modul in `CORE`
- `tests/test_validate_suite.py`: Modulzahl 158 → 159
- `docs/validation.md`: Abschnitt „Hazard contract“

Kein Spielcode, keine Strecke, kein Asset, kein `game.project`. Kein Blender-Aufruf.

### Vertrag
| Regel | Grenze | Meldung bei Verstoß |
|---|---|---|
| Warnzeit bis zum ersten möglichen Treffer | ≥ 1,0 s | `warning too short` |
| Sichtsignal: Lampe geht an oder Schatten wächst | Pflicht | `no lamp or shadow` |
| Aktive Phase vorhanden | > 0 s | `never active` |
| Abklingzeit bis zur nächsten Warnung | ≥ 0,5 s | `cooldown too short` |
| Sichere Linie je Reihe (Hazards < 40 m Abstand), zu keiner Zeit getroffen | ≥ 1,0 m Spielraum der Kartmitte | `no safe line` |
| Pendel bewegt sich sichtbar | Pflicht | `bell does not move` |

Meldeformat `strecke/hazard:regel`. Offene Lücken stehen in `KNOWN`; eine behobene Lücke muss dort gestrichen werden, sonst bricht der Test.

### Phasen je Hazard (Sekunden)
| Strecke | Hazard | Art | Warnung | aktiv | Pause | Takt | Sichtsignal |
|---|---|---|---|---|---|---|---|
| Iron Chorus | forge_press_a1 | press | 1.05 | 0.67 | 1.52 | 3.24 | lamp, motion |
| Iron Chorus | forge_press_a2 | press | 1.05 | 0.67 | 1.52 | 3.24 | lamp, motion |
| Iron Chorus | forge_press_b1 | press | 1.05 | 0.67 | 1.52 | 3.24 | lamp, motion |
| Iron Chorus | forge_press_b2 | press | 1.05 | 0.67 | 1.52 | 3.24 | lamp, motion |
| Iron Chorus | forge_press_b3 | press | 1.05 | 0.67 | 1.52 | 3.24 | lamp, motion |
| Iron Chorus | stage_jet_1 | burst | 1.37 | 1.11 | 1.57 | 4.05 | lamp, motion |
| Iron Chorus | stage_jet_2 | burst | 1.37 | 1.11 | 1.57 | 4.05 | lamp, motion |
| Iron Chorus | canyon_lift_1 | press | 1.38 | 0.73 | 1.14 | 3.24 | lamp, motion |
| Iron Chorus | canyon_lift_2 | press | 1.38 | 0.73 | 1.14 | 3.24 | lamp, motion |
| Razorline Riot | core_press_a1 | press | 1.16 | 0.84 | 2.09 | 4.09 | lamp, motion |
| Razorline Riot | core_press_a2 | press | 1.16 | 0.84 | 2.09 | 4.09 | lamp, motion |
| Razorline Riot | core_press_b1 | press | 1.16 | 0.84 | 2.09 | 4.09 | lamp, motion |
| Razorline Riot | core_press_b2 | press | 1.16 | 0.84 | 2.09 | 4.09 | lamp, motion |
| Razorline Riot | core_press_c1 | press | 1.16 | 0.84 | 2.09 | 4.09 | lamp, motion |
| Razorline Riot | core_press_c2 | press | 1.16 | 0.84 | 2.09 | 4.09 | lamp, motion |
| Razorline Riot | alley_jet_1 | burst | 1.18 | 1.11 | 1.80 | 4.09 | lamp, motion |
| Razorline Riot | alley_jet_2 | burst | 1.18 | 1.11 | 1.80 | 4.09 | lamp, motion |
| Cathedral | ruin_fall_1 | press | 2.02 | 1.22 | 3.24 | 6.49 | motion, shadow |
| Cathedral | ruin_fall_2 | press | 2.02 | 1.22 | 3.24 | 6.49 | motion, shadow |
| Cathedral | gargoyle_1 | piston | 1.02 | 1.25 | 0.97 | 3.24 | motion |
| Cathedral | gargoyle_2 | piston | 1.02 | 1.25 | 0.97 | 3.24 | motion |
| Cathedral | bell_pendulum | swing | 0.00 | 0.56 | 1.07 | 3.24 | swinging |
| Thunderforge | arc_climb | burst | 1.62 | 0.82 | 2.55 | 5.00 | lamp, motion |
| Thunderforge | rockfall_1 | press | 1.90 | 1.22 | 2.88 | 6.00 | lamp, motion, shadow |
| Thunderforge | rockfall_2 | press | 1.90 | 1.22 | 2.88 | 6.00 | lamp, motion, shadow |
| Thunderforge | steam_vent_1 | burst | 1.18 | 1.20 | 1.62 | 4.00 | lamp, motion |
| Thunderforge | steam_vent_2 | burst | 1.18 | 1.20 | 1.62 | 4.00 | lamp, motion |
| Thunderforge | hammer_1 | press | 1.26 | 1.04 | 1.70 | 4.00 | lamp, motion |
| Thunderforge | hammer_2 | press | 1.26 | 1.04 | 1.70 | 4.00 | lamp, motion |
| Frostfire | ice_fall_1 | press | 2.12 | 1.22 | 1.81 | 5.14 | lamp, motion, shadow |
| Frostfire | ice_fall_2 | press | 2.12 | 1.22 | 1.81 | 5.14 | lamp, motion, shadow |
| Frostfire | lava_vent_1 | burst | 1.44 | 1.11 | 2.59 | 5.14 | lamp, motion |
| Frostfire | lava_vent_2 | burst | 1.44 | 1.11 | 2.59 | 5.14 | lamp, motion |
| Frostfire | steam_vent_1 | burst | 1.47 | 1.20 | 1.62 | 4.29 | lamp, motion |
| Frostfire | steam_vent_2 | burst | 1.47 | 1.20 | 1.62 | 4.29 | lamp, motion |

Beim Pendel gelten die Werte je Durchgang (zwei je Takt).

### Sichere Linie je Reihe (Querlage in m, rechts positiv)
| Strecke | Reihe | nie getroffen |
|---|---|---|
| Iron Chorus | stage_jet_1 | 11.5 m (lateral -4.2..7.2) |
| Iron Chorus | stage_jet_2 | 11.5 m (lateral -4.2..7.2) |
| Iron Chorus | canyon_lift_1 + canyon_lift_2 | 6.8 m (lateral -3.4..3.3) |
| Iron Chorus | forge_press_a1 + forge_press_a2 | 6.8 m (lateral -3.4..3.3) |
| Iron Chorus | forge_press_b1 + forge_press_b2 + forge_press_b3 | 6.8 m (lateral -3.4..3.3) |
| Razorline Riot | alley_jet_1 | 7.9 m (lateral -1.7..6.2) |
| Razorline Riot | alley_jet_2 | 6.9 m (lateral -5.7..1.2) |
| Razorline Riot | core_press_a1 + core_press_a2 | 1.2 m (lateral -0.5..0.5) |
| Razorline Riot | core_press_b1 + core_press_b2 | 1.2 m (lateral -0.5..0.5) |
| Razorline Riot | core_press_c1 + core_press_c2 | 2.2 m (lateral -1.0..1.0) |
| Cathedral | ruin_fall_1 | 12.1 m (lateral -7.2..4.8) |
| Cathedral | ruin_fall_2 | 12.1 m (lateral -4.8..7.2) |
| Cathedral | gargoyle_1 + gargoyle_2 | 6.8 m (lateral -3.4..3.3) |
| Cathedral | bell_pendulum | 8.3 m (lateral -6.7..1.6) |
| Thunderforge | arc_climb | 11.5 m (lateral -4.2..7.2) |
| Thunderforge | rockfall_1 + rockfall_2 | 14.1 m (lateral -4.9..9.2) |
| Thunderforge | steam_vent_1 | 11.0 m (lateral -3.8..7.2) |
| Thunderforge | steam_vent_2 | 11.0 m (lateral -3.8..7.2) |
| Thunderforge | hammer_1 + hammer_2 | 7.8 m (lateral -3.9..3.8) |
| Frostfire | ice_fall_1 + ice_fall_2 | 12.6 m (lateral -8.4..4.1) |
| Frostfire | lava_vent_1 + lava_vent_2 | 10.6 m (lateral -5.2..5.2) |
| Frostfire | steam_vent_1 | 13.0 m (lateral -8.2..4.8) |
| Frostfire | steam_vent_2 | 15.0 m (lateral -9.2..5.8) |

## 3. Tests (nie erfinden)
| Test | Laufbefehl/Szene | Ergebnis | Beleg |
|---|---|---|---|
| Vertrag auf fünf Strecken | `tests/hazard_contract.lua` | PASS: 186 Prüfungen, 2 bekannte Lücken | `G04_evidence/hazard-table.txt` |
| Fehler werden gemeldet | im selben Test: Telegraph 0,3 s / ohne Pause / über die ganze Straße / ohne Warnobjekt | PASS: alle vier gemeldet | Testende |
| Modulliste | `python3 -m unittest tests.test_validate_suite` | PASS: 7 | – |
| Volle Prüfung | `./tools/validate` | PASS: Exit 0, 518 Lua-Dateien, 1537 Python-Tests | – |
| Build | `./tools/defold build` | PASS: Exit 0 | – |
| Wasserspeier in der Engine | Xvfb, 1280×720, Kart 4 Knoten davor, Uhr festgehalten (0,45 / 1,87 / 2,50 s) | Befund bestätigt | `G04_evidence/g1-*.png`, `shoot.py` |
| Übrige Hazards in der Engine, Treffer im Rennen, 1280×800, 12 Karts | – | `NOT_RUN` | – |
| Smoke | – | `NOT_RUN` (kein Spielcode geändert) | – |

## 4. Regressions-/Release-Schutz
- Unverändert: KI, Rivalitäten, Physik, Audio, `game.project`, alle Streckendaten.
- FPS/Tris/Drawcalls: nicht betroffen, nicht gemessen.
- Rollback: die vier Dateien zurücksetzen bzw. den neuen Test löschen.

## 5. Offene Punkte und Entscheidung
1. **Wasserspeier (`gargoyle_1`, `gargoyle_2`):** keine Lampe, kein Schatten, kein Warnton. Die Warnung ist eine Zündflamme, die von 5 auf 9 % des Strahls wächst, in derselben Farbe wie die Fackeln der Strecke (`g1-crops.png`: Ruhe, Warnung, aktiv). Empfehlung: je eine Warnlampe wie bei den anderen Strecken (vorhandenes Asset, sichtbare Änderung, daher nicht in G04).
2. **Beobachtung Razorline, Core-Pressen:** Ohne auf den Takt zu achten, bleibt nur ±0,5 m um die Mitte (a, b). Erfüllt den Vertrag, ist aber eng.
3. **Beobachtung Pendel:** keine eigene Warnphase; die sichtbare Glocke ist die Warnung.
4. **Beobachtung:** Pressen und Pistons prüfen keine Höhe. Die nächste Hauptrampe liegt 69 m entfernt (Thunderforge), Flugbahnen nicht nachgerechnet.
- Akzeptanzkriterien: Phasen dokumentiert JA; eine sichere Linie JA (alle 23 Reihen); Fehlerindikatoren automatisierbar JA.
- Folgetask (nur Empfehlung): Wasserspeier-Lampe vor oder in den Cathedral-Hazard-Paketen (C03-T09 bis T12). Nicht begonnen.

## 6. Nachtrag 2026-12-07: Warnlampen an den Wasserspeiern
Der Inhaber hat mir die Entscheidung übertragen. Befund 1 aus Abschnitt 5 ist behoben.

- Je ein Warnpfosten mit Lampe vor `gargoyle_1` und `gargoyle_2`, auf der Seite des Wasserspeiers, 8 m vor der Trefferfläche (wie Frostfire und Thunderforge). Er leuchtet während Warnung und Feuer.
- Vorhandenes Modell `tf-beacon.glb` unter dem neuen Namen `cath-beacon-lamp`; kein neues Asset, kein Blender-Aufruf.
- Gameplay unverändert (`track.json` gleich). Kein Warnton ergänzt.

| Datei | Änderung |
|---|---|
| `tools/asset_import/tracks/cathedral_hazards.py` | Pfosten je Wasserspeier |
| `assets/presentation.json` | Eintrag `cath-beacon-lamp` |
| `game/worlds/metal/cathedral_of_ash/life.json`, `life.lua`, `game/main/race_cathedral_of_ash.collection`, `game/content/environment/cath-beacon-lamp.{factory,go,model}` | erzeugt (`./tools/assets layout --write`, `data`); vorher war die Neuerzeugung ohne Diff |
| `tests/hazard_contract.lua` | `KNOWN` leer |

| Test | Ergebnis |
|---|---|
| Hazard-Vertrag | PASS: 186 Prüfungen, 0 bekannte Lücken |
| `./tools/validate` / Build / Smoke | PASS (1537 Python-Tests; Smoke fährt Iron Chorus, nicht Cathedral) |
| Engine, 1280×720: beide Wasserspeier in Ruhe und Warnung | PASS: Lampe dunkel / hell (`G04_evidence/lamp/`, `lamp-before-after.png`) |
| Engine, 1280×800 und mit Karts im Bild | Lampe sichtbar; 5 Karts statt der verlangten 12 (der Direktstart hat nur 5) |
| Vorher-Bild bei 1280×800, 12 Karts, Lesbarkeit im fahrenden Rennen | `NOT_RUN` |

- Rollback (nicht ausgeführt): `git revert 6c1dfd1f`.
- Commit: `6c1dfd1faaa9d049ea54145fb17848833f27c064` (nach `origin` gepusht, kein Pull Request).
