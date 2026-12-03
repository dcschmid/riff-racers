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

**Befund O-83 (HUD, nicht Spiel), behoben am 2026-12-03 auf Auftrag des Inhabers:** Solange eine Abkürzung aktiv war (Assist Streckenführung an), zeigte das HUD zwei Zeilen übereinander mit demselben Routennamen (`BACKSTAGE CUT / HOLD THE LINE`, `BACKSTAGE CUT / FOLLOW THE ROUTE`), rund 11 Pixel hoch bei 1280 × 800, über dem Kart. Jetzt steht **eine** Zeile `<NAME>  /  HOLD THE LINE` (22 statt 18 Einheiten, Magenta mit Schatten), eine Zeile über dem Pfeil und damit über dem Kopf des Karts (`game/ui/hud/w_guidance.lua`, `present.lua`, `layout.lua`). Die Zeile erscheint auch ohne den Assist Streckenführung (der Hinweis `HOLD THE LINE` war nie an ihn gebunden). Lage seit S5-22 (O-86): die Zeile steht 110 statt 84 Einheiten über dem Fußpunkt der Gruppe, damit sie bei 1280 × 800 nicht auf dem Helm liegt (Bilder in §3). Bilder nach der Änderung bei 1280 × 720 und 1280 × 800 angesehen: eine Zeile, über dem Kart, die Schrift rund 13 Pixel hoch bei 1280 × 800. Nicht geprüft: sehr kleine Fenster, HUD-Skalierung 50 % und 200 %, andere Routennamen als `AMP CUT` und `BACKSTAGE CUT` im Bild (die Breite wird bei 340 Einheiten in jedem Fall eingepasst, `tests/ui_text_fit.lua` prüft nur feste Zeilen).

Grenzen (NOT TESTED): kein zweiter Fahrer, keine Regen-Bilder und keine Bilder mit abgeschaltetem Assist (die Zeilen entfallen dann, die Information bleibt in Schild und Portal); kein Bild für Sprung A bei Nacht oder in Wolken (Iron Chorus hat keine solche Strecke); die Beurteilung der Größe beruht auf dem Layout des HUD, nicht auf einer Messung am Monitor.

## 3. S5-22: Streckenlesbarkeit auf Razorline Riot (1280 × 720 und 1280 × 800)

Geprüft wird wie in §2, ob ein Mensch am Bildschirm erkennt, wo die Abkürzung und die Rampen liegen und wohin er fahren muss, ohne dass ein Ton oder eine Farbe allein trägt. Die Bilder sind echte Bilder des Spiels (Defold 1.14.1 Debug, Xvfb mit CPU-Rasterizer, Rennkamera, HUD an), 22 Aufnahmen aus `tools/validation/ramp_probe.py` (**ein Bild je Lauf**, sonst stört der Screenshot den Piloten, siehe `04-shortcuts-and-jumps.md` S22-7), lokal unter `build/evidence/razorline_riot/s5-21-shots/` (nicht versioniert).

| Element | Woran man es sieht (Wort, Form, Farbe) | Lesbar bei 1280 × 720 und 1280 × 800? | Anmerkung |
|---|---|---|---|
| Abkürzung A, Einfahrt (`catwalk_cut`) | Schild `SHORTCUT` mit großem Pfeil nach oben direkt am Start, Portal-Tafel `SHORTCUT / RISK JUMP` über der Straße, gelb-orangene Leitlinie, gelb-schwarze Streifen am Pfeiler, Pfeiltafeln `<<` in der Kurve | ja, schon im ersten Bild (HUD-Entfernung 190 m und 170 m) | Wort, Form und Farbe tragen die Aussage unabhängig |
| Abkürzung A, Deck | orange Gitterdeck mit Fackeln an beiden Seiten, Portalgerüst mit Aufschrift `CATWALK CUT`, Hinweis `CATWALK CUT / HOLD THE LINE` | ja: das Deck ist breit und hell; die Aufschrift am Portal ist klein (bei 150 m rund 9 px hoch in 1280 × 720) | Hinweis siehe Befund **O-86** |
| Sprung B (`cut_kicker`) | orange Pfeilrampe mit Chevrons am Deck, Fackeln | ja bei 130 m (Bild t = 3,5 s) | im Bild kein Wort an der Rampe |
| Sprung A (`kicker`), Straße | zwei dunkle Rampen mit orangenen Chevrons (`^`), links breit (normal), rechts schmaler (Risiko) mit blauer Randlinie; blaue Landeflächen dahinter; Entfernungsanzeige `75 M` | ja: schon im Bild 75 m davor sind beide Rampen als dunkle Keile mit orangenen Chevrons und die blauen Landeflächen zu erkennen | der Streifen selbst trägt kein Wort (`PERFECT` erst nach der Landung, Sprint 3) |
| Freie Gasse zwischen den Rampen | breite graue Straße mit Mittelstrich, Bodenmarken in Orange und Blau | ja | die Straßenmitte ist frei (anders als auf Iron Chorus) |

