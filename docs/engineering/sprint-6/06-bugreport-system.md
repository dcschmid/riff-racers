# Bugreport-System (Phase G)

Stand: 2026-11-12. Code: `tools/dev_lib/bugreport.py`, Marker im Spiel: `game/app/devtools_events.lua`, Kommandos `./tools/dev bugreport | verify-bugreport`. Pakete liegen in `bugreports/RR-BUG-NNNN/`
(per `.gitignore` ausgeschlossen: Videos und Logs gehören nicht ins Repository).

## 1. Aufbau eines Pakets

```text
bugreports/RR-BUG-0001/
  recording.mp4        nur wenn eine Aufnahme existiert (native Aufnahme, geprüft)
  engine.log           bereinigter Engine-Stdout/-Stderr
  events.json          alle RR_*-Zeilen (Ereignisse, Kontexte, Recorder-Übergänge), nur wenn welche im Log stehen
  environment.json     Commit, Branch, Dirty-Flag, Engine, OS, Kernel, GPU, Backend, Fenster, Startargumente, Aufnahmeprofil
  reproduction.md      Status, Ausgangslage, Konfiguration, Seed/Determinismus, Schritte, Erwartet/Tatsächlich, Marker, Logzeilen, Video, Dateien, Paketinhalt
  checksums.sha256     SHA-256 aller übrigen Dateien
```

**Keine leeren Platzhalter:** Fehlt eine Datenquelle, fehlt die Datei und `reproduction.md` sagt es (`No recording available …`, `NOT PROVIDED`). `verify-bugreport` meldet leere Dateien,
fehlende Pflichtdateien und abweichende Prüfsummen als FAIL (Unit-Tests: Manipulation und leere Datei werden erkannt).

## 2. Erfasste Metadaten (Anforderung G2) und woher sie kommen

| Angabe | Quelle |
|---|---|
| Fehler-ID, Zeit | nächste freie `RR-BUG-NNNN`, UTC-Zeitstempel |
| Git-Commit, Branch, Dirty | `git rev-parse` / `git status` |
| Defold-Version, Buildtyp, Grafikbackend, **tatsächliche GPU** | Engine-Log (`Defold Engine 1.14.1 (…)`, `ADAPTER_FAMILY_VULKAN`, `Vulkan device selected: …` — nie eine Annahme) |
| OS, Kernel | `/etc/os-release`, `uname` |
| Auflösung | Fensterwert der Aufnahme |
| Fahrer, Kart, Strecke, Schwierigkeit, Seed, Runden, Wetter, Reifenstatus, Runde, Position, Boxenzustand | `RR_EV session` / `RR_CTX` (Spiel liest sie aus der Session; fehlende Felder werden weggelassen, nie geraten) |
| Rennereignisse | Bus-Ereignisse und Zustandswechsel als `RR_EV` (siehe `03-debug-scenarios.md`) |
| Reproduktionsschritte, erwartet/tatsächlich, Status, betroffene Dateien | vom Aufrufer (`--step`, `--expected`, `--actual`, `--affected`, `--classification`) |
| Aufnahmeprofil und gemessene Bildrate | Profil + `media.timing.effective_fps` der Datei |

**Nicht enthalten** (bereinigt, `bugreport.sanitize`, Unit-getestet): Home-Verzeichnis (`/home/<user>` → `~`), Hostname, `token/secret/password/api_key/authorization=…`, E-Mail-Adressen. Der
Engine-Log des Spiels enthält außerdem Gamepad-Gerätenamen (Hardwarebezeichnung); sie bleiben stehen.

## 3. Reproduzierbarkeit und Determinismus

* `--classification reproducible | single observation` ist eine **Aussage des Aufrufers**; das Werkzeug rät nie. Voreinstellung: `single observation`.
* Der Seed (`racing.race_seed`) wird dokumentiert. **Determinismus wird nicht behauptet:** der Seed legt die Zufallsströme von KI und Wetter fest, nicht aber Bildzeiten, Fixed-Step-Takt oder Wanduhr-Eingaben.
  Ein wiederholter Lauf kann also abweichen; `reproduction.md` enthält diesen Satz in jedem Paket.
* Nicht untersucht: ob zwei Läufe desselben Seeds ereignisgleich sind (kein Determinismus-Test in diesem Sprint).

## 4. Beispiel (echter Werkzeuglauf, kein Spielfehler)

`./tools/dev bugreport --title "TOOL EXAMPLE (no defect): …" --seconds 15 --fps 30 --step … --expected … --actual …` erzeugte `bugreports/RR-BUG-0001/` mit
`checksums.sha256 engine.log environment.json events.json recording.mp4 reproduction.md`; `verify-bugreport` → **PASS**.

* `environment.json`: Commit `396083b…` (Branch `sprint-6/dev-tools`, `git_dirty: true`), GPU `AMD Radeon 890M Graphics (RADV STRIX1)`, Backend `vulkan`, Engine `1.14.1`, Fenster `1280x720`, Profil `bug (30 fps)`.
* `events.json`: 15 Zeilen — `RR_DEVTOOLS ready`, `RR_EV session` (Strecke `iron_chorus`, Fahrer `mika_blaze`, Seed 731, 3 Runden, Phase `countdown`), 2× `phase`, 8× `boost_pad`, 1× `rewind_highlight`,
  1× `marker` (Rennzeit 6,1 s, Entf-Taste) und der zugehörige `RR_CTX`.
* `reproduction.md` → Abschnitt Video: `recording.mp4 (native recorder MP4 (profile bug (30 fps))); 1280x720 h264, 16.7 s, 5.34 fps effective (30 requested), decode PASS, sha256 790042dc7263`.
  Die effektive Bildrate steht also im Bericht selbst (siehe `04-mp4-recorder.md`: die native Aufnahme liefert hier nur ≈ 5–10 Bilder/s).

## 5. Bedienung

```sh
./tools/dev bugreport --title "Boxenausfahrt blockiert" --track iron_chorus --seconds 20 \
    --step "Rennen starten" --step "T in der ersten Runde" --expected "Kart fährt aus" --actual "Kart steht" \
    --affected game/core/pit/manager.lua --classification "single observation"
./tools/dev verify-bugreport bugreports/RR-BUG-0001
```

Interaktiv (eigenes Spiel mit `--config=racing.devtools=1`): **End** startet/stoppt die Aufnahme, **Entf** setzt einen nummerierten Marker; `engine.log` und `events.json` lassen sich anschließend mit
`tools/dev_lib/bugreport.create()` zu einem Paket bündeln. Die Marker stehen dann an der Rennzeit des Moments (`RR_EV marker`, `t`).
