# Sprint 4 (Audio) — S4-20: Sound-Event-Vertrag des Boxenstopps (`pitstop-audio-event-contract.md`)

Stand: 2026-11-25, Branch `feat/sprint4-audio-forge`. Gilt für `game/core/audio/pit.lua` (der Verbraucher) und seine Anbindung in `game/core/audio/session.lua`. **Der Ton liest, er schreibt nie:** Zustand, Dauer und Strategie des Boxenstopps gehören `game/core/pit/` (Gameplay-Freeze, unberührt); die sichtbaren Bewegungen gehören `game/core/racers/pit_service.lua` und `service_motion.lua` (unberührt).

Kennzeichnung: **VERIFIED** = an Dateien/Code, an den Clips der Modelle oder an einem Lauf der echten Engine belegt (Test genannt); `NOT TESTED` / `NOT MEASURED` nach den gemeinsamen Regeln.

## 1. Was ein Boxenstopp wirklich zeigt und sendet (VERIFIED)

### 1.1 Die Zustände (`pit/manager.lua`, `STATES`) und was dazu sichtbar ist

| Zustand | Wann | Sichtbar | Bus-Ereignis | Ton |
|---|---|---|---|---|
| `RACING` | normales Fahren | — | — | — |
| `PIT_REQUESTED` | der Wunsch ist gestellt (Taste des Spielers, Entscheidung der KI), bis zur Gasse | HUD (Sprint 2) | — (nur `print RIFF_PIT`) | **confirm** beim Spieler (§3.1) |
| `PIT_ENTRY`, `PIT_SPEED_LIMITED` | Einfahrt, Tempolimit | Abbremsen; **keine** Mannschaft | — | keiner (§4); **A-19:** Kante „Limiter rastet ein“ (erster begrenzter Zustand, stumm bis ein Klang registriert ist, 07-pitstop-audio.md §17) |
| `PIT_APPROACH`, `PIT_WAITING` | Weg zum Platz, Warten auf einen freien Platz | die Mannschaft erscheint (`pit_service.lua` legt sie ab `PIT_APPROACH` an, `bay>0`) | — | keiner |
| `PIT_STOPPED` | das Kart steht (Tempo < 0,8 m/s, Radius 2,5 m) | die Mannschaft steht schon | — | keiner (§4) |
| **`PIT_SERVICING`** | der Service, `p.service` 0 bis 1 | **alle Handlungen von §2** | `tyres_fitted` bei 0,74 (der Reifenwechsel des Spiels) | **sechs Klänge** (§3.2) |
| `PIT_RELEASE` | das Schild geht hoch (`chief_release`), 1,5 s | der Chef gibt frei | **`pit_release`** | **groove_ready** nur beim Spieler (§3.3) |
| `PIT_EXIT`, `PIT_MERGE` | Ausfahrt, Einfädeln | die Mannschaft ist weg | **`pit_stop_done`** am Ende | keiner (§4); **A-19:** Kante „Limiter löst sich“ beim ersten Schritt von `PIT_MERGE` (stumm, §17) |

Die Zustandswechsel sendet das Spiel **nicht** auf den Bus (nur `print RIFF_PIT state=...`, `pit/manager.lua:transit`): der Ton liest `kart.pit.state` in jedem Bild. Das ist verlustfrei, solange ein Zustand mindestens ein Bild dauert; der einzige Zustand, der in einem Bild verschwinden kann, ist `PIT_REQUESTED` bei einem Kart, das schon am Mund der Gasse steht (gemessen in der Engine: der QA-Stopp ist beim ersten Blick des Tons schon in `PIT_ENTRY`): der Wunsch wird deshalb am **Verlassen von `RACING`** erkannt (§3.1).

### 1.2 Die Uhr des Service

`p.service = 1 − (p.due − Rennzeit) / p.duration` (0..1, `pit/manager.lua`), `p.duration` = 2,0 bis 4,0 s (`pitstop.json service_time_min/max`, gewürfelt je Stopp). Ab `service ≥ 0,74` wechselt das Spiel den Reifen (`p.fitted`, Ereignis `tyres_fitted`). Nach dem Ende wartet der Chef `release_check` = 0,5 s und hält die Freigabe bei belegter Gasse bis zu 3 s (`held`, `p.service` bleibt 1,0).

### 1.3 Was die Bilder bewegt: eine Funktion, ein Bruchteil

