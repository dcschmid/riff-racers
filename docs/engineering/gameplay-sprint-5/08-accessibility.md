# Sprint 5 — Information ohne Ton und Farbe (`08-accessibility.md`)

Stand: 2026-12-03, angelegt mit S5-17 (die Datei steht im Auftrag und existierte nicht). Dieses Dokument hält nur fest, **wie die Reifen- und Boxenhinweise ohne Ton und ohne Farbe verständlich sind**. Die Gestaltung (Größe, Farbe, Kontrast, Platz) gehört der UI-Arbeit (`docs/engineering/ui-ux-sprint-2/`); Sprint 5 ändert daran nichts. Weitere Pakete tragen ihre Abschnitte hier ein.

## 1. S5-17: Reifenwahl vor dem Rennen und Pit-Empfehlungen

| Information | Wo sie steht (Worte) | Zusätzlich (nicht allein tragend) | Ton? |
|---|---|---|---|
| Welche Sorte empfohlen ist | Panel am Gitter: Karte mit `RECOMMENDED`, die gewählte mit `SELECTED`, Zeile mit dem Grund (`reason`, z. B. `RAIN LIKELY early`) und `~ ESTIMATE` oder `~ UNSURE` | Hervorhebung der Karte | keiner |
| Wie viel Grip jede Sorte erwartet | Zahl in Punkten unter der besten Sorte (`BEST GRIP` bei 0) | – | keiner |
| Dass die Wahl bei GO gesperrt ist | Wort `LOCKS AT GO`, Wort `START RACE` | – | keiner |
| Pit-Empfehlung im Rennen | Text der Meldung: `TYRE DAMAGE - PIT ADVISED`, `RAIN TYRES RECOMMENDED`, `PIT RECOMMENDED`, `TYRES WORN`, `TYRE DAMAGE`, `STAY OUT - FINAL LAP` | Gelb (`PLAN`) oder eindringlich (`NOW`) | **keiner**: der Berater sendet kein Ereignis (Gate `tests/pit_advice.lua`, Abschnitt 6) |
| Dringlichkeit | in den Worten: `PIT RECOMMENDED` und `TYRE DAMAGE - PIT ADVISED` (`NOW`) gegen `TYRES WORN` und `TYRE DAMAGE` (`PLAN`); jede Meldung hat einen eigenen Text | Farbe (`warn` und `hot` im HUD-Modell) | keiner |
| Dass ein Stopp freiwillig ist | Kicker `OPTIONAL` über der Meldung, Kicker `ADVICE` bei `STAY OUT - FINAL LAP`; kein Befehlswort (`MUST`, `REQUIRED`, `MANDATORY`, `HAVE TO`: Gate `tests/hud_tactics.lua`) | – | keiner |
| Welche Taste | Zeile `<TASTE>: PIT` mit dem Wort der gebundenen Taste (auch am Gamepad) | – | keiner |
| Was aufgelegt wird | in der Gasse `NEXT SET <SORTE>` und `<TASTE>: CHANGE SET`; im Service `FITTING <SORTE>` | – | Service-Ton gehört `docs/engineering/gameplay-sprint-4/` |
| Warum | Datenfeld `reason` (`road`, `wear`, `damage`) und `compound` an der Meldung, **noch nicht** vom HUD gezeichnet (frei für Sprint 2) | – | – |

Belege: `tests/hud_tactics.lua` (162 Prüfungen: Kicker, Hinweis, Wortlaut, keine Befehle, Flackern), `tests/ui_text_fit.lua` (jede feste Zeile passt in ihre Spalte bei 18 Einheiten), `tests/pit_advice.lua` Abschnitt 2 (jede Meldung ist ein Text in Großbuchstaben von mindestens 8 Zeichen, jede ist eine eigene) und Abschnitt 6 (kein Ereignis).

**Grenzen (NOT TESTED):** kein Screenreader, keine Prüfung mit simulierter Farbfehlsichtigkeit und kein Blick auf das Bild der Meldung in der Engine in diesem Paket; die Aussage „ohne Ton und Farbe verständlich“ gilt für den Text, den das HUD-Modell liefert (O-70).

## 2. S5-21: Streckenlesbarkeit auf Iron Chorus (1280 × 720 und 1280 × 800)

Geprüft wird, **ob ein Mensch am Bildschirm erkennt, wo eine Abkürzung oder Rampe liegt, wie schmal sie ist und wohin er fahren muss**, ohne dass ein Ton oder eine bestimmte Farbe allein trägt. Die Bilder sind echte Bilder des Spiels (Defold 1.14.1 Debug, Xvfb mit CPU-Rasterizer, Rennkamera, HUD an), aufgenommen aus der Engine-Probe `tools/validation/ramp_probe.py` (Fahrer am virtuellen Gamepad, 22 m/s) bei 1280 × 720 und 1280 × 800: 28 Bilder in `build/evidence/s5-21-shots/` (lokal, nicht im Repository), Namensschema `<ramp|route>-<Element>-<Fall>-<Größe>-t<Sekunde>.png`. Die Beurteilung ist **meine, nach Ansicht der Bilder, keine Messung** (kein Kontrastmesser, kein Farbfehlsichtigkeits-Filter, kein Mensch am Bildschirm: NOT TESTED).

