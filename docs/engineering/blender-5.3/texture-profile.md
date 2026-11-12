# Texture Profile für die Skybox-Cubemaps (FR-1) — gemessen, **nicht aktiviert**

Stand: 2026-11-11 (Abend), nach der Freigabe des Owners („mach das alles bitte“). Rohdaten: `benchmarks/blender-5.3/texture-profile/`, Werkzeug: `tools/blender_upgrade/sky_probe.py`,
geprüfter Opt-in-Patch: `patches/0002-skybox-texture-profile-opt-in.patch`.

**Ergebnis in einem Satz:** Ein BasisU-Profil für die sechs Skybox-Cubemaps spart **21 MiB VRAM je Rennen** und 4,8 MB Archiv, kostet dafür **46–211 ms Ladearbeit je Strecke**
(Start → Rennen +0,05 bis +0,17 s) und **verändert das Bild** (PSNR 42,9–47,3 dB, Kantenabweichung bis 108/255 an einzelnen Randpixeln); die vorab festgelegte Qualitätsgrenze wird bei den
zwei schärfsten Himmeln (Iron Day, Razorline Dusk) verfehlt. Es ist deshalb **nicht in `game.project` aktiviert**; der Patch liegt fertig und umkehrbar bereit.

## 1. Ausgangslage

* Sechs Cubemaps (`game/render/{iron-day,iron-night,razorline-dusk,cathedral-vault,frostfire-dual,thunder-storm}.cubemap`), je 6 Flächen × 1024² **RGB8**, kompiliert **18 874 442 B** je Cubemap (roh, ohne Mipmaps).
  Alle `.texturec` des Spiels: 170,3 MiB. Es gibt weder `texture_profiles` in `game.project` noch eine `.texture_profiles`-Datei.
* In den Profilläufen wird je Strecke genau eine Himmels-Cubemap geladen: Iron Chorus `iron-day`, Razorline Riot `razorline-dusk`, Into the Cathedral `cathedral-vault`, Thunderforge `thunder-storm`, Frostfire Run `frostfire-dual`; `iron-night` kam in keinem Lauf vor.

## 2. Wie Profile in Bob 1.14.1 wirken (aus dem gepinnten `bob.jar` gelesen und im Build bestätigt)

| Befund | Folge |
|---|---|
| Bob wendet ein Profil **nur mit `--texture-compression`** an (`CubemapBuilder`/`TextureBuilder` lesen diese Option). Das Projekt setzt sie nirgends. | Ein `[graphics] texture_profiles`-Eintrag in `game.project` allein ist **wirkungslos**. Es braucht zusätzlich das Flag im einzigen Bob-Aufruf des Projekts (`tools/defold_build.py`; alle Wrapper, Probes und Releases laufen darüber). Das Flag allein ändert nichts (Build mit Flag, ohne Profil: Texturen und Modelle byte-identisch, `tc_only`). |
| Kompressoren: `Uncompressed`, `BasisU` (UASTC, Presets `BASISU_LOW … HIGHEST`), `ASTC`. BC1/BC3/BC7 sind **nur Transkodierziele**, nicht direkt wählbar. ASTC-Hardware fehlt bei Desktop-AMD/NVIDIA. | Für Desktop bleibt BasisU (UASTC), zur Laufzeit in ein GPU-Format transkodiert. |
| **Pfad-Falle:** Ein Profil ohne Catch-All-Eintrag ließ sechs *andere* Texturen in einen Bob-Pfad **mit Mipmaps** fallen (`fx`, `ui/championship/art`, `ui/coop/previews`, `ui/presentation/concept`, `ui/previews`, `ui/title/logo`: je **+33 %**). | Das Profil endet mit `path: "**"` → `Default` (exakt das eingebaute Default-Profil: RGBA, keine Mipmaps). Danach ändert sich in der gesamten Build-Ausgabe (29 256 Dateien, per Hash verglichen) **nur** das, was gewollt ist. |
| Ein zusätzlicher `OS_ID_GENERIC`-Eintrag im Skybox-Profil **übersteuerte** den Linux-Eintrag (Cubemaps blieben unkomprimiert, 24 MiB RGBA). | Das Skybox-Profil hat nur `OS_ID_LINUX`; das Flag wird nur für `x86_64-linux` gesetzt. Windows-/HTML5-/Bundle-Builds anderer Plattformen sind nicht berührt (und **nicht** getestet). |

