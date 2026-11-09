# Riff Racers – Metal World 1 OST v2.0

**Status:** Produktionsvorlage – weder Musik generiert noch im Spiel integriert. **Basis:** neue `WORLD-01_metal-world-1_BIBLE_DE.md` (v1.3.0), Genreideen dort zunächst vorgeschlagen. Diese Version ersetzt **nicht** freigegebene Spielassets.

## Was sich gegenüber v1 verbessert

- Fünf unterscheidbare Metal-Untergenres statt generischer „heavy guitar + double-kick“-Songs.
- Detaillierte Angaben zu **Anschlagtechnik, Schlagzeugrhythmus, Bass, Harmonien, Klangästhetik, Melodie und Songdramaturgie**.
- Renn-Tracks: ungefähr **3:30 / 3:30 / 3:45 / 3:30 / 4:00** als *Ziel für Rohaufnahmen*. Letzte Runde / UI haben kürzere Cues.
- Instrumental bleibt ausdrücklich Pflicht; Game Audio Forge verwendet `lyrics: "[Instrumental]"`.
- **Wichtig:** ACE-Step 1.5 dokumentiert **maximal 512 Zeichen pro Caption**. Daher hat jeder Track einen ausführlichen Produktions-Brief und einen für die Generierung kompakten ACE-Step-Caption. Der Generator verwendet nur den Caption.
- BPM-Zahlen sind **Stilziele**, nicht verlässlich erzwungene Tempos. `game-audio-forge/docs/PROMPTING.md` dokumentiert Abweichungen.
- Ein langer erzeugter Song wird **nicht automatisch** musikalisch sinnvoll oder nahtlos loopbar. Nachbearbeitung und Tests sind Pflicht.

## Erzeugen mit dem bestehenden lokalen Workflow

Dieses Archiv als Ordner `riff-racers-music-v2` ins Wurzelverzeichnis von `~/dev/github/game-audio-forge/` entpacken. Unveränderte aktuelle CLI: `scripts/gaf music "..." --duration N --seed N`. Das Shell-Script `generate.sh` übernimmt nur das Abfragen der JSON-Prompts und ruft **dein** `gaf` auf; kein neues Modell, kein direkter Game-Commit.

```bash
cd ~/dev/github/game-audio-forge
# Erst alle fünf Tracks jeweils 45 s als Stiltest
PREVIEW=1 TAKES=2 bash riff-racers-music-v2/generate.sh race
# Danach 120 s als technischer Test der Langform, zuerst nur einen Track
ONLY=iron_chorus DURATION=120 bash riff-racers-music-v2/generate.sh race
# Dann vollständige lange Originale (3:30–4:00), jeweils 2 Takes, GPU seriell
TAKES=2 bash riff-racers-music-v2/generate.sh race
# Zusätzliche Menüs, Ergebnisse, Siegerehrung
bash riff-racers-music-v2/generate.sh ui
# Optional: Final-Lap-Skizzen (nicht als automatisch passende Remixe behandeln)
bash riff-racers-music-v2/generate.sh last_lap
# Nur Shell-Befehle anzeigen (keine Generierung)
DRY_RUN=1 bash riff-racers-music-v2/generate.sh race
```

Wenn ein langer Versuch auf der RTX 5070 (8 GB) scheitert, nicht die Länge um jeden Preis erzwingen: erst 120–180 Sekunden gut produzieren, dann musikalisch passend verlängern/arrangieren oder als sauber geschnittenen Loop verwenden. Bei jeder Kandidatenaufnahme `output/music/*.wav` plus `.meta.json` behalten, Seed dokumentieren und `scripts/gaf-quality.py` für technischen Erstcheck nutzen. Wer einen guten Take findet, hört ihn anschließend **selbst** vollständig gegen das Genre-Zielprofil.

## Genrebibel und Race-Master-Prompts

### Iron Chorus — Traditional Heavy Metal / NWOBHM / Arena Metal

