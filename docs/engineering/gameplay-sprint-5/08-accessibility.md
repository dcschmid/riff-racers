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
| Abkürzung B, Einfahrt (`backstage_cut`) | Schild `SHORTCUT`, Portal mit gelb-schwarzem Querbalken (die Zeile `BACKSTAGE` im Bild ist die HUD-Abschnittseinblendung, keine Streckengrafik; im Streckenwerkzeug gibt es keinen Text am Portal), Leitlinie, Gelb-Schwarz an der Planke | ja, das Portal mit Aufschrift ist im ersten Bild (27 m vor dem Mundloch) das größte Ding im Blick; weiter entfernt nicht aufgenommen | Name im Bild und im Hinweis gleich |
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
| Abkürzung A, Deck | orange Gitterdeck mit Fackeln an beiden Seiten, Portalgerüst (die Zeile `CATWALK CUT` im Bild ist die HUD-Einblendung des Routennamens, keine Streckengrafik), Hinweis `CATWALK CUT / HOLD THE LINE` | ja: das Deck ist breit und hell; die Einblendung ist seit O-94 mit Unterlegung und 20 px lesbarer (vorher rund 9 px hoch bei 150 m in 1280 × 720) | Hinweis siehe Befund **O-86** |
| Sprung B (`cut_kicker`) | orange Pfeilrampe mit Chevrons am Deck, Fackeln | ja bei 130 m (Bild t = 3,5 s) | im Bild kein Wort an der Rampe |
| Sprung A (`kicker`), Straße | zwei dunkle Rampen mit orangenen Chevrons (`^`), links breit (normal), rechts schmaler (Risiko) mit blauer Randlinie; blaue Landeflächen dahinter; Entfernungsanzeige `75 M` | ja: schon im Bild 75 m davor sind beide Rampen als dunkle Keile mit orangenen Chevrons und die blauen Landeflächen zu erkennen | der Streifen selbst trägt kein Wort (`PERFECT` erst nach der Landung, Sprint 3) |
| Freie Gasse zwischen den Rampen | breite graue Straße mit Mittelstrich, Bodenmarken in Orange und Blau | ja | die Straßenmitte ist frei (anders als auf Iron Chorus) |

**Befund O-86 (HUD), behoben am 2026-12-03 auf Auftrag des Inhabers:** der Hinweis `CATWALK CUT  /  HOLD THE LINE` (aus der Korrektur O-83, `HOLD_Y = ARROW_Y + 84`) stand bei 1280 × 800 auf dem Helm des Karts (bei 1280 × 720 knapp darüber). Jetzt `HOLD_Y = ARROW_Y + 110` (`game/ui/hud/w_guidance.lua`) und die Box des Bodenclusters `BC` bis 404 (`layout.lua`; 412 schlug die Prüfung „BC und TC sind frei voneinander“ bei 1280 × 720 fehl, 404 besteht). Bilder nach der Änderung bei 1280 × 720 und 1280 × 800 (Catwalk-Deck und beide Korridore auf Iron Chorus): die Zeile steht über dem Helm, rosa mit Schatten und im Korridor lesbar, aber dünn auf unruhigem Grund; eine Unterlegung wäre die nächste Stufe (nicht gebaut, NOT TESTED am Monitor).

Grenzen (NOT TESTED): kein zweiter Fahrer; keine Bilder im Regen oder ohne Assist; kein Bild bei Nacht; Größenbeurteilung aus dem Layout und CPU-Rasterizer-Bildern, nicht am Monitor; die Bilder aus S5-21 (§2) wurden am 2026-12-03 mit einem Bild je Lauf neu aufgenommen (26 Bilder, O-88): alle Wegmarken aus §2 (Schild und Pfeiltafel, Skull-Anzeige, Portal `BACKSTAGE`, orange Rampen mit blauen Landelinien) sind in den neuen Bildern zu sehen; die Aussage zur Flanke der Normal-Rampe stützt sich weiter auf den Referenzlauf, nicht auf ein Bild.

## 4. S5-23: Streckenlesbarkeit auf Cathedral Circuit (1280 × 720 und 1280 × 800)

Geprüft wird wie in §2 und §3, ob ein Mensch am Bildschirm erkennt, wo Abkürzungen und Rampen liegen, wie schmal sie sind und wohin er fahren muss. 28 echte Bilder des Spiels (Defold 1.14.1 Debug, Xvfb mit CPU-Rasterizer, Rennkamera, HUD an), **ein Bild je Lauf** aus `tools/validation/ramp_probe.py`, lokal unter `build/evidence/cathedral_of_ash/s5-21-shots/` (nicht versioniert). Die Strecke ist nachts, das Licht kühl-blau.

