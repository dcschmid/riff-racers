# Riff Racers — Complete UI Inventory

Anlage A zum [Audit und Redesign-Masterplan](ui-ux-audit.md), Stand 3. November 2026.
Hier steht der **Ist-Zustand**. Verbesserungsvorschläge sind ausdrücklich zukünftige Arbeit.

## 1. Gemeinsame Ressourcen und Zuständigkeiten

| Aufgabe | Tatsächliche Dateien / Ressourcen |
|---|---|
| Persistente App und Szenenlebenszyklus | [app.collection](../game/app/app.collection), [controller.script](../game/app/controller.script), [loader.lua](../game/app/loader.lua), statische `.collectionproxy` unter `game/app/` |
| Screen-State / Befehle | [state.lua](../game/app/state.lua), [flow.lua](../game/app/flow.lua), [pause_flow.lua](../game/app/pause_flow.lua), [coop_flow.lua](../game/app/coop_flow.lua), [results_nav.lua](../game/app/results_nav.lua) |
| Shell-GUI | [shell.gui](../game/ui/shell.gui), [shell.gui_script](../game/ui/shell.gui_script); native GUI-Nodes, keine HTML-Seiten |
| HUD-GUI | [hud.gui](../game/ui/hud.gui), [hud.gui_script](../game/ui/hud.gui_script); in Race-Collections referenziert |
| Basiskomponenten | [view.lua](../game/ui/common/view.lua), [widgets.lua](../game/ui/common/widgets.lua), [controls.lua](../game/ui/common/controls.lua), [icons.lua](../game/ui/common/icons.lua), [glyphs.lua](../game/ui/common/glyphs.lua), [dialog.lua](../game/ui/common/dialog.lua) |
| Setup-Präsentation | `game/ui/common/setup/{tokens,skin,surface,scene,flow}.lua` |
| Zweiter Präsentationsrahmen | `game/ui/common/{chrome,transition,scrim,motion,glow,frame}.lua` |
| Input-Bindings | [controls.input_binding](../game/main/controls.input_binding), [gamepads.gamepads](../game/main/gamepads.gamepads), eingebaute Controllerdatenbank aus `game.project` |
| Menü-/Geräterouting | [navigation.lua](../game/ui/common/navigation.lua), [input_router.lua](../game/app/input_router.lua), [devices.lua](../game/core/input/devices.lua), [input.lua](../game/core/kart/input.lua), [input_preferences.lua](../game/core/kart/input_preferences.lua) |
| Fontressourcen | [hud_display.font](../game/ui/fonts/hud_display.font) → `Lato-BlackItalic.ttf`, DF Größe 56; [hud_label.font](../game/ui/fonts/hud_label.font) → `Lato-Bold.ttf`, DF Größe 22 |
| Textur-Atlanten | [previews.atlas](../game/ui/previews.atlas): fünf Trackbilder; [logo.atlas](../game/ui/title/logo.atlas): offizielles Logo; [Co-op previews.atlas](../game/ui/coop/previews.atlas): zwei Spielerportraits |
| Bitmap-UI-Assets | `assets/processed/ui/{iron-chorus,razorline-riot,cathedral-of-ash,machine-reign,frostfire-run,riff-racers-logo,coop-player-1,coop-player-2}.png` |
| Code-native Grafik | Icons, Focus, Keycaps, Wetterzeichen, Rahmen und Balken aus GUI-Box/Text-Nodes; zusätzliche prozedurale Texturen in `common/glow`, `main_menu/surface`, `common/setup/surface` |
| 3D-Menükulisse | [metal.collection](../game/ui/showcase/metal.collection), `showcase/stage.script`, `showcase/pose.lua`, Stage-Modelle und Shader; keine separate Workshop-Scene mehr |
| UI-Audio | [common/audio.lua](../game/ui/common/audio.lua), `common/commands.lua`, `common/{cue,pulse}.sound`, `core/audio/service.lua`, `game/content/audio/`; eigene UI-Kategorie |
| Screen-/HUD-Größe | [game.project](../game.project), `common/frame.lua`, `hud/layout.lua`, `core/preferences/schema.lua`; logische Basis 1280×720 |
| Einstellungen/Spielstand | `app/preferences.lua`, `core/preferences/{schema,runtime,bindings,display}.lua`, `core/progression/profile.lua`; bestehende Migration/Storage bleibt zuständig |
| Welt-/Trackdaten | `game/content/{worlds,tracks}.json`, `catalog.lua`, generierte `registry.lua`, Laufzeit-Trackmodule/Overlays unter `game/worlds/metal/` |

Die folgenden Einträge erben diese Ressourcen. Zusätzliche Screens benötigen heute meist kein weiteres `.gui`: `shell.gui_script` dispatcht auf ein Lua-Modul, das seine Nodes erstellt. HUD-Werte sind Widgets, keine jeweils eigenen GUI-Szenen.

## 2. Screens und Unterzustände

### I01 — Startup / Intro

**Dateien:** [intro/screen.lua](../game/ui/intro/screen.lua), [timeline.lua](../game/ui/intro/timeline.lua), [genres.lua](../game/ui/intro/genres.lua), `app/controller.script`, `audio_startup.lua`; Logo-Atlas und Pulse-Sound.

**Zweck/Layout:** Etwa 7,8 Sekunden Markenintro: Wellenimpuls, kurze METAL-/SYNTH-/PUNK-/FUNK-Momente, Kollaps/Logo, Tagline und Skip-Hilfe. Diese Labels sind Intro-Motive und keine vier registrierten Spielwelten.

**Navigation/Input:** Bei ungesehenem Intro aus Boot; danach Title. Confirm/Back/andere weitergereichte Eingabe können überspringen. `intro_done` ist gegen doppelten Aufruf geschützt; `intro_seen` wird gespeichert. Replay aus Settings kehrt dorthin zurück.

**Probleme/Inkonsequenzen:** Ausgeprägtere Bewegungen als in der übrigen Shell; `reduced_flashing` wird hier nicht wie in Credits direkt auf die GUI-Timeline angewandt. Ein ungesehener Intro-/Title-Schritt verlängert nur den Erststart, nicht die Messung ab Main Menu.

