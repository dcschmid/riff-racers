# Sprint 3 (Partikel-FX und lebende Strecken) — AP-20: Anbindung an die Barrierefreiheit, ohne UI-Konflikt

Stand: 2026-11-20. Alle Zahlen stammen aus Läufen dieses Pakets (Werkzeuge in Abschnitt 13, Rohdaten in `accessibility/`) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT IMPLEMENTED`, `NOT TESTED` oder `BLOCKED`.

## 1. Kurzfassung

* **Status PASS, mit zwei benannten Lücken** (Abschnitt 12: die Helligkeitseinstellung erreicht die Partikel-Shader nicht — das war schon vor Sprint 3 so und ist hier bewusst **nicht** angefasst; der Koop-Betrieb wurde nicht in der Engine geprüft).
* **Sprint 2 liefert keine Option „reduzierte visuelle Effekte“.** Es liefert **drei** Einstellungen (`accessibility.reduced_flashing`, `reduced_motion`, `reduced_brightness`) und einen Vertrag, welche Wirkung zu welcher gehört (`docs/engineering/ui-ux-sprint-2/05-accessibility.md` 7.1, in der UI als `calm()` in `game/ui/common/calm.lua`). Das Paket **fügt keine Option hinzu**; es hängt die Effekte an diese drei an.
* **Ein einziger Adapter** `game/core/environment/comfort.lua` (43 Zeilen, nur lesend) ist jetzt die **einzige Stelle**, an der die Effekte diese Einstellungen lesen — vorher fragten `cheer.lua`, `crowd.lua` und `fx.lua` die Schlüssel je mit eigener Abfrage ab (Abschnitt 3). Er folgt dem Vertrag von Sprint 2: **nur Helligkeit → REDUCED STAGE FLASHES**, **nur Bewegung → REDUCED MOTION**, **beides → eine der beiden** (`calm()`).
* **Standard bleibt Standard.** Ohne Einstellung (oder ohne Voreinstellungsmodul, oder mit einem dem Schema unbekannten Schlüssel) wird **nichts** reduziert; ein Test vergleicht jede Rechengröße mit dem Entwurf (Abschnitt 10, Test 6).
* **Reduziert wird nur Dekoration:** die Spitze der Blitze (×0,4), das Tempo-Pulsieren der Flammentürme (Tiefe ×0,4), die dekorativen Glut-, Rauch- und Funkenquellen (halbe Dichte), das Konfetti (halb), der Schwell der Arena (`calm`), das Fahnenwehen und die Gruppenreaktionen des Publikums. **Nie reduziert:** Warnlampen und Baken, Hindernis-Rückmeldung (Kollision, Schleifen, Landung: gedämpft, aber nie unter die schwächste Standardstufe), die fünf Signal-Profile des Cue-Gates (Absprung, Boost-Rampe, Gefahrentreffer, Boxenfreigabe, Pressen-Stoß), die Strecke, die Karts, die Fahrphysik.
* **Gemessen in der Engine** (sieben Läufe à 125 s, 1280×720): Thunderforge, beide Einstellungen: Blitzspitze **1,000 → 0,400** (dieselben 25 s Blitze, **gedämpft, nicht entfernt**), Quellen-Maximum 10 → 3; Iron Chorus, nur Bewegung: Quellen-Median **6 → 4**; Frostfire Run, nur Blitze/Blinken: Pulsieren der Flammen **0,70 → 0,28** (Median).
* **Die Bedienung bleibt bei Sprint 2:** kein Menü, kein HUD, keine UI-Datei, keine Tastenbelegung wurde angelegt oder geändert (Prüfung in Abschnitt 13). Die Übergabe steht in Abschnitt 12.
* **Last:** `life.step` (Lua 5.4, Obergrenze, 3 Wechsel) **+0,4 bis +5,0 %** (+0,7 bis +5,9 µs je Bild, im Rauschen des Rechners); kein neues Objekt, keine Fabrik, kein Partikel.
* **Nicht verändert** (geprüft mit `git diff --stat` gegen die geschützten Pfade, Abschnitt 13): `game.project`, Shader, Renderpfad, Modelle, Lebensdaten der Strecken, Fahrphysik, Gegner, Warnsignale, Audio, UI/HUD, Sprint-1-Dateien.

## 2. Quellen gelesen

| Quelle | Inhalt für dieses Paket |
|---|---|
| `game/core/preferences/schema.lua`, `runtime.lua` | die Einstellungen (`accessibility.*`), Voreinstellung `false`, `get` bricht bei unbekannten Schlüsseln ab |
| `docs/engineering/ui-ux-sprint-2/05-accessibility.md` (7.1), `game/ui/common/calm.lua` | der Reduktionsvertrag von Sprint 2 (nur Helligkeit → Blitze; nur Bewegung → Bewegung; beides → `calm()`) |
| `game/render/preferences.lua`, `pipeline.lua`, `lighting.lua`, `game/core/audio/presentation.lua` | die Leser des Renderpfads (Shader-Konstante `comfort`, Bloom, Lichtflackern, Takt-Puls des Shaders) |
| `game/core/environment/{life,fx,cheer,crowd,native_animation}.lua`, `game/core/feedback/{gate,hits,jumps,strikes,effects}.lua`, `game/content/foundation/vfx.json` | die Effekte und das Cue-Gate (AP-06) |
| `docs/engineering/vfx-sprint-3/01-vfx-audit.md` (V-04), `06-vfx-architecture.md` (Feld `reduced`) | die offene Anschlussfrage der Effekt-Shader |

## 3. Bestand: was Sprint 2 liefert und wer die Einstellungen bisher las

**Sprint 2 liefert (geprüft in `schema.lua`):**

| Schlüssel | Titel in der UI | Text der UI (Kurz) | Voreinstellung |
|---|---|---|---|
| `accessibility.reduced_flashing` | REDUCED STAGE FLASHES | nimmt Takt-Pulse, Blitze und schnelles Lichtflackern aus Bühnen- und Streckenlicht, Intro, Menüs, Ergebnissen, HUD; statisches Licht und Spielsignale bleiben | `false` |
| `accessibility.reduced_brightness` | REDUCED BRIGHT EFFECTS | senkt die Zusatzhelligkeit reaktiver emissiver Effekte, den Halo der Nachbearbeitung und das Licht hinter den Menüs | `false` |
| `accessibility.reduced_motion` | REDUCED MOTION | ersetzt Gleiten, Federn, Wackeln und Hochzählen in Menüs, Ergebnissen und HUD durch kurze Blenden; Kamerafahrt des Podiums wird ein Schnitt; Spiel, Zeit, Ton unverändert | `false` |
| `accessibility.reduced_fog` | REDUCED FOG | weicher Nebel und Bodendunst | `false` (nicht Sache der Effekte) |

Eine gemeinsame Option „reduzierte visuelle Effekte“ gibt es **nicht**. Die Einstellungen sind für Menüs, HUD und Bühnenlicht gebaut; die **Strecken-Effekte** (Partikel, Blitze, Flammen, Publikum, Konfetti) kommen in den Texten nicht vor, folgen aber demselben Vertrag.

**Wer sie vor AP-20 im Effektpfad las:**

| Leser | Schlüssel | Was |
|---|---|---|
| `game/render/preferences.lua` | `reduced_flashing`, `reduced_brightness` | die Shader-Konstante `comfort` (nur `lowpoly.fp`/`lowpoly.material`) |
| `game/render/pipeline.lua` | `reduced_brightness` | Bloom auf 0,3 |
| `game/render/lighting.lua` | `reduced_flashing` | Lichtflackern 0 |
| `game/core/audio/presentation.lua` | `reduced_flashing` | Takt-Puls des Shaders 0 |
| `game/core/racers/view.lua`, `game/core/reactions/level.lua` | `reduced_motion` | Raddrehung der Kart-Ansicht, Stufe der Fahrer-Reaktionen (nicht Gegenstand der Effekte) |
| `game/core/environment/cheer.lua` (AP-18) | `reduced_flashing`, `reduced_motion` | Schwell, Fahnenwehen (je eigener Aufruf der Voreinstellungen) |
| `game/core/environment/crowd.lua` (AP-17) | `reduced_motion` | Gruppenreaktionen des Publikums |
| `game/core/environment/fx.lua` | `reduced_motion` | Dampf-/Aschewolken und Zusatzquellen |
| `game/core/feedback/effects.lua` | — (kein Leser) | Konfetti war **nicht** reduziert (Lücke) |
| `game/content/foundation/vfx.json` (AP-06) | alle drei | `reduced` je Cue-Profil, auch bei **Signalen** (Lücke, s. u.) |

Die Lücken, die AP-20 schließt: **(1)** `cheer.lua`, `crowd.lua` und `fx.lua` lasen die Schlüssel je mit einer eigenen Abfrage der Voreinstellungen (drei Schreibweisen, jede Abweichung vom Vertrag von Sprint 2 unsichtbar); **(2)** die **Blitze und das Pulsieren** der dekorativen Flammen, also genau das, was REDUCED STAGE FLASHES verspricht, hingen an **keiner** Einstellung (V-04 des Audits); **(3)** das Konfetti und die dekorativen Quellen waren **nicht** reduzierbar; **(4)** fünf **Signal**-Profile des Cue-Gates (`jump_takeoff`, `boost_pad`, `hazard_hit`, `pit_release`, `press_strike`) trugen eine `reduced`-Regel und hätten ihre Funken bei eingeschalteter Einstellung gedämpft — ein Signal des Fahrens darf nie schwächer werden.

## 4. Entscheidung: ein Adapter, keine neue Option

Die UI ist nicht fertig im Sinne dieses Pakets (Sprint 2 baut Menüs; sein Vertrag ist festgelegt), und eine neue Einstellung wäre eine UI-Änderung. Also (Schritt 2 des Pakets): **nur die Effekt-Seite** — ein Adapter mit stabilem Standardverhalten, der die **bestehenden** Einstellungen liest und dem Vertrag von Sprint 2 folgt. Wird Sprint 2 später eine gemeinsame Option einführen, genügt ein Schema-Eintrag (Abschnitt 5, Hauptschalter).

Verworfen: (a) eine eigene Option `vfx_reduced` (UI-Konflikt, doppelte Wahrheit); (b) die Einstellungen weiter in drei Modulen einzeln lesen (jede Abweichung vom Vertrag unsichtbar); (c) die Shader der Partikel (`fx.fp`, `wx_*`) die Konstante `comfort` lesen lassen (Renderpfad, Abschnitt 12).

## 5. Schnittstelle: `game/core/environment/comfort.lua`

| Aufruf | Bedeutung | Standard / Rückfall |
|---|---|---|
| `comfort.flashing()` | REDUCED STAGE FLASHES an | `false` |
| `comfort.motion()` | REDUCED MOTION an | `false` |
| `comfort.brightness()` | REDUCED BRIGHT EFFECTS an (kein Verbraucher in den Effekten, s. Abschnitt 12) | `false` |
| `comfort.calm()` | eine der beiden (`calm()` von Sprint 2): was **zugleich** leuchtet und sich bewegt | `false` |
| `comfort.flash_scale()` | Faktor auf einen dekorativen Blitz: `0,4` (`comfort.FLASH`) bei Blitz-Einstellung, sonst `1` | `1` |
| `comfort.particle_share()` | Anteil der dekorativen Partikel: `0,5` (`comfort.PARTICLES`) bei **einer** der beiden Einstellungen, sonst `1` | `1` |
| `comfort.override({flashing=,motion=,brightness=})` | ersetzt, was die Voreinstellungen sagen, für die genannten Felder; `nil` nimmt es zurück (Tests, eine andere Bedienoberfläche als das Einstellungsmenü) | kein Override |

* **Rückfälle.** Ohne Modul `game.core.preferences.runtime`, ohne `get`, bei einem Fehler in `get` (`pcall`) und bei allem, was nicht genau `true` ist: **nichts reduziert**. Es werden nur die drei Schlüssel aus `comfort.KEYS` gefragt, die das Schema kennt.
* **Hauptschalter, vorbereitet und kostenlos bis Sprint 2 ihn anlegt:** `accessibility.reduced_visual_effects` (`comfort.MASTER`). Wird er nur gefragt, **wenn das Schema den Schlüssel kennt** (`schema.by_id`; ein unbekannter Schlüssel würde in `schema.get` abbrechen), und zählt dann als alle drei zugleich. Ohne Schema-Eintrag ändert sich nichts.
* **Nur lesend.** Der Adapter hält keinen Zustand außer dem Override, ruft nichts auf und schreibt in keine Einstellung, kein Rennen, keinen Kart.
* **Je Bild gelesen**, nicht beim Start: die Einstellung wirkt also **auch mitten im Rennen** (Abschnitt 8).

## 6. Wirkung je Effektfamilie

| Familie | Rolle | Einstellung | Standard | reduziert | Stelle |
|---|---|---|---|---|---|
| Blitze (Klasse `storm`, natives Blinken) | Dekoration | Blitze | Spitze 1,0 | Spitze **×0,4**; dieselben Blitze, dieselbe Dauer | `life.lua` → `native_animation.lua` (`dim`) |
| Flammentürme mit Takt-Pulsieren (Klasse `fire`, Typ `pulse`) | Dekoration | Blitze | Tiefe des Pulsierens 0,70 | Tiefe **×0,4** (die Spitze bleibt: die Flamme brennt weiter) | dieselbe |
| Warnlampen, Baken, Gate-Lampe, Gefahrenflammen, zeitgesteuerte Teile | **Warnung** | — | wie entworfen | **unverändert** (keine Klasse, `dim` bleibt 1) | `life.lua` |
| Schwell der Arena (Flammen-Aufflackern, Lichtpools) | Dekoration | Blitze **oder** Bewegung (`calm()`) | Profil | `calm`-Faktor des Profils | `cheer.lua` |
| Fahnenwehen (zweites, schnelleres Schwingen) | Dekoration | Bewegung | Profil | **0** (die eigene Bewegung der Fahne bleibt) | `cheer.lua` |
| Gruppenreaktionen des Publikums (AP-17) | Dekoration | Bewegung | Profil | keine | `crowd.lua` |
| Dekorative Glut-, Rauch- und Funkenquellen | Dekoration | Blitze **oder** Bewegung | alle Quellen im Rang der Stufe | Rang ≤ Anteil der Stufe **× 0,5**; weiches Auslaufen (`TAIL`), nichts wird abrupt gelöscht | `fx.lua` |
| Dampf-/Aschewolken, Zusatzquellen (`extra`) | Dekoration | Bewegung | spielen | spielen nicht | `fx.lua` |
| Konfetti | Dekoration | Blitze **oder** Bewegung | Anzahl des Profils | **halb** (mindestens 1) | `effects.lua` |
| Cue-Gate, Priorität `signal` (5 Profile) | **Signal** | — | Profil | **nie reduziert** (`reduced` aus den Daten entfernt und im Gate ignoriert) | `vfx.json`, `gate.lua` |
| Cue-Gate, Priorität `feedback` (Kollision, Schleifen, Landung, Drift, Boxen-fertig) | Rückmeldung | je Profil Blitze oder Bewegung | Klasse des Ereignisses | gedämpft, aber **nie unter die schwächste Standardklasse** des Profils; nie `off` | `gate.lua` |
| Reaktionen, Strecke, Karts, Fahrphysik, Gegner, Hindernisse, Reifenrauch, Driftanzeige | — | — | — | **unverändert** (nicht Gegenstand der Effekte) | — |

**Die Helligkeits-Einstellung** (REDUCED BRIGHT EFFECTS) hat in den Effekten **keinen Verbraucher**: ihr Wirkungsort ist der Renderpfad (`comfort` im Shader, Bloom). `comfort.brightness()` ist für die Übergabe (Abschnitt 12) vorhanden und wird heute von keinem Effekt gelesen.

**Zahlen der Dämpfung.** `FLASH = 0,4` und `PARTICLES = 0,5` stehen je in einer Zeile des Adapters; `0,4` ist dieselbe Zahl, mit der das Gate seine Funken bei „Blitze“ dämpft (`scale` 0,4), `0,5` der Anteil, den Sprint 2 für das Konfetti nimmt. Sie sind Entwurfszahlen, keine Messwerte.

**Das Cue-Gate im Einzelnen** (`gate.lua`, Richtlinie in Code und Test): Signale lesen `reduced` nicht. Rückmeldungen werden mit `scale` gedämpft, die Dämpfung wird aber auf die **schwächste Standardklasse** des Profils nach unten begrenzt (`max(intensität × scale, min(intensität, schwächste Klasse))`). Beispiele (aus den echten Daten): `collision_wall` schwer 1,0 → 0,40, mittel 0,7 → 0,40, leicht 0,4 → 0,40 — ein Hindernis antwortet immer mindestens wie eine leichte Berührung; `wall_scrape` schleifen 0,6 → 0,60, grinden 1,0 → 0,60. Nur Dekoration dürfte `mode: "off"` tragen (heute trägt es kein Profil), bei Rückmeldungen wird `off` als Dämpfung gelesen. Die Profile ohne Verbraucher im Gate (`drift_*`, `boost_pad`, `hazard_hit`, `pit_*`) tragen die Regeln als Vorbereitung; der Test prüft die Richtlinie an allen.

## 7. Was keine Einstellung je berührt, und warum

1. **Warnungen von Gegnern und Hindernissen** (Baken, Warnlampen, Gefahrenflammen, Gate-Lampe): sie sind keine Klasse; `life.lua` gibt ihnen `dim = 1`. Test über **alle fünf Strecken**: jede gedämpfte native Animation ist ein Blitz oder eine pulsierende Flamme.
2. **Hindernis-Rückmeldung**: gedämpft, nie unter die schwächste Standardklasse, nie ausgeschaltet.
3. **Signale des Fahrens** (Absprung, Boost-Rampe, Gefahrentreffer, Boxenfreigabe, Pressen-Stoß): Priorität `signal`.
4. **Fahrphysik, Drift, Sprünge, Kollisionen, KI, Boxen, Reifenverschleiß, Wetter, Meisterschaft, Riff-Rewind, Audio:** der Adapter und alle Verbraucher **lesen** Einstellungen und Signale, schreiben nichts zurück (Quelltext-Wächter, Abschnitt 10).

## 8. Schalten im laufenden Betrieb, Neustart, Streckenwechsel

* **Im laufenden Rennen:** die Einstellungen werden je Bild gelesen. Die native Animation eines Blitzes oder einer pulsierenden Flamme **startet nur dann neu**, wenn sich ihr Faktor (`a.dim`) ändert — einmal, beim Umschalten, ohne ein neues Objekt (Test: `#cancels` steigt um genau 1, `creates` bleibt gleich; danach kein weiterer Neustart, solange die Einstellung steht). Die Quellen der Dekoration blenden sich über den vorhandenen Rang-Mechanismus und das weiche Auslaufen (`TAIL`, 7 s) ein und aus, nichts wird gelöscht und nichts springt.
* **Neustart des Rennens** (`life.reset`): der Zustand wird neu aufgebaut, die Einstellung wird neu gelesen; ein gedämpfter Blitz bleibt nach dem Neustart gedämpft (Test).
* **Streckenwechsel** (neuer `life.new`-Zustand): der Adapter hält nichts von der alten Strecke; der Blitz der neuen Strecke ist **ab dem ersten Bild** gedämpft (Test), ein ausgeschalteter Zustand bleibt Standard.
* **Zurückschalten** stellt die Entwurfswerte wieder her (Test: Spitze 1,0, Tiefe 0,70, alle Quellen).

