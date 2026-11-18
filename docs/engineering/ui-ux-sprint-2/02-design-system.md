# 02 — Designsystem

Dieses Dokument hat drei Teile. **Teil A** ist der Stand aus Sprint 2 (unverändert, Ausgangspunkt `406a0d0`). **Teil C** gehört zu **Umsetzungspaket 03** (Layout, Safe Areas, Basis-Typografie; ganz unten). **Teil B** gehört zu **Umsetzungspaket 01** (Tokens und wiederverwendbare UI-Bausteine; Branch
`ui-ux-sprint-2-package-01-design-tokens`, Ausgangspunkt `main @ 24b4d30`). Beide Teile gehen von demselben Grundsatz aus: das Designsystem von Riff Racers existiert, es wird nicht neu erfunden.
Die Referenz für Typo-Skala, Anzeige und Bewegung bleibt [ui-design-system.md](../../ui-design-system.md), für Module und Knotenbudgets [ui-architecture.md](../../ui-architecture.md).

# Teil A — Sprint 2 (Stand `406a0d0`, unverändert)

Das Designsystem von Riff Racers existiert bereits und wird in diesem Sprint **nicht neu erfunden**, sondern geprüft, an zwei Stellen verschärft und mit Tests abgesichert.
Die Referenz bleibt [ui-design-system.md](../../ui-design-system.md) (Typo-Skala, Anzeige, Bewegung) und [ui-architecture.md](../../ui-architecture.md) (Module, Knotenbudgets).

## 1. Bestand (geprüft)

| Baustein | Ort | Zustand |
|---|---|---|
| Design-Tokens (Marke, Text, Fläche, Aktion, Typo, Raster, Bewegung) | `game/ui/common/tokens.lua` (reine Daten) | zentral; von HUD (`hud/tokens.lua`), Setup (`setup/tokens.lua`) und Shell genutzt |
| Weltabhängige Dekoration | `game/content/ui_themes.lua`, `common/theme.lua`, `theme_color.lua` | nur Dekoration; Fokus, Status, Aktion, Layout, Eingabe und Timing sind nicht themebar |
| Buttons | `common/buttons.lua` → `view.button` / `button_style.lua`; Setup-Skin `setup/skin.lua`; Ergebnis-Aktionsleiste | funktionieren einheitlich in Fokus (55 ms), Deaktiviert (fokussierbar, ohne Befehl), Rückmeldung (120 ms Marker) |
| Fokus | `common/navigation.lua`, `view.focus`, Marker/Balken/Unterstreichung | nie nur Farbe; „Starker UI-Fokus" erhöht den Kontrast zusätzlich |
| Dialoge | `common/dialog.lua`, `settings/dialogs.lua` | „NO" ist Standard; B/Esc/Start = NO |
| Bewegung | `common/motion.lua`, `transition.lua`, `calm.lua` | reine Funktionen einer Uhr, keine Timer/Tweens; Reduzierte Bewegung ersetzt Gleiten/Federn durch 80-ms-Überblendung |
| Tastenglyphen | `common/glyphs.lua` | positionsgezeichnete Flächentasten, Bumper/Trigger als Wörter; keine Controller-Familien-Erkennung, daher keine falschen herstellerspezifischen Beschriftungen |
| Panels/Glow/Icons | `setup/skin.lua`, `surface.lua`, `glow.lua`, `icons.lua` | prozedural, ohne zusätzliche Texturen |
| Bühnensprache (Hub, Fahrerwahl, Finish, Finale) | `ui/stage/*`, `championship/*` | 3D-Bühne trägt das Bild, GUI nur linke Textspalte + Plaketten + ein Primärbutton |

## 2. Änderungen in diesem Sprint

| Änderung | Datei | Begründung / Beleg |
|---|---|---|
| `text.disabled` von (125,138,163) auf **(146,158,184)** | `common/tokens.lua` | 3,61:1 → **4,66:1** auf `raised`, 4,46:1 → 5,77:1 auf `panel` (WCAG 4,5:1). Gesperrte Strecken tragen Erklärtext, der lesbar bleiben muss. Rangfolge primär > sekundär > deaktiviert bleibt (Test). |
| **WCAG-Kontrasttest** | `tests/ui_contrast.lua` (in `./tools/validate` verdrahtet) | 57 Prüfungen: alle Text-/Aktionsrollen der Core-Tokens gegen Basis/Panel/Raised, Setup-Palette (inkl. neutraler Variante), Kompatibilitätspalette und HUD-Zustandsfarben gegen die Scrim-Farbe (4,5:1, Groove-Stufen 3:1). Zuvor gab es keinen automatischen Kontrastnachweis. |
| **Renderhöhen-Test** | `tests/test_ui_rendered_size.py` | liest Cap- und x-Höhe aus der OS/2-Tabelle der ausgelieferten Lato-Dateien (kein neues Paket): 18 Einheiten → 13,0 px Versalien / 9,2 px x-Höhe bei 1280×800 und 1280×720 (Skalierung 1,0). Belegt die Valve-Richtwerte am tatsächlichen Glyphmaß statt an der nominellen Schriftgröße. |
| Vorher/Nachher-Werkzeug | `tools/validation/ui_compare.py` | paart PNGs je Pfad, schreibt Nebeneinander-Blätter (vorher / nachher / geänderte Pixel) und `index.json`; nur Geändertes bekommt ein Blatt. |
| Vector-Font-Pilot (war aus; **in Paket 18 zurückgebaut**) | `ui/hud/ui.lua`, `hud_display_vector.font`, `hud.gui` | siehe [06-vector-fonts.md](06-vector-fonts.md) |

## 3. Nicht vereinheitlicht (bewusst, als offener Punkt)

Die Screenshots zeigen zwei Button-/Kartenstile nebeneinander: den **flachen Core-Stil** (Weltauswahl, Streckenwahl, Schwierigkeit, Settings, Hauptmenü) und den
**geschrägten, umrandeten Setup-Stil** mit Magenta/Cyan-Kanten (Driving Assists). Beide sind in sich konsistent, beide nutzen dieselben Tokens und dieselbe Fokusmechanik; sie
unterscheiden sich nur in der Oberfläche. Eine Zusammenführung berührt Geometrie, Hitboxen und die Nodebudgets von sechs Screens und wäre ohne neue Screenshots aller Zustände
nicht verantwortbar. → [11-open-issues.md](11-open-issues.md) (O-03).

## 4. Regeln für neue Bildschirme (unverändert gültig, ergänzt)

1. Text nur über `view.text` / `skin.text`; nie kleiner als 18 Einheiten (`tests/test_ui_type_scale.py`, jetzt zusätzlich `tests/test_ui_rendered_size.py`).
2. Farben nur aus `common/tokens.lua` oder dem aufgelösten Theme; neue Farbrollen müssen in `tests/ui_contrast.lua` aufgenommen werden.
3. Bewegung nur als Funktion einer Uhr über `motion.seg`; Versatz über `motion.travel`.
4. Geometrie für Rand-Elemente aus `common/frame.lua`.
5. Text über hellem oder bewegtem Bild bekommt einen Streifen (Vorbild: Fußleiste und neue Kopfleiste der Weltkarte), nie freien Text auf dem Bild.
6. Nodebudget je View unter ca. 240 (Stage-Screens unter 500); gemessene Werte in [10-performance.md](10-performance.md).


# Teil B — Umsetzungspaket 01: Tokens und wiederverwendbare Bausteine

Auftrag: aus dem vorhandenen System eine kleine, wiederverwendbare Defold-UI-Basis machen (Tokens, Bausteine, Weltvariante), **einen** unkritischen Screen darüber führen und vorher/nachher messen.
Methode: erst den Bestand lesen, dann nur schließen, was fehlt; jede Verschiebung auf Tokens **wertgleich**, damit kein bestehender Screen sich ändert (Tests, B8). Status-Wörter wie im ganzen Sprint:
`PASS`, `FAIL`, `PARTIAL`, `BLOCKED`, `NOT TESTED`, `NOT IMPLEMENTED`; Werte stehen hier nur, wenn sie in diesem Paket gemessen wurden.

## B1. Befund vor Änderung (CODE, `main @ 24b4d30`)

