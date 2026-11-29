# Sprint 4 (Audio) — Offene Punkte (`15-open-issues.md`)

Stand: 2026-11-29, Endstand `a3c0da89` plus S4-40. Dieses Dokument sammelt **alles, was am Ende von Sprint 4 offen ist**, an einer Stelle, mit dem Beleg, wer es schließen kann, und der **Trennung nach Sprint 5 bis 7**. Es erfindet nichts: jede Zeile steht schon in einem Paketdokument (Spalte „Quelle“). Statuswörter nach den gemeinsamen Regeln: `BLOCKED` (Voraussetzung fehlt außerhalb meiner Hand), `NOT TESTED`, `NOT MEASURED`, `OPEN` (Entscheidung oder Handlung des Inhabers), `PARTIAL`.

Die Kriterienliste ist `final/criteria-ledger.csv` (80 Zeilen: 57 PASS, 22 PARTIAL, 1 BLOCKED, 0 FAIL); der Gesamtbericht `sprint-4-final-report.md`.

## 1. Blocker (nicht durch Arbeit zu lösen)

| ID | Was | Warum blockiert | Wer löst es | Quelle |
|---|---|---|---|---|
| O-01 | **Die 22 ursprünglichen Abnahmekriterien** des Sprint-4-Masterplans (Stand 13. November 2026) | das Dokument liegt weder im Repository noch im Paketordner; README und Regeln nennen es nur | der Inhaber legt den Masterplan ab; ich ordne jedes Kriterium einer Zeile der Kriterienliste zu (kein Neuaufbau nötig) | `S4-40`-Paket, README; Kriterienliste Zeile `S4-40.1` |
| O-02 | **Die Vorlage AUDIO-01…15** (Testfälle der Baseline) | fehlt (B-01); die Szenarien heißen `AB-01…AB-12`, keine Zuordnung behauptet | der Inhaber legt die Vorlage ab | `12-performance.md` B-01, §2 |
| O-03 | **A-10: Registrierung bei Stability AI** (kostenlos, persönliche Angaben, verbindliche Annahme der Lizenz) | nur der Inhaber kann sie ausführen; ohne sie bleiben L13 und L21 (fünf Ambience-Dateien im Spiel) `REVIEW` | der Inhaber; er nennt mir nur das Datum, ich trage CLEAR nach (`14-licenses.md` §6) | `00-scope-and-safety.md` A-10, `14-licenses.md` L13/L21 |

## 2. Hören (nur der Inhaber kann hören)

Nichts in diesem Sprint ist von mir gehört. Gehört haben der Inhaber und nur diese Sätze (`listening-approvals.json`, Wortlaut mit Datum): 7 Publikumsschnitte, 15 Boxen-/Wandschläge, 7 Musikstücke von S4-08; dazu frühere mündliche Urteile (S4-11 „passt“, S4-13 „freigegeben“, S4-07 die 22 CC0-Schnitte) und die **vorläufige** Freigabe der Hörproben vom 2026-11-24 („erstmal freigegeben“: S4-12, S4-15, Kerb).

| ID | Was | Stand | Quelle |
|---|---|---|---|
| O-04 | **A-21: das Hörprotokoll** (Kopfhörer, Lautsprecher, Mono, längere Sitzung; sieben Stimuli) und `listening-answers.json` | `OPEN`; Stimuli liegen in `build/s438/listening/` (nicht im Repository) | `audio-captures/listening-protocol.md`, A-21 |
| O-05 | **A-20: Bestätigung, dass das Spiel jetzt Ton gibt** (der gespeicherte Mute des PipeWire-Stroms wurde mit Freigabe aufgehoben) | `OPEN`; ein Wächter hat nur den Strom `dmengine` entstummt | A-20, `13-qa-results.md` Teil II |
| O-06 | Ungehörte oder vorläufige Laufzeit-Stücke: **14 Musikstücke** (davon zwei Final-Lap-Stücke, die vor dem Hören eingebaut wurden), der **Kerb-Klang**, **fünf** Stable-Audio-Ambience-Dateien, **12** vor Sprint 4 ausgelieferte Schleifen ohne Prüfvermerk | `PARTIAL`, je Datei in `final/asset-list.csv` | `14-licenses.md` §9.2 |
| O-07 | Die **Hörproben je Paket** (Drift, Landung, Kollision, Boxenstopp, die fünf Welten, Final Lap, CHASE, Podium, Menüs, Mix-Ducks): alle gebaut, keine gehört | 19 der 80 Kriterien sind Urteile des Ohrs, **2** davon vom Inhaber gehört (`criteria-ledger.csv`, Spalte `hearing`) | `criteria-ledger.csv` |