## 9. Verfügbarkeit für Entwicklung und Tests

* **Schalter nur für die Entwicklung** (wie die bestehenden, in der Release-Fassung ohne Wirkung): `racing.menu_probe=1 racing.menu_reduced=1|2|3` schaltet die **vorhandenen** Einstellungen Bewegung / Blitze / beides ein (Mechanismus von Sprint 2, nicht neu); `racing.cap_comfort=1` schreibt die Messzeilen `CAPCOMFORT` (`game/main/devcap.lua`, Haken `life.comfort_probe`): je Rennsekunde der Faktor, der Anteil, die hellste Blitzspitze (der Tint, aus der Engine zurückgelesen), das Schwingen der pulsierenden Flammen und die Zahl der spielenden Quellen.
* `comfort.override` setzt die Einstellungen ohne Voreinstellungsmodul (Tests, später eine andere Bedienoberfläche).

## 10. Tests

| Test | Was | Ergebnis |
|---|---|---|
| `tests/vfx_comfort.lua` (210 Prüfungen) gegen den **echten** Adapter, die **echte** Voreinstellungs-Laufzeit und das Schema, das **echte** Gate mit den **echten** Profilen, den **echten** Code von `life`, `fx`, `effects` und die **echten** Einträge der fünf Strecken | (1) Standardwerte und Rückfälle (kein Modul, kein `get`, Fehler in `get`, nicht-`true`, jedes Feld einzeln, Hauptschalter nur mit Schema-Eintrag, Override); (2) Blitze und Takt-Flammen gedämpft, alles andere nicht — Lampen, Baken, Gate-Lampe auf **allen fünf Strecken**; Umschalten im laufenden Rennen (genau ein Neustart, nichts erzeugt), Neustart, Streckenwechsel, Zurückschalten; (3) Dichte der dekorativen Quellen unter jeder der beiden Einstellungen (Teilmenge des Standards, weich, zurück); (4) Konfetti halb, Banner/Ergebnis nicht seine Sache; (5) Cue-Gate: Signale nie, Rückmeldung nie unter der schwächsten Klasse, nur Dekoration `off`, an **allen** Profilen der Daten; (6) alles aus = exakt der Entwurf | **PASS** (210 Prüfungen) |
| `tests/vfx_stage.lua` (766 Prüfungen, Bestand AP-18, an den Adapter angepasst) | Fahnenwehen unter Bewegung 0, Schwell unter Blitzen gedämpft | **PASS** |
| `tests/test_vfx_comfort.py` (6 Quelltext-Wächter) | der Adapter ruft nichts auf und schreibt nichts; das Schema bekommt keine neue Einstellung (nur die vorhandenen `accessibility.*`); nur bekannte Dateien außerhalb von UI, Voreinstellungen und App lesen eine Einstellung (Liste mit Grund); die Effektmodule gehen über den Adapter; kein Signal-Profil trägt `reduced`, jede Regel nennt eine der drei Einstellungen, das Gate pinnt die Richtlinie; `life.lua` behält seine drei `factory.create`, der Faktor trifft nur Dekoration | **PASS** |
| Angepasste ältere Prüfungen (`vfx_razor.lua`, `test_vfx_depth/forge/razor/stage.py`) | die Wörter und Zahlen, die auf die alte Stelle der Lektüre zeigten | **PASS** |
| Mutationsprüfung (19 absichtliche Fehler, u. a.: fehlendes Modul = reduziert, Wahrheitswert zählt, Blitz-Faktor ignoriert, Partikelanteil nur aus einer Einstellung, Hauptschalter ohne Schema, jede native Animation gedämpft, Gate reduziert Signale, Rückmeldung ohne Untergrenze, Gate schaltet Rückmeldung aus, Schwell/Fahnen an die falsche Einstellung) | jeder Fehler muss einen Test brechen | **19 von 19 getötet** (17 und 18 durch `vfx_stage.lua`, die übrigen durch `vfx_comfort.lua`) |
| Engine, Standard gegen reduziert (Abschnitt 10.1) | die Wirkung der Einstellungen im laufenden Spiel | **PASS** |
| `tests/vfx_arena.lua` (Bestand AP-13, echte Rennsimulation mit zwölf Karts) | der Schwell und das Konfetti im vollen Rennen, jetzt über den Adapter | **PASS** (89 Prüfungen, 203 s) |
| `./tools/validate`, `./tools/defold build`, `./tools/defold smoke` | die maßgeblichen Schranken | **PASS**: Validate 532 s, 138 Lua-Module (`vfx_comfort PASS: 210 checks`), 494 Lua-Dateien, 503 Python-Tests; Build 0 Fehler; `RUNTIME PASS`: fünf Fahrer, Bullet-Rampen, drei gültige Runden |