| Element | Woran man es sieht (Wort, Form, Farbe) | Lesbar bei 1280 × 720 und 1280 × 800? | Anmerkung |
|---|---|---|---|
| Abkürzung A, Einfahrt (`cloister_cut`) | steinerner Spitzbogen mit goldener Spitze (die Zeile `CLOISTER` darüber ist die HUD-Abschnittseinblendung, kein Text am Bogen), orange Randlinien, blau beleuchtete Pfeiler, kleine Pfeiltafeln (`>>>`) | ja ab rund 120 m (Bild 1,5 s); die Aufschrift am Bogen ist klein (rund 8 px) und kontrastarm | Form (Bogen) und Randlinien tragen, nicht das Wort |
| Abkürzung A, im Korridor | enger Weg zwischen hellen Mauern mit orangenen Randlinien, Hinweis `CLOISTER CUT / HOLD THE LINE` | ja; der Hinweis steht über dem Helm, ist aber rosa auf heller Mauer und dünn | **O-94** |
| Abkürzung B, Einfahrt (`broken_gallery`) | schmale Holzrampe mit weißen Pfeilmarken, große orange-blaue Pfeiltafel (`>>`) links, Bögen im Hintergrund | ja ab rund 200 m, bei 220 m (Bild 1,5 s) als kleine Rampe | die Rampe ist 5,8 m breit und hebt sich bei 200 m wenig vom Boden ab |
| Abkürzung B, Brücke | Gitterdeck mit orangenen Linien, goldene Mittellinie, Hinweis `BROKEN GALLERY / HOLD THE LINE` | ja; Deck und Linien sind deutlich, der Hinweis liegt knapp über dem Helm | Lücke und Hof darunter im Bild bei 200 m nicht erkennbar (NOT TESTED) |
| Sprung A (`gap`), Straße | zwei helle Rampen mit gelb-weißen Chevrons, links breit (normal) und rechts schmal (Risiko), orange Randlinien, Landeflächen mit gelben Markierungen davor | ja: bei 65 m und 40 m beide Rampen klar; bei 85 m erst als helle Fläche | die Rampen sind hell auf heller Straße, Chevrons und Randlinien tragen |
| Sprung B (`bell`), Straße | Rampenpaar wie Gap, Glockenturm mit Fenstern und Fahne als Landmarke, gelbe Landestreifen | ja ab rund 65 m | das Pendel (kugelförmig, oben im Bild) ist nur kurz zu sehen |
| Landestreifen | gelbe Querlinien und Pfeilspitzen auf dem Boden | ja im Anflug | der Streifen trägt kein Wort (`PERFECT` erst nach der Landung, Sprint 3) |

**Befund O-94 (HUD), behoben am 2026-12-03 auf Auftrag des Inhabers:** der Hinweis `<NAME> / HOLD THE LINE` war auf den hellen Decks von Cathedral Circuit rosa auf hellem Grund und dünn. Die Zeile hat jetzt eine weiche marineblaue Unterlegung (dieselbe Form und Farbe wie die Eckenschatten, 85 % Deckkraft, breiter als der Text) und die Farbe ist zu 40 % Richtung Weiß aufgehellt (`w_guidance.lua`: `PLATE_*`, `HOLD_COLOR`); Lage und Größe des Clusters `BC` unverändert (O-86). Bilder 1280 × 720 und 1280 × 800 (Kreuzgang): die Zeile steht über dem Helm, der Grund hinter dem Text ist dunkler, die Farbe heller; ein Messwert des Kontrastverhältnisses liegt nicht vor (NOT MEASURED, nur Vorher-Nachher-Bild). **Korrektur und Behebung der Zeile `CLOISTER` (2026-12-03):** die Zeile über dem Bogen ist keine Aufschrift der Strecke, sondern die ruhige Info-Zeile des HUD (`w_callouts.lua`, `w.info`: Abschnittsnamen und Checkpoints), 18 px in der Akzentfarbe (dunkles Violett) auf dem Nachthimmel; meine erste Angabe (Strecken-Grafik, Freigabe nötig) war falsch. Sie hat jetzt dieselbe weiche Unterlegung wie die Hinweiszeile, eine hellere Farbe (zur Hälfte Richtung Weiß) und 20 px statt 18 px (über der Untergrenze von 18 px); Lage unverändert. Bild 1280 × 720 und Tests `hud_ui` 1579, `hud_detail` 23, `hud_tactics` 162. Kontrastwert nicht gemessen (NOT MEASURED).

Grenzen (NOT TESTED): kein zweiter Fahrer; keine Bilder im Regen oder ohne Assist; Größenbeurteilung aus Xvfb-Bildern, nicht am Monitor; das Pendel und die Gargoyles sind nicht gezielt aufgenommen.


## 5. S5-24: Streckenlesbarkeit auf Thunderforge (1280 × 720 und 1280 × 800)

