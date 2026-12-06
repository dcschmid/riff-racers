# S5U-05 — macOS-Vorprüfung: Einstellungen, Erweiterungen, Architektur

Stand: 2026-12-06. Branch `0.2.0-alpha.1`, Start-Commit `d33ae591`. **Nur gelesen und gemessen. `game.project` nicht geändert, nichts gebaut, nichts hochgeladen.** Der einzige Netzzugriff waren zwei `GET`-Downloads der öffentlichen Defold-1.14.1-Engines (zum Lesen der Mindestversion; danach gelöscht) und ein `GET` auf `build.defold.com/actuator/health`. Es wurde **kein Projektinhalt** an einen Server gesendet.

**Status: PASS** nach der Abnahme des Pakets (Konfiguration, Engine/Erweiterungen, Architekturziel und Freigabediff sind dokumentiert). Das sagt **nichts** über einen lauffähigen Mac-Build: der ist `NOT TESTED` und kommt frühestens in S5U-06 als `BUILD PASS`.

## 1. Werkzeuge (Schritt 1)

| Punkt | Wert |
|---|---|
| `bob.jar` | 1.14.1, SHA-1 `ee283d4dad9fa451dd6399d83602e1dc25133681`, Kanal stable (identisch zu `tools/defold-version.json`) |
| Java | OpenJDK 25.0.5 |
| Plattformnamen für `bob --platform` | `x86_64-macos` und `arm64-macos` werden akzeptiert (`resolve` ohne „not supported“); **`x86_64-osx` wird abgelehnt**. In `desktop.appmanifest` stehen dagegen `x86_64-osx`/`arm64-osx`: das sind die Schlüssel des App-Manifests, nicht der CLI |
| Versionserhöhung | keine |

## 2. `[osx]` und Manifeste im Projekt (Schritt 2)

| Einstellung | Ist im Projekt | Default in bob 1.14.1 |
|---|---|---|
| `[osx]`-Sektion in `game.project` | **fehlt vollständig** | – |
| `osx.bundle_identifier` | nicht gesetzt | `example.unnamed` |
| `osx.bundle_name` | nicht gesetzt | leer (max. 15 Zeichen) |
| `osx.bundle_version` (CFBundleVersion) | nicht gesetzt | `1` |
| `osx.app_icon` | nicht gesetzt | keiner (es entsteht dann das Standardsymbol der Engine) |
| `osx.infoplist` / `osx.privacymanifest` | nicht gesetzt | `/builtins/manifests/osx/Info.plist` / `PrivacyInfo.xcprivacy` |
| `osx.default_language` / `osx.localizations` | nicht gesetzt | `en` / `en` |
| `[project] title` | `RIFF RACERS` (11 Zeichen) | – |
| `[project] version` | kommt nur aus dem Release-Overlay (`versioning.settings()` schreibt `[project] version = <GAME_VERSION>`); nicht in `game.project` | – |
| `[display] high_dpi` | nicht gesetzt (= 0, ohne `NSHighResolutionCapable`) | 0 |
| App-Manifest | `/game/render/desktop.appmanifest` (Eintrag in `[native_extension]`) | – |

Aus dem Standard-`Info.plist` der Engine (aus `bob.jar` gelesen): `CFBundleIdentifier`=`osx.bundle_identifier`, `CFBundleShortVersionString`=`project.version`, `CFBundleVersion`=`osx.bundle_version`, `CFBundleDisplayName`=`project.title`, `CFBundleIconFile`=`icon.icns`, **`LSMinimumSystemVersion` = 12.0**. Ohne eigene Werte würde ein Mac-Bundle also die Kennung `example.unnamed` tragen: das **darf nicht** ausgeliefert werden.

Das App-Manifest enthält bereits macOS-Einträge für beide Architekturen (`x86_64-osx`, `arm64-osx`): Metal und OpenGL, `MoltenVK`/Vulkan ausgeschlossen. Der Kopf der Datei sagt, sie sei aus den Grafikentscheidungen von Defold **1.13.2** erzeugt; ob die Metal-Bibliotheken dieses Manifests mit dem Engine-Stand 1.14.1 sauber linken, ist **nicht** gemessen (das zeigt erst ein Build, S5U-06).

**Nachgeprüft in der Defold-Quelle (Tags 1.13.2 und 1.14.1, `editor/src/clj/editor/app_manifest.clj`, öffentlich gelesen) und im Handbuch (`defold.com/manuals/app-manifest/`, das teils neuer als 1.14.1 ist):**

