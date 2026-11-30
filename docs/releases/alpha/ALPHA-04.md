# ALPHA-04 — Audio, Music & Particle FX QA

Datum: 2026-11-29 · Branch `demo` · Basis `6189b21a` (ALPHA-03, gepusht). **Kein Spielcode, keine Konfiguration und kein Asset geändert**; dieses WP besteht aus Messläufen, Berichten und der Rechteübergabe. Es wurde nichts über die Lautsprecher abgespielt und keine Audio-Senke angelegt.

**WP-Status: PASS mit Auflagen für die messbaren Ziele; die Hör- und Rechtsziele sind OFFEN.** Audio und FX sind in echten Rennen über alle fünf Strecken stabil gemessen (0 übersteuerte Samples, keine Stille im Rennen, kein Audio-Leak, Reduktionsoptionen und Audio-Einstellungen wirksam, Partikeldichte weit unter den Grenzen). **Nicht erfüllt, nicht durch Arbeit zu lösen:** (1) **nichts ist gehört** (nur der Inhaber kann hören), (2) **15 von 132 Laufzeitklängen stehen auf Lizenzstufe REVIEW** und blockieren die Veröffentlichung (G09), (3) die Flackerprüfung der Engine ließ sich nicht erneut messen (Aufnahme ungültig).

Artefakte: [audio-fx-matrix.md](audio-fx-matrix.md) (Audio-/FX-Matrix) · [rights-inventory.md](rights-inventory.md) (Rechteinventar/Assetliste für ALPHA-06) · Rohdaten und Logs in [artifacts/alpha04/](artifacts/alpha04/) · [defects.md](defects.md) Abschnitt F.

## 1. Abhängigkeit

ALPHA-01 und ALPHA-02 `PASS mit Auflagen` (gepusht), ALPHA-03 ebenso. Sprint-4-Audioartefakte vorhanden und unverändert (`docs/engineering/audio-sprint-4/`; die Asset-Liste wurde neu erzeugt und ist byte-gleich mit der von S4-40, 132 Dateien, 0 Hash-Abweichungen). Sprint 4 selbst ist `PARTIAL` (Hören und Lizenzen offen); diese Reste sind hier die Auflagen.

## 2. Tatsächliche Änderungen

Keine am Spielcode. Neu: [audio-fx-matrix.md](audio-fx-matrix.md), [rights-inventory.md](rights-inventory.md), `artifacts/alpha04/` (Lebenszyklus-Bericht und -Log, Mischungsmessungen, Partikelzählung, UI-Klang-Probe, Audio-Optionen-Probe, Asset-Listen), Ergänzungen in `defects.md` und `scope-matrix.md`.

## 3. Ausgeführte Befehle und Ergebnisse

Umgebung: Linux, Debug-Engine, Radeon 890M, `gamescope --backend headless` (Lebenszyklus, Mischung, Partikelzählung) bzw. Xvfb (Oberflächenproben); Ton in OpenAL-`wave`-Datei oder `null`-Gerät. Die Maschine war nicht ruhig (fremde Last durch einen lokalen LLM-Server und den Browser): Messungen von **Bildraten und Laufzeiten sind darum nicht verwendet**, nur Lautheit, Spitzen, Zustände und Zähler.