**Technisches Risiko:** Neue Timer/Callbacks würden Skip/Rebuild komplizierter machen. Bestehende zeitbasierte Funktionen sind gerade dafür gut geeignet.

**Verbesserung:** Vorhandene Genrebreite und Logo behalten; reduzierte visuelle Variante über vorhandene Preferences, Skip ohne Zusatzwartezeit; keine Verwandlung in Metal-Splash.

### I02 — Title Screen

**Dateien:** `game/ui/title/{screen,layout,hud,ambience}.lua`, `title/logo.atlas`, Showcase-Collection.

**Zweck/Layout:** Große Marke, „Music is your momentum“, Tagline und Startprompt, Live-Showcase im Hintergrund. Logo und Footer richten sich nach sichtbaren FIT-Grenzen; Bildseitenverhältnis bleibt erhalten.

**Navigation/Input:** Vom Intro/Boot oder über Main-Menu-Back. Erste weitergereichte Eingabe startet den kurzen Leave zum Main Menu; kein festes Warten bis Ende der Eintrittsanimation.

**Probleme/Inkonsequenzen:** Prompt und Animationen folgen einem eigenen Stylingmodul, das zugleich Farben für Setup liefert. Branding/Rendering und globale Tokenautorität sind gekoppelt.

**Technisches Risiko:** Showcase fällt nach 1,2 Sekunden auf Darstellung ohne Readiness-Warten zurück; Übergang muss beim Gerätewechsel/rebuild weiter genau einmal senden.

**Verbesserung:** Bildsprache und schnellen Eingabepfad behalten; Farb-/Typorollen aus reiner Core-Konfiguration beziehen. Genreunabhängige Default-Präsentation.

### I03 — Main Menu

**Dateien:** `game/ui/main_menu/{screen,layout,panels,hud,ambience,surface}.lua`; gemeinsames Logo, Keycaps, Glow und Showcase.

**Zweck/Layout:** Linke vertikale Liste **SOLO, CO-OP, SETTINGS, CREDITS, QUIT**, Branding oben, dekorative Bühnenenergie rechts, Fans/Claim im unteren Bereich.

**Navigation/Input:** Up/Down zyklisch, Enter/Space bzw. Controller Confirm, Maus-Klick; Back zum Title. Leave ca. 230 ms. Quit ruft direkt `sys.exit` auf.

**Probleme/Inkonsequenzen:** Solo beginnt immer mit World Select, obwohl nur eine Welt registriert ist. Fans/Dekoration konkurrieren etwas mit der Menüfunktion. Vollständiger technischer Name eines unbekannten Controllers erscheint im Footer.

**Technisches Risiko:** Eigene Fokusfarb-/Animationslogik überschreibt Teile der allgemeinen Buttondarstellung; High-Contrast-/Ruheoptionen nicht zentral durchgereicht.

**Verbesserung:** Solo direkt zur Track-Stufe; gleiche fünf Hauptpunkte zunächst behalten. Dekoration ruhiger, Focus eindeutig, knappe Gerätehinweise. Keine zusätzliche Mode-Select-/Garage-Pflichtseite.

### I04 — World Select / Campaign-Übersicht

**Dateien:** `game/ui/track_select/{screen,world,layout,rail,model}.lua`, `common/setup/*`, Catalog/Campaign; `TRACK_SELECT`, `track_stage="world"`.

**Zweck/Layout:** Weltname, Beschreibung, Freischaltungsfortschritt/Trophäen links; großes Weltpreview und Trackübersicht rechts; SELECT WORLD / BACK.

**Navigation/Input:** Left/Right nur bei mehreren registrierten Welten; Up/Down zwischen Aktionen; Confirm wechselt zur Track-Stufe und setzt Campaign-Vorschlag; Back zu Main Menu oder Co-op Select. Trackrail ist hier Überblick, nicht eine zweite klickbare Trackwahl.

**Probleme/Inkonsequenzen:** Bei einer Welt ein obligatorischer Bestätigungsschritt ohne echte Auswahl. Zeigt Fortschritt gut, unterbricht aber die häufige Startaufgabe.

**Technisches Risiko:** `flow.showcase` greift fest auf Welt 1 zu. Mehr Weltkarten allein ergeben deshalb noch keinen korrekten Welt-Showcase. Trackrail wächst heute mit der Trackanzahl.

**Verbesserung:** Optionalen World-Hub behalten; vom Main Menu Trackauswahl im aktuellen/empfohlenen Weltkontext öffnen. Später katalogbasierte Weltleiste mit derselben Aktionsgeometrie.

### I05 — Track Select

**Dateien:** `game/ui/track_select/{screen,track,rail,layout,model}.lua`, `game/app/results_nav.lua`; Preview-Atlas, `content/tracks.json`.

**Zweck/Layout:** Trackname, Subgenre, difficultyabhängige Runden, Track-Intensität, Beschreibung, Lock/Best Finish; großes Bild mit Statuschip; Race Setup und Change World. Fünf Tracks durch Left/Right/Previewpfeile/Rail.

**Navigation/Input:** Keyboard/Pad links/rechts browsen; Maus auf Pfeile oder Trackchips; Confirm auf Race Setup; Back zu World. Locked-CTA bleibt erklärbar, ist aber nicht ausführbar; zweite Lockprüfung im Flow.

**Probleme/Inkonsequenzen:** „Track Intensity 1–5“ und „Race Difficulty“ können als doppelte Schwierigkeit gelesen werden. Nach Main-Menu-Play wird Trackindex neu gesetzt; Ergebnisse haben dagegen gezieltes Return auf den gerannten Track.

**Technisches Risiko:** Index-/Katalogänderung, Locks und `new_unlock`-Einmalmarker dürfen beim Navigation-Refactor nicht auseinanderlaufen. Nicht alle Trackbilder unbegrenzt in einen persistenten Atlas skalieren.

**Verbesserung:** Name/Bild/Start zuerst, Intensität als kurze Erklärung der Strecke; Weltwechsel sekundär. Aktuellen Kontext innerhalb des Besuchs behalten, Campaign-Empfehlung bei Erstwahl nutzen.