| Befund | Folge |
|---|---|
| In 1.13.2 schrieb die Auswahl „Metal“/„OpenGL & Metal“ für macOS **ausdrücklich** `libs: graphics_metal`, `engineLibs: platform`, Symbole und Frameworks Metal/IOSurface/QuartzCore und schloss Vulkan/MoltenVK aus. Genau das steht in `desktop.appmanifest` | der Eintrag ist ein gültiger Altstand |
| In 1.14.1 schreibt der Editor für **Metal nichts mehr** („Metal and its frameworks/platform library are provided by the engine defaults“) und für „OpenGL & Metal“ nur noch die OpenGL-Teile (`libs: graphics`, Symbol `GraphicsAdapterOpenGL`, Framework `OpenGL`); der Editor räumt beim Speichern die alten Einträge ausdrücklich weg („redundant entries written by older editors“) | die alten Metal-Zeilen sind dort **redundant**, nicht dokumentiert falsch |
| Das Handbuch nennt für macOS Metal als Standard („macOS uses the native Metal backend by default“) | die Absicht unseres Manifests (OpenGL + Metal, kein MoltenVK) entspricht der 1.14.1-Auswahl „OpenGL & Metal“ |
| `bob.jar` 1.14.1 enthält eine `AppManifestMigration`; sie benennt nur alte Bibliotheksnamen um (`dmglfw`→`platform`, `dmglfw_vulkan`→`platform_vulkan`), `platform` steht bereits so in unserer Datei | keine automatische Umstellung nötig oder zu erwarten |

**Bewertung:** Dass der Build wegen der Metal-Zeilen scheitert, ist weder belegt noch ausgeschlossen (doppelte Einträge werden vom Build-Server normalerweise zusammengeführt, das ist **nicht** gemessen). Vorgehen in S5U-06: **zuerst unverändert bauen** (das ist das Manifest, mit dem Linux und Windows nachweislich laufen). Scheitert der Mac-Build an den Metal-Einträgen, ist die dokumentierte Umstellung auf die 1.14.1-Form (nur OpenGL-Teile, Metal aus den Engine-Standards) ein **eigener Änderungsvorschlag mit Freigabe**, kein stilles Zurechtbiegen.

**Handbuchseiten macOS und Windows (`defold.com/manuals/macos/`, `/windows/`, 2026-12-06 gelesen):**

| Aussage des Handbuchs | Folge für das Update |
|---|---|
| macOS: Vor der Veröffentlichung braucht die Startdatei Ausführungsrechte für alle (`chmod +x Game.app/Contents/MacOS/Game`); standardmäßig hat nur der Eigentümer sie | in S5U-06 die Rechte der Mach-O-Datei im erzeugten `.app` prüfen, in S5U-08 beim ZIP erhalten (Rechte und Symlinks), nicht nachträglich „reparieren“ ohne Befund |
| macOS: Software außerhalb des Mac App Store muss von Apple notarisiert sein, damit sie ab Catalina standardmäßig läuft (Signieren mit Developer-ID, `notarytool`/`stapler`) | ohne Developer-ID-Konto ist der Build **unsigniert und nicht notarisiert**; Gatekeeper blockiert ihn dann beim ersten Start. Das gehört als Spielerhinweis in S5U-08/09 und macht den Mac-Release höchstens zu einer „Testversion mit Freigabe von Hand“ |
| macOS: empfohlene Entitlements `allow-jit`, `allow-unsigned-executable-memory`, `allow-dyld-environment-variables`; bobs eigene `entitlements-release.plist` (aus `bob.jar` gelesen) enthält `allow-jit`, `allow-unsigned-executable-memory` und `disable-library-validation` | nur relevant, wenn signiert wird; kein Bestandteil dieses Updates, aber für eine spätere Signierung festgehalten |
| macOS: Datenschutz-Manifest wird mit dem Standardwert der Engine in das Bundle eingebunden | keine Änderung nötig |
| Windows: `.ico` mit mindestens 16, 24, 32, 48 und 256 px; das Handbuch erzeugt sie mit `magick … -compress None -define icon:auto-resize=256,128,96,64,48,32,24,16` | stimmt mit S5U-03 überein: unsere Datei hat genau diese acht Größen, und **unkomprimierte (BMP-)Frames** waren die Voraussetzung dafür, dass bob die Slots ersetzt |

## 3. Vorschlag zur Konfiguration (Schritt 3, **nicht angewandt**)

