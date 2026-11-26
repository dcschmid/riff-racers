# Sprint 4 (Audio) — S4-05: Sound-Gap-Matrix mit Prioritäten

Stand: 2026-11-22, Branch `feat/sprint4-audio-forge`. Paket S4-05 (Teilbereich B, Audio Forge & Assets). **Dieses Paket ändert keine Laufzeit-, Audio-, Asset- oder Konfigurationsdatei und startet weder Engine noch GPU-Job**; es fügt Daten, ein Prüfwerkzeug, einen Test und Dokumentation hinzu. Es wird **kein Kandidat erzeugt**: die Matrix sagt nur, wofür S4-07/S4-08 später welche erzeugen dürfen.

Kennzeichnung wie in den früheren Paketen: **VERIFIED** = in diesem Paket an Dateien oder Daten belegt; `NOT TESTED` / `NOT MEASURED` / `BLOCKED` nach den gemeinsamen Regeln.

| Datei (in `docs/engineering/audio-sprint-4/`) | Inhalt |
|---|---|
| `audio-gap-matrix.csv` | **60 Zeilen**, eine je Einsatzfall (Ereignis oder Zustand), 21 Spalten |
| `gap-matrix-check.json` | Ergebnis der Prüfung: Trigger je Zeile, Abgleich Inventar ↔ Matrix, Abgleich der 34 Rennbus-Ereignisse, Zählung je Strecke |
| `tools/audio_pipeline/gap_matrix.py`, `tests/test_audio_gap_matrix.py` | das wiederholbare Prüfwerkzeug und sein Test (8 Fälle) |

## 1. Kurzbefund

1. **Der Bestand deckt die Kernereignisse breit ab.** Von 60 Einsatzfällen sind **29 abgedeckt** (`COVERED`: ein Klang ist angeschlossen), 1 ist ein toter Bestand (`industrial_hum`, F-015). **30 sind offen**: 9 teilweise, 10 Lücke, 9 zurückgestellt, 2 blockiert. Alle 87 Klang-IDs des Registers kommen in mindestens einer Zeile vor (0 ohne Zeile, beide Richtungen geprüft).
2. **P0 (Motor, Drift, Kontakt, Pit, essenzielle UI): 2 offene Lücken, beide im Boxenstopp:** das Abnehmen der alten Räder (`GM-PIT-05`, stumm) und das Ansetzen der neuen (`GM-PIT-06`, nur der Abschluss klingt). Motor, Drift, Reifen, Sprung, Kontakt und die UI-Kernpfade haben für ihre Ereignisse einen Klang; es gibt dort keine P0-Lücke (aber siehe Risiko 1: kein Hörtest).
3. **P1 (Track-Ambience, Publikum, Musikmomente und track-gebundene Klänge): 11 offene Zeilen.** Wesentlich: **kein Jubel** auf die Tribünen-Reaktion von Sprint 3 (nur Publikumsschleifen), **keine Stinger-Inhalte** (die Hooks laufen ins Leere), **kein Final-Lap-Stück** (`final_lap = null` bei allen fünf), **kein Wandmaterial** (Stein in der Cathedral, Eis auf Frostfire klingen wie Metall) und **kein Eis-Rollgeräusch** in den drei Frostzonen.
4. **P2: 17 offene Zeilen** (optionale Variation, unbelegte Möglichkeiten, Anschlüsse an Sprint-2-Dateien).
5. **Kandidatenplan:** `yes` für **6 Zeilen = 17 Stück** (9 SFX aus Stable Audio 3, 8 Musikstücke aus ACE-Step), `conditional` für 2 weitere (je 1 SFX, nur wenn der Bestand nicht trägt). **Jeder Kandidat hat einen verifizierten Auslöser**; 52 von 60 Zeilen erzeugen **nichts** (Wiederverwendung des Bestands oder reine Anschlussarbeit).
6. **Integrationsblockaden (2):** *Überholen* (kein verlässliches Rennbus-Ereignis, Sprint 3: `BLOCKED`) und *Donner zu den Blitzen* (die Blitze sind Dekoration ohne Ereignis und Markerzeit). Für den **Boxenstopp ist keine Blockade nötig:** die sichtbare Handlung ist eine reine Funktion der Servicezeit `p.service`, die auch `pit.lua` liest (§7).
7. **Kein Gameplay-, UI- oder Konfigurationseingriff und keine Freigabe nötig.** Acht Zeilen (`NEEDS_ADAPTER`) brauchen später einen Anschluss in Sprint-2-Dateien oder einen lesenden Aufruf in einer Sprint-3-Ausnahme-Datei; das ist in §8 als Übergabe benannt, nichts davon wird hier angefasst.

**Status: PASS** (Abnahmekriterien §11). Einschränkung: die Matrix ist eine **strukturelle** Aufstellung (Ereignis ↔ angeschlossener Klang). Ob ein Klang **gut klingt** oder fehlt, weil er schwach wirkt, ist ohne Hörtest nicht belegt (alle Probeläufe mit Null-Gerät, 01-audio-audit.md D-03).

## 2. Methode