- **Welt-Moment:** Einstieg: Eisen-Schlucht, Metal-Arena, Iron Leap
- **Ziel:** 210 Sekunden · subjektive Energie: heroic, muscular, warm, live, triumphant · Tempo-Referenz: 148–158 BPM (ungefähr).
- **Arrangement-Ziel (nicht garantiert):** Sofortiges Riff → Hook A → gallop-getragener B-Teil → Twin-Lead-Hook → kurzes Gitarrensolo → wiedererkennbare Hook → treibender Schluss ohne ausklingendes Finale.
- **Abnahme durch Hören:** Klingt die Rhythmusgitarre wie klassischer Heavy Metal? Ist die Twin-Guitar-Hook eingängig? Kein moderner Djent-/Power-Metal-Überhang.

**ACE-Step Caption (kopierfertig, <=512 Zeichen):**

```text
Instrumental 1980s NWOBHM and traditional heavy metal arena anthem. Brisk galloping muted rhythm-guitar riffs, open power chords, melodic pick bass, punchy organic live drums and bright snare. Two distorted guitars play memorable harmonized twin-lead hooks in thirds; the hook returns between riff passages and an expressive short guitar solo. Warm analog amplifiers, wide live-stage energy, bold triumphant iron-canyon racing drive. Guitar-led, not symphonic or modern djent; no vocals.
```

**Ausführlicher Produktions-Brief (nicht als Caption an ACE-Step senden):**

> Instrumental traditional 1980s heavy metal and NWOBHM arena anthem, driven by a brisk galloping eighth-note rhythm, palm-muted E-string guitar riffs, bright open power chords, an audible melodic pick-style bass line and organic live drums with strong snare backbeats. Two distorted electric guitars trade memorable harmonized lead melodies in thirds; a bold singable guitar hook returns between riff variations. Warm analog amp saturation, wide but unpolished live-stage production, catchy verse-to-chorus dynamics, a concise expressive guitar solo and a powerful final return of the main riff. Fast, confident, celebratory iron-canyon kart racing. No vocals, synthesizer leads, djent or orchestral score.

### Razorline Riot — Old-school Thrash Metal / Speed Metal

- **Welt-Moment:** Technischer Container-Ring, Shutters, Riot Gap
- **Ziel:** 210 Sekunden · subjektive Energie: volatile, precise, relentless, razor-sharp, raw · Tempo-Referenz: 188–202 BPM (ungefähr).
- **Arrangement-Ziel (nicht garantiert):** Cold open mit Thrash-Riff → schneller A-Part → synkopierte Shutter-Breaks → kurzes High-Speed-Solo → aggressiver Reprise-Part → offener Loop-Endpunkt.
- **Abnahme durch Hören:** Tatsächliche Thrash-Rhythmik und Drums statt modernem Metalcore? Kein EDM-Beat oder Power-Metal-Chorus.

**ACE-Step Caption (kopierfertig, <=512 Zeichen):**

```text
Instrumental late-1980s old-school thrash and speed metal. Relentless sixteenth-note alternate-picked guitar riffs, rapid downstrokes, chromatic runs, sudden tight stop-start accents, distorted following bass. Dry skank-beat snare, vicious double-kick bursts, crashing cymbals and a short chaotic whammy-bar solo. Raw punchy guitar-amp mix with little reverb, frantic precision for a high-speed container-ring race. No power-metal chorus, EDM, metalcore breakdowns or vocals.
```

**Ausführlicher Produktions-Brief (nicht als Caption an ACE-Step senden):**

> Instrumental late-1980s old-school thrash metal and speed metal, viciously fast and tightly played. Relentless alternate-picked sixteenth-note guitar riffs, rapid palm-muted downstrokes, angular chromatic runs and abrupt syncopated stops over a gritty distorted bass that follows the kick. Sharp snare, skank beats, fast double-kick passages and crashing cymbal accents; brief wild whammy-bar solos, not soaring power-metal choruses. Dry punchy live-kit production with gritty amplifiers, little reverb, high dynamic attack and hard-driving mosh-pit urgency. A short break resets into an even faster riff; make the pulse feel dangerous, technical and kinetic for a container-yard racing riot. Absolutely instrumental; no vocals, industrial EDM, orchestral pads or metalcore breakdowns.

