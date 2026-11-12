# Audio für Gameplay-Aufnahmen (Phase F)

Stand: 2026-11-12. Code: `tools/dev_lib/capture_studio.py` (`NullSink`, `grab_command`), Kommando `./tools/dev capture CAP-01 --audio`.

## 1. Linux-Einschränkung

Defold 1.14.1 nimmt unter Linux nur Video auf (`capabilities.audio:false`). Der native Recorder wird deshalb **immer mit `audio=false`** gestartet (Lua-Profile und HTTP-Client erzwingen das); kein nicht unterstützter
Audio-Modus wird angefragt.

## 2. Verfahren: ein Prozess, eine Uhr

Bereits installiert und genutzt: PipeWire (`pactl`), `ffmpeg` 8.1.3 mit `x11grab` und `pulse`. Kein OBS, kein neues Framework.

1. `pactl load-module module-null-sink sink_name=rr_capture` — ein **temporäres virtuelles Ausgabegerät**. Das Standardgerät (`pactl get-default-sink`) wird vorher gelesen, nachher verglichen und notfalls
   zurückgesetzt; der Sink wird in jedem Fall wieder entladen.
2. Die Engine startet mit `ALSOFT_DRIVERS=pulse PULSE_SINK=rr_capture`: das Spiel spielt **nur** in dieses Gerät (nicht in die Lautsprecher).
3. **Ein** `ffmpeg`-Prozess nimmt `x11grab` (Bild, 60 fps) und `pulse` (`rr_capture.monitor`, Ton) gleichzeitig auf → H.264 + AAC 192 kbit/s in eine MP4. Bild und Ton teilen eine Uhr; es gibt keinen willkürlichen Offset.

## 3. Messung (CAP-01, 20 s, `--audio`)

| Größe | Wert |
|---|---|
| ffmpeg-Rückgabe | 0, keine Fehlerausgabe |
| Standard-Audiogerät vorher/nachher | beide `alsa_output.pci-0000_c2_00.6.HiFi__Speaker__sink` — **unverändert** (`default_sink_changed:false`) |
| Streams | Video 20,000 s (Start 0,000), Audio 20,000 s (Start 0,000): Startversatz 0,0 ms, Längenunterschied 0,0 ms |
| Ton nicht leer | `mean_volume −24,6 dB`, `max_volume −7,7 dB` (volumedetect) |
| Bild | 57,05 effektive fps (ohne Ton 60,0): innerhalb der 15-%-Toleranz, `verdict PASS` |

## 4. Grenzen und Status

| Punkt | Status |
|---|---|
| Synchronität | **PARTIAL.** Gemessen sind Container-Startzeiten und Längen eines Ein-Prozess-Capture. Ein unabhängiger Marker-Test (hörbarer Piepton + sichtbares Ereignis, Abgleich der Positionen) wurde **nicht** durchgeführt. |
| Pegel/Qualität des Tons | nur Pegel gemessen; Klang, Crossfades, Übersteuerung nicht beurteilt |
| Game-Audio-Forge-Assets, neue Musik | **nicht** verwendet, **nicht** erzeugt; die ACE-Step-Crossfades und das Audiosystem sind unverändert (Sprint 4). Die Aufnahme gibt wieder, was das Spiel zur Laufzeit spielt. |
| Sprachaufnahmen/Funksprüche | keine |
| Lautsprecher-Ausgabe während der Aufnahme | nicht akustisch geprüft; das Spiel war per `PULSE_SINK` auf das virtuelle Gerät gelenkt |
| Nativer Recorder + Audio | nicht möglich unter Linux (siehe §1) |
