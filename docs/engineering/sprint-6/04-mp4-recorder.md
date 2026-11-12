# Native MP4-Aufnahme (Phase D)

Stand: 2026-11-12. Engine: Defold 1.14.1 Debug (Vulkan, Radeon 890M, nested Xwayland, 1280×720, CPU auf 2,0 GHz gedeckelt). Alle Zahlen sind gemessen (Quelle: `build/dev/…`, Werkzeug
`./tools/dev record | lua-record | perf`), Zahlen anderer Maschinen/Einstellungen sind **nicht** übertragbar.

## 1. Bausteine

| Teil | Datei | Aufgabe |
|---|---|---|
| Zustandsmaschine | `game/app/devtools_recorder.lua` | IDLE → STARTING → RECORDING → STOPPING → COMPLETED, ERROR von überall; injizierte API/Uhr/Dateisystem (testbar ohne Engine) |
| Fassade | `game/app/devtools.lua` | existiert nur in Debug-Engines mit `--config=racing.devtools=1`; Taste **End** = Aufnahme starten/stoppen, **Entf** = Marker |
| Aufnahmeprofile | `PROFILES` | `bug`: 30 fps, ohne Audio · `trailer`: 60 fps angefragt, ohne Audio (Auswahl `racing.devtools_profile`) |
| HTTP-Weg | `tools/dev_lib/recording.py`, `capture.py` | siehe `05-engine-http-recording.md` |
| Medienprüfung | `tools/dev_lib/media.py` | ffprobe/ffmpeg: Codec, Auflösung, Dekodierbarkeit, Zeitstempel, doppelte Bilder, Bildinhalt |

Regeln der Zustandsmaschine (Unit-Test `tests/devtools.lua`, 54 Prüfungen, und Laufzeittest gegen die echte Engine):

* `recorder.start()` heißt nur „angenommen“ → Zustand **STARTING**; erst `EVENT_STARTED` → **RECORDING**; die Datei gilt erst nach `EVENT_STOPPED` (**COMPLETED**).
* Doppelter Start (STARTING/RECORDING/STOPPING) wird abgelehnt und erreicht die Engine nicht; doppelter Stop ebenso.
* Ein Stop während STARTING wird gehalten und nach `EVENT_STARTED` gesendet — `recorder.stop()` geht nie in eine ausstehende Startoperation.
* Jede Aufnahme hat eine Seriennummer; ein verspäteter Callback einer älteren Aufnahme wird ignoriert (kein falscher Erfolg).
* Zeitlimits: STARTING 15 s, STOPPING 60 s ohne Ereignis → **ERROR** (nie COMPLETED).
* Engine-seitiger Stopp (Fenstergröße, HTTP-Client) → COMPLETED mit `stopped_by:"external"`.
* Besitzer zerstört (Engine-Ende ohne Lua-Callback) → Zustand `unconfirmed` im Log, nie ein Erfolg.
* Dateiname aus echten Daten und erstem freien Zähler, **nie überschrieben**: `RR_2026-11-12_ironchorus_mikablaze_bugreport_001.mp4` (Datum, Strecke, menschlicher Fahrer, optionales Szenario, Profil).
* Vor dem Start: Ziel beschreibbar (Probe-Datei); sonst ERROR ohne Engine-Aufruf. Freier Speicher: Lua hat dafür keine API → prüft nur der Python-Weg (≥ 1 GiB).

## 2. Laufzeitnachweise (echte Engine, XTest-Tasten im privaten Display)

| Fall | Ergebnis |
|---|---|
| Start (End) → Marker (Entf) → Stop (End) → zweite Aufnahme (Zähler 002) | beide Zyklen vollständig, Seriennummern 1 und 2, Dateien dekodierbar, 1280×720, H.264 |
| Stop direkt hinter dem Start (40 ms) | STARTING → RECORDING → STOPPING → COMPLETED ohne Fehler (2-Frame-Datei) |
| Fenstergröße während der Aufnahme (1280×720 → 1000×600) | Engine finalisiert selbst: COMPLETED `stopped_by:"external"`, Datei gültig (27 Frames, 1280×720); die nächste Aufnahme hat 1000×600 |
| Verzeichnis nicht beschreibbar (`/proc/no_such_dir`) | ERROR „not writable …“ **vor** dem Engine-Aufruf, keine Datei, Spiel läuft weiter, weiterer Versuch möglich |
| Lua-Start während eine HTTP-Aufnahme läuft | siehe `11-test-results.md` (Konfliktfall) |
| Quer durch Rennende/Szenenwechsel | `lua-record --case race-end`, siehe `11-test-results.md` |
| Release-Engine / nicht unterstützt | `recorder`-Modul fehlt → „Recorder unavailable“, Zustand bleibt IDLE (Unit-Test + `10-release-verification.md`) |