Vier Techniker, vier Ersatzräder und der Chef werden in `pit_service.lua` durch **`service_motion.sample(t)`** bewegt, mit `t = p.service` (und `1` ab `PIT_RELEASE`). Die Kanäle: `old_out`, `old_back` (die alten Räder), `new_out`, `new_ahead` (die neuen Räder), `tool` (die Werkzeuge), `working` (die Mannschaft arbeitet), `fitted`. Die Clips der Techniker (`assets/processed/pit/pit-technician.glb`: `pit_service_low`, `pit_service_mid`, `pit_service`, je **4,033 s**, 121 Schlüssel) werden **auf denselben Bruchteil** gestellt (`go.set(model_url(c),"cursor",math.min(.9999,t))`, Abspielgeschwindigkeit 0); der Chef spielt `chief_ready` / `chief_check` / `chief_release` nach `service_motion.chief_clip`. **Alle vier Räder bewegen sich mit einer Kurve:** die Handlungen sind gleichzeitig, ein Ton je Handlung, nicht vier.

**Gemessen im Clip** (Test `TechnicianClip`, aus den Schlüsseln der GLB, für alle drei Clips): das Werkzeug (`tool`, skaliert) ist sichtbar von **0,149 bis 0,289** und von **0,769 bis 0,893** des Clips; die Hände (`handL`, `handR`) sind am schnellsten bei **0,281** und **0,760**. Das sind die Fenster von `service_motion.sample().tool` (0,14 bis 0,28 und 0,76 bis 0,89) und die Augenblicke, in denen die Räder weggehen (0,28) und die Werkzeuge wieder angesetzt werden (0,76), im Abstand eines Schlüssels (0,008).

## 2. Die Marken: die Zeitleiste des sichtbaren Service (VERIFIED)

`pit.lua` liest sie **aus `service_motion.sample` selbst** (`M.scan()`: jede Kante eines Kanals), es gibt **keine Zahl und keinen Zeitgeber im Ton**. Wird das Bild umgetaktet, folgt der Ton; der Test `tests/audio_pit.lua` hält jede Marke an der Kante ihres Kanals fest.

| Marke | Bruchteil | bei 2,0 s | bei 3,4 s | bei 4,0 s | die sichtbare Kante | Ton |
|---|---:|---:|---:|---:|---|---|
| `tool_on_1` | 0,14 | 0,28 | 0,48 | 0,56 | die Werkzeuge erscheinen an den Muttern (Clip: 0,149) | `pit_wrench` |
| `wheels_off` | 0,28 | 0,56 | 0,95 | 1,12 | `old_out` beginnt: die alten Räder verlassen die Naben; die Werkzeuge sind weg (`tool_off_1`) | `pit_wheel_off` |
| `old_back` | 0,44 | 0,88 | 1,50 | 1,76 | die alten Räder werden weggetragen (`old_back` beginnt) | — |
| `old_down` | 0,50 | 1,00 | 1,70 | 2,00 | `old_back` erreicht seinen Endwert (−0,65): die alten Räder sind abgelegt | `pit_wheel_laydown` |
| `new_at_hub` | 0,56 | 1,12 | 1,90 | 2,24 | `new_ahead` erreicht 0: die neuen Räder sind an den Naben | `pit_wheel_fit` |
| `new_seated` | 0,74 | 1,48 | 2,52 | 2,96 | das Flag `fitted`: die Räder sitzen (**im selben Augenblick wechselt das Spiel den Reifen**) | `pit_mount` |
| `tool_on_2` | 0,76 | 1,52 | 2,58 | 3,04 | die Werkzeuge sind wieder an den Muttern (Clip: 0,769) | `pit_wrench` |
| `crew_back` | 0,88 | 1,76 | 2,99 | 3,52 | `working` fällt: die Mannschaft tritt zurück (`tool_off_2` bei 0,89) | — |

Der Abstand zwischen `new_seated` und `tool_on_2` ist **0,02 des Service** (0,04 bis 0,08 s): der Sitz-Klang und das Anziehen überlappen. Das ist die Zeitleiste des Bildes (die Werkzeuge erscheinen zwei Hundertstel nach dem Sitz), kein Fehler des Tons.

## 3. Der Vertrag je Handlung mit Ton

Gemeinsam für alle: Quelle `kart.pit` (read-only), Bank `race`, `audio.play_world` (positional, Besitzer = der Kart), registriert in `sounds.json`; die Prioritäten sind die des Registers (alle `pit_*` 70, 1 bis 2 Stimmen, Abstand 0,05 s). **Nie ein Ton ohne seine Marke**; jede Marke einmal je Service; ein Augenblick, der älter als **0,25 s** ist, wird nicht mehr gespielt (§6).