## 3. Build-Ergebnis (Vergleich der gesamten Ausgabe, `base` gegen `skybox3`)

| Größe | vorher | mit Profil |
|---|---:|---:|
| 6 × `.texturec` der Cubemaps | 18 874 442 B je | **6 292 309 B** je (−66,7 %) |
| alle `.texturec` | 170,3 MiB | 98,3 MiB |
| `game.arcd` (Archiv) | 179 959 320 B (171,6 MiB) | 175 119 305 B (167,0 MiB) (−4,6 MiB, −2,7 %) |
| Build-Ausgabe gesamt | 1130,3 MiB | 1053,9 MiB |
| Bob-Build (Wanduhr, Maschine teilweise belegt) | 41,6 s / 39,6 s | 43,4–46,7 s |

Geändert sind ausschließlich: die sechs Cubemap-`.texturec`, `game.projectc` (Profilpfad), das Profil selbst, Archiv/Manifest und Bob-Zustandsdateien. Alle Shader-, Modell- und übrigen Texturausgaben sind byte-identisch zu `base`.

## 4. Sichtprüfung — Methode

Ein Vergleich von Spielframes wäre durch Gameplay-Bewegung verrauscht und zeigt nur schmale Himmelsstreifen. Deshalb rendert `sky_probe.py` den **echten Sky-Pass des Spiels** (dieselben `sky.vp`/`sky.fp`/`sky.material`, dieselben Cubemaps, dieselbe Vulkan-Engine mit dem Projekt-Manifest) in einem Mini-Projekt aus **17 festen Blickrichtungen je Cubemap** (6 horizontal, 6 mit +35°, 3 mit −35°, Zenit, Nadir; 100° Sichtfeld, 1280×720), 6 × 17 = **102 Ansichten je Build**, verlustfrei per Fenstergrab im privaten Xwayland. Gemessen wird der Himmel ohne Wetter, Atmosphäre und Nachbearbeitung — jede Pixeldifferenz kommt allein von den Cubemap-Daten.

**Zwei Messfehler im eigenen Probe wurden gefunden und behoben; die davon stammenden frühen Vergleiche wurden verworfen und nicht verwendet:** (1) alle sechs Himmels-Modelle waren gleichzeitig aktiv, gezeichnet wurde in nicht festgelegter Reihenfolge (jetzt: eigenes Material-Tag je Cubemap, genau ein Zeichenaufruf); (2) Aufnahme und Engine liefen im festen Zeittakt auseinander (Frames waren gegenüber den Labels verschoben oder veraltet). Der endgültige Probe arbeitet mit einem **Handshake** (die Engine hält jede Ansicht, bis die Aufnahme quittiert ist) und einem **Zähler-Marker** in der Bildecke (8 Schwarz/Weiß-Kästchen; ein Grab zählt nur, wenn der dekodierte Zähler zur erwarteten Ansicht passt und zwei aufeinanderfolgende Grabs identisch sind). Beim Vergleich wird die Marker-Ecke maskiert.

**Rauschgrenze:** dieselbe Baseline zweimal aufgenommen (`base` gegen `base2`) → **alle 102 Ansichten bit-identisch** (maximale Differenz 0, PSNR 99 dB). Das Rendern ist deterministisch; jede gemessene Abweichung stammt von den komprimierten Texturen.

**Vorab festgelegte Abnahmekriterien** (vor dem ersten gültigen Ergebnis festgelegt): (a) PSNR ≥ 40 dB in jeder Ansicht; (b) höchstens 0,5 % der Pixel mit Abweichung > 8/255 in jeder Ansicht; (c) die 8-fach verstärkten Differenzbilder der schlechtesten Ansichten zeigen weder Banding noch Blockkanten.