| Befehl | Ergebnis |
|---|---|
| `tools/audio_pipeline/life_journey.py boot` / `tour --cycles 10` / `finish` (+ `finish` ×2 wiederholt), Auswertung mit `life_report.py` | **boot** 21 Messpunkte, 0 Befunde; **tour** (10 Streckenwechsel, 308 Messpunkte), 0 Befunde; **finish** 1 Befund `CROSSFADE_REST` im ersten Lauf (Siegesfanfare, siehe A4-01), 0 in zwei Wiederholungen. Stimmen höchstens 17, Schleifen höchstens 15, 0 unverwaltete Instanzen, 0 doppelte Stimmen, 0 Abspielfehler |
| `bench_ab.py run --display headless --max-wait-h 0 --only AB-01…AB-05 --reps 1` (ohne Ruhegate: nur Lautheit/Spitze gewertet) | 5 Rennfenster (90 s, 12 Fahrer): −22,3 / −22,6 / −22,6 / −22,6 / −23,0 LUFS, Spitze −6,5 … −9,8 dBTP, **0 übersteuerte Samples**, keine Stille, 0 Skriptfehler. Die Aufnahmen gelten **nicht** als abgenommene Messungen (Ruhegate nicht erfüllt, Zeitwerte verworfen) |
| `world_mix.py capture --mode racemusic` ×5 Strecken (volles Rennen mit Musik bis zu den Ergebnissen) | 267,6 / 267,6 / 337,8 / 323,8 / 330,0 s; −24,4 … −25,4 LUFS, Spitze −7,9 … −8,6 dBTP, **0 übersteuerte Samples**, 0 Skriptfehler, Stille nur in den ersten 1–5 s |
| `tools/audio_pipeline/ui_flow_probe.py` | UI-Klänge: Tippen 8/8, gehaltene Richtung und gehämmerte Bestätigung vom Begrenzer gebremst, UI-Lautstärke 0: 0 gestartet |
| `tools/audio_pipeline/access_ui_probe.py` | **PASS**: `reduced_dynamics=MODERATE`, `stereo_width=NARROW`, `engine_level=80%` in der echten Oberfläche, nach Neustart zurück |
| `./tools/defold settings-save-smoke` | **PASS** (hostile, old, partial) |
| `tools/vfx_field_census.py run` ×5 Strecken (100 s) | Partikeleffekte höchstens 9–26, Funkenpool ≤ 18/18, Draw Calls ≤ 330, 0 Engine-Fehler (`particle-census.json`) |
| `tools/vfx_flash_scan.py run` (std/reduced ×5) | **UNGÜLTIG**: die Aufnahme unter `gamescope` bestand nur aus schwarzen Bildern (alle Werte 0); verworfen, **NOT RUN** (A4-02) |
| `final_audit.py assets` (Neuerzeugung der Laufzeit-Asset-Liste) | 132 Klänge, 117 CLEAR, 15 REVIEW, 0 Hash-Abweichungen, 0 Herkunft unbekannt |
| Voll-Validierung | **nicht wiederholt**: kein Code seit ALPHA-02 geändert; ihr Ergebnis (142 Lua-Module, 1438 Python-Tests; darin `AUDIO CONTRACT`, `AUDIO TYRES`, `vfx_*`, `vfx_comfort`, `vfx_visibility`, `WEATHER *`) gilt unverändert |

Nicht gelaufen und warum: `audio-smoke` (nimmt über PipeWire auf; der isolierte Testweg von S4-38 legt eine temporäre Senke in der Sitzung des Inhabers an und braucht dessen frische Zustimmung), `pit_stop_run.py` (Sitzung des Schreibtischs), Hören, Windows, Release-Engine.

## 4. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Audio- und FX-Kernereignisse zuverlässig in freigegebenen Rennen; kein dauerhafter Audio-Leak oder spielverhindernder Effekt | **erfüllt (gemessen)**: Musik an jedem Bildschirm und auf jeder Strecke, 0 Leaks, 0 Doppelstimmen, 0 Clipping, keine Stille im Rennen, Partikel weit unter den Grenzen. **Einschränkung:** nichts gehört; Flackerprüfung nicht neu gemessen (Sprint-3-Ergebnis gilt, der FX-Code ist unverändert) |
| Master/Mute und vorhandene Accessibility-Optionen wirksam | **erfüllt für die Optionen** (Audio-Optionen in der echten Oberfläche, Reduktionsoptionen in `calm-smoke`, Kontrakt-Tests), **Einschränkung:** eine Aufnahme mit Master = 0 im laufenden Spiel ist **NOT RUN**; Master/Mute sind nur über den Modulkontrakt und die UI-Lautstärke-0-Probe belegt. REDUCED BRIGHT EFFECTS wirkt nicht auf Strecken-Partikel (bekannt, D-09) |
| Rechteinventar mit identifizierten Quellen übergeben; ungeklärte Rechte blockieren Veröffentlichung | **übergeben** ([rights-inventory.md](rights-inventory.md)): jede der 132 Dateien hat Quelle, Lizenz und Stufe; **15 REVIEW-Dateien blockieren G09**, bis der Inhaber A-10/A-12 entscheidet oder die Dateien herausgenommen werden |

