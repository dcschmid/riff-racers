# ALPHA-06 — Lizenzinventar und Verteilungspflichten der Alpha-Bundles

Stand: 2026-11-30, Quell-Commit der Bundles `dcc468cd0a378e222603061862c17a658cdfdccb` (`0.1.0-alpha.1+rc.1`, Channel `beta`, sauberer Baum). **Das ist eine technische Zusammenstellung, kein Rechtsrat.** Sie entscheidet rechtlich nichts: ungeklärte Zeilen sind aufgelistet und bleiben Blocker (Gate G09), bis der Inhaber entscheidet. Rohdaten: [artifacts/alpha06/license-audit.json](artifacts/alpha06/license-audit.json), Werkzeug: `tools/release/license_audit.py`. Vorarbeit für Audio: [rights-inventory.md](rights-inventory.md) (ALPHA-04).

## 1. Methode

1. **Was die Bundles laden können:** Das Werkzeug startet bei den Bootstrap-Ressourcen aus `game.project`, folgt jedem `/assets/…`- und `/game/…`-Verweis in den Textressourcen des Projekts (Collections, Game Objects, Modelle, Atlanten, Cubemaps, Sounds, Factories, Materialien, Skripte) und sammelt die Quelldateien der Inhalte (glb, png, svg, ttf, ogg, wav): **508 Dateien** (294 GLB, 80 PNG, 2 TTF und die Klänge). Die Bob-Berichte der beiden Bundles (`reports/*-bob.json`, je 12 252 Ressourcen) bestätigen die Klänge: **132 `.oggc`**, identisch mit der Audio-Inventarliste von ALPHA-04 (keine Datei zu viel, keine zu wenig).
2. **Abdeckung:** jede Quelldatei muss von einer Zeile in `assets/licenses/registry.json` (Felder `output`, `source`, `runtime_outputs`; Klammer- und Platzhaltermuster) abgedeckt sein; Klänge über das Audio-Inventar.
3. **Pflichten:** jeder Lizenztext, den eine Registerzeile nennt, muss im Bundle liegen; Linux-Laufzeitbibliotheken brauchen Hinweis und Quellarchiv (SHA-256 gegen `tools/release/runtime-lock.json`); die Windows-Vulkan-DLL braucht ihren Lizenztext; Defold-Lizenz und Hinweise.
4. **Gegenproben:** Durchsuchen beider Bundles nach Geheimnissen und persönlichen Daten (§5).

## 2. Inhalt der Bundles nach Kategorie