### Into the Cathedral — Gothic Metal / Doom Metal

- **Welt-Moment:** Dunkle Konzertkathedrale, Orgel-Haarnadel und Bergterrasse
- **Ziel:** 225 Sekunden · subjektive Energie: solemn, ominous, romantic, massive, steadily propulsive · Tempo-Referenz: 105–120 BPM (ungefähr).
- **Arrangement-Ziel (nicht garantiert):** Schwerer Doom-Groove → Clean-Guitar-Motiv → Orgel-/Glocken-Akzent → ausgreifende Lead-Melodie → Rückkehr zum Hauptgroove.
- **Abnahme durch Hören:** Doom-Gitarren bleiben dominant, Orgel als Akzent. Nicht bloß langsamer Symphonic Metal, trotzdem konstante Fahrt.

**ACE-Step Caption (kopierfertig, <=512 Zeichen):**

```text
Instrumental gothic doom metal with a steady driving mid-tempo pulse. Deep low-tuned sustained guitar chords, heavy tom-led acoustic drums, moving eighth-note bass, delicate clean-guitar arpeggios and mournful minor-key lead melody. Tolling bells, sparse pipe-organ figures and dark string pads widen a cathedral hall without hiding the guitars. Slow harmonic weight but clear rhythmic momentum; build to a tragic guitar peak then return to the doom riff. No singing, film-score bombast or blast beats.
```

**Ausführlicher Produktions-Brief (nicht als Caption an ACE-Step senden):**

> Instrumental gothic doom metal with a steady mid-tempo forward pulse rather than a slow ambient soundtrack. Deep downtuned sustained rhythm-guitar chords and heavy tom-led drums alternate with delicate clean-guitar arpeggios; a moving eighth-note bass line holds racing momentum. Mournful minor-key lead guitar, descending chord progressions, tolling metal bells, restrained cathedral pipe-organ notes and shadowy analog string pads create solemn grandeur. Spacious natural hall reverb on organ and bells, but close powerful drums and thick guitars stay clearly in front. Build from ominous arches toward a soaring tragic melodic peak, then return to the central doom riff. Dark theatrical atmosphere without becoming a film score. Instrumental only; no sung choir, spoken words, electronic dance drums or blast beats.

### Thunderforge — European Power Metal / Melodic Speed Metal

- **Welt-Moment:** Gewitter-Gipfelschmiede, Panorama-Brücke, Thunder Drop
- **Ziel:** 210 Sekunden · subjektive Energie: heroic, bright, precise, exhilarating, epic · Tempo-Referenz: 168–182 BPM (ungefähr).
- **Arrangement-Ziel (nicht garantiert):** Heroischer Gitarrenhook → Double-Kick-Galopp → melodischer Refrain ohne Gesang → neoklassischer Solo-Bogen → gesteigerte Reprise.
- **Abnahme durch Hören:** Klassische Power-Metal-Melodik und schnelle Bassdrum? Gitarren klar wichtiger als Orchester.

**ACE-Step Caption (kopierfertig, <=512 Zeichen):**

```text
Instrumental European melodic power metal with rapid sixteenth-note double-kick drumming, galloping power-chord rhythm guitars, crisp bass, brilliant harmonized twin-guitar melodies in thirds, a catchy soaring guitar-chorus hook and neoclassical lead runs. Bright polished early-2000s metal production, tight kick and snare, discreet orchestral brass only for accents. Heroic mountain-forge climb into a triumphant riff reprise, high-energy and melodic, guitars remain dominant. No growls, vocals or EDM.
```

**Ausführlicher Produktions-Brief (nicht als Caption an ACE-Step senden):**