Geprüft wird wie in §2 bis §4, ob ein Mensch am Bildschirm erkennt, wo Abkürzungen und Rampen liegen, wie schmal sie sind und wohin er fahren muss. 30 echte Bilder des Spiels (Defold 1.14.1 Debug, Xvfb mit CPU-Rasterizer, Rennkamera, HUD an, **ein Bild je Lauf**) aus `tools/validation/ramp_probe.py`: je Abkürzung drei Zeitpunkte (0,6 / 1,6 / 3,0 s nach dem Start 36 m vor dem Mundloch) bei beiden Größen, je Rampe zwei (1,2 / 2,7 s) bei beiden Größen, dazu vier Bilder im Tunnel (2,2 / 2,6 / 3,4 / 4,2 s, 1280 × 720). Lokal unter `build/evidence/machine_reign/s5-21-shots/` (nicht versioniert). Thunderforge zeigt als Standardwetter leichten Regen: **alle Bilder sind Regenbilder** (Streifen im Bild); Starkregen-Bilder wurden nicht aufgenommen.

| Element | Woran man es sieht (Wort, Form, Farbe) | Lesbar bei 1280 × 720 und 1280 × 800? | Anmerkung |
|---|---|---|---|
| Abkürzung A, Einfahrt (`broken_bridge`) | Portalrahmen mit Aufschrift `BROKEN BRIDGE`, gelb leuchtende Rampe, orange Pfeiltafeln (`>>>`), gestrichelte gelbe Leitlinie auf der Straße, Schild `SECTOR 2`, orange Leuchtsäulen | ja, schon im Bild bei 1,6 s (HUD 240 m); bei 0,6 s ist das Portal noch weit (HUD 250 m), die Pfeiltafel und die Leuchtsäulen stehen im Bild | Wort, Form und Farbe tragen die Aussage unabhängig |
| Abkürzung A, Deck | Gitterdeck mit gelben Kanten, Portalgerüst, Hinweis `BROKEN BRIDGE / HOLD THE LINE` mit Unterlegung, orange Pfeiltafel am Rand | ja: die Zeile steht ganz im Bild und über dem Helm, das Deck ist breit sichtbar und hell | die Lücke selbst ist in den Bildern bis 3,0 s noch nicht zu sehen (sie liegt weiter hinten) |
| Abkürzung B, Einfahrt (`furnace_cut`) | Portal mit Schriftzug `THE FORGE` und Leuchtschrift `FURNACE CUT`, gelb-schwarze Pfosten, orange gestrichelte Leitlinie, Pfeiltafel, Zahnräder und orange Glut als Landmarke | ja, schon im Bild bei 1,6 s (HUD 170 m): Portal, Pfeiltafel und Leitlinie | der Korridor ist sehr orange (Glut), Straßenmarkierung und Kart bleiben erkennbar |
| Abkürzung B, im Korridor | enges Deck mit orange-gelben Randstreifen, Hinweis `FURNACE CUT / HOLD THE LINE` | ja: Zeile ganz im Bild, Kart sichtbar | die Dampfdüsen liegen nicht im Bild (32 m neben dem Korridor, 04 §13.6) |
| Zusatz, Einfahrt (`maintenance_cut`) | Portal mit Leuchttafel `MAINTENANCE / AUTHORIZED CREW ONLY`, Schriftzug `MAINTENANCE TUNNEL` am Bogen, gelb-schwarzer Rahmen, gelbe Leitlinie, Schild mit Sektornummer | ja: das Portal ist bei 1,6 s das größte Ding im Bild (HUD 90 m), die Leitlinie führt hinein | **kein Wort `SHORTCUT`** (anders als auf Iron Chorus): der Tunnel liest sich als Werkstatttor; die Leitlinie und die Aufschrift tragen die Aussage, die Zeit im Tunnel ist aber ein Vorteil (04 §13.4) |
| Zusatz, im Tunnel | beleuchtete Röhre mit orangen Leisten und blauen Deckenlampen, gelb-schwarze Randsteine | ja (nach O-101-Korrektur): Mundloch bei 2,6 / 2,8 s offen mit Blick in den Tunnel, Kart bei 3,2 / 3,4 / 4,2 s sichtbar; **vorher war das Bild bei 3,0 bis 3,2 s schwarz** | vor der Änderung stand die Kamera rund 0,3 s in einem geschlossenen Block des Portal-Modells (Befund **O-101**, behoben); der Hinweis `MAINTENANCE TUNNEL / HOLD THE LINE` war abgeschnitten (Befund **O-102**, behoben) |
| Sprung A (`hammer`), Straße | Tafel über der Straße mit `RISK` (rot, Pfeil nach oben), `HAMMER` und `SAFE`; links die Risiko-Rampe mit orangem Leuchtstreifen, rechts die normale Rampe mit blauem; weiße Pfeilspitzen (`^`) auf beiden Rampen, blaue Landeflächen und gelb-schwarze Bodenmarken dahinter; Entfernungsanzeige `90 M` | **teilweise:** die Tafel hängt hoch; bei 35 m vor den Rampen ist ihre obere Hälfte bei **beiden** Größen abgeschnitten (`RISK` mit rotem Pfeil ist erkennbar, `HAMMER` und `SAFE` nur zur Hälfte), und der Titel-Einblendung des Rennstarts (`THUNDERFORGE / STARTING 5TH`, nur die ersten Sekunden des Prüfstands) überdeckt sie zum Teil; die Rampen selbst sind klar zu lesen | Form (schmale und breite Rampe) und Farbe (orange / blau) tragen die Aussage unabhängig, das Wort nur, solange die Tafel im Bild ist; der Streifen selbst trägt kein Wort (`PERFECT` erst nach der Landung, Sprint 3) |
| Hindernisse: Pressen vor der Rampe, Dampfdüsen | – | **NOT TESTED** (nicht im Bild): die Bilder beginnen 70 m vor den Rampen, die Pressen stehen 176 m davor, die Düsen auf der Straße neben dem Korridor | die Bilder dienen den Elementen, nicht den Fallen |