* **Ereignisse** stammen aus drei Quellen, jede im Code belegt: (a) die Zuhörer-Tabelle und das Inventar der zehn Signale aus Sprint 3 (`docs/engineering/vfx-sprint-3/06-vfx-architecture.md` §1–§2); (b) die tatsächlich gesendeten Ereignisse des Rennbus (Quelltext-Scan, 34 Namen); (c) die Zustände, die `game/core/audio/*.lua` selbst liest (`audio-routing-map.md` §5).
* **Auslöser** je Zeile stehen in der Spalte `trigger_check` in maschinenlesbarer Form und werden vom Werkzeug **gegen den Quelltext** geprüft: `bus:<Ereignis>` braucht eine Sendestelle im Spiel, `src:<Datei>::<Text>` den Text in der Datei, `json:<Pfad>::<Schlüssel>` einen nicht leeren Schlüssel in den Strecken-/Audiodaten. Ergebnis: **60 von 60 Zeilen verifiziert** (`gap-matrix-check.json` → `rows`).
* **Abgedeckt** heißt: ein Register-Klang (oder ein Musik-Cue, oder Code) ist an genau diesen Auslöser angeschlossen. Es heißt nicht „gehört und gut“.
* **Gegenprüfung:** ein erster Entwurf behauptete „Pause öffnen/schließen ohne Ton“ und „Rewind-Bedienung ohne jeden Klang“. Die Suche in `game/ui/pause` und `game/ui/rewind` fand `back`/`confirm` beim Bedienen und Fortsetzen; die Zeilen `GM-UI-04`/`GM-UI-05` sind danach auf den **wirklich** stummen Teil verengt (Öffnen der Pause, Bibliothek/Löschen).

### 2.1 Prioritäten

| Stufe | Bedeutung (Regel des Pakets) | Anwendung hier |
|---|---|---|
| **P0** | Motor, Drift, Kontakt, Pit, essenzielle UI | nur wenn ein **sichtbares oder spielentscheidendes Kernereignis keinen oder einen falschen Klang** hat |
| **P1** | Track-Ambience, Publikum | dazu (Erweiterung, vom Inhaber änderbar): Musikmomente (Stinger, Final Lap) und **strecken- oder materialgebundene** Klänge, deren Grundklang schon läuft; Spalte `basis` der Zeile nennt den Grund |
| **P2** | optionale Variation | dazu: unbelegte Möglichkeiten (`DEFERRED`, kein Hörtest) und Anschlüsse ohne neues Asset |
| `-` | abgedeckt | |

Statuswerte: `COVERED`, `PARTIAL` (ein Klang läuft, deckt aber nicht den ganzen Einsatzfall), `GAP` (kein Klang), `DEFERRED` (Einsatzfall denkbar, **Beleg fehlt**, kein Kandidat), `BLOCKED` (Signal fehlt), `UNUSED` (Bestand ohne Aufrufer).

## 3. Ergebnis je Bereich

| Bereich | Zeilen | abgedeckt | teilweise | Lücke | zurückgestellt | blockiert |
|---|---:|---:|---:|---:|---:|---:|
| Motor | 5 | 3 | – | – | 2 | – |
| Drift | 5 | 4 | – | – | 1 | – |
| Reifen / Wetter | 4 | 3 | 1 | – | – | – |
| Sprung / Landung | 4 | 3 | – | 1 | – | – |
| Kontakt | 8 | 4 | 2 | 2 | – | – |
| **Boxenstopp** | 12 | 3 | 2 | 3 | 4 | – |
| Rennablauf (Countdown…Ziel, Groove) | 2 | 2 | – | – | – | – |
| UI | 6 | 2 | 3 | 1 | – | – |
| Ambience / Publikum | 10 | 4 (+1 unbenutzt) | 1 | – | 2 | 2 |
| Musik | 4 | 1 | – | 3 | – | – |
| **Summe** | **60** | **29** (+1 `UNUSED`) | **9** | **10** | **9** | **2** |

## 4. P0 — die zwei Lücken im Boxenstopp

Beide beziehen sich auf **sichtbar vorhandene Handlungen** der Mechaniker (§7), nicht auf erfundene Crew-Bewegungen.

| ID | Sichtbar | Heute | Lücke | Kandidat | Abhängigkeiten |
|---|---|---|---|---|---|
| `GM-PIT-05` | Vier Mechaniker nehmen die alten Räder ab und legen sie zurück (Servicezeit 0,28 bis 0,50) | nichts | stummes Abnehmen | `yes`: 2 SFX (Stable Audio 3), Rückfall `metal_clank` / `mw_metal_clank` aus der Weltbank | S4-20 (Ereignisvertrag; Zeitleiste vorhanden, **kein Marker nötig**), S4-07, **L13/A-10** vor Übernahme, S4-09 Hörfreigabe |
| `GM-PIT-06` | Neue Räder kommen heran (ab 0,50) und werden aufgesetzt (0,56 bis 0,74) | `pit_mount` (0,23 s) nur bei 0,74, am Ende der Montage | das Ansetzen bleibt stumm | `yes`: 2 SFX | wie oben; Synchronpunkt `tyres_fitted` bei 0,74 |

Der **Werkzeugklang** ist bereits abgedeckt: `pit_wrench` bei 0,14 (Lösen) und 0,76 (Festziehen), Tonhöhe an die Servicedauer angepasst (`pit.lua`). Die vier Mechaniker teilen eine Zeitleiste, vier getrennte Schläge wären nicht sichtbar. Die Zeile `GM-PIT-11` (Musik tritt beim eigenen Service um 3 dB zurück) ist ebenfalls abgedeckt.

## 5. P1 (11 offene Zeilen)