## 3. Lizenz

| ID | Was | Stand | Quelle |
|---|---|---|---|
| O-08 | **A-12: Motorschleife `loop_0.wav`** (L30): annehmen oder neu erzeugen | `OPEN`; Empfehlung „annehmen“, keine Entscheidung; drei Dateien im Spiel | `14-licenses.md` §8 |
| O-09 | **L36 (sechs Publikumsklänge) und L37 (Kerb)** bleiben `REVIEW`; im Spiel mit Zustimmung bzw. vorläufig | Stufe CLEAR erst nach Abschluss der Herkunftsfrage; geringes Risiko | `license-matrix.csv` |
| O-10 | **A-11:** der Abspann nennt „Powered by Stability AI“ (angewendet 2026-11-22); die **Sichtprüfung im Spiel** durch den Inhaber steht aus | `DONE`, nicht abgenommen | `14-licenses.md` §4 |
| O-11 | **A-09:** der Commit `96e6425` im Game-Audio-Forge-Repository (Lizenzdokumentation) ist **nicht gepusht**; der ungetrackte Ordner `riff-racers-music/` liegt dort weiter | Push nach Entscheidung des Inhabers | `00-scope-and-safety.md` §1.2 |
| O-12 | Die **urheberrechtliche Bewertung KI-erzeugter Musik** (L20) und die Nutzungsbedingungen von AceMusic (L22, nicht im Spiel) | nicht Teil der Prüfung, kein Rechtsrat | `14-licenses.md` L20, L22 |

## 4. Entscheidungen des Inhabers (keine ist ohne sein Wort zu treffen)

| ID | Was | Standardverhalten ohne Antwort | Quelle |
|---|---|---|---|
| O-13 | **A-14:** ein Klang beim Rücksetzen des Karts (`recovery`) | stumm (HUD und Rewind zeigen es) | A-14 |
| O-14 | **A-15:** ein eigenes Kart-gegen-Kart-Sample | der Klassensatz der Wand mit Tonhöhe ×1,14, Pegel ×0,9 | A-15 |
| O-15 | **A-16:** Aufprall- und Schleifklang in der Riff-Rewind-Wiedergabe (Gameplay-Freeze, weitere benannte Ausnahme) | stumm | A-16 |
| O-16 | **A-19:** ein Klang für den Boxenlimiter (vier ungehörte CC0-Kandidaten liegen bereit) | still | A-19, `07-pitstop-audio.md` §17 |
| O-17 | **Die vier Zeilen in Sprint-2-Dateien (S4-32) und die fünf Audio-Haken (S4-31)** bestätigen oder zurücknehmen | bleiben, wie sie sind (gemeldet, nicht erfragt) | `ui-audio-handoff.md` §6, `00-scope-and-safety.md` §5 |
| O-18 | **Die Cathedral-Schleife** `w01_03_into_the_cathedral` beginnt 15,9 dB leiser, als sie endet: am Wrap nach 3,3 Minuten springt der Pegel | bleibt (kein Dateifehler, ein Befund fürs Ohr) | `03-audio-assets.md` §17.5 |
| O-19 | **`machine_reign_final_lap_v1`** (2,50 MB, nur noch am Entwicklerschalter, von keiner Strecke gespielt) aus dem Bundle nehmen | bleibt im Bundle | `03-audio-assets.md` §17.7 |
| O-20 | **Die 21 Musikdateien von Vorbis q6 auf q5** (−10,75 MB, Musik −26,9 %): hängt am Ohr, die Masters liegen nur lokal | q6 | `03-audio-assets.md` §17.7 |
| O-21 | **Pegel- und Stärkenstellgrößen**, die ein Ohr braucht: `STEP_DB` der letzten Runde, Tiefe des Pit-Ducks (−6 dB) und der Warnung, die Duell-Tiefe, die Obergrenze der Schwälle | meine gemessene Wahl bleibt | `09-adaptive-music.md` §11/§12, `10-mixing.md` §13 |