**Befund O-101 (Kamera), behoben am 2026-12-04 auf Auftrag des Inhabers:** beim Einfahren in den Maintenance Tunnel war das Bild für rund 0,3 s schwarz und das Kart nicht zu sehen. Ursache (gemessen): das Portal-Modell `tf-tunnel-portal.glb` war ein geschlossener Block ohne Öffnung (Türplatte statt Tor); die Kollision ließ Kart und Kamera hindurch, die Sicht nicht (Kamera 5,2 m über der Straße, Protokoll `cam=`). Das Modell hat jetzt eine Öffnung 13,4 × 8,4 m (im Spiel 8,84 m) mit Laibung; Schild, Streifenrahmen und Sturz sind unverändert (11 §4w O-101). Bild 1280 × 720 nach der Änderung: bei 2,8 s Kart vor dem offenen Tor mit Blick in den Tunnel, bei 3,2 s Kart im Tunnel sichtbar. **Befund O-102 (HUD), behoben am 2026-12-04 auf Auftrag des Inhabers:** die Zeile `<NAME>  /  HOLD THE LINE` war für `MAINTENANCE TUNNEL` zu lang für ihre Spalte (340) und endete mit `...`; die Spalte ist jetzt 400 Einheiten breit (`w_guidance.lua`, `layout.lua` `BC`), die Zeile steht in der Engine ganz (1280 × 720, Bild bei 3,4 s). 400 ist die Grenze: bei HUD-Maßstab 120 % stieße eine breitere Spalte an das Reifenfeld rechts (`hud_ui`).

Grenzen (NOT TESTED): kein zweiter Fahrer; keine Starkregen-Bilder; keine Bilder ohne Assist; keine Bilder der Pressen und Düsen; Größenbeurteilung aus dem Layout und CPU-Rasterizer-Bildern, nicht am Monitor; die Dauer der dunklen Phase im Tunnel ist nicht gemessen (nur Bilder bei 2,6 / 3,0 / 3,4 s).

## 6. S5-25: Streckenlesbarkeit auf Frostfire Run (1280 × 720 und 1280 × 800)

Wie §2 bis §5: 29 echte Bilder des Spiels (Defold 1.14.1 Debug, Xvfb mit CPU-Rasterizer, Rennkamera, HUD an, ein Bild je Lauf) aus `tools/validation/ramp_probe.py` in `build/evidence/frostfire_run/s5-21-shots/`, Zeiten ab dem Start der Route.

| Element | Woran man es sieht (Wort, Form, Farbe) | Lesbar bei 1280 × 720 und 1280 × 800? | Anmerkung |
|---|---|---|---|
| High Road (Einfahrt, 1,6 s) | Portalbalken `HIGH ROAD` mit Hörnern, gelbe Leitplanken, Pfeil `260 M` | ja, beide Größen | Brücke wirkt als erhöhter, breiter Weg |
| Hellfire Leap (Einfahrt 1,6 s; Absprung 3,0 / 3,4 s) | Portal `HELLFIRE LEAP` mit Flammen, orange Leitkanten, Checker-Kicker am Brückenende, Lava rechts und links | ja, beide Größen; Absprung 230 m / 220 m vor dem Ziel gut zu sehen | kein Hinweis auf das Mindesttempo (kein Schild, nur das Bild); **O-106** |
| Glacier Cut (Einfahrt 1,6 s; Röhre 3,0 s) | Eisportal `GLACIER CUT`, Pfeiltafel `«`, gelb-schwarze Randstreifen, Röhre sichtbar schmal | ja, beide Größen | Portalschrift im Eis kontrastarm, Pfeiltafel und Randstreifen tragen die Lesbarkeit |
| Valhalla-Rampen (1,2 und 2,7 s) | Chevrons auf beiden Rampen (breit links, schmal rechts), orange Leitkanten, Banner `VALHALLA DESCENT`, Landestreifen gelb/schwarz | ja, beide Größen | die schmale Risiko-Rampe ist erkennbar schmaler |
| Fallen (Pressen, Düsen, Lava-Öffnungen) | – | **NOT TESTED** (nicht im Bild): die Bilder gelten den Elementen | die Fallen stehen nicht auf den Elementen |