| ID | Bereich | Einsatzfall | Status | Kandidat | Anschluss | Paket |
|---|---|---|---|---|---|---|
| `GM-AMB-06` | Publikum | Tribünen jubeln: Start, letzte Runde, Ziel, Sprung auf Abkürzung (`session.cheer`, kein Bus-Ereignis) | PARTIAL | `yes`: 3 SFX (SA3) | `NEEDS_ADAPTER`: lesende Kantenerkennung auf demselben Rennzustand wie `cheer.lua`, **kein neuer Emitter im Rennen** | S4-27 |
| `GM-AMB-07` | Publikum | Überholen | **BLOCKED** | – | `BLOCKED` (Sprint 3 D-03) | S4-27 |
| `GM-MUS-02` | Musik | Stinger Sieg / Rekord / Freischaltung (`music.sting` findet keinen Eintrag) | GAP | `yes`: 3 (ACE-Step) | `READY` | S4-31 |
| `GM-MUS-03` | Musik | Final-Lap-Variante je Strecke (`final_lap = null` bei 5 von 5) | GAP | `yes`: 5 (ACE-Step) | `READY` (Hook `final_lap` vorhanden) | S4-29 |
| `GM-CON-04` | Kontakt | Wandmaterial: Stein/Schiene/schwer (Cathedral), Eis (Frostfire); Metall ist abgedeckt | PARTIAL | `yes`: 2 (SA3) | `NEEDS_ADAPTER`: Berührpunkt → Streckenknoten → `track/material.lua wall_style` (Sprint-3-Ausnahme E-3, lesend); kein zweiter Kontaktdetektor | S4-19 |
| `GM-DRF-08` | Reifen | drei Frostzonen auf Frostfire (`zone_enter kind="frost"`, danach `k.grip_scale < 1`) | PARTIAL | `conditional`: 1 (SA3), **zuerst** Bestand `wx_snow_swish` umgepitcht | `READY` | S4-26 |
| `GM-CON-06` | Kontakt | Kart von einer Zeitgefahr getroffen (`hazard_hit`) | PARTIAL | `no` | **NOT TESTED**, ob der Treffer schon einen Aufprall auslöst; erst Engine-Prüfung | S4-19 |
| `GM-PIT-01` | Boxenstopp | Boxenwunsch, Rücknahme, Reifenwahl des Menschen (kein Klang) | GAP | `no` (`confirm`/`disabled` reichen) | `NEEDS_ADAPTER` (HUD ist Sprint 2) | S4-20 |
| `GM-PIT-03` | Boxenstopp | Kart hält im Boxenplatz | GAP | `conditional`: 1 (SA3), zuerst `tyre_lockup` leise | `READY` | S4-20 |
| `GM-PIT-09` | Boxenstopp | Freigabe (`pit_release`) klingt als `groove_ready` (Belohnungston) | PARTIAL | `no` | `READY`: Entscheidung im Ereignisvertrag | S4-20 |
| `GM-UI-03` | UI | Fahrerwechsel spielt `confirm` bei jedem Schritt, bis 10 mal je Sekunde (G-09) | PARTIAL | `no` (`navigate` + Entprellung) | `NEEDS_ADAPTER` (`game/ui/championship/audio.lua`, Sprint 2) | S4-32 |

## 6. P2 und zurückgestellt (17 Zeilen)

* **Zurückgestellt (`DEFERRED`, 9):** Leerlauf-/Gas-weg-Ebene und Kart-Timbre (`GM-ENG-04/05`), Varianten der häufigen Einmalklänge (`GM-DRF-09`; nur 5 von 87 IDs haben echte Varianten), Einfahrt/Ausfahrt und Zurücktreten in der Box (`GM-PIT-02/08/10`; ein Zurücktreten macht kein typisches Geräusch), Boxengasse als Klangort (`GM-PIT-12`; Funk und Zurufe wären Stimmen), Flammentürme (`GM-AMB-08`), **Kathedralen-Hall** (`GM-AMB-09`: im Projekt gibt es keinen Laufzeit-Hall, `grep reverb game/` ohne Treffer; ob die Defold-Sound-API 1.14.1 einen anbietet, ist hier **NOT VERIFIED**, S4-24 prüft es).
* **Lücke ohne Kandidat (`GAP`, `no`):** Bonus der Landezone (`GM-JMP-04`), Zurücksetzen des Karts (`GM-CON-07`), Förderband Iron Chorus (`GM-CON-08`), HUD-Hinweise (`GM-UI-06`; Audio darf nie Pflichtsignal sein), Duell-Mix (`GM-MUS-04`; reine Mixlogik).
* **Teilweise (`PARTIAL`, `no`):** Pause öffnen (`GM-UI-05`), Rewind-Bibliothek (`GM-UI-04`).
* **Blockiert (P2):** Donner (`GM-AMB-05`).

## 7. Abgleich gegen die Boxenstopp-Animation

Die sichtbare Wartung ist **eine** normierte Zeitleiste `service_motion.sample(t)` (`game/core/racers/service_motion.lua`), `t = p.service` (0 bis 1 über 2 bis 4 s, `pitstop.json`). `pit.lua` liest **denselben** Wert (Kopfkommentar: „no independent service timer“). Es gibt **keine** Animationsmarker und keine Bus-Ereignisse für die Mechaniker-Handlungen; sie sind auch nicht nötig, weil jede Handlung ein festes Fenster hat:

| Fenster `t` | Dauer bei 2 / 4 s | Sichtbare Handlung | Klang heute | Zeile |
|---|---|---|---|---|
| 0,01 – 0,14 | 0,26 / 0,52 s | Mechaniker treten an die Räder heran (Abstand `stand` 1,24 → 0,86 m) | – (kein Geräusch erwartet) | – |
| 0,14 – 0,28 | 0,28 / 0,56 s | Werkzeug löst die Muttern | `pit_wrench` bei 0,14 | `GM-PIT-04` ✔ |
| 0,28 – 0,50 | 0,44 / 0,88 s | alte Räder ab, zurückgelegt | **nichts** | `GM-PIT-05` **P0** |
| 0,50 – 0,74 | 0,48 / 0,96 s | neue Räder heran und aufgesetzt | `pit_mount` bei 0,74 (nur Ende) | `GM-PIT-06` **P0** |
| 0,76 – 0,89 | 0,26 / 0,52 s | Werkzeug zieht fest | `pit_wrench` bei 0,76 | `GM-PIT-07` ✔ |
| 0,88 – 1,0 | 0,24 / 0,48 s | Mechaniker treten zurück (`stand` wächst wieder), Chef prüft (`chief_check`) | – | `GM-PIT-08` zurückgestellt |
| `PIT_RELEASE` (+1,5 s) | | Chef gibt frei (`chief_release`), Kart fährt los | `groove_ready` nur für den Spieler | `GM-PIT-09` P1 |