| Kategorie | Umfang im Bundle | Herkunft / Lizenz | Abdeckung / Stand |
|---|---|---|---|
| **Musik und Klänge** | 132 Dateien (Bob-Bericht) | CC0-Fremdaufnahmen (53), eigene erzeugte Klänge (28), ACE-Step-Musik (21), Kenney CC0 (15), Stable-Audio-Ausgaben (5), OpenGameArt/Freesound-Sonderfälle u. a.; Einzelheiten [rights-inventory.md](rights-inventory.md) | 117 **CLEAR**, **15 REVIEW** (L21 ×5, L30 ×3, L36 ×6, L37 ×1): **Blocker B-03** |
| **3D-Modelle** | 294 GLB erreichbar (327 Modelle im Bob-Bericht) | eigene Blender-Arbeiten und Skripterzeugnisse, **CC0-1.0** (Inhaberwidmung in `ASSETS.md`); Kenney Car Kit (CC0-1.0) für `kart.glb` | **294 von 294** durch Registerzeilen abgedeckt (davon 9 neue Zeilen aus diesem WP, siehe §4) |
| **Bilder / Texturen** | 80 PNG erreichbar | eigene Renderings und Skripterzeugnisse (CC0-1.0), Skybox per Skript, Logo (nutzerseitig geliefert, `LicenseRef-User-Supplied-Riff-Logo`, Text `RIFF-LOGO.txt` im Bundle) | **78 von 80** abgedeckt; **2 nicht abgedeckt** (§3, A6-03) |
| **Schriften** | 2 TTF | Lato Black Italic und Bold, **OFL-1.1**, Text `licenses/assets/lato-ofl-1.1.txt` im Bundle | abgedeckt, Text liegt bei |
| **Shader und Materialien** | 17 Materialien, 16 Shaderprogramme | Projektcode (`game/render/*.vp/.fp`); keine fremden Urhebervermerke gefunden (Suche nach Copyright-, SPDX-, Lizenz-, Shadertoy-Hinweisen in `game/` und `native/`: nur `game/main/gamepads.gamepads` mit Defold-Vermerk) | eigener Code; kein Beleg für Fremdcode |
| **Code** | 503 Lua-Dateien (kompiliert), 5 Skripte | Projektcode des Inhabers; **es gibt keine `LICENSE`-Datei im Repository** (A6-06) | keine Fremdbibliotheken gefunden |
| **Plugins / Erweiterungen** | `native/riff_window` (eigener C++-Code, Defold-SDK-Header, X11 dynamisch gegen das System) | eigener Code; **keine** Defold-Abhängigkeiten (`game.project` hat keinen `dependencies`-Eintrag) | kein Fremdcode ausgeliefert |
| **Defold-Engine** | `RIFFRACERS.x86_64`, `.opengl.x86_64` (Linux), `RiffRacers.exe` (Windows); Defold 1.14.1, `sha1 ee283d4d…`, `bob.jar` gegen das Pin geprüft | Defold License 1.0 (`licenses/Defold-LICENSE.txt`) und die Hinweisdateien unter `licenses/assets/defold/` (Apache-2.0, LGPL-2.0, 19 NOTICE-Dateien) (Lua, LuaJIT, mbedTLS, OpenAL, LZ4, miniz, Tremolo, Basis Universal …) | Texte liegen bei; `THIRD_PARTY_NOTICES.txt` führt sie |
| **Linux-Laufzeit** | 7 Ubuntu-22.04-Bibliotheken in `lib/` (libopenal1, libopenal-data, libsndio7.0, libmd0, libbsd0, libopengl0, libglu1-mesa), unverändert | LGPL/BSD/ISC/MIT-Stücke; Hinweise je Paket unter `third_party/notices/`, **20 Quellarchive** unter `third_party/sources/` (SHA-256 gegen die Sperrdatei geprüft: 0 Abweichungen); Austausch der Bibliotheken ist dokumentiert (`third_party/README.txt`) | **erfüllt** |
| **Windows-Laufzeit** | `vulkan-1.dll` (LunarG Vulkan Runtime x64 1.4.357.0) | `third_party/VulkanRT-License.txt` | Text liegt bei |
| **Rewind-/Show-/Pit-Inhalte** | in den Modellen oben | eigene Arbeiten (CC0-1.0, Texte `CHAMPIONSHIP-SHOW.txt`, `PIT-SERVICE.txt` im Bundle) | abgedeckt |

Nicht im Bundle (geprüft): Blender-Arbeitsdateien, `assets/source`, Referenz- und Konzeptbilder (`assets/blender/references`), Python- und Hilfswerkzeuge, Tests, Dokumentation; Rohdaten-WAV; Debug- und Entwicklerwerkzeuge (die Beta-Engine ignoriert die Entwicklerschalter).

## 3. Offene Punkte (Blocker und Entscheidungen)