### 3.1 Der Wunsch des Spielers (GM-PIT-01)

| | |
|---|---|
| Trigger | `kart.pit.state` verlässt `RACING` (der Wunsch, `M.request`), geht von `PIT_REQUESTED` zurück nach `RACING` (Rücknahme vor der Gasse), und `p.pick` ändert sich, solange die Gasse den Spieler hat (`cycle_pick`: der nächste Satz) |
| Position / Pegel | kein Ort (UI): `confirm` 0,6 · `back` 0,6 · `navigate` 0,5 |
| Priorität | UI (Register 90) |
| Asset | vorhandene UI-Klänge `confirm`, `back`, `navigate` |
| Fehlerfall | nur der Mensch (`participants[i].type=="human"`); ein Wunsch der KI ist stumm; wird kein UI-Bank angehängt, verweigert der Dienst (`no_bank`, zählt, keine Meldung) |

### 3.2 Die sechs Handlungen des Service (GM-PIT-04 bis 07)

| Handlung | Marke | Klang | Varianten / Länge | Lautheit (LU) | Tonhöhe |
|---|---|---|---|---:|---|
| Muttern lösen | `tool_on_1` | `pit_wrench` | 1 × 0,45 s | −31,3 | `0,45 / max(0,15; Dauer × 0,13)`: der Klang so lang wie das Fenster des Werkzeugs (1,73 bei 2 s, 1,02 bei 3,4 s, 0,87 bei 4 s) |
| Alte Räder ab | `wheels_off` | `pit_wheel_off` | 3 (0,34 / 0,20 / 0,67 s), reihum | −31,3 (alle drei) | 1 |
| Alte Räder ablegen | `old_down` | `pit_wheel_laydown` | 3 (0,56 / 0,47 / 0,55 s) | −31,3 | 1 |
| Neue Räder an die Naben | `new_at_hub` | `pit_wheel_fit` | 3 (0,21 / 0,15 / 0,10 s) | −31,3 | 1 |
| Räder sitzen | `new_seated` | `pit_mount` | 1 × 0,23 s | −35,0 | 1 |
| Muttern festziehen | `tool_on_2` | `pit_wrench` | wie oben | −31,3 | wie oben |

| | Der Spieler (der eigene Service) | Ein anderer Fahrer |
|---|---|---|
| Pegel | **0,75**, nicht geschwenkt (die Mannschaft steht neben dem eigenen Kart) | **`0,45 × (1 − d/32)`** vom verfolgten Kart, **linear** bis 0 bei 32 m: die Lautheit, die diese Mannschaften immer hatten (0,35 bei 7 m, 0,31 bei 10 m, 0,17 bei 20 m); **unter 0,02 nicht gespielt** (ab 30,6 m: eine Stimme für einen Klang, den niemand hört) |
| Schwenk | 0 | aus dem Hörer (`listener.pan`), −1 links … +1 rechts |
| Zu hören nur, wenn | der Service läuft **und die Mannschaft im Bild steht** (`M.visible`: die nächsten zwei Services innerhalb 90 m des verfolgten Karts und weniger als 36 m vor ihrem Platz, wie `pit_service.lua`): beim ersten Menschen immer, beim **zweiten Menschen im Co-op** (seit S4-E5, 07-pitstop-audio.md §18) überall dort, wo sein Kart ist: die Entfernung zählt vom Kart **jeder** Kamera (`viewers.lua`), nicht nur vom ersten | dieselbe Regel; sonst vortäuschte der Ton eine Mannschaft, die nicht da ist |
| Musik | tritt zurück (`duck`, Grund `pit_service`), unverändert | nie |

**Stimmen (S4-21):** die Radklänge haben **eine** Stimme, `pit_wrench` und `pit_mount` zwei (`sounds.json`). In einem Bild geht zuerst die Mannschaft des Spielers, dann die anderen **nach Entfernung**; ist die Stimme eines Klangs belegt, **nimmt der Spieler sie** einer fremden Mannschaft ab (die fremde wird abgeschnitten, gezählt als `taken`), eine **fremde Mannschaft wartet** auf die belegte Stimme (`masked`: sie wird nicht gefragt, also auch nicht abgelehnt); fremde Mannschaften fragen mit Priorität 50 (die des Klangs ist 70). Die Zähler `cues` (gefragt), `heard` (der Dienst hat eine Stimme gestartet), `refused`, `masked`, `taken` stehen in `AUDIO_PIT_COUNTS`, jeder Klang trägt `granted` in `AUDIO_PIT`.