Weitere Zustände (`pit/manager.lua`): Wunsch (`PIT_REQUESTED`), Einfahrt, Tempolimit, Halt (`PIT_STOPPED`), Ausfahrt, Einfädeln; sie sind als Zustand lesbar (`kart.pit.state`), ein Bus-Ereignis tragen nur `pit_release`, `tyres_fitted` und `pit_stop_done`. **Daraus folgt keine Integrationsblockade.** Belegt in `game/core/racers/pit_service.lua:86-104`: alle vier Mechaniker und alle vier Räder lesen dasselbe `t` und dieselbe `sample(t)`; es gibt **keine** Zeitstaffelung je Rad. Ein Klang je Rad zu eigener Zeit wäre deshalb eine Änderung der Animation (Sprint 1/3), nicht des Tons. **Hinweis für S4-20:** die Sicht zeigt höchstens **zwei** Services in der Nähe (`pit_service.lua` Kopfkommentar), `pit.lua` spielt dagegen für jeden Gegner-Service bis 32 m; ob dort ein Klang ohne sichtbare Mannschaft entstehen kann, ist **NOT TESTED**.

## 8. Abgleich gegen die Sprint-3-Ereignisse

Zehn Signale des Sprint-3-Inventars und ihre Zeilen (Quelle der Spalte „Signal“: `06-vfx-architecture.md` §2):

| # | Signal | Art | Klang heute | Zeile(n) |
|---|---|---|---|---|
| 1 | Drift | Bus `drift_start/_charge/_boost`; Ende nur als Zustand | ✔ | `GM-DRF-01…04` |
| 2 | Gripverlust | Zustand (`drifting`, `lat_capped`, `tyres[i].lock/smoke`) | ✔ `tyre_skid`, `tyre_lockup` | `GM-DRF-06`, `-08` |
| 3 | Kollision | Bus `significant_collision`, `wall_contact` (roh nicht entprellt, Audio entprellt) | ✔ | `GM-CON-01…03`, `-04` |
| 4 | Absprung | Bus `jump` (nur Rampen) | ✔ | `GM-JMP-01` |
| 5 | Landung | Bus `land` (+ `jump_landing` in Landezonen) | ✔ `land`; `jump_landing` hat keinen Verbraucher | `GM-JMP-03`, `-04` |
| 6 | Überholen | **kein Bus-Ereignis** | – | `GM-AMB-07` **BLOCKED** |
| 7 | Start | Zustand `race.phase`/`go_serial` | ✔ `countdown`, `go` | `GM-FLW-01`, `GM-AMB-06` |
| 8 | Box | Bus `pit_release`, `pit_stop_done`, `tyres_fitted` + Zustand | teilweise | `GM-PIT-*` |
| 9 | Letzte Runde | Zustand (`laps`) | ✔ `final_lap` (Ton); **Musik ohne Variante** | `GM-FLW-01`, `GM-MUS-03` |
| 10 | Ziel | Zustand (`finished`) | ✔ `finish` | `GM-FLW-01`, `GM-AMB-06` |

**Alle 34 Rennbus-Ereignisse** (Quelltext-Scan, `gap-matrix-check.json` → `events`) sind zugeordnet: **17** werden im Audio-Code genannt (darunter `beat`/`music_section`, die `clock.lua` selbst sendet), **9** stehen in einer Zeile (`belt_enter`, `boost_pad`, `hazard_hit`, `jump_landing`, `recovery`, `rivalry_change`, `tyre_damage`, `tyres_fitted`, `zone_enter`), **8** sind mit einem schriftlichen Grund als nicht hörbar ausgewiesen (`boost_lane`, `groove_gain`, `pit_stop_done`, `race_incident`, `remix_requested`, `rivalry_resolved`, `section_enter`, `weather_change`; Gründe im Werkzeug). **0 Ereignisse ohne Zuordnung.** Die Ereignisse des Reaktions-Controllers (`overtake_completed`, `near_miss`, `close_duel` …) laufen **nicht** über den Rennbus und sind bewusst ausgenommen. Die Prüfung „Audio nennt das Ereignis“ ist ein **Textabgleich**, kein Laufzeitbeweis.

## 9. Integrationsblockaden und Anschlüsse

| Zeile | Art | Was fehlt | Besitzer / Weg |
|---|---|---|---|
| `GM-AMB-07` Überholen | **BLOCKED** | verlässliches Rennbus-Ereignis | Sprint 3 (D-03); ein zweiter Überholdetektor im Ton ist ausgeschlossen. Alternative: nur der Zustand `session.cheer` |
| `GM-AMB-05` Donner | **BLOCKED** | Ereignis oder Markerzeit der dekorativen Blitze (`life.lua`, Klasse `storm`) | Sprint 3 (Freigabe) |
| `GM-AMB-06`, `GM-AMB-08` | `NEEDS_ADAPTER` | Kantenerkennung auf `session.cheer`-Zustand | S4-27: nur lesen, kein neuer Emitter |
| `GM-CON-04` | `NEEDS_ADAPTER` | Berührpunkt → Knoten → `wall_style` | S4-19: lesender Aufruf in `track/material.lua` (Ausnahme E-3) |
| `GM-PIT-01` | `NEEDS_ADAPTER` | Klangaufruf aus dem HUD | Sprint-2-Besitzer, Parametervertrag |
| `GM-UI-03/04/05/06` | `NEEDS_ADAPTER` | Klangaufrufe in `game/ui/championship/audio.lua`, `game/ui/rewind`, `game/ui/pause`, HUD | Sprint-2-Besitzer, Vorschlag statt ungefragter Änderung (S4-32/S4-35) |

## 10. Kandidatenplan (Eingabe für S4-07, S4-08)

