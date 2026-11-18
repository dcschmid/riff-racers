# 09 — Visuelle Baseline (Umsetzungspaket 00, Teil A) und Vorher/Nachher-Vergleich (Sprint 2, Teil B)

Stand: 2026-11-13. **Teil A** ist die Vorher-Baseline dieses Pakets: Bilder des Standes `main @ 9c41263` bei 1280×800, 1280×720 und 1920×1080, zum Vergleich mit späteren UI-Paketen. **Teil B** (unten, unverändert) ist der Vorher/Nachher-Vergleich aus Sprint 2 und gehört zu einem früheren Stand.
Teil A enthält **keine** Nachher-Bilder und **keine** Pixelvergleiche, nichts darin ist eine Aussage über Verbesserung.

## A1. Wie die Bilder entstanden

| Punkt | Angabe |
|---|---|
| Spielstand | Spiel-/UI-Code von `main @ 9c41263` (Branch `ui-ux-sprint-2-package-00-baseline`: dazu nur Dokumentation und drei Test-Werkzeuge, siehe 11 A1). Das Versionskürzel auf dem Titelbild („Demo v0.1.0-dev **d152231**") ist der Branch-HEAD zur Aufnahmezeit, **nicht** `9c41263`. |
| Rechner, Anzeige | Fedora 44, Radeon 890M (Vulkan, iGPU), Framework-Laptop; Spielfenster in verschachteltem Xwayland (privates Display, Monitor 2560×1600 @ 165 Hz), DEBUG-Engine, vsync an |
| Größen | **1280×800**, **1280×720**, **1920×1080** (Fenstergröße über `racing.menu_window`); kein Steam-Deck-Profil |
| Zeitraum | 2026-11-13 02:09 – 11:30, **nur Läufe mit gültiger Anzeige** (Anzeigewache, siehe [10-performance.md](10-performance.md) A2): Bilder aus verworfenen Versuchen wurden durch den wiederholten Lauf überschrieben oder nicht verwendet; Bilder des ersten Durchgangs vom 2026-11-12 Abend werden **nicht** verwendet (01 Abschnitt 10.1) |
| Aufnahme | `./tools/defold title-shots / menu-shots / select-shots / setup-shots / shell-shots / results-shots / coop-shots / hud-shots --cases live,preview / pit-shots / show-review --sizes <Größe>`: jede Probe fotografiert mit `import -window root` das Wurzelfenster des privaten X-Displays |
| Rohbilder | `build/evidence/<Probe>/<Größe>/*.png` (**lokal, nicht im Repository**; `show-review` einschließlich MP4 = 385 MB) |
| Blätter in diesem Ordner | [`screenshots/baseline-9c41263/`](screenshots/baseline-9c41263/): JPEG-Kontaktbögen (Qualität 68–78, Kachelbreite 300–420 px, Dateiname als Beschriftung) und 18 Einzelbilder (JPEG 78). **8,4 MB** zusammen. Die JPEG-Stufe macht sie **nicht pixelgenau**; Maßangaben und feine Kontraste daraus sind nicht belastbar. `index.json` führt jede Kachel und alle Gruppen identischer Bilder. |
| Erzeugung der Blätter | `artifacts/measure/` enthält die Messskripte; das Blatt-Skript (`curate.py`, ImageMagick `montage`) ist ein einmaliges Hilfsskript im Scratchpad dieser Sitzung und **nicht** im Repository |

## A2. Grenzen der Aussagekraft (zuerst lesen)

1. **Dateiname ≠ gezeigter Zustand.** Die Probes lösen die Aufnahme kurz nach der Eingabe aus; Fokus- und Dialogübergänge sind dann teils noch nicht sichtbar. **37 Gruppen byte-identischer Bilder (zusammen 80 Dateien) in 24 Blättern** unter verschiedenen Namen (vollständig in `index.json` unter `identical_groups`). Wo dasselbe Bild für zwei Zustände steht, ist **höchstens einer** davon belegt.
   Von Hand gesehene Fälle (1280×800): `co-op-selected` zeigt den Fokus noch auf dem ersten Eintrag (Übergang); `difficulty-focus-back` zeigt DRIVING ASSISTS im Fokus (identisch mit `difficulty-focus-driving-assists` und `difficulty-assists-from-setup`);
   `pause-confirm-track-select` zeigt den RETRY-Dialog „RESTART THE RACE?" (identisch mit `pause-confirm-retry`); `pause-confirm-main-menu-yes-focus` zeigt den Fokus auf KEEP RACE statt auf YES (identisch mit `pause-confirm-main-menu`); in der Co-op-Lobby sind `lobby-p1-ready` und `lobby-p1-joined`
   identisch (beide „NOT READY") sowie `lobby-p1-left` und `lobby-controller-connected` (beide ohne Spieler 1). Die Logik der Probes (Knoten, Zustandsmarker) bestand trotzdem; es ist eine Eigenschaft der Aufnahme, kein Befund am Spiel. Das gleiche Muster nennt Teil B für die Streckenwahl in Sprint 2.
2. **Lebender 3D-Hintergrund** (Showcase-Kamera schwenkt, Lichter wandern): Bilder desselben Zustands unterscheiden sich im Hintergrund, auch ohne UI-Änderung.
3. **Intro-Zwischenbilder fehlen:** `intro-4-punk`, `intro-5-funk`, `intro-6-collapse`, `intro-7-impact`, `intro-9-tagline` werden in allen drei Größen mit „SKIPPED late frame" (1,2–5,9 s zu spät) nicht aufgenommen (R-17). Es gibt nur `intro-1-open` und `intro-8-logo`.
4. **Nicht einzeln durchgesehen:** die Blätter `settings-*`, `hud-preview-*` und alle Blätter bei 1280×720 und 1920×1080 außer dem Hauptmenü. Von Hand angesehen wurden die 1280×800-Blätter `title-menu`, `select`, `setup`, `shell-pause-credits`, `results`, `hud-live`, `coop`, `pit`, `show-review` und die Hauptmenü-Einzelbilder bei 1280×720 und 1920×1080
   (Letztere zeigen dieselbe linksbündige Anordnung wie bei 1280×800, nichts abgeschnitten). **Eine systematische Prüfung auf abgeschnittene Texte oder Überlappungen bei 1280×720 und 1920×1080 wurde nicht durchgeführt (`NOT TESTED`).**
5. **Pit-Bilder:** `pit-shots` meldet 9/9 Zustände, die Bilder `01-racing` bis `04-speed-zone` sind aber visuell gleich (kein sichtbarer Boxen-Assistent); nur `05-service` bis `07-released` zeigen einen anderen Bildinhalt. Die Pit-HUD-Zustände sind in diesen Bildern **nicht belegt**.
6. **Co-op-Lobby:** im Feld „Connected Devices" steht ein zusätzliches „CONTROLLER 1 – UNMAPPED". Das ist das Tastaturmodul des Rechners als Gamepad 0 (siehe 01 Abschnitt 10.3), **kein Fehler des Spiels** und auf Rechnern ohne dieses Gerät nicht zu sehen.
7. Erkennbar in den Bildern, bereits im Code geführt: tote Hinweise „Y / TAB FULL RESULTS" (Ergebnis-Footer) und „Y / TAB FULL STANDINGS" (Finale) (R-07).

## A3. Bildindex je Bildschirm

Alle Dateien unter `screenshots/baseline-9c41263/`; `<Größe>` ∈ {1280x800, 1280x720, 1920x1080}. „Zustände" nennt, was die Kacheln tragen (nach Dateinamen der Probe); die Grenzen aus A2 gelten.

| Bildschirm | Blatt / Einzelbild | Quelle | Zustände (Kacheln) |
|---|---|---|---|
| INTRO, TITLE, MAIN_MENU | `title-menu-<Größe>.jpg`, `single-main-menu-main-menu-<Größe>.jpg` | `title-shots`, `menu-shots` | intro-1-open, intro-8-logo, title, title-leaving, main-menu, co-op-selected, returned (7) |
| TRACK_SELECT (Welt, Strecke) | `select-<Größe>.jpg`, `single-select-fresh-track-1-unlocked-<Größe>.jpg` | `select-shots` | **Leer/Neu:** fresh-world, fresh-track-1-unlocked; **gesperrt:** fresh-track-2-locked, fresh-locked-confirm-shake, fresh-track-2-focus-change-world; **Fortschritt:** mixed-world, mixed-track-1-bronze/2-silver/3-best-5th/4-locked; **alles Gold:** perfect-world-all-gold, perfect-track-5-gold (12) |
| DIFFICULTY, ASSISTS | `setup-<Größe>.jpg`, `single-setup-difficulty-default-<Größe>.jpg` | `setup-shots` | difficulty-default, -focus-start-race/-back/-driving-assists, -selected-warm-up/-opening-act/-legendary-set, -assists-from-setup; assists-default/-recovery-off/-both-off/-focus-back, settings-from-settings; **Fehlerzustand:** rebuild-save-failed (orange Hinweis „Settings apply now; saving is unavailable.") (14) |
| PAUSE (Dialoge), HELP, CREDITS | `shell-pause-credits-<Größe>.jpg`, `single-shell-pause-menu-<Größe>.jpg` | `shell-shots` | pause-menu, **Dialoge:** pause-confirm-retry/-track-select/-main-menu/-main-menu-yes-focus; pause-controls-keyboard (HELP), pause-settings, pause-settings-assists-focus; credits-01, -third-party-list, -detail-01, -license-01-01 (12) |
| SETTINGS | `settings-<Größe>.jpg` | `shell-shots` (Fall `settings`) | audio, audio-scrolled, controls-general, keyboard-bindings, controller-bindings, graphics-auto, gameplay, accessibility, credits-action (9); **nicht einzeln durchgesehen** |
| RESULTS (solo) | `results-<Größe>.jpg`, `single-results-gold-p1-final-<Größe>.jpg` | `results-shots` | 1280×800: gold-p1-t1, gold-p1-final, gold-p2-final (Performance), gold-p3-final (Was kommt), silver/bronze/fail12/last12-p1-final, gold-next-track-setup, gold-back-in-track-select, fail12-track-select-after-fail (11); bei 1280×720 und 1920×1080 nur `gold` (6) |
| COOP_LOBBY | `coop-<Größe>.jpg` | `coop-shots` (nach Probe-Fix) | lobby-empty, -p1-joined, -p1-ready, -p1-unready, -p1-left, -controller-connected (6) |
| RACE (HUD) | `hud-live-<Größe>.jpg`, `single-hud-live-racing-a-<Größe>.jpg` | `hud-shots --cases live` | live-countdown-a, live-go, live-racing-a/-b, live-pause, live-resume, live-intro-covered, live-retry-countdown (8) |
| HUD-Szenarien | `hud-preview-1-<Größe>.jpg`, `hud-preview-2-<Größe>.jpg` | `hud-shots --cases preview` | 17 Szenarien in 2 Blättern (18 + 16 Kacheln); **nicht einzeln durchgesehen** |
| Boxen-Assistent (HUD) | `pit-1280x800.jpg` (nur 1280×800) | `pit-shots` | 01-racing, 02-requested, 03-entry, 04-speed-zone, 05-service, 06-release, 07-released (siehe A2.5) |
| CHAMPIONSHIP (Auswahl, Welt, Tabelle, Podium), CEREMONY, CAREER, Trophäe | `show-review-<Größe>.jpg` | `show-review` (9 Fälle, nach Probe-Fix) | selection, world, standings, standings-ranking-move, results-t1/-final (Podium), career, trophy, ceremony-act1/-crane/-lift/-hold/-final, ai-ceremony-final, missing-ceremony-act1/-final (16); `ceremony-lift` = `ceremony-hold` (identisch), bei 1920×1080 `hold` = `final` |

**Leere/Fehler/Dialog-Zustände mit Bild:** leerer Spielstand (select fresh-*, Lobby-empty, Hauptmenü „0 FANS"), gesperrte Strecken, Speicher-Fehlerhinweis (setup rebuild-save-failed), Bestätigungsdialoge der Pause (mit den Einschränkungen aus A2.1), Co-op „Controller verbunden / NOT READY".
**Ohne Bild (nicht aufgenommen oder nicht zu erreichen):** RACE_LOADING und RACE_INTRO als eigene Bilder (nur `live-intro-covered`), RECONNECT, die vier Rewind-Screens, Lade-Fehler, Software-GPU-Banner, Speicherfehler außer dem einen, QUIT-Pfad, Credits-Reader (nur Teilansicht), Co-op-Select (Bilder liegen lokal in `build/evidence/coop/`, nicht in den Blättern), Co-op-Rennen und -Ergebnisse, Meisterschafts-Hub mit laufender Serie in anderen Größen, DISPLAY MODE-Dialoge.

## A4. Reproduzieren

```
./tools/defold title-shots  --sizes 1280x800,1280x720,1920x1080
./tools/defold menu-shots   --sizes 1280x800,1280x720,1920x1080
./tools/defold select-shots --sizes 1280x800,1280x720,1920x1080
./tools/defold setup-shots  --sizes 1280x800,1280x720,1920x1080
./tools/defold shell-shots  --sizes 1280x800,1280x720,1920x1080
./tools/defold results-shots --sizes 1280x800                      # + --sizes 1280x720,1920x1080 --cases gold
./tools/defold coop-shots   --sizes 1280x800,1280x720,1920x1080
./tools/defold hud-shots    --sizes 1280x800,1280x720,1920x1080 --cases live,preview
./tools/defold pit-shots    --sizes 1280x800
RIFF_SHOW_EVIDENCE="$PWD/build/evidence/show-review" ./tools/defold show-review --sizes 1280x800   # sonst Zielordner ~/Downloads (R-23)
```

Voraussetzung: Bildschirm **an und entsperrt** (10-performance.md A2), `xvfb-run` ist auf diesem Rechner nicht installiert (Shim `build/scratch/bin/xvfb-run` mit verschachteltem Xwayland, siehe `artifacts/measure/display-guarded-chain.sh`). Jede Probe schreibt nach `build/evidence/<Probe>/<Größe>/` und überschreibt dort ältere Bilder.

---

# Teil B — Vorher/Nachher-Vergleich Sprint 2 (unverändert übernommen, Stand `406a0d0` gegen `ui-ux-sprint-2`)

Stand: 2026-11-12. **Vorher** = `game/` aus `main @ 406a0d0`; **Nachher** = Branch `ui-ux-sprint-2` mit allen vier Paketen. Beide Sätze wurden in **einem kontrollierten Durchgang** mit denselben Probes,
derselben Maschine (Radeon 890M, Vulkan, verschachteltes Xwayland, vsync an) und nacheinander erzeugt (`select-shots`, `menu-shots`, `shell-shots --cases settings` je 1280×800 / 1280×720 / 1920×1080;
`setup-shots --cases difficulty` und `results-shots --cases gold` bei 1280×800). Die Blätter wurden mit `tools/validation/ui_compare.py` erzeugt (Spalten: vorher | nachher | geänderte Pixel).

Warum ein zweiter Durchgang: Der erste Nachher-Lauf schrieb in dieselben Zielordner wie die ursprüngliche Baseline und überschrieb sie. Die in [01-ui-audit.md](01-ui-audit.md) beschriebenen Befunde wurden vorher
an den frischen Originalbildern gelesen (Zeitstempel 10:12–10:54); die hier gezeigten Vorher-Bilder sind die Neuaufnahme des Ausgangscodes.

## 1. Zahlen

122 Bildpaare, **90 geändert, 32 unverändert** (Schwelle 0,05 % der Pixel). Davon sind die geänderten Paare nicht alle Design-Änderungen:

| Ursache der Änderung | Beispiele | Wie erkennbar |
|---|---|---|
| **Absichtliche Änderung** | Weltauswahl (Kopfleiste der Vorschau, „NEXT UP"), Footer-Warnung, Settings-Kopfzeile | Blätter unten |
| **Lebender 3D-Hintergrund** | alle Screens vor dem Showcase (Kamera schwenkt, Lichter wandern); 0,6–3 % geänderte Pixel auch ohne UI-Änderung | geänderte Pixel verteilt über den Hintergrund |
| **Aufnahme-Timing der Probe** | Streckenwahl `mixed-track-*`, `perfect-track-5-gold` (11–29 % geändert) | siehe Warnung |

> **Warnung zur Aussagekraft der Streckenwahl-Bilder.** In beiden Sätzen schreibt die Probe für mehrere Dateinamen **denselben Bildinhalt** (identische Dateigröße, z. B. `mixed-track-2-silver.png` und `mixed-world.png`):
> der Screenshot entsteht, bevor der Bildschirmwechsel sichtbar ist. Die Paare `select/*/mixed-track-*` sind deshalb **keine Vorher/Nachher-Aussage** und werden hier nicht verwendet. Das ist ein Zeitverhalten der
> Probe in der verschachtelten Umgebung, keine Eigenschaft des Spiels (die Logik prüft `SELECT SHOTS … max nodes` und besteht in beiden Sätzen mit gleichen Werten). Die Probe sollte künftig auf den sichtbaren Zustand
> warten (siehe [11-open-issues.md](11-open-issues.md)).

## 2. Weltauswahl, Zustand „Perfect World" (A-01, A-02, A-03)

Vorher überlagern sich Chip „ALL GOLD – PERFECT WORLD" und Caption zu unlesbarem Text; nachher stehen beide auf einem dunklen Streifen, der Chip rechtsbündig.

**1280×800** (Steam-Deck-Referenz):
![Weltauswahl Perfect World 1280×800](screenshots/select__1280x800__perfect-world-all-gold-compare.png)

**1280×720**:
![Weltauswahl Perfect World 1280×720](screenshots/select__1280x720__perfect-world-all-gold-compare.png)

**1920×1080**:
![Weltauswahl Perfect World 1920×1080](screenshots/select__1920x1080__perfect-world-all-gold-compare.png)

## 3. Weltauswahl, gemischter Fortschritt (A-02, A-03)

Vorher: Gold auf dem hellen Billboard unlesbar, „NEXT UPCATHEDRAL CIRCUIT". Nachher: Streifen hinter der Caption, Abstand im Panel.

![Weltauswahl gemischt 1280×800](screenshots/select__1280x800__mixed-world-compare.png)
![Weltauswahl gemischt 1920×1080](screenshots/select__1920x1080__mixed-world-compare.png)

## 4. Settings (A-04, A-07)

Vorher: dekorative Balken liegen über dem Speicherstatus oben rechts, und die Footer-Zeile „UNMAPPED INPUT DEVICE / SETTINGS > CONTROLS" steht dauerhaft. Nachher: beides weg;
die Unterzeile von DISPLAY MODE bleibt vollständig („Fullscreen or window"). Der Wert FULLSCREEN erscheint unverändert, `BORDERLESS` erscheint nur auf einem Rechner mit passendem Fenstermanager.

![Settings 1280×800](screenshots/settings__1280x800__graphics-auto-compare.png)
![Settings 1280×720](screenshots/settings__1280x720__graphics-auto-compare.png)
![Settings 1920×1080](screenshots/settings__1920x1080__graphics-auto-compare.png)

## 5. Hauptmenü, Schwierigkeit, Ergebnisse (nur Footer)

Hier ändert sich nichts außer der Footer-Zeile. **Wichtig für die Lesart:** Die Warnzeile hing im Ausgangscode an einem einzigen Ereignis des Tastaturmoduls des Entwicklerrechners (die Engine meldet es als Gamepad 0); Messung über alle 42 Bilder bei 1280×800 (Zählung heller Cyan-Pixel im Textbereich der Fußzeile, eine Heuristik): **vorher 42 von 42 mit Warnzeile, nachher 0 von 42**.
Ein Pixel-Diff beweist hier nur „Zeile da / nicht da"; der Mechanismus ist in [07-menu-improvements.md](07-menu-improvements.md) und [11-open-issues.md](11-open-issues.md) (A-04) erklärt.

![Hauptmenü 1280×800](screenshots/main-menu__1280x800__main-menu-compare.png)
![Schwierigkeit 1280×800](screenshots/setup__1280x800__difficulty-default-compare.png)
![Ergebnisse 1280×800](screenshots/results__1280x800__gold-p1-final-compare.png)

Knotenzahlen (Beleg, dass die Zeile wirklich fehlt): Hauptmenü 96 → 95, Settings 271 → 270, Difficulty 129 → 128, Ergebnisse 147 → 146 ([10-performance.md](10-performance.md)).

## 6. Renn-HUD (Vector-Font-Pilot, aus; in Paket 18 zurückgebaut, die pixelgleiche Messung steht in [06-vector-fonts.md](06-vector-fonts.md) Teil B)

Das ausgelieferte HUD ist bildidentisch zum Vorher-Stand (Pilot aus). Zwei Aufnahmen desselben Szenarios mit SDF-Ziffer und mit Vector-Ziffer (nicht pixelgleich, da Rennposition und Hintergrund zwischen den Läufen variieren, siehe [06-vector-fonts.md](06-vector-fonts.md)):

![HUD SDF](screenshots/hud-1280x800-sdf-live-racing.jpg)
![HUD Vector (Pilot)](screenshots/hud-1280x800-vector-live-racing.jpg)

## 7. Nicht verglichen / nicht aufgenommen

* **Fokuszustände und alternative Accessibility-Zustände** (STRONG UI FOCUS, REDUCED MOTION, größere HUD-Skalierung): in diesem Sprint **nicht neu aufgenommen** (`NOT TESTED` visuell); die Optionen sind durch Unit-Tests und die früheren Reviews belegt ([05-accessibility.md](05-accessibility.md)).
* **Championship-Hub, Fahrerwahl, Podium, Finale, Pit-HUD, Co-op:** nicht neu aufgenommen, weil nicht verändert.
* **Echte Steam-Deck-Hardware:** nicht verfügbar; alle Bilder stammen vom Entwicklungsrechner.
* **Das Spiel im echten Fullscreen auf dem Desktop:** per `_NET_WM_STATE` und Geometrie belegt, nicht per Desktop-Screenshot ([07-menu-improvements.md](07-menu-improvements.md)).

## 8. Reproduzieren

```sh
export PATH="$PWD/build/scratch/bin:$PATH"
./tools/defold select-shots --sizes 1280x800,1280x720,1920x1080
./tools/defold menu-shots --sizes 1280x800,1280x720,1920x1080
./tools/defold shell-shots --sizes 1280x800,1280x720,1920x1080 --cases settings
./tools/defold setup-shots --sizes 1280x800 --cases difficulty
./tools/defold results-shots --sizes 1280x800 --cases gold
python3 tools/validation/ui_compare.py <vorher-ordner> <nachher-ordner> <ausgabe> --width 640
```

## Nachtrag Sprint 2b (Ergebnisseite, HUD DETAIL)

Anders als oben gibt es hier **keinen kontrollierten Vorher-Satz**: Die Vorher-Aufnahme der Ergebnisseite ist das Nachher-Bild von Sprint 2 (rechte Spalte des Blatts `results__1280x800__gold-p1-final-compare.png`,
Stand `main @ 7b67993`); die Aufnahmen unten sind frisch mit demselben Probe-Aufbau (`results-shots`, 1280×800, Xwayland, vsync an) erzeugt.

**Ergebnisseite (A-08)**: Zeilen der Rangliste füllen die Spalte (46 Einheiten bei 8 Fahrern statt 34, 12 Fahrer unverändert 35), neue Spalte *Abstand zum Sieger*, vierte Zeile im Statistikfeld (WIN MARGIN / GAP TO 1ST).

![Platz 1, WIN MARGIN](screenshots/results-2b__1280x800__gold-win-margin.png)
![Platz 3, 10 Fahrer, GAP TO 1ST](screenshots/results-2b__1280x800__bronze-gap-10-racers.png)
![12 Fahrer](screenshots/results-2b__1280x800__full-12-racers.png)

**HUD DETAIL**: FULL (Standard) gegen COMPACT in derselben scripted Szene und im echten Rennen; die Boxenempfehlung bleibt in COMPACT sichtbar.

| FULL (Vorschau) | COMPACT (Vorschau) |
|---|---|
| ![FULL](screenshots/hud-2b__1280x800__full-preview.jpg) | ![COMPACT](screenshots/hud-2b__1280x800__compact-preview.jpg) |
| FULL, echtes Rennen (Wetter, BEST, „SPEED 99%") | COMPACT, echtes Rennen (nur die Boxenempfehlung) |
| ![FULL live](screenshots/hud-2b__1280x800__live-full.jpg) | ![COMPACT live](screenshots/hud-2b__1280x800__live-compact.jpg) |

COMPACT mit Boxenmeldung („PIT RECOMMENDED / EST. REJOIN P6-12"): ![COMPACT Boxen](screenshots/hud-2b__1280x800__compact-pit-advice-kept.jpg)

Grenzen: Die beiden Live-Aufnahmen zeigen verschiedene Rennmomente (Position, Zeit, Kameraposition), sie belegen die ausgeblendeten Zeilen, keine Pixeldifferenz. Nur 1280×800.

---

# Teil C — Umsetzungspaket 03: Layout bei drei Auflösungen (Stand `ui-ux-sprint-2-package-03-responsive-layout`)

Stand: 2026-11-13. **Vorher** = unveränderter UI-Stand `main @ 3cf4eaa` (nur mit dem Mess-Audit gebaut), **nachher** = Branch-Stand. Beide Stände wurden mit **derselben** Messung (`./tools/defold layout-shots`, Debug-Engine, privates Xwayland, Bildschirm an und entsperrt) bei **1280 × 800, 1280 × 720 und 1920 × 1080** aufgenommen; zusätzlich 2560 × 1600 für die Pilotfälle. Die Definition der Zahlen steht in [02-design-system.md](02-design-system.md) C2 und C5.

## C1. Gesamtbild je Größe (31 Fälle)

| Größe | Fälle | Textknoten | Buttonrechtecke | abgeschnitten | Rand < 21,6 Einheiten | Überlappung | Glyphen < 9 px | kleinste Versalhöhe | veraltete Bilder |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1280x800 | 31 | 1094 → 1093 | 121 | 0 | 0 | 0 | 0 | 12,38 px | 0 |
| 1280x720 | 31 | 1094 → 1093 | 121 | 0 | 0 | 0 | 0 | 12,38 px | 0 |
| 1920x1080 | 31 | 1094 → 1093 | 121 | 0 | 0 | 0 | 0 | 18,58 px | 0 |
| 2560x1600 | 5 | 129 → 128 | 12 | 0 | 0 | 0 | 0 | 24,77 px | 0 |

„Fälle“ = Zustände mit eigener Messung (12 Shell-Zustände, davon sechs Einstellungs-Kategorien; Typseite; Bestätigungskarte; 17 HUD-Zustände). Bei 2560 × 1600 nur fünf Pilotfälle. Der Unterschied der Textknoten (−1) ist die eine Zeile der Driving Assists, die jetzt in eine Zeile passt. Es gibt in **keinem** Fall einen abgeschnittenen Text, eine Verletzung der harten Randgrenze, eine Überlappung oder eine Glyphe unter 9 px; die kleinste Versalhöhe ist die Anzeigeschrift „ON THE GRID“ des Hauptmenüs.

## C2. Pilotfälle vorher → nachher

### 1280x800

| Fall | Textknoten | kleinste Versalhöhe | Rand (hart) / Überlappung / abgeschnitten | Kontrast min / verfehlt (Schätzung) |
|---|---:|---:|---:|---:|
| assists | 32 → 31 | 13,01 px | 0 / 0 / 0 | 2,55 / 3 → 6,62 / 0 |
| hud_race-racing | 26 | 13,01 px | 0 / 0 / 0 | 3,63 / 1 → 3,65 / 1 |
| hud_finish-finish | 30 | 13,01 px | 0 / 0 / 0 | 1,56 / 11 → 1,89 / 13 |
| hud_start-go | 28 | 13,01 px | 0 / 0 / 0 | 2,08 / 2 → NM / NM |
| hud_callouts-lap | 30 | 13,01 px | 0 / 0 / 0 | 1,32 / 3 → 1,19 / 6 |
| hud_pit-clock2 | 28 | 13,01 px | 0 / 0 / 0 | 4,24 / 1 → 4,63 / 0 |
| hud_grid-clock2 | 34 | 13,01 px | 0 / 0 / 0 | NM / NM |

### 1280x720

| Fall | Textknoten | kleinste Versalhöhe | Rand (hart) / Überlappung / abgeschnitten | Kontrast min / verfehlt (Schätzung) |
|---|---:|---:|---:|---:|
| assists | 32 → 31 | 13,01 px | 0 / 0 / 0 | 2,55 / 3 → 6,62 / 0 |
| hud_race-racing | 26 | 13,01 px | 0 / 0 / 0 | 3,75 / 1 → 4,05 / 2 |
| hud_finish-finish | 30 | 13,01 px | 0 / 0 / 0 | 1,77 / 10 → 1,51 / 14 |
| hud_start-go | 28 | 13,01 px | 0 / 0 / 0 | 3,18 / 2 → 2,41 / 4 |
| hud_callouts-lap | 30 | 13,01 px | 0 / 0 / 0 | 3,55 / 2 → 3,76 / 2 |
| hud_pit-clock2 | 28 | 13,01 px | 0 / 0 / 0 | 4,13 / 1 → 2,90 / 2 |
| hud_grid-clock2 | 34 | 13,01 px | 0 / 0 / 0 | NM / NM |

### 1920x1080

| Fall | Textknoten | kleinste Versalhöhe | Rand (hart) / Überlappung / abgeschnitten | Kontrast min / verfehlt (Schätzung) |
|---|---:|---:|---:|---:|
| assists | 32 → 31 | 19,52 px | 0 / 0 / 0 | 2,54 / 3 → 6,58 / 0 |
| hud_race-racing | 26 | 19,52 px | 0 / 0 / 0 | 3,98 / 1 → 3,83 / 1 |
| hud_finish-finish | 30 | 19,52 px | 0 / 0 / 0 | 1,92 / 10 → 1,91 / 11 |
| hud_start-go | 28 | 19,52 px | 0 / 0 / 0 | 2,21 / 4 → NM / NM |
| hud_callouts-lap | 30 | 19,52 px | 0 / 0 / 0 | 1,34 / 2 → 1,24 / 4 |
| hud_pit-clock2 | 28 | 19,52 px | 0 / 0 / 0 | 3,01 / 2 → 4,52 / 0 |
| hud_grid-clock2 | 34 | 19,52 px | 0 / 0 / 0 | NM / NM → 1,24 / 3 |

Die Tabellen aller Fälle je Größe (inklusive Randabstand der Stufen und Hilfeleisten-Band): [`artifacts/layout/layout-report.md`](artifacts/layout/layout-report.md); die Rohzahlen je Fall: [`artifacts/layout/summary.json`](artifacts/layout/summary.json).

**Geänderte Werte im HUD (gemessen, alle Zustände zusammen):** Rivalen-Abstand 13,0 → 15,9 px, `KM/H`, Feldgröße und Rundenzahl 14,5 → 15,9 px bei 1280 × 800 und 1280 × 720; 19,5 / 21,7 → 23,9 px bei 1920 × 1080. **Driving Assists, Wort ON:** 2,55 → 6,6:1.

## C3. Bildindex (`screenshots/package-03/`)

| Bild | Inhalt |
|---|---|
| `assists-1280x800-before-after.png`, `assists-1280x720-before-after.png`, `assists-1920x1080-before-after.jpg` | Driving Assists, links vorher, rechts nachher: ON-Wort, gemessener Umbruch ohne Einzelwort-Zeile |
| `hud-race-1280x800-before-after.jpg`, `hud-race-1280x720-before-after.jpg`, `hud-race-1920x1080-before-after.jpg` | Rennen mit Rivalen: Abstand, `KM/H`, Feldgröße, Rundenzahl in der Wertstufe (der 3D-Hintergrund lebt, er unterscheidet sich zwischen den Bildern) |
| `hud-rivals-1280x720-zoom-before-after.jpg` | Ausschnitt oben links, 2-fach: Rivalenzeilen mit 22-Einheiten-Abstand |
| `type-specimen-1280x800.png`, `type-specimen-1280x720.png`, `type-specimen-1920x1080.jpg` | die fünf Textgrößen als Reihen aus H; daran wurde die Glyphhöhe im Bild gemessen (Engine / Bild: siehe 02 C5) |

**Pixelgleich vorher/nachher** (`ui_compare.py`, alle drei Größen): Hauptmenü, Weltauswahl, Schwierigkeit, Credits, Controls, alle sechs Einstellungs-Kategorien, QA-Seiten — die gemeinsamen Änderungen (`frame.lua`, `setup/tokens.lua`, `widgets.lua` Kommentar) verändern keinen bestehenden Screen.

## C4. Gekürzte Texte in den gemessenen Zuständen

Texte, die im Endstand mit „...“ enden (lange Labels, `controls.fit`; kein Textverlust, die volle Fassung steht jeweils in der Detailspalte): 
- settings: „Calmer menus and race inter...“
- settings: „People, tools and asset licenc...“
- settings: „REDUCED BRIGHT EFFEC...“

## C5. Grenzen

1. **Nur Text und Buttonrechtecke** werden geometrisch geprüft; Karten, Panels, Dekor und Fokusrahmen als eigene Flächen nicht (E-08). Die Bilder wurden für die Piloten von Hand angesehen, nicht für alle 190 Aufnahmen.
2. **Kontrast ist eine Schätzung** und über der lebenden 3D-Szene des HUD nur im ruhigen Zustand belastbar; in den Einstellungen GRAPHICS/GAMEPLAY/ACCESSIBILITY ist er `NOT MEASURED` (E-05).
3. Standardzustände mit den vorhandenen Namen; weder künstlich verlängerte Namen noch jeder Spielstand.
4. Eine Laptop-Anzeige im verschachtelten Xwayland ist **keine** Steam-Deck-Anzeige: Pixelgröße und Betrachtungsabstand eines echten 7-Zoll-Displays (`NOT TESTED`).

## C6. Reproduzieren

```
RIFF_LAYOUT_LABEL=after ./tools/defold layout-shots --sizes 1280x800,1280x720,1920x1080
python3 tools/validation/layout_report.py before after --out build/layout-report.md
python3 tools/validation/ui_compare.py build/evidence/layout/before build/evidence/layout/after build/evidence/layout/compare
```

„Vorher“ entsteht mit denselben Befehlen auf einem Build, bei dem die Pilotdateien aus `f72c9a3` zurückgeholt sind (`git checkout f72c9a3 -- game/ui/assists game/ui/hud game/ui/common/setup/tokens.lua`), gesichert als eingefrorenes Archiv (`build/layout-before3-frozen`); die Engine-Läufe nutzen `RIFF_PROJECT_FILE` und den eingefrorenen `dmengine`.

---

# Teil D — Umsetzungspaket 03, Folgeauftrag: Vorher/Nachher bei drei Auflösungen

Stand: 2026-11-13. **Vorher** = UI-Stand am Ende des ersten Durchgangs (Teil C), **nachher** = Branch-Stand nach dem Folgeauftrag; beide mit **demselben** Audit (`./tools/defold layout-shots`, Engine eingefroren, Debug, privates Xwayland, Bildschirm an und entsperrt) bei **1280 × 800, 1280 × 720 und 1920 × 1080**, zusätzlich 2560 × 1600 für fünf Pilotfälle. Definition der Zahlen: [02-design-system.md](02-design-system.md) C2, C5 und C8.

## D1. Gesamtbild je Größe (47 Fälle; 2560 × 1600: 6)

| Größe | Fälle | Textknoten | Button- / Flächenrechtecke | abgeschnitten | Rand < 21,6 Einheiten | Überlappung | Text über Fläche hinaus | Glyphen < 9 px | kleinste Versalhöhe | veraltete Bilder |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1280x800 | 47 | 1631 → 1626 | 154 / 316 | 0 | 67 → 0 | 0 | 0 | 0 | 11,71 px | 0 |
| 1280x720 | 47 | 1629 → 1626 | 154 / 316 | 0 | 67 → 0 | 0 | 0 | 0 | 11,71 px | 0 |
| 1920x1080 | 47 | 1629 → 1626 | 154 / 336 | 0 | 67 → 0 | 0 | 0 | 0 | 17,57 px | 0 |
| 2560x1600 | 6 | 156 | 12 / 32 | 0 | 6 → 0 | 0 | 0 | 0 | 24,77 px | 0 |

„Rand < 21,6 Einheiten“ zählt Text **und** Flächen (Tastenkappen der Hilfeleiste); vorher 67 Verletzungen je Größe, nachher 0. Es gibt in **keinem** Fall einen abgeschnittenen Text, eine Überlappung, Text über seiner Fläche hinaus oder eine Glyphe unter 9 px.

## D2. Kontrast, Shell-Screens (1280 × 720, exakte Textfarbe, kleinster Wert / verfehlte Texte)

| Fall | Kontrast min / verfehlt, vorher | Kontrast min / verfehlt, nachher |
|---|---|---|
| assists | 6,62 / 0 | 6,62 / 0 |
| credits | 7,72 / 0 | 7,72 / 0 |
| dialog | 6,92 / 0 | 6,92 / 0 |
| difficulty | 8,70 / 0 | 8,70 / 0 |
| help | 3,69 / 9 | 5,39 / 0 |
| main_menu | 8,99 / 0 | 8,99 / 0 |
| results-next | 8,85 / 0 | 8,85 / 0 |
| results-performance | 8,85 / 0 | 8,85 / 0 |
| results-results | 6,44 / 0 | 6,44 / 0 |
| settings-accessibility | 7,27 / 0 | 7,27 / 0 |
| settings-audio | 7,48 / 0 | 7,48 / 0 |
| settings-controls | 7,48 / 0 | 7,48 / 0 |
| settings-credits | 7,58 / 0 | 7,58 / 0 |
| settings-gameplay | 7,48 / 0 | 7,48 / 0 |
| settings-graphics | 7,78 / 0 | 7,78 / 0 |
| track_select | 5,77 / 0 | 5,77 / 0 |
| tracks-1 | 4,77 / 0 | 4,77 / 0 |
| tracks-2 | 4,68 / 0 | 4,68 / 0 |
| tracks-3 | 4,68 / 0 | 4,68 / 0 |
| tracks-4 | 4,68 / 0 | 4,68 / 0 |
| tracks-5 | 4,68 / 0 | 4,68 / 0 |
| type | 9,06 / 0 | 9,06 / 0 |

Alle Zeilen außer Controls sind unverändert, weil sie schon ≥ 4,5:1 hatten; neu sind die sechs Einstellungs-Kategorien, die Ergebnisseiten und die Streckenstufe in der Messung. Controls: 3,69 / 9 → 5,39 / 0.

## D3. Bildindex (`screenshots/package-03-followup/`, links vorher, rechts nachher)

| Bild | Inhalt |
|---|---|
| `difficulty-1280x720-help-bar-before-after.png` | Hilfeleiste 5 px höher (Tastenkappen über der harten Grenze), Rest unverändert |
| `controls-1280x720-dimmed-column-before-after.png` | Controls: die Spalte des anderen Geräts bei Deckkraft 0,72 statt 0,55 |
| `hud-pit-1280x720-before-after.jpg`, `hud-pit-1280x720-zoom-before-after.jpg`, `hud-pit-1920x1080-before-after.jpg` | Boxenassistent: Wertstufe, Band 280 statt 310 mit der Meldung „RAIN TYRES RECOMMENDED“ (lebende 3D-Szene: Hintergründe unterscheiden sich) |
| `hud-pit-scale120-1280x720-before-after.jpg`, `hud-scale120-finish-1280x720-before-after.jpg` | HUD SCALE 120 %: Boxenassistent und Zielkarte |
| `track-locked-1280x720-before-after.png`, `track-status-1280x720-before-after.png` | Streckenstufe: gemessener Umbruch, Statuszeile „Top 3 unlocks …“ ohne „...“ |
| `results-next-1280x720-before-after.png` | Ergebnisse, WHAT'S NEXT (gemessener Umbruch der Hinweise) |
| `settings-accessibility-1280x720-before-after.png` | Einstellungen/ACCESSIBILITY: `REDUCED BRIGHT EFFECTS` ungekürzt, kürzere REDUCED-MOTION-Unterzeile |

Rohzahlen aller Fälle: [`artifacts/layout-followup/summary.json`](artifacts/layout-followup/summary.json), Tabellen je Größe: [`artifacts/layout-followup/layout-report.md`](artifacts/layout-followup/layout-report.md).

## D4. Grenzen

1. Der Hintergrund der Kontrastrechnung ist ein **Bild**; über der bewegten 3D-Szene des HUD schwankt derselbe Text zwischen Läufen (02 C8.3). Belastbar sind Shell-Screens auf Flächen und der Median im ruhigen HUD-Zustand.
2. Standardzustände mit den vorhandenen Namen; zusätzlich misst `tests/ui_text_fit.lua` jede Katalog-Zeichenkette der behandelten Screens gegen die Schrift (nicht jeden denkbaren Spielstand).
3. Eine Laptop-Anzeige im verschachtelten Xwayland ist keine Steam-Deck-Anzeige (`NOT TESTED`); Co-op-HUD `NOT TESTED`.

## D5. Reproduzieren

```
RIFF_LAYOUT_LABEL=after ./tools/defold layout-shots --sizes 1280x800,1280x720,1920x1080 --cases results,tracks,hud_s120_pit
python3 tools/validation/layout_report.py base after --sizes 1280x800,1280x720,1920x1080,2560x1600 --out build/layout-report-followup.md
```

„Vorher“ entsteht auf einem Build, bei dem die geänderten UI-Dateien aus `b56509b` zurückgeholt sind (`git checkout b56509b -- <Dateien>`), eingefroren als `build/layout-base-frozen` und mit `RIFF_PROJECT_FILE` gestartet (Muster: `docs/engineering/ui-ux-sprint-2/12-rollback.md`).


---

# Teil E — Paket 04: Hauptmenü (Stand 2026-11-14)

Fünf Fälle in drei Größen (1280 × 800, 1280 × 720, 1920 × 1080), links vorher, rechts nachher: `screenshots/package-04/<Fall>__<Größe>__compare.jpg`. Index, Erwartungen und die Bildqualität (veraltete Frames des verschachtelten Displays, verworfen und neu
aufgenommen) stehen in [07-menu-improvements.md](07-menu-improvements.md) B5. Die Optik des Menüs ist unverändert (`menu-fresh`, `menu-series`); sichtbar ändern sich Hover-Fokus (`menu-hover`), die Liste bei nicht fortsetzbarer Serie (`menu-series-unresumable`) und der Zustand nach einer abgelehnten
Fortsetzung (`menu-after-refused-continue`: vorher leerer Bildschirm). Layout-Audit des Hauptmenüs: identische Rechtecke vorher/nachher, 0 Befunde (07 B4).

---

# Teil F — Paket 09: Core-HUD (Stand 2026-11-15, mit Nachtrag)

Bilder unter `screenshots/package-09/`, links vorher, rechts nachher (Endstand `a2b7e22`; Index und Lesart: [08-hud-improvements.md](08-hud-improvements.md) B9). Fest gemessene Zustände aus den Szenarien `core_long` / `core_final` (12 Fahrer, 11 Runden, Rennzeit über 10 Minuten, dreistellige Geschwindigkeit) bei 1280×800, 1280×720 und 1920×1080;
echte Autoplay-Rennen auf allen fünf Strecken (1280×800) und Iron Chorus (1280×720) für die Karte; die Startaufstellung bei vier HUD-Maßstäben. Die Rennbilder zeigen **verschiedene Augenblicke** desselben Rennens (kein Pixelvergleich); die Layoutzahlen stammen aus den Messläufen, nicht aus den Bildern.

| Fall | Größen | Erwartung | Ergebnis |
|---|---|---|---|
| `hud_core_long` | 3 | „TIME“ bleibt lesbar, Zeit ab 10:00 vollständig und unverändert groß | vorher „TIM“ überdeckt (Überlappung 245 / 245 / 551 px²), nachher frei (0), Ziffern 40,0 px (unverändert), Label-Spalte 29 Einheiten weiter links |
| `hud_core_final` | 3 | FINAL-Runde, OFF TRACK im Cluster | Überlappung 206 / 206 / 463 px² → 0; OFF TRACK 285,5 → 275,5 Einheiten vom Anker |
| `hud_core_first` | 3 | der schmale Fall | 0 Befunde vorher und nachher |
| `hud_core_long_s120` | 3 | HUD SCALE 120 % | 352 / 352 / 793 px² → 0 |
| `hud_race`, `hud_pit`, `hud_finish` | 3 | keine Verschlechterung | 0 abgeschnitten, 0 am Rand, 0 Überlappungen, kleinste Versalhöhe 13,0 / 13,0 / 19,5 px |
| `hud_grid`, `hud_grid_s90/s110/s120` | 1280×800 (Bilder), 1280×720, 1920×1080 (Zahlen) | Karte über dem Reifenpanel oder verborgen | im Bild bei 90 / 100 / 110 % sichtbar, bei 120 % verborgen (1280×800); 0 Überlappungen aller Texte |
| `race-<Strecke>` | 1280×800 (5), 1280×720 (1) | Karte rechts, kleiner, neben der Fahrbahn | im Bild ja; Zahlen: [08](08-hud-improvements.md) B6.2 |

Grenzen: Xvfb (Software-Rasterizer), die Kontrastschätzung über dem 3D-Bild ist nicht belastbar (B6.1); keine Sichtprüfung durch den Auftraggeber. Zwei gleichzeitig gestartete `xvfb-run -a` teilten sich einmal eine Anzeige (ein Bild zeigte einen fremden Motor); die betroffenen Fälle wurden einzeln wiederholt.


# Teil F — Paket 19: Abschließender Vergleich Baseline `9c41263` ↔ Endstand bei drei Größen (Stand 2026-11-17)

Auftrag: alle in Sprint 2 bearbeiteten Screens mit der Baseline vergleichen bei **1280×800**, **1280×720** und einer vorhandenen Desktopauflösung (**1920×1080**, ein Modus des Laptop-Panels; die native Auflösung 2560×1600 wurde **nicht** gefahren), Fokus- und Accessibility-Zustände festhalten. Dieser Teil ersetzt Teil A–E nicht; er ist der Stand des Endcodes (Spielcode `edb189d`).

## F1. Wie verglichen wird und was der Vergleich trägt

| Punkt | Angabe |
|---|---|
| Vorher | die **eingefrorene Baseline** aus Teil A: JPEG-Kontaktbögen und 18 Einzelbilder von `main @ 9c41263` in `screenshots/baseline-9c41263/` (Grenzen aus A2 gelten unverändert: gleiche Dateinamen können für verschiedene Zustände stehen, der 3D-Hintergrund bewegt sich) |
| Nachher | dieselben Aufnahme-Probes (`title-shots`, `menu-shots`, `select-shots`, `setup-shots`, `shell-shots`, `results-shots`, `hud-shots`) auf dem Endstand, **gleiche drei Größen**, nur Läufe mit gültiger Anzeige ([10](10-performance.md) A2); Blätter in `screenshots/package-19/` im Format der Baseline-Blätter |
| Paare | für die **sechs** Bildschirme, von denen die Baseline Einzelbilder in voller Größe hält (Hauptmenü, Streckenwahl, Schwierigkeit, Pause, Ergebnis, HUD im Rennen), liegt je Größe ein **Paarbild** (links Baseline, rechts Endstand): `screenshots/package-19/compare-<Bildschirm>-<Größe>.jpg` |
| Messung statt Augenmaß | zusätzlich das **Layoutaudit** (F3): 22 Fälle mit zusammen 42 gemessenen Zuständen je Größe, gemessene Textrechtecke gegen Rand, Flächen und andere Texte; **das ist die belastbare Aussage**, die Bilder sind die Illustration |
| Was **nicht** verglichen wird | kein Pixeldiff (Hintergrund bewegt sich, JPEG-Stufe), kein Bild der nativen 2560×1600-Ausgabe, kein Steam-Deck-Bild; die Bilder der Stufe 2 (Co-op-Lobby, Designsystem-Blatt, Meisterschaft / Zeremonie, Rennintro, Boxenstopp) sind als Blätter vorhanden, aber **ohne Baseline-Gegenstück** (die Baseline hielt `coop` und `show-review` nur bei 1280×800 bzw. ohne Index): sie zeigen den Endstand, sie vergleichen nicht |

## F2. Bilder je Bildschirm und Größe (erzeugt aus den Rohdaten der Kette)

<!-- MATRIX:visual:BEGIN -->

| Bildschirm | 1280×800 | 1280×720 | 1920×1080 (Desktop) |
|---|---|---|---|
| Titel (Intro, Titel) | **PASS** | **PASS** | **PASS** |
| Hauptmenü | **PASS** | **PASS** | **PASS** |
| Welt-/Streckenwahl | **PASS** | **PASS** | **PASS (Versuch 2)** |
| Schwierigkeit, Driving Assists | **PASS** | **PASS** | **PASS** |
| Pause, Dialoge, Controls, Credits, Einstellungen | **PASS** | **PASS** | **PASS** |
| Ergebnisse | **PASS (Versuch 3)** | **PASS** | **PASS (Versuch 2)** |
| Renn-HUD (live, Szenarien) | **PASS** | **PASS (Versuch 2)** | **PASS** |
| Co-op-Lobby | **PASS** | **PASS** | **PASS** |
| Designsystem-Blatt | **PASS** | **PASS** | **PASS** |
| Meisterschaft, Podium, Zeremonie (`show-review`) | **PASS** | **PASS** | **PASS** |
| Rennintro / Countdown (Bilder) | **PASS** | **PASS** | **PASS** |
| Boxen-Assistent (`pit-shots`, Standardziehung der korrigierten Probe: Regen, Seed 731) | **PASS** | – | – |
| Boxen-Assistent (`pit-shots`, Regen und Seed per `RIFF_PIT_SHOTS_CONFIG` festgelegt, Lauf vor der Korrektur) | **PASS** | – | – |
| Layoutaudit: 22 Fälle (Menüs, Dialoge, Ergebnisse, 11 HUD-Fälle; 42 Zustände), `layout-shots --strict` | **PASS** | **PASS (Versuch 2)** | **PASS (Versuch 3)** |

<!-- MATRIX:visual:END -->

## F3. Layoutaudit auf dem Endstand (`layout-shots --strict`, 22 Fälle = 42 gemessene Zustände je Größe, Quelle `artifacts/final-qa/data/layout/`)

Fälle: Hauptmenü, Streckenwahl, Schwierigkeit, Driving Assists, Einstellungen (alle Kategorien), Credits, Hilfe, Typseite, Bestätigungskarte, Ergebnisse, Streckenstufen und elf HUD-Zustände (Rennen, Start, Callouts, Rivalität, Falschfahrt, Ziel, Boxen, Grid, Vorschauszenarien `core_long` / `core_final` / `core_first` mit zwölf Fahrern, bis zu elf Runden und einer Zeit über zehn Minuten). `--strict` bricht bei **jedem** Befund ab; alle neun Läufe (drei Größen × drei Gruppen) bestanden.

| Größe | Zustände | Textobjekte | kleinste Versalhöhe px | abgeschnitten | Randverletzung | zu klein | zu eng | Überlappung | Überlauf | Kontrast zu niedrig | kleinster Kontrast | nicht verortet |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1280x800 | 42 | 1529 | 12.38 | 0 | 0 | 0 | 0 | 0 | 0 | 24 | 1.09:1 | 6 |
| 1280x720 | 42 | 1537 | 12.38 | 0 | 0 | 0 | 0 | 0 | 0 | 25 | 1.30:1 | 0 |
| 1920x1080 | 42 | 1537 | 18.58 | 0 | 0 | 0 | 0 | 0 | 0 | 21 | 1.30:1 | 1 |

* **Layout:** **0** abgeschnittene Texte, **0** Randverletzungen (harte Grenze 3 % der Fensterhöhe), **0** zu kleine, **0** zu enge, **0** überlappende, **0** überlaufende Texte bei allen drei Größen. Kleinste gerenderte Versalhöhe 12,38 px (1280×800 / 1280×720) bzw. 18,58 px (1920×1080); die 12,38 px sind die dekorative Wortmarke `ON THE GRID` (R-05, [11](11-open-issues.md) U3).
* **Kontrast** ist nur für die Shell-Bildschirme eine harte Aussage (dort liegt der Text auf einer ruhigen Fläche; kleinster Wert 5,39:1 in früheren Läufen, in diesem Pass lieferte `main_menu` 8,99:1). Die Spalte „Kontrast zu niedrig“ zählt **nur HUD-Zustände** über dem bewegten 3D-Bild (12 / 13 / 12 Zustände bei 1280×800 / 1280×720 / 1920×1080, kleinster Wert 1,09:1 bei `hud_rivalry`): dort ist die Messung **nicht belastbar** (S-13: derselbe Text misst von Lauf zu Lauf anders, die Pixel hinter einem Zeichen gehören zur Strecke). Das Bild `hud_rivalry-rivalry` bei 1280×800 wurde angesehen: Rivalennamen, Zeiten, Platz und Tempo sind klar lesbar (weiße Schrift mit dunklem Hof). Ein belastbarer HUD-Kontrastbeleg bleibt offen (S-13).
* **Drei Versuche in zwei Gruppen** (`1280×720 g3`, `1920×1080 g3`; Letztere erst im dritten Versuch) waren wegen der Bildschirmsperre ungültig und wurden wiederholt; die gezählten Werte stammen aus dem letzten, gültigen Versuch je Gruppe.

## F4. Bildindex (`screenshots/package-19/`)

<!-- IMAGES:BEGIN -->

| Blatt (Kacheln in Aufnahmereihenfolge) | Größe | Kacheln |
|---|---|---:|
| `coop-1280x720.jpg` | 1280x720 | 6 (lobby-empty, lobby-p1-joined, lobby-p1-ready, lobby-p1-unready …) |
| `coop-1280x800.jpg` | 1280x800 | 6 (lobby-empty, lobby-p1-joined, lobby-p1-ready, lobby-p1-unready …) |
| `coop-1920x1080.jpg` | 1920x1080 | 6 (lobby-empty, lobby-p1-joined, lobby-p1-ready, lobby-p1-unready …) |
| `hud-live-1280x720.jpg` | 1280x720 | 8 (live-countdown-a, live-go, live-racing-a, live-racing-b …) |
| `hud-live-1280x800.jpg` | 1280x800 | 8 (live-countdown-a, live-go, live-racing-a, live-racing-b …) |
| `hud-live-1920x1080.jpg` | 1920x1080 | 8 (live-countdown-a, live-go, live-racing-a, live-racing-b …) |
| `hud-preview-1-1280x720.jpg` | 1280x720 | 18 (preview-callout-amplify-ready, preview-callout-checkpoint, preview-callout-final-lap, preview-callout-gained-bright …) |
| `hud-preview-1-1280x800.jpg` | 1280x800 | 18 (preview-callout-amplify-ready, preview-callout-checkpoint, preview-callout-final-lap, preview-callout-gained-bright …) |
| `hud-preview-1-1920x1080.jpg` | 1920x1080 | 18 (preview-callout-amplify-ready, preview-callout-checkpoint, preview-callout-final-lap, preview-callout-gained-bright …) |
| `hud-preview-2-1280x720.jpg` | 1280x720 | 16 (preview-groove-amplify, preview-groove-building, preview-groove-ready, preview-pit-assist-dry …) |
| `hud-preview-2-1280x800.jpg` | 1280x800 | 16 (preview-groove-amplify, preview-groove-building, preview-groove-ready, preview-pit-assist-dry …) |
| `hud-preview-2-1920x1080.jpg` | 1920x1080 | 16 (preview-groove-amplify, preview-groove-building, preview-groove-ready, preview-pit-assist-dry …) |
| `main-menu-1280x720.jpg` | 1280x720 | 3 (co-op-selected, main-menu, returned) |
| `main-menu-1280x800.jpg` | 1280x800 | 3 (co-op-selected, main-menu, returned) |
| `main-menu-1920x1080.jpg` | 1920x1080 | 3 (co-op-selected, main-menu, returned) |
| `pit-shots-rain-1280x800.jpg` | 1280x800 | 7 (01-racing, 02-requested, 03-entry, 04-speed-zone …) |
| `results-1280x720.jpg` | 1280x720 | 6 (gold-p1-t1, gold-p1-final, gold-p2-final, gold-p3-final …) |
| `results-1280x800.jpg` | 1280x800 | 11 (gold-p1-t1, gold-p1-final, gold-p2-final, gold-p3-final …) |
| `results-1920x1080.jpg` | 1920x1080 | 6 (gold-p1-t1, gold-p1-final, gold-p2-final, gold-p3-final …) |
| `select-1280x720.jpg` | 1280x720 | 12 (fresh-world, fresh-track-1-unlocked, fresh-track-2-locked, fresh-locked-confirm-shake …) |
| `select-1280x800.jpg` | 1280x800 | 12 (fresh-world, fresh-track-1-unlocked, fresh-track-2-locked, fresh-locked-confirm-shake …) |
| `select-1920x1080.jpg` | 1920x1080 | 12 (fresh-world, fresh-track-1-unlocked, fresh-track-2-locked, fresh-locked-confirm-shake …) |
| `settings-1280x720.jpg` | 1280x720 | 9 (audio, audio-scrolled, controls-general, keyboard-bindings …) |
| `settings-1280x800.jpg` | 1280x800 | 9 (audio, audio-scrolled, controls-general, keyboard-bindings …) |
| `settings-1920x1080.jpg` | 1920x1080 | 9 (audio, audio-scrolled, controls-general, keyboard-bindings …) |
| `setup-1280x720.jpg` | 1280x720 | 14 (difficulty-default, difficulty-focus-start-race, difficulty-focus-back, difficulty-focus-driving-assists …) |
| `setup-1280x800.jpg` | 1280x800 | 14 (difficulty-default, difficulty-focus-start-race, difficulty-focus-back, difficulty-focus-driving-assists …) |
| `setup-1920x1080.jpg` | 1920x1080 | 14 (difficulty-default, difficulty-focus-start-race, difficulty-focus-back, difficulty-focus-driving-assists …) |
| `shell-pause-credits-1280x720.jpg` | 1280x720 | 12 (pause-menu, pause-confirm-retry, pause-confirm-track-select, pause-confirm-main-menu …) |
| `shell-pause-credits-1280x800.jpg` | 1280x800 | 12 (pause-menu, pause-confirm-retry, pause-confirm-track-select, pause-confirm-main-menu …) |
| `shell-pause-credits-1920x1080.jpg` | 1920x1080 | 12 (pause-menu, pause-confirm-retry, pause-confirm-track-select, pause-confirm-main-menu …) |
| `title-menu-1280x720.jpg` | 1280x720 | 5 (intro-1-open, intro-8-logo, title, title-leaving …) |
| `title-menu-1280x800.jpg` | 1280x800 | 5 (intro-1-open, intro-8-logo, title, title-leaving …) |
| `title-menu-1920x1080.jpg` | 1920x1080 | 5 (intro-1-open, intro-8-logo, title, title-leaving …) |
| `ui-kit-1280x720.jpg` | 1280x720 | 15 (dialog-no-focus, dialog-yes-focus, help-focus, leak-after-60-rebuilds …) |
| `ui-kit-1280x800.jpg` | 1280x800 | 15 (dialog-no-focus, dialog-yes-focus, help-focus, leak-after-60-rebuilds …) |
| `ui-kit-1920x1080.jpg` | 1920x1080 | 15 (dialog-no-focus, dialog-yes-focus, help-focus, leak-after-60-rebuilds …) |

Paarbilder (links Baseline `9c41263`, rechts Endstand): `compare-hud-1280x720.jpg`, `compare-hud-1280x800.jpg`, `compare-hud-1920x1080.jpg`, `compare-main-menu-1280x720.jpg`, `compare-main-menu-1280x800.jpg`, `compare-main-menu-1920x1080.jpg`, `compare-pause-1280x720.jpg`, `compare-pause-1280x800.jpg`, `compare-pause-1920x1080.jpg`, `compare-results-1280x720.jpg`, `compare-results-1280x800.jpg`, `compare-results-1920x1080.jpg`, `compare-select-1280x720.jpg`, `compare-select-1280x800.jpg`, `compare-select-1920x1080.jpg`, `compare-setup-1280x720.jpg`, `compare-setup-1280x800.jpg`, `compare-setup-1920x1080.jpg`.

Nicht erzeugt, weil kein gültiger Lauf vorlag (`NOT RUN`): nichts.
<!-- IMAGES:END -->

### F4.1 Was die angesehenen Paarbilder zeigen (nur diese fünf Paare und ein Szenarienblatt wurden einzeln angesehen)

| Paar | Sichtbarer Unterschied zur Baseline | Fokus- und Lesbarkeitszustand |
|---|---|---|
| `compare-select-1280x800` (Streckenwahl) | fünf Streckenkacheln mit Vorschaubild und **Name** statt fünf nackter Ziffern, `BACK` neben `SAVED HIGHLIGHTS`, die Stufe in der Rundenzeile (`HEADLINER / 7 LAPS`), der Hinweis steht als ganzer Satz (`Top 3 unlocks Razorline Riot.`, vorher abgeschnitten: `unlocks Raz...`), gesperrte Kacheln tragen ein Schloss | Fokus: `RACE SETUP` cyan hinterlegt; die erste Kachel trägt den gelben Rahmen und die Raute; Hilfezeile `ARROWS / WASD MOVE`, `ENTER CONFIRM`, `ESC BACK` |
| `compare-setup-1920x1080` (Schwierigkeit) | jede Stufenkarte nennt ihren **Charakter** (`FORGIVING`, `CASUAL`, `SHARP`, `RELENTLESS`), die gewählte Karte zusätzlich `RECOMMENDED` | gewählte Karte mit gelbem Rahmen und Wort `SELECTED` (nicht nur Farbe); `START RACE` cyan hinterlegt |
| `compare-pause-1280x720` (Pause) | die Primäraktion heißt `RESUME RACE` statt `RESUME` (Paket 11) | Fokus auf der ersten Zeile, cyan; Karte rechts mit Rennstand (`IRON CHORUS`, `HEADLINER`, `ASSISTS`) unverändert |
| `compare-results-1280x800` (Ergebnisse) | Layout fast gleich; die Hilfezeile steht rund 4 px höher (`frame.FOOTER` 30 → 35, E-11). Die **Zahlenwerte unterscheiden sich** (Rennzeit 3:42.816 gegen 3:44.500), weil die Probe-Fixture andere Zeiten setzt, **kein Befund** | Fokus `RACE AGAIN` cyan, Spielerzeile hell hinterlegt |

| `compare-hud-1280x800` (Renn-HUD live) | die **Minimap steht rechts** und ist kleiner (Paket 09: vorher links über der Straße), die Zeitspalte `TIME / LAP / BEST` überdeckt ihre Beschriftung nicht mehr, Rivalenzeile (`TEX RIVERS ~42s`) und Tempo (`KM/H`) unverändert lesbar | **Achtung, nicht vergleichbar im Inhalt:** der Rennmoment (Baseline: Kurvenfahrt mit 90 km/h, Ende: Start auf dem Grid mit 0 km/h) und das Wetter (Baseline `CLEAR`, jetzt `DENSE FOG` / `RAIN 100%`) sind in den beiden Läufen verschieden (die Probe fotografiert zu einem Zeitpunkt, nicht zu einem Zustand). Der Vergleich trägt nur die **Anordnung** (Minimap, Zeit, Rivalen) |

Die **HUD-Szenarienblätter** (`hud-preview-1/2-<Größe>.jpg`, 17 Szenarien mit den Tiles der Baseline: Callouts, Ziel, Start, Groove, Boxen-Assistent trocken / Regen, drei Strecken, Falschfahrt, Festgefahren) sind bei allen drei Größen vorhanden; `hud-preview-2-1280x800` wurde angesehen: Boxen-Assistent mit `OPTIONAL` und Taste, Start `3 / 2 / 1 / GO!`, `WRONG WAY` und `STUCK` ohne abgeschnittene oder überlappende Texte. Die übrigen Paare (Hauptmenü, die Größen 1280×720 und 1920×1080 der anderen Bildschirme) wurden **nicht einzeln angesehen**; für sie gilt die Messung aus F3.

## F5. Grenzen und `NOT TESTED`

Die Bilder sind **nicht vom Projektinhaber gesichtet**. Nicht aufgenommen oder nicht vergleichbar: RACE_LOADING als eigenes Bild, Reconnect, Lade-Fehler, Co-op-Rennen und -Ergebnisse, die vier Rewind-Screens (sie sind durch `rewind-access-smoke` mit echten Rennen belegt, die Bilder dieser Probe liegen in `screenshots/package-14/`), die Meisterschaftsbilder von `show-review` in diesem Pass nur als Fall `missing-ceremony` (der Lauf besteht bei drei Größen, die übrigen Fälle sind nicht Teil dieses Aufrufs), native 2560×1600, Steam Deck, Windows, macOS. **Boxenstopp-Bild (`pit-shots-rain-1280x800.jpg`):** die sieben Momente eines echten Rennens mit Stopp (Regen, Seed 731); sie zeigen das **Spielerfeld**, nicht den Assistenten des Spielers in der Gasse (die Probe filmt, wenn irgendein Wagen die Gasse befährt, hier ein KI-Fahrer); den Boxen-Assistenten zeigen die Szenarien `preview-pit-assist-dry` / `-rain` in `hud-preview-2-<Größe>.jpg`. **Vorher-Nachher ist für das Layout gemessen** (Teile C und D oben, Layoutaudit F3), **für das Aussehen nur gezeigt.**

## F6. Reproduzieren

```
python3 docs/engineering/ui-ux-sprint-2/artifacts/final-qa/chain.py T1                      # Bildläufe + Layoutaudit (kurze Schritte, Anzeigewache)
python3 docs/engineering/ui-ux-sprint-2/artifacts/final-qa/layout_summary.py build/evidence/pkg19/logs
python3 docs/engineering/ui-ux-sprint-2/artifacts/final-qa/make_visual.py <Startzeit als Epoche>   # Blätter und Paarbilder
```