Beobachtung HUD: bei 1280 × 800 liegt die Beschriftung `KM/H` am unteren Bildrand (alle Strecken gleich, kein Streckenbefund). Grenzen (NOT TESTED): keine Schneebilder, keine Bilder ohne Assist, kein zweiter Fahrer, Größenbeurteilung aus CPU-Rasterizer-Bildern, nicht am Monitor.


## 7. S5-34: Controller und Barrierefreiheit im Rennen (1280 × 720 und 1280 × 800)

Stand: 2026-12-05. Geprüft mit dem **virtuellen** Xbox-Pad (uinput, `tools/validation/virtual_gamepad.py`) im echten Linux-Treiberweg und im echten Rennen (Defold 1.14.1 Debug, Xvfb mit CPU-Rasterizer). **Kein physisches Gamepad, kein Monitor, kein Screenreader** (NOT TESTED); die Farbfehlsichtigkeits-Simulation und das Rennbild mit REDUCED MOTION sind in §7.3 und §7.5 nachgeholt (2026-12-05, auf Wunsch des Inhabers). Das Paket ändert Spielcode **an einer Stelle** (O-139: ein Hinweiswort im HUD und ein nur lesendes Feld im Pit-Readout, §7.2); sonst neu sind eine Prüfschaltung im Test-Fixture (`game/main/pit_probe.lua`, nur mit `racing.pit_probe`), die Fahrer-Probe `tools/validation/pit_pad_stop_probe.py` und das Gate `tests/pit_input.lua` (39 Prüfungen, Modul 156).

### 7.1 Aktionen im Rennen mit dem Controller

Belegung (Standard, `game/core/preferences/bindings.lua` und `game/main/controls.input_binding`): RT Gas, LT Bremse/Rückwärts, linker Stick Lenken, RB oder RIGHT FACE Drift, LB oder BOTTOM FACE Remix (AMPLIFY), TOP FACE Recover, **LEFT FACE Boxenstopp**, Start Pause. Keine Taste ist doppelt belegt (`tests/pit_input.lua` §1).

| Aktion | Wie geprüft | Ergebnis |
|---|---|---|
| Gas, Bremse, Lenken | alle Probe-Läufe fahren nur über das Pad (Stick und Trigger als Achsen), fünf Strecken, Gasse und Straße | PASS (kein Eingriff der Tastatur) |
| Drift (RB) | Szenario `drift`: Drift ab 0,3 s, Stopp-Anforderung **im** Drift (`dr=1` im Protokoll) | PASS auf allen fünf Strecken |
| Remix / AMPLIFY (BOTTOM FACE) | Szenario `actions` (Groove 100): Remix-Zeit über 0, Groove verbraucht | PASS (fünf Strecken) |
| Recover (TOP FACE) | Szenario `actions`: genau ein Respawn | PASS (fünf Strecken) |
| Boxenstopp (LEFT FACE) | Szenarien `stop`, `cancel`, `pick`, `drift`, `double`, `finish`, `actions`, `nobrake` | Tabelle 7.2 |
| Pause im Rennen, Menüs, Ergebnis, Riff Rewind, Settings per Pad | vorhandene Sprint-2-Proben im Lauf dieses Pakets: `menu-gamepad-smoke`, `show-input --device gamepad`, `input-smoke`, `pre-race-view-smoke` (`pad-rain`, `commit-snow`) | PASS |

### 7.2 Eingabe im Boxenstopp: Drift, Anforderung, Gasse, Stopp, Service, Ausfahrt, Rennende

Neu in diesem Paket: **der menschliche Boxenstopp über die echte Eingabe war vorher in keiner Probe gefahren** (`pit-gamepad-probe` fährt nur die Gassengeometrie, S5-26 den Autopiloten). `pit_pad_stop_probe.py` drückt LEFT FACE am virtuellen Pad und folgt dem, was die Maschine vom Menschen verlangt (Gasse, Servicepfad zur gebuchten Box, Halt unter 0,8 m/s innerhalb 1,2 m).