## 5. Manuelle Tests

| Test | Ergebnis |
|---|---|
| **Hören** (Klang, Mischung, Geschmack, Kopfhörer/Lautsprecher/Mono, längere Sitzung); Hörprotokoll A-21; „Spiel gibt jetzt Ton“ A-20 | **NOT RUN** (nur der Inhaber kann hören; 7 vorbereitete Hörproben `LT-00…LT-07` liegen unter `build/s438/listening/`) |
| Rennen mit Ton am echten Gerät (Lautsprecher/Kopfhörer) von Hand | **NOT RUN** |
| Sichtprüfung der Effekte (Flackern, Dichte, Lesbarkeit) durch einen Menschen | **NOT RUN** |
| Sichtprüfung „Powered by Stability AI“ im Abspann (O-10) | **NOT RUN** |
| Windows, Release-Engine | **NOT RUN** |

## 6. Verbleibende Risiken

- **Ungehörtes Audio:** 14 Musikstücke (darunter zwei Final-Lap-Stücke), 12 Schleifen ohne Prüfvermerk, Hörproben aller Pakete; die Cathedral-Schleife springt am Wrap um 15,9 dB (O-18). Die Messungen sagen nichts über Klang, Geschmack oder Ermüdung.
- **Lizenzen (G09):** L21 (5 Dateien) hängt an einer Registrierung, die nur der Inhaber ausführen kann; L30/L36/L37 sind geringe bis mittlere Herkunftsrisiken. Ohne Entscheidung kein Release-Gate.
- **Flackern nicht neu bewiesen:** Sprint 3 belegt 24 Filme ohne Überschreitung, der FX-Code ist unverändert; ein Beweis auf dem Kandidaten steht aus.
- **Kein Release-Engine-Test, kein Windows:** Ton und FX nur mit Debug-Engine unter Linux gemessen.
- **Lautheit der Musik:** Rennen mit Musik liegen 1–2 LU unter den Rennfenstern ohne Musik; ob die Musik im Spiel zu leise oder zu laut wirkt, ist eine Hörfrage.
- **Wetter-Meshes** ohne Registerzeile (A4-05): Dokumentationslücke.

## 7. Folgeaufgaben

1. **Inhaber:** Hörprobe der sieben Stimuli (`listening_protocol.py play`), A-20/A-21 beantworten; A-10 (Stability-Registrierung) und A-12 (Motorschleifen) entscheiden — oder die 15 REVIEW-Dateien aus dem Alpha-Bundle nehmen lassen (ich kann das als kleinen Schritt in ALPHA-06 vorbereiten, ohne Qualitätsurteil).
2. **Optional, mit Zustimmung für ein sichtbares Fenster:** die Flackerprüfung (`vfx_flash_scan.py`) im privaten Xwayland (10 × 45 s) wiederholen.
3. **ALPHA-06:** Register um die Wetter-Meshes, `THIRD_PARTY_NOTICES.txt` gegen die Liste prüfen, `final_audit.py assets` auf dem Release-Bundle.

## 8. Commit-Referenz

Basis `6189b21a`; die Berichte stehen im Commit dieses WP (`git log --oneline -3`). Kein Code betroffen; Rollback mit `git revert <Commit>`.