## 5. Messung und Methode

| ID | Was | Stand | Quelle |
|---|---|---|---|
| O-22 | **Im 11-Runden-Szenario (AB-12) ist die Lautheit der Aufnahme im Nachher-Stand in allen drei Läufen 0,2 LU niedriger** als im Vorher-Stand; die Ursache ist nicht getrennt (mehr Stimmen, andere Pegel der neuen Klänge?) | Ursache `NOT MEASURED`; Lautheit vor und nach der Optimierung gleich (S4-39 §19) | `12-performance.md` §14 (AB-12), §19 |
| O-23 | **F-13:** der RMS der Sprint-3-Ausgangsstufe liegt 0,12 dB unter der Basis; Ursache offen | unverändert aus Sprint 3 | `01-audio-audit.md` D-01 |
| O-24 | **Nur die Debug-Engine unter Linux** ist gemessen; keine Release-Engine, kein Windows, kein Web, **keine Steam-Deck-Messung** (nach den Regeln erst später) | `NOT MEASURED` | `12-performance.md`, `13-qa-results.md` |
| O-25 | **Absolute Zahlen von S4-39 und S4-40 sind nicht mit S4-03 vergleichbar** (Fenster: `gamescope --backend headless` statt verschachteltem Xwayland, vsync aus, Bildrate nicht gedeckelt) | dokumentiert; Vergleiche nur innerhalb einer Serie | `12-performance.md` §12 |
| O-26 | **Ladezeit bei kaltem Cache** | `NOT MEASURED` (warm gemessen) | `03-audio-assets.md` §17 |
| O-27 | Die Metrik `update_ms` (AUDIO_DEBUG) misst nur den Block `listener.sync … pit`, nicht `drive_state` und `music_state` | dokumentiert, die Metrik nicht neu definiert | `12-performance.md` §16 |
| O-28 | **Co-op und Riff-Rewind-Wiedergabe** in der Engine `NOT TESTED` für die Welten S4-22, S4-25, S4-26, S4-27 (Lua-Suiten mit den echten Modulen grün); Boxenstopp im Koop nur gestellt gemessen; in drei natürlichen Rennen hat keine KI gestoppt | `NOT TESTED` | `08-metal-world-soundscapes.md` §14/§15/§17/§18, `07-pitstop-audio.md` §5.6 |
| O-29 | Die **nie beantworteten Stopps** beim Verlassen eines Rennens (9,3 bis 10,1 je Verlassen; kein Leck, die Sammlung wird entladen) | der Zähler könnte nach „Entladen“ aufgeteilt werden; nicht geändert | `13-qa-results.md` §5.1 |
| O-30 | `docs/audio.md` nennt noch „Defold 1.14.0“ (Etikett, der Pin ist 1.14.1) | Dokumentfehler, nicht geändert | `00-scope-and-safety.md` §3 |
| O-31 | **Probe `demo_finale_probe.py series`** (Sprint 2): in S4-40 vier von vier Versuchen bei den ersten Tasten abgebrochen („no engine acknowledgement of Return“, Zeitüberschreitung der Szene `showcase`); der Neustart-Beleg des Finales gilt nur nach S4-31, nicht auf dem Endstand | `OPEN`; kein Audiobefund; ein stabiler Taststart der Probe fehlt (Sprint 2) | `13-qa-results.md` Teil III, `final/acceptance-matrix.csv` |
| O-32 | **AB-06 (−9,3 % fps, P99 +15,7 %) und AB-07 (−10,1 % fps)** liegen im Endstand außerhalb der Streuung, in S4-39 innerhalb; Ursache nicht getrennt (Modul oder Maschinenzustand) | `NOT MEASURED` (Ursache); Wiederholung der beiden Szenarien bei ruhigem Rechner | `final/benchmark-final.csv`, Bericht §4 |
| O-33 | **Prozessspeicher im Mehrstreckenlauf:** der zweite Besuch jeder Strecke liegt höher (Razorline 480 → 608 MiB); die Regel braucht 9 Zyklen nach dem Aufwärmen, der 10-Wechsel-Lauf kann keinen Trend zeigen | `NOT MEASURED` als Trend; S4-37 (40 Zyklen, eine Strecke) zeigt keinen Anstieg | `13-qa-results.md` Teil III |