### 10.1 Standard gegen reduziert in der Engine (`racing.cap_comfort=1`, 125 s, 1280×720, Debug-Engine, ein Lauf je Zeile, die vier reduzierten Läufe mit dem **endgültigen** Build dieses Pakets; die drei Standardläufe mit dem Build davor, dessen einziger Unterschied — die Regel für `particle_share` bei nur einer Einstellung — bei ausgeschalteten Einstellungen nichts tut)

| Strecke | Einstellung | Faktor Blitz | Anteil Partikel | Blitzspitze | Blitz-Sekunden | Schwingen der Flammen (Median / Max) | Quellen (Median / Max) |
|---|---|---|---|---|---|---|---|
| Thunderforge | Standard | 1,0 | 1,0 | **1,000** | 25 | — | 0 / 10 |
| Thunderforge | **beides** | 0,4 | 0,5 | **0,400** | 25 | — | 0 / **3** |
| Iron Chorus | Standard | 1,0 | 1,0 | — | — | — | 6 / 24 |
| Iron Chorus | nur **Bewegung** | 1,0 | 0,5 | — | — | — | **4** / 12 |
| Iron Chorus | nur **Blitze** | 0,4 | 0,5 | — | — | — | **4** / 12 |
| Frostfire Run | Standard | 1,0 | 1,0 | — | — | **0,70** / 0,70 | 2 / 19 |
| Frostfire Run | nur **Blitze** | 0,4 | 0,5 | — | — | **0,28** / 0,33 | 2 / 11 |