| Szenario | Was gedrückt wird | Erwartung | Ergebnis (5 Strecken) |
|---|---|---|---|
| `stop` | ein Druck vor der Gasse | REQUESTED, ENTRY, SPEED_LIMITED, APPROACH, STOPPED, SERVICING, RELEASE, EXIT, MERGE, RACING je einmal; Satz genau einmal erneuert; Gummi über 0,9 | PASS |
| `cancel` | Druck, zweiter Druck vor der Gasse | REQUESTED, dann RACING; Satz unberührt; Fahrt vorbei an der Einfahrt | PASS |
| `pick` | Druck, Druck in der Gasse, Druck im Service | ein Druck in der Gasse = ein NEXT-SET-Wechsel (keine zweite Anforderung); Druck im Service ändert nichts; aufgezogen wird die letzte Wahl | PASS |
| `drift` | Anforderung während des Drifts | wie `stop` | PASS |
| `double` | zwei schnelle Drücke, später ein dritter | zwei Drücke = Anforderung und Abbruch, dritter fordert erneut, Stopp läuft vollständig | PASS |
| `finish` | ein Stopp in einem Einrunden-Rennen | Stopp vor dem Ziel fertig, Zieleinlauf in RACING, Satz erneuert | PASS |
| `actions` | Remix, Recover, Stopp auf der Straße | siehe 7.1 | PASS |
| `nobrake` | Stopp mit durchgehendem Gas (Charakterisierung, **keine** Fehlerprüfung) | kein Halt, kein Service: die Probe belegt das dokumentierte Verhalten | PASS (siehe Befund unten) |

Ergebnis je Strecke: siehe `packages/S5-34.md`. Zählung: Iron Chorus 8/8, Razorline Riot 8/8, Cathedral Circuit 8/8, Thunderforge 8/8 (nach Probe-Korrektur, siehe Paketdatei), Frostfire Run 8/8.

**Befund 1 (O-139, behoben am Hinweis, Regel unverändert):** wer in der Zufahrt zur Box durchgehend Gas hält, fährt mit 1,7 bis 2,4 m/s in 0,9 bis 1,2 m an der Box vorbei und bekommt **keinen Service**: der Halt verlangt unter 0,8 m/s innerhalb 1,2 m (`pitstop.json` `stop_speed`, `stop_radius`), der Zustand geht nach `PIT_RELEASE` (kein Satz, keine Meldung). Die Gasse deckelt das Tempo auf `min(Grenze, 2 × Abstand)`, bremst aber nicht auf null. Das HUD sagte in der Zufahrt nichts darüber. **Entscheidung 2026-12-05 (Inhaber: „entscheide, was das Beste für das Spiel ist“):** die Regel bleibt (sie gilt auch für die KI, geschützt), der Hinweis kommt: in den letzten 45 m zur gebuchten Box steht in der Namenszeile `BOX 01 / BRAKE TO STOP` statt des Fahrernamens (`game/ui/hud/present.lua`, `BRAKE_ZONE`; die Entfernung liefert das nur lesende Feld `bay_distance` in `manager.readout`); die Zeilen `NEXT SET …` und `<TASTE>: CHANGE SET` bleiben. Belege: `tests/hud_tactics.lua` (5 neue Prüfungen, Mutation geprüft: Zone 0 lässt sie fallen), `tests/pitstop.lua` (2 neue), Bilder `build/evidence/s5-34/pit-pad-shots-gp/brake-1280x720.png` und `brake-1280x800.png` (Engine, Pad-Fahrt). `approach_timeout` 25 s bleibt: mit 13 m/s erreichen alle fünf Strecken die Box (6 bis 17 s), nur ein Fahrer mit 6 m/s auf der langen Razorline-Gasse verliert den Service, und das Wort `BRAKE TO STOP` steht erst im letzten Abschnitt, nicht im Tempo davor.

**Kein Zustands- oder Fokusfehler gefunden:** in allen 40 Läufen kein zweiter Stopp durch spätere Drücke, kein Druck in `PIT_STOPPED` bis `PIT_MERGE` mit Wirkung (`tests/pit_input.lua` §7 und `pick`/`double`), Halten des Knopfs wiederholt nicht (§2), Pause löscht den Eingang, ein beim Fortsetzen noch gehaltener Knopf löst nichts aus (§5), ein getrenntes und wieder verbundenes Pad startet neutral (§6).

### 7.3 Reifen-, Wetter- und Dringlichkeitshinweise ohne Ton und ohne Farbe

Bilder der Engine (Pad-Fahrt, `racing.hud_input=gamepad`, damit das HUD das Wort des Controllers zeigt, siehe Hinweis unten): `build/evidence/s5-34/pit-pad-shots-gp/` (16 Bilder, je acht bei 1280 × 720 und 1280 × 800).