| Element | Woran man es sieht (Wort, Form, Farbe) | Lesbar bei 1280 × 720 und 1280 × 800? | Anmerkung |
|---|---|---|---|
| Abkürzung A, Einfahrt (`amp_cut`) | Schild `SHORTCUT` mit Doppelpfeil, gelbe Pfeiltafel (`>>>>`) vor dem Mundloch, gelb-schwarze Streifen an der Leitplanke, gestrichelte gelbe Leitlinie auf der Straße zum Mundloch, Totenkopf-Anzeige über dem Eingang | ja, schon im ersten Bild (27 m vor dem Mundloch, t = 0,4 s nach dem Start 36 m davor); weiter entfernt nicht aufgenommen | Form und Wort tragen die Information, die Farbe (Gelb/Orange) unterstützt nur |
| Abkürzung A, im Korridor | enger Gang zwischen Lautsprecherwänden, gelb-schwarze Randsteine an beiden Seiten, Hinweis `AMP CUT / HOLD THE LINE` | ja: die Wände begrenzen den Weg, der Pilot hält die Mitte; keine Prüfung, wie ein Mensch bei Tempo 90 km/h die Breite 6,4 m einschätzt (NOT TESTED) | Hinweis siehe Befund **O-83** |
| Abkürzung B, Einfahrt (`backstage_cut`) | Schild `SHORTCUT`, Portal mit Aufschrift `BACKSTAGE` und gelb-schwarzem Querbalken, Leitlinie, Gelb-Schwarz an der Planke | ja, das Portal mit Aufschrift ist im ersten Bild (27 m vor dem Mundloch) das größte Ding im Blick; weiter entfernt nicht aufgenommen | Name im Bild und im Hinweis gleich |
| Abkürzung B, im Korridor | Bühnenkisten und Rechner als **feste Hindernisse** (braune Kisten mittig, graue Racks am Rand), rote Rahmen und Lampen; gelb-schwarze Randsteine | ja: die Kisten sind vom Boden klar abgesetzt, die Fahrgasse links und rechts ist erkennbar | das Reaktionsfenster eines Menschen vor der ersten Kiste ist nicht gemessen (NOT TESTED) |
| Sprung A (`speaker`), Straße | zwei Rampen in kräftigem Orange mit weißen Pfeilspitzen (`^`), links groß (normal), rechts schmaler und höher (Risiko); Lautsprechertürme mit Feuerstrahlen als Landmarke; Entfernungsanzeige `55 M` und Pfeil | ja: schon im frühesten Bild (37 m vor dem Knoten) sind beide Rampen als orange Keile mit Pfeilspitzen und die Landefläche mit blauen Randlinien dahinter zu erkennen; bei 17 m füllt die Rampe das Bild | Form (Keil mit Pfeilspitzen) trägt, nicht nur die Farbe; die Zahl neben dem Pfeil im Bild (`55 M`, `80 M`) ist der Abstand zum nächsten Checkpoint, nicht zur Rampe |
| Sprung A, Landestreifen | blaue Linien am Rand, gelb-schwarze Marken auf dem Boden, graue Landefläche | ja im Anflug; während des Flugs sieht man die Fläche weiter vorn | der Streifen selbst trägt kein Wort (`PERFECT` erscheint erst nach der Landung, Sprint 3) |
| Hindernis neben der Rampe | Kante der Normal-Rampe bis 0,25 m an die Straßenmitte; die Mitte (Spur 0) streift die Flanke (ein Wandkontakt im Referenzlauf), Spur 2 ist frei | ja: die Flanke ist orange, wie die Rampe | Spur 2 ist die freie Gasse zwischen den Rampen |

**Befund O-83 (HUD, nicht Spiel):** Solange eine Abkürzung aktiv ist (Assist Streckenführung an), zeigt das HUD **zwei Zeilen übereinander mit demselben Routennamen**: `BACKSTAGE CUT / HOLD THE LINE` und `BACKSTAGE CUT / FOLLOW THE ROUTE` (`game/ui/hud/present.lua:125` für `hold`, `:131` für `route`; Widget `game/ui/hud/w_guidance.lua`). Beide stehen in Magenta, rund 11 Pixel hoch bei 1280 × 800 (18 Einheiten im Layout, Skalierung etwa 0,6) und liegen genau über dem Kart des Spielers auf Bildmitte. Sie sind lesbar, aber klein und doppelt. Keine Änderung hier (HUD ist Arbeit des UI-Sprints, kein Gameplay-Trigger). Vorschlag für den UI-Sprint: eine Zeile (`AMP CUT - HOLD THE LINE`), größer und nicht über dem Kart.

Grenzen (NOT TESTED): kein zweiter Fahrer, keine Regen-Bilder und keine Bilder mit abgeschaltetem Assist (die Zeilen entfallen dann, die Information bleibt in Schild und Portal); kein Bild für Sprung A bei Nacht oder in Wolken (Iron Chorus hat keine solche Strecke); die Beurteilung der Größe beruht auf dem Layout des HUD, nicht auf einer Messung am Monitor.