## 5. Sichtprüfung — Ergebnis (BasisU `HIGHEST`, RGB; je Cubemap 17 Ansichten)

| Cubemap | PSNR min | mittlere Abweichung | max. Einzelpixel | Pixel > 8/255 (max. je Ansicht) | Pixel > 16/255 (max.) | (b) |
|---|---:|---:|---:|---:|---:|:-:|
| Iron Day | 42,9 dB | 0,90 | 108 | **1,05 %** | 0,276 % | **nicht erfüllt** |
| Razorline Dusk | 45,2 dB | 0,60 | 76 | **0,507 %** | 0,126 % | knapp **nicht erfüllt** |
| Frostfire Dual | 46,1 dB | 0,78 | 71 | 0,375 % | 0,073 % | erfüllt |
| Cathedral Vault | 46,0 dB | 0,86 | 60 | 0,274 % | 0,060 % | erfüllt |
| Thunder Storm | 46,7 dB | 0,75 | 78 | 0,182 % | 0,034 % | erfüllt |
| Iron Night | 47,3 dB | 0,51 | 37 | 0,029 % | 0,005 % | erfüllt |
| **alle 102** | **42,9 dB** (a: erfüllt) | 0,73 | 108 | 1,05 % | 0,276 % | — |

* **Keine systematische Farbverschiebung:** vorzeichenbehafteter Mittelwert (Profil − Original) über alle Ansichten R +0,03 / G +0,32 / B +0,26 von 255; der Höchstwert ±1 Stufe stammt von den einfarbigen Bodenflächen (`color-bias.json`).
* **Wo die Abweichung liegt:** an **Silhouettenkanten** (Wolken-, Fels-, Skylinekanten; einzelne Randpixel bis 100/255) und als schwaches 4×4-Blockrauschen (±2–3 Stufen) in Verläufen. Im größten Ausschnitt (Iron Day v10, 2× vergrößert) konnte ich **keinen Unterschied mit bloßem Auge** erkennen; er zeigt sich erst in der 8-fach verstärkten Differenz (`iron-day_v10_worst-region_base_tc_diffx8.png`). Kriterium (c) hätte ich ohne weitere Prüfung als „nicht auffällig“ bewertet, ob die Fransen in 4K auf einem großen Display sichtbar werden, habe ich **nicht** geprüft.
* **RGBA-Variante** (`TEXTURE_FORMAT_RGBA` statt `RGB`): in allen 102 Ansichten **bit-identisch** zur RGB-Variante (gleiche Metriken auf allen Stellen; das Basis-Encoding erkennt vollständig deckenden Alpha). Ein anderes Transkodierziel ist über das Profil also nicht erzwingbar.

## 6. Laufzeit im echten Spiel (15 Läufe je Variante, `resource_profile.py`, 1280×800, Radeon 890M)

| Strecke | Start → Rennen (Median, s) base / Profil | Δ Selbstzeit Ressourcen (ms) | Cubemap-`.texturec` Selbstzeit (ms) base → Profil | VRAM (MiB) base → Profil | RSS / PSS Δ (MiB) |
|---|---:|---:|---:|---:|---:|
| Iron Chorus | 7,80 / 7,97 (+0,17) | +198 | ≤ 16 → 170 | 180,2 → 159,1 | −1,1 / −1,0 |
| Razorline Riot | 8,80 / 8,92 (+0,12) | +211 | ≤ 20 → 104 | 180,2 → 159,2 | −1,2 / −1,1 |
| Into the Cathedral | 6,87 / 6,96 (+0,09) | +102 | 19 → 81 | 180,2 → 159,2 | −0,1 / +0,1 |
| Thunderforge | 7,04 / 7,09 (+0,05) | +76 | 20 → 86 | 180,2 → 159,2 | +0,1 / +0,2 |
| Frostfire Run | 7,01 / 7,08 (+0,07) | +46 | 20 → 95 | 180,2 → 159,2 | +0,4 / +0,3 |