### I06 — Difficulty / Race Start

**Dateien:** `game/ui/difficulty/{screen,model,layout,cards,detail}.lua`, `game/core/race/difficulty.lua`, `game/content/foundation/difficulties.{json,lua}`, `app/race_options.lua`, `app/flow.lua`.

**Zweck/Layout:** Fünf vertikale Stufen links, selektierte Zusammenfassung darunter, Detailvorschau rechts, **START RACE / DRIVING ASSISTS / BACK** unten. Namen, Runden, Gesamtfahrer, Rival-Skill und Fans-Multiplikator werden dargestellt.

**Navigation/Input:** Up/Down bewegt durch Tiers 1–5 und Aktionen 6–8, Left/Right nur in der Aktionszeile. Enter/Klick auf Tier committed und speichert; Fokus allein zeigt Preview. Start startet den committed Wert; Back zur Track-/Co-op-Tourwahl.

**Probleme/Inkonsequenzen:** H01. Kein tatsächlicher Scrollcontainer: Alle fünf Stufen und Start sind sichtbar. Das umständliche „nach unten“ ist ein Fokusproblem. Vorschau kann etwas anderes zeigen als Summary/Startwert; Info mehrfach wiederholt.

**Technisches Risiko:** Viele Probes erwarten feste Fokusnummern und aktuellen Preview/Commit-Vertrag. Änderungen nur an visuellen Karten würden die eigentliche UX nicht lösen.