**Musik (S4-21):** nur der **Service eines Menschen** senkt die Musik (`duck`, Grund `pit_service`) um **−3 dB** (Faktor 0,708, Zeitkonstante 0,12 s): sie wird **nie ausgeblendet**; in der Pause bleibt die Absenkung, beim Abbruch (Neustart, `reset_context` der Musik) und beim Verlassen von `PIT_SERVICING` ist sie **weg** (gemessen: nach dem Abbruch 1,000, `ducks=[]`).

Die vier Räder, die vier Techniker: **ein** Klang je Marke (die Bewegungen sind gleichzeitig, s. §1.3). Die Varianten spielen reihum (der Stimmen-Verteiler); die drei Klänge der Räder liegen seit S4-20 auf **einer Lautheit** mit `pit_wrench` (vorher 4,3 / 6,2 / 6,4 LU Spreizung innerhalb eines Klangs, `level_match.py`).

### 3.3 Die Freigabe (GM-PIT-09)

`pit_release` (Bus, ein Ereignis beim Wechsel `PIT_SERVICING → PIT_RELEASE`) kommt im **selben Zustandswechsel**, in dem der Clip `chief_release` beginnt (das Schild geht hoch). Beim **Spieler** spielt `feedback.lua` `groove_ready` (0,6): ein **Signal**, kein Bewegungsgeräusch (gleiche Aufgabe wie das Schild: „los“); ein Gegner-Service hat keines. Unverändert aus dem Bestand; ob der Belohnungston dort passt, ist eine Hörfrage (offen, §8).

## 4. Sichtbare Vorgänge ohne Ton (und warum: Abnahme „keine fiktiven Crew-Bewegungen“)

| Vorgang | Sichtbar? | Entscheidung |
|---|---|---|
| Einfahrt, Tempolimit (GM-PIT-02) | nur das Abbremsen des Karts; keine Mannschaft | **kein Klang** (die Motorschleifen tragen das Tempo) |
| Halt im Platz (GM-PIT-03) | nichts geschieht außer dem Bremsen; die Mannschaft steht schon | **kein Klang** (das Bremsen tragen die Klänge von S4-17; ein Halt-Ton wäre erfunden) |
| Mannschaft tritt zurück, Chef prüft (`crew_back`, GM-PIT-08) | ja (`working` fällt, `chief_check`) | **kein Klang**: ein Zurücktreten hat kein Geräusch; ein Klang täuschte eine Handlung vor |
| Werkzeuge verschwinden (`tool_off_1`, `tool_off_2`) | ja | kein Klang: das Ende des Schlüssels ist das Ende des Schlag-Klangs |
| Alte Räder werden weggetragen (`old_back`) | ja | kein Klang: das Ablegen (`old_down`) hat seinen |
| Ausfahrt, Einfädeln (GM-PIT-10) | die Mannschaft ist weg; nur das Kart fährt | kein Klang |
| Boxengasse als Klangort (GM-PIT-12) | keine Quelle über das Werkzeug hinaus | kein Klang; Sprecher/Funk sind ausgeschlossen (keine Stimmen) |
| Rücknahme bei abgebrochenem Stopp (die Warteschlange gibt auf) | nein | kein Klang (`aborted`: ein Besuch, kein Stopp) |

## 5. Was der Vertrag verbietet

* Ein Klang für einen Zeitpunkt, der keine Kante des Bildes ist (kein Zeitgeber im Ton, keine Zahl, die nicht aus `service_motion.sample` kommt).
* Vier getrennte Schläge für vier Mechaniker (sie handeln gleichzeitig; das Bild zeigt keine Versetzung).
* Ein Klang für eine Mannschaft, die nicht im Bild steht (§3.2).
* Ein Nachholen: ein Service, der erst bei 0,8 zum ersten Mal gesehen wird (Neustart, Ruckler), spielt die Vergangenheit nicht in einem Bild ab (§6).

## 6. Fehlerfälle (jeder getestet in `tests/audio_pit.lua`)