* **Die Blitze bleiben da:** in beiden Thunderforge-Läufen wirkt der Blitz in **denselben 25 Sekunden**; nur seine Spitze sinkt auf 0,4 — gedämpft, nicht entfernt. (Der Wert ist der Tint, den die Engine zurückgibt, nicht der Sollwert des Codes.)
* **Das Pulsieren bleibt da, nur flacher:** 0,70 → 0,28 (×0,40) im Median; das Maximum von 0,33 stammt aus einer Sekunde, in der Flammen mit unterschiedlichem Takt-Zeitpunkt in einem Fenster liegen (die Sonde misst größte minus kleinste Helligkeit über alle pulsierenden Flammen).
* **Iron Chorus** hat keine Blitze und keine pulsierenden Flammen: dort zeigt sich nur der Partikelanteil (Quellen-Median 6 → 4, Maximum 24 → 12 in beiden Fällen). Die Quellen sind abhängig vom Rennverlauf (Karts, Entfernung); der **Faktor 0,5** ist der Rang-Anteil im Code und im Test, die Läufe zeigen die Richtung und die Größenordnung (`NOT MEASURED`: ein Wiederholungslauf je Zeile).
* Rohdaten: `accessibility/probe-*.json` (Auswertung `tools/vfx_comfort_probe.py`); Rohläufe unter `build/ap22/` (nicht im Repository).