| Hinweis | Worte im Bild | Zusätzliches Signal ohne Farbe | Ton nötig? |
|---|---|---|---|
| Gummi bei 25 % auf trockener Straße | Zeile `OPTIONAL`, Meldung `PIT RECOMMENDED`, `EST. REJOIN P5`, Taste `LEFT FACE: PIT` | Anzeige `25%` und ein Balken mit 1 von 6 gefüllten Segmenten | nein |
| Trockene Reifen im Starkregen | `OPTIONAL`, `RAIN TYRES RECOMMENDED`, Taste; Wetterzeile `HEAVY RAIN` und `WET ROAD`; Tachoetikett `RAIN 100%` | Segmente 6 von 6, Wort statt Farbe, Regen im Bild | nein |
| Anforderung quittiert | `PIT ENTRY APPROACHING`, `50 M - EST. REJOIN P5`, Kopfzeile `LEFT FACE: CANCEL` | Entfernungszahl, Wortwechsel PIT zu CANCEL | nein (Ton gehört Sprint 4) |
| Gasse | `BOX 01 / <FAHRER>`, `NEXT SET SPEED`, `LEFT FACE: CHANGE SET`; in den letzten 45 m zur Box `BOX 01 / BRAKE TO STOP` | Boxnummer, Pfeil und Entfernung `100 M` | nein |
| Service | `BOX 01 / SERVICE 35%`, `FITTING SPEED` | Prozentzahl, sichtbare Crew und Reifenwechsel | nein |
| Ausfahrt | `SERVICE COMPLETE` | Wort | nein |

Dringlichkeit steht in den Worten (`PIT RECOMMENDED` gegen `TYRES WORN`, Gate `tests/pit_advice.lua`, S5-17), der Zusatz `OPTIONAL` sagt, dass der Stopp freiwillig ist. Farbe (Gelb, Orange, Blau) kommt dazu, trägt aber keine Information allein.

**Farbsimulation (2026-12-05, `tools/validation/colour_sim.py`):** Machado/Oliveira/Fernandes 2009, Schweregrad 1,0 (vollständiger Ausfall) in linearem RGB für Deuteranopie, Protanopie, Tritanopie und eine Leuchtdichte-Fassung (Graustufen); 42 Blätter in `build/evidence/s5-34/colour-sim/` (alle 18 HUD-Bilder und alle 24 Rampenbilder, je vier Fassungen). Ergebnis, vom Auge am Blatt geprüft:
* **HUD-Meldungen** (`OPTIONAL`, `PIT RECOMMENDED`, `RAIN TYRES RECOMMENDED`, `LEFT FACE: PIT`, `BOX 01 / BRAKE TO STOP`, `SERVICE 35%`, Prozentzahl und Segmente des Gummis): in allen vier Fassungen lesbar; nur die Textfarbe (Orange gegen Weiß bei `RAIN TYRES RECOMMENDED`) geht in Graustufen verloren, das Wort und die Zahl tragen die Aussage. Die Anzahl gefüllter Segmente (1 von 6 gegen 6 von 6) bleibt in Graustufen erkennbar.
* **Rampen:** die zwei Leitfarben (Orange für den Risikoweg, Blau für den sicheren Weg) bleiben bei Deuteranopie und Protanopie als Gelb gegen Blau, bei Tritanopie als Rot gegen Cyan getrennt; in Graustufen haben sie dieselbe Helligkeit, die Rampen unterscheiden sich dann durch Breite und Lage, die Chevrons und Landestreifen bleiben sichtbar.
* **Schwächster Fall:** Iron Chorus im dichten Nebel in Graustufen: die Rampenflächen (rot und blau) liegen in der Helligkeit nahe am nebligen Hintergrund; Leitlinien, Chevrons und Landestreifen tragen (siehe O-142). Thunderforge im Nebel und Frostfire im Schnee sind in allen Fassungen eindeutig.
Das ist eine Berechnung am Bild, keine Prüfung mit Betroffenen und kein Monitor; sie schließt O-70 (Bild der Meldung in der Engine und Prüfung ohne Farbe) im Rahmen dieser Grenze.

**Hinweis zur Taste im Bild:** die Fixture `pit_probe` fügt dem Rennen kein Pad hinzu; ohne den Schalter `racing.hud_input=gamepad` zeigt das HUD das Tastaturwort (`T`). In einem Rennen mit beigetretenem Pad liest das HUD das Gerät des ersten Fahrers (`game/ui/hud/keys.lua` `device_kind`), das Wort stammt aus den Einstellungen; `tests/hud_tactics.lua` prüft jedes Wort. Der Pfad mit einem **echt beigetretenen** Pad ist über den Schalter, nicht über einen Beitritt, abgedeckt.

### 7.4 Sprungrampen in Partikeln und Dunkelheit (Starkregen, Schnee, dichter Nebel)

Bilder: `build/evidence/s5-34/jump-shots/` (24 Bilder, je eines pro Lauf, Rennkamera, HUD an, mit `RIFF_EXTRA_CONFIG` `racing.weather=on`, `heavy_rain` beziehungsweise `heavy_snow`, `racing.atmosphere=dense_fog` mit `racing.atmosphere_force=1`; Cathedral Circuit erlaubt höchstens `rain`).