Ein vorhandener Wert wird nirgends überschrieben, weil nichts vorhanden ist. Die Kennung ist **nicht frei erfunden**, sondern aus der in den Repository-Dateien tatsächlich genannten Domäne des Studios abgeleitet (`brimframe.de` in `LICENSE.txt`, die itch-Seite `brimframe.itch.io/riff-racers`). **Das ist eine Entscheidung für dich:** eine Bundle-ID ist nach der Veröffentlichung kaum zu ändern (Gatekeeper-/TCC-Zuordnung, Einstellungen, spätere Signierung).

**Entscheidung des Eigentümers (2026-12-06): `bundle_identifier = brimframe.riffracers`** (statt meines Vorschlags `de.brimframe.riffracers`). Zwei Segmente sind für `CFBundleIdentifier` zulässig (erlaubt sind `a-z A-Z 0-9 . -`); Apple empfiehlt Reverse-DNS mit der Top-Level-Domain vorn, verlangt es aber nicht. Der Wert ist damit nach der Veröffentlichung wie jede Bundle-ID kaum noch zu ändern. Der Diff unten trägt diesen Wert; er ist **weiterhin nicht angewandt**.

Diff (Kleinbuchstaben, nur `a-z 0-9 . -`):

```
[osx]
app_icon = /assets/branding/icon/riff_racers_macos.icns
bundle_identifier = brimframe.riffracers
bundle_name = RIFF RACERS
bundle_version = 1
```

| Zeile | Begründung / Gegenprobe |
|---|---|
| `app_icon` | die `.icns` aus S5U-02 liegt im Repository (`assets/branding/icon/riff_racers_macos.icns`); ihr Inhalt wird erst in S5U-06 gegen das fertige `.app` geprüft |
| `bundle_identifier = brimframe.riffracers` | vom Eigentümer gewählt; abgeleitet vom Studionamen (`brimframe`, itch-Konto und Domain `brimframe.de`) |
| `bundle_name` | 11 Zeichen, unter dem Limit von 15 |
| `bundle_version = 1` | numerisch; **bewusst nicht an die Spielversion gekoppelt:** `CFBundleShortVersionString` trägt bereits `project.version` aus dem Overlay. Bei jedem öffentlichen Mac-Build muss diese Zahl **steigen** (Vorschlag: pro Release hochzählen und im Ledger festhalten) |

Der Diff wäre genau **eine neue Sektion mit vier Zeilen am Dateiende**, sonst nichts (kein `high_dpi`, kein eigener `Info.plist`, kein Datenschutz-Manifest, solange S5U-06 nichts anderes zeigt). `[display] high_dpi` bleibt bewusst aus: das wäre eine Darstellungsänderung am Spiel und gehört nicht in dieses Update.

## 4. Native Erweiterungen (Schritt 4)

| Erweiterung | Quelle | `x86_64-macos` | `arm64-macos` |
|---|---|---|---|
| `RiffWindow` (`native/riff_window`) | eigene, 1 Quelldatei | Quelltext **kompiliert unter `#if defined(DM_PLATFORM_LINUX)` nur dort X11-Code**; auf allen anderen Plattformen gilt der `#else`-Zweig mit Stubs (`available()`=false, `set_fullscreen` meldet „unsupported platform“, `is_fullscreen`=nil); `ext.manifest` hat keine Bibliotheken und keine plattformspezifischen Einträge | wie links |
| Weitere Erweiterungen / Abhängigkeiten | `game.project` hat **keine** `dependencies`; `git ls-files` zeigt nur das eine `ext.manifest` | – | – |

Befund: Es gibt **keinen** Grund, dass `RiffWindow` auf macOS nicht kompiliert (der Stub-Pfad hat keine Systemheader), aber **ob der Defold-Build-Server beide macOS-Ziele erfolgreich baut, ist nicht belegt**. Das Projekt hat eine eigene Engine (App-Manifest + Erweiterung), die der Build-Server linken muss; der Server meldet sich gesund (`status: UP`), ein Bau ist nicht gelaufen. **Nicht `BLOCKED`:** es gibt keinen Beleg für ein fehlendes Binary, nur noch keinen Beleg dafür, dass es gebaut werden kann.

Eine Folge für S5U-06 muss ausdrücklich genannt werden: Ein macOS-Build **auf Fedora** geht nur über den Defold-Build-Server (Cloud, `build.defold.com`). Dabei werden **Projektquelltext und Erweiterung der eigenen Engine an einen externen Dienst gesendet**. Das ist der Weg, den das Projekt für die eigene Linux-Engine nach `docs/automation-bridge.md` bereits benutzt („engine built by the Defold extender“); trotzdem ist es eine Weitergabe von Projektinhalt, die ich in S5U-06 nicht stillschweigend voraussetze, sondern vorher ansage.