| ID | Schwere | Punkt | Was entschieden werden muss |
|---|---|---|---|
| **B-03** | **P1, Blocker** | **15 Klangdateien auf Stufe REVIEW** werden mit ausgeliefert: fünf Stable-Audio-Ambience-Schleifen (`gaf/ambient_arena/cathedral/forge/frostfire/scrapyard`, hängen an der Registrierung bei Stability AI, A-10), drei Motorschleifen (OpenGameArt-Herkunft unklar, A-12), sechs Publikumsklänge, ein Kerb-Klang; KI-Musik (21 ACE-Step-Stücke) ohne urheberrechtliche Bewertung (O-12) | Inhaber: A-10, A-12 entscheiden **oder** die 15 Dateien aus dem Bundle nehmen lassen (das ändert Klang und braucht ein eigenes Paket; ich habe nichts entfernt) |
| **A6-03** | **P2** | **Zwei PNG-Dateien im Bundle ohne Registerzeile:** `assets/processed/presentation/concept/imani_reed.png`, `imani_reed_head.png` (Ausschnitte der „approved hero concept art“ für Imani Reed). Die Vorlage ist laut `ASSETS.md` KI-erzeugte Referenzkunst „no licence assertion, not embedded in runtime assets“ — die Aussage „nicht in der Laufzeit“ stimmt für diese Ausschnitte **nicht**: sie liegen im Atlas `game/ui/presentation/concept.atlas` und damit im Archiv. Sie sind ein **ungenutzter Rückfall** (`concept.lua` ist leer, keine Figur wird daraus gezeigt) | Inhaber: Rechte der Konzeptvorlage bestätigen **oder** den Rückfall aus dem Bundle nehmen. Das Entfernen ist kein Einzeiler: `shell.gui` bindet die Textur (`concept_art`), und mehrere UI-Skripte (`driver_select`, `hub`, `ceremony`, `finish`, `presentation`) setzen sie, `driver_select.lua` bei jedem Aufbau ohne Bedingung; die Prüfung `tests/test_show_presentation.py` verlangt die Dateien. Ich habe es nicht geändert |
| **A6-04** | P2, **umgesetzt (Repo)** | **Lizenztext der erzeugten Musik wird nicht ausgeliefert:** 25 Registerzeilen (`generated-*`) verweisen auf `docs/audio-production/licenses/GENERATED_OUTPUTS.md`; diese Datei liegt nicht im Bundle. `THIRD_PARTY_NOTICES.txt` nennt weder ACE-Step (MIT-Gewichte) noch Stable Audio (Community License). Im Spiel steht „Powered by Stability AI“ (`game/content/credits.lua`, Sichtprüfung O-10 offen) | Inhaber mit der Entscheidung zu B-03: Welche Texte/Hinweise gehören für die erzeugten Klänge ins Bundle? |
| **A6-06** | P3, **umgesetzt (Repo)** | **Keine `LICENSE`/EULA für das Spiel selbst.** Die Assets sind als CC0 gewidmet (`ASSETS.md`), der Code nicht; für die itch-Seite braucht es eine Aussage über die Nutzungsbedingungen | Inhaber |
| **A6-11** | P3, **umgesetzt (Repo)** | `/builtins/input/gamecontrollerdb.txt` (SDL_GameControllerDB, zlib-Lizenz) gehört zu Defolds Bordmitteln; ob Defolds Hinweisdateien ihn namentlich führen, habe ich nicht geprüft (`NOTICE.txt` nennt ihn nicht) | prüfen, ob ein Zusatzhinweis nötig ist |
| — | Hinweis | **Der Name des Inhabers** steht absichtlich als Urheber im Spiel (`credits.lua`: „CREATOR / DEVELOPER“) und in `PROJECT-MUSIC.txt`, `AUDIO_ASSETS.md` und `registry.json` sowie als GitHub-Projektpfad (`game-audio-forge`) im Bundle. Das ist Urheberangabe, kein Leck; ich habe es nicht entfernt | Inhaber bestätigt oder verlangt Entfernung |

**Stand 2026-11-30:** **Entscheidung des Inhabers 2026-11-30: freigegeben** (15 REVIEW-Klänge A-10/A-12 und die zwei Imani-Reed-Konzeptbilder A6-03 bleiben im Bundle). Das ist eine Entscheidung des Inhabers, keine rechtliche Prüfung durch mich; die Registrierung bei Stability AI (L13) bleibt seine Aufgabe. Damit sind B-03 und A6-03 als Blocker aufgehoben (Entscheidung dokumentiert, nichts im Bundle geändert). Offen bleiben A6-04 (Lizenztexte/Hinweise der erzeugten Musik), A6-06 (LICENSE/EULA) und A6-11. Für die Veröffentlichung fehlt außerdem der Windows-Test (B-02, E-5).

## 4. Was in diesem WP am Register geändert wurde

`assets/licenses/registry.json` bekam **9 Zeilen** (Commit `dcc468cd`), weil 79 erreichbare Dateien zwar in `ASSETS.md` und in den Erzeugungsskripten als Projekteigenwerk belegt waren, aber keine Registerzeile hatten (u. a. die vier Wetter-Meshes, A4-05): `riff-world-life-and-gate-props`, `riff-frostfire-snowdrifts`, `metal-circuit-razorline-frostfire` (43 Streckenabschnitte), `riff-skybox-cubemaps`, `riff-weather-volumes`, `riff-pit-crew-processed`, `riff-championship-show-processed`, `riff-menu-track-previews`, `kenney-car-kit-processed`. Alle tragen dieselbe Lizenz wie die dokumentierten Quellzeilen (CC0-1.0, Kenney: CC0-1.0) und den Vermerk, dass die Zeile in ALPHA-06 nachgetragen wurde. Das ist Buchführung nach der vorhandenen Dokumentation, **keine neue Lizenzzusage**. Das Logo lief schon über `runtime_outputs`.

