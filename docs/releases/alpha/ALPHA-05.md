# ALPHA-05 — Performance & Hardwarekompatibilität

Datum: 2026-11-30 · Branch `demo` · Basis `3a9f4ec4` (ALPHA-04, gepusht). **Kein Spielcode, keine Konfiguration und kein Asset geändert**; dieses WP besteht aus Messläufen, Auswertung und Bericht. Die Zahlen stehen in [performance-report.md](performance-report.md), die Rohdaten in [artifacts/alpha05/](artifacts/alpha05/).

**WP-Status: PASS mit Auflagen für das Gemessene; die Plattform- und Hardware-Abdeckung ist OFFEN (Blocker für Windows und für jede Aussage über schwächere Hardware).** Auf dem einzigen verfügbaren Gerät (Linux, Radeon 890M, integrierte GPU, CPU auf 2,0 GHz begrenzt) sind der **vorgeschlagene** Grenzwertsatz erfüllt (Mittel ≥ 60 fps in 1080p/HIGH, ≥ 30 fps in 720p/LOW, 1 %-Low ≥ 30 fps, keine Bilder über 100 ms) und die 32-Minuten-Dauerprobe fehlerfrei; der **strenge** Kandidat „60 fps auch als 1 %-Low“ ist **nicht** erreicht. Weil kein Grenzwert vereinbart ist (E-6) und weder Windows noch eine Release-Engine im Rennen noch eine zweite Hardware messbar waren, ist das Kriterium „vereinbarte Grenzwerte auf den angekündigten Profilen erreicht“ **nicht abschließend erfüllbar**. B-05 bleibt offen (teilweise gemessen).

Artefakte: [performance-report.md](performance-report.md) (Bericht mit Profilen, Methode, Messwerten, Dauerprobe, Schwellenwert-Vorschlag, Grenzen) · [artifacts/alpha05/](artifacts/alpha05/) (`runs.csv` 37 gewertete Läufe, `runs-superseded.csv` 33 verworfene, `summary.json`, `raw/` je Lauf, `stress/`, `tools/`) · [defects.md](defects.md) Abschnitt G · [scope-matrix.md](scope-matrix.md) (Plattformzeilen).

## 1. Abhängigkeit

ALPHA-01 bis ALPHA-04 `PASS mit Auflagen` (gepusht, Stand `3a9f4ec4`). E-6 (Schwellenwerte erst nach der Release-Engine-Messung) wurde in ALPHA-01 „gemäß Vorschlag übernommen“; diese Messung ist im Rennen nicht möglich (§6), die Schwellenwerte bleiben deshalb ein **Vorschlag**. E-5 (wer testet auf Windows) ist weiter offen.

## 2. Tatsächliche Änderungen

Keine am Spielcode und an den Spielwerkzeugen. Neu: [performance-report.md](performance-report.md), `artifacts/alpha05/` (Rohdaten, Auswertungsskripte, Aufrufe), Ergänzungen in `defects.md` (Abschnitt G, B-05) und `scope-matrix.md` (Plattformzeilen). Die Messhilfe `bench_profile.py` (Auflösung/Qualität als Überschreibung) liegt nur unter `artifacts/alpha05/tools/`, nicht in `tools/`: sie ändert das Protokoll von `tools/audio_pipeline/bench_ab.py` nicht.

**Optimierung: keine.** Der gemessene Engpass ist der Haupt-Thread (0,97 Kerne, GPU 18–49 %), aber kein vereinbarter Grenzwert wird von einem Messwert verfehlt; ein Eingriff in den Rennkern ohne Ziel würde die in ALPHA-02 geprüften Rennen gefährden. Ein Vorher/Nachher gibt es daher nicht (die Gegenüberstellung „Fremdlast gegen ruhig“ im Bericht ist ausdrücklich keines).

## 3. Ausgeführte Befehle und Ergebnisse

Umgebung: Linux (Fedora 44, Kernel 7.3.4), Radeon 890M (RADV, Mesa 26.2.7), CPU `powersave` mit 2,0 GHz Obergrenze (Einstellung des Inhabers), Debug-Engine 1.14.1, `gamescope --backend headless`, Radeon-only-Vulkan-Loader.