## 11. Kurzer Vergleich Standard / reduziert, ohne Änderung am HUD

`accessibility/thunderforge-standard-vs-reduced-both.jpg`: **links Standard, rechts beide Einstellungen** (Thunderforge, Rennsekunde ≈ 19, 1280×720, Läufe ohne Festlegung der Karts: die Positionen der Rivalen unterscheiden sich, weil es zwei getrennte Läufe sind). Was das Bild belegt: **das HUD ist in beiden Fassungen dasselbe** (Platz, Runde, Zeit, Karte, Drehzahl- und Geschwindigkeitsanzeige, Rivalen, Pfeil zum Rivalen) — das Paket hat kein HUD angefasst. Was es **nicht** belegt: die Blitze liegen in diesem Bild außerhalb des Ausschnitts, ein **Bildvergleich der Blitzstärke** ist daher `NOT MEASURED` (der Beleg dafür sind die Tint-Werte der Engine in 10.1).

Kurz, in einer Tabelle (für den, der entscheidet, was reduziert zu erwarten ist):

| | Standard | Blitze und Pulsieren reduziert | Bewegung reduziert | beides |
|---|---|---|---|---|
| Blitzspitze | 1,0 | **0,4** | 1,0 | **0,4** |
| Pulsieren der Flammen | 0,70 | **0,28** | 0,70 | **0,28** |
| Dekorative Quellen | alle | **½** | **½** | **½** |
| Dampf-/Aschewolken, Zusatzquellen | ja | ja | **nein** | **nein** |
| Konfetti | Profil | **½** | **½** | **½** |
| Schwell der Arena | Profil | **gedämpft** | **gedämpft** | **gedämpft** |
| Fahnenwehen | Profil | Profil | **0** | **0** |
| Publikum: Gruppenreaktionen | Profil | Profil | **keine** | **keine** |
| Warnlampen, Baken, Hindernis-Rückmeldung, Signale | unverändert | unverändert | unverändert | unverändert |