* **Gewinn:** VRAM-Zähler (DRM fdinfo) **−21,0 MiB** auf allen fünf Strecken (3 Läufe, Streuung 0,1 MiB). Das entspricht genau 24 MiB (RGBA8-Cubemap) → 3 MiB, also einem 4-Bit-pro-Pixel-Ziel (z. B. BC1; **das Transkodierziel wurde nicht direkt ausgelesen, es ist nur mit den Zahlen konsistent**). **RSS, PSS und GTT ändern sich nicht** (±1–3 MiB); die Radeon 890M teilt den Systemspeicher, RSS und VRAM/GTT dürfen nicht addiert werden.
* **Kosten:** UASTC wird beim Laden transkodiert (80–170 ms je Cubemap statt ≈ 20 ms); die Summe der Ressourcen-Selbstzeit steigt je Strecke um 46–211 ms (Start → Rennen +0,05 bis +0,17 s, alle fünf Strecken in dieselbe Richtung).
* Die RGBA-Variante verhält sich gleich (VRAM −21 MiB, Start → Rennen −0,01 bis +0,17 s, Δ Selbstzeit +33 bis +222 ms). „≤ 16“ bzw. „≤ 20“ steht dort, wo die Basis-Cubemap unterhalb der Top-25-Schwelle der Ressourcenliste lag (16,4 bzw. 20,1 ms).
* **Nicht gemessen:** FPS/Frametimes im Rennen mit Profil (die Sampling-Kosten komprimierter Cubemaps sind nicht untersucht).

## 7. Entscheidung

**Nicht aktiviert.** Gründe:

1. Die vorab festgelegte Grenze (b) wird bei zwei der sechs Himmel verfehlt, darunter Iron Day — der Himmel der Hauptstrecke mit den scharfen Cartoon-Wolken.
2. Der Gewinn ist klein: −21 MiB im VRAM-Zähler einer Karte mit geteiltem Speicher (RSS/PSS/GTT unverändert), −2,7 % Archiv; die Ladezeit wird dafür **schlechter**, nicht besser.
3. Projektregeln: keine automatische Grafikqualitätsabsenkung, keine ungeprüfte Funktionsänderung. Eine verlustbehaftete Textur mit messbarer Kantenabweichung erfüllt das ohne ausdrückliche Entscheidung nicht.

**Wenn Sie es trotzdem wollen** (z. B. weil Sie die 21 MiB VRAM auf kleinen Karten brauchen): der Patch ist geprüft, zusammenhängend und umkehrbar.

```bash
git apply docs/engineering/blender-5.3/patches/0002-skybox-texture-profile-opt-in.patch   # game.project [graphics], game/render/skybox.texture_profiles, Flag in tools/defold_build.py
./tools/validate && ./tools/defold build && ./tools/defold smoke
python3 tools/blender_upgrade/sky_probe.py build --work build/scratch/sky --name base           # Baseline: danach den Patch zurücknehmen und neu bauen
python3 tools/blender_upgrade/sky_probe.py build --work build/scratch/sky --name tc --profile   # mit Profil; shoot/compare wie oben
git apply -R docs/engineering/blender-5.3/patches/0002-skybox-texture-profile-opt-in.patch      # Rückbau
```

Hinweis: Der Defold-Editor (Strg+B) wendet Profile nur mit eingeschalteter Preference *Enable Texture Compression* an — Editor- und Kommandozeilen-Builds würden sonst abweichen (laut Handbuch, nicht getestet).

## 8. Nicht gemessen / Grenzen

Windows-, macOS-, HTML5-Builds (das Profil hat nur einen Linux-Eintrag, das Flag wird nur für Linux gesetzt); die OpenGL-Rettungs-Engine (BC7/BC1-Erweiterungen); 4K-Darstellung und Nachbearbeitung (Bloom, Farbkorrektur) auf dem komprimierten Himmel; Wetter und Nebel über dem Himmel; Minification-Verhalten (keine Mipmaps, wie vorher); direktes Auslesen des Transkodierziels; Verhalten auf GPUs ohne BC-Unterstützung (Basis fällt auf unkomprimierte Daten zurück — nicht getestet).