| Befehl | Ergebnis |
|---|---|
| `bench_profile.py 1920 1080 HIGH run … --only AB-01…AB-05 --reps 3` (Profil P-A) | 15 Läufe auf ruhiger Maschine (ein Frostfire-Lauf ungültig wegen 64 % Fremdlast, durch einen Ersatzlauf ersetzt): **81–93 fps** im Median je Strecke (Iron Chorus 81,7 / Razorline 82,7 / Cathedral 93,0 / Thunderforge 89,0 / Frostfire 81,1), P99 21,1–25,2 ms, 1 %-Low 39,6–47,5 fps, Bilder > 33 ms 44 von 76 042 (0,06 %), **größtes Bild 58,8 ms**, GPU 31–46 %, VRAM 235 MiB, RAM 297–481 MiB, Laden bis Rennen 4,6–6,5 s |
| dasselbe mit `720 LOW` (Profil P-B) | 15 Läufe, alle gewertet (bei 4 fehlten nur die GPU-Zähler, die Bildzeiten sind gültig): **108–133 fps**, P99 17,0–20,1 ms, 1 %-Low 49,8–58,8 fps, Bilder > 33 ms 8 von 109 708 (0,01 %), größtes Bild 38,5 ms, VRAM 125 MiB |
| dasselbe mit `1080 AUTO`, 1 Lauf je Strecke (Profil P-C) | **94–103 fps**, P99 19,4–22,5 ms, größtes Bild 46,1 ms; die Automatik stellte einmal um (Ende HIGH); n = 1, höher als P-A, Ursache nicht untersucht (A5-05) |
| `life_journey.py … tour --cycles 50` (Dauerprobe, 32,2 min) | Exitcode 0; 100 Rennstarts über alle fünf Strecken, 150 Pausen, 50 Neustarts, 77 Streckenwahl-, 26 Hauptmenü-Besuche; **0 Skriptfehler, 0 Abstürze**; Speicher nach Einlaufen flach (≈ 0,1 MiB je Zyklus, Höchststand 687 MiB); Zykluszeit 38,4 s konstant; Ton-Rekorder 0 Abspiel-/Stoppfehler, Stimmen am Ende 1 |
| Erste Serie unter Fremdlast (`llama-server` 500–900 % CPU), 720p/LOW und 1080p/HIGH | **verworfen** (33 Läufe, `runs-superseded.csv`); belegen die Empfindlichkeit: 720p/LOW fiel auf 60–67 fps, 2,5–5,3 % der Bilder > 33 ms, ein Bild 376 ms |
| `./tools/validate --quick` (nach den Dokumentänderungen) | **PASS** (kein Release-Gate): 120 Lua-Module, 1387 Python-Tests OK, 269 s; die 17 langsamen Simulationsmodule und 2 lange Testdateien werden im Schnelllauf übersprungen. Die Voll-Validierung wurde **nicht** wiederholt, weil kein Code und keine Daten seit ALPHA-02 geändert sind |

Die Läufe liefen **nacheinander** (nie zwei Engines gleichzeitig) auf einer Maschine mit ≤ 12 % fremder Last (Prüfung `other_cpu_low`, größter gewerteter Wert 5,8 %). Ungültige Läufe wurden nicht still ersetzt, sondern bleiben in `runs-superseded.csv` bzw. mit `failed_checks` in `runs.csv` sichtbar. Die erste Serie lief unter Fremdlast; die Messung wurde wiederholt, nachdem der Inhaber den lokalen Modellserver beruhigt hatte.

## 4. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Vereinbarte Grenzwerte auf den angekündigten Profilen erreicht | **nicht abschließend prüfbar:** keine Grenzwerte vereinbart (E-6), keine Release-Engine im Rennen, kein Windows. Gegen den **Vorschlag** (§5 im Bericht): auf dem einen Gerät **erfüllt**; gegen den strengen Kandidaten „60 fps als 1 %-Low“: **nicht erfüllt** (1 %-Low 40–47 fps in 1080p/HIGH, 50–59 in 720p/LOW) |
| Keine reproduzierbaren schweren Hänger oder Abstürze | **erfüllt (gemessen, ein Gerät):** in 36 gewerteten 60-s-Fenstern ≤ 0,14 % der Bilder über 33 ms, größtes Bild 58,8 ms; Dauerprobe ohne Absturz und Skriptfehler. **Einschränkung:** unter Fremdlast (A5-03) treten auf diesem Gerät sehr wohl Hänger auf (bis 376 ms); das Spiel ist am Haupt-Thread gebunden |
| Daten und reproduzierbare Bedingungen vorhanden | **erfüllt:** Rohdaten je Lauf, Aufrufe, Skripte, Umgebung im Bericht |
| Integrierte-GPU-Unterstützung nur mit Nachweis | **nur für die Radeon 890M belegt** (echte iGPU, Vulkan, amdgpu-Zähler); schwächere iGPUs **NOT RUN**, keine allgemeine iGPU-Aussage erlaubt |
| Fehlender Plattform-Hardwaretest ist Blocker für diese Plattform | **Windows: Blocker** (B-02, B-05; keine Windows-Hardware, E-5). **Linux:** ein Gerät gemessen, andere GPUs/Distributionen NOT RUN |

## 5. Manuelle Tests