> Instrumental European melodic power metal at a fast heroic pace. Galloping rhythm-guitar power chords and crystal-clear twin-lead guitars soar above near-continuous sixteenth-note double-bass drumming, a bright articulate bass guitar and punchy snare fills. Memorable uplifting guitar-chorus hooks, neoclassical scalar runs, harmonized thirds, occasional arpeggiated lead flourishes and a dramatic but melodic guitar solo. Polished early-2000s power-metal studio production, wide stereo guitars, sparkling high notes, tight kick attack, with restrained orchestral brass accents used only to lift the grandest moments. Climb from a strong opening theme into a lightning-charged bridge passage and triumphant return. Thunderstorm mountain-forge kart-race energy, never bombastic movie-score ambience. Instrumental; no vocals, growls, thrash riffing or EDM.

### Frostfire Run — Gothenburg Melodic Death Metal / restrained Symphonic Metal

- **Welt-Moment:** Finale: Eispass, Thermalbrücke, Vulkan-Basaltkessel
- **Ziel:** 240 Sekunden · subjektive Energie: ferocious, bittersweet, icy, driving, cathartic · Tempo-Referenz: 175–190 BPM (ungefähr).
- **Arrangement-Ziel (nicht garantiert):** Eisige melodische Gitarrenfigur → treibendes Tremolo-/Double-Kick-Riff → hellere Feuer-Hook → Gitarrenduell → frostige Reprise → explosiver Rückweg.
- **Abnahme durch Hören:** Melodeath statt Symphonic-Power-Metal? Melodie kommt von Gitarren, Orchester setzt nur Akzente.

**ACE-Step Caption (kopierfertig, <=512 Zeichen):**

```text
Instrumental Gothenburg-style melodic death metal with subtle symphonic accents. Fast down-tuned tremolo-picked minor-key riffs, fierce double-kick drums, punchy snare, gritty bass and vivid harmonized twin-guitar leads. Cold violin ostinatos briefly shade the icy passages; blazing guitar hooks release tension over volcanic sections. Short blast-beat accents only, recurring bittersweet guitar theme, dense yet sharply defined modern metal mix. More melodeath than cinematic power metal; no vocals or growls.
```

**Ausführlicher Produktions-Brief (nicht als Caption an ACE-Step senden):**

> Instrumental Gothenburg-style melodic death metal with a controlled symphonic edge. Fast down-tuned distorted rhythm guitars combine sharp tremolo-picked minor-key riffs, harmonized twin-guitar lead melodies and melodic pedal-point phrases over relentless tight double-kick drums, forceful snare and gritty following bass. Cold violin ostinatos and dark orchestral low strings briefly underline the icy mountain passages; blistering guitar harmonies open into a fiery emotional major-minor lift across the volcanic bridge. Brief blast-beat accents only, never a constant wall of noise; the recurring central guitar melody must remain unmistakable. Dense but articulate modern metal mix with clear pick attacks and audible drums. A dramatic multi-section final race anthem, intense from the first seconds. No vocals, growls, EDM or generic cinematic trailer music.

## Zusätzliche Musikeinsätze

| Situation | Cue | Bemerkung |
| --- | --- | --- |
| Rennstrecken (alle Schwierigkeitsgrade) | 5 Race-Master | 3–4-Minuten-Kandidaten anschließend intelligent loopen; kein 11-Runden-Audio |
| Kameraflug / Fahreraufstellung | jeweilige Race-Musik leise | bei Skip exakt an korrekten Rennzustand gehen, kein zusätzlicher Song |
| Countdown / Start | Musik ducken, Motoren/Countdown im Vordergrund | nach Grün ggf. Musik hochfahren; keine beatgenaue Synchronisation voraussetzen |
| Fallen / Sprünge / Wetterwarnungen | SFX / One-Shots | Sicherheitssignale unabhängig von Musik, nicht überdecken |
| Pitstop | Race-Musik kurz absenken | Reifenwechsel, Crew, pneumatische Tools präsent |
| Letzte Runde | final_lap nach Bedarf | fünf Skizzen nur optional; Hook-/Tonart-Konsistenz vor Einbau herstellen |
| Rennen beendet | Ergebnis-Cue / Podium | Übergang weich, Sieg-/Niederlage-SFX extra |
| Menüs / Garage / Meisterschaft | 3 UI-Cues | zurückhaltender als Rennmusik |
| Riff Rewind | kurzer Highlight-Cue | Original-Renn-SFX und Musik aus temporären Highlights abmischen |

