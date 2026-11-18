# 05 — Accessibility (Phase G2/G3, L3)

Stand: 2026-11-12 (Abschnitt 6: 2026-11-16, Paket 16). Geprüft wird nur, was im Spiel existiert; Statuswerte: `PASS` (automatisch oder per Probe belegt), `PARTIAL`, `NOT IMPLEMENTED`, `NOT TESTED`.
Keine WCAG-Konformitätsaussage: das ist ein Spiel mit eigener Typografie, die Kriterien dienen als Zielgröße (4,5:1 normaler Text, 3:1 großer Text und Fokusränder).

## 1. Lesbarkeit

| Anforderung | Umsetzung | Beleg | Status |
|---|---|---|---|
| Kontrast 4,5:1 / 3:1 | Core-Tokens, Setup-Palette, Kompatibilitätspalette, HUD-Zustandsfarben | `tests/ui_contrast.lua`, 57 Prüfungen; einziger Verstoß (`text.disabled`) in diesem Sprint behoben (3,61 → 4,66:1 auf `raised`) | **PASS** |
| Mindestgröße | 18 Einheiten, zentral erzwungen, Kürzen mit „…" statt Schrumpfen | `tests/test_ui_type_scale.py`, `common/controls.fit` | **PASS** |
| Tatsächliche Renderhöhe bei 1280×800 | 18 Einheiten = **13,0 px Versalien, 9,2 px x-Höhe**; Titel 56 = 40,5 px; Button 24 = 17,4 px | `tests/test_ui_rendered_size.py` (OS/2 der Lato-Dateien) | **PASS** (≥ 9 px alle Glyphen, ≥ 12 px Versalien) |
| HUD-Größe | 90 / 100 / 110 / 120 %; Ankerpunkte bleiben an den Bildschirmrändern | `accessibility.hud_scale`, `hud/hud.lua`; bei 90 %: Versalien 11,7 px (≥ 9), x-Höhe 8,3 px (< 9) | **PASS** für Versalien, **PARTIAL** für Kleinbuchstaben bei 90 % (HUD-Texte sind Versalien; Namen stehen in Großschrift) |
| Menü-Textgröße einstellbar | **nicht vorhanden**: Menüs haben feste Layouts; die 18-Einheiten-Untergrenze ist die Lesbarkeitsgarantie | – | **NOT IMPLEMENTED** (Entscheidung nötig: siehe [11-open-issues.md](11-open-issues.md) O-02) |
| Textumbrüche, keine abgeschnittenen Inhalte | `widgets.wrap`, `controls.fit` | Screenshots 1280×800/720/1920×1080 (siehe [01-ui-audit.md](01-ui-audit.md)); Befund A-02/A-03 behoben | **PASS** (Stichprobe) |
| Information nie nur über Farbe | Auswahl = Marker/Balken/Unterstreichung/Haken; Status = Symbol + Text; HUD-Warnungen = Symbol + Position + Text | Code-Prüfung `hud/w_callouts.lua`, `common/icons.lua` | **PASS** (Code), kein automatisierter Nachweis |

## 2. Visuelle Bewegung und Licht

| Option | Wirkung | Schlüssel |
|---|---|---|
| REDUCED MOTION | Gleiten/Federn/Wackeln/Hochzählen → 80-ms-Überblendung; Podiumkamera schneidet statt zu schwenken | `accessibility.reduced_motion` |
| REDUCED STAGE FLASHES | keine Beat-Pulse, kein Flackern in Bühne und Streckenlicht | `accessibility.reduced_flashing` |
| REDUCED BRIGHT EFFECTS | weniger Emission und Halo | `accessibility.reduced_brightness` |
| REDUCED FOG | weniger Distanznebel | `accessibility.reduced_fog` |
| STRONG UI FOCUS | hellerer Text, stärkere Auswahlkanten | `accessibility.high_contrast` |
| HUD DETAIL (Sprint 2b) | `FULL` / `COMPACT`: COMPACT blendet nur Wetterzeile, gleichbleibende Reifenzeile und BEST-Zeile aus; Boxenempfehlungen und Warnungen bleiben ([08-hud-improvements.md](08-hud-improvements.md) 4a) | `accessibility.hud_detail` |
| Kamerawackeln | **entfällt**: die Verfolgerkamera (`core/camera/chase.lua`) hat kein Wackeln; „SPEED CAMERA" (AUS/NIEDRIG/VOLL) steuert die FOV-Erweiterung | – | **N/A** |

Die Optionen stehen in einer Kategorie; neue Zeilen werden nur hinten angehängt, weil die Settings-Probe positionsbasiert navigiert.

## 3. Bedienung

| Anforderung | Beleg | Status |
|---|---|---|
| Vollständige Controller-Navigation | Probes in [04-controller-validation.md](04-controller-validation.md) | siehe dort |
| Fokus: sichtbar, vorhersagbar, kein Zugriff auf deaktivierte Ziele | deaktivierte Buttons bleiben fokussierbar, spielen den „disabled"-Ton, liefern nie einen Befehl (`view.command`) | **PASS** (Unit-Tests `tests/shell.lua`, `tests/input_devices.lua`) |
| Zurück/Abbrechen überall | B / Esc; verschachtelte Screens (Settings aus Pause, Controls, Credits) gehen genau eine Ebene zurück | `menu_gamepad_probe.py` |
| Zeitkritische Menüeingaben | keine; Rückmeldungen laufen über Uhr, Aktionen sind nach 0,3 s Schutzzeit nutzbar | `common/transition.lua` |
| Tastatur und Maus | WASD/Pfeile/Enter/Esc/Tab, Mausklick und -rad | Probes `menu-smoke`, `settings-smoke` |
| Riff Rewind (Paket 14) | Angebot, Wiedergabe, Speicherfrage und Bibliothek mit Tastatur, Pad und Zeiger bedienbar (NEXT HIGHLIGHT / PAUSE / END HIGHLIGHTS, Space und Start, Hover und Klick), Hilfezeile je Gerät, Text ab 18 Einheiten, gehämmerte Tasten entscheiden nichts (Eintrittsschutz), DELETE braucht einen zweiten Tipp; Titelkarte und Schnittblenden folgen REDUCED MOTION | `rewind_access_probe.py` (Tastatur, Zeiger, virtuelles Pad), `tests/rewind_ui.lua`, [07](07-menu-improvements.md) Teil J | **PASS** (Engine, 1280×720; Tastaturweg auch 1280×800 und 1920×1080); REDUCED MOTION in der Engine **NOT TESTED** |
| Fehlalarm bei „unbekannten" HID-Geräten | **behoben (A-04)**: die Footer-Warnung erscheint erst bei echter Eingabe des ungemappten Geräts | Code `app/input_router.lua`; Nachweis in [04-controller-validation.md](04-controller-validation.md) |

## 4. Orientierung

