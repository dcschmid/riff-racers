# Belege zu AP-23 (Langzeittest und vollständige VFX-Regression)

Beschreibung, Regeln, Zahlen und Befehle: [`../10-regression-tests.md`](../10-regression-tests.md), Teil A.

| Datei | Inhalt |
|---|---|
| `freeze-static.json` | die 502 Dateien des Sprints gegen die geschützten Bereiche (RT-01) |
| `freeze-headless.json`, `freeze-headless-pits.json` | die 32 Vergleiche des Hashes des Rennzustands: Basis `f4e953f` gegen HEAD und HEAD gegen HEAD mit der Effektschicht (RT-02, RT-03) |
| `freeze-engine.json` | Engine alt gegen neu je Strecke mit den zwei A/A-Kontrollen (RT-04) |
| `soak/<Lauf>.json` | alle Schnappschüsse eines Langzeitlaufs (Engine-Zähler, Hörer, Szenengraph, PSS/GPU, neue Log-Meldungen), `soak/<Lauf>.report.md` der Bericht mit den Regeln R1 bis R10 (und R8b); `soak/driver-<Fahrer>.*` die zwölf Einzel-Sitzungen |
| `freeze-static-final.json`, `freeze-headless-final.json` | die Wiederholung des Freeze am Endstand nach dem Fix F-01 (10 von 10 Vergleichen) |
| `audio/audio-<Lauf>.json` | die fünf Audio-Pegel-Läufe (Basis ×2, HEAD ×2, HEAD mit abgeschalteter Arena), A.5.4 |
| `rewind/<Strecke>.json` | die Riff-Rewind-Wiedergabe in der Engine nach dem Fix (Razorline Riot, Iron Chorus: Vulkan; Cathedral of Ash: OpenGL), `raw/rewind-<Strecke>-engine.log.gz` ihre Engine-Logs |
| `raw/freeze-headless-logs.tar.gz` | die 48 Hash-Protokolle (eine Zeile je Rennsekunde) |
| `raw/freeze-engine-cap.tar.gz` | die 10-Hz-Zeilen und Ereignisse der Engine-Läufe (je Strecke Basis, HEAD, zwei Kontrollen) |
| `raw/soak-<Lauf>-engine.log.gz` | Engine-Logs der Läufe `standard`, `repeat`, `repeat-baseline`, `pits` |
| `raw/F-01-rewind-error.txt` | die Meldung des Fundes F-01 aus dem Engine-Log |
| `pictures/` | Montagen der Restart-Bilder (dritter Besuch aller Strecken; drei Besuche Iron Chorus samt dem Bild aus dem alten Anzeigepuffer) |

Die Läufe `same-at-<Commit>` sind Zwischenstände der AP-22-Bisektion (`build/ap22/tree_<Commit>`), `*-baseline` der Stand `f4e953f`. Der Bericht eines Laufs entsteht mit `python3 tools/vfx_soak_report.py report <Verzeichnis>`.