### Final Lap: kein falsches Versprechen

Das Modell erzeugt auf einen neuen Prompt **keine garantierte Variation** des Race-Masters. Stattdessen kannst du den gewählten Master per DAW arrangieren oder mit `gaf music "<final-lap-prompt>" --cover <approved.wav> --cover-strength 0.75` testen. Stärke und Resultat müssen hörbar geprüft werden; Cover kann Melodie und Struktur verändern und ist nicht automatisch taktgenau. Einen Wechsel nur an einem musikalisch passenden Zeitpunkt durchführen, per Crossfade oder mit einer kurzen präparierten Fanfare. Wenn nicht möglich, lieber den Race-Loop unverändert lassen plus final-lap-SFX.

## Mastering, Loops und Defold-Export

1. Kandidaten mit Kopfhörern und im echten Rennmix (Motoren, Reifen, Wetter, KI, HUD) beurteilen. Keine Stimmen oder fremden erkennbaren Melodien akzeptieren.
2. Aus dem gewünschten 3–4-Minuten-Stück einen **vollständig musikalisch abgeschlossenen Loop-Ausschnitt** wählen. Auf 4/8/16/32 Takte schneiden; Tempo erst **messen**, nicht blind dem Prompt glauben.
3. Schnitt auf Nulldurchgänge und Wellenform-Verlauf prüfen. Kurzen Crossfade um den Seam nur wenn musikalisch sinnvoll; lange Hall-/Beckenausklänge können den Übergang verraten. Den Loop mind. fünfmal testhören.
4. Loudness der fünf Stücke vergleichbar abstimmen, ausreichend Headroom für die SFX lassen. Nicht aggressiv normalisieren oder limiter-zerdrücken. 48 kHz Stereo WAV als archivierten Master behalten.
5. Vorher bearbeiteten, geprüften Loop zu Ogg Vorbis konvertieren; **WAV ist Quelle, Ogg fürs Spiel**:

```bash
bash riff-racers-music-v2/prepare_defold_ogg.sh \
  /pfad/zu/approved/iron_chorus_loop.wav \
  /pfad/zum/Riff-Racers-Projekt/assets/audio/music/iron_chorus.ogg
```

6. Integration in Defold: Musikdateien als `.ogg` unter einem zentralen `assets/audio/music`-Pfad ins **Riff-Racers-Spielrepository** kopieren. Sound Components auf `music`-Gruppe, für Race-Master `Looping = true`, `Loopcount = 0`. `game.project` unter Sound die Option **Stream Enabled** aktivieren und Cache nach RAM-Test abstimmen. Die Master-WAVs, Modelle und GAF-Ausgabe gehören **nicht** in den Game-Build.
7. Einen persistenten GO `/audio_manager` mit Sound-Komponenten und `#music_controller` anlegen. Das Beispiel `music_controller_example.script` zeigt die kleinste funktionierende Struktur. Es ist **nicht** blind einsetzbar, bevor die realen Collections, Messages, Audioeinstellungen, Scene-Lifecycle und bereits vorhandene Audioimplementierung geprüft wurden.
8. Testfälle: 5 Strecken × 5 Schwierigkeitsgrade (3/5/7/9/11 Runden), Skip-Intro, doppelte Start-Events, schneller Szenenwechsel, Pause/Mute, letzte Runde, Boxenstopp, Rennabbruch, Podium, Riff Rewind, Wetter, Steam Deck. Sicherstellen, dass nicht mehrere Race-Musiken parallel laufen, das Ogg kein Klick beim Loop erzeugt und Warn-SFX verständlich bleiben.

Quelle zur Defold-Seite: https://defold.com/manuals/sound/ ; Streaming: https://defold.com/manuals/sound-streaming/

## Übergabe an Claude Code / Codex für spätere Integration