| Zeile | Stück | Quelle (Lizenzstufe) | Zweck / Auslöser |
|---|---|---|---|
| `GM-PIT-05` | 2 SFX: Rad ab, Rad ablegen | Stable Audio 3 (**REVIEW**) | Servicefenster 0,28–0,50 |
| `GM-PIT-06` | 2 SFX: Rad ansetzen | Stable Audio 3 (**REVIEW**) | Servicefenster 0,50–0,74 |
| `GM-CON-04` | 2 SFX: Aufprall Stein, Aufprall Eis (mittel) | Stable Audio 3 (**REVIEW**) | `wall_contact` in Cathedral-Stein-Stretches und auf Frostfire |
| `GM-AMB-06` | 3 SFX: Jubel Start, letzte Runde, Ziel (ohne Sprache) | Stable Audio 3 (**REVIEW**) | Tribünen-Schwall aller fünf Strecken |
| `GM-MUS-02` | 3 Stinger: Sieg, Rekord, Freischaltung | ACE-Step (**CLEAR**) | Hooks `victory`, `new_record`, `reward_unlock` |
| `GM-MUS-03` | 5 Final-Lap-Varianten, je Strecke | ACE-Step (**CLEAR**) | Hook `final_lap` |
| `GM-DRF-08`, `GM-PIT-03` | je 1 SFX, **nur falls** der Bestand nicht trägt | Stable Audio 3 (**REVIEW**) | Frostzonen, Halt im Boxenplatz |

Regeln, die das Werkzeug erzwingt und der Test prüft: Kandidat nur bei Status `GAP`/`PARTIAL` **und** verifiziertem Auslöser, mit Zielpaket und mindestens einer geplanten Variante; als Quelle nur ACE-Step oder Stable Audio 3, nie die Dasheng-Kette (BLOCKED); jede SA3-Zeile nennt **L13** (Stability-Registrierung, A-10) als Abhängigkeit: Kandidaten dürfen **außerhalb** des Repositorys entstehen, übernommen wird nach der Registrierung (14-licenses.md). **Hinweise für S4-07:** KI-Jubel kann Sprachreste enthalten (früh aussortieren, keine Fahrerstimmen); die Machbarkeit **sehr kurzer** ACE-Step-Stücke (2 bis 6 s) ist `NOT TESTED` (der Rauchtest lief mit 10 s); BPM-Angaben im Prompt sind keine gemessene Geschwindigkeit.

## 11. Abnahmekriterien

* [x] **Kein Kandidat ohne konkreten Einsatzfall.** 8 von 60 Zeilen haben einen Kandidaten (6 `yes`, 2 `conditional`); jede dieser Zeilen hat einen vom Werkzeug **geprüften** Auslöser; 52 Zeilen erzeugen nichts. Gegenprobe im Test: ein Kandidat ohne Auslöser, ohne Zielpaket, auf einer abgedeckten Zeile oder aus einer unzulässigen Quelle wird abgelehnt.
* [x] **P0-Lücken und Abhängigkeiten sind explizit priorisiert.** 2 P0-Zeilen mit Abhängigkeiten (§4); jede P0-Zeile muss `dependency` und `integration` tragen (Test). Für die anderen P0-Bereiche ist „keine Lücke“ **nur strukturell** belegt (Risiko 1).

## 12. Nachweise und Tests

Umgebung: Fedora 44, Python 3.14 (Systempython, nur Standardbibliothek), Branch `feat/sprint4-audio-forge`, Arbeitsbaum sauber vor dem Paket.

| # | Prüfung | Befehl | Ergebnis |
|---|---|---|---|
| 1 | Matrix gegen Projekt | `python3 -I tools/audio_pipeline/gap_matrix.py check` | **PASS**: 60 Zeilen, 60/60 Auslöser verifiziert, 0 Register-IDs ohne Zeile, 0 Bus-Ereignisse ohne Zuordnung |
| 2 | Werkzeugtest mit eingeschleusten Fehlern | `python3 -W error -m unittest tests.test_audio_gap_matrix` | **OK**, 8 Fälle: echte Matrix, byteidentische Wiederholung, Kandidat ohne Auslöser/Ziel/auf abgedeckter Zeile, Quellenregeln (L13, Dasheng), unbekannte ID und Auslöser, Inventarlücke in **beide** Richtungen (entfernte Zeile, neues Ereignis), P0 ohne Abhängigkeit, Blockade ohne Integrationsstatus |
| 3 | Inventar-gegen-Gap-Abgleich | in 1 enthalten | alle **87** IDs von `sounds.json` in mindestens einer Zeile (`GM-AMB-10` hält `industrial_hum`, F-015); 24 Musik-Cues über `music:`-Einträge |
| 4 | Ereignis-Abgleich (Ersatz für den noch fehlenden Katalog) | in 1 enthalten | 34 Rennbus-Ereignisse: 17 Audio, 9 Zeile, 8 begründet ausgenommen |

**Nicht getan, bewusst:** kein Engine-Start, kein Hörtest, keine Messung, kein Erzeugen eines Kandidaten, kein GPU-Job. **„Review mit Audio-Event-Matrix“:** eine eigenständige Audio-Event-Matrix (Ereigniskatalog) gibt es erst mit **S4-10**; abgeglichen wurde stattdessen gegen die Ereignisliste in `audio-routing-map.md` §5 und den Quelltext-Scan der Sender (Prüfung 4). Der Abgleich gegen den späteren Katalog ist **NOT TESTED**.

## 13. Risiken und offene Punkte