**Befund O-86 (HUD), behoben am 2026-12-03 auf Auftrag des Inhabers:** der Hinweis `CATWALK CUT  /  HOLD THE LINE` (aus der Korrektur O-83, `HOLD_Y = ARROW_Y + 84`) stand bei 1280 × 800 auf dem Helm des Karts (bei 1280 × 720 knapp darüber). Jetzt `HOLD_Y = ARROW_Y + 110` (`game/ui/hud/w_guidance.lua`) und die Box des Bodenclusters `BC` bis 404 (`layout.lua`; 412 schlug die Prüfung „BC und TC sind frei voneinander“ bei 1280 × 720 fehl, 404 besteht). Bilder nach der Änderung bei 1280 × 720 und 1280 × 800 (Catwalk-Deck und beide Korridore auf Iron Chorus): die Zeile steht über dem Helm, rosa mit Schatten und im Korridor lesbar, aber dünn auf unruhigem Grund; eine Unterlegung wäre die nächste Stufe (nicht gebaut, NOT TESTED am Monitor).

Grenzen (NOT TESTED): kein zweiter Fahrer; keine Bilder im Regen oder ohne Assist; kein Bild bei Nacht; Größenbeurteilung aus dem Layout und CPU-Rasterizer-Bildern, nicht am Monitor; die Bilder aus S5-21 (§2) wurden am 2026-12-03 mit einem Bild je Lauf neu aufgenommen (26 Bilder, O-88): alle Wegmarken aus §2 (Schild und Pfeiltafel, Skull-Anzeige, Portal `BACKSTAGE`, orange Rampen mit blauen Landelinien) sind in den neuen Bildern zu sehen; die Aussage zur Flanke der Normal-Rampe stützt sich weiter auf den Referenzlauf, nicht auf ein Bild.

## 4. S5-23: Streckenlesbarkeit auf Cathedral Circuit (1280 × 720 und 1280 × 800)

Geprüft wird wie in §2 und §3, ob ein Mensch am Bildschirm erkennt, wo Abkürzungen und Rampen liegen, wie schmal sie sind und wohin er fahren muss. 28 echte Bilder des Spiels (Defold 1.14.1 Debug, Xvfb mit CPU-Rasterizer, Rennkamera, HUD an), **ein Bild je Lauf** aus `tools/validation/ramp_probe.py`, lokal unter `build/evidence/cathedral_of_ash/s5-21-shots/` (nicht versioniert). Die Strecke ist nachts, das Licht kühl-blau.

| Element | Woran man es sieht (Wort, Form, Farbe) | Lesbar bei 1280 × 720 und 1280 × 800? | Anmerkung |
|---|---|---|---|
| Abkürzung A, Einfahrt (`cloister_cut`) | steinerner Spitzbogen mit goldener Spitze und Aufschrift `CLOISTER`, orange Randlinien, blau beleuchtete Pfeiler, kleine Pfeiltafeln (`>>>`) | ja ab rund 120 m (Bild 1,5 s); die Aufschrift am Bogen ist klein (rund 8 px) und kontrastarm | Form (Bogen) und Randlinien tragen, nicht das Wort |
| Abkürzung A, im Korridor | enger Weg zwischen hellen Mauern mit orangenen Randlinien, Hinweis `CLOISTER CUT / HOLD THE LINE` | ja; der Hinweis steht über dem Helm, ist aber rosa auf heller Mauer und dünn | **O-94** |
| Abkürzung B, Einfahrt (`broken_gallery`) | schmale Holzrampe mit weißen Pfeilmarken, große orange-blaue Pfeiltafel (`>>`) links, Bögen im Hintergrund | ja ab rund 200 m, bei 220 m (Bild 1,5 s) als kleine Rampe | die Rampe ist 5,8 m breit und hebt sich bei 200 m wenig vom Boden ab |
| Abkürzung B, Brücke | Gitterdeck mit orangenen Linien, goldene Mittellinie, Hinweis `BROKEN GALLERY / HOLD THE LINE` | ja; Deck und Linien sind deutlich, der Hinweis liegt knapp über dem Helm | Lücke und Hof darunter im Bild bei 200 m nicht erkennbar (NOT TESTED) |
| Sprung A (`gap`), Straße | zwei helle Rampen mit gelb-weißen Chevrons, links breit (normal) und rechts schmal (Risiko), orange Randlinien, Landeflächen mit gelben Markierungen davor | ja: bei 65 m und 40 m beide Rampen klar; bei 85 m erst als helle Fläche | die Rampen sind hell auf heller Straße, Chevrons und Randlinien tragen |
| Sprung B (`bell`), Straße | Rampenpaar wie Gap, Glockenturm mit Fenstern und Fahne als Landmarke, gelbe Landestreifen | ja ab rund 65 m | das Pendel (kugelförmig, oben im Bild) ist nur kurz zu sehen |
| Landestreifen | gelbe Querlinien und Pfeilspitzen auf dem Boden | ja im Anflug | der Streifen trägt kein Wort (`PERFECT` erst nach der Landung, Sprint 3) |

**Befund O-94 (UI-Sprint):** der Hinweis `<NAME> / HOLD THE LINE` ist auf den hellen Decks von Cathedral Circuit (Mauern, Brücke) rosa auf hellem Grund und dünn: lesbar, aber der kontrastärmste Fall der vier Strecken. Die Aufschrift `CLOISTER` am Bogen ist klein. Empfehlung: Unterlegung für die Hinweiszeile; keine Änderung im Paket. Die Lage der Zeile über dem Helm (O-86) ist bei beiden Größen in Ordnung.

Grenzen (NOT TESTED): kein zweiter Fahrer; keine Bilder im Regen oder ohne Assist; Größenbeurteilung aus Xvfb-Bildern, nicht am Monitor; das Pendel und die Gargoyles sind nicht gezielt aufgenommen.

