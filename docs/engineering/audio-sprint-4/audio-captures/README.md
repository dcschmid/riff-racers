# Audio-Mitschnitte über die echte Ton-Route (S4-38)

Stand: 2026-11-28. Gehört zu `../13-qa-results.md` (Teil II). Hier liegen die **Belege** des sicheren Audio-Smoke-Tests: wie das Spiel in einen **isolierten** Testweg spielt, was dabei gemessen wurde und das **Hörprotokoll** für den Teil, den nur der Inhaber hören kann.

**Gemessen ist nicht gehört.** Alles unter „Gemessen" stammt aus Aufnahmen und Zählern. Was **NOT HEARD** heißt, hat noch niemand gehört: kein Werkzeug und kein Modell hat die Stimuli abgespielt; die Bewertung gehört dem Inhaber (`listening-protocol.md`).

## 1. Der Testweg und die Zustimmung

* **Zustimmung des Inhabers, 2026-11-28 (S4-38, Frage im Chat):** *eine* temporäre virtuelle Senke in der laufenden PipeWire-Sitzung (Name `s438_test`, Beschreibung `RiffRacersAudioTest`), nach jedem Lauf wieder entladen; das Standardgerät wird gelesen, nie gesetzt; kein bestehender Strom wird verschoben. Mehr Gerätekonfiguration ist **nicht** erfragt und nicht gemacht (Details unter F-02).
* **Route:** `dmengine` (Defold 1.14.1, Debug) → OpenAL Soft 1.24.2 (Treiber `pulse`, pro Prozess mit `ALSOFT_DRIVERS=pulse PULSE_SINK=s438_test`) → PipeWire 1.6.11 (pipewire-pulse) → Senke `s438_test` → Aufnahme ihres Monitors mit `parecord` (48 kHz, Stereo, 32 Bit Float). Das Spiel läuft unter `gamescope --backend headless` auf der Radeon 890M, im privaten Netzwerk-Namensraum (wie S4-37).
* **Erzeugt und entfernt von `tools/audio_pipeline/route.py`:** `pactl load-module module-null-sink sink_name=s438_test sink_properties="device.description=RiffRacersAudioTest priority.session=1 priority.driver=1" channel_map=front-left,front-right rate=48000`; `pactl unload-module` in `__exit__`, bei SIGTERM/SIGINT und in einem `finally` der Aufnahme; `route.py cleanup` entlädt, was ein abgestürzter Lauf zurückließ (nur Module dieses Namens). Die Senke hat die **niedrigste** Sitzungspriorität, damit keine Richtlinie sie zum Standard macht.
* **Der Wächter (`route.compare`), in jedem Lauf geschrieben (`capture.json` → `route.guard`):** Standardsenke vorher = nachher; jeder Strom, der vorher lief (Firefox), spielt nachher auf derselben Senke; die Senkenliste ist vorher = nachher; die Senke ist entfernt. Ein Lauf, der eine dieser Bedingungen verletzt, ist FAIL. **Keines der Werkzeuge ruft `set-default-sink`, `set-sink-input-mute`, `move-sink-input` oder Ähnliches auf** (`tests/test_audio_capture.py`, `Wiring`).

## 2. Gemessen (VERIFIED, Zahlen in `captures.json`, `route-log.csv`)

| Lauf | Modus | Dauer | Ergebnis |
|---|---|---|---|
| Sinus durch die Senke und zurück (`route.py probe`) | links −20 dBFS, rechts aus | 3 s | links −20,0 / rechts −78,3 dBFS: **links bleibt links**, Wächter OK |
| `access_pulse` | Optionsprotokoll (S4-35), deterministisch | 137 s | `all_ok`, 62 Werte gegen die Wave-Treiber-Fixture: **größte Abweichung 0,33 dB** |
| `field_pulse` / `field_wave` (Zwilling) | volles Feld, 2 Runden, Musikkoordinator | 541 s | Lautheit **−21,4 / −21,4 LUFS**, Blöcke je 30 s **≤ 0,2 LU** Unterschied, Spitzen −5,73 / −5,62 dBTP, Bänder ≤ 0,1 Punkte |
| `race_pulse` | ganzes Rennen mit Musik, 3 Runden | 265 s | −24,5 LUFS, −8,29 dBTP, **0 Löcher, 0 Übersteuerungen**, Strom und Senke **nicht stumm** |

