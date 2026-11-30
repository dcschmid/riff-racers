# Riff Racers Alpha — Install notes (EN public, DE internal)

The English text is for players (itch.io page and `FEEDBACK.txt`). The German text is an **internal copy** for the owner (decision E-8: the store and the game are English only). File names are those of the candidate `0.1.0-alpha.1+rc.1` and must be refreshed after the final rebuild.

## English (players)

### Downloads

| File | System | Size |
|---|---|---|
| `RiffRacers-Alpha-v0.1.0-alpha.1-beta-Linux-x86_64.zip` | Linux, 64-bit | 141 MiB |
| `RiffRacers-Alpha-v0.1.0-alpha.1-beta-Windows-x86_64.zip` | Windows, 64-bit | 135 MiB |

### Linux

1. Extract the ZIP completely (a folder `RiffRacers` appears).
2. Open a terminal in that folder and run `./riff-racers`.
3. You need working graphics drivers and an X11 or XWayland session. Ubuntu 22.04 or newer is the target. The needed libraries come with the game.

### Windows

1. Extract the ZIP completely. Do not start the game from inside the ZIP.
2. Start `RiffRacers.exe`. The file is not code-signed, so Windows may warn you.
3. You need up-to-date graphics drivers (the game uses Vulkan or OpenGL).

### Where things are stored

| | Linux | Windows |
|---|---|---|
| Saved games and settings | `~/.local/share/riff_racers/` | `%APPDATA%\riff_racers\` |
| Logs | `~/.local/state/riff_racers/startup.*/` | `log.txt` next to `RiffRacers.exe` |

Next to `preferences` the game keeps `preferences.backup` (a copy of the last good save, refreshed with every save) and, after a game update that changed the save format, `preferences.migration-backup` (your save exactly as it was before the update). The Riff Rewind highlights are separate files in the folder `riff-racers` (with a hyphen) next to it.

The game folder can be replaced with a newer build without losing your saves. Saved Riff Rewind highlights do not carry over to the next Alpha version. To start fresh, close the game and delete the save folder. To remove the game, delete its folder.

### If something is wrong with your save

- **"PROFILE PROTECTED"** (Settings, and a small notice in the main menu) means the game found a save it will not overwrite, and this session's progress is **not saved**. Your files are untouched. The notice says why:
  - *Saved by a newer game version*: you started an older build on a profile that a newer build wrote. Start the newer build again; nothing is lost.
  - *The save file is damaged. The last good copy is loaded*: Settings shows **RESTORE BACKUP**. It keeps the damaged file next to the save (`preferences.damaged-<number>`) and puts the last good copy in its place.
  - *The save could not be upgraded* / *unknown version*: close the game, keep the files, and send us `preferences` and the log (see `FEEDBACK.txt`).
- **Restoring by hand:** close the game, then copy `preferences.backup` over `preferences` (or `preferences.migration-backup`, if you want the state from before the last update). The game upgrades an older file again on the next start.
- **Starting fresh on purpose:** while the profile is protected, Settings offers **NEW PROFILE**. It asks first (the default is KEEP MY SAVE), then renames your save files to `preferences.kept-<number>` (and the copies likewise) and starts an empty profile. Nothing is deleted. To go back to the old save later, close the game and rename the `.kept-…` files back to their original names (remove the new `preferences` and `preferences.backup` first).
- The game never writes saves into its own folder, so replacing or deleting the game folder does not touch them.

### Update notice and your privacy

In the itch.io download the game asks itch.io **once at start** whether a newer version exists (itch.io's public update endpoint; a few hundred bytes). If there is one, the main menu shows a small notice with two buttons: VISIT DOWNLOAD PAGE (opens this page in your browser) and LATER. Nothing is downloaded or installed automatically. The request carries no account, no ID and no statistics; itch.io sees your IP address, as for any download. Switch it off in **Settings → Gameplay → UPDATE CHECK**: then the game never contacts the network. Offline, nothing happens and the game starts as usual. The itch.io app updates the game by itself; the notice is for people who downloaded the ZIP by hand.

### Check your download (optional)

Linux: `sha256sum RiffRacers-Alpha-…zip`. Windows (PowerShell): `Get-FileHash RiffRacers-Alpha-…zip -Algorithm SHA256`. SHA-256 of the current build (`0.1.0-alpha.1`): Linux `6f9d623feddf53a769fd4aa6dfe7b29d273da89e1dfb9887673c2c422e9ec7a3`, Windows `ab3994030c34096750b69f4fbda6d5a5699e15a070ae48a0f168935cce03ade8`. itch.io may repackage a ZIP; the files inside are what counts.

### Problems

See "If it does not start" on the page and `FEEDBACK.txt` for how to report a problem.

## Deutsch (intern)

### Downloads

Siehe Tabelle oben (Linux 141 MiB, Windows 135 MiB; Stand Kandidat `dcc468cd`, nach dem finalen Neubau erneuern).

### Linux

1. ZIP vollständig entpacken (Ordner `RiffRacers`).
2. Terminal in diesem Ordner öffnen, `./riff-racers` starten.
3. Grafiktreiber und eine X11- oder XWayland-Sitzung nötig; Ziel ist Ubuntu 22.04 oder neuer. Die Bibliotheken liegen dem Spiel bei.

### Windows

1. ZIP vollständig entpacken, nicht aus dem ZIP heraus starten.
2. `RiffRacers.exe` starten. Die Datei ist **nicht signiert** (geprüft: kein Signaturverzeichnis in der PE-Datei), Windows kann warnen.
3. Aktuelle Grafiktreiber nötig (Vulkan oder OpenGL).

### Speicherorte

Wie oben: Linux `~/.local/share/riff_racers/` und `~/.local/state/riff_racers/startup.*/`; Windows `%APPDATA%\riff_racers\` und `log.txt` neben der EXE (überschrieben bei jedem Start). Ordner ersetzen ist sicher, Riff-Rewind-Highlights gehen bei einer neuen Version verloren. Zurücksetzen: Speicherordner löschen. Entfernen: Spielordner löschen.

### Geprüft und nicht geprüft

Geprüft: Entpacken in Pfaden mit Leerzeichen, schreibgeschützter Ordner, Start, Menü, Rennen, Beenden unter Linux (ALPHA-06); Windows: Wine-Rauchtest (Start, Menü, Rennen, Beenden) und **Handtest des Inhabers auf echtem Windows (abgenommen 2026-11-30; Windows 11, AMD Radeon 780M iGPU; Testumfang nicht erfasst)**. SmartScreen-Verhalten und die Verwendung des Vulkan-Laders unter Windows sind nicht gesondert dokumentiert.