## 12. Grenzen und offene Entscheidungen

* **Die Partikel-Shader lesen `comfort` nicht** (V-04 des Audits, unverändert): REDUCED BRIGHT EFFECTS wirkt auf Strecken-Partikel und `wx_*`-Effekte **nicht**; ihre Helligkeit ist Sache des Renderpfads. Dieses Paket hat **keinen Shader und keine Material-Datei** angefasst (`NOT IMPLEMENTED`, gehört zu einer Entscheidung über den Renderpfad). Die Einstellung für Blitze/Blinken (die der Adapter bedient) dämpft die **Helligkeit der Quelle** (Tint der Blitze und Flammen), nicht die Emission der Partikelmaterialien.
* **Koop** wurde nicht in der Engine geprüft (`NOT TESTED`): die Einstellungen sind global; der Adapter kennt keinen Spieler. Im Lua-Test gleich für jeden Betrachter.
* **Die Engine-Läufe sind je ein Lauf je Zeile** (`NOT MEASURED`: Streuung); die Faktoren sind im Test exakt belegt, die Läufe belegen, dass sie in der Engine ankommen.
* **Auflösung:** die Läufe liefen in **1280×720**; **1280×800** nicht (`NOT MEASURED`; die Faktoren sind von der Auflösung unabhängig).
* **GPU-Zeit** reduziert gegen Standard: `NOT MEASURED` (die Faktoren senken Quellen und Helligkeit, nicht die Zahl der Zeichenaufrufe der Strecke).
* **HUD, Menüs und Texte unter „Reduzierte Bewegung“** sind Sprint 2; hier unberührt.
* **Die Texte der Einstellungen** erwähnen die Strecken-Effekte nicht (Übergabe unten).

