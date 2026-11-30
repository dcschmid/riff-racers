# ALPHA-01 — Scope-Matrix

Stand: 2026-11-29. Baseline: `18fc682a` (`demo`, Merge von Sprint 4, PR #3; Baum identisch mit `feat/sprint4-audio-forge` @ `5c852ca7`).
Zielversion der Alpha: `0.1.0-alpha.1` (Vorschlag, siehe [ALPHA-01.md](ALPHA-01.md) §4).

## Lesehilfe

- **Status:** READY / LIMITED / DISABLED / NOT IMPLEMENTED / NOT TESTED (Vorlage des Sprints).
- **Belegstufe:** `RAN` = in diesem WP auf der Baseline ausgeführt; `DOC` = dokumentiertes Ergebnis eines früheren Laufs im Repository, in diesem WP **nicht** erneut ausgeführt; `CODE` = nur im Quelltext/Daten belegt. Ein `READY` stützt sich immer auf mindestens `DOC` und wird in ALPHA-02 bis -05 auf dem Release-Kandidaten erneut ausgeführt. `READY` heißt hier: nach Aktenlage kein bekannter P0/P1 auf **Linux, Debug-Engine, Radeon 890M** — nicht: Windows, Release-Engine oder echte Controller.
- Alle Läufe der Vorgängersprints (UI 2, Sprint 3, Sprint 4) liefen unter Linux mit der **Debug-Engine**, Eingabe über Tastatur und **virtuellen** Controller. Windows und physische Controller sind nirgends belegt (eigene Zeilen unten).
- Kurzbelege: **U2** = `docs/engineering/ui-ux-sprint-2/` (Paket 19, `CHANGELOG.md`); **S3** = `docs/engineering/vfx-sprint-3/` (`11-open-issues.md`); **S4** = `docs/engineering/audio-sprint-4/` (`sprint-4-final-report.md`, `15-open-issues.md`, `final/acceptance-matrix.csv`); **VAL** = `./tools/validate` auf der Baseline (Ergebnis in [ALPHA-01.md](ALPHA-01.md) §3).

## 1. Strecken

Der Katalog (`game/content/tracks.json`) führt genau fünf Strecken, alle in der Welt `metal`. **Die Namen in Sprint-Paket und Katalog weichen ab** (siehe D-08 in [defects.md](defects.md)); für Store, Menü und Marketing muss eine Schreibweise gewählt werden.

| Strecke (Katalogname) | Katalog-ID | Name im Alpha-Paket | Status | Belegstufe | Beleg / Einschränkung |
|---|---|---|---|---|---|
| Iron Chorus | `iron_chorus` | Iron Chorus | READY | DOC + RAN | ALPHA-02: 3 volle Rennen mit 12 Fahrern (3/5/7 Runden, Saat 101/202/303) PASS, Lap-/Kollisionsprobe PASS ([race-matrix.md](race-matrix.md)). VAL: `tests/iron_chorus*.lua`, KI-Feld über 1 Runde (Stufe TRACKS), `REACTIONS_ISOLATION` 5 Strecken × 12 Fahrer. U2-P19: echtes Rennen in `championship-smoke` (5 Rennen), alle 5 Schwierigkeiten. S4: `AB-01` 120 s, 12 Fahrer, 91,4 fps (Debug, Radeon 890M), Lebenszyklus PASS |
| Razorline Riot | `razorline_riot` | Razorline Riot | READY | DOC + RAN | ALPHA-02: 4 volle Rennen PASS, Abkürzungsprobe 17 Szenarien PASS, Kollisionsprobe 327 Versuche PASS. wie oben (`razorline_circuit/_cut/_exploit/_pit`); S4 `AB-02` 86,1 fps |
| Cathedral Circuit | `cathedral_of_ash` | „Into the Cathedral“ | READY | DOC + RAN | ALPHA-02: 3 volle Rennen PASS (vier KI-Boxenstopps), Abkürzungsprobe PASS, Kollisionsprobe 449 PASS. `cathedral_circuit/_cuts/_exploit/_pit`; S4 `AB-03` 101,2 fps. „Into the Cathedral“ ist nur der Musiktitel (`w01_03_into_the_cathedral`), die Strecke heißt im Spiel **Cathedral Circuit** |
| Thunderforge | `machine_reign` | Thunderforge | READY | DOC + RAN | ALPHA-02: 5 volle Rennen PASS, **P1 gefunden und behoben** (KI-Schleife in der Boxengasse), Abkürzungs-/Kollisionsprobe PASS. `thunderforge_circuit/_cuts/_exploit/_pit` (Dateiname) gegen ID `machine_reign`; S4 `AB-04` 84,5 fps |
| Frostfire Run | `frostfire_run` | Frostfire Run | READY | DOC + RAN | ALPHA-02: 5 volle Rennen PASS, Abkürzungs-/Kollisionsprobe PASS (der KI-Boxenstopp ist hier nicht vorgekommen, nur über die behobene Routengeometrie abgedeckt). `frostfire_circuit/_cuts/_exploit/_pit/_world`; S4 `AB-05` 87,9 fps; schwerste Strecke (Stufe 5), `model.max_count` 310 von 400 (77,5 %, S3 §2.1) |

Gemeinsame Einschränkungen: alle fünf Strecken wurden nur mit der Debug-Engine unter Linux gemessen (S4 O-24); `NOT MEASURED`: Release-Engine, Windows, kalter Ladezeit-Cache (S4 O-26); Prozessspeicher beim zweiten Besuch einer Strecke höher (Razorline 480 → 608 MiB, S4 O-33, Trend nicht belegt).

## 2. Fahrer und Karts (alle zwölf, einzeln)

`game/content/racers.json`: alle zwölf `available = true`, jeweils mit `driver_asset`, festem `kart_asset` (`fixed_kart`). Belegt durch VAL (`ROSTER PASS`: 1822 Prüfungen, `RACERS PASS`, GLB-Inspektion), U2-P19 („alle 12 Fahrer“ Controller-only von Start bis Ziel) und S4 (`acceptance-matrix.csv`, je Fahrer Motorprofil PASS).

| Slot | Fahrer (`id`) | Kart | Status | Beleg / Einschränkung |
|---:|---|---|---|---|
| 01 | Mika Blaze (`mika_blaze`) | `hard_rock_kart` | READY | Motorprofil `heavy` (S4) |
| 02 | Kira Pulse (`kira_pulse`) | `pulse_kart` | READY | `light` |
| 03 | Tex Rivers (`tex_rivers`) | `backroad_kart` | READY | `standard` |
| 04 | Nia Solara (`nia_solara`) | `indie_pop_kart` | READY | `light` |
| 05 | Rhythm Kaur (`rhythm_kaur`) | `dance_fusion_kart` | READY | `heavy` |
| 06 | Zoe Volt (`zoe_volt`) | `drum_bass_kart` | READY | `light` |
| 07 | Jax Monroe (`jax_monroe`) | `punk_rock_kart` | READY | `standard` |
| 08 | Luca Moretti (`luca_moretti`) | `italo_disco_kart` | READY | `standard` |
| 09 | Leo Cruz (`leo_cruz`) | `latin_pop_kart` | READY | `standard` |
| 10 | Sage Chen (`sage_chen`) | `lofi_kart` | READY | `heavy` |
| 11 | Valen Koa (`valen_koa`) | `percussion_kart` | READY | `standard` |
| 12 | Imani Reed (`imani_reed`) | `neo_soul_kart` | READY | `heavy` |

Gemeinsam: Fahrer-Posen und Reaktionen visuell geprüft (`REACTIONS PASS`: 2437 Prüfungen, Spielzustand bit-identisch). `NOT TESTED`: ein vollständiges Rennen mit **jedem** der zwölf als menschlicher Spieler in der Release-Engine; U2-P19 deckt alle zwölf in der Debug-Engine ab. Offen aus Sprint 4: Fahrer-Hörproben nicht gehört (siehe Audio).

## 3. Modi und Spielfunktionen

| Inhalt | Status | Belegstufe | Beleg / Einschränkung |
|---|---|---|---|
| Start, Intro, Hauptmenü, Beenden | READY | DOC | `menu-smoke`, `menu-gamepad-smoke` (Beenden per Controller mit Rückfrage, Exit-Code 0), S4 `life_journey boot` (21 Messpunkte, kein Rest). R-01 (P0, Ergebnis ging beim Esc im Auslaufen verloren) behoben und im Engine-Lauf bestätigt (U2 N-12) |
| Einzelrennen (Solo) | READY | DOC + RAN | `smoke`, `foundation-smoke`, 5 Schwierigkeiten mit 3/5/7/9/11 Runden in echten Rennen (U2-P19); S4 `life_journey finish` (3 Runden, 12 Fahrer bis zur Flagge, Ergebnisse, Neustart) |
| KI (11 Gegner, 5 Stufen) | READY | DOC + RAN | VAL: `ai_*`, `competitive_*`, `lap_budget` (Rundenzeiten je Stufe 86,4 / 78,6 / 68,2 s), `GAMEPLAY PASS` (fünf KI-Fahrer beenden das Rennen). `NOT TESTED`: Langzeit-KI nach den Optimierungen von S4-39 (S4 O-32: AB-06/-07 −9…−10 % fps, Ursache offen) |
| Runden-/Zielwertung, Platzierung, Punkte | READY | DOC + RAN | VAL: `results_model`, `foundation` (115 Prüfungen), `lap_timing`; U2: Karte gegen unabhängiges Punkte-Orakel in fünf Meisterschaftsfällen; Foto-Finish-Aufruf nur aus vorhandenen Grenzen |
| Neustart / Verlassen eines Rennens | READY | DOC | Pause-Dialoge, `intro-pause-smoke`; S4 Lebenszyklus (Pause, Fortsetzen, Neustart, Verlassen ohne Rest). Offen: „nie beantwortete Stopps“ beim Verlassen, kein Leck (S4 O-29) |
| Meisterschaft (5 Rennen, Finale, Rangliste) | READY | DOC | `championship-smoke` mit fünf echten Rennen und Neustart, `demo-finale-smoke` (104 Prüfungen). `championship-smoke` (fünf echte Rennen, Neustart nach Rennen zwei) und `demo-finale-smoke` (Fall `series` 22 PASS) in ALPHA-02 auf dem Alpha-Stand erneut gelaufen (RAN); der Abbruch aus Sprint 4 (S4 O-31) ist nicht wieder aufgetreten |
| Abkürzungen, Sprünge, Fallen (Pressen, Lava, Blitze, Hämmer) | READY | DOC + RAN | VAL: `*_cut*.lua`, `*_exploit.lua`, `hazards`, `FEATURES PASS`; Engine `cut-probe`, `lap-probe` |
| Pitstop (Spieler und KI) | LIMITED | DOC + RAN (ALPHA-02) | Boxengasse, Reifen, Mannschaft: `pit-probe` ×5 Strecken (je 11 Szenarien) und `pit-gamepad-probe` PASS (ALPHA-02, RAN). **Korrektur zu ALPHA-01:** die KI stoppt in Rennen über drei Runden sehr wohl (Cathedral headliner: 4 Karts, Thunderforge: 1–2 je Rennen); die frühere Aussage „0 Stopps in drei Rennen“ (S4) stammt aus Rennen ohne Stoppwunsch. In Thunderforge hing die KI dabei endlos in der Boxengasse (P1, in ALPHA-02 behoben, `tests/pit_bay_route.lua`). Co-op-Stopp weiter nur gestellt gemessen (S4 O-28); Frostfire-KI-Stopp in drei Rennen nicht vorgekommen, nur über die Geometrie abgedeckt |
| Reifen/Strategie-HUD, Wetter | READY | DOC + RAN | VAL: `weather_*` (rund 30 Dateien), `hud_tactics`, `strategy`, `strategy_races`; U2 Paket 10 |
| Riff Rewind (optional) | READY | DOC + RAN (ALPHA-02) | `rewind-access-smoke` in ALPHA-02 auf dem Alpha-Stand PASS (alle Fälle, 20 + 13 Prüfungen; zuvor 13 in S4-40, 244 in U2-P14), Angebot, Wiedergabe, Bibliothek; Nichts wird ungefragt gespeichert. `NOT TESTED`: Wiedergabe-Klänge im Co-op und für die Welten S4-22/25/26/27 in der Engine (S4 O-28); Aufprallklänge in der Wiedergabe bewusst stumm (S4 O-15) |
| Lokaler Couch-Co-op (2 Spieler) | LIMITED | DOC | `coop-smoke`, Lobby-Tests (`LOBBY MODEL/ROUTER PASS`), fünf-Strecken-Tour (U2). **Nie mit zwei echten Controllern getestet.** Co-op/Boxenstopp/Rewind-Wiedergabe S4 O-28 `NOT TESTED` |
| Karriere / Fans / Freischaltungen / Pokale | READY | DOC + RAN | VAL: `campaign`, `foundation`; Speicherschema 5 mit Migration (VAL `RELEASE CONTRACT PASS`). Siehe Savegame-WP15 **ALPHA-15:** Speicherschema 5 mit Migration 1→5 und Wiederherstellung in der echten Engine (Linux) belegt; Windows und itch-App-Update NOT RUN ([save-compat.md](save-compat.md)) |
| Credits, Hilfe, Einstellungen | READY | DOC | `settings-smoke`, `settings-save-smoke`, `settings-gamepad-smoke`, Credits mit Pflichtangaben („Powered by Stability AI“: Sichtprüfung offen, S4 O-10) |
| Demo-Finale „Metal World 1“ (Rückblick, Pokal) | READY | DOC | U2-P15; Wunschlisten-Hinweis und Vorschau kommender Welten **bewusst nicht gebaut** (BLOCKED, kein Steam-Link im Projekt) |
| Co-op-Rückblick Meisterschaft (Tour-Finale) | NOT TESTED | — | U2-P15 „Not tested: co-op tour finale“ |

## 4. Eingabe, Sprache, Barrierefreiheit

| Inhalt | Status | Belegstufe | Beleg / Einschränkung |
|---|---|---|---|
| Tastatur (Menü, Fahren, Pause, Einstellungen) | READY | DOC + RAN | ALPHA-03: 21 UI-Befehle PASS ([ui-test-protocol.md](ui-test-protocol.md)). `input-smoke`, `menu-smoke`, `focus-gamepad-smoke` (39 Fälle); Tastenbelegung frei änderbar (12 Bindings, Konfliktdialog) |
| Controller (Xbox/PlayStation-Layout, virtuell; ein echtes Gerät) | LIMITED | DOC + RAN (ALPHA-03, virtuell) + Handtest (8BitDo Ultimate 2C, Linux, laut Inhaber) | ALPHA-03: Menüs, Einstellungen, Pause, Fokus, Hotplug mit virtuellem `uinput`-Pad PASS ([controller-matrix.md](controller-matrix.md)).  Alle Menüs, Rennen, Pause, Ergebnisse per **virtuellem** Gamepad (`menu-gamepad-smoke`, `pit-gamepad-probe`, U2-P19). **Kein physisches Gerät getestet** (`platform-test-matrix.md`: Xbox/PS UNTESTED), keine Hot-Unplug-Messung, kein Steam Deck |
| Maus/Zeiger im Menü | READY | DOC | U2-P04…P19, Zeiger-Journeys; Hover ab Paket 04 |
| Deutsch / Englisch | **NOT IMPLEMENTED** (Entscheidung E-8, 2026-11-29: Alpha bleibt nur Englisch) | CODE | Es gibt **keine** Sprachoption und keine Übersetzungstabellen (`game/core/preferences/schema.lua` ohne Sprache; kein i18n-Modul unter `game/`; alle UI-Texte Englisch im Quelltext). Die Alpha ist **nur Englisch**; Store, Menüs und Marketing dürfen DE nicht nennen. Eigene Entscheidung D-02 (Umfang: nur Doku/Store oder Lokalisierung nachbauen = Roadmap-Feature) |
| Reduzierte Bewegung / Blitze / Helligkeit | READY | DOC | U2-P17 `calm-smoke` (Blitz 0,631 → 0,000). Lücke: REDUCED BRIGHT EFFECTS wirkt nicht auf Strecken-Partikel (S3 F-3, bewusst nicht berührt) |
| Menü-Textgröße, Farbenblind-Modus, Screenreader | NOT IMPLEMENTED | CODE | U2-P16/17: „Not built“ — in der Alpha-Beschreibung nicht erwähnen |
| Anzeige 1280×720 / 1920×1080 / 1280×800 | READY | DOC + RAN (ALPHA-03) | ALPHA-03: `layout-shots --strict` 126 Fälle, 0 Befunde.  `layout-shots` 51 Läufe, 0 Befunde. `NOT TESTED`: 2560×1440 und 2560×1600, Ultrawide |

## 5. Audio und FX

| Inhalt | Status | Belegstufe | Beleg / Einschränkung |
|---|---|---|---|
| Musik (Welt Metal, 5 Strecken + Menü, Final-Lap, Podium) | LIMITED | DOC + RAN (ALPHA-04) | ALPHA-04: Musik an jedem Bildschirm und auf allen 5 Strecken gemessen, 5 Rennaufnahmen −24,4…−25,4 LUFS, 0 übersteuerte Samples, keine Stille ([audio-fx-matrix.md](audio-fx-matrix.md)).  Läuft und endet ohne Rest (S4 `life_journey`, Lebenszyklus 40 Zyklen). **Ungehört** (nur Inhaber kann hören): 14 Stücke, darunter zwei Final-Lap-Stücke (S4 O-06); Hörprotokoll A-21 offen (O-04); „Ton läuft“-Bestätigung A-20 offen (O-05) |
| Fahr-/Umgebungs-SFX (Motor je Fahrer, Reifen, Sprung, Kollision, Boxen, Publikum, Wetter) | LIMITED | DOC + RAN (ALPHA-04) | ALPHA-04: Lebenszyklus 369 Messpunkte, 0 Leaks/Doppelstimmen, Rennfenster −22,3…−23,0 LUFS, 0 Clipping.  40 Pakete, 57 von 80 Kriterien PASS, 22 PARTIAL, 1 BLOCKED, 0 FAIL (S4 §1). 19 Kriterien sind Urteile des Ohrs, 2 davon gehört. Lautheit −22…−23 LUFS in allen Strecken |
| Audio-Optionen (Master, Musik, SFX, Ambience, UI, Reduced Dynamics, Stereo Width, Engine Level, Persistenz) | READY | DOC + RAN (ALPHA-04: `access_ui_probe` PASS, `settings-save-smoke` PASS) | `settings-save-smoke` PASS, `audio-smoke`; VAL: `audio_*` |
| Lizenzen der Audio-Dateien | LIMITED | DOC + RAN (ALPHA-04: Liste neu erzeugt, 122 CLEAR / 10 REVIEW (nach dem Audio-Austausch 2026-11-30, vorher 117 / 15), [rights-inventory.md](rights-inventory.md)) | `REVIEW` bei fünf Stable-Audio-Ambience-Dateien (L13/L21, braucht Registrierung des Inhabers A-10), sechs Publikumsklängen und Kerb (L36/L37), Motorschleife (L30) — **G09-Blocker** |
| Partikel/FX (Reifenrauch, Staub, Funken, Wetter, Strecken-FX, Publikum) | LIMITED | DOC + RAN (ALPHA-04: Partikelzählung 5 Strecken, Effekte ≤ 26, 0 Fehler; Flackerprüfung NOT RUN) | S3: 24 Pakete, kein offenes `FAIL`, 8 Pakete `PARTIAL`; Blitz-Scans AP-21 PASS; Kapazität höchster Wert 77,5 %. Offen: F-2…F-4 (Shader-Freigaben), AP-17 Publikumsgruppen nur teilweise (Tribünen 170–230 m von der Linie); Langzeit 35 Läufe PASS |

## 6. Plattformen (getrennt bewertet)

| Plattform | Status | Belegstufe | Beleg / Einschränkung |
|---|---|---|---|
| Linux x86_64 (Entwicklungslauf, Debug-Engine) | READY | DOC + RAN | siehe oben; Radeon 890M, Vulkan. **ALPHA-05:** 1080p/HIGH 81–93 fps (1 %-Low 40–47), 720p/LOW 108–133 fps (1 %-Low 50–59), AUTO 94–103 fps; 32-min-Dauerprobe 0 Abstürze ([performance-report.md](performance-report.md)); CPU auf 2,0 GHz begrenzt, Release-Engine im Rennen NOT RUN |
| Linux x86_64 (Release-ZIP des Kandidaten) | LIMITED | DOC + RAN | **ALPHA-06:** `RiffRacers-Alpha-v0.1.0-alpha.1-beta-Linux-x86_64.zip` aus `dcc468cd` (`0.1.0-alpha.1+rc.1`, 148 098 489 Bytes, SHA-256 `49e35056…`), Prüfsumme und Inventar OK; entpackt in Pfaden mit Leerzeichen und auf schreibgeschütztem Ordner gestartet; Release-Engine, Rennen mit echten Tasten, Pause, sauberes Beenden (Exitcode 0), Echtzeit bei 60 Hz. **Nicht:** Ubuntu 22.04, ein Rennen bis ins Ziel, Bildzeiten, Controller, Vollbild/echter Desktop, Ton beurteilt; Rechte-Blocker B-03/A6-03 ([ALPHA-06.md](ALPHA-06.md)) |
| Windows x86_64 (Release-ZIP) | LIMITED | DOC + RAN + Handtest | `RiffRacers-Alpha-v0.1.0-alpha.1-beta-Windows-x86_64.zip` aus `dcc468cd` gebaut (141 765 453 Bytes, SHA-256 `3196a389…`), Prüfsumme/Inventar OK, Statikprüfung der PE-Dateien, **Rauchtest unter Wine 11.21 PASS** (Start, Menüs, Rennen, Beenden; kein Windows-Nachweis); **Stand 2026-11-30: echter Windows-Test vom Inhaber abgenommen** (**Windows 11, AMD Radeon 780M iGPU**, Umfang nicht erfasst; Kandidat `dcc468cd`, auf der finalen Fassung zu wiederholen; E-5 erledigt) → **BLOCKED**, G07 offen |
| Linux-Distributionen / GPUs außer Radeon 890M | NOT TESTED | — | `platform-test-matrix.md`: „Ubuntu 22.04 baseline hardware UNTESTED“. ALPHA-05: schwächere iGPU, NVIDIA, Intel, 4-Kern-CPU, 8 GiB RAM nicht gemessen; keine iGPU-Aussage außer „gemessen auf Radeon 890M“ |
| NVIDIA-Treiber | NOT TESTED | — | Maschinenzustand: Treiber-Hänger 2026-11-22, Radeon-only-Loader (Sprint 3 AP-23) |
| HTML5 | DISABLED (außerhalb des Alpha-Umfangs) | CODE | Build-Skript unterstützt `html5`; Alpha-README schließt es aus. Kein Artefakt in der Alpha |
| macOS | NOT IMPLEMENTED (außerhalb) | CODE | kein Alpha-Ziel |

## 7. Vertrieb, Updates, Speicherstände (Bestand, Klärung für ALPHA-06/12–15)

| Inhalt | Status | Belegstufe | Beleg / Einschränkung |
|---|---|---|---|
| itch.io-Seite, `butler` | LIMITED | DOC + RAN | **ALPHA-08 (2026-11-30):** Seitentext, Metadaten-Checkliste und Klickpfad als Entwurf vorbereitet ([itch-store-page.md](itch-store-page.md), [itch-metadata-checklist.md](itch-metadata-checklist.md)); kein Zugang, nichts hochgeladen, `butler`-Trockenlauf geprüft. **ALPHA-07 (2026-11-30):** die Seite `https://brimframe.itch.io/riff-racers` ist öffentlich (Dev-Log mit Beiträgen, Tag „Free“, „Currently in development“, **kein Download**); ob Kommentare/Community aktiv sind, ist von außen nicht bestätigt (vor Veröffentlichung im itch-Dashboard prüfen). `tools/release/publish_itch.py` existiert; **kein `butler`-Push, keine geprüften Credentials**. Push nur nach menschlichem GO |
| Eigener Launcher/Updater (`launcher/`, Rust + Slint, signierte Manifeste) | LIMITED | DOC | Gebaut und getestet (`tests/launcher.lua`, `docs/updater*.md`), **widerspricht** dem Alpha-Scope „kein eigener Launcher oder Update-Server“. Entscheidung D-03 (nicht in die itch-Alpha-ZIPs aufnehmen, `--with-launcher` aus) |
| Ingame-Update-Hinweis (WP14) | LIMITED | DOC + RAN | **ALPHA-14 (2026-11-30):** Karte im Hauptmenü, Abfrage von `api.itch.io/wharf/latest` einmal pro Start im itch.io-Build (Einstellung UPDATE CHECK, AN); Mock-Tests und Linux-Engine-Läufe bestanden; Windows, echte Antwort mit `latest` und Release-Paket NOT RUN ([ALPHA-14.md](ALPHA-14.md), [update-check.md](update-check.md)) |
| Speicherstand-Schema 5 mit sequenziellen Migrationen, Backup, Schutz vor neueren Schemas | READY | DOC + RAN | VAL `RELEASE CONTRACT PASS`, `SETTINGS PERSISTENCE PASS` (1930 Prüfungen); `tests/` Migration, beschädigte Daten. Windows-Pfad `NOT TESTED` |

## 8. Zusammenfassung

| Status | Anzahl Zeilen |
|---|---:|
| READY | 36 |
| LIMITED | 11 |
| NOT TESTED | 3 |
| NOT IMPLEMENTED | 4 |
| DISABLED | 1 |
| **Summe** | **55** |

(Gezählt per Skript über alle Statuszellen der Abschnitte 1–7; die zwölf Fahrer sind einzeln gezählt. Bei jeder Änderung der Matrix neu auszählen.) Die 36 `READY`-Zeilen bedeuten **nicht** „release-fertig“: sie sind die Bestandsaufnahme nach Aktenlage; ALPHA-02 bis -06 prüfen sie auf dem Kandidaten erneut, Windows und Controller-Hardware fehlen gänzlich.
