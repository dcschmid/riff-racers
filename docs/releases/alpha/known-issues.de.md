# Riff Racers Alpha — Known Issues (Deutsch, intern)

**Interne deutsche Fassung** für den Inhaber. Das Spiel, die itch-Seite und alle Spielertexte bleiben englisch (Entscheidung E-8); die öffentliche Liste ist [known-issues.md](known-issues.md). Beide Fassungen müssen deckungsgleich bleiben (Nummern gleich).

Stand 2026-11-30 · Build `0.1.0-alpha.1+rc.1` (Quell-Commit `dcc468cd`) · **nur verifizierte Befunde**, Beleg je Zeile. Schweregrade nach Master-Prompt: P0 Start/Crash/Datenverlust/Sicherheit; P1 Kernfunktion unbrauchbar, falsche Wertung, Softlock, schwerer Performancefehler; P2 begrenzt/dokumentierbar; P3 kosmetisch.

## 1. Regel: P0/P1 sind keine Known Issues

In der öffentlichen Liste steht **kein** P0/P1. Offene P0/P1-Befunde im Spielumfang: **keine bekannt** (ALPHA-02 bis -06). Offen sind **Gates** (nicht „Known Issues“), die die Veröffentlichung blockieren, bis sie erledigt oder ausdrücklich per Scope-Entscheidung geändert sind:

| Gate | Stand | Was die öffentliche Liste dazu sagt |
|---|---|---|
| B-02 / A6-01 Windows auf echtem Windows | **erledigt: Handtest des Inhabers abgenommen 2026-11-30** (**Windows 11, AMD Radeon 780M iGPU**; Testumfang nicht erfasst; auf der finalen Fassung wiederholen) | Abschnitt „Platform status“ nennt es als **Tatsache**. Das Windows-ZIP wurde vom Inhaber auf echtem Windows abgenommen; die öffentliche Zeile nennt Windows 11 und AMD Radeon 780M |
| B-04 Controller nur ein echtes Gerät | als Aussage begrenzt („getestet mit 8BitDo Ultimate 2C unter Linux“) | „Platform status“; Xbox/PlayStation ungetestet |
| B-05 Leistung nur eine Hardware | als Aussage begrenzt | Known Issue 2 und „Not tested“ |
| Hören (A-20/A-21) | offen | Known Issue 8 und „Not tested“ |

## 2. Öffentliche Known Issues mit Beleg

| # | Inhalt | Schwere | Beleg | Workaround/Aussage |
|---|---|---|---|---|
| 1 | Hänger bei fremder Last (ein Kern ausgelastet; 118–133 → 60–67 fps, größtes Bild 376 ms in einem Test mit lokalem Modellserver) | P2 | A5-03, [performance-report.md](performance-report.md) §3 | schwere Programme schließen; Grafikstufe senken (Einstellungen → GRAPHICS) |
| 2 | Leistung nur auf einem Rechner gemessen (1080p/HIGH 81–93 fps, 720p/LOW 108–133 fps, Radeon 890M, CPU 2,0 GHz begrenzt) | P2 | ALPHA-05 | niedrigere Stufe; Spieler sollen Hardware melden |
| 3 | Nur Englisch | P2 | D-02, E-8 | — |
| 4 | REDUCED BRIGHT EFFECTS wirkt nicht auf Strecken-Partikel | P2 | D-09 (S3 F-3) | REDUCED STAGE FLASHES / MOTION nutzen |
| 5 | Frostfire Run, letzte Runde: 1–2 KI-Karts verfehlen den Hellfire Leap und werden zurückgesetzt | P3 | A2-03 (Saat 303, 404, 505) | keine nötig |
| 6 | Boxengasse Thunderforge/Frostfire: Knick von etwa 60° in der KI-Route zu Box 1 und 2; Bildeindruck nicht beurteilt | P3 | A2-07 | keine |
| 7 | Gespeicherte Riff-Rewind-Highlights sind an die exakte Spielversion gebunden (laden nach einem Update nicht mehr) | P2 | Code `game/core/rewind/storage.lua` (`game_version`-Prüfung) | vorher ansehen/sichern |
| 8 | Klang nicht gehört; Musik von Cathedral Circuit (`w01_03_into_the_cathedral`) beginnt 15,9 dB leiser, als sie endet: Pegelsprung am Wrap nach 3,3 min | P2 | D-08, O-18 | Lautstärke senken (Einstellungen → AUDIO, z. B. QUIET) |
| 9 | Framework-Tastaturmodul erscheint als „Gamepad ohne Zuordnung“, Hinweis „NO CONTROLLER MAPPING“ | P3 | ALPHA-03 §1 | ignorieren |
| 10 | Streckenname: Spiel „Cathedral Circuit“, Musik und Devlog „Into the Cathedral“ | P3 | D-11 | — |

„Not tested“-Liste (öffentlich): andere Windows-Versionen und -Hardware, Ubuntu 22.04, NVIDIA/Intel, Xbox/PlayStation/Steam Deck/Bluetooth, über 1920×1080, Ultrawide, lange Rennen mit Regen/Schnee über alle Strecken, Co-op auf echten Controllern, Hören; außerdem die Lesbarkeit von HUD-Texten über dem Rennbild (A3-04: Messwert 2,2–4,3:1, Messhilfe über bewegtem 3D-Bild unzuverlässig, kein menschliches Urteil).

## 3. Bewusst **nicht** übernommen (und warum)

| Befund | Grund |
|---|---|
| A3-01 Pause-Dialog: Doppelbestätigung auf RETRY einmal ohne Wirkung unter Last | nicht wiederholbar, Entwicklungsmaschine unter Last; P3, kein Spielerbefund |
| A3-07 Neustart des Spiels beim Wechsel des Anzeigemodus, 2 Skriptfehler im Log | nur im Entwicklungsstart (`racing.project_arg`) belegt; im Release nicht beobachtet |
| A6-09 Vulkan ohne DRI3 (Xvfb) beendet sich ohne Meldung | nur exotische X-Server/Testumgebung |
| A2-04, A2-05, A2-09, A4-*, A5-04/05/06, A6-07/08/10 | Werkzeug- und Messbefunde, kein Spielerbefund |
| B-01 Sprint 4 PARTIAL, B-03 Rechte, A6-04/06/11 | Gates/Rechtsfragen, keine Spielfehler (siehe ALPHA-06) |
| D-03, D-04, D-05, D-12, D-13, D-14, D-15 | Prozess- und Dokumentationspunkte |

## 4. Pflege

Eine Zeile wird nur aufgenommen, wenn sie **reproduziert oder gemessen** wurde (Beleg in der Zeile). Meldungen von Testern kommen zuerst ins Triage-Protokoll ([triage-workflow.md](triage-workflow.md)); in die Liste gelangen sie erst nach der Reproduktion. Beim Beheben eines Befunds fliegt die Zeile in beiden Fassungen raus. Ein P0/P1 wird nie eingetragen, sondern behoben oder als Gate geführt.
