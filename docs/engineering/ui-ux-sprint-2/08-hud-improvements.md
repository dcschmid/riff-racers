# 08 — Renn-HUD (Phase D)

> **Teil A** (unten, Stand 2026-11-12) ist die Prüfung des Sprints 2 und beschreibt das HUD vor Paket 09; **Teil B** (ab „Umsetzungspaket 09“) misst das Core-HUD neu und ändert drei Dinge (Zeitzeile ab 10:00, OFF-TRACK-Hinweis, Minimap rechts und kleiner). Wo Teil A und Teil B sich widersprechen, gilt Teil B. **Teil C** (ab „Umsetzungspaket 10“) ist das taktische HUD (Reifen, Wetter, Boxenstopp, Warnungen); für die Boxenecke unten rechts, den Reifenschaden und die Taste des Boxenstopps gilt Teil C.

Stand: 2026-11-12. Ergebnis der Prüfung: Das HUD erfüllt die geforderte Informationshierarchie bereits; in diesem Sprint wurde **nichts am sichtbaren HUD geändert**, außer der ausgeschalteten
Vector-Font-Pilotierung (siehe [06-vector-fonts.md](06-vector-fonts.md)). Ich habe bewusst nichts „aufpoliert", was ohne Befund funktioniert. Grundlage: Code-Lesung der 27 HUD-Module, die
Vorher-Aufnahmen bei 1280×800 (`build/evidence/ui-sprint-2-ab/hud-sdf/`, 41 Bilder) und die vorhandenen Tests.

## 1. Informationshierarchie (D1)