1. **Kein Hörtest.** `COVERED` heißt „angeschlossen“. Mängel, die man nur hört (zu dünner Motor, störende Wiederholung, fehlender Hall), erscheinen als `DEFERRED` und können beim ersten Hörprotokoll (S4-11, S4-38) zu P0/P1 werden.
2. **Lizenz.** Alle 9 SA3-Stücke (plus 2 bedingte) hängen an der Stability-Registrierung (A-10); die 8 Musikstücke an der Machbarkeit sehr kurzer ACE-Step-Ausgaben.
3. **Zwei Blockaden** (Überholen, Donner) brauchen eine Entscheidung des Sprint-3-Besitzers; ohne sie bleibt der Publikumsjubel auf den Schwall-Zustand beschränkt.
4. **Prioritätsregel erweitert** (Musikmomente, strecken-/materialgebundene Klänge als P1): vom Inhaber änderbar; die Spalte `basis` nennt je Zeile den Grund.
5. **Ereignis-Scan textuell:** dynamisch gebaute Ereignisnamen würde er nicht sehen; die Quelle der zehn Sprint-3-Signale und der Audio-Code wurden zusätzlich von Hand gelesen.
6. **Fremde Dateien:** `GM-CON-04` und die `NEEDS_ADAPTER`-Zeilen berühren später Sprint-2-/Sprint-3-Flächen: nur über Vertrag oder mit Freigabe.

Freigaben: **keine nötig** (kein `game.project`, kein Manifest, kein Laufzeit-, UI- oder Gameplay-Eingriff).

## 14. Übergaben

| Paket | Bekommt aus der Matrix |
|---|---|
| S4-06 / S4-07 | Presets und Kandidaten nach §10 |
| S4-08 | Stinger und Final-Lap-Varianten (`GM-MUS-02/03`) |
| S4-10 | Ereigniskatalog; `GM-CON-06`, `GM-AMB-06/07` brauchen verlässliche Signale |
| S4-19 | `GM-CON-04`, `-06`, `-07` |
| S4-20 / S4-21 | Zeilen `GM-PIT-*`, Zeitleiste §7 |
| S4-26 / S4-27 | `GM-DRF-08`, `GM-AMB-05/06/07` |
| S4-29 / S4-31 | `GM-MUS-02/03` |
| S4-32 / S4-35 | `GM-UI-03…06` (Sprint-2-Verträge) |

## 15. Rollback

Das Paket fügt nur Dateien hinzu (CSV, JSON, Werkzeug, Test, zwei Dokumente) und ändert eine Zeile im Freigabeprotokoll (`00-scope-and-safety.md`, Testname in der Freeze-Prüfung). Zurück mit `git revert <Commit>`; es gibt keine Laufzeitfolge. Die Prüfausgabe lässt sich jederzeit mit `python3 -I tools/audio_pipeline/gap_matrix.py check` neu erzeugen (überschreibt nur `gap-matrix-check.json`).


## 16. S4-09: Freigabe-Gate, Exporte, Laufzeit (Stand 2026-11-23)

**Ergebnis:** **28 Laufzeit-Dateien** sind freigegeben und im Spiel: **21 Effekte** in 8 Klängen (Varianten, die abwechselnd laufen) und **7 Musik-Cues**. Jede hat **beide** Freigaben: die **technische** Prüfung an der Vorbis-Datei, die das Spiel lädt (`asset_gate.py qa`: 28 von 28 **PASS**), und die **Hörfreigabe** des Inhabers, mit Datum und Wortlaut (`listening-approvals.json`). Das Manifest `approved-assets.csv` (38 Spalten) führt je Datei Quelle, Version, Verarbeitung, Hashes (Quelle, Rezept, WAV, Vorbis), QA-Werte, Lizenzstufe, Zielreferenz, Variantengruppe und den Stand der Anbindung. Ein Test (`tests/test_asset_gate.py`) stellt sicher, dass **kein** freigegebenes Rezept oder Musik-Cue ohne Zeile im Manifest und keine Zeile ohne Hörfreigabe existiert.

### 16.1 Die zwei Hälften des Gates, getrennt

* **Technisch** (Werkzeug, echte Decoder: ffprobe/ffmpeg/libvorbis, 4-fach überabgetastete Spitze, EBU-R128-Lautheit): Format (Vorbis, 44,1 kHz, 1 Kanal für Effekte, 2 für Musik), **nicht stumm** (Spitze über −50 dBFS), **kein Vollausschlag** (0 Samples ≥ 0,999), **wahre Spitze** höchstens −1 dBTP (Effekte) / −2 dBTP (Musik, Grenze aus `music.json`), **Dauer** im Rezept ± 50 ms, **harte Kanten** (erstes/letztes Sample ≤ 0,02), **Gleichanteil** ≤ 0,01, Hashkette Quelle → Rezept → WAV → Vorbis. Das Prüfwerkzeug ist an erzeugten Defekten (stumm, übersteuert, falsche Kanalzahl, falsche Dauer, harte Kante, Gleichanteil) getestet; **Loop-Artefakte:** keine der 28 Dateien läuft als Schleife (die Final-Lap-Stücke und Stinger spielen einmal; der Spieler kehrt 2 s vor dem Ende eines Stücks zum Rennstück zurück); die Naht ist trotzdem gemessen (`qa_loop_or_ending`).
* **Manuell** (Inhaber, `listening-approvals.json`): drei Hörsätze am 2026-11-23: Publikum „ja die sind jetzt alle gut :-) Danke“, Schläge „ja passt alles“, Musik „ich finde die alle gut geworden. nehmen wir alle rein kannst es ja abwexhselnd dann abspielen“. **Der Inhaber hat ein Gesamturteil je Hörsatz gegeben, keines je Kriterium** (Genre-Treffer, Natürlichkeit, Ermüdung, Loop, Sprachartefakte): ich behaupte keine Einzelantwort. Sprachartefakte der Modellmusik sind **NOT MEASURED** (ein Messgerät hört sie nicht); sie stützen sich auf dieses Gesamturteil.