| Fall | Verhalten |
|---|---|
| Der Service wird erst bei 0,8 gesehen (Neustart, Hot-Reload) | nur Augenblicke, die höchstens 0,25 s zurückliegen, werden gespielt (hier der Sitz und das Anziehen), die vier älteren zählen als `late`; vorher spielte der alte Code alle drei Klänge in einem Bild |
| Ruckler: der Service springt von 0,1 auf 0,6 in einem Bild | nur der Augenblick innerhalb 0,25 s (die Räder an den Naben), drei ältere übersprungen |
| Gehaltene Freigabe (`p.service` bleibt 1,0, `held`) | nichts wiederholt sich (jede Marke einmal je Service) |
| Der Service endet ohne Stopp, ein neuer beginnt | der Zustand wird beim Verlassen von `PIT_SERVICING` gelöscht: ein neuer Service beginnt sauber |
| Zwei Menschen (Co-op) | jeder Mensch zu 0,75, **aber nur wo seine Mannschaft im Bild steht** (`pit_service.lua` legt sie seit S4-E5 nahe dem Kart **jedes** Menschen an; bis S4-20/21 nur nahe dem ersten): in der Engine gemessen, der zweite Mensch 12 m vom ersten: 6 Klänge; **150 m entfernt: ebenfalls 6** (vorher 0, 6 Marken als `unseen`); der Wunsch (`confirm`) und die Musik (`duck`) folgen dem Menschen in beiden Fällen; A-18 ist entschieden (07-pitstop-audio.md §18) |
| Ein Kart ohne `pit` (kein Boxenstopp im Rennen) | still, kein Fehler |
| Pause | der Ton wird in der Pause nicht gerufen (die Sitzung kehrt vorher zurück); die Service-Uhr steht; **gemessen in der Engine:** 2 s Pause bei Service 0,300, danach 0,300, keine Wiederholung, Musik 0,708, eine Boxenstimme im Flug wird mit angehalten und läuft weiter |
| Abbruch mitten im Service (der `retry`), das Menü | die Audio-Sitzung wird abgebaut (`M.stop`: Bank gelöst, keine Boxenstimme übrig), die nächste beginnt mit leerem Zustand; die Musikabsenkung wird vom Neustart des Musikkontexts gelöscht; **gemessen:** nach dem `retry` bei Service 0,550 im nächsten Rennen `services=0`, `ducks=[]`, `duck=1.000`, 0 Boxenstimmen |
| Mehrere Stopps in Folge | je Stopp ein sauberer Zustand (`fired` und der Bruchteil werden beim Verlassen von `PIT_SERVICING` gelöscht); **gemessen:** drei Stopps in einem Platz, 18 von 18 Klängen gehört, nach jedem 0 Stimmen und 0 Reste |
| Eine Bank fehlt | der Dienst verweigert (`no_bank`), gezählt, keine Meldung |

## 7. Marken, die fehlen, und was ich dafür anfordere (keine Blockade)

Alle Marken, die der Ton braucht, **gibt es** (als Kanten von `service_motion.sample`, im Clip bestätigt). Was fehlt und nicht erfunden wird:

| Fehlt | Folge | Anforderung (Besitzer) |
|---|---|---|
| Ein **Bus-Ereignis je Zustandswechsel** (`pit_state{driver_id,from,to,bay,duration}`); bisher nur `print RIFF_PIT` | der Ton liest den Zustand jedes Bild: verlustfrei, aber Wunsch und Rücknahme müssen aus dem Zustand erraten werden | **Pit-Besitzer (Sprint 2 / Rennen):** ein Ereignis in `transit` (rein additiv); **nicht nötig** für S4-20 |
| **Benannte Marken** als Daten in `service_motion.lua` (`M.MARKS`) | der Ton findet sie durch Abtasten der Kanäle (2000 Schritte beim Laden, einmal) | **Sprint 1 / Racers:** optional; die Namen und Werte stehen in §2, der Test hält sie an die Kanten |
| Ein **Auswahl-Hilfsaufruf** der sichtbaren Services (`pit_service.selection(session)`) | der Ton wiederholt die Regel (90 m, 36 m, nächste zwei); zwei Dateien müssen gleich bleiben | **Sprint 1 / Racers:** optional; der Differenztest (`tests/audio_pit.lua` 4b) führt `pit_service.step` aus und hält beide Regeln gleich, `PictureRules` die Zahlen |
| Eine **Zeitversetzung je Techniker** | gibt es nicht (alle vier Räder ein Takt) | nicht angefordert: ein versetzter Ton wäre eine nicht gezeigte Bewegung |
| Die Mannschaft des **zweiten Menschen** im Co-op (nur nahe dem ersten Kart angelegt) | der zweite Mensch sieht und hört seinen Service nur, wenn er nahe dem ersten Kart steht | **Erledigt (S4-E5, A-18):** `pit_service.lua` misst die Nähe vom Kart jeder Kamera (`viewers.lua`, wie Sprint 3 AP-19), das Budget bleibt bei zwei Services; der Ton folgt von selbst (`M.visible` spiegelt die Regel, Differenztest gegen die echte Datei auf 600 Szenen, davon die Hälfte Co-op) |
| **Kontakt-Marken im Clip** (der Frame, in dem ein Werkzeug die Mutter berührt) | der Clip hat dichte Schlüssel, keine benannten Ereignisse; die Fenster des Werkzeugs und die Geschwindigkeitsspitzen der Hände tragen die Marken | nicht angefordert |