**Verbesserung:** Siehe ausführlichen [Difficulty-Entwurf](ui-ux-audit.md#8-difficulty-selection--verbindlicher-entwurf): eine aktive Auswahl, horizontale Tiers, direkter Start per Enter/A, feste CTA-Zone, unveränderte Core-Daten.

### I07 — Driving Assists

**Dateien:** `game/ui/assists/{screen,model,panel}.lua`, `common/controls.lua`, Setup-Skin, `content/foundation/progression.lua`, `app/flow.lua` / `pause_flow.lua`.

**Zweck/Layout:** Zwei Toggle-Karten für Auto-Recovery und Track-Guidance; rechts kontextabhängige Erklärung, Back unten. Separate Regeln von Difficulty, keine Änderung des Fans-Multiplikators.

**Navigation/Input:** Up/Down zwischen zwei Reihen und Back; Enter/Left/Right/Klick ändern Toggle; Back zum Aufrufer. Erreichbar aus Difficulty und Settings, auch im Pause-Stack.

**Probleme/Inkonsequenzen:** Rückkehr zur Difficulty stellt den gewählten Tier, aber nicht explizit den Öffnerfokus wieder her. Laufendes Rennen und Tour benutzen schon ihren eigenen Snapshot; diese Einschränkung muss deutlich bleiben.

**Technisches Risiko:** `assists_return`, `pause_ui` und Launch-Snapshot nicht durch generischen Back überschreiben. Links/Rechts auf Back darf keinen Screenwechsel auslösen.

**Verbesserung:** Gemeinsamen Toggle-/Fokusstil behalten, Status „Next race“ bei Pausenaufruf deutlich; Öffnerfokus und ausgewählte Difficulty wiederherstellen.

### I08 — Co-op Lobby / „Build Your Band“

**Dateien:** `game/ui/coop/{screen,lobby,card,identity,layout,model,panels,cues}.lua`, `coop/previews.atlas`, `app/input_router.lua`, `core/input/devices.lua`.

**Zweck/Layout:** Zwei feste Spieleridentitäten/Portraits, Gerätzuordnung, Joining/Ready/Lost-Zustände, gemeinsame Bereitschaft und Continue; weitere Geräte-/Hinweiszeilen.

**Navigation/Input:** **Besonderheit:** Router verarbeitet rohe gerätebezogene Confirm-/Back-Ereignisse, nicht normale Screen-Nav. Confirm tritt bei, danach Ready, danach Continue; Back unreadies/verlässt bzw. gibt verlorenen Slot frei. Continue hat 0,2-s-Schutz.

**Probleme/Inkonsequenzen:** Maus-Klick ist kein Ersatz für den bewussten Gerätebeitritt; eine sichtbare Continue-Darstellung kann Mausnutzern mehr Interaktivität suggerieren, als der Router bietet. Dies ist als Gerätevertrag zu erklären, nicht blind zu einem normalen Button umzubauen.

**Technisches Risiko:** Doppelte Confirm-Aliase dürfen nicht Join+Ready+Continue mit einem gehaltenen Druck auslösen; Slothoheit und Cue-Ledger schützen vor Wiederholungen bei Rebuild.

**Verbesserung:** Join-/Ready-Anweisung pro Karte kurz halten; feste Fahrer als Identität erklären, nicht als auswählbare Driver Card darstellen. Vorhandene gerätebezogene Logik erhalten.

### I09 — Co-op Mode Select / Tour Resume

**Dateien:** `game/ui/coop/{select,model,layout}.lua`, `app/coop_flow.lua`, `core/coop/tour.lua`, `content/foundation/coop.lua`.

**Zweck/Layout:** SINGLE RACE / TOUR / ggf. RESUME TOUR / BACK TO LOBBY; rechts Modusvorschau, Tourstopps und „How co-op counts“.

**Navigation/Input:** Gemeinsame Navigation registrierter Geräte; Left/Right/Up/Down je Screen-Vertrag, Confirm aktiviert. Nicht beigetretene Gamepads können nicht frei navigieren. Single führt zur Welt-/Trackwahl; New Tour zur Difficulty; Resume direkt zum nächsten Tourrennen mit gespeicherten Regeln.

**Probleme/Inkonsequenzen:** Anderer Präsentationsrahmen als die neue Lobby/Setup-Karten; mehr Erklärungstext. Tour ist nur für bestehenden registrierten Content definiert, kein allgemeiner Solo-Championship-Screen.

**Technisches Risiko:** Tour-ID `metal_world_1` ist hier konkreter Content. Generische UI-Neutralität darf diese Tour nicht stillschweigend in eine neue Weltkampagne umdeuten.

**Verbesserung:** Gemeinsame Tokens/Flächen, bestehende Optionen und Resume-Snapshot behalten; Setup-Wiederholung für bestehende Tour vermeiden.

### I10 — Race Loading

**Dateien:** [race/screen.lua](../game/ui/race/screen.lua), `app/loader.lua`, `controller.script`; Trackpreview und Weltname.

**Zweck/Layout:** Trackname/Welt, großes Preview, animierte LOADING-Punkte, kurzer Hinweis und Back to Track Select.

**Navigation/Input:** Automatisch nach Proxy-/Race-Ready zum Reveal. Back/Klick auf Rückweg zur Auswahl. Nach 20 s entsteht eine „taking longer“-Fehlermeldung; kein erfundener Prozentfortschritt.

**Probleme/Inkonsequenzen:** Ältere `view.header`-/Buttondarstellung ohne Setup-Skin; Punktanimation vermittelt Aktivität, aber keine echte Fortschrittsmessung.

**Technisches Risiko:** Rückweg bei laufendem Async-Load muss weiterhin durch `loader.wanted/pending` abgefangen werden. UI darf nicht eigenständig Proxies laden/unladen.

**Verbesserung:** Gleiche Core-Typo/Action-Zone und verständlicher Langladehinweis; nur echte Messdaten als Fortschritt zeigen.

### I11 — Race Intro / Track Reveal

**Dateien:** `race/screen.lua`, `controller.script` Update, `flow.command(skip_reveal)`.

**Zweck/Layout:** Kleine halbtransparente Titeltafel über Rennszene mit Welt, Track, Runden und SKIP/START.

**Navigation/Input:** Automatisch nach 1,2 s weiter; Confirm/andere Eingabe sowie Back können überspringen. Danach normaler Countdown, kein zweiter obligatorischer Ready-Screen im Shellpfad.

**Probleme/Inkonsequenzen:** „Back“ startet hier statt zurückzugehen; bei einem kurzen Reveal eher Skip als Navigation, aber Help-Copy sollte dies ausdrücklich sagen.

**Technisches Risiko:** Race-Control `present`/`start` nicht doppelt senden; HUD bleibt während `shell_reveal` verborgen.

**Verbesserung:** Kürzere kontextspezifische Hilfe „Skip intro“; Einblendung nicht mit HUD-Startkarte mehrfach redundant aufladen.

### I12 — Race Countdown / Startprompt

**Dateien:** `hud/w_start.lua`, `hud/present.lua`, `hud/model.lua`; Co-op-Pendant in `coop/hud.lua`.

**Zweck/Layout:** Solo große Ziffer/GO mit drei Startlichtern und Track-/Grid-/Laps-Karte; Co-op gemeinsame Ziffer im Splitbereich. Ready-Prompt existiert insbesondere im direkten Development-Race-Boot.

**Navigation/Input:** Shellpfad automatisch; Direct-Boot kann Enter/Start zum Start verlangen. Keine separate produktive Countdown-GUI.

**Probleme/Inkonsequenzen:** Solo und Co-op haben deutlich verschiedene Präsentation; Direct-Boot-Copy nicht mit normalem Main-Menu-Pfad verwechseln.

**Technisches Risiko:** Countdown ist Race-Phase, keine UI-eigene Zeitmessung. Animation darf Startzeitpunkt nicht beeinflussen.

**Verbesserung:** Gemeinsame visuelle Semantik und reduzierte Variante, bestehende Race-Clock bleibt Autorität.

### I13 — Solo In-Race HUD

**Dateien:** `hud/{hud,ui,model,present,derive,sample,triggers,callouts,tokens,layout}.lua`, sämtliche `hud/w_*.lua`, `hud.gui_script`.

**Zweck/Layout:** Sieben Ankergruppen; Position/Laps/Rivals TL, Zeiten/Wetter TR, Groove/Score BL, Speed BR, Callouts TC, Guidance BC, Countdown/Finish C. Daten werden aus Session und Entry abgeleitet, Nodes bleiben persistent.

**Navigation/Input:** Keine klickbare Menübedienung im HUD. Gameplayeingaben, Pause per Esc/Enter/Start, schneller R-Restart und F1-Development-Debug gehören zu Router/Race-Controller.

**Probleme/Inkonsequenzen:** Hohe gleichzeitige Informationsdichte in manchen Situationen; Guidance nahe Bildmitte; sehr kleine Wetter-/Nebenlabels. Best-/Laptime-Struktur ist bereits gut lesbar gruppiert.

**Technisches Risiko:** HUD maximal 256 Nodes; zusätzliche Wetter-/Kontrast-/Notice-Nodes brauchen Peakmessung. Layoutrechtecke sind nicht automatisch mit HUD-Skalierung und neuen Widgets synchron.

**Verbesserung:** Vorhandene Widgets und priorisierte Queue behalten; Sichtachse, kontraststabile Unterlagen und Skalen-Bounds verbessern. Detaillierte Prioritäten im Hauptbericht.

### I14 — Wetter / Straßenzustand

**Dateien:** `hud/w_weather.lua`, `hud/present.lua`, `content/foundation/weather.lua`, Session-Wetterdaten. Widget innerhalb I13.

**Zweck/Layout:** Kleines aus Boxen gezeichnetes Wetterzeichen und Zustandsname; zweite Zeile für Wet Road, Snow on Road, Packed Snow oder Slush. Bei Zustandswechsel kurz heller; ohne Wetter verborgen.

**Navigation/Input:** Rein informativ; keine Wetterwahl im produktiven HUD. F10–F12/Home/Insert gehören zu Development-Debug, nicht zu normalen Settings.

**Probleme/Inkonsequenzen:** TR-Gruppenextent/Scrim endet oberhalb der neuen Anzeige; schlecht abgedeckte Hintergrundabhängigkeit. Die zwei Zeilen sind nominal nur 11 bzw. 8,8 Canvas-Einheiten groß. Regen-/Schneeaufnahmen bestätigen die geringe visuelle Gewichtung. Icons fassen Zustände zusammen; Klartext ist deshalb wichtig.

**Technisches Risiko:** Opazität, Schnee/Blitz, Stringlänge und HUD 120 % wurden nicht durch die alten reinen Extent-Tests garantiert. Co-op zeigt aktuell keine gleichwertige Wetteranzeige.

**Verbesserung:** Geometrievertrag aktualisieren, zweizeilige Kontrastfläche berücksichtigen; Zustand/Warnung nicht nur durch Weltfarbe erklären.

### I15 — Rennhinweise / Route / Groove-Feedback

**Dateien:** `hud/{triggers,callouts,w_callouts,w_guidance,w_groove}.lua`, `core/feedback` und Session-/Scoring-/Routezustand.

**Zweck/Layout:** Zwei priorisierte Callout-Lanes; Final Lap, Wrong Way, Recovery, Position Change, Amplify Ready, Tracksektion, Checkpoint; Driftpips und kurze Feedtexte. Kein globales Nachrichtenmenü.

**Navigation/Input:** Statusreaktion; Guidance nur bei Assist. Callouts können unterbrechen, veraltete Einträge verfallen; Finish sperrt die Lanes.

**Probleme/Inkonsequenzen:** Konkurrierende Score-/Rival-/Routeninformationen können Aufmerksamkeit teilen. Keine erfundenen exakten Gap-/Sektorzeiten ergänzen.

**Technisches Risiko:** Hysterese, Priorität, Sessionreset und Race-Finish-Lock schützen vor falschem Feedback. Eine neue generische Notification-Queue würde Doppelzuständigkeit schaffen.

**Verbesserung:** Bestehende Prioritäten behalten, weniger permanente Nebeninfos; einheitliche Ability-Begriffe und Farbrollen.

### I16 — Co-op In-Race HUD

**Dateien:** [coop/hud.lua](../game/ui/coop/hud.lua), `hud.gui_script`, bestehende Split-Viewports im Renderer.

**Zweck/Layout:** Zwei Textblöcke oben in jeder Hälfte: P1/P2, Position/Lap, Riff/Style, Groove/Ability, Feed, Speed und Guidance; Shared-Countdown/Trennlinie.

**Navigation/Input:** Unabhängige Rennsteuerung pro Slot; Menüs über Pause-Owner. Reconnect bei Geräteverlust.

**Probleme/Inkonsequenzen:** H02 gespiegelter Richtungstext. Sichtbar ältere, textlastige Darstellung und `BOOST READY` gegenüber Solo-Amplify. Kein gleichwertiger Timer-/Wetter-/Callout-Aufbau.

**Technisches Risiko:** HUD-Scale multipliziert derzeit auch andere vorhandene Nodes; Splitgrenzen und Textmaße separat testen. Wiederverwendung des Solo-Modells ist vorgesehen, aber heute noch nicht verdrahtet.

**Verbesserung:** Zuerst Richtung isoliert korrigieren, danach gemeinsame Datenableitung und kompakte Viewportlayouts statt neuer paralleler Gameplay-Auswertung.

### I17 — Pause / Bestätigungsdialoge

**Dateien:** `game/ui/pause/{screen,model,info}.lua`, `common/{dialog,chrome,scrim,transition}.lua`, `app/{pause_flow,input_router,flow}.lua`.

**Zweck/Layout:** RESUME, RETRY, TRACK SELECT, CONTROLS, SETTINGS, MAIN MENU links; Track-/Difficulty-/Assist-Zusammenfassung rechts. Retry/Track Select/Main Menu ersetzen die Liste durch eine Yes/No-Karte.

**Navigation/Input:** Up/Down mit Wrap, Confirm/Klick. Esc/B/Start resumiert nach 150-ms-Leave; im Dialog bedeutet es Cancel. No ist Default; Cancel stellt Öffnerfokus wieder her. Nur Pausengerät darf steuern.

**Probleme/Inkonsequenzen:** Settings liegt weit unten, obwohl es eine häufige Reparatur-/Komfortaufgabe ist. R-Restart im Rennen ist absichtlich weiterhin sofort; das ist ein bestehender Vertrag, kein versehentlich fehlender Dialog.

**Technisches Risiko:** Pause umfasst Simulation, Proxy-Zeitfaktor, Input, Audio, HUD und Owner. Allgemeine Screen-Back-Befehle können diesen Stack versehentlich auflösen.

**Verbesserung:** Settings an zweite Stelle; sichere Dialoge für Rennen verwerfende Aktionen behalten. Gemeinsame Core-Dialogoptik, Reducer/Stack nicht ersetzen.

### I18 — Controls / Help

**Dateien:** `game/ui/controls/{screen,model,table}.lua`, `common/glyphs.lua`, Bindings/Preferences.

**Zweck/Layout:** Tastatur- und Controller-Spalten in separaten Layern; zuletzt verwendetes Gerät wird stärker dargestellt. Dokumentiert echte Aktionen und aktuelle Belegungen.

**Navigation/Input:** Aus Pause; Back zurück mit erhaltenem Pausefokus. Gerätewechsel aktualisiert Darstellung; keine automatische Controllerfamilienerkennung.

**Probleme/Inkonsequenzen:** Positionsbasierte Face-Buttons sind robust, müssen aber verständlich erklärt sein. Remapping ist in Settings, nicht hier; Menübindungen bleiben reserviert.

**Technisches Risiko:** Tests gleichen angezeigte Bindings gegen `controls.input_binding` ab. Ein visueller Iconwechsel darf keine andere physische Position behaupten.

**Verbesserung:** Gleiche Copy/Keycaps wie Setup; gut erkennbarer Weg zur passenden Controls-Settings-Kategorie, sofern aus Pause sicher erreichbar.

### I19 — Reconnect

**Dateien:** `race/screen.lua`, `app/input_router.lua`, `core/input/devices.lua`, Pause-Stack.

**Zweck/Layout:** Starker Scrim, „Reconnect Controller“, P1/P2-Gerätestatus, Claim-/Continue-Erklärung; keine normalen Confirm-/Back-Buttons.

**Navigation/Input:** Router verarbeitet Confirm für fehlenden Slot/Übernahme, danach Confirm zur Rückkehr. Voriger Pausezustand/Owner wird berücksichtigt. Back sendet derzeit unmittelbar Main Menu.

**Probleme/Inkonsequenzen:** Direkter Back-Abbruch ist weniger geschützt als derselbe Rennabbruch in Pause; lange Gerätezustände/Fehlertexte sind schwerer zu scannen.

**Technisches Risiko:** Besitzer-/Slotersatz darf nicht falschen Spieler steuern oder zuvor pausiertes Rennen ungewollt fortsetzen.

**Verbesserung:** Große klare Spielerzuordnung und knapper Claim-Hinweis, sicherer Rennabbruch über vorhandenen Dialogvertrag; deterministische Rückkehrprüfung.

### I20 — Finish-Präsentation

**Dateien:** `hud/w_finish.lua`, `hud/present.lua`, `app/results_flow.lua`, `race/screen.lua`; Campaign-Verdict und Records-Snapshot.

**Zweck/Layout:** Solo FINISH → Platz/Trophäe/Bestwert/Zeit, etwa 1,9 Sekunden Coast bis Results. Co-op hält ältere FINISH/PLACE-Overlaydarstellung; Ergebnisse beginnen erst, wenn alle Menschen fertig sind.

**Navigation/Input:** Automatisch; keine separate Bestätigungsseite. Die vorhandene Finishzeit wird unveränderlich übernommen.

**Probleme/Inkonsequenzen:** Solo bereits hochwertiger als Co-op. Finish und Results dürfen nicht denselben großen Effekt wiederholen; diese Trennung ist bereits bewusst implementiert.

**Technisches Risiko:** Reward-/Trophy-Chips vergleichen mit Snapshot vom Rennstart, nicht mit schon aktualisiertem Profil. Keine UI-eigene Awardlogik.

**Verbesserung:** Bestehenden Solo-Finishmoment behalten und Co-op später angleichen; Aktionen nach sicherer Klassifikation verfügbar machen.

### I21 — Live Standings / Klassifikation

**Dateien:** `results/screen.lua`, `core/results/standings.lua`, `app/results_flow.lua`, `content/foundation/results.lua`.

**Zweck/Layout:** Tabelle mit Position, Fahrer, Kart, Zeit/Status und Best Lap; sieben Zeilen plus Range/Scrollhinweis. Noch fahrende KI bleiben sichtbar; nach Timeout DNF. Continue erst nach Finalisierung wirksam.

**Navigation/Input:** Up/Down scrollen; während Klassifikation keine Ergebnisaktion. Die KI kann noch bis zum bestehenden 20-Simulationssekunden-Timeout klassifiziert werden.

**Probleme/Inkonsequenzen:** Ein wichtiger Zeitanteil zwischen Finish und Retry liegt im regelbedingten Warten. Nicht als bloßen Menü-Scrollfehler behandeln oder ohne Auftrag abschaffen.

**Technisches Risiko:** Unfertiges Resultat darf nicht verlassen/neu vergeben werden, bevor bestehender Commitvertrag erfüllt ist. Keine geschätzten Finishzeiten erfinden.

**Verbesserung:** Klarer Status „Classifying field“ mit wahrer Information, danach Aktionsleiste. Deadline-/DNF- und Immutable-Time-Logik bleiben unberührt.

### I22 — Solo Results / Performance / What's Next

**Dateien:** `results/{screen,reveal,model,pages,hero,panels,field,performance,upnext,banner,layout,cues}.lua`, `app/{results_flow,results_nav,flow}.lua`.

**Zweck/Layout:** Drei Seiten: (1) Platz, Trophäe, Best Finish, Zeiten, Standings; (2) Difficulty getrennt von Performance Rating, Score, Fans, Challenges, Unlock; (3) Fans, nächster Track/Hint, Next Track oder Continue, Retry, Track Select, Main Menu.

**Navigation/Input:** Confirm skippt laufenden Reveal, nach Guard weiter; zwei abgeschlossene Seitenwechsel bis zu allen Exit-Aktionen. Finale Seite Up/Left bzw. Down/Right zyklisch, Confirm/Klick auslösen. Back nach Reveal zur gerannten Track-Stufe.

**Probleme/Inkonsequenzen:** H03 Pflichtseiten vor Retry; H04 Save-Pending im Staged-Pfad nicht gebaut. Kein direkter Same-track-Difficulty-Wechsel. Andere Accent-Berechnung und Flächen als Setup.

**Technisches Risiko:** Reveal-Cues sind bereits gegen Replay geschützt, Commit ist race-id-gesichert. Neue Actionbar muss Klassifikationsguard erhalten, Tour-Retry sperren und Save-Retry nicht verlieren.

**Verbesserung:** Gemeinsamer Ergebnisrahmen und permanente Actions nach Finalisierung, Details freiwillig; bestehende Score-/Campaign-/Rewardmodule ausschließlich lesen.

### I23 — Co-op Results / Tour Progress

**Dateien:** `results/screen.lua`, `coop/results.lua`, `results/campaign.lua`, `app/flow.lua` Co-op-`PAGES`, `app/coop_flow.lua`, Tourdaten im Profil.

**Zweck/Layout:** Standings → Team Performance → Challenges/Rewards → Actions; Team-Fans, Einzelwerte und kompakte Track-/Tourinformationen. Next Tour Leg nur bei bestehender Tour.

**Navigation/Input:** Alter Seitenweg, frühzeitige Confirm-/Back-Eingabe kann Reveal beschleunigen. Nach Reveal wird Back wie eine Bestätigung der aktuellen Aktion behandelt. Weiter zur nächsten Tourleg über vorhandenen Flow; Single-Race-Retry nur wenn erlaubt.

**Probleme/Inkonsequenzen:** Mehr Pflichtseiten und anderes Back-Verhalten als Solo; Navigation und Informationshierarchie uneinheitlich. Keine allgemeine Championship-Szene.

**Technisches Risiko:** Tourfortschritt/Snapshot und Team-/Solo-Records bleiben getrennt. Ein globaler Retry-Button könnte ansonsten bereits abgeschlossene Tourleg neu starten.

**Verbesserung:** Gleicher Ergebnisrahmen/Back-Vertrag, Tour-specific Actions aus vorhandenen Regeln; Aktionen dürfen gesperrte Optionen erklären statt sie dennoch zu senden.

### I24 — Settings und Kategorien

**Dateien:** `settings/{screen,model,sections,widgets,detail,controller,dialogs}.lua`, Preferences-Schema/Runtime/Bindings/Display; Setup-Skin.

**Zweck/Layout:** Sechs Kategorien links, sieben sichtbare Reihen in scrollbarem Mittelfeld, Beschreibung/Preset-/Controllerpanel rechts; Back links unten, Reset-All oben rechts. Kein sechsfaches GUI-Duplikat.

| Unteransicht | Vorhandene Funktionen | Eingabe-/UX-Besonderheit | Verbesserung |
|---|---|---|---|
| Audio | Master/Music/SFX/Ambience/UI 5%-Schritte; Menu Music, Dynamic Music, Mute Unfocused; Quiet/Balanced/Loud | 8 Optionen, nur 7 gleichzeitig sichtbar; Left/Right ändern Werte, Enter/Klick erhöht bzw. toggelt; kein belegter Drag-Slider | Scrollindikator und Wertänderung klar; bestehende getrennte Busse behalten |
| Controls General | Steering/Throttle/Brake Deadzones, Sensitivity, Response | Gameplaypräferenzen, Menü-Navigationsschwelle separat | Eindeutig „Driving controls“, keine Wirkung auf Menüführung behaupten |
| Controls Controller/Keyboard | Binding-Capture, expliziter Konflikttausch, Reset je Gerät; Controller-Test | Tabs, reservierte Menü-/Pause-/Restarttasten; Capture hat eigenen Routerpfad | Aktuellen Scope/Cancel-Prompt unmissverständlich zeigen |
| Graphics | AUTO/Performance/Low/Medium/High/Ultra, Fullscreen/Windowed, Dynamic Resolution, V-Sync, Frame Limit, Render Scale | Display-Modus benötigt Neustart; Auto-Level ist verborgen; Desktopfilter | Kennzeichnung „Restart“ direkt am Wert statt pauschal sofort |
| Gameplay | Driving Assists, Speed Camera; Replay Intro außerhalb Rennen | Assists gelten ab nächstem Rennen; Replay aus Pause deaktiviert | Gültigkeitszeitpunkt an der Aktion anzeigen |
| Accessibility | HUD 90/100/110/120 %, Strong UI Focus, Reduced Stage Flashes, Reduced Bright Effects | Bereits echte Preferences, aber GUI-Anschluss nicht überall gleich | Gemeinsame Policy für alle Screens; Menütext separat lesbar halten |
| Credits/Update | View Credits außerhalb Rennen; Check for Updates nur mit verfügbarem Launcher | Credits ist zugleich Hauptmenüpunkt; pausiert deaktiviert | Beide Wege behalten, kontextabhängige Deaktivierung erklären |

**Navigation/Input:** Up/Down mit Scrollfenster; Left/Right Werte/Zone/Tab; Tab oder LB/RB Kategorie; Maus per Rows/Tabs/Kategorien; Back zum Main Menu oder Pause. Settings restauriert den eigenen UI-Zustand bereits über `state.settings_ui`.

**Probleme/Inkonsequenzen:** Kleine Subtexte, komplexe drei Zonen und globale „Changes apply instantly“-Zeile trotz Ausnahmen. Mausrad wird hier nicht wie im Credits-Reader explizit ausgewertet; Scrollen per Fokus funktioniert.

**Technisches Risiko:** Reset betrifft nur Preferences, nicht Progress. „Restart Now“ muss über vorhandenen Displayadapter laufen. Kein neuer Save-/Bindingadapter.

**Verbesserung:** Zonen/Fokus und unmittelbare/nächste/neustartpflichtige Wirkung klarer machen. Sieben sichtbare Zeilen sind für Settings vertretbar; der No-Scroll-Vertrag betrifft den Rennstart, nicht zwangsläufig jede Optionenliste.

### I25 — Settings-Dialoge

**Dateien:** `settings/dialogs.lua`, `settings/screen.lua`, `app/input_router.lua`, `core/preferences/bindings.lua`, `core/preferences/display.lua`.

**Zweck/Layout:** Modal im selben Screen: Capture Input, Swap Bindings, Restore Category/All/Device Bindings, Restart to Switch. Gedimmter Hintergrund, Erklärung, Confirm-/Cancel-Buttons; Cancel bzw. Later ist Default.

**Navigation/Input:** Fokus nur im Modal, Richtungen wechseln Dialogaktionen, Confirm akzeptiert, Back cancelt. Capture akzeptiert passende physische Inputs; Esc oder Controller Start cancelt. Pointertest nur auf Modalbuttons.

**Probleme/Inkonsequenzen:** Andere Dialogdarstellung/Copy als Pause; ein generisches „Restore / Confirm“ benennt nicht immer präzise die konkrete Aktion.

**Technisches Risiko:** Controller-Disconnect beendet Capture; expliziter Konfliktswap darf nicht durch allgemeine Confirm-Abkürzung umgangen werden. Reset darf niemals Fans/Records/Tour löschen.

**Verbesserung:** Darstellung und Aktionsverben vereinheitlichen; sichere Defaults, Input-Capture und bestehende Mutationsfunktionen erhalten. Keine zusätzliche Startbestätigung.

### I26 — Credits / Listen / Lizenzleser

**Dateien:** `credits/{screen,content,model,layout,measure,wrap,icons}.lua`, `game/content/credits.lua`, gebündelte Lizenztexte aus `game.project`.

**Zweck/Layout:** Sechs Inhaltssektionen; linke Contentfläche, rechte Sectionsleiste; verschachtelte Listen/Detail/On-Demand-Lizenztext. Zwölf Textzeilen im Reader, echte Scrollfunktion und Fontmetriken.

**Navigation/Input:** Richtungen/Confirm/Back; PageUp/PageDown, Left/Right für Notices, Shoulder für Sections, Mausrad für Reader. Back steigt `license → detail → list → sections → Aufrufer` auf.

**Probleme/Inkonsequenzen:** Umfang rechtfertigt Scrollen, aber Breadcrumb-/Back-Ziel könnte sichtbarer sein. Positive Ausnahme: reduzierte Blitze/Helligkeit und High Contrast sind hier direkt berücksichtigt.

**Technisches Risiko:** Lazy-Laden und Legaltexte nicht vereinfachend entfernen; Glyphen/UTF-8/Zeilenumbruch weiter testen. Lizenzressourcen müssen im Bundle bleiben.

**Verbesserung:** Lesefokus und klaren Rückpfad verbessern; metrische Textbehandlung als Referenz für lange UI-Copy verwenden, nicht ganzen Reader umschreiben.

### I27 — Errors, Save-/Gerätehinweise, Diagnose

**Dateien:** `game/ui/graphics_panel.lua`, `hud/w_debug.lua`, `common/widgets.lua`, `common/view.lua`, lokale `state.error`-Darstellungen in Difficulty/Assists/Settings/Loading; `results/screen.lua` Save-Pending.

**Zweck/Layout:** Kein eigener Notification-Screen. Persistenter Controllerfehler über Hilfeleiste; Save-Status in Settings, lokaler Loading-Hinweis; 15-s-Software-GPU-Banner; F1-Grafik-/Wetterdiagnostik nur Development.

**Navigation/Input:** Meist rein informativ; Recovery erfolgt über normale Settings-/Back-/Reconnect-Aktionen. F1 toggelt Debug, kein produktiver Settingsersatz.

**Probleme/Inkonsequenzen:** Unterschiedliche Position/Lebensdauer/Schreibweise; lange technische Gerätezeile; Solo-Save-Pending fehlt im neuen Pfad. Im Reconnect-Zustand kann Back unmittelbar den Rennkontext verlassen.

**Technisches Risiko:** Lokale Errorflags stehen für verschiedene Aufgaben; eine gemeinsame rote Toastfarbe würde noch keine Zuständigkeit/Recovery lösen. Debug nicht versehentlich in Release exponieren.

**Verbesserung:** Kleine gemeinsame Statusdarstellung mit Text, Zustand und erreichbarer Abhilfe; aktuelle Besitzer der Fehlermeldungen behalten. Persistenzfehler bis zur Klärung auffindbar halten.

## 3. Prüfkatalog: ausdrücklich nicht implementierte Screens

| Prüfpunkttyp | Tatsächlicher Befund | Auswirkung auf den Plan |
|---|---|---|
| Driver Selection | Kein registriertes Screenmodul; Solo nutzt `roster.default_player()`; Co-op hat feste Identitäten aus `coop_flow.humans()` | Kein Pflichtschritt im neuen Startfluss. Spätere Auswahl separat spezifizieren und verfügbare Roster-/Assetverträge prüfen |
| Kart Selection | Keine erreichbare Auswahl; `driver.kart_asset`/Rosterauflösung liefert Paarung | Kein Kartcustomizer innerhalb dieses Redesigns |
| Garage | Am 23.10.2026 entfernt, in `docs/ui-architecture.md` dokumentiert; Fallbackcopy ist kein Implementierungsnachweis | Keine automatische Wiederherstellung früherer Garage-/Cosmetic-Systeme |
| Solo Mode Selection | Solo führt direkt zum Trackablauf; Co-op hat eigene reale Moduswahl | Kein leeres „Single Race“-Untermenü hinzufügen |
| Championship UI | Core-Vorbereitung `core/race/championship.lua`, aber kein Solo-Tournament-Screen | Vorhandene Co-op-Tour nicht mit allgemeinem Championship-Modus gleichsetzen |
| Minimap | Kein Minimapwidget/Atlas/Layout; Guidance = Richtung + Entfernung | Als getrennte Featureentscheidung behandeln |
| Pit Stop UI | `core/track/pitlane.lua`: ausdrücklich Infrastruktur ohne Stop/Service/Speedlimit | Keine Reparatur-/Tank-/Tire-Aktionen erfinden |
| Audio/Graphics/Controls als eigene GUI-Szenen | Unteransichten des einen Settings-Screens | Gemeinsame Widgets und Rückwege erhalten |
| Welt-/DLC-Auswahl 2–10 | Nur `metal` registriert | Skalierbare Datenstruktur planen, keine Weltgenres oder DLC-Berechtigungen als vorhanden darstellen |
| Universeller Error-Dialog | Lokale Meldungen und spezifische Dialoge, kein globaler Manager | Vereinheitlichte Darstellung vor neuer Infrastruktur |

## 4. Separater Distributions-Launcher

Außerhalb des Defold-Spiels existiert eine echte Benutzeroberfläche: [launcher.slint](../launcher/ui/launcher.slint), [ui.rs](../launcher/src/ui.rs), [worker.rs](../launcher/src/ui/worker.rs), `launcher/src/updater.rs`.

**Zweck/Layout:** Versions-/Statuskopf, Release Notes bzw. About, Fortschritt, Play Current Version, Check/Retry, Update Now bei verfügbarem Update, Restore Previous Application bei Recovery; Beta-Kanal, explizite Zustimmung zu Channel-/Downgrade-/Restore-Wechseln, Check on Startup und Play after Update.

**Navigation/Input:** Native Slint-Widgets mit Desktop-Maus/Tastatur; About ist ein lokaler Ansichtswechsel. Keine behauptete Gamepadnavigation und kein Defold-GUI-Screen.

**Probleme/Inkonsequenzen:** Schlichtere Download-/Systemsprache als das Spiel, breite generische Zustimmungscheckbox; ein vollständiger Laufzeit-/Accessibility-Audit des Launchers wurde hier nicht ausgeführt.

**Technisches Risiko:** Signaturen, atomare Updates, Rollback und Save-Kompatibilität sind eigene Distributionsverträge. Sie dürfen nicht im Zuge des Game-UI-Redesigns vereinfacht werden.

**Empfehlung:** Optional spätere visuelle Angleichung von Farben/Logo/Typohierarchie; eigener Review-/Testumfang. Nicht zum Defold-Refactor hinzufügen und keine neuen Updates auslösen.