### 16.2 Reproduzierbare Exporte (konkrete Befehle)

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/asset_gate.py apply-sfx     # Quellen (Hash geprüft), Registry-Packs, 21 Rezepte `synth: approved`, 8 Einträge in sounds.json
./tools/audio process --only gameplay/pit_wheel_,collision/wall_,race/crowd_    # WAV (tools/audio_pipeline/approved.py) und Vorbis q6 (vorbis.py)
.cache/ui-qa/bin/python tools/audio_pipeline/asset_gate.py apply-music   # Master 44,1 kHz Stereo (ffmpeg, bitexact), Registry, music.json, Gain
./tools/audio music-process                                               # Vorbis q6 nach den Regeln von music_dsp.py (Spitze höchstens −2 dBTP)
./tools/audio generate && ( cd tools/asset_import && python3 -c "from presentation_assets import build as p; from shell_assets import build as s; p(); s()" )   # Bänke, Szenen, Credits (S4-E2)
.cache/ui-qa/bin/python tools/audio_pipeline/asset_gate.py manifest      # QA und approved-assets.csv
```

Der **Effekt-Export** ist **nur Zuschnitt, Blende und ein statischer Gain** (`approved.py`, neue Rezeptart `approved`): derselbe Schnitt, den der Inhaber gehört hat; die Standard-Rezeptkette des Projekts (Bandpass 80–6000 Hz, RMS-Ziel, tanh-Sättigung) wird hier **bewusst nicht** benutzt. Mono 44,1 kHz PCM16, Spitze −12 dBFS (Projektstandard), danach Vorbis q6. Der **Musik-Export** nimmt den Kandidaten als Master (die Stinger als den gehörten Ausschnitt mit 5 ms Einblendung und 0,25 s Ausblendung), Gain auf rund −16 LUFS bei höchstens −2 dBTP (0,6 dB Reserve für das Vorbis-Überschwingen; der erste Versuch ohne Reserve wurde vom Codierer abgelehnt).

### 16.3 Die Effekte (21 Dateien in 8 Klängen)

| Klang (`sounds.json`) | Varianten | Quelle | Lizenz | Zielreferenz |
|---|---:|---|---|---|
| `crowd_start_swell` | 2 | Freesound 764164, Freesound 829453 | L36 REVIEW | S4-27: cheer swell at the start (race.go_serial edge) |
| `crowd_last_lap_swell` | 2 | Freesound 397434, Freesound 398258 | L36 REVIEW | S4-27: cheer swell on the final-lap edge |
| `crowd_finish_swell` | 2 | Freesound 645337, Freesound 829453 | L36 REVIEW | S4-27: cheer swell when a driver finishes |
| `pit_wheel_off` | 3 | Kenney Impact Sounds (Zip) | L32 CLEAR | S4-20: pit.lua, wheels coming off the hubs (service 0.28 to 0.50) |
| `pit_wheel_laydown` | 3 | Kenney Impact Sounds (Zip) | L32 CLEAR | S4-20: pit.lua, wheels laid down (service 0.28 to 0.50) |
| `pit_wheel_fit` | 3 | Kenney Impact Sounds (Zip) | L32 CLEAR | S4-20: pit.lua, wheels fitted (service from 0.56) |
| `wall_stone_hit` | 3 | Kenney Impact Sounds (Zip) | L32 CLEAR | S4-19: collision on a stone wall material |
| `wall_ice_hit` | 3 | Kenney Impact Sounds (Zip) | L32 CLEAR | S4-19: collision on an ice wall material |

**Abwechselnd:** der Stimmen-Verteiler (`voices.lua`: `def.components[(start+i-1)%#def.components+1]`) läuft reihum durch die Komponenten eines Klangs, **die Varianten spielen also abwechselnd**, ohne eine Zeile Lua. **Angebunden an Ereignisse war keiner dieser Effekte** (Stand S4-09; seither angebunden: Boxenstopp S4-20, Wandmaterial S4-19, **Publikum S4-27**: `game/core/audio/crowd.lua`, drei Kanten des Rennzustands, siehe `sprint3-audio-handoff.md`): die Auslöser sind Aufgabe von **S4-20** (Boxenstopp, Zeitleiste), **S4-19** (Wandmaterial) und **S4-27** (Publikum); ein Klang, der registriert, aber nicht ausgelöst wird, spielt nie. Das ist die Grenze meines Pakets (Lua-Code in `pit.lua`, `contact.lua`, `cheer`-Anbindung, `game.project`).

### 16.4 Die Musik (7 Cues)

| Cue (`music.json`) | Erzeuger | Dauer | Pegel (Vorbis) | Seed | Anbindung |
|---|---|---:|---|---:|---|
| `frostfire_run_final_lap` | ACE-Step 1.5 via GAF (text2music) | 59.6 s | -16.0 LUFS / -2.7 dBTP | 860901042 | tracks.frostfire_run.final_lap in music.json |
| `new_record_sting` | ACE-Step 1.5 via GAF (text2music) | 3.34 s | -16.1 LUFS / -2.6 dBTP | 820279092 | worlds.metal.new_record_sting in music.json (results mode, overlay at gain 0.65) |
| `reward_unlock_sting` | ACE-Step 1.5 via GAF (text2music) | 3.23 s | -16.1 LUFS / -3.9 dBTP | 393372257 | worlds.metal.reward_unlock_sting in music.json (results mode, overlay at gain 0.65) |
| `razorline_riot_final_lap` | ACE-Step 1.5 via GAF (cover, cover strength 0.8) | 90.0 s | -16.6 LUFS / -2.2 dBTP | 32023804 | tracks.razorline_riot.final_lap in music.json |
| `cathedral_of_ash_final_lap` | ACE-Step 1.5 via GAF (cover, cover strength 0.8) | 90.0 s | -16.0 LUFS / -2.8 dBTP | 676900709 | tracks.cathedral_of_ash.final_lap in music.json |
| `victory_sting` | ACE-Step 1.5 via GAF (text2music) | 3.59 s | -16.0 LUFS / -5.0 dBTP | 13286775 | worlds.metal.victory_sting in music.json (results mode, overlay at gain 0.65) |
| `machine_reign_final_lap` | ACE-Step 1.5 via GAF (cover, cover strength 1.0) | 90.0 s | -19.8 LUFS / -2.5 dBTP | 198888050 | tracks.machine_reign.final_lap in music.json |

**Die Musik ist angebunden, rein über Datenfelder, die die Engine schon auswertet:** `tracks.<strecke>.final_lap` (vier Strecken) und `worlds.metal.<name>_sting` (drei Stinger). `music.lua` startet das Final-Lap-Stück 2 s nach dem Hook (`play(cue, 0,8, 0,8 s)`) und kehrt 2 s vor seinem Ende zum Rennstück zurück; Stinger legt `music.sting` nur im Ergebnismodus als Overlay (Gain 0,65) über die Ergebnismusik. **`iron_chorus` hat keinen Eintrag** (kein verträglicher Take in S4-08). **Abwechseln** gibt es bei Musik nicht: ein Moment hat eine Cue-ID (die zwei Reserve-Takes von `razorline_riot` und `cathedral_of_ash` wurden nicht gehört und sind nicht freigegeben). `machine_reign_final_lap` liegt mit −19,8 LUFS um 3,8 LU unter den anderen: die Spitze der Datei begrenzt den Gain; ein Pegelabgleich gehört zu S4-29/S4-34.

### 16.5 Kapazität und Freeze

* **Kapazität** (`./tools/riff-capacity`, `game.project` **unverändert**): `sound.max_component_count` **149 von 192** (77,6 %, **OK**; mit einer Stimme je Variante, zwei Stimmen hätten 164 = 85 % **WARN** ergeben); `sound.max_sound_data` **112 von 128** (87,5 %, **WARN** ohne empfohlene Änderung: der empfohlene Wert 128 ist der heutige); `collectionfactory.max_count` 24 von 128. Gesamturteil des Werkzeugs **WARN**, nicht FAIL. Wenn das Urteil OK werden soll: `sound.max_sound_data` auf 160 anheben (Änderung in `game.project`, **nicht angewendet**, braucht Ihre Freigabe) oder Varianten streichen.
* **Freeze:** **S4-E2** in `00-scope-and-safety.md` §5: erzeugte Szenen- und Registerdateien außerhalb der S4-Pfade (`race_*.collection`, `main.collection`, `app.collection`, `registry.json`, `THIRD_PARTY_NOTICES.txt`, Credits); kein Lua, kein `game.project`, kein Manifest.

### 16.6 Tests und Nachweise (VERIFIED)

`tests/test_asset_gate.py` (8 Fälle: Manifest = freigegebene Menge, Hashes aktuell, alle Laufzeitprüfungen `content.check()` und `music.check()`, native Abwechslung, nur Musik angebunden, Defekterkennung, Export deterministisch); `./tools/audio check`; `./tools/defold build`; **`./tools/defold audio-smoke` (Rennen, 3 Runden, echte Wiedergabe in eine Null-Senke): PASS, 264,5 s, Spitze −11,7 dBFS, 0 Samples am Anschlag**; Musikmodus auf `razorline_riot` (`RIFF_TRACK=razorline_riot ./tools/defold audio-smoke --mode music --test-music 2`): **die Engine startet `razorline_riot_final_lap` 2,1 s nach dem Final-Lap-Hook** (`MUSIC_RESPONSE mode=final` bei 152,3 s, `MUSIC_PROBE_CUE razorline_riot_final_lap` bei 154,6 s, `banks=3`), danach `results_main`; **0 Fehlerzeilen** im Log; die Aufnahme der Engine ist über den Wechsel **lückenlos** (5-s-Pegel −25 dB davor, −24 dB danach, keine Stille). **Ehrlich dazu:** der Schalter beendet sich mit `MUSIC_PROBE_PASS` nur im Ergebniszustand `results_final`; diesen Zustand hat der Lauf **nicht** erreicht, die Probe lief in ihr Zeitlimit (360 s und im Wiederholungslauf 900 s), die Ergebnismusik schleifte weiter. Der Mangel liegt in der Abbruchbedingung der Probe (die Basislinie AB-09 in `baseline/protocol.md` beendet dieses Szenario deshalb über Logzeilen und 10 s nach dem Ergebnisstart), **ich habe das nicht gegen den Stand vor meinen Änderungen verglichen: NOT TESTED**. Das Kriterium der Basislinie AB-09 (`MUSIC_RESPONSE mode=final` und `mode=results` im Log) ist erfüllt. Die Stinger sind **nicht** in der Engine gehört worden (kein Lauf löst `victory`/`new_record`/`reward_unlock` im Ergebnismodus aus): **NOT TESTED** in der Engine; sie sind technisch geprüft, in `music.json` angebunden und vom Build geladen.

### 16.7 Risiken

(1) **Herkunft der Publikumsaufnahmen** (L36, REVIEW, mit Ihrer Zustimmung im Spiel): keine Urheberkette geprüft; (2) **KI-Musik**: die Rechtslage der urheberrechtlichen Bewertung ist nicht geklärt (L20); (3) **Pegel nicht abgeglichen** (Effekte −12 dBFS, Musik rund −16 LUFS): die Mischung gehört zu S4-33/S4-34; (4) **WARN** bei `sound.max_sound_data`; (5) die Rohmaster der Modellmusik liegen **nur lokal** (`assets/audio/source/gaf/w01_*.wav`, von Git ignoriert wie alle Master dieses Projekts): im Spiel steckt das Vorbis, die Registry trägt die Prüfsumme.

### 16.8 Rückbau

Je Gruppe: Einträge in `recipes.json`/`sounds.json` (Effekte) bzw. `music.json` (Cues, `final_lap`, `*_sting`) entfernen, `./tools/audio process|music-process|generate` und die Szenen-/Credits-Erzeugung neu laufen lassen, die Registry-Packs `audio-fs-*` und `generated-w01_*_final_lap_v1`/`generated-w01_sting_*` löschen; oder `git revert` der S4-09-Commits. Die Kandidaten bleiben im Kandidatenspeicher.
