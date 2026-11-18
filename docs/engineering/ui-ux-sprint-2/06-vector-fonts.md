# 06 — Defold 1.14.1 Runtime Vector Fonts

Stand: 2026-11-16 (Umsetzungspaket 18). Teil A ist der Pilot aus Sprint 2 (Paket 4, Stand 2026-11-12) mit den Korrekturen, die Paket 18 nötig machte. Teil B ist die neue, isolierte Messung.

**Ergebnis in einem Satz:** Vector Fonts sind in Defold 1.14.1 messbar genauer als die ausgelieferten SDF-Schriften (50–76 % weniger Abweichung von einer FreeType-Referenz), aber an der Pilotkomponente (große Platzziffer) ist der Unterschied nicht sichtbar, die Variante mit Outline erzeugt schwache Streupixel, die Layout-Metrik-API liefert ohne Zusatzwissen falsche Breiten, es gibt keinen Fallback und die Integration bräuchte einen Umbau der Textknoten-Erzeugung. **Nicht empfohlen. Der Pilot wurde zurückgebaut.** `game.project` und App-Manifest sind unverändert; der Rückbau brauchte keine Freigabe.

---

# Teil A — Pilot aus Sprint 2 (Paket 4) und was daran korrigiert wurde

Der Pilot (Commit `0cebd23`) zeichnete Platzziffer und Ordinal des Renn-HUD mit einer statischen Vector-Schrift (`hud_display_vector.font`, Lato-BlackItalic 56, nur ` 0123456789STNDRH`), per Entwicklerschalter `racing.hud_vector_font=1`, standardmäßig aus. Er brauchte eine dritte Schrift in `hud.gui` und einen deaktivierten Template-Knoten `tpl_display_vec` (die Größe eines Vector-Textes kommt aus der Knoteneigenschaft *Font Size*, nicht aus der `.font`).

Drei Aussagen des damaligen Dokuments hielten der neuen Messung nicht stand:

| Alte Aussage | Befund in Paket 18 |
|---|---|
| „Glyph-Banks 447 KB (SDF) gegen 114 KB (Vector)" | **Vertauscht.** Die ausgelieferten SDF-Banks sind 114 217 B (37 600 + 76 617, im Spielbuild `build/default/_generated_Lato-*.glyph_bankc` nachprüfbar). Vector mit Outline-Daten ist 446 877 B, ohne Effekt-Daten 197 968 B. Die Zuordnung stammte aus den Hashnamen der Review-Probe. Korrigiert in `defold-1.14.1/03-feature-review.md` (D4), `07-memory-analysis.md`, `09-open-issues.md`, `11-final-report.md` und `blender-5.3/resource-profiling.md`. |
| „Ordinal sitzt korrekt, weil `view.text_width` dieselbe Metrik-API nutzt" | Nur **zufällig** richtig: die Pilotschrift trägt Outline-Daten und `size: 56`. Ohne Effekt-Daten liefert dieselbe API 0,286 der Breite (siehe B4.4). |
| „Kantengradient +30 %" als Schärfemaß | Ein Gradient hängt am Hintergrund; ersetzt durch den Vergleich mit einer FreeType-Referenz (B3). Die Richtung (Vector schärfer) bleibt, die Größe nicht. |

---

# Teil B — Paket 18: isolierter Qualitäts- und Performance-Pilot

## B1. Befund vor Änderung

* Ein Pilot war schon integriert (Teil A) und aus. Sein A/B-Vergleich war nicht pixelgleich (Rennposition und 3D-Hintergrund unterschieden sich), eine Breitenabweichung wurde nicht gemessen, Glyphenabdeckung, Umbruch, lange Namen, Kontrast und Speicher waren nicht oder nur aus der Review-Probe belegt, Frametime lag im Rauschen.
* `game.project` setzt weder `[shader] exclude_gles_sm100` noch `[font]`; das App-Manifest ist `/game/render/desktop.appmanifest` (Vulkan + OpenGL auf Linux/Windows, Metal auf macOS).
* Der Auftrag verlangt: einen isolierten Text-Pilot, A/B bei gleichen Größen, Texten und Auflösungen, nur bei nachweisbarem Mehrwert und ohne globale Konfigurationsänderung behalten, sonst zurückbauen.