| # | Befund | Beleg |
|---|---|---|
| 1 | Das System ist vollständig vorhanden: Tokens (Marke, Text, Fläche, Aktion, Typo, Raster, Bewegung), Theme-Daten mit strenger Erlaubnisliste, Buttons mit Rollen, Dialog, Slider, Chrome-Gerüst, Hilfeleiste, Fokus (Balken + Farbe + Halo, nie nur Farbe). Es fehlt kein Fundament, nur Einzelteile. | `common/tokens.lua`, `theme.lua`, `buttons.lua`, `dialog.lua`, `chrome.lua` |
| 2 | **Interaktionszustände waren Literale**, nicht Tokens: der Idle- und der Disabled-Look aller Buttons stand als fünf Farbwerte in `button_style.lua`; der Disabled-Look gilt für jede Palette. | `button_style.lua:6-8` (vorher) |
| 3 | **Keine Statusdarstellung.** `status.lua` liefert nur Text. Angezeigt wurde er als Klartextzeile in der Hilfeleiste/Fußzeile (`widgets.help`, `view.footer`); ein Banner oder Toast gab es nicht. Das Status-„Erfolgsgrün" existierte nur im HUD. | `status.lua`, `widgets.lua:104-105`, `hud/tokens.lua` (`good`) |
| 4 | **Panelfüllungen als wiederholte Literale:** `{.07,.09,.15,.92}` an 3 Stellen, `{.05,.065,.11,.9}` an 2, dazu `{…,.93}` im Dialog und `{.06,.1,.14,.92}` im Tippstreifen; die Kantenbreite 4 an 3 Stellen. | `git grep` auf `main` (Tabelle B2) |
| 5 | **Controls** (der Pilot) baut seinen BACK-Knopf mit rohem `view.button` und der Altbau-Palette (`>`-Marker, Höhe 54), als einziger der aus Pause erreichbaren Unterscreens; Pause und Rewind-Pause laufen über `buttons.build`/`core_style`. | `controls/screen.lua:25` (vorher) |
| 6 | Der Dialog hat einen Pfad für Core-Screens (`buttons.build`, NO primär, YES gefährlich) und einen für Altbau-Screens (`chrome.primary`/`chrome.WARM`) und ist fest bei x = 70 platziert. | `dialog.lua` |
| 7 | **Welt:** Die Dekoration ist bereits datengetrieben (`game/content/ui_themes.lua`; erlaubt sind nur `accent`, `secondary`, `background`, `motif`, `ambience`, `track_accents`, `ui_cues`). An Metal fest gebunden sind nur **Inhaltsstellen außerhalb des Kits**: `coop/results.lua:20` („METAL WORLD 1 / NEXT SET"), `coop/model.lua:109-110` (Tour `metal_world_1`), `presentation/theme.lua:6` (Metal-Palette der Fahrerbühne). | Quelltext |
| 8 | Es existieren schon, mit je einem Verbraucher: Tabs (Settings-Kategorien), Slider (`slider.lua`, an `settings.model` gebunden), Fortschritt (`widgets.bar`), Navigationshinweis (`widgets.help`). Einen zweiten Verbraucher gibt es nicht. | Quelltext |

## B2. Geänderte Dateien

Alle Pfade unter `game/ui/` außer `app/`, `tests/`, `tools/`. „Wirkung auf bestehende Screens" heißt: Bildänderung. Alle Verschiebungen auf Tokens sind **wertgleich** und durch `tests/ui_kit.lua` festgenagelt.

| Datei | Änderung | Wirkung auf bestehende Screens |
|---|---|---|
| `common/tokens.lua` | neu: `state` (idle, disabled), `status` (info, success, warning, danger + Kicker-Wort), `fill` (glass, card, dialog, strip), `line.edge`; Kommentar zur Hierarchie und zu Welten | keine (nur Daten) |
| `common/button_style.lua` | Idle-/Disabled-Look aus `tokens.state` statt Literalen | keine (wertgleich) |
| `common/buttons.lua` | neu: `buttons.back`; Rollen im Kopf dokumentiert | keine |
| `common/banner.lua` (neu, 55 Zeilen) | Status-/Warn-Banner und Toast | keine (nur der Pilot nutzt es) |
| `common/dialog.lua` | optionale Platzierung (`at`); Füllung und Kantenbreite aus Tokens | keine (Pause ruft ohne `at`) |
| `common/widgets.lua`, `common/controls.lua` | Panel-/Kachelfüllung aus `fill.card`; `widgets.help(…, o)` mit `o.error=false` | keine (Standard unverändert) |
| `common/chrome.lua` | `chrome.finish(self,words,hook,o)` reicht `o` an die Hilfeleiste | keine |
| `hud/tokens.lua` | `good` = `status.success.color` (ein Grün statt zwei) | keine (gleicher Wert) |
| `controls/screen.lua`, `controls/table.lua` | **Pilot:** `buttons.back`, `core_style`, Tokenfüllungen, Banner für ungemappten Controller | Controls (B7) |
| `common/kit_sheet.lua` (neu), `shell.gui_script` (2 Zeilen) | QA-Blatt, nur in Entwicklungs-Builds registriert | keine (nicht erreichbar außer per Dev-Schalter) |
| `app/ui_kit_probe.lua` (neu), `app/controller.script` (1 Zeile) | Probe-Fixture `racing.boot_mode=help|help_warning|ui_kit` (nur mit `racing.menu_probe=1`) | keine |
| `tests/ui_kit.lua` (neu, 185 Prüfungen), `tools/validation/lua_modules.py`, `tests/test_validate_suite.py` | Test und Modulzähler 105 → 106 | – |
| `tools/validation/ui_kit_probe.py` (neu), `tools/defold` (Aktion `ui-kit-shots`) | native Probe | – |

Vorher/Nachher der Literale (alle in `game/ui`): `{.07,.09,.15,.92}` 3 → 1 (+ Tokendefinition), `{.05,.065,.11,.9}` 2 → 0 (+ Definition). Verbleibend und **bewusst nicht angefasst** (anderer Screen): `coop/select.lua:55`.

## B3. Tokens (neu)

Reine Daten in `common/tokens.lua`; die bestehenden Gruppen (`brand`, `text`, `surface`, `action`, `type`, `space`, `motion`, `view`, `setup`) sind unverändert.

| Gruppe | Inhalt | Verbraucher | Hinweis |
|---|---|---|---|
| `state.idle` | Box- und Label-Farbe im Ruhe- und Fokuszustand | `button_style.lua` | Standardlook, wenn keine Palette übergeben wird |
| `state.disabled` | Box, Label, Balken | `button_style.lua`, für jede Palette | gedimmt, fokussierbar, liefert nie einen Befehl |
| `status.info / success / warning / danger` | `color` und `word` (NOTICE, DONE, WARNING, PROBLEM) | `banner.lua`, HUD (`good`) | die Farbe ist nie der einzige Hinweis: jedes Wort ist eigen. `warning` = Markenorange, damit es nicht mit dem Fokus-Amber verwechselt wird |
| `fill.glass / card / dialog / strip` | halbtransparente Panelfüllungen | Controls-Tabelle, Banner, `widgets.panel`, Kachel, Dialog, Tippstreifen | vier Werte, weil die Alphas absichtlich verschieden sind (Dialog liegt über einem Scrim) |
| `line.edge` | Breite der Akzentkante (4) | Dialog, Banner, Tippstreifen | |
| Hierarchie | **kein neues Token:** `type` (Skala 56/44/24/22/18), `text` (primär > sekundär > deaktiviert), `surface` (base < panel < raised) | alle | im Blatt nebeneinander sichtbar (B7) |
| Kontrast | **kein neues Token:** WCAG-Prüfung in `tests/ui_contrast.lua` und `tests/ui_kit.lua` | | |
| Fokus | **kein neues Token:** `action.focus`, `motion.focus` (55 ms) | | |
| Welt | **nicht in den Tokens:** nur `ui_themes.lua` (B5) | | |

## B4. Bausteine

| Baustein (Auftrag) | Umsetzung | Zustände | Status |
|---|---|---|---|
| Primäraktion | `buttons.build(…,{primary=true})` (vorhanden) | idle, Fokus, deaktiviert | PASS (Blatt) |
| Sekundäraktion | `buttons.build` (Standard), `{selected=true}` (gewählt, nicht fokussiert), `{danger=true}` | idle, Fokus, gewählt, deaktiviert | PASS (Blatt) |
| Zurück | **neu** `buttons.back(…)`: Sekundär in der Shell-Größe (24 Einheiten, 22 Rand) | wie Sekundär | PASS (Pilot) |
| Fokusrahmen | **nicht gebaut.** Der Fokus ist Balken + Farbe + Halo + Texthelligkeit, nie nur Farbe; ein zusätzlicher Rahmen hätte keinen Verbraucher | – | `NOT IMPLEMENTED` (bewusst) |
| Auswahlkarte | `widgets.card`, `setup/skin.card` (vorhanden, Füllung/Kante aus Tokens nur im Core-Skin) | – | unverändert |
| Status / Toast | **neu** `banner.build` + `banner.update`; `ttl` macht ein Banner zum Toast | info, success, warning, danger; mit/ohne zweite Zeile | PASS (Blatt, Pilot) |
| Warnung | `banner` mit `kind="warning"` (Pilot: ungemappter Controller) | | PASS |
| Fortschritt | `widgets.bar` (vorhanden) | – | unverändert, kein neuer Verbraucher |
| Slider | `slider.lua` (vorhanden, an `settings.model` gebunden) | – | unverändert |
| Tabs | Settings-Kategorien (vorhanden, nativ) | – | unverändert |
| Dialog | `dialog.build` (vorhanden); neu: optionale Platzierung, Tokenfüllung | NO fokussiert, YES fokussiert | PASS (Blatt) |
| Navigationshinweis | `widgets.help` (vorhanden); neu: `o.error=false` | Tastatur, Controller, beide | PASS (Pilot) |

**Banner im Detail** (`common/banner.lua`): Glasfläche (`fill.glass`), Akzentkante in der Statusfarbe, Kicker-Wort, Titel (22 Einheiten mit zweiter Zeile, sonst 18), optionale zweite Zeile (18 Einheiten, gedämpft). Höhe 64 mit, 32 ohne zweite Zeile.
Text wird mit `controls.fit` auf die Breite gekürzt, nie unter 18 Einheiten. Das Banner hängt an der aktuell gebauten Gruppe (`self.into`) und folgt deren Eintrittsanimation.

## B5. Weltfähigkeit: gemeinsame Basis plus konfigurierbare Variante

* **Basis** = `common/tokens.lua`: Rollen für Fokus, Status, Aktion, Zustand, Typo, Raster, Füllung. Sie sind in jeder Welt gleich (Projektregel „Core-Rollen kommen nie aus einem Welt-Theme"; `docs/ui-design-system.md`).
* **Variante** = `game/content/ui_themes.lua` → `theme.resolve(world,environment,data)` liefert `accent`, `accent_text`, `secondary`, `background`, `motif`, `ambience`. Das Kit verbraucht davon nur Dekoration: `self.accent` (Dialog-Kante, Kicker) und `self.ui_theme`; Statusfarben und Zustände nie.
* **Eine neue Welt braucht Daten, keinen Code:** ein Eintrag in `ui_themes.lua` (`tests/ui_theme.lua` prüft das mit einem Fixture). Das Kit nennt **keine Welt-ID** (`tests/ui_kit.lua` durchsucht alle String-Tokens nach den Welt-IDs des Katalogs).
* **Beleg:** `tests/ui_kit.lua` löst sechs Welt-Profile auf (Default, Metal, Rot, Blau, Fast-Schwarz, Mint) und prüft, dass Akzenttext ≥ 4,5:1 und Akzentkante ≥ 3:1 auf der Glasfläche über schwarzem, weißem und navyfarbenem Hintergrund bleiben, dass ein aufgelöstes Theme keine Core-Rolle trägt und dass `theme.validate` jeden Versuch ablehnt, `status`, `state`, `fill`, `line`, `type`, `space`, `text`, `surface` oder `action` zu setzen. Nativ: das QA-Blatt unter dem Daten-Theme `alternate` (B8).
* **Grenze, ehrlich:** Es gibt heute **eine** registrierte Welt (Metal). „Weltfähig" ist damit durch Daten-Fixtures und das QA-Theme belegt, nicht durch eine zweite echte Welt.
* **Nicht gelöst (außerhalb des Kits, nicht angefasst):** die drei Metal-Bindungen aus B1/7.

## B6. Animation, Abbruch, Reduzierung, Ton

* **Keine neuen Timer, Tweens oder Listener.** Das Banner blendet in 160 ms ein und rutscht dabei 10 Einheiten ein; beides ist eine reine Funktion der Bildschirmuhr (`banner.phase(age,ttl)`). Ein übersprungener oder neu gebauter Screen hinterlässt nichts, was weiterlaufen könnte; bei Neubau mit erhaltener Uhr (`keep_clock`) spielt die Einblendung nicht erneut.
* **Abbruch:** der Toast (`ttl`) blendet nach seiner Zeit in 200 ms aus; ein Neubau des Views räumt ihn mit allen anderen Knoten ab (`view.delete`).
* **Reduzierung:** `motion.set_reduced(true)` (REDUCED MOTION) macht daraus die gemeinsame 80-ms-Überblendung ohne Versatz (`tests/ui_kit.lua`, Abschnitt 5, mit Ein- und Ausblendung).
* **Fokusanimation** bleibt die bestehende (55 ms, `motion.damp`, ohne Timer).
* **Ton:** unverändert; Buttons spielen über `view.send` die vorhandenen Klick-/Zurück-Signale (`commands.sound`), Deaktiviert-Versuche das vorhandene Feedback. Das Banner spielt keinen Ton. Kein Eingriff in Musik oder Mixer.

## B7. Pilot-Screen: Controls („FIND YOUR RHYTHM")

**Warum dieser Screen:** rein lesend (eine Tabelle, ein BACK-Knopf), nur aus Pause erreichbar, ohne Spiel-, Speicher- oder Eingabelogik, mit einem eigenen Unit-Test des Modells (`tests/controls_model.lua`, 100 Prüfungen, unverändert grün).
Er war außerdem der einzige Pause-Unterscreen ohne Core-Rollen (B1/5).

**Was sich ändert (sichtbar):** der BACK-Knopf ist der Kit-Zurück-Knopf (sekundäre Rolle: keine `>`-Marke, Höhe 56 statt 54, Fokus = angehobene Fläche + Balken in `action.focus`); eine ungemappte Steuerung erscheint als
**Warn-Banner** (Kicker „WARNING", Kante in Markenorange) statt als dünne Textzeile in der Hilfeleiste. **Was sich nicht ändert:** Tabelle, Spalten, Tipps, Kopfzeile, Hilfeleiste, Eingabe (Esc/B/Start = `help_back`), Gerätewechsel-Überblendung.
Die Tabellenfüllungen kommen jetzt aus `fill.glass` / `fill.strip` (wertgleich, kein Bildunterschied).

Bilder (`docs/engineering/ui-ux-sprint-2/screenshots/package-01/`; links vorher, rechts nachher; echte Engine-Aufnahmen, Fokus liegt auf BACK):

| Zustand | 1280×800 | 1280×720 | 1920×1080 |
|---|---|---|---|
| Normal, BACK fokussiert | [pilot-help-1280x800-before-after.png](screenshots/package-01/pilot-help-1280x800-before-after.png) | [pilot-help-1280x720-before-after.png](screenshots/package-01/pilot-help-1280x720-before-after.png) | [pilot-help-1920x1080-before-after.jpg](screenshots/package-01/pilot-help-1920x1080-before-after.jpg) |
| Ungemappter Controller (Warnung) | [pilot-warning-1280x800-before-after.png](screenshots/package-01/pilot-warning-1280x800-before-after.png) | [nachher](screenshots/package-01/pilot-warning-1280x720-after.png) | [nachher](screenshots/package-01/pilot-warning-1920x1080-after.jpg) |

**Deaktivierter Zustand:** Controls hat **keinen** deaktivierten Knopf, und es wurde keiner erfunden. Fokus- und Deaktiviert-Zustand aller Knopfrollen, der Dialog und alle vier Statusarten stehen im QA-Blatt (kein Spielscreen; nur Entwicklungs-Builds):

| Blatt | 1280×800 | 1280×720 | 1920×1080 |
|---|---|---|---|
| Fokus auf PRIMARY (Balken in Dunkel auf Cyan) | [kit-1280x800-sheet-focus-primary.png](screenshots/package-01/kit-1280x800-sheet-focus-primary.png) | | |
| Fokus auf DISABLED (grauer Balken, gedimmtes Label) | [kit-1280x800-sheet-focus-disabled.png](screenshots/package-01/kit-1280x800-sheet-focus-disabled.png) | [kit-1280x720-sheet-focus-disabled.png](screenshots/package-01/kit-1280x720-sheet-focus-disabled.png) | [kit-1920x1080-sheet-focus-disabled.jpg](screenshots/package-01/kit-1920x1080-sheet-focus-disabled.jpg) |
| Dialog, NO fokussiert (Standard) | [kit-1280x800-dialog-no-focus.png](screenshots/package-01/kit-1280x800-dialog-no-focus.png) | | |
| Dialog, YES fokussiert | [kit-1280x800-dialog-yes-focus.png](screenshots/package-01/kit-1280x800-dialog-yes-focus.png) | | |
| Anderes Welt-Theme (`alternate`), Fokus auf DISABLED | [kit-1280x800-theme-focus-disabled.png](screenshots/package-01/kit-1280x800-theme-focus-disabled.png) | | |

Auf dem Blatt-Bild des Themes ändern sich nur Hintergrund und Equalizer-Balken (Dekoration); Knöpfe, Status, Fokus und Zustände sind identisch (B5).
Alle fünf Knopfzustände (PRIMARY, SECONDARY, SELECTED, DANGER, DISABLED) wurden einzeln fokussiert und fotografiert; die Aufnahme erfolgt erst, nachdem die Engine den erwarteten Fokusindex geloggt hat (`SHELL_FOCUS UI_KIT n`), nicht nach Zeit.

**Beobachtungen aus der Sichtung der Bilder (nicht behoben):**
* Das Warn-Banner sitzt zwischen Tippstreifen (Unterkante 85) und Hilfeleiste (Oberkante 43). Der Abstand zur Hilfeleiste beträgt 1–3 Einheiten (bei 1280×720 und 1920×1080 liegt das Banner zur Hälfte im dunklen Fußband); die frühere Textzeile hatte dieselbe Lage. Lesbar, aber eng.
* Bei 1280×800 lag die frühere Warnzeile im Letterbox-Streifen unter dem Canvas (dünne Schrift, ohne Fläche); das Banner nutzt dort denselben Platz mit Fläche und Kicker-Wort.
* Im QA-Blatt steht der Untertitel (22 Einheiten) 6 Einheiten über dem ersten Knopf: bei einem Spielscreen wäre das zu eng, für ein Entwicklerblatt hingenommen.

## B8. Tests und Messungen

Alle Läufe auf demselben Rechner (Fedora 44, Radeon 890M, Defold 1.14.1 **DEBUG**-Engine, Menü 165 Hz, `build/scratch/bin/xvfb-run` = genestetes Xwayland). **Jeder** Engine-Lauf lief hinter der Anzeigewache aus Paket 00 (Bildschirm an **und** entsperrt, 10 s Vorlauf, Wiederholung bei schlechtem Zustand; ein Lauf wurde nicht verworfen, `display_bad=0` in allen Läufen).
„Vorher" = Engine aus dem Commit (1/4) (Pilot unverändert, `build/uikit-baseline`; für den Warnfall `build/uikit-baseline2` mit korrigiertem Fixture); „Nachher" = Commit (3/4). Rohlogs: `build/evidence/ui-kit/`, Skripte der Messketten sind Wegwerf-Skripte der Sitzung (die Probe selbst: `./tools/defold ui-kit-shots`).

### B8.1 GUI-Knoten (`SHELL_NODES`, Maximum = Minimum über alle Neuaufbauten; identisch bei allen drei Größen)

| Zustand | Vorher | Nachher | Differenz |
|---|---:|---:|---:|
| Controls normal | 148 | 148 | 0 |
| Controls mit Warnung | 149 (Textzeile: 1 Knoten) | 153 (Banner: Gruppe, Fläche, Kante, Kicker, Titel = 5 Knoten) | +4 |
| QA-Blatt, Komponentenseite | – | 105 | – |
| QA-Blatt, Dialogseite | – | 81 | – |
| QA-Blatt unter dem Welt-Theme `alternate` | – | 105 | – |

Budget je View: unter etwa 240 (Richtwert aus `docs/ui-design-system.md`); `shell.gui` erlaubt 1024. Die Probe bricht bei > 240 ab. Die 148 stimmen mit der Messung aus Paket 00 (`shell-shots`, 1280×800) überein.

### B8.2 Kosten von `update()` (nur Lua-Zeit des Screens, `socket.gettime`-Differenz je Aufruf; Median der 240-Bild-Fensterwerte in µs)

| Messung | Vorher | Nachher |
|---|---|---|
| Controls normal, 1280×800, Läufe A/B abwechselnd (4 Paare, je 1200 Bilder) | 62,5 / 48,2 / 51,9 / 55,3 (Mittel 54,5) | 56,1 / 43,3 / 52,2 / 57,2 (Mittel 52,2) |
| Controls normal, 1280×720 (1 Paar) | 63,0 | 42,7 |
| Controls normal, 1920×1080 (1 Paar) | 52,7 | 44,6 |
| Controls mit Warnung, 1280×800 | 45,9 | 55,3 |

**Aussage:** kein belegbarer Unterschied. Die Streuung zwischen Wiederholungen desselben Codes (Fensterwerte 31–80 µs, Mediane 42–63 µs) ist größer als jede Differenz der Mittelwerte; die einzelnen Spitzen von 1,3–1,5 ms treten vorher wie nachher in den ersten Bildern auf. Gemessen ist **nur** die Lua-Zeit von `update()`;
Draw Calls, GPU-Zeit, Bildrate und Speicher wurden in diesem Paket **nicht** gemessen (`NOT MEASURED`). Menü-Bildrate ist laut Paket 00 an den Monitortakt gebunden und deshalb kein Unterscheidungsmerkmal.

### B8.3 Native Probe `./tools/defold ui-kit-shots` (Debug-Engine, jeweils 1280×800, 1280×720 und 1920×1080)

| Fall | Ergebnis | Aussage |
|---|---|---|
| `help` | **PASS** ×3 Größen | Controls läuft, 148 Knoten, keine Engine-Fehler |
| `warning` | **PASS** ×3 | Warnung wird gebaut (Knotenzahl wächst nach dem Fixture, Bild zeigt das Banner) |
| `sheet` | **PASS** ×3 | alle fünf Knöpfe nacheinander fokussiert, Fokusindex je Schritt aus dem Log bestätigt |
| `dialog` | **PASS** ×3 | NO-Standardfokus, YES per Rechts-Taste |
| `leak` | **PASS** ×3 | **60 Neuaufbauten** des Blatts in Folge: Knotenzahl bei jedem gleich (105), kein Engine-Fehler (ein Leck von nur wenigen Knoten je Aufbau hätte nach 60 Neuaufbauten das Limit 1024 erreicht) |
| `theme` | **PASS** ×3 | Blatt unter dem Daten-Theme `alternate`: Dekoration ändert sich, Rollen nicht |

### B8.4 Automatische Tests

| Test | Ergebnis |
|---|---|
| `tests/ui_kit.lua` (neu) | **PASS**, 185 Prüfungen: Tokenform, Wertpins aller verschobenen Literale, Kontrast jeder Knopfrolle (Idle/Fokus) über dunklem **und** weißem Untergrund (≥ 4,5:1), Disabled-Untergrenze 3:1, Statusfarben auf der Glasfläche über vier Hintergründen (≥ 4,5:1; gemessen 5,6–13,7:1), Kicker-Wörter und Farben unterscheidbar, Banner-Phase (monoton, begrenzt, ttl, REDUCED MOTION), sechs Welt-Profile, Theme-Validierung lehnt Core-Rollen ab, Tokens nennen keine Welt. Gegenprobe: ein absichtlich verstelltes Token (Kantenbreite) lässt den Test scheitern. |
| `tests/ui_contrast.lua`, `ui_theme.lua`, `ui_motion.lua`, `ui_accessibility.lua`, `ui_feedback.lua` | **PASS** (57, 438, 51, 22, 51) |
| `controls_model`, `pause_model`, `hud_ui` (1304), `hud_model` (180), `hud_detail`, `hud_map`, `hud_shapes`, `settings_model`, `credits_ui`, `lobby_model`, `lobby_router`, `results_model`, `select_model`, `setup_model`, `setup_motion` | **PASS** (einzeln nach der Token-Verschiebung) |
| `tests/test_ui_type_scale.py`, `test_ui_rendered_size.py`, `test_validate_suite.py` | **PASS** |
| Semgrep (`tools/validation/security.yml`, 3 Regeln, 6 geänderte Dateien) | 0 Funde (nur git-verfolgte Dateien gescannt; `banner.lua` zum Zeitpunkt des Laufs noch unverfolgt, Wiederholung siehe B8.5) |

### B8.5 Regression nach den Änderungen (Stand Commit (3b/4), Debug-Engine, Anzeigewache wie oben)

| Lauf | Ergebnis |
|---|---|
| `./tools/defold build` | **PASS** (Exit 0) |
| `./tools/validate` | **PASS**, Exit 0, 5 min 46 s: `LUA SUITE PASS: 114 modules in 327 s`, `VALIDATION PASS: track, licenses, source hashes, 466 Lua files, world config and gameplay`, `Ran 394 tests … OK` (`UI KIT 185 checks passed` ist enthalten). Semgrep läuft nicht in `./tools/validate`; eigener Lauf siehe unten |
| `./tools/defold shell-shots --cases pause` (1280×800 und 1280×720) | **PASS**, Pause → Controls (echtes Rennen im Hintergrund) → Esc → Pause, `max nodes 270` (wie in Paket 00); das Bild des echten Pausenwegs zeigt den neuen BACK-Knopf |
| `./tools/defold smoke` | **PASS** (`RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`) |
| `./tools/defold input-smoke` | **PASS** (`INPUT PASS: … pause/resume … recovery, restart`) |
| `./tools/defold menu-gamepad-smoke` | **PARTIAL (flaky, nicht durch dieses Paket verursacht)**: erster Lauf auf dem Default-Build **FAIL** (`Timeout SHELL_VIEW TRACK_SELECT world`: ein Tastendruck wurde doppelt gezählt, der Fokus lief in SAVED HIGHLIGHTS); danach, abwechselnd auf der **unveränderten** Baseline-Engine und der neuen Engine: Baseline **FAIL** (`Timeout SHELL_FOCUS MAIN_MENU 2`) und **PASS**, neue Engine **PASS** und **PASS**. Die bestandenen Läufe enthalten den Schritt „nested Controls/Settings" mit echtem Controller (`GAMEPAD MENU PASS: … nested Controls/Settings …`). Alle drei Fehlschläge liegen in der Strecken-/Hauptmenü-Navigation vor Controls, einer davon auf unverändertem Code. Zusammen mit R-02 aus Paket 00 (zeitempfindliche Probes) **keine Regression belegt, aber auch kein 5/5**. |
| Semgrep (`tools/validation/security.yml`) auf den geänderten, nun git-verfolgten Dateien | **PASS**: 3 Regeln, 10 Dateien, 0 Funde (nach dem Commit der neuen Dateien, damit `banner.lua` mitgescannt wird) |

Nicht ausgeführt: `settings-gamepad-smoke`, `menu-finish-smoke`, `menu-smoke`, `championship-ui-smoke`, `coop-smoke`, `hud-shots` (nicht berührt: Settings, Ergebnisse, Meisterschaft, Co-op und HUD wurden nicht angefasst; die geteilten Tokens/Widgets sind wertgleich, durch Unit-Tests gesichert) — **`NOT TESTED`** nativ. `results-shots`, `select-shots`, `setup-shots` ebenfalls **`NOT TESTED`**.

## B9. Offen und nicht Teil dieses Pakets

Siehe [11-open-issues.md](11-open-issues.md) Teil C (C-01 … C-08): nur ein Pilot-Screen migriert, Klartext-Statuszeilen auf anderen Screens, Metal-Bindungen in Inhalten, Disabled-Kontrast 3,79:1, zwei Dialogpfade, kein zweiter Verbraucher für Tabs/Fokusrahmen/Fortschritt/Slider, Toast und REDUCED MOTION nativ ungetestet, Pilot nicht mit echter Hardware.
Ausdrücklich **nicht** Teil dieses Pakets: Überarbeitung weiterer Menü-Screens, neue externe UI-Bibliotheken, Steam-Deck-Preset, Änderungen an Gameplay, Musik, Speicherformat oder `game.project`.


# Teil C — Umsetzungspaket 03: Responsive Layouts, Safe Areas und Basis-Typografie

Auftrag: eine robuste Layoutbasis für 16:10 (1280 × 800), 16:9 (1280 × 720) und Desktop (1920 × 1080) schaffen, ohne Render- oder Display-Konfiguration anzufassen; Safe-Area-, Abstands-, Lesbarkeits-, Umbruch- und Kontrastregeln festlegen, an **zwei** bestehenden Pilotscreens anwenden und **messen statt schätzen**.
Branch `ui-ux-sprint-2-package-03-responsive-layout`, Ausgangspunkt `main @ 3cf4eaa`. `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifeste, Basisauflösung 1280 × 720, Renderoptionen, Eingabebelegung, Gameplay-, KI-, Audio- und Speicherlogik: **unverändert** (`git diff main -- game.project game/main game/core` ist leer).
Status-Wörter wie im ganzen Sprint: `PASS`, `FAIL`, `PARTIAL`, `BLOCKED`, `NOT TESTED`, `NOT IMPLEMENTED`; Zahlen stehen nur, wenn sie in diesem Paket gemessen wurden (`RAN`) oder aus dem Code folgen (`CODE`).

## C1. Befund vor Änderung (`main @ 3cf4eaa`)

Gemessen mit dem neuen Audit (C5) auf dem **unveränderten** UI-Stand: 31 Fälle (12 Shell-Zustände: Hauptmenü, Weltwahl, Schwierigkeit, Driving Assists, Einstellungen in allen sechs Kategorien, Credits, Controls; zwei QA-Seiten: Typseite und Bestätigungskarte; 17 HUD-Zustände: Rennen, Countdown 3/1/GO, sieben Callouts, Rivalität, falsche Richtung, Ziel, Boxenassistent, Reifenwahl) bei 1280 × 800, 1280 × 720 und 1920 × 1080, je Größe **1094 sichtbare Textknoten** (jeder mit seinem tatsächlich gerenderten Rechteck) und **121 Button-Rechtecke**.

| # | Befund | Beleg |
|---|---|---|
| 1 | **Das Fundament steht:** eine FIT-Wurzel, sichtbare Grenzen aus `frame.get()`, Eckelemente setzen sich bei Fensteränderung neu. | CODE (`common/frame.lua`, `view.new`, `hud.gui`) |
| 2 | **Kein Layoutdefekt in den gemessenen Zuständen:** 0 abgeschnittene Texte, 0 Texte näher als 21,6 Einheiten am Fensterrand, 0 überlappende Textflächen, 0 Glyphen unter 9 px — bei allen drei Größen. Kleinste gerenderte Versalhöhe 12,38 px (Anzeigeschrift, „ON THE GRID“), kleinste Label-Höhe 13,01 px (1280 × 800 und 1280 × 720), 18,58 px bei 1920 × 1080. | **RAN** (`layout-shots`, 3 × 31 Fälle) |
| 3 | **Zwei Randzahlen ohne gemeinsame Stelle:** `frame.safe` (70/44/40/34) und das HUD (`SAFE_X,SAFE_Y=52,38` als Literale in `hud/layout.lua`) und die Setup-Screens (`T.safe=52`, Fußleiste 30 als Literale in `setup/tokens.lua`). Keine Mindestregel, keine Prüfung gegen den Fensterrand. | CODE |
| 4 | **Kontrast:** das Wort ON der orangen Driving-Assists-Schalter (Weiß auf Orange) misst **2,55:1** (Ziel 4,5:1; 3:1 bei der großen Variante). Die Einstellungen machen es richtig (Tinte auf Cyan, 11,6:1). | **RAN** + CODE (`controls.toggle` ohne `label_on`) |
| 5 | **Umbruch nach Zeichenzahl:** `widgets.wrap(text, n)` zählt Zeichen in einer proportionalen Schrift; sechs Dateien benutzten es (im Folgeauftrag alle migriert, C8). Die Driving Assists behalten feste Zeilenbudgets (2/3/2) und **verwerfen jede weitere Zeile still**; der heutige Text liegt genau am Limit (`auto_recovery` aus: 3 von 3 und 2 von 2 Zeilen). | CODE, am echten Text nachgerechnet |
| 6 | **HUD-Werte auf dem Boden der Skala:** Rivalen-Abstand (`~13s`) 13,0 px, Tempoeinheit (`KM/H`), Feldgröße (`/ 12`) und Rundenzahl (`/ 7`) 14,5 px gerenderter Versalhöhe bei 1280 × 720. Das ist über Valves 12 px, aber der Abstand zum Rivalen ist eine Zahl, die man beim Fahren liest. | **RAN** |
| 7 | **Controls (HELP): 9 Texte unter dem Kontrastziel** (kleinster Wert 2,94:1; gedimmte Hinweise wie „KEYBOARD ONLY“ und die Legende der Flächentasten). Im ersten Durchgang nicht behoben; **im Folgeauftrag behoben (C8)**. | **RAN** (Schätzung, C2.6) |
| 8 | **Weltauswahl: die Pfeile `<` `>` messen 2,0:1.** Sie sind bei nur einer Welt mit Absicht auf 28 % gedimmt (`skin.chevrons`, inaktiv): Ausnahme der Kontrastforderung. | CODE + **RAN** |
| 9 | **Drei gekürzte Beschriftungen** in den Einstellungen (`REDUCED BRIGHT EFFEC...`, `Calmer menus and race inter...`, `People, tools and asset licenc...`): `controls.fit` kürzt sauber, aber die Information fehlt bis zum Fokus. Im Folgeauftrag behoben (C8). | **RAN** |
| 10 | **Einstellungen:** in den Kategorien GRAPHICS, GAMEPLAY und ACCESSIBILITY meldet die Engine die Zeilenknoten ≈ 11 px rechts von den gezeichneten Glyphen; dort war der Kontrast `NOT MEASURED`. Ursache im Folgeauftrag gefunden: ein **Messfehler des Audits**, kein Spieldefekt (C8). | **RAN** |

## C2. Richtlinien

Alle Zahlen stammen aus dem Code (`common/frame.lua`, `common/layout.lua`, `common/tokens.lua`); die Tests in `tests/ui_layout.lua` nageln sie fest. „Einheit“ = Canvas-Einheit der 1280 × 720-Fläche.

### C2.1 Canvas, Skalierung und die Referenzfenster

Das UI zeichnet auf **einer** 1280 × 720-Fläche unter einer `ADJUST_FIT`-Wurzel (`view.new`, `hud.gui`). Das Fenster skaliert sie mit `u = min(w/1280, h/720)` und zentriert sie; was darüber hinaus sichtbar wird, liefert `frame.get()` als `x0..x1`, `y0..y1`.
Kein Layout rechnet mit Fenstergrößen oder Anchors; Randelemente lesen die sichtbaren Grenzen (`f.x0`, `f.y1` …), der Rest bleibt in Canvas-Koordinaten.

| Fenster | u | sichtbare Grenzen (Einheiten) | Bedeutung |
|---|---:|---|---|
| 1280 × 800 (16:10, Steam-Deck-Größe) | 1,0 | x 0…1280, **y −40…760** | 1 Einheit = 1 Pixel; 40 Einheiten Zusatzfläche oben und unten füllen die Hintergründe, Fußleisten sitzen am echten Rand |
| 1280 × 720 (16:9 kompakt) | 1,0 | x 0…1280, y 0…720 | Referenz; Canvas = Fenster |
| 1920 × 1080 (Desktop, 16:9) | 1,5 | x 0…1280, y 0…720 | alles 1,5 × größer, gleiche Anordnung |
| 2560 × 1600 (Desktop, 16:10, native Auflösung dieses Rechners) | 2,0 | x 0…1280, y −40…760 | wie 1280 × 800, doppelt so groß |
| breiter als 16:9 (z. B. 2560 × 1080, 3440 × 1440) | h/720 | x0 < 0, x1 > 1280 | Zusatzbreite gehört der Bühne; linke/rechte Ränder wandern mit |

### C2.2 Safe-Area-Stufen

Drei benannte Stufen in `frame.MARGIN`, gemessen von den **sichtbaren** Grenzen nach innen; kein Bildschirm trägt eine eigene Zahl.

| Stufe | links | rechts | oben | unten | gilt für |
|---|---:|---:|---:|---:|---|
| `menu` | 70 | 44 | 40 | 34 | Titel, Hauptmenü, Einstellungen, Credits, Controls, Pause (`frame.safe`) |
| `setup` | 52 | 52 | 40 | 34 | Welt-/Streckenwahl, Schwierigkeit, Driving Assists (`setup/tokens.lua` `safe`) |
| `hud` | 52 | 52 | 38 | 38 | Eckblöcke des Renn-HUD (`hud/layout.lua`) |

* **Harte Grenze `frame.MIN_MARGIN` = 3 % der Canvas-Höhe = 21,6 Einheiten:** Text und Bedienelemente liegen nie näher als das am Fensterrand. Jede Stufe liegt darüber (Test). Der Audit meldet jede Verletzung als `EDGE`.
* Hintergründe, Bänder und Streifen dürfen bis an den echten Rand reichen („Bleed“). Text und Bedienelemente dürfen nicht in den Rand der eigenen Stufe.
* Einzige Ausnahme **innerhalb** der Stufe: die Hilfeleiste. Ihre Mitte sitzt `frame.FOOTER` = **35** Einheiten über dem echten unteren Rand (vorher 30). Die Tastenkappen (`frame.KEYCAP_H` = 26 hoch) beginnen damit 22 Einheiten über dem Rand, über der harten Grenze von 21,6; bei 30 begannen sie bei 17 — das fand die Flächenmessung (C8). Die Versalien der Wörter enden bei 28,7 px (4 % bei 720p).
* Die Tiefe des Rands wächst mit dem Fenster (`u`), nie mit der Zusatzfläche: bei 1280 × 800 liegt die untere Stufenkante bei −6 (34 Einheiten über dem echten Rand −40), nicht bei 34.

### C2.3 Abstände

* Zeilenabstand für 18-Einheiten-Text mindestens 22 Einheiten (vorhanden, `docs/ui-design-system.md`); Tastenhöhe 56 (`tokens.space.button_h`), Lücke zwischen Elementen 12 (`tokens.space.gap`).
* **Keine Überlappung von Textflächen** (gemessen: Tinten-Rechtecke der Glyphen, 1,5 px Toleranz, mindestens 8 % der kleineren Fläche). Zusammengehörige Teile einer Zahl (Minuten + Hundertstel, kursive Ziffern) dürfen sich um wenige Pixel berühren.
* Dekorative Kopien (Schatten, gestapelte Extrusion hinter großen Ziffern) zählen einmal.

### C2.4 Lesbarkeit auf Handheld und Konsole

Die Richtwerte (Valve) gelten für die **gerenderte** Höhe der Versalien, nicht für die nominelle Schriftgröße: **mindestens 9 px, möglichst 12 px oder mehr**. Die Höhe ist `Schriftgröße × Knotenskalierung × u × Versalhöhe/Em` (Lato Bold 0,723, Lato Black Italic 0,729; `common/layout.lua` `FONT`, gegen die Schriftdateien geprüft).

| Rolle (`tokens.type`) | Einheiten | 1280 × 800 | 1280 × 720 | 1920 × 1080 | 2560 × 1600 |
|---|---:|---:|---:|---:|---:|
| `caption` / `min` (kleinster Text überhaupt) | 18 | 13,0 px | 13,0 px | 19,5 px | 26,0 px |
| `body`, HUD-**Wert**stufe | 22 | 15,9 px | 15,9 px | 23,9 px | 31,8 px |
| `button` | 24 | 17,4 px | 17,4 px | 26,0 px | 34,7 px |
| `heading` (Display) | 44 | 32,1 px | 32,1 px | 48,1 px | 64,1 px |
| `title` (Display) | 56 | 40,8 px | 40,8 px | 61,2 px | 81,6 px |
| HUD SCALE 90 % (kleinste Spielerwahl) | 16,2 | 11,7 px | 11,7 px | 17,6 px | 23,4 px |

Der kleinste Text des UI (18 Einheiten) liegt damit schon bei 1280 × 800 und 1280 × 720 **über** dem bevorzugten Wert; die 18-Einheiten-Untergrenze bleibt (`view.text`, `controls.fit`, `ui.put`, `tests/test_ui_type_scale.py`).
**HUD-Textstufen** (`hud/layout.lua` `TEXT`): *Held* = Anzeigeschrift-Skalen in den Widgets (Platz, Zeit, Tempo); **Wert** = 22 Einheiten für das, was man beim Fahren liest (Abstand zu den Rivalen, Tempoeinheit, OFF TRACK, Feldgröße, Rundenzahl); **Beschriftung** = 18 Einheiten für Namen und Titel.

### C2.5 Text einpassen: lange Namen, Umbruch, Kürzen

Reihenfolge, wenn Text nicht in seinen Platz passt: **1. kürzerer Text** (Copy vor Schriftgröße), **2. auf die Spaltenbreite verkleinern, nie unter 18 Einheiten** (`controls.fit`, `ui.put` mit `maxw`), **3. mit „…“ kürzen** — nie still abschneiden und nie Zeilen fallen lassen.

* Einzeilige Plätze (Namen, Werte, Beschriftungen): `controls.fit(node, maxw)`; die Breite kommt aus der echten Schrift (`resource.get_text_metrics`), nicht aus Zeichenzahlen.
* Mehrzeiliger Text: **gemessener Umbruch** `credits/wrap.lua` mit `credits/measure.lua` (Wörter länger als die Spalte werden gebrochen), danach `layout.clamp(lines, max, measure, size, width)`: höchstens `max` Zeilen, die letzte endet bei Überlänge in „…“ (UTF-8-sicher). Alles läuft über `layout.paragraph(words.lines, text, size, width, max, measure)` (gemessener Umbruch, Witwenkontrolle, höchstens `max` Zeilen). Der Zeichenzahl-Umbruch `widgets.wrap` zählte Zeichen in einer proportionalen Schrift; er ist **gelöscht**, `tests/test_ui_layout_rules.py` hält ihn draußen, und `tests/ui_text_fit.lua` misst jede echte Beschreibung gegen die Schrift.
* Lange Namen: Spaltenbreiten aus der Schrift ableiten und mit dem Audit belegen, nicht schätzen.

### C2.6 Kontrast und „nie nur Farbe“

* Ziel **4,5:1 für normalen Text, 3:1 ab 24 Einheiten und für Bedienelemente**. Quellen: `tests/ui_contrast.lua` (Token gegen Fläche) und `layout-shots`: der **Vordergrund ist exakt** (Textfarbe und wirksame Deckkraft liest die Engine am Knoten), nur der **Hintergrund** kommt aus dem Screenshot (Median eines 3-px-Rings um das Glyph-Rechteck; zusätzlich ein Worst-Case-Wert am 90./10. Perzentil des Rings). Kurzlebige Texte (Deckkraft < 0,5, noch im Ein-/Ausblenden) werden nicht beurteilt (`faded`). Die frühere Schätzung des Vordergrunds aus dem Bild lag bei glatter Schrift 3–13 % zu niedrig.
* Text auf einer Akzentfläche nimmt die dunkle Tintenfarbe (`surface.base`) oder Weiß — je nachdem, was gegen **diese** Fläche ≥ 4,5:1 hat (ON-Wort auf Orange: Weiß 2,4:1, Tinte 7,1:1). Runde Schalter nennen `label_on` ausdrücklich (`tests/test_ui_layout_rules.py`).
* Inaktive Bedienelemente (gedimmt, nicht fokussierbar oder ohne Wirkung) sind von der Kontrastforderung ausgenommen und stehen im Audit mit dem Vermerk **Ausnahme** (z. B. die Pfeile der Weltauswahl bei nur einer Welt, 28 % Deckkraft).
* Information nie nur durch Farbe: Schalter tragen das Wort ON/OFF **und** die Position des Knopfes; Status trägt das Kicker-Wort (`status.lua`); Fokus trägt Balken + Helligkeit; Auswahl trägt Marke/Haken (Teil B).

### C2.7 Skalierbare UI

* Alle Maße in Canvas-Einheiten, nie in Pixeln; Fensteränderung → `frame.rev` steigt → Eckelemente setzen sich neu (HUD `relayout`, Hintergründe `layout_background`).
* Spielerwahl **HUD SCALE** 90–120 % skaliert nur die HUD-Gruppen (`ui.gscale`); die Stufen oben gelten bei 100 %.
* Keine Hardware-/Gerätesprache im Layout: kein Steam-Deck-Preset in diesem Paket (und keine Behauptung einer Valve-Freigabe).

## C3. Geänderte Dateien

Pfade unter `game/ui/` außer `tests/`, `tools/`, `docs/`. „Wirkung“ = sichtbare Änderung bestehender Screens.

| Datei | Änderung | Wirkung |
|---|---|---|
| `common/frame.lua` | `MARGIN` (Stufen `menu`, `setup`, `hud`), `MIN_MARGIN`, `FOOTER`; `frame.safe` liest `MARGIN.menu` | keine (gleiche Werte) |
| `common/layout.lua` (neu, rein) | Rechteckrechnung, gerenderte Glyphhöhe, Tinten-Rechteck, `audit` (Clip/Rand/zu klein/Überlappung), `dedupe`, `clamp`, `balanced` | keine (nur Verbraucher unten) |
| `common/layout_audit.lua` (neu, nur Entwicklung) | sammelt die echten Textknoten in Fenster-Pixel, druckt `LAYOUT_*`-Zeilen; `settled()` wartet, bis sich nichts mehr bewegt | keine; läuft nur mit `racing.menu_probe=1` **und** `racing.layout_audit=1` |
| `shell.gui_script`, `hud/hud.lua` | Einhängepunkte des Audits (hinter demselben Schalter); HUD liest `frame.MARGIN.hud` und `TEXT`-Stufen | keine ohne Schalter |
| `hud/layout.lua`, `hud/w_rivals.lua`, `hud/w_speed.lua`, `hud/w_position.lua` | **Pilot HUD:** Textstufen `TEXT` (Wert 22 / Beschriftung 18), Rivalen-Abstand, `KM/H`, `OFF TRACK`, Feldgröße und Rundenzahl auf 22 Einheiten; Rivalenzeilen 22 Einheiten Abstand; Ausdehnung/Backing oben links 182 → 190 / 176 → 186 | HUD (C4) |
| `assists/screen.lua`, `assists/panel.lua`, `common/setup/tokens.lua`, `common/widgets.lua` (Kommentar) | **Pilot Driving Assists:** `label_on`/`label_off` an den drei Schaltern, gemessener Umbruch (`credits/wrap.lua` + `credits/measure.lua`), `layout.clamp` und `layout.balanced`, Setup-Stufe aus `frame.lua` | Driving Assists (C4) |
| `common/kit_sheet.lua`, `app/ui_kit_probe.lua`, `app/controller.script` | QA-Seite `type` (Reihen aus H in den fünf Textgrößen), Probe-Fixture `racing.boot_mode=screen` + `racing.boot_screen=<STATE>` | keine (nur Entwicklungs-Builds mit `menu_probe`) |
| `tools/defold`, `tools/validation/layout_probe.py`, `layout_pixels.py`, `layout_report.py` | Aktion `layout-shots`, Probe, Pixelmessung, Vorher/Nachher-Tabellen | – |
| `tests/ui_layout.lua` (136 Prüfungen, 108. Lua-Modul), `tests/test_ui_layout_rules.py` (3), `tests/test_ui_rendered_size.py` (+2), `tests/hud_ui.lua` (1304 → 1306), `tools/validation/lua_modules.py`, `tests/test_validate_suite.py` | Tests, Modulzähler 107 → 108 | – |
| **Folgeauftrag (C8):** `common/controls.lua` (`fit`), `core/preferences/schema.lua` und `settings/model.lua` (zwei Unterzeilen), `hud/w_pit.lua`, `hud/layout.lua`, `hud/present.lua`, `core/pit/advisor.lua` (ein Meldungstext), `difficulty/detail.lua`, `track_select/{track,world}.lua`, `results/upnext.lua`, `assists/*`, `common/{frame,widgets,chrome}.lua`, `results/reveal.lua` (Hilfeleiste), `controls/model.lua` (Spaltenabdunklung), `common/widgets.lua` (`wrap` gelöscht) | Fehler, Texte, Breiten, Umbrüche, Fußleiste, Kontrast | Details und Messwerte in C8 |

## C4. Pilotscreens

### C4.1 Driving Assists (Menü, Karten, Schalter, mehrzeiliger Text)

**Warum:** der einzige gemessene Screen mit einem echten Kontrastdefekt, mit Schaltern (Zustand nie nur Farbe), mit mehrzeiligem Text und festen Zeilenbudgets — also alles, was Abschnitt C2.5/C2.6 regelt.

| Änderung | Vorher | Nachher (gemessen) |
|---|---|---|
| Wort **ON** auf dem orangen Schalter (drei Schalter) | Weiß, **2,55 / 2,56 / 2,56 : 1** (1280 × 720), 2,54 / 2,56 / 2,56 bei 1920 × 1080 | Tinte (`surface.base`), **6,68 / 6,62 / 6,62 : 1** (1280 × 800 und 1280 × 720), 6,68 / 6,58 / 6,62 bei 1920 × 1080 — Ziel 4,5:1 bzw. 3:1 erreicht, 3 → 0 Texte unter dem Ziel |
| OFF-Wort | Weiß auf dunklem Schalter (≥ 12:1, wie in den Einstellungen) | unverändert |
| Umbruch der Texte | Zeichenzahl 43 / 34 / 64, Zeilenbudget 2 / 3 / 2, Rest **still verworfen** | gemessene Breite (462 / 387 / 562 Einheiten), `layout.clamp` endet eine zu lange Kopie in „...“, `layout.balanced` verhindert eine Einzelwort-Zeile („you.“ allein trat in der ersten Fassung auf und wurde dadurch gefunden) |
| Textknoten auf dem Screen | 32 | 31 (die Kurztext-Zeile „Resets your kart after 3 seconds stuck.“ passt jetzt in eine Zeile) |
| Randabstand, Überlappung, Abschneiden | 0 / 0 / 0 | 0 / 0 / 0 (alle drei Größen) |
| Fehlerzustand (eine Kopie passt nicht) | verwirft Zeilen | endet in „...“ (Unit-Test; **nativ nicht ausgelöst**, der heutige Text passt) |

Bilder (links vorher, rechts nachher; echte Engine-Aufnahmen, Fokus auf der ersten Karte): `screenshots/package-03/assists-1280x800-before-after.png`, `assists-1280x720-before-after.png`, `assists-1920x1080-before-after.jpg`.

### C4.2 Renn-HUD (Eckblöcke, Zahlen, Safe-Area `hud`)

**Warum:** der wichtigste Screen für gerenderte Glyphhöhen (Schritt 3 des Auftrags: „wichtige HUD-Werte größer“), in 17 Zuständen gemessen, mit eigenem reinem Layoutmodul und vorhandenen Layouttests (`tests/hud_ui.lua`).

| Wert | Vorher | Nachher (gerenderte Versalhöhe bei 1280 × 720 und 1280 × 800 / bei 1920 × 1080) |
|---|---|---|
| Abstand zum Rivalen davor/dahinter (`~13s`, `~3.9s`) | 18 Einheiten, 13,0 px / 19,5 px | **22 Einheiten, 15,9 px / 23,9 px** |
| Tempoeinheit `KM/H` | 20 Einheiten, 14,5 px / 21,7 px | **22 Einheiten, 15,9 px / 23,9 px** |
| Feldgröße `/ 12`, Rundenzahl `/ 7` | 20 Einheiten, 14,5 px / 21,7 px | **22 Einheiten, 15,9 px / 23,9 px** |
| `OFF TRACK` (Warnung neben dem Tempo) | 18 Einheiten | 22 Einheiten (im Rennzustand nicht sichtbar; über den Code, nicht gemessen) |
| Rivalenzeilen (Abstand) | 18 Einheiten | 22 Einheiten; Block oben links 182 → 190, Backing 176 → 186 Einheiten |
| unverändert | Held-Ziffern (Platz 81,6 px, Zeit 40,0 px, Tempo 61,2 px), Beschriftungen 18 Einheiten (13,0 px), Boxenassistent (zwei Zeilen im 310 × 52-Band; die Breite bei 22 Einheiten wurde nicht belegt), Callouts, Groove |

Gemessen in den 17 Zuständen: weiterhin 0 abgeschnitten, 0 näher als 21,6 Einheiten am Rand, 0 Überlappung, kleinste Versalhöhe 13,01 px (bei 1280 × 720 und 1280 × 800). Die HUD-Stufe `hud` hat 0 Randverletzungen im Rennzustand (alle Eckblöcke liegen in den 52/38 Einheiten). Der **Kontrast** der HUD-Texte über der bewegten 3D-Szene wird nur als Schätzung geführt (C2.6): im ruhigen Rennzustand liegt der kleinste Wert bei 4,3–5,0:1 (vorher 4,6–4,8:1; der Rivalenname „NIA SOLARA“ 4,32:1 bei 1280 × 720 über hellem Hintergrund), in den kurzlebigen Callouts schwankt die Schätzung zwischen Läufen (1,0–4,0), weil der Text beim Foto schon ausblendet; **keine Aussage über HUD-Kontrast** über den ruhigen Zustand hinaus.

Bilder: `screenshots/package-03/hud-race-1280x800-before-after.jpg`, `hud-race-1280x720-before-after.jpg`, `hud-race-1920x1080-before-after.jpg`, Ausschnitt `hud-rivals-1280x720-zoom-before-after.jpg`. Die Hintergründe unterscheiden sich (lebende 3D-Szene), die HUD-Blöcke sind die Aussage.

## C5. Messen: reproduzierbar

Entwicklungswerkzeug, nur in Entwicklungs-Builds (`racing.menu_probe=1` + `racing.layout_audit=1`); nichts davon läuft im Spiel.

```
./tools/defold layout-shots [--sizes 1280x800,1280x720,1920x1080] [--cases main_menu,assists,settings_all,type,hud_race,...] [--strict]
RIFF_LAYOUT_LABEL=before|after   # Ordner build/evidence/layout/<label>/<Größe>/<Fall>.png + .json
python3 tools/validation/layout_report.py before after [--out FILE] [--recontrast]   # Vorher/Nachher-Tabellen
python3 tools/validation/run_lua.py tests/ui_layout.lua                                 # reine Regeln, ohne Engine
```

Voraussetzungen wie bei den anderen Aufnahmen: Bildschirm **an und entsperrt** (`10-performance.md` A2), `build/scratch/bin/xvfb-run` im `PATH`. Jeder Fall bootet **einen** Screen direkt (`racing.boot_mode=screen racing.boot_screen=<STATE>`) bzw. ein HUD-Szenario (`racing.hud_preview`), wartet, bis sich alle Textrechtecke 0,25 s lang nicht bewegen, druckt eine `LAYOUT_ITEM`-Zeile je sichtbarem Textknoten und fotografiert erst danach.

**Wie gemessen wird (damit jemand es nachprüfen kann):**
1. *Rechteck:* Position = `gui.get_screen_position` (enthält Gruppen, Skalierungen, Adjust-Modi), Breite = `resource.get_text_metrics` × alle Elternskalierungen × `u`, Höhe = **Tinte** der Glyphen (`layout.ink_rect`: Versalien beginnen an der Grundlinie, Unterlängen darunter), nicht die Zeilenbox der Engine. Dekorative Kopien (Schatten, Extrusion) zählen einmal. Seit dem Folgeauftrag misst das Audit zusätzlich die **Flächen** eines Screens (gefüllte Karten, Panels, Dialogkarte, Chips: mindestens 20 px, nicht gedreht, nicht additiv, kein Hintergrund-Bleed) und die Buttonrechtecke, und meldet Text, der über seine Fläche hinausragt (C8).
2. *Glyphhöhe:* `Schriftgröße × Knotenskalierung × u × Versalhöhe/Em`; die Tabelle C2.4 und die Tests rechnen dasselbe. **Gegenprobe an den Pixeln** (`type`-Fall: Reihen aus H): Pixelreihen der hellen Glyphen im Screenshot mit `magick … -threshold 52% -trim -format %h`.
3. *Kontrast:* Textfarbe und wirksame Deckkraft liest die Engine am Knoten (exakt), aus dem Screenshot kommt nur der Hintergrund (C2.6; im ersten Durchgang wurde der Vordergrund noch aus dem Bild geschätzt). Ein Text ohne Tinte an seinem Rechteck ist „nicht lokalisiert“, ein Shell-Screen mit solchen Texten meldet **keinen** Kontrast (Sicherung; in den Endläufen nie ausgelöst).
4. *Frische:* die Aufnahme wird wiederholt, bis sie sich von den vorigen desselben Falls unterscheidet; sonst `veraltet` und kein Pixelwert (die erste Messung hatte drei identische Einstellungsbilder).

**Gegenproben der Methode (RAN):** Engine-Höhe gegen Screenshot-Pixel der Typseite, Versalhöhe in px (Engine / Bild): 1280 × 800 und 1280 × 720: 13,01 / 13, 15,91 / 15, 17,35 / 17, 32,05 / 32, 40,80 / 41; 1920 × 1080: 19,52 / 19, 23,86 / 24, 26,03 / 26, 48,08 / 49, 61,19 / 61 — alle innerhalb von 1 px (`artifacts/layout/type-specimen.json`). Die Messung fand auch ihre eigenen Fehler: die erste HUD-Messung meldete 38 „Überlappungen“ je Szenario (Schatten-/Extrusionskopien und aneinanderstoßende Teile einer Zahl), eine Messseite überdeckte ihre eigene Untertitelzeile (als Überlappung gemeldet und behoben), und mit festem 1,4-s-Warten meldeten die Einstellungs-Pfeile 1,06:1, weil sie mitten in einer Bewegung gemessen wurden. Ein weiterer Messfehler zeigte sich erst im Folgeauftrag (E-05, C8): der Notfallzweig zählte `view.time` statt des Alters des Aufbaus.

## C6. Tests und Ergebnisse

Rechner: Fedora 44, Radeon 890M (Vulkan, iGPU), Framework-Laptop; Engine = Defold 1.14.1 **DEBUG**; Fenster im verschachtelten Xwayland (`build/scratch/bin/xvfb-run`), Monitor 2560 × 1600 @ 165 Hz. Jeder Engine-Lauf mit Bildschirm **an und entsperrt**.

| Test | Ergebnis |
|---|---|
| Messung vorher/nachher, 31 Fälle × 3 Größen (1280 × 800, 1280 × 720, 1920 × 1080) | **PASS**: 0 abgeschnitten, 0 harte Randverletzungen, 0 Überlappungen, 0 Glyphen < 9 px in **beiden** Ständen; kleinste Versalhöhe 12,38 px; die Pilotwerte (C4) vorher/nachher gemessen |
| Messung 2560 × 1600 (native Auflösung, nur Pilotfälle: Hauptmenü, Driving Assists, Bestätigungskarte, HUD im Rennen) | **PASS** (6 Fälle: Hauptmenü, Driving Assists, Bestätigungskarte, HUD zu zwei Zeitpunkten, Boxenassistent bei HUD SCALE 120 %, vorher und nachher): 0 abgeschnitten, 0 Überlappungen, kleinste Versalhöhe 24,8 px (Display) bzw. 26,0 px (Label); Randverletzungen der Hilfeleiste 6 → 0; HUD-Wert (Rivalen-Abstand, `KM/H`, Feldgröße, Rundenzahl) 26,0 / 28,9 → 31,8 px; Bild: `screenshots/package-03/assists-2560x1600-after-half-size.jpg` |
| Gegenprobe der Methode: Engine-Versalhöhe gegen Screenshot-Pixel (Typseite, 3 Größen × 5 Reihen) | **PASS**, alle innerhalb von 1 px (`artifacts/layout/type-specimen.json`) |
| `tests/ui_layout.lua` | **PASS**, 159 Prüfungen (108. Lua-Modul): Rechteckrechnung, Tinten-Rechteck, gerenderte Glyphhöhe, Randstufen bei 11 Fenstergrößen inkl. 21:9, 3440 × 1440 und Hochformat, Audit (Clip/Rand/zu klein/Überlappung/Kopien/Boxen/Flächen/Text über Fläche), `clamp`, `balanced`, Schalterkontrast, Standard-Dialog und Hilfeleiste in der Stufe |
| `tests/ui_text_fit.lua` (C8) | **PASS**, 307 Prüfungen (109. Lua-Modul): die Schrift-Metrik stimmt mit in der Engine gemessenen Breiten überein (1 %), jede Einstellungszeile, jede Boxenzeile (mit allen zwölf Fahrernamen und jeder Meldung des Beraters), jede Beschreibung (Strecken, Welt, Schwierigkeiten, Assists, Ergebnis-Hinweise, gesperrte Strecken, Statuszeilen) passt in ihre Box ohne "..." |
| `tests/test_ui_layout_rules.py` (8: Schalterwörter, kein Zeichenzahl-Umbruch, eine Quelle der Ränder, fünf Pixel-Kontrast-Prüfungen), `tests/test_ui_rendered_size.py` (7, davon 2 neu: Schrifttabelle in `layout.lua` gegen die Schriftdateien, Desktop-Größen) | **PASS** |
| `tests/hud_ui.lua`, `hud_model`, `hud_map`, `hud_shapes`, `hud_detail`, `setup_model`, `ui_kit`, `ui_contrast`, `pitstop`, `controls_model`, `select_model` | **PASS** (1306 / 180 / 129 / 53 / 23 / 245 / 185 / 58 / 170 / 100 / 49 Prüfungen); die einzige angepasste Zahl: das gepinnte Backing oben links (204 → 214 hoch) |
| `./tools/validate` am Endstand (nach dem Folgeauftrag) | **PASS**, Exit 0, 356 s: `LUA SUITE PASS: 117 modules in 336 s` (darin `UI LAYOUT 159`, `UI TEXT FIT 307`), `VALIDATION PASS: track, licenses, source hashes, 470 Lua files, world config and gameplay`, `Ran 404 tests … OK` |
| `./tools/defold build` | **PASS** (Exit 0) |
| `smoke`, `input-smoke`, `assists-smoke`, `setup-shots`, `select-shots`, `results-shots --cases gold`, `hud-shots --cases live` (je 1280 × 720) | **PASS** (`RUNTIME PASS: …`, `INPUT PASS: …`, `ASSISTS PASS: …`; HUD `live ok, HUD nodes 535`) |
| `pit-shots` (1280 × 800) | **PASS** (alle Boxenzustände; der Lauf dauerte ≈ 20 min statt weniger Minuten, weil der Bildschirm um 22:50 gesperrt wurde, siehe unten) |
| `settings-smoke`, `settings-gamepad-smoke`, `menu-gamepad-smoke` | **NOT VALID**: liefen nach der Bildschirmsperre (22:50:40, `kscreenlocker_greet`); das verschachtelte Xwayland arbeitet dann mit ≈ 1 Bild/s, ein gehaltener Tastendruck wiederholt sich (Fokus sprang um zwei Zeilen) und der Lauf scheitert vor dem eigentlichen Test. `settings-smoke` scheitert zur selben Zeit auch auf dem Stand **vor** dem Folgeauftrag (nachgeprüft mit dem eingefrorenen Vorher-Build). Im ersten Durchgang (Bildschirm entsperrt) bestand `menu-gamepad-smoke`. Wiederholung nach dem Entsperren: `./tools/defold settings-smoke`, `settings-gamepad-smoke`, `menu-gamepad-smoke` — `NOT TESTED` |
| GUI-Knoten (`SHELL_NODES`, `HUD_NODES`, 1280 × 720) | unverändert: Hauptmenü 95, Schwierigkeit 109, Assists 127, Einstellungen 270, Credits 177, Controls 148, Ergebnisse 179, HUD 535; Streckenwahl **153 → 152** (eine Zeile weniger) (`RAN`; Lua-Zeit, Draw Calls und Bildrate wurden **nicht** gemessen: `NOT MEASURED`) |
| nicht ausgeführt | `NOT TESTED`: `coop-*`, `championship-ui-smoke`, `show-review`, `hud-shots --cases preview` (nicht berührt bzw. durch das Audit ersetzt) |
| Semgrep (`tools/validation/security.yml`) auf allen geänderten Dateien | **PASS**: 0 Funde |

**Vorher/Nachher der Shell-Screens:** Hauptmenü, Weltauswahl, Schwierigkeit, Credits, Controls, die QA-Seiten und alle sechs Einstellungs-Kategorien sind **pixelgleich** (`ui_compare.py`: unverändert), obwohl `setup/tokens.lua`, `frame.lua` und das Audit geändert wurden; verändert sind die beiden Piloten und die lebenden 3D-Hintergründe der HUD-Fälle.

## C7. Offen und nicht getestet

Nach dem Folgeauftrag (C8) bleiben: **E-03** (Pfeile der Weltauswahl bei nur einer Welt: Gestaltungsfrage), das **Co-op-HUD** (`coop/hud.lua`, nicht angefasst, nicht gemessen: `NOT TESTED`), **echte Hardware** (Steam Deck / Handheld-Display, TV mit Overscan, Ultrawide nativ: `NOT TESTED`) und die Grenze der Kontrastrechnung (der Hintergrund ist ein Bild der bewegten 3D-Szene, C8.3). Alles andere aus dem ersten Durchgang ist erledigt; die Liste mit Status steht in [11-open-issues.md](11-open-issues.md) Teil E.
**Ausdrücklich nicht Teil dieses Pakets:** Steam-Deck-Leistungspreset, Verified-Aussage, weitere Screens, neue Renderpipeline.

## C8. Folgeauftrag: die offenen Punkte aus dem ersten Durchgang

Auftrag des Projektinhabers nach dem Abschlussbericht: „fix das alles“ — die Rückfrage E-10 (kürzere Texte im Einstellungsschema) ist damit **bestätigt**. Ausgangspunkt `b900aea` (Ende des ersten Durchgangs), gleicher Branch. Jeder Punkt wurde zuerst gemessen, dann geändert und am selben Stand nachgemessen. „Vorher“ = der UI-Stand des ersten Durchgangs (die betroffenen Dateien aus `b56509b`), mit **demselben neuen Audit** gebaut; „nachher“ = Branch-Stand. Beide Stände eingefroren (`build/layout-base-frozen`, `build/layout-after4-frozen`) und bei 1280 × 800, 1280 × 720 und 1920 × 1080 gemessen (2560 × 1600 für fünf Pilotfälle). `game.project`, `game/main`, Eingabebelegung, Gameplay-, KI-, Audio- und Speicherlogik: unverändert. Im Boxen-Bereich ist **ein Meldungstext** geändert (`core/pit/advisor.lua`), keine Logik.

### C8.1 Übersicht

| Punkt | Befund / Ursache | Änderung | Gemessen (vorher → nachher, 1280 × 720 wenn nicht anders genannt) | Status |
|---|---|---|---|---|
| **E-05** Einstellungen: Zeilen ≈ 11 px neben den Glyphen | **Messfehler des Audits, kein Spieldefekt.** Der 9-s-Notfallzweig zählte `view.time`; Ansichten mit behaltener Uhr (Einstellungen, Setup-Screens) laufen über Neuaufbauten weiter, ab der dritten Kategorie maß das Audit 14 ms nach dem Wechsel, mitten im 12-px-Slide des Panels (`settings/screen.lua:63`). | Alter des **Aufbaus** statt `view.time` (`shell.gui_script`) | Kontrast aller sechs Kategorien gemessen, kleinster Wert je Kategorie: audio 7,48, controls 7,48, graphics 7,78, gameplay 7,48, accessibility 7,27, credits 7,58; vorher drei Kategorien `NOT MEASURED` | **ERLEDIGT** |
| **Messgrenze** Karten, Panels, Dialoge, Fokusrahmen | das Audit sah nur Text und Buttons | `layout_audit` misst auch **Flächen** (Karten, Panels, Dialogkarte, Chips; 20 px Mindestgröße, ohne Hintergrund-Bleed, Glows und gedrehte Linien) und meldet Text, der über die Fläche hinausragt (Abdeckung der Flächen unter dem Text zusammen genommen: ein Schalter besteht aus Bahn plus zwei Enden) | in den 47 Fällen 154 Buttonrechtecke und 316 Flächenrechtecke gemessen; Text über Fläche hinaus **0 → 0**, abgeschnitten 0 → 0 | **ERLEDIGT** |
| **Messgrenze** Kontrast ist eine Schätzung | der Vordergrund wurde aus dem Bild geschätzt (glatte Schrift 3–13 % zu niedrig) | die Engine liefert **Textfarbe und wirksame Deckkraft** je Knoten; aus dem Bild kommt nur der Hintergrund (Median des Rings) plus ein Worst-Case-Wert (90./10. Perzentil); ausblendende Texte (Deckkraft < 0,5) werden nicht beurteilt | Kontrast ist eine Rechnung mit exaktem Vordergrund; Texte ohne Tinte am Rechteck: 0 | **ERLEDIGT** (der Hintergrund bleibt über der bewegten 3D-Szene eine Messung eines Bildes, C8.3) |
| **Hilfeleiste** (neu gefunden) | die Flächenmessung fand die **Tastenkappen** der Hilfeleiste 17 Einheiten über dem Fensterrand, unter der harten Grenze von 21,6 (auf jedem Shell-Screen) | `frame.FOOTER` 30 → **35**, `frame.KEYCAP_H` = 26; die drei Stellen, die die Leiste bauen (`chrome`, `setup/flow`, `results/reveal`), lesen die Konstante | Randverletzungen (harte Grenze), alle 47 Fälle: **67 → 0** (1280 × 800 und 1920 × 1080 ebenso; 2560 × 1600: 6 → 0) | **ERLEDIGT** |
| **E-10** gekürzte Beschriftungen | `REDUCED BRIGHT EFFEC...`: **Fehler in `controls.fit`** — ein auf genau 245 verkleinerter Text misst 245,00000000000003 und verlor Buchstaben; die zwei Unterzeilen (REDUCED MOTION, VIEW CREDITS) und die Statuszeile der Strecken („Top 3 earns a trophy and unlocks Cathedral of Ash.“, 410 Einheiten in 311) sind wirklich zu breit | `fit` vergleicht mit Toleranz (das Label bleibt unverändert und passt mit 18,9 Einheiten); Unterzeilen „Calmer menus and race HUD“ (Schema, bestätigt) und „People, tools and licences“; Streckenzeile „Top 3 unlocks Cathedral of Ash.“ | mit „...“ gekürzte Texte in den Shell-Zuständen: **4 → 0** | **ERLEDIGT** |
| **E-04** Boxenassistent | die erste Zeile stand bei 18 Einheiten; die längste Meldung („TYRE DAMAGE - PIT RECOMMENDED“) war schon dort **319** Einheiten breit, also breiter als Band (310) und Cluster (240) — ein latenter Überlauf | Wertstufe 22 Einheiten mit `maxw` 266 (schrumpft bis 18, nie gekürzt), Band und Cluster 280 (bei HUD SCALE 120 % die größte Breite ohne Kollision mit dem Mittelblock `C`), Meldung „TYRE DAMAGE - PIT ADVISED“ (253 Einheiten bei 18) | „RAIN TYRES RECOMMENDED“: 13.01 px / 250.0 Einheiten breit → 13.85 px / 266.0; alle bekannten Zeilen passen (C8.3) | **ERLEDIGT** |
| **E-01** Zeichenzahl-Umbruch in vier Dateien | `difficulty/detail.lua`, `track_select/track.lua` (zwei Stellen), `track_select/world.lua`, `results/upnext.lua` (zwei Stellen) | `layout.paragraph` (gemessener Umbruch, Witwenkontrolle, höchstens N Zeilen); `widgets.wrap` **gelöscht** | `tests/ui_text_fit.lua`: jede echte Beschreibung (Strecken, Welt, Schwierigkeiten, Assists, Ergebnis-Hinweise, gesperrte Strecken) passt ohne „...“ in ihre Box; nativ: Weltwahl, alle fünf Streckenstufen und die drei Ergebnisseiten gemessen | **ERLEDIGT** |
| **E-02** Controls-Hinweise | die Spalte des **anderen** Geräts stand bei Deckkraft 0,55: gedimmte Worte 3,7:1 | `controls/model.lua` `DIM` = 0,72 (aktive Spalte 9,2:1) | Controls: Kontrast min / verfehlt **3,69 / 9 → 5,39 / 0** | **ERLEDIGT** |
| **HUD-Kontrast** (neu gefunden) | mit exakter Textfarbe maßen Rivalenname und `KM/H` bis 4,4:1 gegen den Median des Hintergrunds | neues HUD-Token `soft` (halbwegs zwischen sekundär und primär) für Rivalennamen und `KM/H`; `tests/ui_contrast.lua` prüft es gegen den Scrim | ruhiger Rennzustand, kleinster Wert bei 1280 × 800 / 1280 × 720 / 1920 × 1080 / 2560 × 1600: vorher 4,91 / 4,41 / 4,62 / 6,57 → nachher 6,01 / 5,18 / 5,14 / 5,26 | **ERLEDIGT** (Median-Hintergrund; Grenzen C8.3) |
| **E-06** HUD SCALE 90 / 110 / 120 % | nur Unit-Tests | Entwicklungsschalter `racing.hud_scale`; native Fälle für 90 / 110 / 120 % (Rennen) und 120 % (Boxenassistent, Zielkarte, drei Callouts) | C8.2: 0 abgeschnitten, 0 Randverletzungen, 0 Überlappungen in allen Fällen und Größen | **ERLEDIGT** (Co-op-HUD: `NOT TESTED`) |

### C8.2 Gesamtbild und HUD SCALE

Alle Fälle des ersten Durchgangs plus die neuen (Ergebnisseiten, Streckenstufe, HUD SCALE): 47 Fälle je Größe.

| Größe | Fälle | Textknoten | Button- / Flächenrechtecke | abgeschnitten | Rand < 21,6 Einheiten | Überlappung | Text über Fläche hinaus | Glyphen < 9 px | kleinste Versalhöhe | veraltete Bilder |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1280x800 | 47 | 1631 → 1626 | 154 / 316 | 0 | 67 → 0 | 0 | 0 | 0 | 11,71 px | 0 |
| 1280x720 | 47 | 1629 → 1626 | 154 / 316 | 0 | 67 → 0 | 0 | 0 | 0 | 11,71 px | 0 |
| 1920x1080 | 47 | 1629 → 1626 | 154 / 336 | 0 | 67 → 0 | 0 | 0 | 0 | 17,57 px | 0 |
| 2560x1600 | 6 | 156 | 12 / 32 | 0 | 6 → 0 | 0 | 0 | 0 | 24,77 px | 0 |

Die Textknoten sinken (1629 → 1626), weil gemessene Umbrüche Zeilen zusammenfassen. Bei 2560 × 1600 laufen nur die fünf Pilotfälle. Die kleinste Versalhöhe ist HUD SCALE 90 % (11,7 px, über Valves 9 px, unter den bevorzugten 12 px — die Spielerwahl ist ausdrücklich kleiner); ohne diese Wahl bleibt es bei 12,38 px (Anzeigeschrift, Hauptmenü) bzw. 13,0 px (18-Einheiten-Text).

HUD SCALE (nachher; vorher war die Auswertung dieser Fälle ebenfalls frei von Befunden):

| Fall (HUD SCALE) | 1280x800 | 1280x720 | 1920x1080 |
|---|---|---|---|
| 90 %, Rennen | 26 Texte, kleinste 11,7 px, abgeschnitten/Rand/Überlappung 0/0/0 | 26 Texte, kleinste 11,7 px, abgeschnitten/Rand/Überlappung 0/0/0 | 26 Texte, kleinste 17,6 px, abgeschnitten/Rand/Überlappung 0/0/0 |
| 100 %, Rennen (zum Vergleich) | 26 Texte, kleinste 13,0 px, abgeschnitten/Rand/Überlappung 0/0/0 | 26 Texte, kleinste 13,0 px, abgeschnitten/Rand/Überlappung 0/0/0 | 26 Texte, kleinste 19,5 px, abgeschnitten/Rand/Überlappung 0/0/0 |
| 110 %, Rennen | 26 Texte, kleinste 14,3 px, abgeschnitten/Rand/Überlappung 0/0/0 | 26 Texte, kleinste 14,3 px, abgeschnitten/Rand/Überlappung 0/0/0 | 26 Texte, kleinste 21,5 px, abgeschnitten/Rand/Überlappung 0/0/0 |
| 120 %, Rennen | 26 Texte, kleinste 15,6 px, abgeschnitten/Rand/Überlappung 0/0/0 | 26 Texte, kleinste 15,6 px, abgeschnitten/Rand/Überlappung 0/0/0 | 26 Texte, kleinste 23,4 px, abgeschnitten/Rand/Überlappung 0/0/0 |
| 120 %, Boxenassistent | 28 Texte, kleinste 15,6 px, abgeschnitten/Rand/Überlappung 0/0/0 | 28 Texte, kleinste 15,6 px, abgeschnitten/Rand/Überlappung 0/0/0 | 28 Texte, kleinste 23,4 px, abgeschnitten/Rand/Überlappung 0/0/0 |
| 120 %, Zielkarte | 30 Texte, kleinste 15,6 px, abgeschnitten/Rand/Überlappung 0/0/0 | 30 Texte, kleinste 15,6 px, abgeschnitten/Rand/Überlappung 0/0/0 | 30 Texte, kleinste 23,4 px, abgeschnitten/Rand/Überlappung 0/0/0 |
| 120 %, Callout LAP | 30 Texte, kleinste 15,6 px, abgeschnitten/Rand/Überlappung 0/0/0 | 30 Texte, kleinste 15,6 px, abgeschnitten/Rand/Überlappung 0/0/0 | 30 Texte, kleinste 23,4 px, abgeschnitten/Rand/Überlappung 0/0/0 |
| 120 %, Callout GAINED | 30 Texte, kleinste 15,6 px, abgeschnitten/Rand/Überlappung 0/0/0 | 30 Texte, kleinste 15,6 px, abgeschnitten/Rand/Überlappung 0/0/0 | 30 Texte, kleinste 23,4 px, abgeschnitten/Rand/Überlappung 0/0/0 |
| 120 %, Callout FINAL LAP | 30 Texte, kleinste 15,6 px, abgeschnitten/Rand/Überlappung 0/0/0 | 30 Texte, kleinste 15,6 px, abgeschnitten/Rand/Überlappung 0/0/0 | 30 Texte, kleinste 23,4 px, abgeschnitten/Rand/Überlappung 0/0/0 |

### C8.3 Einzelheiten und Grenzen

**Boxenassistent.** Die erste Zeile ist Wertstufe (22 Einheiten) und schrumpft auf `PIT_LINE_W` = 266 Einheiten, nie unter 18; `tests/ui_text_fit.lua` prüft alle bekannten Zeilen (Maschinenwörter, „BOX nn / <Fahrer>“ für alle zwölf Fahrer, jede Meldung des Beraters aus dem Quelltext, die Reifenzeilen) gegen die Schrift. Die breitesten, mit der gezeigten Größe:

| Zeile | Breite bei 22 | Breite bei 18 | gezeigt mit |
|---|---:|---:|---:|
| FROST TYRES RECOMMENDED | 323 | 264 | 18,1 Einheiten |
| SPEED TYRES RECOMMENDED | 321 | 263 | 18,2 Einheiten |
| TYRE DAMAGE - PIT ADVISED | 309 | 253 | 18,9 Einheiten |
| RAIN TYRES RECOMMENDED | 306 | 251 | 19,1 Einheiten |
| PIT ENTRY APPROACHING | 276 | 226 | 21,2 Einheiten |
| BOX 07 / RHYTHM KAUR (längster Fahrername) | 261 | 214 | 22,0 Einheiten |

Das Band (280 Einheiten) liegt links von Tempo-Block und Hilfeleiste frei; bei HUD SCALE 120 % endet der Mittelblock `C` 336 Einheiten links vom Rand, das Band braucht 280 × 1,2 = 336: genau diese Breite ist die Grenze (`tests/hud_ui.lua`, `layout.extent.BR`).

**Kontrast des HUD.** Vordergrund exakt, Hintergrund aus dem Bild: derselbe Text über der **bewegten** 3D-Szene misst in zwei Läufen verschieden (z. B. „RIFF 2  RELEASE“ bei 2560 × 1600: 5,0 → 3,4, obwohl dieser Text unverändert ist), der Worst-Case-Wert (90. Perzentil) liegt über hellen Stellen der Szene bei 1,0–1,9. Das HUD verlässt sich dort auf Umriss und den weichen Schatten hinter den Eckblöcken, nicht auf die Textfarbe allein. Belastbar ist der **Median im ruhigen Zustand** (oben), nicht jede Szene.

**Was bleibt (Teil E):** E-03 (Pfeile der Weltauswahl bei nur einer Welt, Gestaltung), E-06 Co-op-HUD, E-07 echte Hardware (Steam Deck, TV, Ultrawide) `NOT TESTED`, E-08 Rest (der Hintergrund des Kontrasts ist ein Bild, nicht jeder Spielstand, keine künstlich verlängerten Namen — wohl aber jede Katalog-Zeichenkette in `tests/ui_text_fit.lua`).

### C8.4 Welche Screens sich ändern

Wegen der 5 px höheren Hilfeleiste sind **alle** Shell-Screens mit Hilfeleiste im Vorher/Nachher nicht mehr pixelgleich (21 von 22 Nicht-HUD-Fällen bei 1280 × 720; nur das Hauptmenü mit seiner eigenen Fußzeile bleibt gleich). Sichtbar inhaltlich ändern sich: Controls (andere Spalte heller), Streckenstufe (Statuszeile), Einstellungen/ACCESSIBILITY (Beschriftung nicht mehr gekürzt, REDUCED MOTION-Unterzeile), Einstellungen/CREDITS (Unterzeile), der Boxenassistent und die Wertstufe im HUD. Bilder: `screenshots/package-03-followup/`, Index in [09-visual-comparison.md](09-visual-comparison.md) Teil D.