Minimap (nordgerichtet, feststehend), Streckenbegrenzung (rot-weiße Kerbs, Bandenfarbe), Pfeil „FOLLOW THE ROUTE", Callouts mit Symbolen und Texten, Boxenassistent („PLAN" warnt, „NOW" fragt;
immer Vorschlag, nie Pflicht). Zu klären bleibt, ob eine zusätzliche Hochkontrast-Streckenbegrenzung gewünscht ist (Gameplay-nah, nicht Teil dieses UI-Sprints).

## 5. Einstellungen speichern (G3)

Vorhanden und unverändert: `core/preferences/schema.lua` bereinigt jeden Wert gegen eine Erlaubnisliste und fällt auf den Default zurück; ein altes Profil ohne Anzeigeeinträge startet im Fullscreen;
unbekannte Werte werden ersetzt (`tests/display_mode.lua`: „unknown values fall back to fullscreen"). Der neue Anzeigewert `BORDERLESS` ist abwärtskompatibel: ältere Spielstände enthalten ihn nie, ein
gespeichertes `BORDERLESS` auf einem Rechner ohne passenden Fenstermanager wird als Fullscreen-Fenster behandelt und in den Einstellungen übersprungen (`tests/settings_model.lua`).
Speicherformat und `VERSION` des Schemas sind unverändert.

## 6. Einstellungsstand (Paket 16, 2026-11-16)

Diese Seite ist der **Stand der Einstellungen**: was es gibt, wo es steht, wann es wirkt, was gespeichert wird. Alles Folgende ist aus dem Schema (`core/preferences/schema.lua`) erzeugt und gegen das Spiel geprüft (`tests/settings_persistence.lua`); Messungen und Änderungen des Pakets stehen in [07-menu-improvements.md](07-menu-improvements.md) Teil L.

### 6.1 Wo steht was (Bereiche des Auftrags → Einstellungen)

| Bereich | Kategorie in SETTINGS | Optionen |
|---|---|---|
| Audio | AUDIO (Zeile „Sound and music“) | fünf Regler (MASTER, MUSIC, SFX, AMBIENCE, UI), MENU MUSIC, DYNAMIC MUSIC, MUTE WHEN UNFOCUSED; Vorgaben QUIET / BALANCED / LOUD |
| Grafik | GRAPHICS | GRAPHICS QUALITY, DISPLAY MODE, DYNAMIC RESOLUTION, V-SYNC, FRAME LIMIT, RENDER SCALE |
| Steuerung | CONTROLS, Reiter GENERAL / CONTROLLER / KEYBOARD | STEERING DEADZONE, THROTTLE DEADZONE, BRAKE DEADZONE, STEERING SENSITIVITY, STEERING RESPONSE; Belegungen (8 Tastatur, 4 Controller) mit RESET BINDINGS; Controller-Test |
| Kamera | GAMEPLAY („Race, camera and drivers“) | SPEED CAMERA (OFF / LOW / FULL). **Kamerawackeln gibt es im Spiel nicht** (die Verfolgerkamera hat keins), die Option entfällt statt als Attrappe zu erscheinen |
| HUD | ACCESSIBILITY („HUD, motion and clarity“) | HUD SCALE (90 / 100 / 110 / 120), HUD DETAIL (FULL / COMPACT) |
| Barrierefreiheit | ACCESSIBILITY | STRONG UI FOCUS, REDUCED STAGE FLASHES, REDUCED BRIGHT EFFECTS, REDUCED FOG, REDUCED MOTION (= „Bewegungsreduktion“) |
| Weiteres | GAMEPLAY, CREDITS | RACE INTRO, DRIVER REACTIONS, DRIVING ASSISTS (öffnet die Fahrhilfen), REPLAY INTRO; VIEW CREDITS, CHECK FOR UPDATES (nur mit Launcher) |

Die Namen im Auftrag („Kamerawackeln“, „HUD-Größe“, „Bewegungsreduktion“) sind die deutschen Arbeitsbegriffe; im Spiel heißen sie wie in der Tabelle (die Oberfläche ist durchgehend englisch). Eine Umbenennung wurde nicht vorgenommen: die Namen sind in Probes, Tests und Dokumentation verankert und jeder hat eine Hilfezeile („Race information size“, „Calmer menus and race HUD“).

### 6.2 Alle Optionen mit Wertebereich, Voreinstellung und Wirkzeitpunkt

Erzeugt aus dem Schema (`model.effect` ist die Zeile, die das Spiel selbst neben der Option zeigt). „Wirkt sofort“ heißt: die Einstellung wird bei jedem Speichern über `preferences.apply` angewendet, die Verbraucher lesen sie danach live (Code geprüft: `runtime.get`).

| Option | Schlüssel | Werte | Voreinstellung | Wirkung |
|---|---|---|---|---|
| MASTER | `audio.master` | 0–100 % in 5-%-Schritten | 100 % | wirkt sofort |
| MUSIC | `audio.music` | 0–100 % in 5-%-Schritten | 100 % | wirkt sofort |
| SFX | `audio.sfx` | 0–100 % in 5-%-Schritten | 100 % | wirkt sofort |
| AMBIENCE | `audio.ambience` | 0–100 % in 5-%-Schritten | 100 % | wirkt sofort |
| UI | `audio.ui` | 0–100 % in 5-%-Schritten | 100 % | wirkt sofort |
| MENU MUSIC | `audio.menu_music` | ON / OFF | ON | wirkt sofort |
| DYNAMIC MUSIC | `audio.dynamic_music` | ON / OFF | ON | wirkt sofort |
| MUTE WHEN UNFOCUSED | `audio.mute_unfocused` | ON / OFF | OFF | wirkt sofort (Fensterfokus-Ereignis) |
| STEERING DEADZONE | `controls.steering_deadzone` | 0–40 % in 5-%-Schritten | 20 % | wirkt sofort |
| THROTTLE DEADZONE | `controls.throttle_deadzone` | 0–40 % in 5-%-Schritten | 0 % | wirkt sofort |
| BRAKE DEADZONE | `controls.brake_deadzone` | 0–40 % in 5-%-Schritten | 0 % | wirkt sofort |
| STEERING SENSITIVITY | `controls.sensitivity` | 50–150 % in 5-%-Schritten | 100 % | wirkt sofort |
| STEERING RESPONSE | `controls.response` | LINEAR / SMOOTH / QUICK | LINEAR | wirkt sofort |
| GRAPHICS QUALITY | `graphics.quality` | AUTO / PERFORMANCE / LOW / MEDIUM / HIGH / ULTRA | AUTO | wirkt sofort |
| DISPLAY MODE | `graphics.display_mode` | FULLSCREEN / BORDERLESS (nur mit passendem Fenstermanager) / WINDOWED | FULLSCREEN | FULLSCREEN ↔ BORDERLESS sofort; WINDOWED startet das Spiel einmal neu (mit Rückfrage; aus der Pause erst beim nächsten Start) |
| DYNAMIC RESOLUTION | `graphics.dynamic_resolution` | AUTO / OFF | AUTO | wirkt sofort |
| V-SYNC | `graphics.vsync` | ON / OFF | ON | wirkt sofort (nur Desktop) |
| FRAME LIMIT | `graphics.frame_limit` | 30 / 60 / 90 / 120 / 144 | 60 | wirkt sofort (nur Desktop; V-SYNC hat Vorrang) |
| RENDER SCALE | `graphics.render_scale` | PRESET (0) / 50 / 67 / 75 / 80 / 90 / 100 | PRESET | wirkt sofort |
| RACE INTRO | `gameplay.race_intro` | ALWAYS SHOW / FIRST TIME PER TRACK / ALWAYS SKIP | ALWAYS SHOW | gilt ab dem nächsten Rennstart (die Zeile im Spiel sagt es seit Paket 16: `APPLIES FROM YOUR NEXT RACE`) |
| SPEED CAMERA | `gameplay.speed_effects` | OFF / LOW / FULL | FULL | wirkt sofort |
| DRIVER REACTIONS | `gameplay.character_reactions` | FULL / REDUCED / OFF | FULL | wirkt sofort |
| HUD SCALE | `accessibility.hud_scale` | 90 / 100 / 110 / 120 | 100 | wirkt sofort (HUD liest je Bild; auch aus der Pause) |
| STRONG UI FOCUS | `accessibility.high_contrast` | ON / OFF | OFF | wirkt sofort |
| REDUCED STAGE FLASHES | `accessibility.reduced_flashing` | ON / OFF | OFF | wirkt sofort |
| REDUCED BRIGHT EFFECTS | `accessibility.reduced_brightness` | ON / OFF | OFF | wirkt sofort |
| REDUCED FOG | `accessibility.reduced_fog` | ON / OFF | OFF | wirkt sofort |
| REDUCED MOTION | `accessibility.reduced_motion` | ON / OFF | OFF | wirkt sofort |
| HUD DETAIL | `accessibility.hud_detail` | FULL / COMPACT | FULL | wirkt sofort |

Nicht in der Liste, bewusst: `graphics.auto_level` (versteckt; der Wert, den AUTO im Rennen gelernt hat, kein Wunsch des Spielers). Die Zeile in der Spielansicht nennt für Optionen, die nicht sofort wirken, den Wirkzeitpunkt (`APPLIES ON NEXT LAUNCH`, `APPLIES FROM YOUR NEXT RACE`, `AVAILABLE AFTER THIS RACE`).

### 6.3 Speicherung und Schutzregeln (unverändert, jetzt getestet)

* **Format unverändert:** `SAVE_VERSION` 5 (Profil), Schema der Einstellungen `VERSION` 1. Die Einstellungen liegen unter `profile.preferences` (+ die fünf Lautstärken an der Wurzel, wie seit jeher). **Keine Migration, kein neues Feld, kein neuer Schlüssel** in diesem Paket.
* **Jeder Wert** wird beim Laden gegen eine Erlaubnisliste bereinigt (`schema.clean`): ein Schalter ist `true` / `false`, ein Regler eine endliche Zahl im Bereich (außerhalb: auf den Rand gedrückt; keine Zahl / NaN / unendlich: Voreinstellung), ein Wähler einer seiner Werte, sonst die Voreinstellung. Beschädigte Behälter (`preferences` ist ein Text, eine Zahl, eine Liste) und beschädigte Belegungen laden als Voreinstellungen; jede Taste bleibt genau einer Aktion zugeordnet.
* **Alte und teilweise Spielstände:** ein Stand ohne `preferences` (vor den erweiterten Einstellungen) behält seine fünf Lautstärken und seinen Fortschritt, alles andere startet mit der Voreinstellung; fehlende Schlüssel einer vorhandenen Kategorie ebenso; ausgemusterte (`bloom`, `particles`) und unbekannte Schlüssel fallen beim nächsten Speichern weg; ein **Spielstand einer neueren Spielversion** wird geschützt und nie überschrieben; eine **beschädigte Datei** wird aus der Sicherungskopie gelesen und das Original bleibt unangetastet.
* **Fehlschlagendes Speichern** ist sichtbar (`NOT SAVED` + `RETRY SAVE`), die Wahl gilt trotzdem im Speicher.
* **Zurücksetzen** (Kategorie / alle) fragt vorher, steht auf `KEEP SETTINGS`, lässt Fans, Rekorde, Freischaltungen, Schwierigkeit und Intro-Verlauf unberührt (die Fahrhilfen und Belegungen werden mit zurückgesetzt, wie der Dialog sagt).


## 7. UI-Matrix und Reduktionsvertrag (Paket 17, 2026-11-16)

Dieser Abschnitt ist die **vollständige Matrix der Oberflächen**: jede Zeile ein Bildschirm oder Dialog, jede Spalte ein Kriterium, jede Zelle mit Beleg. Die Messungen und Änderungen des Pakets stehen in [07-menu-improvements.md](07-menu-improvements.md) Teil M, die offenen Punkte in [11-open-issues.md](11-open-issues.md) Teil S. Statuswörter wie oben; `CODE` = im Quelltext geprüft, ohne Lauf; `UNIT` = Lua-/Python-Test; `ENGINE` = in der echten Engine gemessen.

### 7.1 Was die Optionen in den Oberflächen bedeuten (der Reduktionsvertrag)

Seit Paket 17 gilt für **jede** Oberfläche, die sich selbst bewegt, derselbe Vertrag. Seit dem Folgeauftrag (2026-11-16, S-12) sind die beiden Optionen im Code **getrennt**: `game/ui/common/calm.lua` liefert `calm.flashes()` (REDUCED STAGE FLASHES), `calm.motion()` (REDUCED MOTION, dasselbe wie `motion.reduced`) und `calm()` (eine von beiden, für Dinge, die sich bewegen **und** leuchten). Am Schema der Einstellungen hat sich dafür nichts geändert: es kannte die zwei Optionen schon, nur der Code hat sie verknüpft.

| Art des Effekts | schaltet ab | Beispiele |
|---|---|---|
| nur Helligkeit (Blitz, Beat, Atmen, Warn-Puls) | **REDUCED STAGE FLASHES** (`calm.flashes()`) | Vollbild-Blitz des Intros, Pokalglanz, Fokus-Halo-Atmen, Regler-Atmen und weißer Blitz, Logo- und Prompt-Glühen, Minimap-Halo, Groove-Schimmer und Bereitschaftspuls, Falschweg-Warnung (2,5 Hz), Co-op-Lobby-Glühen, Intro-Zentrumsglühen |
| nur Bewegung (Gleiten, Federn, Wackeln, Zählen, Gleiten des Fokus) | **REDUCED MOTION** (`motion.travel`, `motion.reduced`, `transition.shake`) | alle 16 Gleitwege, Logo-Schlag und Nachschwingen, Genre-Wörter, Credits-Wechsel, Fokus-Halo springt statt zu gleiten, Meter wachsen sofort, Streckenwahl-Wackeln, Groove-Zittern |
| beides (bewegt und leuchtet) | **eine von beiden** (`calm()`) | Lichtbalken-Durchlauf des Intros, Hintergrund-Equalizer, Beat-Welle des Groove-Meters, Wellenform und Banner-Balken der Ergebnisse, Marken am Platz und am Warn-Callout, Lade-Punkte, Ambiente (Dunst, Strahlen, Staub), Konfetti, Feuerwerk, Scheinwerfer, Podium |

| Option | Was sie in den Oberflächen bewirkt | Mechanismus | Beleg |
|---|---|---|---|
| **REDUCED MOTION** | kein Gleiten (`motion.travel` = 0), Überblendungen höchstens 80 ms (`motion.seg`), kein Federn/Wackeln (`transition.shake` = 0, kein Skalierungs-Pop), keine Zähl- und Wachstumsanimation (Meter, Ergebnisse stehen sofort), der Fokus-Halo springt statt zu gleiten, die Podiumkamera schneidet (bestand). **Er lässt Blitze und Pulse stehen** (das ist Sache der anderen Option) | `common/motion.lua`, `calm.motion()` | `tests/ui_calm.lua` (UNIT), `calm-smoke` (ENGINE: Intro, Credits) |
| **REDUCED STAGE FLASHES** | kein Vollbild-Blitz, kein Lichtbalken-Durchlauf, kein Beat und kein Atmen von Glühen und Halo, keine Hintergrund-Equalizer, ruhiger Streckenlicht-Pass (bestand: `render/*`), **Gleiten und Federn bleiben** | `calm.flashes()`, `calm()` | `tests/ui_calm.lua`, `calm-smoke` (ENGINE: vier Modi) |
| **REDUCED BRIGHT EFFECTS** | 3D: Bloom × 0,3 und `comfort`-Konstante (bestand); UI: das Licht hinter den Menüs (Dunst, Strahlen, Staub) auf **jedem** Bildschirm halbiert (Folgeauftrag und Paket 17, P17-06). Der Text der Option nennt das seit dem Folgeauftrag (S-04): „…and the light behind the menus" | `render/pipeline.lua`, `main_menu/ambience.lua`, `title/ambience.lua` | UNIT (`ui_calm`: Summe der Alphas × 0,5) |
| **REDUCED FOG** | nur 3D (Distanznebel, Bodennebel); keine UI-Wirkung vorgesehen | `render/*` | n/a für die Oberfläche |
| **STRONG UI FOCUS** | Beschriftung weiß, Markerbalken (4 Einheiten) an jedem fokussierten Knopf und jeder Zeile, Credits-Atmosphäre dunkler (.90). Der Fokus hat ohnehin Marker, Kante und Aufhellung: **Farbe ist nie der einzige Hinweis** | `common/button_style.lua`, `common/setup/skin.lua`, `credits/screen.lua` | CODE; Kontrast der Beschriftung 16,4:1 (idle) / 8,2:1 (fokussiert), siehe 7.5 |
| **HUD SCALE / HUD DETAIL** | nur das Renn-HUD (und das Co-op-HUD); Menüs behalten ihr lesbares Layout | `hud/layout.lua`, `hud/detail.lua` | Pakete 09 und 10, `layout-shots` `hud_s90` … `hud_s120_*` |

### 7.2 Was in Paket 17 gefunden und behoben wurde

Methode: Quelltext-Census aller 22 UI-Verzeichnisse (wer liest `calm()`, `motion.reduced`, `motion.travel`), dann je Verdacht ein Gegenbeweis. `tests/ui_calm.lua` zeichnet die Aufrufe eines `gui`-Ersatzes auf und ist **ohne** die Korrekturen rot (geprüft: `git stash push -- game`, erster Fehler `calm intro has no flash and no sweep at t=5.29`). Der Rest steht in [07-menu-improvements.md](07-menu-improvements.md) Teil M.

| ID | Befund (vorher) | Korrektur | Beleg |
|---|---|---|---|
| P17-01 | **Pflichtblitz im Intro:** beim Zusammenfall der Wellenform (5,28–5,62 s) ein Vollbild-Blitz bis Alpha 0,65 und ein Lichtbalken-Durchlauf; beide **ohne** Wirkung der Optionen. Logo-Schlag (Skalierung 1,4 → 1,0) und seitlich einfahrende Genre-Wörter ignorierten REDUCED MOTION | Blitz und Lichtbalken nur ohne `calm()`; Logo-Schlag, Nachschwingen und Genre-Verschiebung über `motion.travel` | UNIT (`ui_calm`); **ENGINE** `calm-smoke`: ohne Option Blitz 0,631 / 17 Sweep-Bilder / Logo 1,385, mit REDUCED MOTION **0,000 / 0 / 1,000** |
| P17-02 | Credits: der Abschnittswechsel gleitet 14 Einheiten mit handgerechnetem Zeitwert (`min(1, t / .18)`) und ignorierte REDUCED MOTION | `motion.seg` + `motion.travel` | **ENGINE** `calm-smoke`: ohne Option erstes Bild 11,80 Einheiten versetzt, 0,187 s; mit REDUCED MOTION **0,00 Einheiten**, Alpha 1,00 nach 0,097 s |
| P17-03 | **16 Gleitwege an `motion.travel` vorbei** (bei REDUCED MOTION blieb ein 80-ms-Gleiten): Ergebnisse (Aufstellung, Feld, Statistik, Weiter-Karte ×2, Hero-Chips), Co-op-Vorschau, Meisterschaft (Plaketten Finish und Zeremonie), Pause-Karte, Assists-Detail, Rennintro-Karte, Titel (drei), Intro-Zeile | jede über `motion.travel((1 - k) * d)` | UNIT (`slide()` in `ui_calm`: ohne Option > 5 Einheiten, mit Option **0**) und Wächter `tests/test_ui_reduced_motion.py` (keine nackte Verschiebung mehr im Quelltext) |
| P17-04 | **Schläge und Pulse ohne `calm()`:** Ergebnis-Wellenform (2,7 Hz) und Pokalglanz (2,2 Hz), Banner-Balken (2,1 Hz), Fokus-Halo (Atmen 0,6 Hz **und** Gleiten), Hintergrund-Equalizer (zwei Module), Regler (Atmen, weißer Blitz, Wachstums-Pop), Titel- und Menü-Logoglühen, Karten-Halo der Minimap, Platz-Marken, Wachstum der Stärke-Balken, Groove-Meter (Beat-Welle im Musiktakt, **14-Hz-Wackeln** bei Amplify, 2-Hz-Bereitschaftspuls), Warn-Callout (2,5 Hz Alpha), Flankenmarken, Co-op-Lobby-Glühen, Lade-Punkte (3 Hz) | je ein ruhiger Pfad: eine feste Stufe statt des Pulses | UNIT (`ui_calm`: Wendepunkte des Verlaufs ≥ 3 ohne, **0** mit Option, Falschweg-Warnung bleibt voll sichtbar) |
| P17-05 | Streckenwahl: das Wackeln bei einem verweigerten Tastendruck war von Hand als `sin(e * 60)` geschrieben und ignorierte REDUCED MOTION | `transition.shake` (0 bei REDUCED MOTION) | CODE + Wächter (`test_hand_made_wobble_is_gone`) |
| P17-06 | **REDUCED BRIGHT EFFECTS wirkte in den Menüs nur auf Credits** (Sonderfall `prefs.get(...) and .18 or .35`); Hauptmenü, Titel, Setup-Screens und Co-op-Lobby ließen ihr Licht unverändert | zentral in `main_menu/ambience.lua` und `title/ambience.lua`: halbes Licht (0,35 × 0,5 = die 0,18, die Credits schon hatten) | UNIT (`ui_calm`: Summe der Alphas × 0,5 exakt) |
| P17-07 | Credits: eine nicht ladbare Lizenzdatei **löste einen Lua-Fehler aus** (`error("Missing bundled license …")`); ein Eintrag ohne `files` / `sources` / `creator` ebenso; die Listenzeile nannte `ENTER`, auch für Pad-Spieler | der Leser sagt `THIS NOTICE FILE COULD NOT BE LOADED.` und nennt die Datei, fehlende Felder lesen `NOT RECORDED`, der Knopf `READ LICENSE / NOTICES` ist ohne Dateien gesperrt, die Zeile sagt `SELECT AN ENTRY FOR ITS DETAILS` | UNIT (`ui_calm`, 8 Prüfungen), `credits_ui` |
| P17-08 | **Credits: die Fußnote stand auf der unteren Rahmenlinie** (Bildbefund beim Durchsehen der Aufnahmen): die zweite Zeile der Musik-Seite und die einzige Zeile der Listenansicht wurden von der Linie durchgestrichen. Das Layoutaudit blieb grün, weil es Text nur gegen Text prüft | Fußnote bei 138 (zwei Zeilen reserviert), in der Liste Zähler 134 und Fußnote 108; die Werte stehen in `credits/layout.lua` | Bild vorher / nachher (`screenshots/package-17/credits-*-note-off-the-frame__1280x800__compare.jpg`); UNIT (6 neue Prüfungen in `tests/credits_ui.lua`: Abstand zur Rahmenlinie, Zähler gegen Fußnote, längste echte Fußnote ≤ 2 Zeilen) |

**Folgeauftrag „fix das" (2026-11-16)** zu den offenen Punkten des Pakets:

| ID | Vorher | Korrektur | Beleg |
|---|---|---|---|
| P17-09 (S-12) | `calm()` verknüpfte die beiden Optionen mit ODER: wer nur Blitze reduzieren wollte, bekam auch kein Gleiten mehr weg, und umgekehrt | `calm.flashes()` / `calm.motion()` / `calm()` (7.1): reine Helligkeit nur bei REDUCED STAGE FLASHES, reine Bewegung nur bei REDUCED MOTION, beides bei einer von beiden. **Kein Eingriff ins Schema** | UNIT (`ui_calm`, 544 Prüfungen, auf dem Stand davor rot: `calm()` war eine Funktion ohne `flashes`); **ENGINE `calm-smoke` in vier Modi**: ohne Option Blitz 0,672 / Sweep 16 / Logo-Schlag 1,339; nur REDUCED MOTION: Blitz **0,623 (bleibt)** / Sweep 0 / Logo 1,000; nur REDUCED STAGE FLASHES: Blitz **0,000** / Sweep 0 / Logo-Schlag **1,319 (bleibt)**; beide: 0 / 0 / 1,000; Credits-Wechsel 11,52 → **0,00 nur mit REDUCED MOTION** (11,35 bei REDUCED STAGE FLASHES) |
| P17-10 (S-04) | die Beschreibungen nannten das Menülicht, den Intro-Blitz und das HUD nicht | `game/core/preferences/schema.lua`, **nur Text** (kein Schlüssel, Wertebereich, Voreinstellung, Format): REDUCED STAGE FLASHES nennt „…the opening intro, the menus, the results and the race HUD", REDUCED BRIGHT EFFECTS „…and the light behind the menus". REDUCED MOTION blieb unverändert (ein längerer Text hätte die sieben Detailzeilen gefüllt) | UNIT (`settings_model` 108 inkl. neuer Wächter „keine Beschreibung braucht mehr als die 7 Detailzeilen", `settings_persistence` 1930, `ui_text_fit` 21061: PASS); **Engine** (`settings-smoke`, 1280×720): längste Beschreibung 7 Zeilen = Kapazität des Panels, nichts abgeschnitten (`SHELL_SETTINGS_TEXT_LINES` höchstens 7) |
| P17-11 (C-04) | Beschriftung eines deaktivierten Knopfs im Ruhezustand **3,79:1** | `tokens.state.disabled.label[1]` von `{.4,.44,.54}` auf `{.46,.5,.6}`: **4,70:1** ruhig, 4,62:1 fokussiert, weiter dunkler als jeder aktive Knopf (9,49:1) | UNIT (`ui_kit` 185: Wertpin und Untergrenze jetzt 4,5:1; `ui_contrast` 60); Tabelle `artifacts/accessibility/token-contrast-p17.txt`; **Layoutaudit `--strict`, 51 Läufe auf dem Endstand: 0 Befunde**, kleinster Kontrast über der Aufnahme 5,39:1 (`artifacts/accessibility/layout-p17-followup.json`) |
| P17-12 (C-05) | zwei Dialogpfade: der Altbau-Look (Kompatibilitätsfläche, Chrome-Paletten) nur noch für die Meisterschafts-Frage „Replace saved progress?", die Einstellungen-Dialoge ohne Kante und Kicker | `common/dialog.lua` hat **einen** Pfad (Core-Fläche, Core-Knöpfe) für jeden Bildschirm; die Einstellungen-Dialoge bekommen dieselbe Karte (Akzentkante, Kicker `CONTROLS` / `GRAPHICS` / `SETTINGS`, Titel, Text, Knöpfe) | UNIT (`settings_model` +6: jeder Dialog hat einen Kicker); **Engine:** `championship-overview-smoke` `confirm-damaged`, `confirm-roster` (Tastatur) und `pad-roster` (nur Pad) **16 Prüfungen, 0 Fehlschläge**; `settings-smoke` PASS (270 Knoten; Dialoge im Bild); `shell-shots --cases pause` PASS bei 1280×800 und 1280×720; `focus-gamepad-smoke` **39 Fälle, 0 fehlgeschlagen**. Bilder: `screenshots/package-17/dialog-*__1280x720__after.jpg` |

Weiterhin **nicht** gebaut: die einstellbare Menü-Textgröße (S-09, Begründung in 7.4).

### 7.3 Die Matrix (Oberfläche × Kriterium)

Zellenwörter: **E** = in der Engine gemessen **in Paket 17**; **E·nn** = in der Engine gemessen in Paket nn und **nicht erneut gelaufen**; **E·S2** = Sprint-2-Hauptlauf ([04-controller-validation.md](04-controller-validation.md) Abschnitt 1, [01-ui-audit.md](01-ui-audit.md)); **U** = Unit-Test; **C** = nur im Quelltext geprüft; **–** = trifft nicht zu; **NT** = `NOT TESTED`. „Layout" = `layout-shots` ohne Befund (kein abgeschnittener Text, keiner am Rand, keine Überlappung, Versalien ≥ 9 px; die Zahl der Läufe steht in 7.5). Wo nur **C** steht, ist das Kriterium nicht im Lauf belegt.

| Oberfläche | Lesbar: Text ≥ 18 Einh., Layout 1280×800 / 720 | Kontrast | REDUCED MOTION | REDUCED STAGE FLASHES | Fokus sichtbar, Back am Pad | Tastatur und Maus, nie nur Hover | Nicht nur Farbe |
|---|---|---|---|---|---|---|---|
| Intro (Eröffnung) | C (Logo, Genrewort, Hinweis `ESC / B`) | C | **E, U** (Logo 1,39 → 1,00) | **E, U** (Blitz 0,631 → 0) | E·S2 (B überspringt) | C (jede Taste und jeder Klick überspringt) | – |
| Titel | **E** | **E** (≥ 5,83:1) | U, C | U, C | E·S2 | E·S2 | C |
| Hauptmenü + `QUIT`-Frage | **E** | **E** (≥ 8,99:1) | C (`motion.travel`, bestand) | C (Ambiente ruhig: bestand; Logoglühen fest: neu) | E·04, E·S2 | E·04 (Hover bewegt nur den Fokus) | C (Marker + Balken) |
| Streckenwahl | **E** | **E** (≥ 8,74:1) | C (Wackeln über `transition.shake`) | C | E·06 | E·06 | C (`LOCKED` als Wort) |
| Schwierigkeit | **E** | **E** (≥ 8,37:1) | C | C | E·06 | E·06 | C (Unterstreichung + Wort) |
| Driving Assists | **E** | **E** (≥ 6,58:1) | C (Detail-Gleiten) | C | C (`assists-smoke` nicht erneut gelaufen) | C | C (Schalter nennt `ON` / `OFF` und die Seite des Knopfs) |
| Einstellungen (6 Kategorien) + 6 Dialogarten | **E** (6 Kategorien) | **E** (≥ 7,27:1) | **U** (Regler), C (Kategorie; Engine `NT` seit Paket 16) | C (Regler ohne Blitz und Atmen: neu) | E·16 (`settings-gamepad-smoke`), E·02 | E·16 (`settings-smoke`, 3 Größen) | C (`SAVED` / `NOT SAVED` als Wort, dazu der Knopf `RETRY SAVE`) |
| Controls, Controller-Test | E·01, E·03 | E·01 | C | C | E·S2 | E·S2 | C |
| Credits + Lizenzleser | **E** | **E** (≥ 7,72:1) | **E, U** (11,80 → 0,00) | C (Ambiente ruhig: bestand) | **E** (`menu-gamepad-smoke`: Bumper, Liste, Detail, Leser, B eine Ebene zurück, Trennen) | **E** (`credits`-Probe: Tastatur, Maus, Rad, `BACK`-Knopf) | – |
| Pause + 3 Rückfragen | E·S2 (`shell-shots`, 3 Größen) | E·S2 | C (Karte gleitet nicht mehr) | C | E·S2 (`menu-gamepad-smoke`: B bricht ab, Vorgabe `KEEP RACE`) | E·S2 | C (Gefahraktion: Wort `YES, QUIT` + Farbe) |
| Rennladen | C | C | – | C (Punkte stehen still) | – | – | – |
| Rennintro (Karte, Skip-Hinweis) | E·11 | E·11 | C (Karte gleitet nicht mehr) | C | E·11 | E·11 | C |
| Renn-HUD (Position, Runde, Zeit, Karte, Reifen, Boxen, Warnungen) | E·09, E·10 (3 Größen, HUD SCALE 90–120) | E·09 (`hud.*` ≥ 4,5:1 auf dem Scrim, UNIT) | C | **U** (Warn-Puls), C (Groove-Beat und -Wackeln, Minimap-Halo, Marken) | – | – | C (Warnungen: Symbol, Wort, feste Stelle; Platzwechsel: Wort `POSITION GAINED` / `POSITION LOST` + neue Platzzahl + Farbe) |
| Reconnect (Pad verloren) | C | C | – | – | C | C | C (Text `DISCONNECTED` / `CONNECTED`) |
| Ziel + Ergebnisse (3 Seiten) | **E** | **E** (≥ 6,44:1) | **U** (Feld, Statistik, Weiter-Karte), C (Aufstellung) | **U** (Wellenform, Pokalglanz, Banner-Balken) | E·12 | E·12 | C (Platz als Zahl und Wort; Trophäe als Name) |
| Siegerehrung (Podium) | E·13 | C | C (Kamera schneidet, bestand) | C (Konfetti, Feuerwerk, Scheinwerfer: bestand) | E·13 | E·13 | – |
| Riff Rewind (Angebot, Wiedergabe, Speichern, Bibliothek) | E·14 (1280×720) | E·14 | C | C | E·14 (Pad, Tastatur, Zeiger) | E·14 | C (`DELETE` braucht einen zweiten Tipp **und** zeigt das Wort) |
| Meisterschaft (Hub, Fahrerwahl, Welten, Tabelle, Zeremonie) | E·08, E·15 | E·08 | C (Plaketten gleiten nicht mehr; Wächter) | C (Beams ruhig: bestand) | E·08, E·15 | E·08, E·15 | C |
| Karriere | C | C | C | C | E·S2 | E·S2 | C (Trophäe als Name) |
| Co-op (Lobby, Auswahl, HUD) | C (`coop-shots` nicht erneut gelaufen) | C | C (Vorschau gleitet nicht mehr) | C (Lobby-Glühen ruhig) | C | C | C |
| Demo-Finale | E·15 | C | C | C | E·15 (104 Prüfungen) | E·15 | C |
| Hilfeseite | **E** | **E** (≥ 5,39:1, der niedrigste Wert aller 51 Läufe) | – | – | C | C | – |

Spalte „Nicht nur Farbe": jede Statusanzeige hat ein Wort (`tokens.status.*.word`: `NOTICE`, `DONE`, `WARNING`, `PROBLEM`), Auswahl hat Marker, Balken und aufgehellte Fläche (STRONG UI FOCUS verstärkt das), die HUD-Warnungen tragen Symbol, Wort und feste Position, der Platzwechsel das Wort `POSITION GAINED` / `POSITION LOST` mit der neuen Platzzahl. Im Quelltext wurde **keine** Anzeige gefunden, die allein über Farbe trägt (Grep über `game/ui`, Prüfung der Statusmodule; kein automatisierter Nachweis, daher `C`).

### 7.4 Gameplay-Accessibility: nur der UI-Integrationsstatus

Der Auftrag verbietet Mechanikänderungen unter dem Vorwand der Barrierefreiheit. Die Tabelle sagt deshalb nur, was es **gibt**, wo es in der Oberfläche steht, und was **nicht** gebaut ist (nichts davon wurde als Attrappe angelegt).

| Funktion | Stand | Wo in der Oberfläche |
|---|---|---|
| Belegungen ändern (8 Tastatur, 4 Controller, Reset, Tausch-Dialog) | **vorhanden** | SETTINGS › CONTROLS › KEYBOARD / CONTROLLER |
| Fahrhilfen (Recovery, Guidance) | **vorhanden** | `DRIVING ASSISTS` (vor jedem Rennen und in GAMEPLAY) |
| Schwierigkeit in fünf Stufen | **vorhanden** | Schwierigkeitsseite |
| HUD-Größe 90–120 %, HUD DETAIL FULL / COMPACT | **vorhanden** | SETTINGS › ACCESSIBILITY (Zeile „HUD, motion and clarity") |
| Bewegungs- und Blitzreduktion, Helligkeit, Nebel, starker Fokus | **vorhanden**, in Paket 17 in den Oberflächen vervollständigt (7.1, 7.2) | SETTINGS › ACCESSIBILITY |
| Rennintro überspringen / einmal je Strecke | **vorhanden** | SETTINGS › GAMEPLAY › RACE INTRO |
| Fahrerreaktionen reduzieren / aus | **vorhanden** | SETTINGS › GAMEPLAY › DRIVER REACTIONS |
| Farbenblind-Modus / Farbpalettenwahl | **NOT IMPLEMENTED** (keine Option, kein Code). Die Oberfläche benutzt Farbe nie allein (7.3, letzter Absatz) | – |
| Untertitel / Beschriftung gesprochener Inhalte | **n/a**: das Spiel hat keine Sprachausgabe (`game/core/audio/voices.lua` verwaltet Klangkanäle, keine Sprache) | – |
| Bildschirmleser / Sprachausgabe der Menüs | **NOT IMPLEMENTED** (Defold-GUI hat keinen Zugänglichkeitsbaum; kein Spielinhalt dafür vorhanden) | – |
| Menü-Textgröße einstellbar | **NOT IMPLEMENTED** (O-02, R-06, S-09), im Folgeauftrag geprüft und **nicht** als begrenzte Korrektur gebaut: jedes Menü ist ein fest gesetztes Layout auf der 1280×720-Fläche (Platten, Spalten, Zeilenraster in Koordinaten); größerer Text braucht je Bildschirm ein neues Layout und danach die 51 Layoutläufe, dazu einen neuen Einstellungsschlüssel. Das ist ein Feature mit Gestaltungsarbeit an allen 17 Oberflächen, kein Fehler. Die Garantie bleibt: Untergrenze 18 Einheiten (13 px Versalien bei 1280×800, 19,5 px bei 1920×1080), Kürzen mit „…" statt Schrumpfen. **Vorschlag, falls gewünscht:** ein Selektor `accessibility.menu_text_size` (`STANDARD` / `LARGE`, Voreinstellung `STANDARD`, wie die anderen Selektoren bereinigt, ohne Migration), `LARGE` zuerst nur für die fünf textlastigen Bildschirme (Einstellungen, Credits, Ergebnisse, Assists, Schwierigkeit) mit eigenem Layout je Größe, ein Entwicklungsschalter `racing.ui_text_scale` für den Layoutaudit; Aufwand: ein eigenes Paket | – |
| Kamerawackeln reduzieren | **n/a**: die Verfolgerkamera hat keins (R-05); `SPEED CAMERA` steuert die Sichtfelderweiterung | SETTINGS › GAMEPLAY |
| Hochkontrast-Streckenbegrenzung | **nicht Teil dieses UI-Sprints** (Gameplay-nah, Abschnitt 4); keine Änderung an Strecken, Kamera oder Gegnerwarnung | – |

### 7.5 Kontrastnachweis

| Messung | Ergebnis | Beleg |
|---|---|---|
| Designtokens (Text, Aktionen, Status, Setup-Palette, HUD-Zustandsfarben, Knopfzustände) | **49 Paare, alle ≥ Schwelle** (4,5:1 Text **und deaktivierte Knöpfe**, 3:1 Nicht-Text) | [`artifacts/accessibility/token-contrast-p17.txt`](artifacts/accessibility/token-contrast-p17.txt); `tests/ui_contrast.lua` (58 Prüfungen: PASS) |
| Beschriftung fokussiert / ruhig / STRONG UI FOCUS | 8,22:1 / 9,49:1 / 16,38:1 (ruhig, weiß auf Idle-Fläche) | dieselbe Datei |
| Deaktivierter Knopf | **4,70:1 ruhig, 4,62:1 fokussiert** (seit dem Folgeauftrag, C-04; vorher 3,79:1 ruhig) | dieselbe Datei; `tests/ui_kit.lua`, `tests/ui_contrast.lua` |
| **Auf dem Bildschirmfoto gemessen** (Textfarbe gegen den Hintergrund der Aufnahme, `layout_pixels.py`) | 51 Läufe (17 Fälle × 3 Größen): **kleinster Wert 5,39:1** (Hilfeseite), kein Text unter 4,5:1 (`low=0`), 0 nicht auffindbar, 0 veraltete Aufnahmen | `artifacts/accessibility/layout-p17.json` |
| Legacy-Dialog (Meisterschaft „Replace saved progress?") | Beschriftung 6,10:1 fokussiert, 13,79:1 ruhig (aus dem Bildschirmfoto von Paket 08 gemessen) | `screenshots/package-08/confirm-roster__1280x720__compare.jpg` |

Lesbarkeit der Glyphen (Engine, 51 Läufe): kleinste Versalienhöhe **11,66 px** bei 1280×800 und 1280×720 (Titel), 17,48 px bei 1920×1080; Grenze 9 px.

### 7.6 Controller-Nachweis (Endstand von Paket 17)

Echter Linux-Joystick-Treiber über ein virtuelles uinput-Xbox-Pad (`tools/validation/virtual_gamepad.py`), keine Skript-Eingaben ins Spiel, **keine echte Hardware**. Alle Läufe unter dem Anzeigewächter (kein Sperrbildschirm, Anzeige an: 71 / 65 / 147 Proben, 0 schlechte; ein Lauf bei gesperrtem Bildschirm wäre ungültig, siehe die Fallen von Paket 16).

| Lauf | Ergebnis | Was er für Paket 17 belegt |
|---|---|---|
| `./tools/defold menu-gamepad-smoke` | **PASS** | A / B / Start, D-Pad, Stickachsen, Welt und Strecke, Rennpause und Rückkehr, Rückfragen (B bricht ab, rechts + A bestätigt), verschachteltes Controls / Settings, **Credits mit LB / RB, Liste, Detail, Leser, B eine Ebene zurück**, Trennen des Pads bei gehaltenem Stick |
| `./tools/defold settings-gamepad-smoke` | **PASS** (281 GUI-Knoten) | native Xbox-Belegung, Achsen, Aufnahme / Konflikt / Tausch-Dialog, Reset, **Trennen und Neuverbinden**, **Geräte-Hinweise beim Wechsel zu Maus und Tastatur**, Maus und Rad |
| `./tools/defold focus-gamepad-smoke` | **PASS**, 39 Fälle, 0 fehlgeschlagen | Fokusmodell: nie auf einem übersprungenen oder versteckten Knopf, lesbare gesperrte Ziele, Doppelklick-Schutz (80 ms), Fokus nach Zurück, Rückfragen |

Rohlogs: `artifacts/accessibility/controller/*.log`. Der Pad-Pfad der Credits ist damit auf dem **Endstand** belegt; für die übrigen Bildschirme gelten die Läufe der jeweiligen Pakete (Matrix 7.3, Spalte „Fokus sichtbar, Back am Pad").


### 7.7 Nicht getestet (Paket 17)

* **Echte Controller-Hardware** (alle Controller-Läufe benutzen das virtuelle uinput-Xbox-Pad), PlayStation-/Nintendo-Familien (D-04), Steam Deck, 2560×1600, Windows, macOS.
* **REDUCED MOTION und REDUCED STAGE FLASHES in der Engine:** gemessen sind nur das Intro und der Credits-Abschnittswechsel (`calm-smoke`) sowie sechs HUD-Fälle ohne Fehler; die übrigen Bildschirme sind `UNIT` oder `CODE` (Matrix 7.3).
* **Sichtprüfung** der ruhigen Zustände durch den Auftraggeber (die Läufe belegen Zahlen, nicht den Eindruck).
* Gleitkomma-Vergleich von Vorher/Nachher-Bildern der unveränderten Screens: nicht erneut ausgeführt; im ungekürzten Zustand (keine Option) sind alle Zeitverläufe formelgleich geblieben, ausgenommen das Streckenwahl-Wackeln (jetzt quadratisch statt linear abklingend, gleiche Dauer und Amplitude).
* Die vollständige Validierung (`./tools/validate`, `smoke`, `input-smoke`, `coop-smoke`, Semgrep): auf Anweisung **nicht** ausgeführt.



## 8. Abschlussstand (Paket 19, 2026-11-17)

Dieser Abschnitt ändert **nichts** an den Aussagen der Abschnitte 6 und 7, er sagt, **was auf dem Endstand erneut belegt wurde** und was nicht. Keine Option, kein Schlüssel und keine Anzeige wurde in diesem Pass geändert (`game/ui` und `game/core` unverändert gegenüber `edb189d`).

### 8.1 Belege dieses Passes (Spielcode `edb189d`)

| Bereich | Beleg | Ergebnis |
|---|---|---|
| Lesbarkeit: Textgröße und Layout | Layoutaudit `layout-shots --strict`, 22 Fälle (42 Zustände) je Größe ([09](09-visual-comparison.md) Teil F3) | **PASS**: 0 abgeschnitten, 0 Randverletzung, 0 überlappend bei 1280×800, 1280×720, 1920×1080; kleinste Versalhöhe 12,38 px (dekorative Wortmarke, R-05) bzw. 18,58 px bei 1920×1080 |
| Kontrast (Shell-Texte, Token) | `UI CONTRAST PASS: 60 WCAG contrast assertions`, `UI ACCESSIBILITY PASS: 22 type-scale, reduced-motion and preference assertions` im Voll-Lauf; `main_menu` im Layoutaudit kleinster Wert 8,99:1 | **PASS** (UNIT, Engine für das Hauptmenü) |
| Kontrast im HUD über dem 3D-Bild | Layoutaudit: 12 / 13 / 12 HUD-Zustände mit „niedrig“, kleinster Messwert 1,09:1 | **nicht belastbar** (S-13); Bild `hud_rivalry` angesehen: lesbar. Ein belastbarer Beleg bleibt `OPEN` |
| REDUCED MOTION und REDUCED STAGE FLASHES wirken getrennt | `calm-smoke` (Engine, Intro und Credits, 1280×800) und `UI CALM PASS: 544 reduction assertions` | **PASS** |
| Einstellungen: alle 29 Optionen, Speichern, Neustart | `settings-smoke` (Tastatur, Persistenz nach Neustart, Reset), `settings-save-smoke` (beschädigter, alter, teilweiser Stand), `SETTINGS PERSISTENCE PASS: 1930` | **PASS** |
| Fokus sichtbar und Back am Controller | `focus-gamepad-smoke` (39 Fälle, 0 Fehlschläge), `settings-gamepad-smoke`, `menu-gamepad-smoke` ([04](04-controller-validation.md) Teil C) | **PASS** |
| Tastatur und Maus, nie nur Hover | `track-select-smoke` (Tastatur, Zeiger, Pad), `driver-select-smoke mouse`, `championship-overview-smoke mouse`, `demo-finale-smoke mouse`, `rewind-access-smoke mouse` | **PASS** |
| Nicht nur Farbe (Wort neben Farbe, `DELETE` braucht zweiten Tipp, `LOCKED` als Wort) | die Prüfungen dieser Eigenschaften aus den Paketen 06, 12 und 14 sind Teil von `track-select-smoke`, `results-standings-smoke` und `rewind-access-smoke library` und bestanden erneut (in diesem Pass nicht einzeln neu bewertet) | **PASS** (über die Probes) |
| Hämmern, Doppeltipp, versehentliches Bestätigen | `results-standings-smoke mash-*`, `rewind-access-smoke mash-enter|mash-esc`, `intro-pause-smoke` (Pad, Gruppen I / C / P) | **PASS** |

Die Zellen der Matrix in 7.3, die bisher `E·nn` (in Paket nn gemessen, nicht erneut gelaufen) hießen, sind für **Intro, Titel, Hauptmenü, Streckenwahl, Schwierigkeit, Einstellungen, Credits, Pause, Rennintro, Ziel und Ergebnisse, Siegerehrung / Demo-Finale, Riff Rewind, Meisterschaft, Hilfe** damit erneut bestätigt. **Nachlauf (Stufe 2, 2026-11-18):** Co-op (`coop-smoke`: Tastatur und Pad, zwei Pads, Hot-Plug, Reconnect, Pause-Besitz; `coop-shots` bei drei Größen), Driving Assists (`assists-smoke`), Karriere und Trophäen (`championship-ui-smoke` mit Tastatur und Pad) und die Tastatur-Fälle von Pause und Rennintro sind jetzt in der Engine belegt. **Weiter nur `C` (Code):** das HUD bei REDUCED STAGE FLASHES in der Engine (Unit-Test und Layoutaudit), Co-op-HUD.

### 8.2 Gameplay-Accessibility (nur Integrationsstatus, unverändert)

Es gibt weiter **keinen** Farbenblind-Modus, keinen Bildschirmleser, keine Untertitel und keine einstellbare Menü-Textgröße; Kamerawackeln gibt es im Spiel nicht. Nichts davon wurde als Attrappe angelegt (`NOT IMPLEMENTED`, [11](11-open-issues.md) U3).

### 8.3 `NOT TESTED`

Echte Controller-Hardware und Controller-Familien, Steam Deck, 2560×1600 nativ, Windows und macOS, Hörprobe, Sichtprüfung der ruhigen Zustände durch Menschen, ein belastbarer HUD-Kontrast über dem 3D-Bild, STRONG UI FOCUS und REDUCED FOG in der Engine in diesem Pass, Co-op-HUD.