## 3. Qualität: was die native Aufnahme hier wirklich liefert

`ffprobe` über die gelieferten Dateien (Pakete, Zeitstempel, Dekodierung):

| angefragt | geliefert (effektive fps) | Median-Abstand | Bemerkung |
|---|---:|---:|---|
| 10 fps | **2,75** | 398 ms | |
| 30 fps (Profil `bug`) | **6,0 – 9,7** (typisch 8) | 93 – 131 ms | in mehr als zehn Läufen gemessen |
| 60 fps (Profil `trailer`) | **≈ 9,0** | 111 ms | |

Die Rate hängt **nicht** ab von: Auflösung (1280×720 → 7,6 · 960×540 → 9,7 · 640×360 → 6,0 fps), Grafik-Backend (OpenGL 8,7), sichtbarem Desktop-Fenster statt privatem Display (8,3), Spielschleifen-Begrenzung
(`display.vsync=0 display.update_frequency=30`: 8,2). Das Spiel selbst läuft während der Aufnahme mit ≈ 45–100 fps weiter; der Recorder arbeitet im Hauptthread (kein anderer Thread über 0,05 Kerne),
verlängert das 95. Perzentil der Bildzeit von ≈ 14 auf ≈ 35 ms und erzeugt trotzdem nur ≈ 8 Bilder/s. Container: H.264 Constrained Baseline, yuv420p, **variable** Bildrate (Zeitstempel unregelmäßig),
ohne Tonspur. `ffmpeg … -f null` meldet bei solchen Dateien „non monotonically increasing dts“-Zeilen; das ist ein Zeitstempel-Hinweis des Null-Muxers, kein Bitstream-Fehler — die Prüfung dekodiert deshalb
in Rohbilder (0 Fehler in allen Dateien).

**Folgerung (ehrlich):** Die Aufnahme ist für **Bugreports** brauchbar (gültiges, dekodierbares Video mit korrektem Inhalt; Bewegung sichtbar, aber ≈ 8 Bilder/s), erfüllt aber die Zusage „30 fps“ auf dieser Maschine
**nicht** und ist für Trailer ungeeignet. Das 60-fps-Profil bleibt als angefragtes Profil bestehen, wird aber nie als erreichte Qualität ausgegeben; jede Aufnahme trägt die gemessene effektive Rate im Beleg
(`*.capture.json` → `media.timing.effective_fps`). Ursache: nicht geklärt (innerhalb der Engine; die Latenz je aufgenommenem Bild liegt bei ≈ 100 ms). Sie wurde nicht durch Eingriffe in `game.project` umgangen.

**Trailer-Weg (gemessen):** `ffmpeg -f x11grab` auf dem privaten nested-Display liefert bei 1280×720 **60,00 fps, 480/480 Frames, 100 % eindeutige Bilder, 0 Dekodierfehler** (8 s, `libopenh264`, 12 Mbit/s)
bei laufendem Spiel mit ≈ 100 fps. Das ist der Standardweg des Capture-Studios (`07-gameplay-capture.md`).

## 4. Speicher und Dateien

* HTTP-Aufnahmen: 12 s ≈ 3,9 MB (7,6 fps); die Engine hält höchstens 128 Dateien (`DELETE` nach der Prüfung gibt sie frei). Resident-Speicher des Spiels wächst im 60-s-Aufnahmefenster um +33 MiB (ohne Aufnahme +10 MiB; Gruppe B, `09-performance.md`).
* Lua-Aufnahmen bleiben nach Engine-Ende auf dem Datenträger; Ort: `racing.devtools_dir`, sonst `sys.get_save_file("riff_racers_dev", …)`.
* Videos werden **nicht** eingecheckt: `build/dev/` liegt unter `/build/` (ignoriert), `bugreports/` und `captures/` stehen in `.gitignore`.
