# ALPHA-04 — Rechteinventar Audio und FX (Übergabe an ALPHA-06)

Stand: 2026-11-29, Baseline `6189b21a`. **Das ist eine technische Zusammenstellung, kein Rechtsrat.** Quelle der Audio-Zeilen: die Neuerzeugung des S4-40-Werkzeugs `tools/audio_pipeline/final_audit.py assets` auf dem heutigen Stand (Datei- und Hash-Liste identisch mit `docs/engineering/audio-sprint-4/final/asset-list.csv`), Lizenzzeilen aus `docs/engineering/audio-sprint-4/license-matrix.csv` und `14-licenses.md`. Dateien: [artifacts/alpha04/audio-runtime-asset-list.csv](artifacts/alpha04/audio-runtime-asset-list.csv) (132 Zeilen), [audio-license-audit.json](artifacts/alpha04/audio-license-audit.json), [fx-asset-list.csv](artifacts/alpha04/fx-asset-list.csv) (12 Zeilen).

**Ungeklärte Rechte blockieren die Veröffentlichung** (Abnahmekriterium, Gate G09). Dieses WP klärt nichts rechtlich; es identifiziert die Quellen und benennt, was der Inhaber entscheiden muss.

> **Nachtrag 2026-11-30:** Die fünf Stable-Audio-Schleifen (L21) wurden durch CC0-basierte Schleifen ersetzt (siehe [license-audit.md](license-audit.md) §7). Seither gilt: **CLEAR 122, REVIEW 10** (L30 ×3, L36 ×6, L37 ×1); L21 und L13 entfallen. Die Tabellen unten zeigen den Stand von ALPHA-04.

## 1. Zusammenfassung

| | Anzahl |
|---|---:|
| Laufzeit-Klangdateien im Bundle (`assets/audio/processed`) | 132 |
| davon Lizenzstufe **CLEAR** | 117 |
| davon Lizenzstufe **REVIEW** | **15** |
| Hash-Abweichungen gegen das Manifest | 0 |
| Dateien unbekannter Herkunft | 0 |
| Seit Sprint 4 veränderte oder entfernte, vorher vorhandene Klänge | 0 |
| FX-Sprites (PNG) und Wetter-Meshes (GLB) | 12, alle Projekteigenwerk, **4 ohne Registerzeile** (siehe §3) |

Klassen: 69 Einzelklänge, 35 Schleifen, 11 Musikstücke, 10 Musikschleifen, 7 lange Klänge.

## 2. Audio: Quellen und Stufen

| Lizenzzeile | Quelle | Stufe | Dateien im Spiel | Was zu klären ist (Inhaber) |
|---|---|---|---:|---|
| L31 | CC0-Samples aus Fremdquellen (u. a. OpenGameArt „Mechanical Sounds“ von BMacZero, Freesound-CC0-Aufnahmen; Quelle je Datei in der CSV, Lizenztexte unter `assets/audio/licenses/`) | CLEAR | 53 | nichts; Namensnennung meist freiwillig (BMacZero: „Optionally credit“), in `THIRD_PARTY_NOTICES.txt` und den Credits geführt |
| L34 | eigene, im Projekt erzeugte Klänge (CC0-Widmung der Mitwirkenden) | CLEAR | 28 | nichts |
| L20 | ACE-Step-Musik (Gewichte MIT; Ausgaben ohne Anspruch des Anbieters) | CLEAR (Lizenzlage) | 21 | die **urheberrechtliche Bewertung KI-erzeugter Musik** ist nicht Teil der Prüfung (S4 O-12) |
| L32 | Kenney „Impact Sounds“ und „UI Audio“ (CC0, License.txt in beiden Archiven) | CLEAR | 15 | nichts |
| **L21** | **Ausgaben von Stable Audio 3** (5 Ambience-Schleifen: `ambient_arena/cathedral/forge/frostfire/scrapyard`) | **REVIEW** | 5 | hängt an **L13**: kostenlose **Registrierung bei Stability AI** (nur der Inhaber kann sie mit persönlichen Angaben ausführen, A-10), Annahme der Community License, Umsatzgrenze 1 Mio. USD/Jahr; Hinweis „Powered by Stability AI“ ist in den Credits (Sichtprüfung im Spiel offen, A-11/O-10). Alternative: die fünf Schleifen entfernen oder ersetzen |
| **L30** | OpenGameArt „racing car engine sound loops“ (`engine_high/low/opponent.ogg`) | **REVIEW** | 3 | Herkunftskette: Seite zeigt CC0, im Text aber ein Public-Domain-Stück von pdsounds.org; ein Kommentar von 2011 stellt die Verträglichkeit infrage; geringes Risiko. Entscheidung A-12: annehmen oder neu erzeugen (Empfehlung „annehmen“, keine Entscheidung) |
| **L36** | Freesound-CC0-Publikumsaufnahmen (6 Schwälle) | **REVIEW** | 6 | Herkunftsfrage je Aufnahme; geringes bis mittleres Risiko; vom Inhaber im Spiel zugestimmt (2026-11-23: „ja die sind jetzt alle …“), Stufe bleibt REVIEW |
| **L37** | Freesound-CC0-Aufnahme „rumble strip“ für den Kerb-Klang (`surface_kerb.ogg`) | **REVIEW** | 1 | Herkunftsfrage; geringes Risiko; vorläufig freigegeben |
| L04 | audiogen.cpp / Dasheng (Legacy-SFX-Laufzeit; kein LICENSE im Checkout) | **BLOCKED** | **0** | **kein Laufzeitklang stammt daraus** (0 Zeilen in der Liste); nur ein Werkzeug, kein Bundle-Inhalt. Nicht verwenden, nicht ausliefern |
| L13 | Stable-Audio-3-Gewichte (Werkzeug, nicht im Bundle) | REVIEW | — | Voraussetzung von L21, siehe dort |

