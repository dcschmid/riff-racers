# Sprint 3 (Partikel-FX und lebende Strecken) — AP-20: Anbindung an die Barrierefreiheit, ohne UI-Konflikt; AP-21: Sichtbarkeit und Abnahme je Strecke (ab Abschnitt 14)

Stand: 2026-11-21 (AP-20 vom 2026-11-20, Teil 2 = AP-21 ab Abschnitt 14). Alle Zahlen stammen aus Läufen dieses Pakets (Werkzeuge in Abschnitt 13, Rohdaten in `accessibility/`) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT IMPLEMENTED`, `NOT TESTED` oder `BLOCKED`.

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


---

# Teil 2 — AP-21: Sichtbarkeit und Accessibility-Abnahme je Strecke

Stand: 2026-11-21. Gilt für Abschnitte 14 bis 25. Alle Bilder liegen in `accessibility/ap21/`, die Rohdaten daneben; die Läufe unter `build/ap23/` (nicht im Repository) sind reproduzierbar mit den Befehlen aus Abschnitt 25.

## 14. Kurzfassung

* **Status PASS, mit benannten Lücken (Abschnitt 24).** Geprüft wurden alle **fünf** Strecken bei **1280×720 und 1280×800**, dazu reduziert (beide Einstellungen an), nass/Schnee, dichtes Feld, die Sprung-Abkürzungen und die Boxengasse: **39 Läufe, 404 Bilder** (jedes ist, was der Spieler sieht, HUD eingeschlossen), **dazu** eine Auswertung der Streckendaten gegen die kritischen Stellen (Census) und **24 Filmläufe zu je 45 s** für die Blitzprüfung.
* **Jede real vorhandene kritische Renninformation bleibt sichtbar.** Das HUD wird **nach** der Welt und nach der Nachbearbeitung ohne Tiefentest gezeichnet (`racing.render_script`: `render.draw(self.gui)` am Ende des Bildes): kein Welteffekt kann es verdecken. Von den **Weltinformationen** (Fahrbahn und Rand, Rivalen, Boxenmund, Rampe und Landezone, Abkürzungsmund, Warnlampen/Baken/Düsen, Boost-Pads) steht in **keinem der angesehenen Bilder** (Abschnitt 15) ein Effekt auf der Fahrlinie oder auf einem Rivalen; die einzige größere Verdeckung (S-01: eine Dampfwolke am Rand einer Kurve in Thunderforge) trifft den Kurvenaußenrand, nicht die Linie. Die Streckendaten stellen das für **jede** Stelle sicher (Census: nichts Dekoratives über der Fahrbahn in Deckhöhe an einer kritischen Stelle).
* **Keine unkontrollierten großflächigen Lichtblitze.** Die blinkenden und pulsierenden Strecken-Requisiten ändern ihre Helligkeit höchstens **0,9-mal je Sekunde** (Test über die Daten aller fünf Strecken; die Blitze nur einmal je 8 s und nur 4,5 % davon), die Blitze, die in Reichweite eines Ortes zusammenkommen können, **höchstens 5 Anfänge je Sekunde** (Daten, Obergrenze für eine Rundumsicht; ein Bild sieht weniger). Im Film: **nie mehr als 2 Blitze je Sekunde in einem Bildbereich**, kein Lauf über der Grenze von 3. Einzelne helle Ereignisse (Spitze bis 0,49 der mittleren Leuchtdichte eines Bildneuntels, 1 bis 3 Bilder lang) kommen vor, im Standard **und** im reduzierten Betrieb, in Thunderforge und Frostfire Run (Abschnitt 20).
* **Keine Spieldatei geändert.** Es gab keine lokal klar begrenzte VFX-Ursache, die eine Änderung rechtfertigt (Abschnitt 22: jeder Befund ist ein gewolltes Spielsignal, ein Requisit, eine HUD-Sache oder nur in Probeläufen vorhanden). Geliefert werden **Werkzeuge, Tests und Dokumentation**.
* **Übergabe an Sprint 2:** S-02 (der Routentext steht doppelt, übereinander, über dem Kart) und S-08 (Hinweistexte oben in der Mitte auf hellem Himmel, Iron Chorus). Beides ist HUD; hier nichts geändert.

## 15. Methode und Werkzeuge

| Werkzeug | Was es tut |
|---|---|
| `tools/vfx_visibility_census.lua` | **liest die echten Daten** (Punkte, Breite und Randstreifen der Strecke, Lebensdaten der Welt, die Glut-, Rauch- und Funkenquellen, die `fx.lua` daraus macht, die Zusatzquellen und Dampfstapel der Atmosphäre) und misst für jede dekorative Sache den **Abstand zum Fahrkorridor** (negativ = steht über der Fahrbahn, Höhe über der Fahrbahn) und für jede **kritische Stelle** (Boxenmund und -ausfahrt, jede Rampe, jede Landezone, jeder Abkürzungsmund samt eigener Route, jedes Boost-Pad, jede Falle) wie viele Quellen in 30 m stehen, über der Fahrbahn und am Rand. Ohne Engine, nur lesend. |
| `tools/vfx_visibility_matrix.py` | macht aus den Streckendaten die **Orte** (Start, Boxenmund/-ausfahrt, jede Rampe/Landezone/Abkürzung, erste Falle jeder Art, ein Boost-Pad, die schärfsten Kurven, jede Quelle über der Fahrbahn) und fotografiert sie mit dem Aufnahmewerkzeug des Spiels (`tools/vfx_razor_look.py`: Spielerkart von der Autoplay-KI gefahren, Verfolgerkamera, zwölf Karts, Seed 731); Sätze `lap`, `field`, `weather`, `route`, `pit`; Wartet auf einen entsperrten Bildschirm, prüft jede Aufnahme (fehlende Bilder, Uhr rückwärts, Kart nicht am Ort) und **wiederholt** sie; `stale` erkennt Bilder, die das vorige wiederholen (das Fenster wurde nicht neu gezeichnet), und nimmt sie neu auf. |
| `tools/vfx_flash_scan.py` | filmt 45 s ab dem Countdown mit 60 Bildern/s auf dem **privaten** verschachtelten Bildschirm (ffmpeg x11grab, nichts wird kodiert: Graustufen 192×108 oder 96×54) und misst nach den Blitzregeln der WCAG 2.2 (2.3.1) als **Anhaltspunkt**: Leuchtdichteänderung ≥ 0,10 (relativ, sRGB), 3×3 Bildbereiche (je etwa das Feld von 341×256 Pixeln der Regel), ein Blitz = Aufhellung und Abdunkelung in umgekehrter Reihenfolge, Grenze **drei je Sekunde**, der **schlechteste** Bereich zählt (Bereiche werden nicht addiert). Dazu die Zellenzählung (13×13 px: obere Schranke, bei Kamerafahrt über kontrastreiche Straße nicht die Zahl der Blitze). |
| `tools/vfx_hud_contrast.py` | die Leuchtdichte **hinter** vier Anzeigen (Platz/Runde, Zeit, Tempo, Hinweistext) in jedem Bild: 25. Perzentil der Zone (die weiße Schrift ist das obere Ende, ihr dunkler Rand das untere); weiße Schrift (L = 1) auf Grund L hat den Kontrast 1,05/(L + 0,05), **3:1 für große Schrift heißt L ≤ 0,30**. |

**Was angesehen und was nur gemessen wurde.** Jede der fünf Strecken wurde in Standard, 720p als Kontaktbogen (je Bild etwa 600 px breit) **angesehen**; außerdem 800p Razorline, nass Iron Chorus und Cathedral, Schnee Frostfire, die vier Routen, die fünf Boxengassen, die Feldbilder und die Paare Standard/reduziert; die Befunde der Matrix gelten für **diese** Bilder in dieser Auflösung. Alle 404 Bilder wurden zusätzlich **gemessen** (Wiederholung, HUD-Zonen); die übrigen Bilder (800p der anderen vier Strecken, reduziert, nass bei Razorline, Thunderforge, Frostfire) wurden nicht einzeln betrachtet.

## 16. Die kritische Renninformation, die es real gibt

| Information | Wo | Warum sie sichtbar bleibt / wie geprüft |
|---|---|---|
| Platz, Runde, Abstand zu Rivalen, Zeit, Bestzeit, Tempo, Riff-Anzeige, Karte, Pfeil zum Rivalen, Hinweistexte (Position gewonnen/verloren, Letzte Runde, Falsche Richtung, Reifenschaden, Route) | HUD (Sprint 2) | wird **nach** der Welt gezeichnet, ohne Tiefentest; **Struktur**, nicht Messung. Gemessen wurde nur, wie hell der Grund dahinter ist (Abschnitt 19). |
| Rivalen, Fahrbahn, Rand und Wand | Welt | in den angesehenen Bildern auf Fahrlinie und Rivalen **kein** Effekt (Abschnitt 18); Census: **keine** Quelle über der Fahrbahn in Höhe des Decks außer den in Abschnitt 18 benannten |
| Boxenmund und Boxenausfahrt | Welt | Census: je Strecke **keine** Quelle über der Fahrbahn, in 30 m höchstens 10; Bilder `pit-*` (acht je Strecke aus der Boxengasse selbst) |
| Rampe, Landezone | Welt | Census: nirgends eine Quelle über der Fahrbahn; Landezonen in Iron Chorus 8, Razorline 20, Cathedral 2, Frostfire 3 Quellen in 30 m, **alle** neben der Strecke |
| Abkürzungsmund und die Abkürzung selbst (Rampe, Lücke, Landung) | Welt | Census (auch gegen die eigenen Punkte und die Breite der Route); Bilder `route-*` (Start der Spiel-Prüfroute 6 m in der Route, 22 m/s) |
| Warnlampen, Baken, Düsen, Pressen, Boost-Pads | Welt | **keine Klasse**, nie gedimmt, nie ausgedünnt (AP-19/AP-20, Test über alle fünf Strecken); die Razorline-Baken blinken mit 0,9 Hz (Grenze 3) |

**Nicht vorhanden** (kein Befund möglich, nicht erfunden): ein Spielerstopp in der Boxengasse (die KI fährt das Spielerkart, `racing.autoplay`, und kann keinen Stopp anfordern; die Boxengasse wurde über den Prüfstart des Spiels befahren), Koop (zwei Menschen).

## 17. Streckendaten: was steht wo (Census, 30 m)

| Strecke | Länge | dekorative Dinge | nach Art | kritische Stellen |
|---|---|---|---|---|
| iron_chorus | 1949 m | 161 | crowd 11, deco 2, embers 39, fire 64, smoke 41, sparks 4 | 28 |
| razorline_riot | 1906 m | 190 | banner 5, crowd 4, deco 6, embers 54, fire 74, smoke 47 | 23 |
| cathedral_of_ash | 2521 m | 144 | banner 35, crowd 19, deco 2, embers 34, motes 14, smoke 40 | 28 |
| machine_reign | 2467 m | 96 | crowd 10, deco 32, embers 7, fire 7, smoke 13, sparks 1, steam 2, storm 24 | 28 |
| frostfire_run | 2571 m | 152 | banner 28, crowd 14, embers 22, fire 22, smoke 42, sparks 20, steam 4 | 31 |

Der Census zählt die klassierten Requisiten (Flammen, Dekoration, Blitze, Publikum, Fahnen), die Quellen von `fx.lua`, die Zusatzquellen der Atmosphäre und die Dampfstapel; Warnlampen, Baken und die Teile der Fallen sind **nicht** dabei (sie werden nie reduziert). Die Grenzwerte stehen im Test `tests/vfx_visibility.lua` (227 Prüfungen) und brechen bei jeder neuen Quelle über der Fahrbahn, am Rand einer kritischen Stelle oder bei einem schnelleren Blinken.

## 18. Sichtbarkeitsmatrix je Strecke

Spalten: **Ort** (aus den Daten der Strecke, Abschnitt 15), **Rundenmeter**, das Bild (`e_d_<Meter>`), ob es in **720 Standard**, **800 Standard**, **reduziert** (REDUCED STAGE FLASHES und REDUCED MOTION an) und **nass/Schnee** (Entwicklervoreinstellung des Spiels: heavy_rain; Cathedral light_rain, weil es kein heavy_rain erlaubt; Frostfire heavy_snow) vorliegt, und der **Befund** im Standardbild 720. „kein Befund“ heißt: im Kontaktbogen des Standardbildes keine Verdeckung der Fahrlinie, der Rivalen, der Rampe, Landezone, des Abkürzungsmunds, Boxenmunds und der Warnung. Die Läufe der Fahrer-Spalten unterscheiden sich im Feld (die KI fährt, jede Aufnahme ist ein eigenes Rennen); **gleiche Orte, nicht gleiche Bilder**.

### iron_chorus (1949 m, Breite 16 m)

| Ort | Rundenmeter | Bild | 720 Std | 800 Std | reduziert | nass/Schnee | Befund |
|---|---|---|---|---|---|---|---|
| `start` — the field of twelve just after the line, the swell of the arena | 20 | `e_d_20` | ja | ja | ja | ja | S-03: warme Aufhellung der Fahrbahn, orangefarbener Rivale kontrastarm; der Schwall ist nicht die Ursache |
| `pit_exit` — where the pit lane rejoins the track | 96 | `e_d_96` | ja | ja | ja | ja | kein Befund |
| `hazard_burst_stage_jet_1` — timed hazard stage_jet_1 (its lamp / beacon is a warning) | 182 | `e_d_182` | ja | ja | ja | ja | Düse am rechten Rand sichtbar |
| `corner_246` — a sharp turn (56 degrees over 80 m) seen from 30 m before its apex | 216 | `e_d_216` | ja | ja | ja | ja | kein Befund |
| `shortcut_amp_cut` — the mouth of the shortcut AMP CUT | 444 | `e_d_444` | ja | ja | ja | ja | kein Befund |
| `corner_772` — a sharp turn (88 degrees over 80 m) seen from 30 m before its apex | 742 | `e_d_742` | ja | ja | ja | ja | kein Befund |
| `boost_fret_pad_1` — a boost pad | 966 | `e_d_966` | ja | ja | ja | ja | S-05: 16 Dinge (Flammen, Glut, Rauch) 2,2 m außerhalb der Kante, 10 m hoch; Fahrbahn und Pad frei |
| `hazard_press_forge_press_a1` — timed hazard forge_press_a1 (its lamp / beacon is a warning) | 1172 | `e_d_1172` | ja | ja | ja | ja | kein Befund |
| `shortcut_backstage_cut` — the mouth of the shortcut BACKSTAGE CUT | 1387 | `e_d_1387` | ja | ja | ja | ja | kein Befund |
| `corner_1494` — a sharp turn (94 degrees over 80 m) seen from 30 m before its apex | 1464 | `e_d_1464` | ja | ja | ja | ja | Backstage-Tunnel dunkel; Routentext doppelt (S-02, Sprint 2) |
| `ramp_speaker` — take-off of the jump, approach | 1701 | `e_d_1701` | ja | ja | ja | ja | Rampe frei; Quellen erst ab 35 m |
| `landing_speaker` — landing zone of the jump | 1751 | `e_d_1751` | ja | ja | ja | ja | Landezone frei; 8 Quellen ≤ 30 m, keine über der Fahrbahn |
| `pit_entry` — the mouth of the pit lane | 1799 | `e_d_1799` | ja | ja | ja | ja | kein Befund |

### razorline_riot (1906 m, Breite 14 m)

| Ort | Rundenmeter | Bild | 720 Std | 800 Std | reduziert | nass/Schnee | Befund |
|---|---|---|---|---|---|---|---|
| `start` — the field of twelve just after the line, the swell of the arena | 20 | `e_d_20` | ja | ja | ja | ja | Fahrbahn und Rivalen frei; Flammentürme am Rand |
| `boost_arena_boost` — a boost pad | 47 | `e_d_47` | ja | ja | ja | ja | Pad sichtbar |
| `pit_exit+ramp_kicker` — where the pit lane rejoins the track | 87 | `e_d_87` | ja | ja | ja | ja | Pit-Ausfahrt und Kicker sichtbar |
| `landing_kicker` — landing zone of the jump | 131 | `e_d_131` | ja | ja | ja | ja | blaue Landeplatte sichtbar; 20 Quellen ≤ 30 m, keine über der Fahrbahn |
| `hazard_burst_alley_jet_1` — timed hazard alley_jet_1 (its lamp / beacon is a warning) | 216 | `e_d_216` | ja | ja | ja | ja | kein Befund |
| `corner_388` — a sharp turn (58 degrees over 80 m) seen from 30 m before its apex | 358 | `e_d_358` | ja | ja | ja | ja | kein Befund |
| `hazard_press_core_press_a1` — timed hazard core_press_a1 (its lamp / beacon is a warning) | 968 | `e_d_968` | ja | ja | ja | ja | kein Befund |
| `corner_1047` — a sharp turn (56 degrees over 80 m) seen from 30 m before its apex | 1017 | `e_d_1017` | ja | ja | ja | ja | kein Befund |
| `shortcut_catwalk_cut` — the mouth of the shortcut CATWALK CUT | 1144 | `e_d_1144` | ja | ja | ja | ja | SHORTCUT-Tafel und Pfeile sichtbar; keine Quelle ≤ 30 m |
| `pit_entry` — the mouth of the pit lane | 1667 | `e_d_1667` | ja | ja | ja | ja | Zufahrt sichtbar |

### cathedral_of_ash (2521 m, Breite 16 m)

| Ort | Rundenmeter | Bild | 720 Std | 800 Std | reduziert | nass/Schnee | Befund |
|---|---|---|---|---|---|---|---|
| `over_motes_12` — an effect source that stands over the road (depth.motes, 4.0 m up, 4.5 m inside the edge) | 0 | `e_d_0` | ja | ja | ja | ja | S-04: Schwebeglut 4 m über der Fahrbahn; im Bild nicht als Verdecker erkennbar |
| `start` — the field of twelve just after the line, the swell of the arena | 20 | `e_d_20` | ja | ja | ja | ja | kein Befund |
| `boost_nave_boost` — a boost pad | 60 | `e_d_60` | ja | ja | ja | ja | kein Befund |
| `pit_exit` — where the pit lane rejoins the track | 92 | `e_d_92` | ja | ja | ja | ja | kein Befund |
| `corner_245` — a sharp turn (56 degrees over 80 m) seen from 30 m before its apex | 215 | `e_d_215` | ja | ja | ja | ja | kein Befund |
| `over_motes_264` — an effect source that stands over the road (depth.motes, 5.0 m up, 3.1 m inside the edge) | 239 | `e_d_239` | ja | ja | ja | ja | S-04 (3,1 m innerhalb der Kante, 5 m hoch); nicht als Verdecker erkennbar |
| `hazard_press_ruin_fall_1` — timed hazard ruin_fall_1 (its lamp / beacon is a warning) | 269 | `e_d_269` | ja | ja | ja | ja | kein Befund |
| `over_motes_616` — an effect source that stands over the road (depth.motes, 5.0 m up, 3.0 m inside the edge) | 591 | `e_d_591` | ja | ja | ja | ja | S-04; nicht als Verdecker erkennbar |
| `hazard_piston_gargoyle_1` — timed hazard gargoyle_1 (its lamp / beacon is a warning) | 835 | `e_d_835` | ja | ja | ja | ja | kein Befund |
| `shortcut_cloister_cut` — the mouth of the shortcut CLOISTER CUT | 916 | `e_d_916` | ja | ja | ja | ja | kein Befund |
| `over_motes_992+corner_1002` — an effect source that stands over the road (depth.motes, 3.5 m up, 2.1 m inside the edge) | 967 | `e_d_967` | ja | ja | ja | ja | S-04; nicht als Verdecker erkennbar |
| `shortcut_broken_gallery` — the mouth of the shortcut BROKEN GALLERY | 1292 | `e_d_1292` | ja | ja | ja | ja | kein Befund |
| `corner_1427` — a sharp turn (64 degrees over 80 m) seen from 30 m before its apex | 1397 | `e_d_1397` | ja | ja | ja | ja | kein Befund |
| `ramp_gap` — take-off of the jump, approach | 1738 | `e_d_1738` | ja | ja | ja | ja | Rampe frei |
| `landing_gap` — landing zone of the jump | 1784 | `e_d_1784` | ja | ja | ja | ja | Landezone frei; 2 Rauchquellen 13 bis 15 m entfernt |
| `hazard_swing_bell_pendulum` — timed hazard bell_pendulum (its lamp / beacon is a warning) | 1873 | `e_d_1873` | ja | ja | ja | ja | kein Befund |
| `ramp_bell` — take-off of the jump, approach | 1983 | `e_d_1983` | ja | ja | ja | ja | Rampe frei |
| `landing_bell` — landing zone of the jump | 2031 | `e_d_2031` | ja | ja | ja | ja | Landezone frei |
| `over_motes_2140` — an effect source that stands over the road (depth.motes, 4.0 m up, 2.0 m inside the edge) | 2115 | `e_d_2115` | ja | ja | ja | ja | S-04; nicht als Verdecker erkennbar |
| `pit_entry` — the mouth of the pit lane | 2269 | `e_d_2269` | ja | ja | ja | ja | rosa Bogen der Einfahrt sichtbar |
| `over_motes_2393` — an effect source that stands over the road (depth.motes, 5.0 m up, 2.0 m inside the edge) | 2368 | `e_d_2368` | ja | ja | ja | ja | S-04; nicht als Verdecker erkennbar |

### machine_reign (2467 m, Breite 20 m)

| Ort | Rundenmeter | Bild | 720 Std | 800 Std | reduziert | nass/Schnee | Befund |
|---|---|---|---|---|---|---|---|
| `start` — the field of twelve just after the line, the swell of the arena | 20 | `e_d_20` | ja | ja | ja | ja | kein Befund |
| `boost_climb_boost` — a boost pad | 134 | `e_d_134` | ja | ja | ja | ja | kein Befund |
| `pit_exit` — where the pit lane rejoins the track | 151 | `e_d_151` | ja | ja | ja | ja | kein Befund |
| `hazard_burst_arc_climb` — timed hazard arc_climb (its lamp / beacon is a warning) | 367 | `e_d_367` | ja | ja | ja | ja | kein Befund |
| `shortcut_broken_bridge` — the mouth of the shortcut BROKEN BRIDGE | 469 | `e_d_469` | ja | ja | ja | ja | kein Befund |
| `corner_586` — a sharp turn (67 degrees over 80 m) seen from 30 m before its apex | 556 | `e_d_556` | ja | ja | ja | ja | kein Befund |
| `hazard_press_rockfall_1` — timed hazard rockfall_1 (its lamp / beacon is a warning) | 807 | `e_d_807` | ja | ja | ja | ja | kein Befund |
| `shortcut_furnace_cut` — the mouth of the shortcut FURNACE CUT | 948 | `e_d_948` | ja | ja | ja | ja | kein Befund |
| `corner_1049` — a sharp turn (74 degrees over 80 m) seen from 30 m before its apex | 1019 | `e_d_1019` | ja | ja | ja | ja | S-01: Dampfwolke verdeckt den äußeren Teil der Kurve (Wand, Düsenfeld), nicht die Linie |
| `ramp_hammer` — take-off of the jump, approach | 1579 | `e_d_1579` | ja | ja | ja | ja | S-01 (dieselbe Wolke, 1,4 s später im selben Ausstoß) |
| `landing_hammer` — landing zone of the jump | 1625 | `e_d_1625` | ja | ja | ja | ja | Tunneltor mit Schild sichtbar; Regen |
| `shortcut_maintenance_cut` — the mouth of the shortcut MAINTENANCE TUNNEL | 1649 | `e_d_1649` | ja | ja | ja | ja | kein Befund |
| `corner_1824` — a sharp turn (81 degrees over 80 m) seen from 30 m before its apex | 1794 | `e_d_1794` | ja | ja | ja | ja | kein Befund |
| `pit_entry` — the mouth of the pit lane | 2311 | `e_d_2311` | ja | ja | ja | ja | Schild THUNDERFORGE und Zufahrt sichtbar |

### frostfire_run (2571 m, Breite 22 m)

| Ort | Rundenmeter | Bild | 720 Std | 800 Std | reduziert | nass/Schnee | Befund |
|---|---|---|---|---|---|---|---|
| `start` — the field of twelve just after the line, the swell of the arena | 20 | `e_d_20` | ja | ja | ja | ja | kein Befund |
| `pit_exit` — where the pit lane rejoins the track | 146 | `e_d_146` | ja | ja | ja | ja | kein Befund |
| `hazard_press_ice_fall_1` — timed hazard ice_fall_1 (its lamp / beacon is a warning) | 466 | `e_d_466` | ja | ja | ja | ja | kein Befund |
| `shortcut_high_road` — the mouth of the shortcut HIGH ROAD | 630 | `e_d_630` | ja | ja | ja | ja | kein Befund |
| `over_fire_992` — an effect source that stands over the road (life:flame-big, 23.5 m up, 5.5 m inside the edge) | 967 | `e_d_967` | ja | ja | ja | ja | S-04: zwei Braziers 23,5 m über der Fahrbahn auf dem Torbogen; Fahrbahn frei |
| `boost_ember_1+hazard_burst_lava_vent_1` — a boost pad | 1071 | `e_d_1071` | ja | ja | ja | ja | Lava- und Flammenfeld beidseits des Eingangs, Fahrbahn und Rivalen frei; die Fontänen sind die Warnung |
| `shortcut_hellfire_leap` — the mouth of the shortcut HELLFIRE LEAP | 1167 | `e_d_1167` | ja | ja | ja | ja | S-05: Flammen an der Seite der Route |
| `corner_1318` — a sharp turn (66 degrees over 80 m) seen from 30 m before its apex | 1288 | `e_d_1288` | ja | ja | ja | ja | kein Befund |
| `over_sparks_1414` — an effect source that stands over the road (fx source, -2.0 m up, 4.6 m inside the edge) | 1389 | `e_d_1389` | ja | ja | ja | ja | S-04: Funkenquelle 2 m unter der Fahrbahn, 4,6 m innerhalb der Kante; im Bild nicht erkennbar |
| `shortcut_glacier_cut` — the mouth of the shortcut GLACIER CUT | 1652 | `e_d_1652` | ja | ja | ja | ja | kein Befund |
| `corner_1755` — a sharp turn (78 degrees over 80 m) seen from 30 m before its apex | 1725 | `e_d_1725` | ja | ja | ja | ja | kein Befund |
| `ramp_valhalla` — take-off of the jump, approach | 1996 | `e_d_1996` | ja | ja | ja | ja | Rampe sichtbar (blaue und orange Markierung) |
| `landing_valhalla` — landing zone of the jump | 2038 | `e_d_2038` | ja | ja | ja | ja | S-07: Wimpelketten füllen das obere Bilddrittel (Requisit) |
| `over_sparks_2254` — an effect source that stands over the road (fx source, 20.0 m up, 11.0 m inside the edge) | 2229 | `e_d_2229` | ja | ja | ja | ja | S-04: Funkenquelle 20 m über der Fahrbahn; S-07 (Wimpelketten) |
| `pit_entry` — the mouth of the pit lane | 2416 | `e_d_2416` | ja | ja | ja | ja | kein Befund |

### Abkürzungen (Prüfstart der Spiels, `route-*`) und Boxengasse (`pit-*`)

| Strecke | Abkürzung (acht Bilder 0,4 bis 4,2 s nach dem Start) | Boxengasse (acht Bilder 0,4 bis 12 s nach dem Start) |
|---|---|---|
| Iron Chorus | keine Rampe auf den Abkürzungen (zwei Korridore): im Lauf `lap` | Lane und Tafel frei; Aufnahme `pit-iron_chorus-720.jpg` |
| Razorline Riot | Catwalk Cut: Deck, Kicker, 22-m-Lücke, Landeplatte sichtbar; **S-05**: 32 Quellen in 30 m, 10 davon am Rand des 5,8 m breiten Decks (< 3 m), die 22 übrigen stehen 4 m **unter** dem Deck (Feuergrube unter der Lücke); **S-02** | Lane frei |
| Cathedral | Broken Gallery: Deck, Kicker und Landeplatte frei, keine Quelle in 30 m | Lane frei |
| Thunderforge | Broken Bridge: Deck, Fachwerkbrücke, Kicker frei; ein Feuerstrahl neben dem Mund (Falle, Warnsignal) | Lane frei |
| Frostfire Run | Hellfire Leap: 7 Quellen am Rand der Rampe (Census, gewollt, **S-05**), im Bild Deck frei | Lane frei |

## 19. Normal gegen reduziert; trocken, nass, Schnee; dichtes Feld

* **Dichtes Feld** (`field-*`, Kamera auf Kart 8 mitten im Feld, vier Bilder je Strecke: GO, drei Sekunden später, fünf Sekunden später, die erste Kurve): in den fünf angesehenen Paaren (`field-<strecke>-720-std-vs-reduced.jpg`) bleiben Rivalen, Fahrbahn und HUD gleich lesbar; die Paare sind zwei verschiedene Rennen, nicht dieselbe Sekunde (die KI fährt, Positionen weichen ab).
* **Reduziert gegen Standard** an den Orten mit den stärksten Effekten (`pair-thunderforge-forge-std-vs-reduced.jpg`, `pair-frostfire-std-vs-reduced.jpg`): der Unterschied liegt in Blitzspitze, Pulsieren der Flammen, Quellendichte und Konfetti (Zahlen: Abschnitt 10.1); das **HUD ist in beiden Fassungen dasselbe**.
* **Nass** (`weather-*`): Iron Chorus, Razorline, Thunderforge heavy_rain; Cathedral light_rain; **Schnee** Frostfire heavy_snow. Die HUD-Anzeigen zeigen das Wetter („HEAVY SNOW / SNOW ON ROAD“, „RAIN TYRES RECOMMENDED“), die Gischt der Karts und der Regen liegen in der Fläche, nichts davon auf einer Fahrlinie; **S-06** betrifft nur die wetterlosen Probeläufe.
* **Leuchtdichte hinter dem HUD** (404 Bilder, Spalten: größtes 25. Perzentil je Zone und in Klammern wie viele Bilder über 0,30 liegen):

| Strecke | Bilder | Platz/Runde | Zeit | Tempo | Hinweistext |
|---|---|---|---|---|---|
| iron_chorus | 68 | 0.24 (0) | 0.13 (0) | 0.22 (0) | 0.45 (13) |
| razorline_riot | 64 | 0.03 (0) | 0.04 (0) | 0.07 (0) | 0.09 (0) |
| cathedral_of_ash | 108 | 0.05 (0) | 0.02 (0) | 0.11 (0) | 0.31 (1) |
| machine_reign | 80 | 0.05 (0) | 0.03 (0) | 0.11 (0) | 0.04 (0) |
| frostfire_run | 84 | 0.07 (0) | 0.13 (0) | 0.30 (1) | 0.18 (0) |

  Über 0,30 liegen nur **Hinweistext-Zonen**: Iron Chorus in 13 Bildern (der helle Wüstenhimmel am Sprung und an der Boxeneinfahrt, L bis 0,45), je ein Bild in Cathedral (Start der Boxengasse) und die Tempo-Zone in einem Frostfire-Schneebild (L 0,30). Das ist **der Himmel**, kein Effekt (S-08, Sprint 2). Die Zonen der Positionsanzeige und der Zeit liegen in allen 404 Bildern unter 0,25.

## 20. Blitze und große Lichtereignisse (Film, 45 s ab dem Countdown, 1280×720)

| Strecke / Lauf | Läufe | größter Schritt eines Bildbereichs in einem Bild | Blitze je Sekunde im schlechtesten Bereich (Grenze 3) |
|---|---|---|---|
| Iron Chorus, Razorline, Cathedral, Standard und reduziert (trocken) | je 1 | 0,03 bis 0,09 | **0** |
| Iron Chorus heavy_rain, Frostfire heavy_snow, Standard und reduziert | je 1 | 0,08 bis 0,16 | **0** |
| Thunderforge Standard (trocken) | 5 | 0,08 bis 0,24 | 0 bis **2** (2 von 5 Läufen mit Ereignissen) |
| Thunderforge reduziert (trocken) | 5 | 0,09 bis 0,39 | 0 bis **2** (4 von 5 Läufen mit Ereignissen) |
| Frostfire Run Standard / reduziert (trocken, CPU-Schnee) | 2 / 2 | 0,10 bis 0,24 / 0,19 bis 0,49 | 0 bis **1** |

* **Kein Lauf über der Grenze von drei je Sekunde.** Der Schritt von 0,49 ist die Zahl eines einzelnen Ereignisses im Bildbereich, nicht die einer Folge.
* **Was die hellen Ereignisse sind.** (a) In Thunderforge ein **senkrechter heller Streifen**, 5 bis 15 % der Bildbreite, 1 bis 3 Bilder (0,02 bis 0,05 s) lang (`flash-events-thunderforge-scans.png`): nach Form und Zeit die Blitze (`tf-bolt`, im Test: Blinken mit 4,5 % Tastverhältnis, höchstens einmal je 8 s) und der Lichtbogen der Falle `arc_climb` (`tf-arc-bolt`, Periode 5 s, Schlag 0,2 s); in **einem** Lauf fällt ein Streifen mit der Blitzsekunde der Sonde zusammen, bei den übrigen zeigte die Sonde in der Sekunde keinen Blitz: die **Ursache ist nicht für jedes Ereignis belegt** (`NOT IDENTIFIED`). Standard und reduziert zeigen sie gleich oft; die gemessene Dämpfung der dekorativen Blitze steht in Abschnitt 10.1 (Tint der Engine ×0,40); ein **Bildvergleich** der Blitzstärke ist `NOT MEASURED` (die feste Kamera des Spiels zeigte die Blitze nicht, kein Wert wurde erfunden). (b) In Frostfire Run, trocken, ein **großer heller Schneeklumpen**, der nah an der Kamera vorbeizieht (`snow-blob-frames-frostfire-dry-scans.png`): S-06.
* **Obergrenze aus den Daten** (`tests/vfx_visibility.lua`, Teil 5): die 24 Blitze der 12 Orte; für die Blitze in 280 m Reichweite eines Punktes der Fahrbahn können **höchstens 5 Anfänge je Sekunde** zusammenfallen (am Start, sechs Blitze aus drei Orten in verschiedenen Richtungen); ein Bild sieht davon weniger. Die Obergrenze ist im Test festgeschrieben: ein neuer Blitz, der sie hebt, fällt auf.

## 21. Dateien dieses Teils

| Datei | Art |
|---|---|
| `tools/vfx_visibility_census.lua`, `tools/vfx_visibility_matrix.py`, `tools/vfx_flash_scan.py`, `tools/vfx_hud_contrast.py` | neu: Werkzeuge (Abschnitt 15) |
| `tests/vfx_visibility.lua` (131. Lua-Modul, 227 Prüfungen), `tests/test_vfx_visibility.py` (10) | neu: Tests; `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` angepasst |
| `docs/engineering/vfx-sprint-3/accessibility/ap21/` | Belegbilder (34), `census.json`, `flash-scan.json`, `hud-contrast.json` |
| `game/`, `game.project`, Shader, Modelle, Assets | **nicht geändert** |

## 22. Befunde, Entscheidungen, Fix- und Blocker-Liste

| ID | Befund | Ursache / Zuständigkeit | Entscheidung |
|---|---|---|---|
| **S-01** | Thunderforge, Forge-Kurve (Meter 1029, Falle `steam_vent_1`): die Dampfwolke (AP-15) füllt etwa 18 % der Bildbreite und 32 % der Höhe (nach dem Bild geschätzt), deckt den **äußeren** Teil der Kurve (Wand, Düsenfeld), nicht die Linie, keinen Rivalen, nicht das HUD; sie lebt etwa 1,7 s je Ausstoß (`PUFF_LIFE`), die Falle hat die Periode 4 s | gewolltes Gefahrensignal (die Wolke **ist** der Ausstoß, 14 m neben der Fahrbahn) | **nicht geändert**: ein Spielsignal; Vorschlag an den Auftraggeber: Deckkraft oder Größe der Wolke senken (`vfx.json`, Profil `steam`), ohne Messwert hier kein Eingriff |
| **S-02** | auf allen vier Abkürzungen und im Backstage-Tunnel (Iron Chorus) steht der Routentext **doppelt übereinander** („STRECKE / HOLD THE LINE“ und „STRECKE / FOLLOW THE ROUTE“), rosa, direkt über dem Kart | HUD-Text (`game/ui/hud/tokens.lua`, `hold` und `follow`): **Sprint 2** | übergeben: zwei Zeilen an derselben Stelle, Namen doppelt; Bilder `route-*`. **Behoben 2026-12-03 (Sprint 5, S5-21 Nachtrag, O-83):** eine Zeile `<NAME>  /  HOLD THE LINE`, 22 Einheiten, über dem Pfeil; `follow` entfällt |
| **S-03** | Iron Chorus, Start: die Fahrbahn ist warm aufgehellt (Median L 0,30 → 0,42 in 3 s), der orangefarbene Rivale hat wenig Kontrast; mit abgeschaltetem Schwall ist sie **heller** (0,46), der Schwall ist **nicht** die Ursache | Beleuchtung und Dunst der Arena (Strecken-Optik), kein Effekt | nicht geändert; Vorschlag an Sprint 1 / Strecken-Optik |
| **S-04** | Quellen **über der Fahrbahn**: Cathedral 14 Schwebeglut-Punkte (3,4 bis 6,1 m hoch, 2 bis 4,5 m innerhalb der Kante), Frostfire 11 Quellen an drei Stellen (zwei Braziers samt Glut und Rauch 23,5 m hoch auf dem Torbogen, ein Funkenfeld mit Rauch 2 m unter dem Deck, Funken 20 m hoch); in keinem Bild als Verdecker erkennbar | gewollte Tiefenwirkung (AP-14) und Dekoration des Torbogens | nicht geändert; **im Test festgeschrieben** (jede neue Quelle über der Fahrbahn fällt auf) |
| **S-05** | Flammentürme **neben** dem Deck an Stellen, die der Spieler lesen muss: Iron Chorus Fret-Pads (16 Dinge, 2,2 m außerhalb der Kante, 10 m hoch), Razorline Catwalk-Kicker (32 in 30 m, 10 an der Kante des Routendecks, die übrigen 22 als Feuergrube 4 m unter der Lücke), Frostfire Hellfire Leap (7 an der Kante) | gewollt (die Abkürzungen heißen nach den Flammen); Deck, Rampe und Landeplatte in den Bildern frei | nicht geändert; im Test mit Grenzwerten festgeschrieben |
| **S-06** | Frostfire Run, **nur wetterlose Läufe** (Probeläufe, Menü): das CPU-Schnee-Ersatzverfahren (`fx.lua`, `environment.weather`) zeigt gelegentlich eine einzelne große helle Flocke nah an der Kamera (bis 13 % der Bildbreite) | `fx.lua` benutzt es **nur**, wenn das Wettersystem aus ist; im Rennen läuft der GPU-Schnee (`weather_fx.lua`): in den Schneeläufen (heavy_snow) 0 Blitze und der größte Schritt 0,15 (ein einzelnes Ereignis, nicht eingeordnet) | nicht geändert; kein Spieler-Pfad |
| **S-07** | Frostfire Run, Valhalla-Abfahrt: Wimpelketten füllen das obere Bilddrittel und stehen hinter dem Hinweistext | Requisit (Strecken-Kunst), kein Effekt | nicht geändert; Vorschlag an Sprint 1 |
| **S-08** | Iron Chorus: der Himmel hinter der Hinweistext-Zone ist hell (L 0,33 bis 0,45 in 13 Bildern) | Welt-Himmel, HUD-Kontrast: **Sprint 2** | übergeben (Schrift mit eigenem Rand; ein Messwert für den Kontrast gehört zu Sprint 2) |
| **S-09** | Thunderforge: helle Streifen, deren Ursache nicht für jedes Ereignis belegt ist (Abschnitt 20) | Blitze `tf-bolt` und Lichtbogen `tf-arc-bolt` nach Form und Zeit | nicht geändert; der Lichtbogen ist eine **Falle** (ein Warnsignal, nie zu dimmen); Entscheidung des Auftraggebers, ob er bei REDUCED STAGE FLASHES blasser werden soll, ohne zu verschwinden |

**Fix-Liste:** keine Änderung an `game/` (siehe Spalte „Entscheidung“: jeder Befund ist ein Spielsignal, ein Requisit, eine HUD-Sache oder nur in Probeläufen vorhanden).
**Blocker-Liste:** `BLOCKED`: keine. Offen: Abschnitt 24.

## 23. Tests

| Test | Was | Ergebnis |
|---|---|---|
| `tests/vfx_visibility.lua` (227 Prüfungen, 0,5 s) gegen die **echten** Streckendaten, den **echten** Code von `life` und `fx`, die **echten** Lebensdaten | (1) jede Strecke hat in der Auswertung Boxenmund und -ausfahrt, Rampen, Landezonen, Abkürzungen mit eigenen Routen, Boost-Pads, Fallen; (2) **nichts** Dekoratives über der Fahrbahn oder am Rand (3 m) in Deckhöhe bei Rampe, Landung, Abkürzung (Mund, Rampe, Ausgang), Box (30 m) außer den vier benannten Stellen, mit Grenzwerten; (3) was über der Fahrbahn steht, ist eine kurze benannte Liste je Strecke; (4) kein Blinken oder Pulsieren schneller als 3 je Sekunde, die blinkenden Nicht-Dekorationen sind die Razorline-Baken (≤ 0,9 Hz); (5) die Blitze blinken höchstens einmal je 8 s und nur 5 %, **höchstens 5 Anfänge je Sekunde** in Reichweite eines Ortes | **PASS** |
| `tests/test_vfx_visibility.py` (10) | die Orte der Matrix enthalten jede kritische Stelle jeder Strecke (60 m) und laufen aufsteigend in der Runde; der Kurvenfinder findet Kurven (und auf der Geraden keine); die Wetter-Voreinstellungen gibt es im Spiel, Cathedral mit einer, die das Profil erlaubt; ein Strobe-Film (5 Hz) zählt mehr als drei Blitze, ein stehendes Bild und eine langsame Rampe keinen, ein einzelner heller Block ein Ereignis aber keinen Blitz, helle Stufen oberhalb der Grenze sind ausgenommen; die Werkzeuge schreiben nur unter ein übergebenes Verzeichnis und nichts nahe `game`, `assets`, `game.project`; die Prüfstarts des Spiels (`review_route`, `review_pit`) gibt es und jede Abkürzung der Matrix hat eine eigene Rampe | **PASS** |
| Mutationsprüfung am Census und an den Daten (9 absichtliche Fehler: Abstand ohne halbe Breite, Routen gegen die Hauptstrecke, Boxenmund oder Landezonen gestrichen, Zusatzquellen nicht gemacht, Requisiten nicht gezählt, ein schnelleres Blinken und ein schnellerer Blitz in den Daten) | jeder Fehler muss den Test brechen | **9 von 9 gefangen**; ein zehnter (die Höhenschranke des Census auf 100 km) bleibt ohne Wirkung, weil keine Quelle zugleich über der Fahrbahn und höher als 12 m **an einer** kritischen Stelle steht (gleichwertiger Mutant) |
| `./tools/validate`, `./tools/defold build`, `./tools/defold smoke` | maßgebliche Schranken | **PASS**: Validate 546 s, 139 Lua-Module (`vfx_visibility PASS: 227 checks`), 494 Lua-Dateien, 513 Python-Tests; Build 0 Fehler; `RUNTIME PASS`: fünf Fahrer, Bullet-Rampen, drei gültige Runden (kein Spielcode geändert, die Schranken sichern, dass die neuen Tests und Werkzeuge nichts brechen) |

## 24. Grenzen (`NOT MEASURED` / `NOT TESTED` / `NOT IMPLEMENTED`)

* **Koop** (zwei Menschen, Splitscreen) `NOT TESTED`.
* **Bildvergleich der Blitzstärke** (dekorativer Blitz, Standard gegen reduziert, im Bild) `NOT MEASURED`: die Dämpfung ist im Tint der Engine gemessen (AP-20); die Kamera des Spiels (`racing.photo`) zeigte in drei Versuchen die Blitze nicht.
* **Ursache jedes hellen Streifens in Thunderforge** `NOT IDENTIFIED` (Abschnitt 20).
* **800p** wurde in Standard trocken für alle fünf Strecken aufgenommen und für Razorline angesehen; **800p reduziert, nass, Schnee, Feld, Abkürzung, Boxengasse** `NOT MEASURED` (die Abstände zur Kante sind von der Auflösung unabhängig, die Anordnung des HUD nicht).
* **Wiederholbarkeit:** jede Aufnahme ist ein eigenes Rennen der KI (`Seed 731` fixiert das Feld nur bis zum Start); Zahlen aus Läufen sind Einzelwerte (Thunderforge dreifach je Modus, die anderen einfach), die Daten-Zahlen sind exakt.
* **Die Blitzprüfung ist ein Anhaltspunkt**, kein Prüfverfahren (kein Harding/PEAT, ein 60-Hz-Film des Bildschirms in Graustufen und 192×108, 3×3 Bereiche); ein roter Blitz (Sättigung) wird nicht gesondert gewertet.
* **Boxenstopp des Spielers** `NOT TESTED` (die KI fährt das Spielerkart und fordert keinen an).
* **GPU-Zeit** `NOT MEASURED` (keine Änderung am Spiel).
* **Nicht vollständig umgesetzte Strecken-Merkmale** (aus den Paketen davor, hier nicht verändert): Publikumsreaktion nahe der Startlinie (AP-17 `PARTIAL`: die Tribünen stehen 170 bis 230 m von der Linie), Cathedrals unklassierte Flammen und Fahnen (101 Einträge) ohne Entfernungsstufe (AP-19), die Helligkeit der Partikel-Shader unter REDUCED BRIGHT EFFECTS (AP-20 `NOT IMPLEMENTED`), Iron Chorus' Abkürzungen ohne eigene Rampe (Datenlage, kein Mangel).

## 25. Befehle und Rollback

```
python3 tools/validation/run_lua.py tools/vfx_visibility_census.lua [STRECKE,STRECKE] [RADIUS]          # Census
python3 tools/vfx_visibility_matrix.py spots STRECKE                                                    # die Orte
python3 tools/vfx_visibility_matrix.py run --out DIR --tracks a,b --sizes 1280x720,1280x800 --modes std,reduced --set lap|field|weather|route|pit [--resume]
python3 tools/vfx_visibility_matrix.py stale --root DIR [--retake]                                      # Bilder, die das vorige wiederholen, neu aufnehmen
python3 tools/vfx_visibility_matrix.py sheet --run DIR --out FILE.jpg                                   # Kontaktbogen
python3 tools/vfx_flash_scan.py run --track T --mode std|reduced [--weather heavy_rain] --cell 192x108 --out DIR   # 45-s-Film als Graustufen
python3 tools/vfx_flash_scan.py analyze DIR [DIR ...] [--json FILE]
python3 tools/vfx_hud_contrast.py DIR [--json FILE]
python3 tools/validation/run_lua.py tests/vfx_visibility.lua
```

**Rollback.** `git revert` der Commits dieses Pakets (Werkzeuge, Tests, Dokumentation getrennt); es gibt keine Änderung am Spiel, die zurückzunehmen wäre.