### Übergabe an Sprint 2 (Vorschläge, **nicht umgesetzt**; nichts davon ist hier angelegt)

1. **Wortlaut.** Die drei Beschreibungen in `schema.lua` (nicht angefasst) nennen Bühnenlicht, Menüs, HUD. Wenn sie auch die Strecke nennen sollen: *Blitze/Blinken*: „… und die Spitze der Blitze und das Tempo-Pulsieren der Flammen an der Strecke“; *Bewegung*: „… und das Fahnenwehen, die Gruppenreaktionen des Publikums und die Wolken an der Strecke“; für beide: „… die Hälfte der dekorativen Funken, Glut und Konfetti“. Warnungen und Signale bleiben, wie es der Text jetzt schon sagt.
2. **Gemeinsamer Hauptschalter** (falls gewünscht): ein Eintrag `accessibility.reduced_visual_effects` (Schalter, Voreinstellung `false`) in `schema.lua` genügt; die Effekte folgen ohne Codeänderung (`comfort.MASTER`).
3. **Helligkeit der Partikel (V-04):** wenn REDUCED BRIGHT EFFECTS auch die Partikel dimmen soll, ist das eine Änderung der Partikel-Shader (`fx.fp`, `wx_*`) mit der Konstante `comfort`, also des Renderpfads; der Adapter hat dafür `comfort.brightness()`.
4. **Vorschau im Menü:** eine Vorschau der Effekte braucht einen laufenden Rennzustand; `racing.menu_probe=1 racing.menu_reduced=…` zeigt, wie sie aussehen, ohne Menü.
5. **Verantwortung:** Sichtbarkeit, Beschriftung, Fokus und Reihenfolge der Einstellungen, die Eingabe und jede Bedienung bleiben **Sprint 2**. Die Effekt-Seite liest nur.