## 5. Mindestversion (Schritt 5)

Gelesen aus den öffentlichen Standard-Engines 1.14.1 (Mach-O-Kopf, `LC_BUILD_VERSION`), nicht aus dem eigenen Projekt-Build:

| Engine | CPU | Plattform | Mindest-macOS | SDK |
|---|---|---|---|---|
| `x86_64-macos/dmengine` | x86_64 (Intel) | macOS | **12.0** | 27.0 |
| `arm64-macos/dmengine` | arm64 (Apple Silicon) | macOS | **12.0** | 27.0 |

Das passt zu `LSMinimumSystemVersion = 12.0` im Standard-`Info.plist`. Die eigene Engine des Projekts (anderes App-Manifest: Metal statt MoltenVK) kann eine andere Mindestversion tragen; **maßgeblich ist deshalb erst der Mach-O-Kopf der selbst gebauten Engine in S5U-06**. Bis dahin lautet die dokumentierte Angabe: **macOS 12.0 oder neuer (aus der Standard-Engine, nicht für das eigene Bundle bestätigt)**.

**Das Spiel ist auf macOS nicht getestet.** Weder Start, Rendering, Eingabe noch Audio wurden auf einem Mac gesehen; es gibt keinen Mac in diesem Auftrag.

## 6. Freigabediff (Schritt 6)

Siehe §3. **Freigabe erteilt am 2026-12-06** (Eigentümer: „ja mach das und gebe ich so frei“) für genau diesen Diff mit `bundle_identifier = brimframe.riffracers`. Angewandt in einem eigenen Commit nach diesem Protokoll: vier Zeilen in einer neuen Sektion `[osx]` am Dateiende, sonst nichts. `bob --platform x86_64-macos resolve` liest die Datei ohne Fehler. Die Freigabe gilt nur für diese vier Zeilen (kein `high_dpi`, kein eigener `Info.plist`).

## 7. Arbeitsverzeichnisse (Schritt 7, Plan für S5U-06)

Defold schreibt pro Plattform in `<output>/<platform>/` und `bob distclean`/`clean` löscht den **gesamten** Build-Ordner. Deshalb:

| Zweck | Pfad (geplant, nicht angelegt) |
|---|---|
| Intel | `build/s5u06/x86_64-macos` (eigenes `--build-output`, eigenes `--bundle-output`) |
| Apple Silicon | `build/s5u06/arm64-macos` |
| Bündel-Ausgabe | getrennt je Architektur, **nicht** unter `build/` (bob lehnt `--bundle-output` in `build/` ab; Muster wie in S5U-03: `dist/s5u06-<arch>-bundle`) |
| Kein `distclean` zwischen den Architekturen; keine Berührung von `dist/beta/0.1.0-alpha.1` |

## 8. Tests und was nicht geprüft ist

| Prüfung | Ergebnis |
|---|---|
| `bob.jar --version`, `java --version`, Repository-Stand | gelesen (siehe §1) |
| Plattformnamen gegen `bob` | `x86_64-macos` und `arm64-macos` akzeptiert, `x86_64-osx` abgelehnt |
| Defaults der `[osx]`-Einstellungen aus `meta.properties` und Standard-`Info.plist` aus `bob.jar` | gelesen, keine erfundenen Werte |
| Mach-O-Köpfe der Standard-Engines beider Architekturen | gelesen (Mindest-macOS 12.0) |
| Native-Extension-Matrix | Quelltext und Manifest gelesen; **Build `NOT TESTED`** |
| App-Manifest-Metal-Einträge gegen 1.14.1 | `NOT TESTED` |
| Mac-Start, Gatekeeper, Signierung, Notarisierung | `NOT TESTED` (kein Mac, keine Apple-Developer-ID; Signierung ist nicht Teil dieses Updates, Gatekeeper-Hinweis für Spieler gehört in S5U-07/08) |

## 9. Freigaben und Rücknahme

| Freigabe | Stand |
|---|---|
| (a) Design | erteilt (S5U-02) |
| (b) `game.project` | `[windows]` erteilt (S5U-03); `[osx]` erteilt und angewandt (§6) |
| (c) Butler-Push | offen, nicht Teil dieses Pakets |

Rücknahme: `git revert <Commit>` (nur dieses Dokument).