## 5. Geheimnisse, persönliche Daten, Entwicklerreste

Durchsucht wurden alle Dateien beider entpackter Bundles ([artifacts/alpha06/scans/](artifacts/alpha06/scans/)): Heimatpfade, Benutzernamen, E-Mail-Adressen, GitHub-/AWS-/API-Schlüssel, private Schlüssel, Butler-/itch-Zugangsdaten, Passwort- und Tokenmuster.

| Befund | Bewertung |
|---|---|
| Heimatpfad `/home/runner`, E-Mail `bugs@continuousphysics.com`, PEM-Kopfzeilen (`-----BEGIN … PRIVATE KEY-----`) in den Defold-Engines | Zeichenketten aus Defolds Bauumgebung und der Bullet-/mbedTLS-Bibliothek; keine Schlüsselinhalte (geprüft: die Kopfzeilen stehen als Parser-Konstanten neben Fehlertexten) |
| Mailadressen von Paketbetreuern in `third_party/sources/*.dsc` und `third_party/notices/*.txt`, Adresse im LunarG-Lizenztext | gehören zu den vorgeschriebenen Quellen und Lizenztexten |
| Scheintreffer „E-Mail“ in `game.arcd` | Bytemuster im komprimierten Archiv, keine Adresse |
| **Eigene Pfade, Benutzername des Entwicklungsrechners, Tokens, Zugangsdaten: keine** | — |
| Name des Inhabers als Urheber | siehe §3, Absicht |
| Debug-Menüs / Entwicklerwerkzeuge | **nicht erreichbar:** im Release-Lauf (`channel=beta`, Release-Engine) bewirken **F1, End und Entf** im Rennen nichts Sichtbares (Bildbelege in [artifacts/alpha06/smoke/](artifacts/alpha06/smoke/)); `tests/releases.lua` belegt dasselbe für feindliche Konfigurationsschalter |
| Unnötige Rohassets | keine: das Archiv enthält ausschließlich kompilierte Ressourcen (`.meshsetc`, `.oggc`, `.luac` …); keine `.blend`, keine Quellarchive, keine WAV-Rohdaten |

## 6. Nachtrag 2026-11-30: Entscheidungen des Inhabers und Umsetzung

**Entscheidungen:** Das Repository bleibt privat; die Vollversionen sollen später für kleines Geld verkauft werden. Rechteinhaber im Copyright ist das Studio **BrimFrame**. Die eigenen Werke werden **nicht** unter einer offenen Lizenz angeboten (alle Rechte vorbehalten). **Umgesetzt im Repo am 2026-11-30 (Commit dieses Nachtrags), im Bundle erst nach dem nächsten Neubau** (die ZIPs `dcc468cd` enthalten es noch nicht).