## 6. Trennung nach Sprint 5 bis 7 (Vorschlag der Zuordnung, nicht beschlossen)

Sprint 4 hat Gameplay, Debugger/Aufnahmen und die Demo-Gesamtprüfung **nicht** angefasst (Freeze-Audit: `final/freeze-audit.json`). Was davon an anderer Stelle gehört:

| Sprint | Punkt | Warum dort |
|---|---|---|
| **5 (Gameplay)** | O-13 (`recovery`-Klang), O-15 (Rewind-Wiedergabe-Klänge), O-16 (Limiter-Klang: ein Fahrzeug-Klang, aber an einem Gameplay-Zustand), die **KI fährt in natürlichen Rennen nicht zum Boxenstopp** (S4-20 §5.6: ein Stopp der KI lässt sich nur gestellt belegen) | jede Änderung braucht neue Spielregeln oder berührt Dateien des Freeze (`game/core/pit`, `game/core/rewind`) |
| **6 (Debugger / Aufnahmen)** | der Recorder des Entwicklerwerkzeugs nimmt unter Linux **kein Audio** auf (Ton läuft über eine PipeWire-Null-Senke); der Hörmitschnitt-Weg von S4-38 (`route.py`, isolierte Senke) ist **isolierte Audio-QA**, keine Vorwegnahme; ein gemeinsamer Aufnahmeweg ist Sprint 6 | `docs/engineering/sprint-6/08-audio-capture.md`, `audio-captures/README.md` §6 |
| **7 (Demo-Gesamtprüfung)** | das **Hören der ganzen Demo** (O-04, O-07), die Messung mit der **Release-Engine** und auf **Windows/Web** (O-24), die Steam-Deck-Messung, die Ladezeit kalt (O-26), die gemeinsame Abnahme der Oberflächen-Haken (O-17) | Gesamtbild und Plattformen |
| **2/3 (Übergabe)** | die drei Anfragen H-1 bis H-3 an Sprint 3 (`session.cheer_event`, Blitz-Zeitmarke, Zugänglichkeit des Schwalls), die Probe-Korrektur für `settings-save-smoke` (Sprint 2), das Mono-Mix der Musik | `sprint3-audio-handoff.md` §6, `sprint2-audio-settings-handoff.md` |

## 7. Bugs, die der Sprint gefunden hat

**Behoben (Beleg im Paketdokument):** gespiegelter Stereo-Schwenk aller Positionsklänge (S4-13); `session.seed` fehlte in Proben mit Wetter, dadurch hielt jede Wetterprobe beim Start an (S4-E6); die Rennmusik blieb nach dem Verlassen in die Streckenwahl als Menümusik (S4-37 §4, stammt aus Sprint 3); die Fahrerwahl spielte zwei Klänge je Schritt (S4-32 G-09); Stummschaltung startete Stimmen (U-06); der Ergebnis-Chime wurde beim Rückweg ein zweites Mal gespielt (U-08); 7 nie beantwortete Stopps am Ende des Dienst-Teils der Messung → 0 (S4-14); fünf maskierte Ambience-Ebenen und zwei falsche Warnungen auf Thunderforge (S4-25); die Schmiede lief aus Stimmen (S4-25); Regen und Schnee waren in der Engine nicht messbar (S4-26); der Mute des PipeWire-Stroms machte das Spiel stumm (A-20); eine einzelne ungeprüfte Methodenlücke der Benchmark-Serie (S4-39: `compare` nannte bei einem Lauf „real“, jetzt Mindestzahl 3).

**Offen:** O-18 (Cathedral-Wrap), O-22 (0,2 LU), O-23 (F-13), O-29 (Zählung der Stopps), O-30 (Dokumentetikett); neu in S4-40: O-31 (Probe `series`), O-32 (AB-06/AB-07), O-33 (Speicher im Mehrstreckenlauf), dazu die Werkzeugbefunde B-40-3…B-40-7 im Abschlussbericht §8.

## 8. Rollback

Dieses Dokument ist reiner Text; Rücknahme mit `git revert` des S4-40-Dokumentcommits (`16-rollback.md`).