## B2. Technische Voraussetzungen (geprüft)

| Frage | Befund | Quelle / Status |
|---|---|---|
| Braucht *Static* Vector eine `game.project`- oder Manifest-Änderung? | **Nein.** `exclude_gles_sm100` hat in Bob 1.14.1 den Default `1` (GLES 2 ausgeschlossen); die Static-Läufe dieses Pakets liefen mit dem unveränderten Manifest des Spiels (kopiert ins Probeprojekt) auf Vulkan, OpenGL (radeonsi) und Software-GL (llvmpipe) ohne Fehler. | `unzip -p .cache/defold/bob.jar com/dynamo/bob/meta.properties` — **VERIFIED**; Läufe — **RAN** |
| Braucht *Dynamic* (Glyphen zur Laufzeit) eine Änderung? | **Ja, am App-Manifest:** Option „Use full text layout system", dazu `Glyph Generation = Dynamic` je Font-Ressource. Der YAML-Schlüssel ist im Handbuch **nicht dokumentiert**; ein exakter Diff lässt sich ohne den Manifest-Editor nicht belegen und wurde **nicht erfunden**. Dynamic wurde nicht gebaut und nicht getestet. | Handbuch *Font* und *App manifest* (abgerufen 2026-11-16) — **DOCUMENTED**; Test — **NOT TESTED** |
| Full Text Layout (Shaping, RTL) | Nur mit dem Manifest-Schalter; das Spiel ist englisch und braucht es nicht. | **DOCUMENTED**, **NOT TESTED** |
| Größe | Eigenschaft *Font Size* des Knotens. In dieser Engine fehlen `gui.set_font_size` und `gui.get_font_size` (zur Laufzeit abgefragt). Dynamisch erzeugte Knoten (`gui.new_text_node`) können die Größe nicht setzen; es braucht einen Template-Knoten je Schrift und GUI-Szene, den man klont und über die Skalierung vergrößert. | API-Abfrage in `probe.gui_script` (`PROBE_API`) — **RAN** |
| Outline und Schatten | Bleiben Bitmap-Daten (SDF-Bitmap, „Outline/Shadow Bitmap Size" ersetzt `size`). Nur mit Alpha 0 entfallen sie. | Handbuch — **DOCUMENTED**; Wirkung gemessen in B4.6/B4.7 |
| Fallback | **Keiner.** Vector braucht `RGBA16F` und `R32UI`; es gibt keinen automatischen Rückfall auf SDF. Auf Hardware ohne diese Formate fehlt der Text. | Handbuch — **DOCUMENTED**. Hardware ohne diese Formate stand nicht zur Verfügung: **NOT TESTED** |
| `font.prewarm_text` | Vorhanden (nur für Dynamic sinnvoll). | `PROBE_API` — **RAN** |

## B3. Messaufbau

Alles liegt in `benchmarks/ui-vector-fonts/` (nicht Teil des Spiels, nichts davon wird ausgeliefert). `vector_font_ab.py` erzeugt je Schrift-Familie ein eigenes Defold-Projekt unter `build/vector-font-ab/<familie>/` aus **Kopien** der ausgelieferten Schriften (`game/ui/fonts`), baut es mit dem gepinnten `bob.jar` und startet es mit der Debug-Engine des Spiels (Vulkan wie im Spiel, OpenGL als zweiter Adapter).

| Familie | Inhalt |
|---|---|
| `sdf` | Die ausgelieferten Dateien `hud_label.font` (Lato-Bold 22) und `hud_display.font` (Lato-BlackItalic 56), Distance Field. **Variante A.** |
| `vec` | Dieselben TTFs und Zeichensätze als Static Vector **ohne** Effekt-Daten (Outline/Schatten-Alpha 0). |
| `vecfx` | Wie `vec` mit den Outline-Werten des Spiels (Alpha 0,85 / 0,9, Breite 2 / 3), also was der Sprint-2-Pilot trug. **Variante B** für alles, was Outline braucht (das HUD zeichnet fast jeden Text mit Outline). |

* **Gleiche Größen:** Rendergröße in Canvas-Einheiten wie im Spiel (`view.lua`: Skalierung `Größe / 22` bzw. `Größe / 56`); Label 18, 22, 24, 30, Display 36, 44, 56, 80, 112 (die Platzziffer ist 56 × 2,0 = 112). Vector setzt *Font Size* = Basisgröße und skaliert genauso.
* **Gleiche Auflösungen:** 1280×800 und 1280×720 (Canvas-Skalierung 1,0; im Pixelraster identisch, trotzdem beide gelaufen) und 1920×1080 (Skalierung 1,5). Bei einem größeren Fenster skaliert die Engine einen FIT-Canvas nicht mit, wenn `display.width` überschrieben wird; das Skript setzt deshalb die Skalierung, die der FIT-Wurzelknoten im Spiel hätte (`probe.canvas_scale`). Vier weiße Kalibriermarker bestimmen je Bild die Pixel-Abbildung (Fehler < 1,5 px, alle Läufe gültig).
* **Flacher Hintergrund:** weiß auf Schwarz für die Einzelglyphen, grau (`.42 .44 .48`) für die HUD-Komposition, dunkelblau für Zeichenketten. Dadurch ist ein Pixelvergleich A/B gültig (kein 3D-Hintergrund).
* **Referenz statt Gradient:** Jeder Einzelglyph (H R g 8 4 e: gerade Stämme, Ecken, Kurven, Unterlänge) wird mit FreeType (Pillow, 8× Supersampling, exakte Flächenabdeckung) in derselben Pixelgröße gerendert und per Schwerpunkt plus ±¼-px-Suche an das Bild ausgerichtet (gleiche Suche für beide Varianten). Kennzahl `err` = Σ|gemessen − Referenz| / Tintenfläche der Referenz (kleiner ist besser).
* **Rechner/Bedingungen:** Radeon 890M, nested Xwayland; vor jedem Lauf und nach jedem Lauf Prüfung von `card1-eDP-1/dpms` und `kscreenlocker_greet` (gesperrter Bildschirm drosselt auf 1 fps und macht Zeitmessungen ungültig); ein Lauf mit schlechter Probe wird wiederholt. Alle 51 Bildläufe (Fidelity, HUD, Zeichenketten, Wrap, OpenGL) haben `display_ok_after` wahr gespeichert; in allen Läufen aller Dateien (auch Kosten und Speicher) Exit 0 und kein `ERROR`/`WARNING`-Eintrag im Engine-Log. Bei den Kosten-Läufen wird ein Lauf mit schlechter Probe wiederholt, das Flag selbst ist dort nicht gespeichert.
* **Selbsttest:** `vector_font_ab.py selftest` (12 Prüfungen der Messfunktionen gegen synthetische Daten, PASS).

## B4. Ergebnisse

Alle Tabellen stehen vollständig in `artifacts/vector-fonts/summary.md`; Rohdaten als JSON daneben.

### B4.1 Gerenderte Pixelhöhe

Die Kappenhöhe von `H` stimmt in beiden Varianten mit der Referenz überein; größte Abweichung SDF 2 px (Ziffer `4` bei Label 22 und 1280: 15 gegen 17 px), Vector 1 px. Das nominelle `size` ist die Em-Höhe in Pixeln (Kappenhöhe 13 px bei 18 px, 81 px bei 112 px). Beispiel 1920×1080, Display 112 Einheiten = 168 px: 122 / 123 / 123 px (SDF / Vector / Referenz).

### B4.2 Schärfe

Mittlere Abweichung von der FreeType-Referenz (Mittel über sechs Glyphen und alle Größen der Rolle):

| Fenster | Rolle | `err` SDF | `err` Vector | relativer Gewinn |
|---|---|---:|---:|---:|
| 1280×800 / 1280×720 | Label (18–30) | 12,8 % | 6,3 % | 50,6 % |
| 1280×800 / 1280×720 | Display (36–112) | 3,9 % | 1,5 % | 60,0 % |
| 1920×1080 | Label (27–45 px) | 8,2 % | 3,9 % | 51,9 % |
| 1920×1080 | Display (54–168 px) | 2,6 % | 0,9 % | 64,1 % |

An der Pilotkomponente (Display 112 Einheiten): **2,0 % → 0,9 %** bei 1280, **1,5 % → 0,4 %** bei 1920. Die Kantenbreite (10–90 %) am `H`-Stamm ist bei SDF **in jeder Größe 1,6–1,7 px** (die Glättungsbreite ist fest), bei Vector folgt sie der Referenz (0,9–1,6 px, Referenz 1,0–1,6 px). Vector ist also in allen Größen messbar genauer; der absolute Fehler von SDF ist bei großen Ziffern aber klein (≤ 2,0 %, entspricht rund 0,3 px Kantenversatz).

Im HUD-Vergleich (Komposition aus Ziffer, dreifacher Extrusion, Schlagschatten, Outline, B4.6) weichen SDF und Vector+Outline im Mittel um **2,2 %** (1280) und **1,4 %** (1920) der Helligkeit auf den Tintenpixeln ab; 11,3 % bzw. 6,9 % der Tintenpixel liegen über 16/255 auseinander (Randpixel). `vec` ohne Effekte ist für die HUD-Komposition nicht vergleichbar, weil es keine Outline zeichnet.

### B4.3 Kontrast

Spitzenabdeckung im Stamm (Kontrast der Schriftfarbe gegen den Hintergrund): Vector überall 1,000 (21:1 auf Schwarz). SDF: Mittel 0,997, Minimum **0,969** (19,6:1) bei Label 18 (`g`, 1280), sonst 1,000. Die Token-Kontraste (`tests/ui_contrast.lua`) sind farbbasiert und von der Schrift unabhängig; sie sind unverändert. Kein Kontrastvorteil, der eine Rolle spielt.

### B4.4 Umbruch und Layout

* **Gerendert:** 29 Zeichenketten (12 Fahrernamen, 5 Strecken, HUD-Zeile, Sonderzeichen, Fremdzeichen, ein 45-Zeichen-Name) und 4 Absätze mit `line_break` in drei Breiten plus ein Display-Absatz, in drei Fenstern. Tintenbreite SDF gegen Vector: **≤ 1 Canvas-Einheit** Abweichung (1280) bzw. ≤ 0,67 (1920), linke Kante gleich, **Zeilenumbrüche identisch** (z. B. 4 Absätze: 255/377/524/492 Einheiten Tintenbreite in beiden). Bilder: `strings__*__sdf-left_vecfx-right.png`, `wrap__*__sdf-left_vecfx-right.png`.
* **Befund (neu): `resource.get_text_metrics`, der Aufruf hinter `view.text_width` und damit hinter `ui.width`, Namens-Fitting und Textkürzung, folgt bei Vector-Fonts dem Feld `size` der `.font`, nicht der Knoten-*Font Size*.** Ohne Outline/Schatten fällt es auf 16 zurück:

| Text | SDF | Vector ohne Effekte | Verhältnis | Vector + Outline (`size` = Knotengröße) |
|---|---:|---:|---:|---:|
| Mika Blaze (Label) | 107,00 | 77,82 | 0,727 (= 16/22) | 107,00 (1,000) |
| Maximilian Featherstonehaugh-Cholmondeley III | 476,57 | 346,60 | 0,727 | 476,57 (1,000) |
| CATHEDRAL CIRCUIT (Display) | 534,21 | 152,63 | 0,286 (= 16/56) | 534,21 (1,000) |

Das gerenderte Bild ist davon nicht betroffen (die Knotengröße bestimmt das Bild), aber jeder Code, der Breiten über die Font-Ressource misst, rechnet falsch, sobald `size` und Knoten-*Font Size* nicht übereinstimmen oder keine Effekt-Daten existieren. `gui.get_text_metrics_from_node` und `gui.get_text_metrics` gibt es in dieser Engine nicht (`PROBE_API`), eine knotengenaue Messung steht also nicht zur Verfügung.

### B4.5 Glyphenabdeckung, Zeichensätze, lange Namen

* Die ausgelieferten Texte enthalten außerhalb ASCII nur `×` (U+00D7), `—` (U+2014) und `•` (U+2022); alle sind in beiden gebackenen Zeichensätzen (Label 107, Display 101 Zeichen) und in den TTFs (2164 Glyphen) vorhanden; Fahrer- und Streckennamen sind reines ASCII (längster Name `Cathedral Circuit`). `coverage.json`.
* Ein Static-Vector-Font braucht dieselbe Zeichenliste wie das SDF-Gegenstück, sonst fehlen Zeichen. Der Pilot-Zeichensatz (` 0123456789STNDRH`) deckt Platzziffer und Ordinal.
* Nicht gebackene Zeichen (Stresstext `Łukasz Żółć Ñandú Åsa Müller Straße`): **beide** Varianten zeichnen den Platzhalter `~`, nur `Ł` ist gebacken. Das Verhalten ist identisch; eine Spracherweiterung bräuchte bei beiden eine neue Zeichenliste, bei Vector alternativ Dynamic (B6).
* Lange Namen: `Maximilian Featherstonehaugh-Cholmondeley III` (45 Zeichen) bricht nicht und ist in beiden gleich breit (gerendert, siehe oben); die Kürzungslogik des HUD (`maxw`) wäre bei Vector von der Metrik-Falle in B4.4 betroffen.

### B4.6 Neuer Befund: Streupixel bei Vector + Outline

Im HUD-Vergleich liegen im Vector+Outline-Bild Pixel, die **mehr als 4 px von jeder Glyphe, Outline, Extrusion und jedem Schlagschatten entfernt** vom Hintergrund abweichen; im SDF-Bild und im Vector-Bild ohne Effekte gibt es **keine**:

| Lauf | SDF | Vector ohne Effekte | Vector + Outline |
|---|---|---|---|
| Vulkan 1280×800 / 1280×720 | 0 | 0 | **189 px, max 15,4/255** |
| Vulkan 1920×1080 | 0 | 0 | **612 px, max 17,4/255** |
| OpenGL radeonsi 1280×800 | 0 | 0 | 189 px, max 15,4/255 |
| OpenGL llvmpipe (Software) 1280×800 | 0 | 0 | 165 px, max 19,4/255 |

Es sind schwache rechteckige Linien um die Glyphen-/Layer-Rechtecke (im ×14-Kontrastbild `halo-contrast-x14__hud-ordinal-th__1280x800.png` sichtbar, bei 5–6× Zoom `zoom__hud-numeral-4th__1280x800.png` am Ordinal „TH" gerade erkennbar). Sie treten auf allen drei Adaptern gleich auf, sind also kein Treiberproblem der Radeon, sondern ein Merkmal der Vector+Outline-Darstellung dieser Engine. Die Ursache wurde nicht untersucht und kein Defold-Fehlerbericht erstellt. Bei 1:1 ist die Abweichung ≈ 6–7 % der Helligkeit auf wenigen Pixeln; sie spricht nicht für den Wechsel, weil das HUD fast jeden Text mit Outline zeichnet.

### B4.7 Atlas- und Speicherbedarf

Isolierte Probe, beide Rollen, voller Zeichensatz (Label 107, Display 101 Zeichen), idle, 4,5 s nach Start, je 3 Läufe in wechselnder Reihenfolge:

| Familie | Glyph-Banks | `game.arcd` der Probe | RSS | PSS | GPU-VRAM (DRM) | GPU-GTT |
|---|---:|---:|---:|---:|---:|---:|
| `sdf` | 114 217 B | 173 577 B | 111,7 MB | 70,0 MB | 26,7 MB | 5,5 MB |
| `vec` | 197 968 B | 226 841 B | 112,1 MB (+0,4) | 70,5 MB | 27,5 MB (+0,8) | 6,2 MB |
| `vecfx` | 446 877 B | 475 925 B | 119,5 MB (**+7,8**) | 77,9 MB | 32,6 MB (**+5,9**) | 6,2 MB |

Vector ist **größer**, nicht kleiner; mit Outline-Daten rund 4× so groß wie SDF (die Effekt-Bitmaps). Der Sprint-2-Pilot selbst war klein, weil er nur 17 Zeichen trug (Glyph-Bank 51 599 B, `game.arcd` Debug +89 516 B); ein Ersatz der beiden SDF-Schriften wäre es nicht. RSS, PSS, VRAM und GTT sind verschiedene Sichten auf denselben Speicher und werden nicht addiert.

### B4.8 Renderkosten, Frametime, Draw Calls

Kostenszene: 160 Label-Knoten und 40 Display-Knoten (≈ 9 700 Zeichen), vsync aus, 240 Aufwärmbilder, dann 1500 Bilder je Lauf. Die Szene ist **CPU-gebunden** (CPU-ms je Bild ≈ Bildzeit, 4–5 ms); der GPU-Anteil ist nicht getrennt gemessen. Gepaarter Vergleich der fairen Paarung `sdf` gegen `vecfx` (benachbarte Läufe, wechselnde Reihenfolge, t-Intervall 95 %):

| Fenster | Text wechselt je Bild | Paare | Mittelwert SDF | Mittelwert Vector+Outline | Differenz (Vector − SDF) | 95 %-Intervall | Urteil |
|---|---|---:|---:|---:|---:|---|---|
| 1280×800 | 60 Label + 15 Display | 10 | 4,968 ms | 4,812 ms | −0,156 ms | −0,609 … +0,296 | kein Unterschied nachweisbar |
| 1280×800 | statisch | 8 | 4,570 ms | 3,999 ms | −0,571 ms | −1,252 … +0,109 | kein Unterschied nachweisbar |
| 1920×1080 | 60 Label + 15 Display | 5 | 5,294 ms | 4,696 ms | −0,598 ms | −1,554 … +0,358 | kein Unterschied nachweisbar |

Es wird **weder ein Vorteil noch ein Nachteil** behauptet; die Streuung zwischen Läufen (σ 0,3–0,6 ms) ist größer als jeder Effekt. Die `vec`-Familie ohne Effekte lief schneller (−20 … −28 % im ersten Durchgang, `cost_first_pass_all_families_unfair_vec.json`), aber sie zeichnet keine Outline und ist deshalb **kein fairer Vergleich**; der Durchgang bleibt als Rohdaten, wird aber nicht ausgewertet. Während des 1280×800-Laufs mit 10 Wiederholungen lief kurzzeitig ein Auswertungsskript (eine Sekunde Python), das höchstens einen Lauf gestört hat.

Draw Calls (Overlay der Engine, **von Hand aus den Bildern abgelesen**, keine Repository-Messung; das Overlay zählt konstant mit): HUD-Szene 5 / 5 / 5, Zeichenketten 5 / 5 / 5, Kostenszene 4 / 5 / 4 (SDF / `vec` / `vecfx`); die Zeichenzahl der Engine ist bei SDF und `vecfx` gleich (1995, 2162/2164, 9693). Kein Draw-Call-Unterschied in der fairen Paarung. `drawcalls_read_by_eye.json`, Bilder `drawcalls__*.png`.

### B4.9 OpenGL und Plattform

Vulkan, OpenGL auf der Radeon (radeonsi) und OpenGL in Software (llvmpipe, nur ein Datenpunkt, keine repräsentative GPU) laufen mit allen drei Familien ohne Fehler; SDF-gegen-Vector-Abweichung auf OpenGL gleich wie auf Vulkan (11,3 % der Tintenpixel > 16/255). **Nicht getestet:** Windows, macOS/Metal, Hardware ohne `RGBA16F`/`R32UI`, Steam Deck (kein Steam-Deck-Preset in diesem Sprint).

## B5. Kriterien und Entscheidung

Die Kriterien stehen hier, bevor die Entscheidung gefällt wurde (sie wurden nach der ersten Messrunde, vor der Auswertung der Streupixel und Kosten festgelegt):

| # | Kriterium für „nachweisbarer Mehrwert" an der Pilotkomponente | Ergebnis |
|---|---|---|
| K1 | Sichtbarer Qualitätsvorteil bei den echten Größen, ohne neue Artefakte | **nicht erfüllt.** Rechnerisch ja (−55 … −76 % Abweichung bei 112 Einheiten), absolut aber ≤ 2,0 % bzw. ≈ 0,3 px, bei 1:1 nicht erkennbar; dazu neue Streupixel (B4.6) |
| K2 | Keine messbare Verschlechterung der Frametime; Speicherzuwachs verhältnismäßig | Frametime **erfüllt** (nicht unterscheidbar); Speicher nur für den Pilot klein (51 KB Bank), für einen echten Ersatz +7,8 MB RSS / +5,9 MB VRAM — **teilweise** |
| K3 | Keine Änderung an `game.project` oder App-Manifest | Static **erfüllt**; Dynamic **nicht** (Manifest-Änderung nötig, Diff nicht belegbar) |
| K4 | Ein geprüfter Fallback für Hardware ohne `RGBA16F`/`R32UI` | **nicht erfüllt** (keiner vorhanden, keine Testhardware) |
| K5 | Integrationsaufwand ohne Umbau der Textknoten-Erzeugung | **nicht erfüllt.** Kein Lua-Setter für die Größe; die gesamte Menü- und HUD-Oberfläche erzeugt Text mit `gui.new_text_node`; Metrik-Falle (B4.4) |

**Entscheidung: nicht empfohlen. Der Pilot wird zurückgebaut** (Auftrag Schritt 7). Der Qualitätsgewinn ist dort am größten, wo der Pilot nicht liegt: bei **kleinem Text** (Label 18–30 Einheiten: −51 % Abweichung, SDF-Kanten konstant 1,6 px weich). Das wäre ein eigener Auftrag und bräuchte vorher: (1) einen belegten Fallback oder eine zugesicherte Mindest-Hardware, (2) Klärung der Streupixel bei Outline (Ursache, ggf. Defold-Meldung), (3) eine verlässliche Breitenmessung (`size` der `.font` gleich Knoten-*Font Size*, Test), (4) einen Plan für die Template-Knoten oder die Textknoten-Fabrik der Oberfläche.

## B6. Genehmigungspflichtige Diffs

**Keine angefragt, keine erzeugt.** Static Vector braucht keine; Dynamic Glyph Generation und Full Text Layout bräuchten eine Änderung am App-Manifest (`/game/render/desktop.appmanifest`) und einen neu gebauten Extender-Engine. Weil der YAML-Schlüssel nicht dokumentiert ist, kann dazu kein exakter Diff angegeben werden; er müsste im Defold-Editor erzeugt werden. Risiko: globale Engine-Änderung (Layout-Bibliotheken HarfBuzz, SheenBidi, libunibreak, SkriBidi laut Handbuch), nicht getestet. Alternative ohne Manifest: Static mit Zeichenliste je Sprache. Auf Freigabe wartet nichts.

## B7. Rückbau des Pilots

Spiel-Dateien (Revert von `0cebd23`, ein Konflikt von Hand gelöst: die spätere Zeile `layout.scale("value")` aus Paket 3 blieb): `game/ui/fonts/hud_display_vector.font` gelöscht; `game/ui/hud.gui` (Font `display_vec` und Template-Knoten `tpl_display_vec`); `game/ui/hud/ui.lua` (`M.sdf_name`, `M.vector_template`, Klon-Zweig); `game/ui/hud/w_position.lua` (Schalter `racing.hud_vector_font`). Werkzeuge: Perf-Gruppe `AV` in `tools/dev_lib/perf_groups.py`, Kommentarbeispiel in `tools/validation/engine_args.py`. Das ausgelieferte Bild ändert sich nicht (der Pilot war aus). Das Archiv verliert die dritte Schrift (Glyph-Bank 51 599 B und `.fontc` 689 B; der Gesamtzuwachs im Debug-Archiv war am 2026-11-12 mit +89 516 B gemessen worden, eine Archivgröße vor/nach dem Rückbau wurde **nicht** neu gemessen). Nach dem Rückbau: `./tools/defold build` Exit 0 ohne Fehlerzeile, `game.dmanifest` enthält keinen Verweis mehr auf `hud_display_vector`. Der Messaufbau bleibt als isoliertes Werkzeug in `benchmarks/ui-vector-fonts/`.

## B8. Reproduktion

```
python3 benchmarks/ui-vector-fonts/vector_font_ab.py selftest
python3 benchmarks/ui-vector-fonts/vector_font_ab.py coverage          # reine Dateianalyse
python3 benchmarks/ui-vector-fonts/vector_font_ab.py fidelity          # 18 Läufe, danach --reanalyse ohne Engine möglich
python3 benchmarks/ui-vector-fonts/vector_font_ab.py hud | strings | wrap | drawcalls | opengl | memory
python3 benchmarks/ui-vector-fonts/vector_font_ab.py layout            # aus den Bildern von strings und wrap
python3 benchmarks/ui-vector-fonts/vector_font_ab.py cost --sizes 1280x800 --reps 10 --families sdf vecfx --changing 60
python3 benchmarks/ui-vector-fonts/summarize.py                        # schreibt artifacts/vector-fonts/summary.md
```

Die Läufe öffnen kurz verschachtelte Xwayland-Fenster auf dem Desktop (1920×1080 überragt das 2560×1600-Panel bei 1,5× Skalierung) und sind für den gesperrten Bildschirm geschützt. `--shots` und `--out` verlegen die Ausgabe.

## B9. Belege

Messdaten: `artifacts/vector-fonts/` (`fidelity.json`, `hud.json`, `strings.json`, `wrap.json`, `layout.json`, `memory.json`, `opengl.json`, `coverage.json`, `cost_c60_sdf-vecfx_1280x800.json`, `cost_c0_sdf-vecfx_1280x800.json`, `cost_c60_sdf-vecfx_1920x1080.json`, `cost_first_pass_all_families_unfair_vec.json`, `drawcalls_read_by_eye.json`, `summary.md`). Bilder: `screenshots/package-18/` (`fid__<Fenster>__<Szene>__<Familie>.png`, `hud__*__sdf-left_vecfx-right.png`, `zoom__*.png`, `halo-contrast-x14__*.png`, `drawcalls__*.png`, `hud_opengl_*.png`).

## B10. Nicht getestet / Grenzen

`NOT TESTED`: Dynamic Glyph Generation, Full Text Layout, RTL, CJK/Emoji-Fallback; Hardware ohne `RGBA16F`/`R32UI`; Windows, macOS/Metal, Steam Deck, echte Controller-Geräte; Vector im echten Renn-HUD nach dem Rückbau (nicht nötig, der Pilot war aus); ein Vector-Font im **Label** der Spielszene mit echtem 3D-Hintergrund; die Ursache der Streupixel; GPU-Anteil der Renderkosten getrennt von der CPU; Draw Calls in 1280×720/1920×1080 (nur 1280×800, von Hand abgelesen). `./tools/validate`, `smoke`, `input-smoke`, `coop-smoke` und Semgrep wurden auf Anweisung nicht ausgeführt; geprüft wurden der Spielbuild und die HUD-/UI-Lua-Module einzeln (siehe 12-rollback.md, Paket 18).