| Rampe | Strecke und Wetter | Lesbar bei 1280 × 720 und 1280 × 800? | Anmerkung |
|---|---|---|---|
| Speaker Risk | Iron Chorus, Starkregen und Regen + Nebel | ja, beide Größen | breite Rampe mit Pfeilen, zwei Leitlinien in Orange und Blau, Landestreifen gelb/schwarz; im Nebel bleibt die rote Rampenfläche aus 60 m erkennbar |
| Kicker Risk | Razorline Riot, Starkregen | ja, beide Größen | zwei Rampen (Orange, Blau), Pfeile auf der Fläche, Wort `CHECKPOINT` als Orientierung |
| Gap Risk | Cathedral Circuit, Regen | ja, beide Größen | Pfeile und gelbe Leitlinien; die Zone liegt in der Dunkelheit, die gelben Linien tragen |
| Hammer Risk | Thunderforge, Starkregen und Regen + Nebel | ja, beide Größen | die Rampenkante ist im Nebel dunkel, die orangen und blauen Leitlinien und die gelben Landestreifen tragen die Lesbarkeit |
| Valhalla Risk | Frostfire Run, Starkschnee | ja, beide Größen | Pfeilzeichen auf der Rampe, orange Leitkanten, Banner `VALHALLA DESCENT`; Schneeflocken verdecken die Kartmitte nicht |

Ohne Farbe (Simulation siehe §7.3): jede Rampe trägt Pfeil-/Chevron-Zeichen auf der Fläche, eine **breite und eine schmale** Variante (Form), die Zeile `RAIN + FOG / WET ROAD` und das Etikett am Tacho. Was nicht erkennbar ist: das **Mindesttempo** der Sprünge steht nirgends im Bild (O-106). Die Partikelmenge (Gischt hinter dem Kart) verdeckt die Rampe in keinem der Bilder; Bilder des Sprungs selbst (Luftphase) wurden nicht aufgenommen (NOT TESTED).

### 7.5 Kamera mit reduzierten Effekten

Der Kamerapfad ist derselbe Lua-Code in Engine und Probe. `tools/validation/feedback_probe.lua` (S5-10) in diesem Paket neu gelaufen: **unverändert** (nur die CPU-Zeiten weichen ab): Kamera ohne Schütteln und ohne Zufall (FB-03), Sichtfeld über einen Boost mit REDUCED MOTION **2,76°** statt 5,52°, Landefederung mit REDUCED MOTION 0,000 m, `tests/vfx_comfort.lua` 210 Prüfungen PASS, `tests/ui_calm.lua` 544 Prüfungen PASS. **Rennbild in der Engine mit eingeschaltetem REDUCED MOTION (2026-12-05):** es gibt doch einen Entwickler-Schalter, `racing.menu_reduced=1` (Bewegung), `2` (Blitze), `3` (beides; `game/app/controller.script`, AP-20). Belege: (1) `CAPCOMFORT` der Engine im selben Rennen mit und ohne den Schalter (Iron Chorus, Pad-Fahrt, `racing.cap_comfort=1`): Anteil der Partikel **1,0 gegen 0,5**, spielende Quellen **18 bis 20 gegen 8 bis 9**; (2) Rennbilder der Rampe Speaker Risk mit `racing.menu_reduced=3` bei Starkregen, 1280 × 720 und 1280 × 800 (`build/evidence/s5-34/reduced/`): Rampen, Chevrons, Leitlinien, Wetterzeile und Tacho sind wie im Standardbild lesbar, die Kamera folgt ohne Besonderheit. Das Sichtfeld über einen Boost bleibt eine Messung aus dem Lua-Pfad (2,76° gegen 5,52°); ein Bild des Boosts mit der Einstellung liegt nicht vor (NOT MEASURED).

### 7.6 Verdeckung aus der Fahrerperspektive und Zuständigkeit

| Beobachtung (aus den Bildern) | Größe | Zuständig |
|---|---|---|
| Boxenmeldung rechts unten: die Geschwindigkeitszahl steht in beiden Größen unmittelbar unter der letzten Zeile (`EST. REJOIN P5`), bei 1280 × 800 mit dem geringsten Abstand; nichts ist verdeckt | Layout | Sprint 2 (O-139b) |
| `KM/H` am unteren Rand bei 1280 × 800 abgeschnitten (alle Strecken gleich) | Layout, bereits bekannt (§6) | Sprint 2 |
| Boxengassen-Meldung in der Service-Ansicht liegt über einem Crew-Mitglied; die Zahl `0` und der Fortschritt bleiben lesbar | Layout | Sprint 2 |
| Der Hinweis `CHECKPOINT x / y` liegt in der Bildmitte hinter dem Kart und wird in hellen Szenen blass | Layout | Sprint 2 |
| Keine Anweisung zum Bremsen in der Boxenzufahrt (Befund 1) | Spielinformation | hier behoben (O-139: `BRAKE TO STOP`); Regelentscheidung zum Halt Sprint 8 |
| Streckenführung, Rampenlesbarkeit | – | Sprint 6 (nur Beobachtung: kein Befund) |
| Partikelgischt hinter dem Kart | – | Sprint 3 (nur Beobachtung: verdeckt nichts Wesentliches) |
