# S5U-02 — Game-Icon: Assetprüfung und Designentscheidung

Stand: 2026-12-06. Branch `0.2.0-alpha.1`, Start-Commit `bfdae3e7`. **Nur Prüfung.** Es wurde **keine Icon-Datei ins Repo-Asset-Verzeichnis kopiert, `game.project` nicht geändert, kein Build, kein Push.** Geprüft wurde der Vorschlagsentwurf aus `Downloads/Riff_Racers_Sprint_5_Update_01_Desktop_Release/02_Game_Icon/` (Herkunft: neuer KI-Bildentwurf für diesen Nachtrag laut `HINWEIS_ZUM_DESIGN.md`, kein Stock-Icon).

**Status:** **PASS für die Assetprüfung** (alle Formate technisch gültig, Vorschauen vorhanden); Icon-Design für den Entwurf unverändert freigegeben (§4, §5). **Integration BLOCKED**, solange `game.project` nicht freigegeben ist.

## 1. Vorhandenes Branding (Schritt 1)

| Fund | Beleg |
|---|---|
| Offizielles Logo (Wortmarke „RIFF RACERS“ mit RR-Monogramm, Neonfarben Cyan/Magenta/Orange/Gelb), vom Inhaber geliefert 2026-10-08, nur für den Titelbildschirm freigegeben | `assets/licenses/RIFF-LOGO.txt`, `docs/reference/riff-racers-logo.png` (2048×682), `assets/processed/ui/riff-racers-logo.png`, `game/ui/title/logo.atlas` |
| **Kein App-Icon im Repo** (weder `.ico`, `.icns` noch Icon-PNG), **kein `icon`-Eintrag in `game.project`** (nur `title = RIFF RACERS`) | `git ls-files`, `grep -n icon game.project` |
| Folge | Der Entwurf **ersetzt nichts Vorhandenes**. Er ist das erste Fensterbild/App-Icon. Die Wortmarke bleibt unberührt |

## 2. Technische Prüfung (Schritte 2 und 3, gemessen)

| Prüfung | Ergebnis |
|---|---|
| Master `riff_racers_icon_master_1024.png` | PNG, 1024×1024, 8 Bit RGBA (sRGB) |
| Alphakanal | echt: 41,9 % der Pixel vollständig transparent (Ecken alpha 0), Randverlauf weich; Körper hat alpha 253 statt 255 (56,7 % der Pixel 250–254), also praktisch deckend, **nicht** exakt 255 |
| Randabstand | sichtbarer Inhalt 55 px von jeder Kante (5,4 % von 1024) |
| Einzelteile | eine zusammenhängende Form (kein abgelöster Fleck bei alpha > 8, Prüfung bei 512 px) |
| `png/riff_racers_icon_{16,24,32,48,64,96,128,256,512,1024}.png` | alle RGBA, Größe stimmt; mittlere Abweichung gegen Lanczos-Verkleinerung des Masters **0,00** (also wirklich aus dem Master erzeugt) |
| `riff_racers_windows.ico` (`icotool -l`) | 7 Bilder, 32 Bit: **16, 24, 32, 48, 64, 128, 256**. Jedes Bild ist **pixelgleich** mit der entsprechenden PNG. Die Paketvorgabe nennt 16, 24, 32, 48, 64, 128, 256: **vollständig** |
| `riff_racers_macos.icns` | gültiger Kopf `icns`, Länge 1 727 319 Byte = Dateigröße; Einträge `ic07` 128, `ic08` 256, `ic09` 512, `ic10` 1024, `ic11` 32 (16@2x), `ic12` 64 (32@2x), `ic13` 256 (128@2x), `ic14` 512 (256@2x), alle PNG. **Es fehlt der 1x-Eintrag 16×16 (`icp4`)**; macOS skaliert den 32-px-Eintrag (`ic11`) herunter. Kein Fehler, aber nicht der übliche vollständige Satz |
| `macos_iconset/icon_*.png` | 10 Dateien, alle pixelgleich mit den passenden `png/`-Dateien (z. B. `icon_16x16@2x.png` = 32 px) |
| Werkzeuge | nur lokal: Pillow 12.3, `icotool`, ImageMagick `identify`; keine Web-Konverter |

**Nicht neu erzeugt:** die mitgelieferten Dateien sind in Ordnung, ein Neuerzeugen aus dem Master war nicht nötig.

## 3. Sichtprüfung (Bilder: `icon-review/icon-sizes-true.png`, `icon-review/icon-small-enlarged.png`)

Motiv: low-poly Reifen mit Gitarren-Plektrum und Blitz im Felgenring, Zielflagge, Equalizer-Balken, Neon-Verlauf (Cyan/Violett/Magenta/Orange). Passt zu „Riff“ (Plektrum, Equalizer) und „Racers“ (Reifen, Zielflagge) und zur Low-Poly-Linie (`docs/art-style.md`). Kein Text im Bild, daher keine ungewollte Textwirkung.