## 13. Dateien, Befehle, Rollback

| Datei | Art |
|---|---|
| `game/core/environment/comfort.lua` | neu: der Adapter (43 Zeilen) |
| `game/core/environment/{life,fx,cheer,crowd,native_animation}.lua` | geändert: lesen über den Adapter; `native_animation`: Faktor `dim` für Blitz und Pulsieren; `life`: Haken `comfort_probe` (Entwicklung) |
| `game/core/feedback/{gate,effects}.lua` | geändert: Richtlinie des Gates (Signale nie, Rückmeldung mit Untergrenze); Konfetti × Anteil |
| `game/content/foundation/vfx.json`, `vfx.lua` | geändert: `reduced` aus den fünf Signal-Profilen entfernt (`vfx.lua` ist erzeugt) |
| `game/main/devcap.lua` | geändert (nur Entwicklung): Sonde `CAPCOMFORT` (`racing.cap_comfort=1`) |
| `tests/vfx_comfort.lua`, `tests/test_vfx_comfort.py` | neu (130. Lua-Modul); `tests/test_validate_suite.py`, `tools/validation/lua_modules.py`, `tests/vfx_razor.lua`, `tests/test_vfx_depth.py`, `test_vfx_forge.py`, `test_vfx_razor.py`, `test_vfx_stage.py` angepasst |
| `tools/vfx_comfort_probe.py` | neu: Auswertung der Sonde |
| `docs/engineering/vfx-sprint-3/07-accessibility.md`, `accessibility/` | neu: dieses Dokument, Rohdaten, Bild, Bench |

```
python3 tools/validation/run_lua.py tests/vfx_comfort.lua
python3 tools/vfx_razor_look.py run --out DIR --label e --track machine_reign --plan "t:125" --size 1280x720 --extra racing.cap_comfort=1 racing.menu_probe=1 racing.menu_reduced=0|1|2|3
python3 tools/vfx_comfort_probe.py DIR_STANDARD DIR_REDUZIERT [--json FILE]
python3 tools/validation/run_lua.py tools/vfx_lod_bench.lua [BILDER]     # CPU, in zwei Bäumen (vorher: git archive HEAD) vergleichen
```

**Geschützte Pfade, geprüft** (`git status --short -- game.project game/ui game/gui assets` und der Dateiliste des Pakets, 2026-11-20): keine Änderung an `game.project`, an `game/ui`, an Menüs, HUD, Eingabe-/Controller-Belegung, Shadern, Modellen oder Assets; geändert sind nur die Dateien der Tabelle oben.

**Last** (`life.step`, Lua 5.4 = Obergrenze, 4000 Bilder, Median von 3 Wechseln, Rechner mit fremder Last, HEAD gegen Arbeitsbaum, Rohdaten `accessibility/life-step-bench-before-after.txt`): Iron Chorus 214,5 → 220,7 µs (+2,9 %), Razorline 182,6 → 183,3 (+0,4 %), Cathedral 202,0 → 205,1 (+1,5 %), Thunderforge 117,2 → 123,1 (+5,0 %), Frostfire 146,8 → 148,3 (+1,0 %): **+0,4 bis +5,0 %**, im Rauschen. Das Spiel läuft auf LuaJIT; absolute Zahlen sind eine Obergrenze. Engine-Zeit, Draw-Calls: **NOT MEASURED** (kein neuer Draw-Call, kein neues Objekt; die Faktoren senken nur Quellen und Tint).

**Rollback.** `git revert` der Commits dieses Pakets (Code, Tests, Werkzeuge, Dokumentation getrennt): die Einstellungen werden dann wieder in `cheer.lua`, `crowd.lua` und `fx.lua` einzeln gelesen, die Blitze und das Pulsieren folgen keiner Einstellung, und die fünf Signal-Profile tragen wieder ihre `reduced`-Regel. Ohne Zurücknehmen genügt es, `comfort.lua` zu einem Adapter zu machen, der immer `false` liefert: dann ist jede Wirkung aus.
