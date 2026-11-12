# Offene Probleme und Freigaben (Sprint 6)

Stand: 2026-11-12. **[neu]** = in diesem Sprint gefunden, **[vorbestehend]** = schon vor Sprint 6 vorhanden/gemeldet, **[offen]** = nicht ausgeführt.

## Freigaben, die der Besitzer erteilen müsste

**Keine.** Sprint 6 brauchte keine Änderung an `game.project`, keine Limit-Erhöhung, keine Abhängigkeit. Es gibt auch keinen Vorschlag, der eine Freigabe verlangt.

## Funktionale Befunde

| ID | Befund | Wirkung | Status |
|---|---|---|---|
| S6-1 [neu] | Der **native Recorder liefert hier nur ≈ 5–15 effektive fps**, egal ob 10, 30 oder 60 angefragt, egal bei welcher Auflösung/Backend/Anzeige (`04`, `09`). Ursache im Engine-Recorder (Hauptthread, ≈ 100 ms je Bild), nicht geklärt. | Kriterien „30 fps validiert“ und „60 fps“ nicht erfüllt; Bugreport-Videos brauchbar, Trailer nicht | Workaround: `x11grab` (60,0 fps). Nachprüfen auf anderer Hardware / ohne CPU-Deckel; ggf. Defold-Issue |
| S6-2 [neu] | Ein **angehängter DAP-Client** (auch ohne Breakpoint) verlangsamt die Rennszene auf ≈ 3,6 fps (≈ 28×); ein Breakpoint-Setzen verschärft es (C2: Rennstart in 240 s nicht erreichbar). Nach `disconnect` sofort wieder normal. | Debuggen nur gezielt; lange Szenarien vorher ohne Client laufen lassen | Engine-/LuaJIT-Verhalten; dokumentiert (`02` §4) |
| S6-3 [neu, unverifiziert vorbestehend] | Die QA-Fixtures `racing.qa_scenario=ai_pitstop` und `pitstop` rücken in diesem Start nicht über den Anfangszustand hinaus (Kart ≈ 0,4 m/s, keine weiteren `QA_SCENARIO`-Ereignisse in > 100 s; auch mit den QA-Lane-Startargumenten). Im seed-731-Headliner-Rennen (trocken, Autoplay) trat in 15 min kein KI-Stopp auf. | Boxenstopp-Service nicht unter dem Debugger/als Capture prüfbar; **CAP-06 BLOCKED** | Vermutung: Fixture-Annahmen vor der Strategieschicht (`708562d`, 2026-11-09) geschrieben. Prüfen mit `./tools/qa smoke --case pitstop|ai_pitstop` (braucht Xvfb, hier nicht installiert). **Keine Spiel-Änderung vorgenommen.** |
| S6-4 [neu] | Razorline Riot blieb in den **ersten zwei** Capture-Starts ohne Fehlermeldung vor dem Rennstart stehen (240 s); danach liefen fünf Starts derselben Strecke. | sporadischer Hänger beim ersten Laden unklar | Ursache offen (Kaltstart? Hintergrundlast?), nicht reproduziert |
| S6-5 [neu] | Ein Pit-DAP-Lauf starb mit „X connection to :842 broken“, als zeitgleich ein weiterer eigener Engine/Xwayland-Lauf gestartet/beendet wurde. | parallele Engine-Läufe stören sich (wie ENV-3) | `./tools/dev` startet höchstens **eine** Engine; Läufe nacheinander ausführen |

## Nicht ausgeführt oder nur teilweise geprüft

| ID | Punkt | Status | Grund |
|---|---|---|---|
| S6-6 | Defold-**Editor**-Debugging (B2) | **BLOCKED** | Editor nicht installiert |
| S6-7 | Externer DAP-Client (VS Code `lua-debug`) | **NOT TESTED** | nicht installiert; eigener Client belegt das Protokoll |
| S6-8 | Boxenstopp-Service, Reifenwechsel, Boxenausfahrt als Debug-Szenario | **NOT TESTED** | siehe S6-3; Zustand der Box-Maschine (Leerlauf) wurde gelesen |
| S6-9 | Foto-Finish, Meisterschaftsfortschritt, Riff-Rewind-Wiedergabe/Speichern/Freigabe unter Debugger | **NOT TESTED** | brauchen Ergebnis-/Meisterschaftsfluss; Methode wäre dieselbe |
| S6-10 | Streckenintro (CAP-01), Imani/Frostfire (CAP-05), Riff Rewind (CAP-07), Podium-Schnitt (CAP-08) | **NOT CAPTURED** | kein Dev-Schalter ohne Menüeingabe bzw. Fahrerwahl; nicht geskriptet |
| S6-11 | A/V-Synchronität mit unabhängigem Marker | **PARTIAL** | nur Ein-Prozess-Capture, Container-Zeiten gemessen (`08`) |
| S6-12 | Performance: Wiederholungen/Streuung, GPU-Takt/Temperatur, Release im Rennen | **NOT MEASURED** | eine Messung je Gruppe; Unterschiede < 10 % nicht belegt (`09`) |
| S6-13 | Determinismus zweier Läufe mit gleichem Seed | **NOT TESTED** | Berichte behaupten ihn ausdrücklich nicht |
| S6-14 | Lua-Aufnahme in den Standard-Speicherordner (`sys.get_save_file("riff_racers_dev")`) | **NOT TESTED** | alle Läufe nutzten `racing.devtools_dir` im Build-Ordner |
| S6-15 | Freier Speicher aus Lua | **nicht möglich** | keine Lua-API; nur der Python-Weg prüft ≥ 1 GiB |
| S6-16 | `setVariable`/`setExpression` per DAP | **NOT TESTED** (bewusst) | ändert Spielzustand |
| S6-17 | Controller-Bedienung der Dev-Tools | **N/A** | Tools sind Tastatur-only (End/Entf); Controller-Bindings unverändert |

## Sicherheitsrestposten [vorbestehend, Engine]

Debug-Engines öffnen Service-, Log-, Remotery- und einen weiteren Port auf `0.0.0.0`; der Service enthält `run_script` und `exit`; DAP wertet Lua aus (`05`, `10`). Mitigation: privater Netz-Namespace für alle `tools/dev`-Läufe. Wer
`./tools/defold run` oder den Editor benutzt, ist davon weiter betroffen (nicht Teil dieses Sprints).

## Umgebung [vorbestehend]

ENV-1 (CPU-Deckel 2,0 GHz, `powersave`), ENV-2 (zweite Sitzung auf derselben Maschine), ENV-3 (nested-X-Display-Nummern) aus `docs/engineering/defold-1.14.1/09-open-issues.md` gelten unverändert. Neu: Fedora 44 läuft mit
**KDE Plasma**, nicht GNOME (der Sprintauftrag nennt GNOME); `libx264` fehlt im installierten ffmpeg (Encoder `libopenh264`).