| Größe | Beurteilung (eigene Sichtung, subjektiv) |
|---|---|
| 256 px | klar; Reifen, Plektrum, Blitz, Flagge und Balken gut lesbar |
| 64 px | gut: Reifen mit orangem Ring, Flagge erkennbar; Blitz noch als gelber Fleck |
| 32 px | lesbar als „Reifen mit orange-rotem Kern“; der Blitz ist nur noch ein heller Punkt, das Plektrum nicht mehr einzeln erkennbar |
| 16 px | nur noch ein farbiger runder Fleck (dunkle Mitte, orange Kern, Cyan-Rand): als Marke wiedererkennbar, **Details verloren**; für 16 px (Fensterleiste, Taskleiste) typisch, aber nicht gut |
| Kontrast | auf hellem, dunklem und mittelgrauem Grund erkennbar; der Cyan-Rand hebt die Silhouette auf Dunkel ab |
| Randbeschnitt | nichts beschnitten; **5,4 % Rand** ist knapper als die übliche macOS-Dock-Fläche (Apple-Vorlage ≈ 10 % Rand): das Icon wirkt im Dock etwas größer als andere. Das ist ein Gestaltungspunkt für S5U-06/07, kein Fehler |

## 4. Designentscheidung

Der Inhaber hat die drei Fragen (Motiv, 16-px-Fassung, Freigabe) am 2026-12-06 im Chat an mich zurückgegeben: „ja mach das oder was halt besser zu Riff Racers passt“. Meine Empfehlung, mit Begründung:

1. **Motiv beibehalten.** Reifen (Racers) und Plektrum mit Blitz (Riff) sagen dasselbe wie das RR-Monogramm der Wortmarke, ohne Text; die Palette (Cyan, Violett, Magenta, Orange, Gelb) ist die des offiziellen Logos, die Low-Poly-Flächen folgen `docs/art-style.md`. Ein zweites Monogramm im Icon würde bei 16 px nur ein weiterer Fleck. Die Wortmarke bleibt allein dem Titelbildschirm vorbehalten.
2. **Kleine Größen (16/24/32 px):** ein enger Ausschnitt auf Reifen und Plektrum zeigt den Blitz und den orangen Ring deutlich besser als der volle Entwurf (Bild `icon-review/small-size-crop-compare.png`, obere Reihe voll, untere Reihe Ausschnitt, jeweils 16, 24, 32, 64 px vergrößert dargestellt). Der Ausschnitt ist aber ein Quadrat ohne Silhouette; daraus ein Icon zu machen wäre eine **Gestaltungsarbeit** (Maske, Rand, Farbkorrektur), die hier **nicht** ausgeführt wurde. Es gibt dafür keine Datei. Sie ist nur dann nötig, wenn 16 px im Alltag stört; Windows nimmt 16/24/32 px aus der `.ico` (Taskleiste, Fenster).
3. **Freigabe des Designs (a):** erteilt für den **vorliegenden Entwurf unverändert** (Master und die mitgelieferten Formate mit den Hashes in `icon-review/SHA256SUMS.txt`), auf Grundlage der Delegation oben. Wer das anders sieht, widerspricht, bevor S5U-03 Dateien einträgt.

## 5. Freigaben (getrennt, keine impliziert die nächste)

| Freigabe | Stand |
|---|---|
| (a) Icon-/Branding-Entscheidung | **erteilt** für den Entwurf unverändert (Delegation des Inhabers am 2026-12-06, siehe §4); eine vereinfachte 16-px-Fassung ist **nicht** beauftragt |
| (b) `game.project`-Änderung (Icon-Pfade) | **offen**, kein Antrag gestellt; Änderungsvorschlag folgt in S5U-03, vor dem Eintrag ist eine eigene ausdrückliche Zustimmung nötig |
| (c) öffentlicher Butler-Push | **offen**, nicht Teil dieses Pakets |

## 6. Rücknahme und Dateien

* Dieses Paket fügt nur Dokumentation hinzu: `docs/releases/sprint5-update/02-icon-review.md`, `icon-review/icon-sizes-true.png`, `icon-review/icon-small-enlarged.png`, `icon-review/small-size-crop-compare.png`, `icon-review/SHA256SUMS.txt` (SHA-256 aller 23 Entwurfsdateien aus `02_Game_Icon/`, relativ zu `Riff_Racers_Sprint_5_Update_01_Desktop_Release/`). Rücknahme: `git revert <Commit>`.
* **Nach einer Freigabe** (nicht jetzt): Kopie der freigegebenen Dateien in ein Repo-Verzeichnis (Vorschlag `assets/branding/icon/`, Konvention noch zu bestätigen), Eintrag in `assets/licenses/` und `registry.json`, Hashes aus `icon-review/SHA256SUMS.txt`.