| Primärinformation | Ort (Gruppe) | Modul | Beleg |
|---|---|---|---|
| Rennposition (große Ziffer + Ordinal + „/ 12") | oben links (`TL`) | `w_position.lua` | Aufnahme `live-racing-a.png`: „12TH / 12" |
| Runde / Rundenzahl, letzte Runde als „FINAL" in Warnfarbe | oben links | `w_position.lua` | `preview-callout-final-lap.png` |
| Rennzeit, Rundenzeit, Bestzeit | oben rechts (`TR`) | `w_times.lua` | `live-racing-a.png` |
| Geschwindigkeit | unten rechts (`BR`) | `w_speed.lua` | „90 KM/H" |
| Streckenübersicht / Orientierung | links mittig (`MM`; **seit Paket 09 rechts mittig und 25 % kleiner**, Teil B) | `w_map.lua` (nordgerichtet, feststehend, Gegner als Punkte) | `live-racing-a.png` |
| Sekundär: Gegner vorn/hinten mit Abstand | oben links unter der Runde | `w_rivals.lua` | „KIRA PULSE ~8,0 s" |
| Sekundär: Wetter und Straßenzustand | oben rechts | `w_weather.lua` | „PARTLY CLOUDY" |
| Sekundär: Reifenzustand und Boxenassistent | unten rechts | `w_pit.lua`, `w_tyres.lua` | siehe Abschnitt 2 |
| Sekundär: Groove, Drift, Riff | unten links (`BL`) | `w_groove.lua` | `live-racing-a.png` |
| Ereignisse und Warnungen | oben Mitte (`TC`) | `w_callouts.lua`, `callouts.lua` | Abschnitt 3 |

Kontextabhängiges verdeckt die Strecke nicht: Die Callout-Zone (`TC`), der Routenpfeil (`BC`) und die Reifenwahl (`GL`/`GR`, seit Paket 07 die beiden unteren Ecken statt des alten Bandes `GP`) sind **exklusiv** zu Gruppen, mit denen sie sich überlappen würden
(`hud/layout.lua` `exclusive`; die Reifenwahl blendet Groove und Geschwindigkeit bis zum Start aus). Alle Gruppen haben feste Ausdehnungen, die `tests/hud_ui.lua` auf Überlappung und Bildschirmgrenzen prüft
(1304 Prüfungen, sieben Fenstergrößen).

## 2. Boxenstrategie (D2)

Die Anforderung „Empfehlung eindeutig von einer Pflicht unterscheiden" ist im Code umgesetzt, nicht nur im Text: Der Assistent (`core/pit/advisor.lua`) liefert **einen Vorschlag aus dem echten Rennzustand, nie eine
Entscheidung**; das HUD zeigt ihn in zwei Stimmen: **PLAN** warnt (Bernstein), **NOW** fragt (Cyan). Reifenzustand erscheint als Buchstabencode mit Zustand („DRY 84 %"), dünnes Gummi in Cyan. Auf der Boxengasse zeigt
das HUD die Maschine in einfachen Worten (PIT IN / SLOW DOWN / TO THE BAY / IN QUEUE / SERVICE 45 % / MERGE). Auf Strecken ohne Gasse bleibt das Feld verborgen.
Bei **Warm-Up (3 Runden)** entsteht kein künstlicher Pflichtstopp: die Boxenlogik ist Gameplay und wurde nicht angefasst; das HUD präsentiert nur, was sie liefert (`tests/strategy.lua`,
`tests/pitstop.lua` sind Teil der Validierung).

## 3. Warnungen (D3)

Callouts kombinieren Text, Symbol und Position (`LOST`, `GAINED`, `FINAL LAP`, `CHECKPOINT`, `WRONG WAY`, `OFF TRACK`, `RIVALRY …`); Farbe ist nie das einzige Merkmal. Die Warteschlange hat zwei Lanes (Haupt- und Infoleiste) mit
Entprellung (`callouts.lua`, `triggers.lua`), damit keine Warnungsflut entsteht (`tests/hud_model.lua`: 180 Prüfungen, Entprellung, Neustart-Sicherheit, echte Rennen).

## 4. HUD-Anpassung (D4)

| Anforderung | Stand |
|---|---|
| HUD-Skalierung | **vorhanden**: 90 / 100 / 110 / 120 %, an den Bildschirmrändern verankert, gilt auch für das Co-op-HUD (`accessibility.hud_scale`) |
| Reduzierte HUD-Animationen | **vorhanden**: `REDUCED MOTION` (Callouts, Positionspuls, Finish, Countdown) und `REDUCED STAGE FLASHES` |
| Sichere Platzierung | **vorhanden**: Sicherheitsrand 52 × 38 Einheiten (`SAFE_X`, `SAFE_Y`), an `common/frame.lua` gebunden |
| Gut erkennbare Warnungen | **vorhanden** (Abschnitt 3) |
| Anpassung der Informationsdichte | **vorhanden seit Sprint 2b**: `HUD DETAIL` = `FULL` (Standard, bildidentisch zu vorher) oder `COMPACT` (Abschnitt 4a) |

### 4a. HUD DETAIL (Sprint 2b, O-07)

Die frühere Ablehnung („ein Dichteschalter nähme Orientierung weg") bleibt richtig für Minimap und Gegnerabstände; sie waren deshalb nie ein Kandidat. Entschieden wurde, was *sekundär und dauerhaft gleich* ist:

| Element | `FULL` | `COMPACT` |
|---|---|---|
| Position, Runde, Rennzeit, Rundenzeit, Geschwindigkeit, Minimap, Gegnerabstände, Groove, Callouts, Routenpfeil | immer | immer (unverändert) |
| Wetterzeile | immer | nur während eines Wetterwechsels (3,2 s Puls) oder mit Straßenhinweis (WET ROAD, SLUSH, SNOW ON ROAD, PACKED SNOW) |
| Reifenzeile unten rechts | immer | nur bei Assistenten-Meldung (PLAN/NOW), dünnem oder beschädigtem Gummi und während des Boxenablaufs |
| BEST-Zeile der Zeiten | immer | nur wenn dieses Rennen eine neue Bestrunde setzt |

Umsetzung: reine Präsentation. `game/ui/hud/detail.lua` blendet Felder der bereits berechneten View-Tabelle aus (`weather.show`, `pit.show`, `times.best_hidden`); Session, Rennen, Boxenassistent, Speicherstände und KI werden nicht gelesen oder geschrieben,
und im Modell ändert sich nur ein neues Feld `pit.machine`. Einstellung `accessibility.hud_detail` (Settings → Accessibility, letzte Zeile, Standard `FULL`; unbekannte Werte fallen auf `FULL` zurück; keine Änderung an `VERSION`,
keine bestehende Zeile verschiebt sich). Gilt für das Solo-HUD; das lokale Co-op-HUD behält sein Layout. Entwicklerschalter: `racing.hud_detail=FULL|COMPACT`.

Belege: `tests/hud_detail.lua` (23 Prüfungen: Schema, Fallback, Wetterpuls, Straßenhinweis, BEST, Boxenmeldung bleibt, gesunder Satz verschwindet, Boxenablauf bleibt),
`settings-smoke` (Zeile erreichbar, `FULL → COMPACT`, nach echtem Neustart erhalten, Reset stellt `FULL` wieder her: **PASS**), echte Engine-Aufnahmen bei 1280×800
(`screenshots/hud-2b__1280x800__*`): FULL zeigt PARTLY CLOUDY, BEST und „SPEED 99%", COMPACT zeigt nichts davon, **„PIT RECOMMENDED / EST. REJOIN P6-12" bleibt in beiden Modi sichtbar**.
Grenzen: kein Test mit echtem Boxenablauf in COMPACT (`pit-shots` nicht gelaufen, dessen Rennen dauert Minuten), nicht für Co-op, nur 1280×800 bebildert.

## 5. Lesbarkeit im HUD bei 1280×800

* Kleinster HUD-Text 18 Einheiten (Skala 1,0): 13,0 px Versalien. Bei HUD-Größe 90 %: 11,7 px (≥ 9 px Valve-Minimum). Zahlen und Titel sind deutlich größer (Platzziffer ≈ 81 px Versalhöhe bei Skala 2,0).
* Hinter den vier Eckclustern liegt ein weicher Schattenpool (`pool_alpha` 0,34, ohne Kante). **Befund:** über sehr hellem Hintergrund (Himmel, weiße Banden) bleibt der Text durch Schatten und
  Outline lesbar, ein harter Kontrastnachweis über einem beliebigen 3D-Bild ist nicht möglich; `tests/ui_contrast.lua` prüft die Zustandsfarben gegen die Scrim-Farbe als **bestmöglichen Fall** (alle ≥ 4,5:1).
* Dieser Sprint hat die Pilotierung der Ziffer ausgeschaltet gelassen; deshalb ist das gelieferte HUD bildidentisch zum Vorher-Stand.

## 6. Offene Punkte HUD

* Pixelgleiche Fixture für HUD-Vergleiche fehlt (Rennposition und Hintergrund variieren zwischen Läufen). Für künftige A/B-Vergleiche sollte `racing.hud_preview` die Kamera und die Fahrerreihenfolge einfrieren.
* Kein Test auf echter Steam-Deck-Hardware und keine Messung der HUD-Lesbarkeit bei Tageslicht/Handheld-Helligkeit.

---

# Teil B — Umsetzungspaket 09: Core-HUD (Position, Runde, Zeit, Orientierung)

Stand: 2026-11-15. Branch `ui-ux-sprint-2-package-09-race-hud` (Ausgangspunkt `main @ a6167e8`; in `main` gemergt und gepusht, Branch gelöscht). Auftrag: das Kern-HUD im Rennen „in einer Blickbewegung“ verständlich machen, nur Präsentation. Vorgehen wie in den Paketen 03–08:
**erst messen, dann nur ändern, was eine Messung als Defekt belegt.** Nichts an Fahrphysik, KI, Scoring, Boxen-/Wetterlogik, Replay, Speicherformat oder Musik, `game.project` unverändert (SHA-256 `ce8129984f02d4da…`, kein Diff).

## B1. Ergebnis in Kürze

Stand nach den fünf Nachbesserungen (B12, Commit `a2b7e22`). Die erste Fassung (`6de4e66`) verkleinerte die Zeit ab 10:00 und blendete die Karte auf der Startaufstellung ganz aus; beides ist ersetzt.

| Befund | Messung | Entscheidung | Status |
|---|---|---|---|
| **H-01** Ab einer Rennzeit von 10:00 überdeckt die Zeit ihr Label („TIM“) | Engine, drei Größen: Überlappung 245 / 206 px² (1280×800 und 1280×720, Zeit 10:56 / 12:01), 551 / 463 px² (1920×1080); mit HUD SCALE 120 %: 352 / 793 px² | die Ziffern behalten ihre Größe, die **Label-Spalte** (TIME / LAP / BEST) rückt bei Bedarf nach links, höchstens bis zum Rand des Rahmens | **behoben**, Engine: 0 Überlappungen in allen Fällen, Zeit weiter 40,0 px hoch, Label 10,3 Einheiten vor den Ziffern |
| **H-02** Der Hinweis OFF TRACK steht bei dreistelliger Geschwindigkeit 5,5 Einheiten außerhalb seines Clusters | Engine: linke Kante 285,5 Einheiten vom Eckanker, Rahmen 280 (Rechnung mit der Zeilenbox: 288,4) | Abstand zu den Ziffern 18 → 8 Einheiten | **behoben**, Engine: 275,5 (Rahmen 280), bei allen drei Größen |
| **H-03** Die Minimap liegt häufig auf der Fahrlinie | Fahrlinienmessung (neu): Mittellinie der nächsten 70 m unter der Karte in 8–10 % der Bilder (Kurven 14–17 %); Position, Runde, Zeit, Geschwindigkeit 0,0–0,3 % | Karte an den rechten Rand und auf 75 % (140 → 105 Einheiten); auf der Startaufstellung steht sie über dem Reifenpanel, wo dafür kein Platz ist (HUD SCALE 110 % und 120 % in 16:9-Fenstern, 120 % bei 1280×800) ist sie bis GO verborgen | **behoben**: 2,0 % (Kurven 3,6 %) bei 1280×800, 1,4 % (2,4 %) bei 1280×720; mit zwei weiteren Fahrstilen 0,7–2,4 % |
| H-04 Position, Runde und Rennstand bei 12 Fahrern / 11 Runden | Engine, 3 Größen: 0 abgeschnitten, 0 am Rand, 0 Überlappungen, kleinste Versalhöhe 13,0 px | unverändert | geprüft |
| H-05 Groove-/Riff-Block unten links „auf der Linie“ | mit der tatsächlichen Inhaltsbox statt der festen Maximalbox: 2,6 % (800p) / 0,9 % (720p), mit Novice-/Expert-Fahrstil 0,3 / 0,4 % | keine Änderung (Kriterium ≤ 3 % insgesamt erfüllt) | **geprüft**; der frühere Wert 1,9–3,9 % war eine Obergrenze durch die Boxgröße |

Nicht geändert: Positionsziffer, Rundenzeile, Rivalenzeilen, Geschwindigkeitsziffer und -balken, alle Texttiers und Farben, Callouts, Boxenassistent, Wetter, Groove, Co-op-HUD.

## B2. Messmittel (neu in diesem Paket, alle nur für Entwicklung)

| Mittel | Wofür | Aufruf |
|---|---|---|
| Vorschau-Szenarien `core_long`, `core_final`, `core_first` (`hud/preview.lua` `CORE`) | die breitesten Werte aus dem **echten** Modell und den echten Widgets: 12 Fahrer, 11 Runden, Rennzeit über 10 Minuten, dreistellige Geschwindigkeit, OFF TRACK, zweistelliger Platz | `racing.hud_preview=core_long\|core_final\|core_first` |
| Layout-Fälle `hud_core_long`, `hud_core_final`, `hud_core_first`, `hud_core_long_s120` | Textrechtecke, Überlappungen, Glyphhöhen in der Engine (Paket-03-Werkzeug) | `./tools/defold layout-shots --cases hud_core_long,…` |
| `./tools/defold hud-line-audit` (`hud/line_audit.lua`, `tools/validation/hud_line_probe.py`) | liegt das HUD auf der Fahrlinie? Autoplay-Läufe; die Strecke vor dem Spieler wird durch die **echte Rennkamera** (`camera.get_view/get_projection`) in die HUD-Leinwand projiziert und gegen die Inhaltsboxen der Cluster gezählt | `--sizes`, `--tracks`, `--seconds` |
| `racing.hud_off=1` | HUD wird gebaut, aber nie aktualisiert oder gezeichnet: Frametime-Vergleich HUD an/aus | `artifacts/hud-core/hud_ab.py` |
| `racing.hud_cost=1` | druckt alle 5 s die Lua-Zeit des HUD pro Bild (`HUD_COST frames=… mean_us=… max_us=…`, Modell und Widgets, nicht das GUI-Zeichnen) | `hud_ab.py` (Varianten `c_*`) |
| `RIFF_LINE_DRIVER=lap:novice\|normal\|main_fast\|expert` | die Fahrlinienmessung fährt den Spieler mit den KI-Profilen des Rundenzeit-Fixtures (das Feld steht) statt mit Autoplay: andere Linien | `./tools/defold hud-line-audit` |

**Gültigkeit der Fahrlinienmessung.** Die Projektion wurde gegen ein Bild geprüft: der eigene Kart projiziert auf (648, 248) HUD-Einheiten, im Bildschirmfoto (1280×800) steht er bei ≈ (655, 515 px von oben), also im Rahmen von ±20 px (Karthöhe +0,5 m).
Gezählt wird pro Bild (jedes 6.), ob mindestens ein Punkt der Strecke der nächsten **70 m** (alle 2,5 m interpoliert) in der Box liegt: Mittellinie bzw. eine der beiden Fahrbahnkanten. „Kurve“ heißt: die Strecke dreht innerhalb von 45 m um mehr als 20°.
Die Messung ist **geometrisch** (Kamera + Streckendaten), kein Pixelvergleich: sie sieht, was *unter* einer HUD-Box liegt, nicht ob die Karte an der Stelle etwas Wichtiges verdeckt. Autoplay fährt die KI-Linie, nicht die Linie eines Menschen. Boxen sind Inhaltsboxen
(`layout.scrim_box` für die vier Ecken, die gezeichnete Karte samt Punktrand für die Karte), nicht die reservierten Extents. Drei unabhängige Messungen der alten Karte (zwei Läufe am Vorher-Stand, dazu `MM_OLD` im Nachher-Lauf, alle 1280×800) ergaben 8,2 % / 9,1 % / 8,7 % der Bilder (Mittellinie), die Streuung je Strecke beträgt bis zu 3 Prozentpunkte;
der Groove-Block streut stärker (0,2–12 % je Strecke und Lauf), deshalb ist er nur als Größenordnung genannt.

## B3. Bestand: was das HUD zeigt und wie groß (Engine, 1280×720 und 1280×800, Maßstab 1:1, Versalhöhe in px)

| Information | Ort | Quelle (bestehender Rennzustand) | Größe |
|---|---|---|---|
| Platz | oben links (`TL`) | `race.drivers[i].position` (0,12 s entprellt), Feldgröße `#race.drivers` | Ziffer **81,6 px**, Ordinal 25,3 px, „/ 12“ 15,9 px |
| Runde / Rundenzahl, FINAL | oben links | `d.laps`, `track.laps` | Rundenzahl **32,6 px**, „/ 11“ 15,9 px, `LAP`-Marke 13,0 px; FINAL 32,6 px in Warnfarbe |
| Gegner vor / hinter, Abstand | oben links darunter | Tore-Entfernung ÷ Tempo des Verfolgers | 15,9 px (Wert-Tier), Name 13,0 px |
| Rennzeit | oben rechts (`TR`) | `race.elapsed`, bei Zielankunft eingefroren | **40,0 px** (34,0 px ab 10:00), Rundenzeit / Bestzeit 24,5 px |
| Geschwindigkeit | unten rechts (`BR`) | `kart.speed × 3,6` | Ziffer **61,2 px**, KM/H 15,9 px, OFF TRACK 15,9 px |
| Streckenübersicht | Mitte rechts (`MM`, vorher links) | `track.points`, `karts[i].x/z` | Umriss 105 Einheiten (vorher 140), Punkte 9–14 px |
| Reifen, Boxenassistent, Wetter, Groove, Riff, Callouts, Routenpfeil | übrige Gruppen | unverändert | siehe Abschnitt 1 |

Rangfolge dessen, was das Auge beim Fahren braucht: Platz (größter Text) → Geschwindigkeit → Rennzeit → Rundenzahl → Abstände; Beschriftungen stehen alle auf dem Minimum von 13 px. Das ist die vorhandene Hierarchie und wurde nicht verändert: eine Neuordnung ohne Befund wäre Risiko ohne Gewinn.
Kein neues Datum wurde erfunden: es gibt weiterhin keine Sektor-/Split-Zeiten und keinen exakten Abstand ([docs/hud.md](../../hud.md) „Limitations“).

## B4. Befunde im Einzelnen

### H-01 — Zeit überdeckt ihr Label ab 10:00

Die Zeitzeile ist rechtsbündig (`.cc` am Rand festgesetzt, das Label links bei x = −228). Die Ziffern des Anzeigefonts sind 32,5 Einheiten breit (die 6 ist 8 % schmaler): sobald die Minuten eine zweite Stelle bekommen, wächst die Zeile
um 32 Einheiten nach links und läuft über das Label. Rechnung aus den Lato-Metriken: linke Kante der Ziffern bei −207,0, rechte Kante des Labels bei −184,5, also **22,5 Einheiten Überlappung**. Die Engine bestätigt es bei allen drei Größen (`artifacts/hud-core/layout-before.txt`):

| Fall | 1280×800 | 1280×720 | 1920×1080 |
|---|---|---|---|
| `hud_core_long` (10:56) | `OVERLAP` 245 px² | 245 px² | 551 px² |
| `hud_core_final` (12:01) | 206 px² | 206 px² | 463 px² |
| `hud_core_long_s120` (HUD SCALE 120 %) | 352 px² | 352 px² | 793 px² |

Im Bild ist von „TIME“ nur „TIM“ zu lesen (`screenshots/package-09/time-row-10-56-before-after-1280x800.jpg`). **Wie oft das vorkommt** (gerechnet, nicht im HUD gezählt, aus den dokumentierten Rundenzeiten der Bot-Läufe in [competitive-calibration.md](../../competitive-calibration.md):
Iron Chorus 66–67 s, Cathedral 85,8 s, Machine Reign 85,9 s, Frostfire 90,8 s): `Headliner` (empfohlen, 7 Runden) dauert dort 7:43, 10:01, 10:01 und 10:36; `Encore` (9) und `Legendary Set` (11) liegen auf allen vier Strecken über 10 Minuten. Der Fall ist also auf den längeren Stufen die Regel, kein Randfall.

### H-02 — OFF TRACK bei dreistelliger Geschwindigkeit

Der Hinweis steht links der Geschwindigkeitsziffern (18 Einheiten Abstand). Bei 100 km/h und mehr sind die Ziffern 146 Einheiten breit (maximal 38 m/s = 137 km/h im Boost, `tuning.maximum_boost_speed`), der Hinweis 120: seine linke Kante liegt 288,4 Einheiten vom Eckanker, der Cluster
endet bei 280. Engine (`hud_core_final`, 118 km/h): linke Kante bei x = 942 px von 1280, also 285,5 Einheiten links des Ankers (nachher 275,5; Zeit nachher: Ziffern von „10:56“ beginnen bei x = 1053 statt 1024, das Label endet bei 1043, Versalhöhe 34,2 px). Es gab keinen sichtbaren Fehler (kein Abschneiden), aber der Hinweis stand außerhalb jedes deklarierten Rahmens und damit auch außerhalb des Schattenpools
(das Kontrastverfahren schätzte ihn dort bei 3,5–3,9:1; diese Schätzung ist über dem 3D-Bild unzuverlässig, siehe B6, und wird **nicht** als Beleg gewertet).

### H-03 — Minimap auf der Fahrlinie

Ergebnis der Fahrlinienmessung am **unveränderten** HUD (Stand vor der Änderung; Mittellinie der nächsten 70 m, Anteil der Bilder; zwei Läufe, 1280×800, je fünf Strecken, ≈ 9 400–10 000 Bilder, davon 56 % in Kurven):

| Box | Mittellinie darunter | davon in Kurven | eine Fahrbahnkante darunter |
|---|---:|---:|---:|
| Position/Runde/Rivalen (`TL`) | 0,0 % | 0,0 % | 0,0–0,1 % |
| Zeit/Wetter (`TR`) | 0,0 % | 0,0 % | 0,0 % |
| Geschwindigkeit/Boxenassistent (`BR`) | 0,3–0,9 % | 0,2–0,4 % | 1,5–3,0 % |
| Groove/Riff (`BL`) | 3,4–3,7 % | 2,6–3,4 % | 11–14 % |
| **Minimap (`MM`, links, 140)** | **9,1 %** (8,2 % im ersten Lauf) | **16,1 %** (14,6 %) | **45,7 %** |

Die vier Kern-Cluster liegen praktisch nie auf der Linie; die Karte als einziges Element dauerhaft. Gemessene Alternativen (dieselben Bilder, 1280×800, Mittellinie / davon Kurven): 50 Einheiten höher 12,1 % / 21,4 % (**schlechter**: näher am Horizont, wo die Strecke endet),
75 % Größe links 4,9 % / 8,7 %, rechts in Originalgröße 5,5 % / 9,7 % (uneinheitlich: Machine Reign 10,0 % gegen 9,3 % links), **rechts auf 75 %: 1,8 % / 3,2 %** und je Strecke 1,1–3,0 %. Die Strecken sind Rundkurse, die überwiegend nach links drehen, deshalb liegt die Linie links öfter
unter dem Rand; nach oben ist kein Platz (der Positionsblock endet 60 Einheiten darüber, bei HUD SCALE 120 % bleibt kein Streifen zwischen Positions- und Callout-Bereich frei).

## B5. Änderungen

| Datei | Änderung |
|---|---|
| `game/ui/hud/layout.lua` | `TIMES` + `times_label_x()` (Spalte der Zeilenbeschriftungen weicht den Ziffern aus, höchstens bis `TIMES.reach` = −262 = linker Rand des Extents `TR`), Extent `TR` und Hinterlegung `scrim("TR")` wachsen mit; `OFF_GAP` = 8; Anker `MM` an den rechten Rand, Extent `MM` `{-146,-62,0,62}`; `map_grid_dy()` (Karte über dem Reifenpanel oder `nil` = kein Platz); Paar `{"MM","GR"}` |
| `game/ui/hud/w_times.lua` | beim Wechsel der Stellenzahl (nicht pro Bild) wird die Label-Spalte aus der gemessenen Breite der Zeile gesetzt; Ziffern, `.cc` und Maßstab bleiben unverändert |
| `game/ui/hud/w_speed.lua` | OFF-TRACK-Abstand aus `layout.OFF_GAP` |
| `game/ui/hud/w_map.lua`, `present.lua` | Karte rechts (`CX` = −86), Umriss 105 statt 140 Einheiten, kleinerer Schattenpool |
| `game/ui/hud/hud.lua` | Einblenden der Karte von rechts; auf der Startaufstellung steht die Karte um `map_grid_dy` höher (weich nachgeführt, bei REDUCED MOTION sofort) oder ist bis GO verborgen |
| Messmittel: `preview.lua`, `hud.gui_script` (`racing.hud_off`, `racing.hud_cost`), `line_audit.lua`, `tools/validation/hud_line_probe.py`, `tools/defold`, `layout_probe.py` | keine Wirkung ohne die Entwicklerschalter (B2) |
| `tests/ui_text_fit.lua`, `tests/hud_ui.lua`, `tests/hud_model.lua` | Prüfungen zu H-01…H-03 (B8) |
| `docs/hud.md` | Layout-Tabelle, veraltete Aussage „es gibt keine Minimap“ berichtigt (sie stand schon vor diesem Paket im Code), Messmittel |

**Verhalten im Detail.** Ab 10:00 schiebt sich die Label-Spalte um 29 Einheiten nach links (von x = −228 auf −257 bei „10:xx“, die breiteste Zeit); TIME, LAP und BEST bleiben dabei untereinander ausgerichtet, die Ziffern bleiben unverändert groß. Die Breite wird nur bei einem Wechsel der Stellenzahl gemessen, beim Rennstart („0:00“) kehrt die Spalte zurück; es entstehen keine neuen Knoten.
Die Karte ist 105 statt 140 Einheiten groß (13,6 → 10,2 % der 1280er Leinwandbreite); Linienstärke und Punktgrößen blieben, die Karte wirkt dadurch etwas kräftiger gezeichnet. Auf der Startaufstellung (Reifenwahl) steht sie über dem Reifenpanel und unter dem Zeitblock oder, wo dafür kein Platz ist, bis GO verborgen; ab GO gleitet sie an ihren Platz. Versatz in Einheiten (`layout.map_grid_dy`):

| Fenster | HUD SCALE 90 % | 100 % | 110 % | 120 % |
|---|---:|---:|---:|---:|
| 1280×720, 1920×1080 | 11 | 46 | verborgen | verborgen |
| 1280×800 | 0 | 6 | 41 | verborgen |
| 1024×768 | 0 | 0 | 0 | 0 |

 Die Hinterlegung der Zeit wird mit der Label-Spalte breiter.

## B6. Messung nach der Änderung (Endstand `a2b7e22`)

### B6.1 Layout in der Engine (`layout-shots`, Zusammenfassungen in `artifacts/hud-core/layout-before.txt` und `layout-after2.txt`)

Zahl der Überlappungen (`OVERLAP`) je Fall, 1280×800 / 1280×720 / 1920×1080; abgeschnittene, randnahe und zu kleine Texte waren in **allen** Fällen vorher und nachher 0 (kleinste Versalhöhe 13,0 / 13,0 / 19,5 px):

| Fall | vorher | nachher |
|---|---|---|
| `hud_core_long` (12. von 12, Runde 10/11, 10:56, 137 km/h Boost) | 1 / 1 / 1 (245 / 245 / 551 px²) | **0 / 0 / 0** |
| `hud_core_final` (10., FINAL von 11, 12:01, 118 km/h, OFF TRACK) | 1 / 1 / 1 | **0 / 0 / 0** |
| `hud_core_first` (1. von 12, Runde 1/3, 1:06) | 0 / 0 / 0 | 0 / 0 / 0 |
| `hud_core_long_s120` (wie `long`, HUD SCALE 120 %) | 1 / 1 / 1 | **0 / 0 / 0** |
| `hud_race`, `hud_pit`, `hud_finish`, `hud_grid`, `hud_grid_s90/s110/s120` | 0 | 0 (bei HUD SCALE 90 % melden 21 Texte „tight“, auch im Vorher-Stand: `layout-before-grid.txt`) |

Geometrie der Zeitzeile in der Engine (`hud_core_long`, „10:56“, Einheiten vom rechten Anker): Label-Spalte x = −257,1 … −214,2 (Rahmen −262), Ziffern ab −203,9 (Abstand 10,3), Versalhöhe der Ziffern **40,0 px** bei 1280×800 und 1280×720, 60,0 px bei 1920×1080, also unverändert. Vorher begannen die Ziffern bei −204 und das Label endete bei −184,5.
Die Kontrastschätzung der Messhilfe (`LAYOUT_CONTRAST`) wird **nicht** als Beleg verwendet: dieselben, unveränderten Texte (Groove, Riff) wurden in einem Lauf mit 5,0, im nächsten mit 3,2:1 geschätzt, weil der 3D-Hintergrund pro Lauf wechselt; ein harter Kontrastnachweis über beliebigem 3D-Inhalt ist weiterhin nicht möglich (Befund Paket 03).

### B6.2 Fahrlinie nach der Änderung (`./tools/defold hud-line-audit`, `artifacts/hud-core/line-*.json`)

Endstand, Autoplay (die Rennen-KI fährt den Spieler), 130 s HUD-Zeit je Strecke, fünf Strecken; Anteil der Bilder, in denen die Mittellinie der nächsten 70 m unter der Box liegt. `MM_OLD` (alte Karte: links, 140), `MM_R100` (rechts, 140) und `BL_MAX` (die feste Groove-Box) werden auf **denselben Bildern** mitgezählt:

| Box | 1280×800 (9337 Bilder, 5207 in Kurven) | davon Kurven | 1280×720 (6698 Bilder, 3827 in Kurven) | davon Kurven |
|---|---:|---:|---:|---:|
| Position/Runde/Rivalen (`TL`) | 0,0 % | 0,0 % | 0,0 % | 0,0 % |
| Zeit/Wetter (`TR`) | 0,0 % | 0,0 % | 0,0 % | 0,1 % |
| Geschwindigkeit/Boxenassistent (`BR`) | 0,2 % | 0,3 % | 0,1 % | 0,2 % |
| Groove/Riff, tatsächliche Box (`BL`) | 2,6 % | 1,2 % | 0,9 % | 0,6 % |
| Groove/Riff, feste Maximalbox (`BL_MAX`) | 4,6 % | 2,0 % | 1,7 % | 1,2 % |
| **Minimap neu (`MM`: rechts, 105)** | **2,0 %** | **3,6 %** | **1,4 %** | **2,4 %** |
| Minimap rechts, Originalgröße (`MM_R100`) | 5,9 % | 10,5 % | 6,4 % | 11,3 % |
| Minimap alt (`MM_OLD`: links, 140) | 7,6 % | 13,6 % | 9,6 % | 16,9 % |

Unabhängige Messungen der neuen Karte (Mittellinie): 1280×800 1,8 % und 2,0 %, 1280×720 2,6 % und 1,4 %; der alten Karte 8,2 %, 9,1 %, 8,7 %, 7,6 % (800p), 7,9 %, 9,6 % (720p). Je Strecke neu (800p): Iron Chorus 1,8 %, Razorline Riot 2,9 %, Cathedral of Ash 1,4 %, Machine Reign 2,2 %, Frostfire Run 1,6 %; alt 15,4 / 7,3 / 5,3 / 9,2 / 1,7 %.
Die Karte liegt weiterhin oft **neben** der Fahrbahn: eine der beiden Kanten ist in 27,6 % (800p) bzw. 17,1 % (720p) der Bilder unter ihr (alt 36,1 % / 28,5 %); das ist die Kante, nicht die Linie.

**Anderer Fahrstil** (1280×800, fünf Strecken, `RIFF_LINE_DRIVER=lap:<Profil>`: der Spieler fährt mit den KI-Profilen des Rundenzeit-Fixtures, das Feld steht): `novice` (Tempo 1,0, 6592 Bilder) Karte 0,7 % (Kurven 1,1 %) gegen alt 8,6 % (13,8 %), Groove-Box 0,3 %; `expert` (alle Abkürzungen, Drift, 7169 Bilder) Karte 2,4 % (4,4 %) gegen alt 7,2 % (13,2 %), Groove-Box 0,4 %. Die Rangfolge neu < alt gilt bei allen drei Fahrstilen.
Die Messung bleibt eine KI-Linie: ein **Mensch** fährt weder so noch so. `NOT TESTED` mit einem menschlichen Fahrer; wer es nachholen will, startet ein Rennen mit `racing.menu_probe=1 racing.hud_line_audit=1` (Entwicklungs-Engine, ohne `racing.autoplay`) und liest die `HUD_LINE`-Zeilen aus dem Log (alle 10 s, kumulativ; Spalten wie in `hud/line_audit.lua`).

## B7. Frametimes und HUD-Kosten (RAN, `artifacts/hud-core/hud_ab.py`, Rohdaten `ab.json`, `ab-log.txt`, `ab-run1..4.json`)

Rechner: Fedora 44, AMD Radeon 890M (Vulkan, iGPU), CPU-Regler `powersave`. Szene: Autoplay-Rennen Iron Chorus, Warm-Up (12 Fahrer), Seed 731, Wetter aus, DEBUG-Engine im verschachtelten Xwayland von `./tools/dev`, 1280×720, 60 s Fenster nach 15 s Einlauf, `RR_PERF`-Sampler (Wanduhrdifferenz zwischen `update()`-Aufrufen, 5-s-Fenster, Perzentile = Mediane der Fenster). Läufe nur gültig, wenn der Bildschirm davor und danach an und entsperrt war (Wache wie in Paket 00; ungültige Läufe verworfen und wiederholt).
Es gab vier Messreihen; jede zeigt, was die vorige nicht zeigen konnte:

| Reihe | Aufbau | Aussage |
|---|---|---|
| 1 | vorher / nachher / HUD aus / breiteste Werte, 3 Runden, feste Reihenfolge | das ganze HUD kostet gegenüber „HUD aus“ im Median 2,4 ms pro Bild (nachher 8,83 ms gegen 6,44 ms) |
| 2 | nachher / `core_long` / Nachbesserung, 3 Runden, in Ruhe | **keine** Bildzeit-Spitze über 39 ms in 12 Läufen |
| 3 | vorher / nachher / Nachbesserung, 4 Runden, **Reihenfolge je Runde rotiert** | Spitzen von 66–134 ms bei **allen drei** Ständen, aber nur in den ersten Minuten nach dem Entsperren; Mediane streuen zwischen Builds um ±2 ms |
| 4 | derselbe Ausbau (`racing.hud_cost=1`) auf drei HUD-Ständen, 4 Runden, rotiert | **Lua-Zeit des HUD pro Bild: 414 / 410 / 405 µs** (vorher / erste Korrektur / Nachbesserung) |

**Die Bildzeit-Spitze (K-08, früher „ein einzelnes Bild mit 89,3 ms“).** Das war nicht ein Bild: im Lauf `core_long-r2` der Reihe 1 zeigten vier von 16 Fenstern Spitzen von 63–89 ms (alle um 12:19, ein Fenster mit p99 49,5 ms). Sie ist **nicht im HUD entstanden**: in Reihe 2 (12 ruhige Läufe, davon 6 mit `core_long`) trat sie nicht wieder auf (größtes Fenstermaximum 38,8 ms, mit `core_long` 29,7 ms), und in Reihe 3 zeigen alle drei Stände dieselben Spitzen,
unter ihnen **„vorher“ ohne jeden Paket-09-Code** (66,0 / 97,5 / 69,5 / 134,3 ms; nachher 68,0 / 111,2 / 79,9 / 77,7 ms), und zwar in den vier Minuten nach dem Entsperren des Bildschirms (Fenster 15:41:30–15:43:42, Entsperren 15:39:53); ein Lauf, in den das Sperren selbst fiel, lief mit einer Bildzeit von 1 s und wurde von der Wache verworfen.
Für 12:19 ist kein Sperr- oder Entsperrvorgang protokolliert; dass es dieselbe Ursache war, ist **wahrscheinlich, aber nicht bewiesen**. Als unerklärt gilt es nicht mehr: ein Effekt des Desktops (Sperrbildschirm), kein Effekt des HUD-Codes.

**Vorher gegen nachher.** Die Median-Bildzeit (p50) unterscheidet sich zwischen Läufen derselben Variante und zwischen Builds um ±2 ms (Modi bei ≈ 7, 8,5, 9,3 und 10,8 ms), unabhängig vom Code; in Reihe 3 war der Erste-Korrektur-Build in allen vier Runden der langsamste (10,8–11,3 ms gegen 8,0–10,1 vorher), in Reihe 4 mit gleicher Instrumentierung nicht (p50-Mediane 9,86 / 9,02 / 8,81 ms vorher / erste Korrektur / Nachbesserung; p99 19,3 / 18,5 / 17,9 ms).
Eine Aussage über Bildzeiten ist deshalb nur als „**kein Nachteil sichtbar**“ möglich, nicht als Verbesserung. Belastbar ist die Lua-Zeit des HUD: sie ist in den drei Ständen gleich (Mediane der 5-s-Fenster 414 / 410 / 405 µs, Streuung der Läufe 378–437 µs).

**Was das HUD kostet.** Lua (Modell + Widgets, `hud.step`): ≈ 0,41 ms pro Bild, rund 4 % einer Bildzeit von 9–10 ms; das ganze HUD (an gegen aus) ≈ 2,4 ms, der Rest (≈ 2 ms) ist also das Zeichnen der 554 GUI-Knoten in der Engine. Der erste HUD-Schritt einer Sitzung ist mit 6,8–8,6 ms deutlich teurer als jeder spätere (≤ 3,5 ms; Aufbau des Kartenumrisses u. a.), auch im Vorher-Stand.
Die Skripte schreiben nur geänderte Werte (`ui.put/tint/at/scale` vergleichen vorher), es entstehen keine neuen Knoten pro Bild (`HUD_NODES` 554 vorher und nachher); ein Hebel für die verbleibenden ≈ 2 ms wäre die Knotenzahl und das Zusammenfassen von Texturwechseln, das ist ein eigenes Paket.

Nicht gemessen: Release-Engine, Wetter-/Boxen-Rennen, 1280×800 und 1920×1080 für die Frametimes (nur 720p), Draw Calls (kein Repository-Werkzeug, Paket 00 A5).

## B8. Tests (Lua, `./tools/validate`)

| Test | Inhalt |
|---|---|
| `tests/ui_text_fit.lua` (Abschnitt 9, 1293 Prüfungen) | alle 60 Minutenwerte × 3 Zeilen (TIME, LAP, BEST): die Label-Spalte endet immer mindestens `TIMES.gap` Einheiten vor den Ziffern, liegt zwischen `TIMES.reach` und `TIMES.label_x`, bewegt sich unter 10:00 und durch LAP/BEST nie; **ohne** das Ausweichen überlappte 10:00 das Label (Gegenprobe im Test); der Extent `TR` reicht bis `TIMES.reach`; der OFF-TRACK-Hinweis der breitesten dreistelligen Geschwindigkeit bleibt im Cluster `BR`; keine Ziffer ist breiter als die 0 |
| `tests/hud_ui.lua` (1579 Prüfungen) | Karte am rechten Sicherheitsrand (HUD SCALE 0,9 / 1,0 / 1,2), zwischen Zeit-Block und Geschwindigkeit, `MM`/`GR` als Paar; Disjunktheit und Bildschirmgrenzen aller Cluster in sieben Fenstergrößen × drei Maßstäben; **Karte auf der Startaufstellung**: in sieben Fenstergrößen × vier Maßstäben (0,9 / 1,0 / 1,1 / 1,2) steht die versetzte Karte über dem Reifenpanel und unter dem Zeitblock, bei 0,9 und 1,0 ist sie immer sichtbar, bei 1,1 und 1,2 (1280×720) verborgen; die Hinterlegung des Zeitblocks wächst mit der Label-Spalte |
| `tests/hud_model.lua` (192) | die drei Szenarien liefern aus dem echten Modell: 12 Fahrer, 11 Runden, „12TH / 12“, Runde 10/11, Rennzeit ≥ 10:00, 137 km/h Boost; 10. auf der FINAL-Runde, 118 km/h, OFF TRACK; 1. von 12 (nur Rivale hinten), 1:06 |
| `tests/hud_map.lua` (129), `tests/hud_detail.lua` (23) | unverändert grün (Umriss in der Platte bei Größe 105, HUD DETAIL) |

Die Breite der Zeit wird zur Laufzeit mit der Engine-Textbreite gemessen, im Test mit den Breiten der Lato-Dateien; beide stimmen laut `tests/ui_text_fit.lua` Abschnitt 1 auf 1 % überein, und die Engine bestätigt das Ergebnis (B6.1).

## B9. Bilder (`screenshots/package-09/`)

| Datei | Zeigt |
|---|---|
| `time-row-10-56-before-after-1280x800.jpg` | Ausschnitt oben rechts, doppelt vergrößert: links „TIM“ überdeckt, rechts „TIME 10:56“ frei, Ziffern unverändert groß |
| `hud-core_long-{1280x800,1280x720,1920x1080}-before-after.jpg` | 12. von 12, Runde 10/11, Rennzeit über 10 Minuten, Boost 137 km/h; links vorher, rechts nachher (Endstand) |
| `hud-core_final-{1280x800,1280x720}-before-after.jpg` | FINAL-Runde, 10., 118 km/h mit OFF TRACK (vorher steht der Hinweis 285,5, nachher 275,5 Einheiten vom Eckanker) |
| `hud-core_first-1280x800-after.jpg` | 1. von 12, Runde 1/3 (der schmale Fall) |
| `race-<Strecke>-1280x800-before-after.jpg` (fünf Strecken), `race-iron_chorus-1280x720-before-after.jpg` | echte Autoplay-Rennen (130 s HUD-Zeit); links die Karte links in Originalgröße, rechts am rechten Rand in 75 % (anderer Augenblick des Rennens, kein Pixelvergleich) |
| `grid-map-hud-scale-90-100-110-120-1280x800.jpg` | Startaufstellung, rechte Seite bei HUD SCALE 90 / 100 / 110 / 120 %: die Karte an ihrem Platz, dann je höher über dem Reifenpanel, bei 120 % verborgen |

Die Bilder entstanden im Xvfb des Rechners (Software-Rasterizer); gültig sind sie als Layoutbeleg, nicht als Farbbeleg. Ein erstes Bild von `hud_grid_s90` bei 1280×800 zeigte den Motor eines anderen, gleichzeitig gestarteten Laufs (zwei `xvfb-run -a` teilten sich eine Anzeige); die Fälle wurden einzeln wiederholt, die Zahlen aus dem Engine-Log waren davon nicht betroffen.

## B10. Schnittstelle für ein späteres HUD-Größen-/Dichte-Setting

Es gibt sie bereits und sie wurde nicht angefasst: `accessibility.hud_scale` (Skalierung der Cluster an den Bildschirmrändern, gelesen über `layout.hud_scale()`, Entwicklerschalter `racing.hud_scale`) und `accessibility.hud_detail` (`FULL`/`COMPACT`, `hud/detail.lua`, Entwicklerschalter `racing.hud_detail`,
Sprint 2b). Die neuen Layoutregeln dieses Pakets rechnen in Leinwandeinheiten und folgen beiden Schaltern: die Passregel der Zeit ist maßstabsunabhängig (Einheiten vor der Skalierung), die Karte hängt wie die vier Cluster am Sicherheitsrand und skaliert mit (`hud_core_long_s120`: 0 Überlappungen in drei Größen;
`tests/hud_ui.lua`: Karte bei 0,9 / 1,0 / 1,2). Eine zusätzliche Oberfläche dafür wurde **nicht** gebaut: die Einstellungsseite ist Paket 16.

## B11. Grenzen, offene Entscheidungen, `NOT TESTED`

| Punkt | Stand |
|---|---|
| Autoplay-Linie | die Fahrlinienmessung benutzt KI-Linien (Autoplay, `novice`, `expert`). Ein Mensch fährt andere Linien; dass die neue Karte bei drei sehr verschiedenen KI-Stilen 3–12-mal seltener auf der Linie liegt als die alte, ist ein Hinweis auf Robustheit, kein Beleg für Menschen. `NOT TESTED` mit einem menschlichen Fahrer (Anleitung in B6.2) |
| Minimap-Kanten | eine Fahrbahnkante liegt auch an der neuen Stelle in 17–28 % der Bilder unter der Karte; das ist die Kante, nicht die Linie, und wurde nicht weiter verfolgt |
| Groove-/Riff-Block (`BL`) | mit der tatsächlichen Inhaltsbox 0,9–2,6 % der Bilder auf der Mittellinie (0,3–0,4 % bei `novice`/`expert`); Streuung je Strecke und Lauf groß (0,0–6,7 %: Frostfire Run 800p 6,7 %, Machine Reign 4,9 %). Nicht geändert: das Kriterium (≤ 3 % insgesamt) ist erfüllt, ein Verschieben oder Verkleinern eines Rückkopplungselements wäre eine Gestaltungsentscheidung ohne Befund. Wer es strenger will: `BL` ist der nächste Kandidat |
| Karte auf der Startaufstellung | sichtbar bei HUD SCALE 90 und 100 % in jedem Fenster, bis 110 % bei 1280×800, immer bei 4:3; verborgen bei 110 und 120 % in 16:9-Fenstern und bei 120 % bei 1280×800 (Tabelle in B5). Die Höhenversetzung gilt nur auf der Aufstellung, nach GO gleitet die Karte zurück. Auf der Aufstellung steht sie bis zu 46 Einheiten höher als im Rennen |
| Kontrast | über dem 3D-Bild nicht belastbar messbar (B6.1); die Schätzwerte werden nicht als Beleg berichtet |
| Rennen über 10 Minuten | in der Engine nur über das Szenario `core_long` (echtes Modell und echte Widgets, synthetische Sitzung) geprüft, nicht in einem echten zehnminütigen Rennen. `NOT TESTED` (echtes langes Rennen) |
| Weitere | Co-op-HUD (unverändert), Gamepad/Steam Deck/TV/Handheld-Helligkeit, 2560×1600, Release-Engine, Wetter-/Boxenrennen mit der neuen Karte: `NOT TESTED` |
| Entwicklerschalter | `racing.hud_off`, `racing.hud_cost`, `racing.hud_line_audit`, `hud_preview=core_*` ändern ohne Schalter nichts am Spiel; `racing.hud_off` schaltet auch das Co-op-HUD (dasselbe Skript) ab |

## B12. Nachtrag: die fünf offenen Punkte der ersten Fassung (Commit `a2b7e22`)

Die erste Fassung (`6de4e66`, Teil B1–B11 damals) nannte fünf offene Punkte. Jeder wurde angegangen; die Tabelle sagt, womit und mit welchem Ergebnis.

| Punkt | Vorgehen | Ergebnis |
|---|---|---|
| **Bildzeit-Spitze (89,3 ms)** | Messung wiederholt: 12 ruhige Läufe (Reihe 2), dann ein rotierender Vergleich dreier Stände (Reihe 3) mit Zeitstempeln der Spitzen gegen das Protokoll der Anzeigewache | war nicht „ein Bild“ (vier Fenster, 63–89 ms) und kein HUD-Effekt: nicht reproduzierbar in Ruhe, bei allen drei Ständen inklusive „vorher“ in den Minuten nach dem Entsperren des Bildschirms. Für den Lauf von 12:19 selbst ist die Ursache wahrscheinlich, nicht bewiesen (B7) |
| **Groove-/Riff-Block** | Messung mit der tatsächlichen Inhaltsbox statt der festen 276×160-Box (`BL` gegen `BL_MAX`); zusätzlich zwei Fahrstile | 0,9–2,6 % (Autoplay), 0,3–0,4 % (Novice/Expert); die 1,9–3,9 % der ersten Fassung waren eine Obergrenze durch die Boxgröße. Kriterium ≤ 3 % erfüllt → **keine Änderung**, Restwert je Strecke bis 6,7 % benannt |
| **Zeitsprung bei 10:00 (40 → 34 px)** | Passregel ersetzt: die Ziffern behalten ihre Größe, die Label-Spalte weicht aus (`times_label_x`); Extent und Hinterlegung des Zeitblocks wachsen mit | Ziffern 40,0 px vor und nach 10:00; Label 29 Einheiten weiter links, bleibt im Rahmen (−257,1 gegen −262), 0 Überlappungen in drei Größen und bei HUD SCALE 120 % (B6.1). Der sichtbare Sprung ist jetzt ein kleines Wort statt der größten Ziffer |
| **Karte auf der Startaufstellung** | `map_grid_dy`: die Karte steht über dem Reifenpanel, wo Platz ist, sonst verborgen; weiche Nachführung, REDUCED MOTION sofort | sichtbar bei HUD SCALE 90 und 100 % in jedem Fenster (bis 110 % bei 1280×800), sonst bis GO verborgen (B5, B11); in Engine-Bildern (1280×800, vier Maßstäbe) und im Test (28 Kombinationen) geprüft |
| **Fahrstil der Messung** | Fahrlinienmessung mit den KI-Profilen `novice` und `expert` des Rundenzeit-Fixtures (`RIFF_LINE_DRIVER`) | die Karte liegt bei beiden Stilen 3–12-mal seltener auf der Linie als die alte (0,7 % / 2,4 % gegen 8,6 % / 7,2 %); ein Mensch bleibt `NOT TESTED`, Anleitung in B6.2 |

Zusätzlich gefunden und berichtigt: (1) die frühere Aussage „Vorher gegen nachher: kein Unterschied zu erkennen“ stützte sich auf eine Messreihe mit fester Reihenfolge und ±30 % Streuung; belastbar ist erst die Lua-Zeit des HUD (B7). (2) Die erste Fassung der Fahrlinienmessung zählte den Groove-Block mit einer Box, die nur bei sichtbarem Groove-Hinweis stimmt. (3) Zwei gleichzeitig gestartete `xvfb-run -a` teilen sich eine Anzeige (Bilder falsch, Zahlen aus dem Log nicht betroffen); gleichzeitige Fahrlinienläufe teilten sich außerdem eine Engine-Logdatei und brachen ab (die Probe benennt die Logs jetzt je Lauf).

## B13. Regression auf dem Endstand (Commit `a2b7e22` plus Dokumentation)

| Lauf | Ergebnis |
|---|---|
| `./tools/validate` (voll) | **Exit 0**, 374 s: Lua-Suite 121 Module, Inhalts-/Lizenz-/Hash-Prüfung, 404 Python-Tests OK |
| `./tools/defold build` | Exit 0 |
| `./tools/defold smoke` | **PASS** (`RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`) |
| `./tools/defold input-smoke` | **PASS** |
| `./tools/defold menu-smoke`, `menu-finish-smoke` (echter Zwölfer-Zieleinlauf), `coop-smoke` | **PASS**, **PASS**, **PASS** |
| `./tools/defold hud-shots --sizes 1280x800,1280x720 --cases live,preview` (Szenarien `race,finish,callouts,rivalry`, 8 Läufe je Größe) | **PASS** bei beiden Größen, HUD-Knoten 554 |
| Semgrep `p/python` (geänderte Python-Dateien) | 5 Funde, identisch zum Ausgangsstand, 0 neue; Lua: kein Regelwerk, **NOT RUN** |

Bildschirm bei allen Läufen an und entsperrt (Wache). Co-op-HUD unverändert (`coop-smoke` PASS); `racing.hud_off` ist ein Entwicklerschalter.

---

# Teil C — Umsetzungspaket 10: Taktisches HUD (Reifen, Wetter, Boxenstopp, Warnungen)

Stand: 2026-11-15. Branch `ui-ux-sprint-2-package-10-tactical-hud` (Ausgangspunkt `main @ 1651d62`). Auftrag: taktische Informationen zeigen, **ohne das Renn-HUD zu überfrachten und ohne eine Stopppflicht vorzutäuschen**. Nur Präsentation: keine neue Wetter-, Reifen-,
Boxen- oder KI-Regel, keine Änderung an `game/core`, `game/main`, `game/render`, Content, Assets; `game.project` (SHA-256 `ce8129984f02d4da…`) unverändert, kein Diff. Vorgehen wie in den Paketen 03–09: **erst am echten Code und am echten Bild prüfen, dann nur ändern, was ein Befund belegt.**

## C1. Ergebnis in Kürze

| Befund | Beleg | Entscheidung | Status |
|---|---|---|---|
| **T-01** `PIT ENTRY APPROACHING`, die Entfernung bis zur Boxeneinfahrt und die Rejoin-Schätzung können **nie erscheinen**: sobald der Boxenstopp angefordert ist (`PIT_REQUESTED`), ist die Boxen-Anzeige (`pit_state.readout`) nicht mehr `nil`, und die Ecke liest den Assistenten nur im Zweig „kein Boxenablauf“ | Probe am Ausgangsstand (Lua, echtes Modell, echter Berater): Anzeige `PIT STOP ASKED`, Zweitzeile leer; `advisor.assist` liefert im selben Zustand `PIT RECOMMENDED / EST. REJOIN P6-12`. Die Dokumentation (`docs/pit-strategy.md` Feature 5) behauptete die Anzeige | der Zustand `PIT_REQUESTED` liest jetzt den Assistenten: Zeile `PIT ENTRY APPROACHING` (innerhalb `entry_distance`, sonst `PIT STOP ASKED`), Zweitzeile `180 M  -  EST. REJOIN P6-12` | **behoben**; Lua + Engine (Bild `requested`) |
| **T-02** Während eine Empfehlung steht, ist der **Reifenverschleiß unsichtbar**: die Zweitzeile zeigt nur die Rejoin-Schätzung, das Gummi erscheint nur im Ruhezustand als Text (`SPEED 27%`) | Vorher-Bilder `assist-{dry,rain,snow}` (1280×720): kein Hinweis auf den Zustand des Reifens neben „PIT RECOMMENDED“; im Ruhezustand nur Text ohne Skala (84 % verschlissen oder 84 % übrig?) | **Verschleißanzeige**: sechs Segmente (leeren sich mit dem Verschleiß, wie eine Tankanzeige) und die Prozentzahl, im Ruhezustand links der Gummi-Zeile, bei einer Empfehlung links der Rejoin-Schätzung | **behoben**; Engine-Bilder `steady`, `steady-wide`, `final`, `gamepad`, `damage` |
| **T-03** Eine Empfehlung nennt **nicht die Taste**, die sie beantwortet, und nirgends steht, dass sie **freiwillig** ist. Die Zeile der Boxengasse trug den Platzhalter `(PIT KEY)`; `STAY OUT - FINAL LAP` klingt wie ein Befehl | Code (`present.lua` vorher: `"NEXT SET "..label.." (PIT KEY)"`), Bild `pit-approach-hud.png`; im Spiel gibt es **keinen** Pflichtstopp (`docs/pit-strategy.md`: „there is no forced stop anywhere“) | **Kicker-Zeile** über der Meldung: links `OPTIONAL` (jede Meldung über einen Stopp) oder `ADVICE` (`STAY OUT - FINAL LAP`: kein Stopp gemeint), rechts das Wort der **eigenen** Taste für das benutzte Gerät (`T: PIT`, `LEFT FACE: PIT`, `T: CANCEL`, `T: CHANGE SET`); der Platzhalter ist weg | **behoben**; Lua (162 Prüfungen) + Engine |
| **T-04** Ein **Reifenschaden** ist als Ereignis unsichtbar: Ursache (`wall hit`, `heavy landing`, …) und Zeitpunkt kommen nirgends auf den Schirm; die Ecke zeigt nur nach einigen Sekunden das Wort `DAMAGED` | `tyre_damage`-Ereignis trägt Ursache und Schwere, das HUD hörte es nicht (`grep`: nur Devtools, Rewind, Strategie); `docs/pit-strategy.md`: „always with a visible cause“ | ein Callout (Hauptspur, Priorität 58, 2,0 s) **nur beim Überschreiten** von DAMAGED oder SERIOUS: Tag `TYRES`, Titel = die Ursache (`WALL HIT`), Sub = Stufe. Zustand und Empfehlung bleiben in der Ecke (`TYRE DAMAGE`, `TYRE DAMAGE - PIT ADVISED`); das Callout benutzt **keines** ihrer Wörter (ein erster Stand hatte `TYRE DAMAGE` als Titel und sagte es damit zweimal, das fiel im echten Rennlauf auf) | **behoben**; Lua + Engine (Bild `damage`) |
| T-05 Wetterwechsel | `weather_change` → `session.banners` (`RAIN STARTING`, `SNOW STARTING`, `CLEARING`, …) → Info-Spur, dazu Wetterzeile und Puls | **kein Befund**: ein zusätzliches Callout wäre ein Duplikat | geprüft, unverändert |
| T-06 Warm-Up (3 Runden): neue Pflichtstoppanzeige? | `tests/hud_tactics.lua` Abschnitt 6: echte Reifenabnutzung (`tyres.step`) auf synthetischen Runden, echtes Modell, echter Berater | **keine** Meldung, keine Kicker-Zeile, auch nicht bei hartem Fahren | geprüft, PASS (Lua) |
| T-07 Encore (9) und Legendary Set (11): strategische Hinweise | ebenda | die vorhandenen Meldungen erscheinen (Tabelle C5), alle `OPTIONAL` mit der Taste | PASS (Lua) |
| T-08 Gegner- und Seitenwarnungen | Rivalitäts-Callout (Tag `RIVALRY` + Name + Satz), Gegnerzeile (Name, Abstand in Text); **eine Seitenwarnung gibt es im Spiel nicht** | nichts erfunden: `NOT IMPLEMENTED` | geprüft |
| T-09 Stoppfenster | das Spiel berechnet **kein** Fenster und hat keinen Pflichtstopp; nur Empfehlungen aus Gummi, Schaden und Straße | nichts erfunden: `NOT IMPLEMENTED` (die Boxeneinfahrt-Entfernung und die Rejoin-Schätzung sind das, was es gibt) | `NOT IMPLEMENTED` |

Nicht geändert: Position, Runde, Zeit, Geschwindigkeit, Karte, Groove, Gegnerzeile, Wetterzeile, alle bestehenden Callouts, Co-op-HUD, die Texte des Beraters (`core/pit/advisor.lua`), der Boxenablauf, die Eingabe.

## C2. Inventar: Daten und Ereignisse, und wo sie vorher und jetzt erscheinen

| Information | Quelle (nur gelesen) | vorher | jetzt |
|---|---|---|---|
| Reifenzustand (Anteil, Mischung) | `kart.tyres.condition/compound` | Text `SPEED 84%` (Ruhezustand), bei Empfehlung nicht sichtbar | Text **und** Sechs-Segment-Anzeige; Segmentfarbe am `plan_condition` (Bernstein) und `recommend_condition` (Rot) des Beraters, gezählte Segmente und Zahl tragen die Information ohne Farbe |
| Reifenschaden (Stufe) | `kart.tyres.damage` | Suffix `/ DAMAGED`, `/ SERIOUS` | unverändert, dazu das Ereignis-Callout |
| Reifenschaden (Ereignis, Ursache) | Bus `tyre_damage` | nicht angezeigt | Callout bei Überschreiten einer Stufe (`TYRES` / Ursache / Stufe) |
| Wetter, Straße | `session.weather` | Wetterzeile oben rechts | unverändert |
| Wetterwechsel | Bus `weather_change`, `session.banners` | Info-Spur-Banner, Puls | unverändert (T-05) |
| abtrocknende Linie | `weather/lines.lua` Wörter | `LINE DRY/SIDE DAMP` in der Straßenzeile | unverändert |
| Empfehlung (Stopp, Mischung, Schaden, Gummi) | `core/pit/advisor.lua` | Meldung + Schätzung | Meldung + **Kicker** (`OPTIONAL` + Taste) + Schätzung + Gummi-Anzeige |
| Boxeneinfahrt in Reichweite, Entfernung | Berater, `manager.entry_distance` | **nie sichtbar** (T-01) | `PIT ENTRY APPROACHING`, `180 M` |
| Rejoin-Schätzung | `pit/rejoin.lua` | bei Empfehlung | bei Empfehlung **und** angefordertem Stopp |
| Stopp angefordert / Abbruch | `manager.request` (zweiter Druck vor der Gasse bricht ab) | `PIT STOP ASKED`, ohne Hinweis | `T: CANCEL` |
| Boxengasse, nächster Satz, Wechsel | `manager.readout` | `NEXT SET RAIN (PIT KEY)` | `NEXT SET RAIN` + `T: CHANGE SET` |
| Stoppfenster | — | — | `NOT IMPLEMENTED` (T-09) |
| Gegner-/Seitenwarnung | Rivalität (`rivalry_change`), Gegnerzeile | Callout `RIVALRY`, Gegnerzeile | unverändert; Seitenwarnung `NOT IMPLEMENTED` (T-08) |

## C3. Zustands- und Prioritätentabelle

**Ein Platz je Information, ein Ort je Rolle.** Zustand (dauerhaft) und Empfehlung stehen in der Boxenecke unten rechts, Ereignisse oben mittig, Wetter oben rechts. Dasselbe wird nicht an zwei Orten gesagt (T-04: Callout = was passiert ist, Ecke = was möglich ist).

**Boxenecke (BR), ein Slot, von oben nach unten ersetzt die höhere Zeile die niedrigere:**

| Rang | Zustand | Zeilen (Kicker · Meldung · Zweitzeile) | Dauer / Entprellung |
|---|---|---|---|
| 1 | Boxenablauf nach der Anforderung (`PIT_REQUESTED` … `PIT_MERGE`) | `T: CANCEL` · `PIT ENTRY APPROACHING` / `PIT STOP ASKED` · `180 M  -  EST. REJOIN P6-12`; ab der Gasse `T: CHANGE SET` · `BOX 01 / <FAHRER>` · `NEXT SET RAIN`; dann `SERVICE 45%`, `CHIEF CHECK`, `HOLD - LANE BUSY`, `PIT OUT`, `MERGE` | solange der Zustand gilt |
| 2 | Empfehlung (Berater) | `OPTIONAL` · `T: PIT` / Meldung / Gummi-Anzeige · `EST. REJOIN P6-12`; `ADVICE` · `STAY OUT - FINAL LAP` / Gummi-Anzeige | 5 s ab Erscheinen (`assistant.hold`), danach Zeile 3; kehrt pro Runde einmal wieder, solange sie gilt; flackert die Bedingung weg, bleibt die Meldung bis zum Ende ihrer Haltezeit |
| 3 | Gummi (Ruhezustand) | Anzeige + `SPEED 84%` (bernsteinfarben bei < 30 % oder Schaden) | dauerhaft; in `HUD DETAIL = COMPACT` nur bei dünnem/beschädigtem Gummi |

**Callouts oben mittig (Hauptspur: eine sichtbar, Warteschlange 3, höhere Priorität verdrängt, Wartende verfallen nach 1,2 s / 2,5 s ab Priorität 70; Info-Spur getrennt):**

| Priorität | Callout | Dauer | Anmerkung |
|---|---|---|---|
| 80 / 70 / 60 | FINAL LAP / LAP (Bestrunde) / LAP | 2,0 / 2,2 / 1,8 s | unverändert |
| 65 | WRONG WAY | klebrig | unverändert |
| **58** | **TYRE DAMAGE** (neu: Tag `TYRES`, Titel = Ursache, Sub = Stufe) | 2,0 s | nur beim Überschreiten von DAMAGED oder SERIOUS, nie zweimal für dieselbe Stufe, nie bei pausiertem Rennen oder nach dem Ziel; ein Treffer über beide Stufen = ein Callout (SERIOUS); höchstens vier Ereignisse in der Warteschlange; verdrängt BACK ON TRACK (55), POSITION (50), RIVALRY (48), AMPLIFY (45), weicht LAP und WRONG WAY |
| 55 / 50 / 48 / 45 / 40 | BACK ON TRACK / POSITION / RIVALRY / AMPLIFY READY / STUCK | wie bisher | unverändert |
| Info 20 | Abschnitt, Wetterwechsel-Banner (`RAIN STARTING`) | bis 2,2 s | unverändert |

Der Schaden ruft **höchstens zwei** Callouts je Reifensatz hervor (DAMAGED, SERIOUS); ein neuer Satz setzt den Schaden zurück, das nächste Überschreiten ist wieder eine Nachricht. Treffer unter der Schwelle DAMAGED (0,18) sind still: dort zeigt auch die Ecke nichts.

## C4. Änderungen (nur Präsentation)

| Datei | Änderung |
|---|---|
| `game/ui/hud/keys.lua` (neu) | das Wort der Boxen-Taste: die eigene Belegung für das benutzte Gerät (`bindings.keys`/`buttons`, Standard `T` und `LEFT FACE`), Rückfall auf den Standard |
| `game/ui/hud.gui_script` | `ctx.pit_key` aus `input_preferences.binding_map()` und dem Gerät des ersten Fahrers; Entwicklerschalter `racing.hud_input=gamepad\|keyboard` |
| `game/ui/hud/present.lua` | Boxenecke: Gummi-Anzeige (`GAUGE_N` = 6), Kicker/Hinweis, der Zustand `PIT_REQUESTED` liest den Berater (T-01), `PIT_HINTS`, `ADVICE_ONLY`; die Reifen-Zahl wird gerundet (84 % = 5 von 6, voll ab 92 %) |
| `game/ui/hud/w_pit.lua` | Zeichnen: Kicker-Zeile, Anzeige (sechs Segmente + dunkle Hinterlegung), Prozent; Band 52 → 72 Einheiten hoch, solange der Kicker steht |
| `game/ui/hud/layout.lua` | `PIT_ROWS`, `PIT_BAND` (+ `y1_kick`), `PIT_GAUGE`, Extent `BR` 144 → 168, Hinterlegung der Ecke wächst mit dem Kicker |
| `game/ui/hud/triggers.lua`, `model.lua`, `tokens.lua` | Callout `tyre_damage` (Ereignis-Hörer wie bei der Rivalität, begrenzte Warteschlange, nur schreibgeschützt) |
| `game/ui/hud/preview.lua`, `hud.lua` | Vorschau-Szenarien `assist_requested`, `assist_pick`, `assist_damage`, `assist_final`, `assist_steady`, `assist_steady_wide`; Marker `HUD_PIT_ROW` |
| `tests/hud_tactics.lua` (neu), `tests/ui_text_fit.lua`, `tools/validation/{lua_modules,hud_shots_probe,layout_probe}.py` | Tests, Aufnahmefall `tactical`, Layout-Fälle `hud_pit_*` |
| `docs/hud.md`, `docs/pit-strategy.md`, diese Dokumentation | Wortlaut und Tabellen |

## C5. Ein 3-, 9- und 11-Runden-Rennen: was die Ecke zeigt

`tests/hud_tactics.lua` Abschnitt 6 nimmt das **echte** Modell und den **echten** Berater, verschleißt das Gummi mit dem echten `tyres.step` auf synthetischen 86-s-Runden bei Referenzgeschwindigkeit (`clean`: wenig Lenken; `hard`: mehr Lenken, Bremsen, Driften) und fragt in jeder Runde, was die Ecke zeigt.
**Das ist kein gemessenes Rennen** (`tests/strategy_races.lua` fährt die zwölf Fahrer); es zeigt, was ein Mensch zu sehen bekäme.

| Rennen | Fahrstil (Verschleiß je Runde) | erste Meldung | `PIT RECOMMENDED` |
|---|---|---|---|
| Warm-Up, 3 Runden | clean (0,076) / hard (0,144) | **keine** / **keine** | — / — |
| Opening Act, 5 | clean / hard | keine / Runde 4 (`TYRES WORN`) | — / — |
| Headliner, 7 | clean / hard | keine / Runde 4 | — / Runde 6 |
| Encore, 9 | clean / hard | Runde 8 / Runde 4 | — / Runde 6 |
| Legendary Set, 11 | clean / hard | Runde 8 / Runde 4 | Runde 10 / Runde 6 |

Jede dieser Meldungen trägt `OPTIONAL` und die Taste; im Warm-Up erscheint weder eine Meldung noch eine Kicker-Zeile. Das ist die Folge der vorhandenen Boxenlogik (Gummi, Schaden, Straße), nicht von etwas, das das HUD hinzufügt.

## C6. Messungen

Alle Zahlen sind Engine-Messungen dieses Laufs oder Lua-Rechnungen mit den Breiten der Lato-Dateien (`tests/font_metrics.lua`, mit der Engine auf 1 % abgeglichen); was nicht gemessen wurde, steht in C9.

**C6.1 Layoutaudit in der Engine** (`./tools/defold layout-shots --cases hud_pit,hud_pit_requested,hud_pit_pick,hud_pit_final,hud_pit_damage,hud_pit_steady,hud_pit_steady_wide,hud_pit_gamepad,hud_s120_requested,hud_s120_dry`; Textrechtecke und Glyphhöhen aus den echten Knoten, Screenshot je Fall)

| Fenster | Fälle | abgeschnitten | am Rand | Überlappung | Spill | kleinste Versalhöhe |
|---|---|---|---|---|---|---|
| 1280×720 | 10 | 0 | 0 | **0** | 0 | 13,01 px (HUD SCALE 100 %), 15,62 px (120 %) |
| 1280×800 | 10 | 0 | 0 | **0** | 0 | 13,01 px, 15,62 px |
| 1920×1080 | 10 | 0 | 0 | **0** | 0 | 19,52 px, 23,43 px |

Jeder der 30 Läufe endet in `LAYOUT SHOTS PASS`. Die Fälle decken: Empfehlung (Regen, Controller-Wort), angeforderter Stopp, Boxengasse mit nächstem Satz, letzte Runde, Schaden-Callout mit Ecke, Ruhezeile (gesund, breiteste), HUD SCALE 120 % mit Empfehlung und mit angefordertem Stopp.
Bei `hud_pit_damage` meldete der Audit für je zwei Texte „keine Tinte im geprüften Rechteck (nicht gemessen)“ (1280×800: `EST. REJOIN P6-12`, `TYRES`; 1920×1080: `OPTIONAL`, `82%`; bei 1280×720 keiner); die zugehörigen Aufnahmen zeigen alle Texte, die Ursache wurde nicht untersucht, es ist kein Befund.
Der Fall `hud_pit_damage` wurde mit zwei Wortlauten des Callouts gemessen (erst Titel `TYRE DAMAGE`, dann der Endstand: Titel = Ursache); die Tabelle gilt für den Endstand (das Layout unterscheidet sich nicht).

**C6.2 Kontrast.** Die Kontrastschätzung des Audits über dem 3D-Bild ist nicht belastbar (Paket 03/09: dieselben Texte 5,0 und 3,2:1) und wird **nicht** als Beleg benutzt; sie hängt vom Kart und vom Schild hinter dem Text ab (im ersten Lauf von `hud_pit_damage` wurde `T: PIT` mit 3,82 markiert, im zweiten `OPTIONAL` mit 3,41 und `82%` mit 3,64).
Zur Einordnung: der Titel des Callouts (`WALL HIT`, korallenrot mit dunkler Kontur über dem roten Schild) liegt in den drei Größen bei 1,35 / 1,13 / 1,52; im selben Messverfahren stehen die bestehenden Callouts (1280×800) bei 1,3–3,8 (`3RD` 1,28, `FINAL LAP` 1,81, `LAP 2 / 7` 1,91, `AMPLIFY READY` 2,59, `TURN AROUND` 2,67). Auf der Aufnahme ist der Titel gut lesbar (`tyre-damage-callout-*.jpg`); der Callout liegt an derselben Stelle wie die vorhandenen (Hauptspur) und im selben Bereich.
Von den übrigen neuen Texten wurden markiert: `SPEED 100% / DAMAGED` (die breite Ruhezeile **vor** der Hinterlegung: 3,03 bei 1280×800, 3,79 bei 1920×1080, bei 1280×720 nicht; nach ihr in keiner Größe, C10), `TYRES` 3,17 und `SERIOUS` 2,72–3,99 im Callout. In den Fällen `requested`, `pick`, `final`, `gamepad` und `hud_s120_requested` wurde in keiner Größe ein Text der Boxenecke markiert (die Markierungen in `hud_pit_requested` betreffen `~355s`, `GROOVE`, `RIFF`, also andere Cluster).
Die Ruhezeile stand zunächst ohne Band; auf Wunsch des Auftraggebers (C9-2) hat sie eine einzeilige Hinterlegung bekommen (C10).

**C6.3 Textbreiten** (`tests/ui_text_fit.lua`, 18 Einheiten, Zeilenbreite `PIT_LINE_W` = 266)

| Zeile | breitester Fall | Breite | Platz |
|---|---|---|---|
| Kicker-Zeile: `OPTIONAL` + Lücke + `<Taste>: PIT` | `BOTTOM FACE` (die breiteste von 39 möglichen Belegungen) | 263,2 | 266 |
| Hinweis allein: `<Taste>: CANCEL` / `CHANGE SET` | `BOTTOM FACE: CHANGE SET` | 248,8 | 266 |
| Ruhezeile neben der Anzeige | `FROST 100% / DAMAGED` | 217,4 | 222,5 (2 % Reserve verlangt) |
| Zweitzeile: Anzeige + Prozent + Schätzung | `100%` + `EST. REJOIN P10-12` | 260,6 | 266 |
| Callout-Titel (Schadensursache, Display-Schrift 50,4 Einheiten, in 260 Einheiten eingepasst) | `FAILED SHORTCUT` (428,6 → Faktor 0,61, ähnlich `BACK ON TRACK` 0,68) | 428,6 | 260 (Mindesthöhe 18 Einheiten wird nie unterschritten) |

Eine erste Anzeige (31,5 Einheiten breit, Segmente 4 × 9) war in der Engine zu klein zum Lesen, 46 Einheiten ließen für `FROST 100% / DAMAGED` nichts übrig, 40 Einheiten 0,6 Einheiten: bei 1 % breiterem Text in der Engine wäre die Zeile mit „…“ abgeschnitten worden. Endstand 37,5 Einheiten (Segment 5 × 12, Teilung 6,5).

**C6.4 GUI-Kosten.** HUD-Knoten **554 → 564** (+10: sechs Segmente, die Hinterlegung der Anzeige, drei Texte; Grenze 1024). Lua-Zeit des HUD je Bild (`racing.hud_cost=1`, Median über fünf 5-s-Fenster; Vorschau-Szenarien, DEBUG-Engine, 1280×720, derselbe Motor, Archive `pkg10-before` / `pkg10-after`, zwei Runden in wechselnder Reihenfolge):

| Szenario | vorher (Runde 1 / 2) | nachher (Runde 1 / 2) |
|---|---|---|
| `race` (keine Boxenecke) | 399,8 / 447,4 µs | 389,3 / 452,6 µs |
| `assist_dry` (Empfehlung mit Kicker und Anzeige) | 343,7 / 341,1 µs | 389,9 / **163,9** µs |
| nur nachher: `assist_requested` / `assist_damage` / `assist_steady_wide` | — | 377,9 / 356,9 / 362,1 µs |

Die beiden Runden desselben Standes weichen bis zu 16 % voneinander ab; **ein** Wert (nachher, `assist_dry`, Runde 2: 163,9 µs) ist unerklärt niedrig und wird nicht gedeutet. Sichtbar ist nur: kein Vorteil oder Nachteil über der Streuung (alle Werte 340–450 µs, wie die 405–414 µs aus Paket 09). Das GUI-Zeichnen der zehn Knoten wurde nicht getrennt gemessen, Bildzeiten wurden **nicht** gemessen (`NOT TESTED`).

**C6.5 Warnungsflut** (`tests/hud_tactics.lua`): eine Straße, die die Mischungsschwelle 19-mal in 240 s kreuzt (Periode ≈ 25 s), ändert die Meldung der Ecke 20-mal: ein Einblenden und ein Ausblenden je Nässephase, nie schneller als die Straße selbst. Zehn Schadensereignisse in einem Bild: höchstens vier in der Warteschlange, danach geleert, höchstens ein Callout.

## C7. Tests (Lua, ohne `./tools/validate`)

| Test | Inhalt | Ergebnis |
|---|---|---|
| `tests/hud_tactics.lua` (neu) | Tastenwort (Belegung, Rückfall, Gamepad), Gummi-Anzeige (Regel, Schwellen, Rundung), jede Meldung des Beraters: `OPTIONAL` + Taste (ohne Pflichtwort), `ADVICE` für `STAY OUT - FINAL LAP`; Schlüssel des Beraters werden aus dem Quelltext gelesen (ein neuer Schlüssel fällt auf), angefordert / Gasse / abgebrochen, Haltezeit, Flackern, 3/5/7/9/11 Runden, Schaden-Callout (Stufen, Ursache, nur eigener Fahrer, Pause, Ziel, Flut), Priorität, COMPACT, Gegner-Callout in Worten, Layout | **PASS**, 162 Prüfungen |
| `tests/ui_text_fit.lua` | jedes Tastenwort (39 Belegungen) in Kicker-Zeile (breitester Fall 263,2 von 266 Einheiten: `OPTIONAL` + `BOTTOM FACE: PIT`) und Hinweis allein (248,8), die Gummi-Zeile neben der Anzeige (217,4 von 222,5, mit 2 % Reserve), Anzeige + Prozent + Schätzung (260,6), jede Schadensursache als Callout-Titel | **PASS**, 1430 Prüfungen |
| `tests/hud_ui.lua`, `hud_detail.lua`, `hud_model.lua`, `hud_map.lua`, `hud_shapes.lua` | unverändert | **PASS**: `hud_ui` 1579, `hud_detail` 23, `hud_model` 192, `hud_map` 129, `hud_shapes` 53 (zusätzlich `ui_layout` 159, `ui_contrast` 58, `ui_accessibility` 22, `ui_motion` 51) |

## C8. Bilder (`screenshots/package-10/`)

| Datei | Zeigt |
|---|---|
| `pit-corner-states-{1280x720,1280x800,1920x1080}.jpg` | die Boxenecke unten rechts (1,5-fach) in acht Zuständen: `requested` (Stopp angefordert, 180 m bis zur Einfahrt), `pick` (Gasse, nächster Satz), `final` (`ADVICE`, letzte Runde), `gamepad` (`LEFT FACE: PIT`), `frost` (die breiteste Meldung), `damage` (Empfehlung nach dem Schaden), `steady` (Ruhezeile 84 %), `steady-wide` (`SPEED 100% / DAMAGED`) |
| `pit-corner-before-after-1280x720.jpg` | dieselbe Szenerie vor und nach der Änderung (`assist_dry`, `assist_snow`): vorher Meldung + Schätzung, nachher Kicker, Taste, Gummi-Anzeige |
| `tyre-damage-callout-{1280x720,1280x800,1920x1080}.jpg` | das ganze Bild: das Callout (`TYRES / WALL HIT / SERIOUS`) oben mittig und die Boxenecke unten rechts gleichzeitig, ohne Überlappung mit den anderen Clustern |

Die Bilder entstanden im Xvfb/Xwayland des Rechners (nicht im Vollbild-Spiel; Software-Rasterizer der Probe), gültig als Layoutbeleg, nicht als Farbbeleg. Vorher-Bilder gibt es nur bei 1280×720 (`NOT TESTED` bei den anderen Größen). Die Szenarien sind synthetische Sitzungen (`hud/preview.lua`) durch das echte Modell und die echten Widgets, keine echten Rennen.
Ein erster Lauf der Aufnahmen entstand bei gesperrtem Bildschirm (der Sperrbildschirm drosselt die verschachtelten Fenster auf 1 Bild/s); das `damage`-Bild dieses Laufs kam deshalb zu spät und wurde bei entsperrtem Bildschirm neu aufgenommen, die anderen sieben sind Zustandsbilder ohne Zeitabhängigkeit.

## C9. Grenzen, offene Entscheidungen, `NOT TESTED`

| Punkt | Stand |
|---|---|
| Echte Boxengasse | der Zustand „angefordert“ und die Gasse sind in der Engine nur über Vorschau-Szenarien gezeigt (die Einfahrt ist dort ein Stand-in `pitlane.entry_node`); ein echtes Rennen mit echtem Boxenstopp (`./tools/defold pit-shots`, Minuten) wurde **nicht** gefahren: `NOT TESTED`. Der Pfad `PIT_REQUESTED` → Berater ist in Lua gegen den echten Berater geprüft |
| Controller | das Wort der Taste ist in Lua (`keys.pit_word`, alle 39 Belegungen in der Breite) und über `racing.hud_input=gamepad` in der Engine (`LEFT FACE: PIT`) gezeigt. Ein echtes Gamepad, die Geräteerkennung `keys.device_kind()` mit echtem Gerät, Steam Deck, TV: `NOT TESTED` |
| Warm-Up / Encore / Legendary | Abschnitt C5 ist eine Rechnung mit der echten Reifenabnutzung auf **synthetischen** Runden und dem echten Berater, kein gefahrenes Rennen (`tests/strategy_races.lua` fährt die zwölf Fahrer und wurde nicht neu ausgeführt) |
| Wetterwechsel | unverändert, kein zusätzliches Callout (T-05); ein echtes Wetterrennen mit der neuen Ecke wurde nicht aufgenommen (`NOT TESTED`) |
| „Low Health“ | das Spiel hat keine Lebenspunkte; geprüft ist der Reifenschaden (Callout, Ecke, Stufen, Lua und Engine) |
| Gegner | Seitenwarnung und Stoppfenster gibt es im Spiel nicht (`NOT IMPLEMENTED`); Rivalitäts-Callout und Gegnerzeile in Worten (Lua). Ein Hinweis „Gegner fährt in die Box“ wäre mit den vorhandenen Ereignissen (`pit_stop_done`) möglich, wurde nicht gebaut (Entscheidung, C9-1) |
| Co-op-HUD | hat kein Reifenpanel und keinen Berater; unverändert, nicht geprüft (`NOT TESTED`) |
| Auflösungen | 1280×720, 1280×800, 1920×1080 (Audit und Bilder); HUD SCALE 100 % und 120 % im Audit; 2560×1600, 90 %, 110 % und `COMPACT` in der Engine: `NOT TESTED` (`COMPACT` in Lua geprüft) |
| Bildzeiten | nicht gemessen (nur die Lua-Zeit, C6.4): `NOT TESTED` |
| Regression | `./tools/validate`, `smoke`, `input-smoke`, `menu-smoke`, `coop-smoke` wurden **auf Anweisung nicht ausgeführt**: `NOT TESTED`. Gelaufen sind die Lua-Tests (C7), `hud-shots` (Fall `tactical`, Builds), `layout-shots` (30 Läufe: zehn Fälle × drei Größen, dazu die Vergleichsfälle `hud_wrongway` und `hud_callouts` bei 1280×800) |

**Entscheidungen des Auftraggebers (keine freigabepflichtigen Diffs):**
(1) **C9-1** Soll ein Hinweis auf Gegner in der Boxengasse kommen (`<NAME> PITS`)? Die Daten gibt es; bei zwölf Fahrern und bis zu 13 Stopps je Rennen wäre es ohne Filter (nur der Nachbar vor/hinter dir) eine Meldungsflut. Nicht gebaut.
(2) **C9-2** Hinterlegung der Ruhezeile (ohne Band; bernsteinfarbene Schrift über hellem Boden maß 3,0–3,8:1, Schätzung, nicht belastbar): **entschieden (ja) und umgesetzt**, siehe C10.
(3) **C9-3** Soll der Schaden-Callout auch Treffer unter DAMAGED melden? Dort zeigt die Ecke nichts und die Wirkung ist klein (etwa 4 % Grip bei 0,18); bewusst still.
(4) **C9-4** Die Kicker-Zeile macht die Boxenecke 20 Einheiten höher (Extent `BR` 144 → 168), solange eine Empfehlung oder Anforderung steht; die Karte (`MM`) bleibt in allen HUD-Größen frei (`tests/hud_tactics.lua`, `hud_ui.lua`): **vom Auftraggeber bestätigt**, keine Änderung.

`game.project`, App-Manifest: **unverändert**, **keine genehmigungspflichtigen Diffs**.

## C10. Nachtrag: Entscheidungen des Auftraggebers (2026-11-15)

| Punkt | Entscheidung | Umsetzung |
|---|---|---|
| C9-2 Hinterlegung der Ruhezeile | **ja** | Commit `(4/5)`: die Ruhezeile (Anzeige + `SPEED 84%`) steht auf einer einzeiligen dunklen Hinterlegung (`layout.PIT_ROW_BAND`: 28 Einheiten hoch, Deckkraft 0,62, 8 Einheiten links der Anzeige bis 16 rechts der Textkante, Form wie das Band der Empfehlung); sie wächst mit der Textbreite (`w_pit.lua`), die Pille der Anzeige entfällt dort. Die breiteste Ruhezeile (`FROST 100% / DAMAGED`) endet bei −269 Einheiten, im Extent −280 (`tests/ui_text_fit.lua`, 1432 Prüfungen) |
| C9-4 Boxenecke 20 Einheiten höher | **ja** | keine Änderung |
| C9-1 Gegner-Hinweis, C9-3 Schaden unter DAMAGED | offen | unverändert (nicht gebaut / still) |

Messung nach der Änderung (Engine, `layout-shots --cases hud_pit_steady,hud_pit_steady_wide`, 1280×720, 1280×800, 1920×1080): 0 abgeschnitten, 0 am Rand, 0 Überlappungen, **0 markierte Texte** (vorher markiert: `SPEED 100% / DAMAGED` 3,03 bei 1280×800 und 3,79 bei 1920×1080; die Schätzung über dem Bild bleibt unzuverlässig, hier zählt nur, dass die Schrift nun auf einer eigenen Fläche steht).
`hud-shots --cases live` (echtes Rennen) **PASS**, HUD-Knoten weiter 564, kein Skriptfehler. Bilder `pit-corner-states-*.jpg` (Kacheln `steady`, `steady-wide`) sind neu aufgenommen. Die Lua-Kosten (C6.4) wurden **nicht** neu gemessen (die Hinterlegung ist ein vorhandener Knoten, der nur eingeblendet wird: kein neuer Knoten).

