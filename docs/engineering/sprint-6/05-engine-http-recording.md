# Engine-HTTP-Aufnahme (Phase E)

Stand: 2026-11-12. Quelle der Schemas: `GET /openapi.json` der **laufenden** 1.14.1-Debug-Engine (gemessen), nicht das Handbuch (das nennt `/recording/files/{id}` nicht als Route
und gibt keine Feldschemas). Client: `tools/dev_lib/recording.py`, Ablauf: `tools/dev_lib/capture.py`, Kommando `./tools/dev record`.

## 1. Discovery (keine festen Ports)

Die Engine läuft mit `DM_SERVICE_PORT=dynamic`; der Port steht im Log: `INFO:ENGINE: Engine service started on port N` (und `OpenAPI: http://localhost:N/openapi.json`).
`tools/dev_lib/common.py` liest ihn aus dem Log. Port `8001` gehört auf dieser Maschine TinyContext und wird nie benutzt oder freigegeben.

## 2. Gemessene Endpunkte und Schemas

| Methode/Pfad | Header | Body | Antwort |
|---|---|---|---|
| `GET /recording/capabilities` | – | – | `version, instance_id, supported, audio, backend, format, codec, minimum_platform_version, unsupported_reason, max_fps` (hier: `supported:true, audio:false, backend:openh264, mp4/h264, max_fps:60`) |
| `GET /recording/status` | `X-Recording-Instance` (optional) | – | `instance_id, operation_id, state (idle/starting/recording/stopping/complete/failed), pending, supported, active, finalized, audio, width, height, fps, *_time_us, failure, file{id,url,state,size,sha256}|null` |
| `POST /recording/start` | `X-Recording-Instance` **Pflicht** | `{fps 1..60, audio bool}` (keine weiteren Felder erlaubt) | 202 + Status mit neuer `operation_id`; 409 belegt, 410 veraltete Instanz, 501 nicht unterstützt, 507 Dateilimit |
| `POST /recording/stop` | `X-Recording-Instance` **Pflicht** | `{operation_id}` (Pflicht) | 202 + Status; 409 noch nicht stoppbar, 410 veraltete Operation |
| `GET /recording/files/{id}` | `X-Recording-Instance`, `Range` | – | `video/mp4` (200/206); 409 Datei noch in Vorbereitung |
| `DELETE /recording/files/{id}` | `X-Recording-Instance` **Pflicht** | – | 204 (gibt die Engine-Kopie frei) |

Der Dienst wählt **Pfad, Größe und Auflösung selbst** (nativ). HTTP-Aufnahmen haben einen Download-Beleg (`file`), Lua-Aufnahmen einen lokalen Pfad und `file: null`.

## 3. Ablauf in `capture.record()`

`capabilities` → Preflight (`supported`; **keine fremde Aufnahme**: ist `pending` oder `active`, bricht das Werkzeug ab und stoppt nichts; Ausgabeverzeichnis beschreibbar; ≥ 1 GiB frei) →
`start` (202) → warten bis `pending=false` und `active=true` (`operation_id` wird bei **jeder** Antwort verglichen; ein Wechsel = anderer Controller = Abbruch) → aufnehmen →
`stop(operation_id)` → warten bis `pending=false`, `finalized=true` **und** `file.state=complete` (nur `state:"complete"` genügt nicht) → Download → Größe **und** SHA-256 gegen den Beleg →
`DELETE` der Engine-Kopie erst nach erfolgreicher Prüfung → ffprobe/ffmpeg-Prüfung → `*.capture.json` mit Beleg, Medien-Befund und Zeiten.
Eine beschädigte Datei wird als `*.mp4.corrupt` zurückgelegt, die Engine-Kopie bleibt erhalten, das Werkzeug meldet den Fehler.

## 4. Konfliktfreie Steuerung (Lua und HTTP teilen einen Recorder)

* Höchstens eine Aufnahme: die Engine antwortet 409; der Client startet nie eine zweite und stoppt nie eine fremde.
* Startet der Lua-Recorder, während HTTP aufnimmt, lehnt die Engine ab; die Lua-Zustandsmaschine meldet `ERROR` mit dem Engine-Grund (kein Absturz, nächster Versuch möglich).
* `recorder.stop()` (Lua) beendet auch eine HTTP-Aufnahme; der HTTP-Client erkennt das am Statuswechsel und wartet auf die Finalisierung.
* Eine Lua-Aufnahme hat **keinen** HTTP-Download-Beleg; ihr Pfad kommt aus dem `RR_REC`-Ereignis.

## 5. Geprüft

| Prüfung | Art | Ergebnis |
|---|---|---|
| Voller Zyklus gegen die echte Engine (`./tools/dev record`), 1280×720, mehrfach | Laufzeit | start → active → stop → finalized in **0,11 s** nach `stop`; Download verifiziert (Größe + SHA-256); MP4 dekodierbar |
| Protokollverhalten: Instanz-Header Pflicht, veraltete Instanz/Operation → 410, zweiter Start → 409, kaputter Download wird verworfen, `complete` ohne fertige Datei wird nicht geladen | `tests/test_dev_tools.py` gegen einen **simulierten** Dienst (nur Vertragsnachbau, kein Engine-Beweis) | 7 Tests grün |
| Zeitlimit-/Fehlerwege | Unit | `wait_*` meldet Fehler statt Erfolg |

## 6. Sicherheit

* Der Engine-Service lauscht auf `0.0.0.0` und enthält `POST /post/@system/run_script` (kompiliertes Lua an die laufende Engine, 1024 Byte) und `/post/@system/exit`. Das ist **Engine-Verhalten jedes
  Debug-Builds**, nicht von uns hinzugefügt; es gibt keine Authentifizierung und keinen Loopback-Schalter.
* Gegenmaßnahme: alle `tools/dev`-Kommandos laufen im privaten Netz-Namespace; fehlt `unshare -rn`, startet nichts (Exit 2). Release-Engines enthalten den Dienst nicht (`10-release-verification.md`).
* Keine geheimen Werte in Logs/Berichten: `bugreport.sanitize` entfernt Home-Pfad, Hostnamen, `token/secret/password/api_key=…` und E-Mail-Adressen (Test).