```text
Du arbeitest am bestehenden Defold-Projekt Riff Racers. Lies zuerst den tatsächlichen Projektbaum, alle aktiven Audio-/UI-/Race-/Pitstop-/Replay-Skripte, game.project sowie die aktuelle Audioarchitektur. Keine hypothetischen Dateipfade oder Eventnamen unterstellen. Nicht unbesehen bestehenden Sound-Code ersetzen.

Ziel: Integriere unsere freigegebenen, händisch geschnittenen Ogg-Vorbis-Musikloops für World 01 (Iron Chorus, Razorline Riot, Into the Cathedral, Thunderforge, Frostfire Run) und optionale UI-Cues. Gameplay, Fahrer, Strecken, KI und Assetpipeline unangetastet lassen.

Anforderungen:
- Eine zentrale, persistente MusicManager-Komponente mit stabilen Event-Schnittstellen für Menü, Startaufstellung, Countdown, Grünphase, Runde, letzte Runde, Pitstop, Ergebnisse, Siegerehrung, Meisterschaftssieg und Riff Rewind. Keine doppelten Sound-Voices bei erneutem Event.
- Race-Themes zeitunabhängig musikalisch loopen, keine Rundenlängen-Audiobänder, bei Szenewechsel nie zwei Songs versehentlich übereinander; Fades statt harter Unterbrechungen.
- Musikgruppe, Effekte, UI, Stimme/Ansagen getrennt regelbar. Musik-Ducking im Countdown, bei Warnung und im Pitstop; kritische SFX haben Priorität.
- Final-Lap-Version nur aktivieren, wenn audiotechnisch und dramaturgisch passend, andernfalls Race-Master weiterlaufen lassen und eine kurze Final-Lap-Bestätigung nutzen.
- Settings: Music Volume, SFX Volume, Mute, Persistenz, sinnvolle Defaults, sichere Kombination der Lautstärken.
- Ogg-Vorbis-Audio-Streaming verwenden, cache-/decode-/speicherarme Steam-Deck-taugliche Konfiguration; RAM/CPU und Loop-Seams messen und dokumentieren.
- Kamera-Intro muss überspringbar bleiben, Countdown nie doppelt auslösen. Bei Riff Rewind nur temporäre Highlights und nur auf expliziten Wunsch permanent speichern.
- Debug/Test: Trackwechsel, Pitstop, Wiedereinstieg, Pause, Rennabbruch, alle 5 Schwierigkeiten, volle 11-Runden-Dauer, Loop-Klicks, Timing, 12 Karts, Steam Deck-Zielauflösung.
- Dokumentiere Änderungen sowie fehlende Musikdateien, Quellpfade, Einstellungen und Tests. Falls finaler Audioasset-Ordner noch leer ist, zunächst keine Platzhalterdateien erfinden: nur Architektur/Integration vorbereiten und korrekten Importplan dokumentieren.
- Erst Ist-Zustand samt konkreten Implementierungsschritten prüfen, dann minimal-invasiv umsetzen. Keine Änderungen an GAF/ACE-Step oder anderen Repositories ohne ausdrücklichen Auftrag.
```

## Quellen / Grenzen

- `game-audio-forge/docs/PROMPTING.md` und `scripts/gaf` (öffentliche Repository-Ansicht, 08.11.2026): https://github.com/dcschmid/game-audio-forge
- ACE-Step 1.5 Inference (Caption max. 512 Zeichen; instrumentale Standardempfehlung 30–180 s): https://github.com/ace-step/ACE-Step-1.5/blob/main/docs/en/INFERENCE.md
- Defold Sound: https://defold.com/manuals/sound/
- Defold Sound Streaming: https://defold.com/manuals/sound-streaming/
- Basis-Design-Bible: hochgeladene World-01-Bible v1.3.0.
- Wir haben dieses Package **statisch validiert** (JSON, Shell-Syntax, Auswahl). Kein Zugriff auf die lokale RTX 5070 oder dein konkretes Defold-Spielprojekt: weder Langformqualität noch Integration als getestet darstellen.