| Punkt | Umsetzung |
|---|---|
| **A6-04 Erzeugte Musik** | `assets/audio/licenses/NOTICE-generated-audio.txt` (Modelle ACE-Step MIT, Stable Audio 3 Small, Pflichtsatz „This Stability AI Model is licensed under the Stability AI Community License, Copyright (c) Stability AI Ltd. All Rights Reserved.“ und „Powered by Stability AI“), dazu `ace-step-MIT.txt` und `stable-audio-community.txt` im Bundle; zwei Einträge in `THIRD_PARTY_NOTICES.txt` (aus `assets/licenses/third-party-extra.txt` vom Generator `credits_parse.py` erzeugt). **Noch zu tun (Inhaber):** „Powered by Stability AI“ auf die itch-/Store-Seite; Registrierung bei Stability AI (L13). Beim Verkauf ist sie **Pflicht** (kommerzielle Nutzung, kostenlos bis 1 Mio. USD Jahresumsatz) |
| **A6-06 Spiel-Lizenz** | `LICENSE.txt` im Wurzelverzeichnis jedes Bundles (Copyright (c) 2026 BrimFrame, alle Rechte vorbehalten, Alpha-Nutzungsbedingungen, keine Datenerhebung; Code geprüft: keine Netzwerkaufrufe). Der Text ist ein Entwurf **für die Alpha**; vor einem Verkauf von jemandem mit Rechtskenntnis prüfen lassen (Rückgabe, Gewährleistung, Impressum der Store-Seite) |
| **CC0-Aussagen für eigene Werke** | Entfernt: `assets/licenses/ASSETS.md` (Widmungsabsatz und etwa 35 Stellen), `PIT-SERVICE.txt`, `CHAMPIONSHIP-SHOW.txt`, `AUDIO_ASSETS.md`-Kopf (Quelle `tools/audio_pipeline/content.py`), 37 Zeilen in `registry.json` (`LicenseRef-Project-Original`). **Bleiben CC0:** Kenney Car Kit (und `kart.glb` daraus) sowie die fremden CC0-Aufnahmen. Test `test_alpha_licence_files_are_shipped_and_listed` sichert das. **Achtung:** Bereits veröffentlichte Kopien mit CC0-Widmung (öffentliche Repositories, Videos, frühere Builds) bleiben CC0; das lässt sich nicht zurücknehmen. Interne Dokumente und die Sprint-4-Prüfwerkzeuge (Stufe L34 „CC0-Widmung der Mitwirkenden“) tragen den alten Begriff noch und sind nicht Teil des Bundles |
| **A6-11 SDL_GameControllerDB** | Zlib-Lizenztext aus dem Original-Repository (`https://raw.githubusercontent.com/mdqinc/SDL_GameControllerDB/master/LICENSE`) als `licenses/assets/defold/zlib-SDL_GameControllerDB.txt`; Eintrag in `THIRD_PARTY_NOTICES.txt`. Die zlib-Lizenz verlangt für Binärverteilungen keinen Hinweis, der Eintrag ist Höflichkeit |

Prüfung: `./tools/validate --quick` PASS (1388 Tests), `tests/test_releases.py`, `tests/test_credits_parse.py`. `tools/release/license_audit.py` prüft jetzt auch `LICENSE.txt` im Bundle.

## 7. Nachtrag 2026-11-30 (später): Stability AI vollständig entfernt

**Entscheidung des Inhabers:** Nur die fünf Stable-Audio-Klänge ersetzen; ACE-Step (frei, lokal erzeugt, MIT) bleibt. **Umgesetzt im Repo** (Details: [artifacts/audio-swap/](artifacts/audio-swap/), Defektliste Abschnitt J):

- Die fünf Ambience-Schleifen (`ambient_arena`, `cathedral`, `forge`, `frostfire`, `scrapyard`, gleiche Dateinamen und Pfade, Verdrahtung unverändert) entstehen jetzt aus **CC0-Aufnahmen** (Freesound „industrial steam pipes hiss hum“, OpenGameArt „Mechanical Sounds“ von BMacZero) **plus synthetisiertem Rauschen** der eigenen Pipeline (`assets/audio/recipes.json`, `tools/audio process`). Lautheit (±0,4 LU) und Bandverteilung (tief/mittel/hoch) entsprechen den bisherigen Messwerten; Vorher/Nachher in `before-after.json`.
- **Entfernt:** die fünf Registerzeilen `generated-ambient_*`, die fünf Stable-Audio-Master (`assets/audio/source/gaf/ambient_*_phrase-v2.wav`, bleiben in der Git-Historie), der Lizenztext `stable-audio-community.txt`, der Hinweis „Powered by Stability AI“ in den Credits und in `THIRD_PARTY_NOTICES.txt`, der Stability-Absatz in `NOTICE-generated-audio.txt` (nur noch ACE-Step).
- **Folgen für die Rechte:** Stufe **L21 entfällt**; die REVIEW-Zählung sinkt von **15 auf 10** (L30 ×3 Motorschleifen, L36 ×6 Publikumsklänge, L37 ×1 Kerb); CLEAR 122 von 132. **Keine Registrierung bei Stability AI nötig, kein „Powered by Stability AI“ auf der itch-Seite, kein Community-License-Text.** Die Entscheidungen A-10 und L13 sind gegenstandslos. Die Rechtsfrage zur KI-Musik (ACE-Step, O-12) bleibt unverändert.
- **Noch offen:** Die neuen Schleifen sind **nicht gehört** (Hörstatus „provisional“, wie alle Ambience). Hörproben alt/neu: `build/alpha08/listening/{old,new}/` (nicht in Git).
- **Bundle:** erst der Neubau auf dem finalen Commit enthält die Änderung; die ZIPs `dcc468cd` tragen noch die Stable-Audio-Klänge.