Weitere Hinweise:
- **Hörstatus** ist nicht Rechtestatus, steht aber in der Liste: 91 PASS; 41 PARTIAL (14 vorläufig/ungehört, 12 vor Sprint 4 ohne Prüfvermerk, 9 wegen Lizenz-REVIEW, 5 Lizenz-REVIEW und ungehört, 1 Lizenz-REVIEW mit vorläufigem Hören).
- Lizenztexte und Hinweise, die mitgeliefert werden müssen, stehen in `THIRD_PARTY_NOTICES.txt`, `assets/licenses/` und den Credits (`game/content/credits.json`): ALPHA-06 prüft, ob jeder Eintrag dieser Liste dort vorkommt (Registrierung L13/L21: erst nach der Entscheidung).
- Die Masters (`assets/audio/source/gaf/…`) sind nicht im Bundle und liegen teils nur lokal (`.gitignore`); Hashes stehen in der Registry.

## 3. FX und Wetter

| Datei(en) | Art | Herkunft | Registerzeile |
|---|---|---|---|
| `assets/processed/fx/{glow,ember,flame,smoke_a,smoke_b,spark}.png` | Partikel-Sprites | Projekteigenwerk, prozedural erzeugt (Registereintrag `rendering-2-0-assets`, CC0-1.0, „No third-party material“) | ja |
| `assets/processed/fx/{rain,snow}.png` | Partikel-Sprites | Projekteigenwerk (im Register genannt) | ja |
| `assets/processed/weather/{wx_rain,wx_snow,wx_spray,wx_burst}.glb` | Wetter-Volumen | Projekteigenwerk, deterministisch erzeugt von `tools/asset_import/weather_volumes.py` | **nein**: kein Registereintrag unter diesem Namen (A4-05); die Voll-Validierung (Lizenzprüfung) lässt es durch. **Nachtrag in `assets/licenses/registry.json` in ALPHA-06 vorschlagen** (Eigenwerk, CC0-Widmung wie die übrigen Projektdateien) |
| Partikel-/Effekt-Definitionen (`game/content/fx/*.particlefx`, `.go`, `.factory`) | Daten | Projekteigenwerk (Sprint 3) | n. a. |
| Shader (`game/render/*.fp`, `*.vp`, `*.material`) | Code | Projekteigenwerk; `fx.material`/`fx_smoke.material` mit kompaktem Vertexformat (Sprint 3 AP-04) | n. a. |

Es gibt **keine** FX-Texturen oder -Modelle aus Fremdquellen; die fremden Anteile des Spiels sind Kenney-Pakete (Modelle/Klänge, CC0), die Schrift Lato (OFL-1.1) und die Defold-Laufzeit (Apache-2.0 u. a.), geführt im Register und in `game.project` (`custom_resources`).

## 4. Übergabe an ALPHA-06 (Entscheidungen und Aufgaben)

1. **Inhaber:** Registrierung bei Stability AI (A-10) und Bestätigung, **oder** die fünf Ambience-Schleifen (L21) aus dem Alpha-Bundle nehmen. Ohne eines von beiden bleibt G09 offen.
2. **Inhaber:** A-12 (Motorschleifen L30 annehmen oder ersetzen); L36/L37 zur Kenntnis (vorläufig freigegeben).
3. **ALPHA-06:** Register um die vier Wetter-Meshes ergänzen; prüfen, dass jede der 132 Dateien in `THIRD_PARTY_NOTICES.txt` oder den Credits vorkommt (wo die Lizenz es verlangt); „Powered by Stability AI“ im gebauten Spiel sichten (O-10); `final_audit.py assets` auf dem Release-Kandidaten wiederholen (Hash-Gleichheit Bundle ↔ Manifest).
4. **Store-Seite (ALPHA-08):** keine Aussage „alle Klänge lizenzfrei“; Quellenhinweise in der Beschreibung auf `THIRD_PARTY_NOTICES.txt` verweisen.