## 8. Offene Punkte

* **Nicht gehört.** Ob die sechs Klänge, ihre Lage (der Sitz-Klang und das Anziehen 0,04 bis 0,08 s auseinander) und die Pegel zusammen klingen, entscheidet nur das Ohr; Hörproben `build/audio-evidence-s420/stop-old.wav` / `stop-new.wav` (ein Modell).
* **Co-op und mehrere Services in der Engine (gestellt):** ein echter Co-op-Lauf mit zwei Menschen, der zweite im Platz 10 (Boxenstand wie `pit_queue` ihn stellt): 12 m vom ersten Kart 6 Klänge, 179 m entfernt keiner; vier Gegner gleichzeitig in vier Plätzen, der Spieler 8 m daneben: die zwei nächsten (8 und 12,8 m) mit je 6 Klängen, die zwei anderen (21,5 m, in Hörweite, und 31 m) stumm (12 Marken `unseen`). **Gemessen auch** ein Co-op-Stopp, bei dem der zweite Mensch **selbst fährt** (`07-pitstop-audio.md` §16.1). **Nicht** gemessen: ein natürlicher KI-Stopp: in vier natürlichen Rennen der Engine (Iron Chorus trocken, Razorline Riot trocken, unter Regenfront und mit 12 Runden bis 550 s) hat **kein** KI-Fahrer gestoppt (`07-pitstop-audio.md` §5.6, §16.3).
* **Die Regel des Bildes steht in zwei Dateien** (`pit_service.lua`, `pit.lua`): der Differenztest in `tests/audio_pit.lua` führt **die echte `pit_service.lua`** auf 600 zufälligen Szenen (7200 Karts) neben `pit.visible` aus und verlangt gleiche Entscheidungen; dazu die Zahlen als Prüfung (`PictureRules`). Eine gemeinsame Funktion wäre sauberer (Anforderung §7).
* **`groove_ready` bei der Freigabe** (GM-PIT-09): ein Belohnungston aus dem Groove-System als Signal „los“; **A-17 ist entschieden: er bleibt** (07-pitstop-audio.md §18.2).
* **Rewind-Wiedergabe:** die Mannschaft der Wiedergabe (Sprint 3) hat keinen Ton; außerhalb der Ausnahme S4-E4.

## 9. Nachweise

| Was | Wo |
|---|---|
| Marken = Kanten der sichtbaren Funktion; sechs Klänge in der Reihenfolge des Bildes bei 2 / 2,7 / 3,4 / 4 s; Spätstart, Ruckler, Wiederholung, gehaltene Freigabe, Pause, zweiter Service; AI-Crews nach Sicht und Entfernung; Wunsch, Rücknahme, Satzwahl; Musik | `tests/audio_pit.lua` (4367 Prüfungen, beide Lua-Spuren in `tests/test_audio_pit_events.py`; darin 4b: 600 Szenen gegen die echte `pit_service.lua`), 19 von 19 Gegenproben |
| Der Clip der Techniker: Werkzeug und Hände an den Marken | `tests/test_audio_pit_events.py` `TechnicianClip` (aus der GLB) |
| Regel des Bildes = Regel des Tons (90 m, 36 m, nächste zwei, `devcap_target`), Funktion der Bilder = Funktion der Marken | `PictureRules` |
| Ein vollständiger Spielerstopp in der Engine (Zustände, Rennzeit, sechs Klänge, Wunsch, Reifenwechsel des Spiels zum selben Zeitpunkt wie der Sitz-Klang) | `tests/fixtures/pit_stop_engine_1_14_1.json`, Test `EngineStop` |
| Die Mannschaft eines anderen Fahrers in der Engine (7 m, Pegel `0,45 × (1 − 7/32)` = 0,35, Schwenk) | derselbe Fixture, `ai_crew` |
| Vier gleichzeitige Services, ein Co-op-Stopp des zweiten Menschen nah und fern (gestellt, in der Engine) | derselbe Fixture, `staged` |
