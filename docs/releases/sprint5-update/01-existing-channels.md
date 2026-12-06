# S5U-01 — Bestehende itch.io-Kanäle

Stand: 2026-12-06 (nur Lesen: `butler status`, **kein Push**, kein Fetch, keine Dashboard-Änderung).

## 1. Projekt und Kanäle

| Feld | Wert | Herkunft |
|---|---|---|
| Projekt (öffentlich) | `brimframe/riff-racers`, Seite https://brimframe.itch.io/riff-racers | `tools/release/itch-targets.json`, `RELEASE-0.1.0-alpha.1.md` |
| Projekt (Test) | `brimframe/riff-racers-upload-test` (eigene, getrennte Seite) | `itch-targets.json` |
| Erlaubte Kanäle | genau `windows` und `linux`, ohne Version im Namen (`windows` → `windows-x86_64`, `linux` → `linux-x86_64`) | `itch-targets.json` |
| Kein Kanal für macOS | `itch-targets.json` kennt nur `windows` und `linux`; macOS-Kanäle sind **noch nicht** angelegt | `itch-targets.json` |

## 2. Live-Stand heute (`butler status brimframe/riff-racers`, nur lesend)

```
| CHANNEL |  UPLOAD   |   BUILD    |    VERSION    |
| linux   | #20973459 | ✓ #2554711 | 0.1.0-alpha.1 |
| windows | #20973427 | ✓ #2554699 | 0.1.0-alpha.1 |
```

Das ist **gleich** dem Stand im Protokoll vom 2026-11-30 (`docs/releases/alpha/RELEASE-0.1.0-alpha.1.md`): Windows Upload #20973427 / Build #2554699, Linux Upload #20973459 / Build #2554711. Beide Kanäle tragen `0.1.0-alpha.1`, beide Builds sind verarbeitet (Haken). Damit ist `brimframe/riff-racers` als Projekt jetzt vollständig bestätigt (die frühere Notiz „No channel found“ in `itch-targets.json` ist überholt; das Skript nutzt das Feld `confirmed` nur als Text).

## 3. Letzter Push (aus dem Ledger `docs/releases/alpha/artifacts/ledger/deploy-ledger.json`)

| Projekt | Version | Kanal | Manifest-SHA-256 (Anfang) | Status | Zeit (UTC) |
|---|---|---|---|---|---|
| `brimframe/riff-racers-upload-test` | `0.1.0-alpha.1+rc.1` | windows | `9729d54a…` | pushed | 2026-11-30 14:52:01 |
| `brimframe/riff-racers-upload-test` | `0.1.0-alpha.1+rc.1` | linux | `9729d54a…` | pushed | 2026-11-30 14:53:52 |
| `brimframe/riff-racers` | `0.1.0-alpha.1` | windows | `df032464…` | pushed | 2026-11-30 20:47:07 |
| `brimframe/riff-racers` | `0.1.0-alpha.1` | linux | `df032464…` | pushed | 2026-11-30 20:47:58 |

Die Befehle stehen im Protokoll `docs/releases/alpha/artifacts/final/push-public.log.txt` und in `docs/releases/alpha/itch-deploy-runbook.md` (Form: `python3 tools/release/publish_itch.py <version> beta --mode push --target public --rc-manifest FILE … --hidden`, mit `--butler ~/.local/bin/butler`). Der einzige erlaubte Pushweg ist dieses Skript; es braucht eine Freigabe und ein RC-Manifest.

## 4. Was das für das Update bedeutet

* Das Release-Update nutzt dieselben zwei Kanäle `windows` und `linux`; **sie werden nicht umbenannt, nicht gelöscht.**
* Ein Push braucht eine **neue Version** (nicht `0.1.0-alpha.1`), ein neues RC-Manifest und eine **eigene ausdrückliche Freigabe des Inhabers** (S5U-11). Nichts davon geschah in S5U-01.
* macOS: es gibt weder Kanal noch Eintrag in `itch-targets.json`; ein Kanalname (z. B. `osx-intel`/`osx-arm64`) wäre in S5U-08 festzulegen und braucht eine Änderung der Allowlist. Das ist eine Entscheidung, keine Annahme dieses Pakets.