| Test | Ergebnis |
|---|---|
| Spielgefühl bei den gemessenen Bildraten, Frame-Pacing am echten 60-Hz-Bildschirm, vsync an | **NOT RUN** (die Messung läuft ohne Bildratenbegrenzung unter `gamescope headless`) |
| Windows (alle Messungen) | **NOT RUN** (keine Hardware) |
| Zweites Gerät / schwächere iGPU / 4-Kern-CPU / 8 GiB RAM | **NOT RUN** (nicht verfügbar) |
| CPU ohne 2,0-GHz-Begrenzung | **NOT RUN** (Systemeinstellung des Inhabers) |
| Release-Engine im Rennen | **NOT RUN** (§6) |
| Co-op/Splitscreen, Wetterrennen als Messfenster, Kaltstart | **NOT RUN** |

## 6. Verbleibende Risiken

- **Gemessen wurde mit der Debug-Engine.** Eine Release-Engine ignoriert die Entwicklungsschalter, daher ließ sich kein Rennen automatisch starten (Sprint 6, `09-performance.md` §4). Der Weg dorthin existiert aber: **MangoHud ist installiert**, `gamescope --mangoapp` loggt Bildzeiten ohne Eingriff ins Spiel; mit Tastendrücken über XTest (wie die bestehenden Menüproben) lässt sich ein Rennen eines Release-Builds starten. Das braucht einen Release-Build **des Kandidaten** — der entsteht erst in ALPHA-06 (der vorhandene `dist/` stammt aus `7b67993`). Dann kann die Release-Messung nachgeholt und E-6 abgeschlossen werden. Ohne sie bleiben die Schwellenwerte ein Vorschlag.
- **Ein Gerät, eine GPU-Familie, CPU gedeckelt.** Die 890M ist eine der schnellsten iGPUs; der Haupt-Thread (0,97 Kerne) begrenzt, die GPU hat 50–80 % Reserve. Auf Rechnern mit langsamerer CPU-Kernleistung ist mit niedrigeren Werten zu rechnen; das ist nicht gemessen. Keine Mindestanforderungen und keine Aussage „läuft auf integrierter Grafik“ aus diesen Daten.
- **Empfindlichkeit gegen Fremdlast (A5-03):** ein einzelner schwerer Hintergrundprozess halbierte die 1 %-Low-Werte und erzeugte Hänger bis 376 ms. Für die Alpha-Beschreibung sinnvoll: Hinweis „andere schwere Programme schließen“ nur dann, wenn der Inhaber es wünscht.
- **Streuung:** gleiche Einstellung schwankt zwischen Läufen um bis zu 15 %; drei Läufe je Strecke genügen für eine Größenordnung, nicht für ein Konfidenzintervall.
- **P-C (AUTO) höher als P-A (HIGH)** bei gleicher Endstufe: unerklärt, n = 1 (A5-05).
- **Dauerprobe ohne Bildzeit-Reihe:** Stottern über 32 Minuten ist nur indirekt (konstante Zykluszeit) belegt; die Bildzeit-Perzentile stammen aus 60-s-Fenstern.

## 7. Folgeaufgaben

1. **Inhaber:** E-5 (Windows-Gerät und Person). Bis dahin: Windows nicht als Alpha-Ziel ausliefern oder ausdrücklich ungetestet kennzeichnen.
2. **Inhaber, Entscheidung (E-9):** welche Ankündigung gilt — „im Mittel ≥ 60 fps“ (erfüllt) oder „60 fps als 1 %-Low“ (nicht erfüllt), und die Grenzwerte aus dem Vorschlag bestätigen oder ändern.
3. **ALPHA-06:** Release-Build des Kandidaten, danach Release-Messung mit `gamescope --mangoapp` (oder MangoHud-Log) und XTest-Menüeingabe: dasselbe Szenario, 3 Läufe je Strecke, Kaltstartladezeit; Ergebnis in `performance-report.md` ergänzen und E-6 schließen.
4. **Optional, mit Zustimmung des Inhabers:** ein Vergleichslauf ohne 2,0-GHz-Begrenzung (Systemeinstellung, nicht von mir geändert) und eine Messung mit den Hintergrundprogrammen des Inhabers im Normalbetrieb (Browser offen), um A5-03 einzuordnen.
5. Falls der Inhaber eine höhere Bildrate wünscht: Profilzuordnung des Haupt-Threads (Funktionsebene) als eigenes Paket, mit vereinbartem Grenzwert; nicht ohne Ziel.

## 8. Commit-Referenz

Basis `3a9f4ec4`; die Berichte und Rohdaten stehen im Commit dieses WP (`git log --oneline -3`). Kein Code betroffen; Rollback mit `git revert <Commit>`.