* **Signalroute belegt:** der Strom des Spiels (`pactl list sink-inputs`) heißt `dmengine`, `float32le 2ch 48000Hz`, Treiber PipeWire, Mute `no`, Lautstärke 100 %; der Graph (`pw-link -l`) zeigt `dmengine:output_FL/FR → s438_test:playback_FL/FR` und `s438_test:monitor_FL/FR → parecord:input_FL/FR`. Die Aufnahme ist nicht still, hat **keine Löcher** (Nullfolge ≥ 20 ms zwischen zusammenhängendem Ton) und **keine Übersteuerung** in allen drei Läufen.
* **Die echte Route klingt messtechnisch wie die Referenz.** Der Wave-Treiber (OpenAL schreibt die Mischung in eine Datei) war der Bezugsweg seit S4-03. Der Zwilling `field_pulse` gegen `field_wave` zeigt keinen Unterschied der Lautheit (0,0 LU), keinen der Mono-Verluste (0,0 LU) und keinen der Balance (0,0 dB). Das Rennen ist seeded; die zwei Läufe sind zwei Läufe, keine Sampleidentität.
* **Loop/Crossfade (durch die echte Route):** die zwölf größten Lautheitsstufen des Wave-Laufs (Musikwechsel, Schlussrunde, Fahne; `mix_check`) finden sich in der Route-Aufnahme **zehn Mal** wieder, auf dieselbe Sekunde (konstanter Versatz 0,65 s, weil der Aufnehmer der Route vor der Engine startet) und **in der Größe auf höchstens 0,6 LU** gleich (`captures.json` → `jump_match_field`); kein Übergang fehlt, keiner ist stärker. Die zwei Stufen der Route ohne Gegenstück sind das Startgeräusch (F-03) und ein Abfall von −4,1 LU bei 342 s (ohne Gegenstück unter den zwölf größten Stufen des Wave-Laufs, deren kleinste 4,0 LU misst: sie liegt am Rand der Liste). Die Loop-Nähte der **Dateien** (Naht, Pegel, Länge) sind S4-36 (`audio-runtime-manifest.csv`), hier nicht wiederholt.
* **Mono:** Faltverlust der Mono-Summe (L+R)/2: **−0,4 LU** (Feld) und **−0,0 LU** (Rennen) (negativ = die Summe ist nicht leiser, nichts löscht sich aus), mittlere Korrelation 0,79 / 0,998, **0 %** der Fenster negativ. Die Spieleroption Breite 0 (S4-35, „Mitte") liefert durch die echte Route gleiche Pegel auf beiden Kanälen (0,01 dB), „voll" 16,01 dB.
* **Längere Sitzung:** 541 s Feld und 265 s Rennen ohne Loch; Pegel je 30 s im Feld `−23,7 … −18,9 LUFS` (Anstieg +0,39 dB/min, die Schlussrunden sind laut, wie im Wave-Zwilling); im Rennen Steigung −0,32 dB/min, aber **85 % der Zeit innerhalb 3 dB des Maximums** (ein dichter Mix; ob er ermüdet, entscheidet nur das Hören, Frage `harshness`).
* **Kleine Lautsprecher (Näherung, kein Lautsprechermaß):** Anteil der Energie unter 150 Hz im Mono-Mix: Feld 48 %, Rennen 61 %, Optionsprotokoll 33 %. Ein Laptop-Lautsprecher gibt diesen Teil kaum wieder: darauf achten (Bedingung C2 des Hörprotokolls).

## 3. Befunde

* **F-01 (VERIFIED, Umgebung, kein Spielfehler): Über den PipeWire-Treiber von OpenAL spielt das Spiel auf dieser Maschine in einen STUMMEN Strom.** OpenAL Soft wählt hier standardmäßig `pipewire` (Reihenfolge `pipewire, pulse, alsa, oss, port, null, wave`). Der Strom heißt `Playback Stream`, hat keinen `application.name` und die Rolle `Game`. In `~/.local/state/wireplumber/stream-properties` steht der gespeicherte Eintrag `Output/Audio:media.name:Playback\sStream={… "mute":true}`; WirePlumber stellt ihn beim Start jedes solchen Stroms wieder her. Zwei Läufe (`route_access_pipewire`, `…2`, je 137 s) nahmen deshalb **exakte Stille** auf, obwohl `pw-link -l` die Verbindung `dmengine → s438_test` zeigte und `pw-dump` den Knoten `running` mit `Props mute: true` führte (`captures.json` → `finding_f01_pipewire_backend`). Der Strom über `ALSOFT_DRIVERS=pulse` trägt `application.name = dmengine` und hat einen eigenen, nicht stummen Eintrag: er spielt.
  * **Folge für S4-03/B-03** („Aufnahme über PipeWire nur Stille"): die wahrscheinlichste Ursache ist dieser gespeicherte Mute (und der schon in `vfx-sprint-3/10-regression-tests.md` F-09 beschriebene für neue Null-Senken), **nicht** eine fehlende Takt-Eigenschaft der Senke (eine Null-Senke ist von sich aus ein Treiber-Knoten: `node.driver = true` in beiden Proben). Direkt bewiesen ist: Strom `mute: true` ⇒ Stille, Strom über Pulse ⇒ Ton. Nicht bewiesen ist, **wer** den Eintrag geschrieben hat; ihn zu löschen oder zu ändern hätte den Inhaber-Zustand verändert und ist **nicht** geschehen.
  * **Erledigt am 2026-11-28 (A-20):** der Inhaber startet mit `./tools/defold run` (kein `ALSOFT_DRIVERS`, also derselbe Treiber `pipewire`) und hörte im Spiel keinen Ton; damit war der normale Start betroffen. Nach seiner Freigabe hob ein Wächter den Mute des Stroms `dmengine` auf (nur dieser Strom, Standardsenke unverändert), und WirePlumber speicherte `"mute":false`. **Nicht bestätigt:** dass der Inhaber den Ton jetzt hört. Der Text darunter ist der ursprüngliche Stand vor der Entscheidung.
  * **Offen für den Inhaber (Freigabe nötig; ursprünglicher Stand):** Spielt dein Spiel beim normalen Start (Defold-Editor, derselbe OpenAL-Treiber `pipewire`) ebenfalls in einen stummen Strom? Prüfen: `pactl list sink-inputs` **während das Spiel läuft**, Zeile `Mute:` des Stroms `dmengine`/`Playback Stream`. Behebung wäre das einmalige Entstummen des Stroms in der KDE-Lautstärke-Anzeige (WirePlumber speichert den Zustand), eine Änderung an deiner Audio-Konfiguration, die ich ohne dein Wort nicht mache.
* **F-02 (VERIFIED, Spuren im Zustand des Inhabers):** WirePlumber hat beim Betrieb meiner Proben zwei Einträge in `stream-properties` ergänzt: `Audio/Sink:node.name:s438_test` (Lautstärke 100 %, nicht stumm) und `Output/Audio:application.name:` (leerer Name, nicht stumm; entstand durch eine Probe mit leerem Anwendungsnamen, die ich zu F-01 versucht habe und nicht wiederholen werde). Beide sind wirkungslos (nichts wird stumm oder leiser). Sie zu entfernen ginge nur mit angehaltenem WirePlumber (das hielte deinen Ton an); ich habe sie stehen lassen. Alle früheren Hilfssenken (`rr_*`, `riff_*`) tragen schon solche Einträge.
* **F-03 (VERIFIED, Spiel, nicht dieses Paket):** jede Aufnahme beginnt mit einem Startgeräusch von etwa 0,5 s (−38 … −30 dBFS), dann 2 s digitale Stille, dann der Rennton. Es steht gleich im Wave-Zwilling (bei 0,14 s statt 0,88 s, weil der Aufnehmer der Route früher startet). Es ist Spielinhalt, kein Artefakt der Route; `mix_check` zählt es als größten Abfall (−17,7 LU) der Route-Aufnahme.

## 4. Was nicht gemessen und nicht gehört ist

* **NOT HEARD:** Kopfhörer, Lautsprecher, Mono-Eindruck, Ermüdung in einer langen Sitzung, Natürlichkeit der Übergänge. Dafür ist `listening-protocol.md` da; die Antworten kommen in `listening-answers.json` (Vorlage `listening-answers.template.json`), jede Bewertung ist `SUBJECTIVE` und beginnt leer.
* **NOT TESTED:** ein Lauf der **echten Standardroute des Inhabers** (OpenAL → PipeWire → deine Lautsprecher): dafür müsste das Spiel auf dein Standardgerät spielen; das hätte Ton in deinem Raum und gehört nicht zu dem, was du freigegeben hast. Die Route durch die isolierte Senke ist dieselbe Strecke bis zur Senke.
* **NOT TESTED:** Bluetooth-Geräte und USB-Kopfhörer (nicht angeschlossen); jede Hardware außer dieser Maschine.
* Der OpenAL-Treiber `pipewire` ist **nicht** mit Ton belegt (F-01); belegt ist `pulse` über die Kompatibilitätsschicht von PipeWire. Wer prüfen will, was der Spieler im Normalfall erreicht, braucht dazu die Antwort auf F-01.

## 5. Befehle

```
.cache/ui-qa/bin/python tools/audio_pipeline/route.py status      # Sitzung lesen
.cache/ui-qa/bin/python tools/audio_pipeline/route.py probe       # Sinus durch die Senke
.cache/ui-qa/bin/python tools/audio_pipeline/route.py cleanup     # nach einem Absturz
# ein Lauf (unter gamescope headless, Radeon, privater Namensraum wie S4-37):
world_mix.py capture --track iron_chorus --mode musicfield --route pulse --display existing --out build/s438/field_pulse
capture_check.py route build/s438/field_pulse --out build/s438/field_pulse/route_check.json
capture_check.py twin build/s438/field_pulse build/s438/field_wave --out build/s438/twin_field.json
capture_report.py build                                            # captures.json und route-log.csv
listening_protocol.py build --field build/s438/field_pulse --race build/s438/race_pulse --docs docs/engineering/audio-sprint-4/audio-captures
```

Die Aufnahmen (`build/s438/*/output.wav`, je 50–100 MB) bleiben in `build/` und werden nicht eingecheckt; `captures.json` hält ihre SHA-256. Die Hör-Stimuli (`build/s438/listening/LT-*.flac`, 24 Bit, 48 kHz, 20-ms-Blenden, **keine** Normalisierung, kein EQ, kein Limiter) sind mit `stimuli-manifest.json` (SHA-256, Quelle, Zeitpunkt) reproduzierbar.

## 6. Rollback

`git revert` der Commits `S4-38 …`. Zur Laufzeit gibt es nichts zurückzunehmen: die Senke existiert nur während eines Laufs (`pactl list short sinks` zeigt danach nur die Lautsprecher), das Standardgerät wurde nie angefasst. Die zwei Einträge aus F-02 bleiben im Zustand des Inhabers, bis er sie löscht.
