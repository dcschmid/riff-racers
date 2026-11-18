#!/usr/bin/env python3
"""UI sprint 2, package 19: the test matrices of the final pass, generated from status.jsonl (nothing typed by hand).

    final_matrix.py STATUS.jsonl [controller|regression|visual|all]

A step is
  PASS        its LAST status row exited 0 on a good display (the attempt number is shown when it was not the first)
  FAIL        its last row exited non-zero on a good display after the allowed attempts
  NOT TESTED  rows exist but none is a clean run (the screen was off or locked during every attempt)
  NOT RUN     no row at all (the chain did not reach it yet)
A matrix row is PASS when all its steps pass, PARTIAL when some do, FAIL when any failed, otherwise NOT TESTED / NOT RUN."""
import json
import sys
from pathlib import Path

DRIVERS = ['mika_blaze', 'kira_pulse', 'tex_rivers', 'nia_solara', 'rhythm_kaur', 'zoe_volt', 'jax_monroe', 'luca_moretti', 'leo_cruz', 'sage_chen', 'valen_koa', 'imani_reed']
TIERS = [('warm_up', 3), ('opening_act', 5), ('headliner', 7), ('encore', 9), ('legendary_set', 11)]
SIZES = ['1280x800', '1280x720', '1920x1080']


def load(path):
    rows = {}
    for line in Path(path).read_text().splitlines():
        row = json.loads(line)
        rows.setdefault(row['name'], []).append(row)
    return rows


# a probe whose exit code 0 does not prove its result: the summary line must say so (the pit-shots of the first runs of package 19 exited 0 with states=0/9 when no pit stop
# happened; the corrected probe fails then, the check stays as a second line of defence and keeps those old rows honest)
RESULT_MUST_MATCH = {'pit-shots-1280x800': 'states=9/9', 'pit-shots-rain': 'states=9/9'}


def step_status(rows, name):
    rs = rows.get(name)
    if not rs:
        return 'NOT RUN', None
    last = rs[-1]
    if last['exit'] == 0 and last['display_bad_samples'] == 0:
        if name in RESULT_MUST_MATCH and not any(RESULT_MUST_MATCH[name] in line for line in last.get('tail', [])):
            return 'FAIL', last['attempt']
        return 'PASS', last['attempt']
    if last['display_bad_samples'] == 0:
        return 'FAIL', last['attempt']
    return 'NOT TESTED', len(rs)


def cell(rows, names):
    states = [step_status(rows, n) for n in names]
    kinds = [s for s, _ in states]
    if all(k == 'PASS' for k in kinds):
        extra = [a for _, a in states if a and a > 1]
        return 'PASS' + (' (Versuch %d)' % max(extra) if extra else '')
    if any(k == 'FAIL' for k in kinds):
        return 'FAIL (%s)' % ', '.join(n for n, (k, _) in zip(names, states) if k == 'FAIL')
    if any(k == 'PASS' for k in kinds):
        return 'PARTIAL (%d von %d)' % (sum(1 for k in kinds if k == 'PASS'), len(kinds))
    if any(k == 'NOT TESTED' for k in kinds):
        return 'NOT TESTED (Anzeige gesperrt)'
    return 'NOT RUN'


def controller(rows):
    paths = [
        ('1 Start: Intro B, Titel A, Hauptmenü', ['menu-gamepad-smoke'], '`menu-gamepad-smoke`'),
        ('2 Meisterschaft: Hub, Fortsetzen, Tabelle, Karriere', ['championship-ui-pad'], '`championship-ui-smoke --device gamepad`'),
        ('3 Fahrer: 4×3-Wahl, Vorschau, Zurück', ['championship-ui-pad', 'driver-select-pad'], '`championship-ui-smoke`, `driver-select-smoke pad`'),
        ('4 Schwierigkeitsgrad: fünf Stufen', ['championship-ui-pad', 'track-select-pad'], '`championship-ui-smoke`, `track-select-smoke pad`'),
        ('5 Strecke: Welt, Strecke, gesperrte Strecke', ['track-select-pad', 'menu-gamepad-smoke'], '`track-select-smoke pad`, `menu-gamepad-smoke`'),
        ('6 Rennen: Vorrennansicht, Reifenwahl, Start, Fahren', ['pre-race-pad', 'menu-gamepad-smoke'], '`pre-race-view-smoke pad-rain`, `menu-gamepad-smoke`'),
        ('7 Pause und Einstellungen', ['menu-gamepad-smoke', 'settings-gamepad-smoke', 'intro-pause-pad-I', 'intro-pause-pad-C', 'intro-pause-pad-P'], '`menu-gamepad-smoke`, `settings-gamepad-smoke`, `intro-pause-smoke --devices pad`'),
        ('8 Ergebnisse (Rennen, Zwischenwertung)', ['show-input-pad', 'results-pad'], '`show-input --device gamepad`, `results-standings-smoke pad-win`'),
        ('9 Riff Rewind: Angebot, Wiedergabe, Speichern, Bibliothek', ['rewind-pad'], '`rewind-access-smoke pad` (echtes Rennen)'),
        ('10 Demo-Abschluss: Finale, Rückblick, Trophäe', ['demo-finale-pad', 'champ-overview-pad'], '`demo-finale-smoke pad`, `championship-overview-smoke pad`'),
        ('11 Credits', ['menu-gamepad-smoke'], '`menu-gamepad-smoke` (Bumper, Liste, Leser, B)'),
        ('12 Beenden (QUIT fragt zuerst; NO / B behalten; JA beendet mit Exit 0)', ['menu-gamepad-smoke'], '`menu-gamepad-smoke` (neu in Paket 19)'),
        ('13 Boxenstopp-Bedienung mit dem Pad', ['pit-gamepad-probe'], '`pit-gamepad-probe`'),
        ('14 Fokusmodell: Wiederholung, Doppeltipp, Dialogrückkehr', ['focus-gamepad-smoke'], '`focus-gamepad-smoke` (39 Fälle)'),
    ]
    print('| Weg (nur Controller) | Probe | Ergebnis |')
    print('|---|---|---|')
    for label, names, probe in paths:
        print('| %s | %s | **%s** |' % (label, probe, cell(rows, names)))


def regression(rows):
    print('| Matrix | Nachweis | Ergebnis |')
    print('|---|---|---|')
    print('| 12 Fahrer: Fakten, eigenes Rig, Kart im Bild (alle 12 Karten) | `driver-select-smoke browse` | **%s** |' % cell(rows, ['driver-select-browse']))
    for d in DRIVERS:
        print('| Fahrer `%s`: Karte → Serie starten → Rennen trägt genau diesen Fahrer | `driver-select-smoke commit-%s` | **%s** |' % (d, d, cell(rows, ['driver-commit-' + d])))
    print('| 5 Strecken: Name, Zustand, Vorschau, Sperrhinweis (neu / gemischt / perfekt) | `track-select-smoke walk-*` | **%s** |' % cell(rows, ['track-select-walk']))
    for t, laps in TIERS:
        print('| Schwierigkeit `%s` (%d Runden): Auswahl → echtes Rennen läuft %d Runden | `track-select-smoke commit-%s` | **%s** |' % (t, laps, laps, t, cell(rows, ['track-select-commit-' + t])))
        print('| Schwierigkeit `%s`: echtes 12-Fahrer-Rennen der KI, volle Runden | `foundation-smoke --difficulties %s` | **%s** |' % (t, t, cell(rows, ['foundation-' + t])))
    print('| Gameplay-Rauchlauf (fünf Fahrer, Bullet, drei Runden) | `smoke` | **%s** |' % cell(rows, ['smoke']))
    print('| Tastatur: Start, Beschleunigung, Drift, Pause, Recovery, Restart | `input-smoke` | **%s** |' % cell(rows, ['input-smoke']))
    print('| Boxen-UI (Pad) | `pit-gamepad-probe` | **%s** |' % cell(rows, ['pit-gamepad-probe']))
    print('| Rivalen / Ergebnisse / Zwischenwertung | `results-standings-smoke` (7 Gruppen) | **%s** |' % cell(rows, ['results-' + n for n in ('finish', 'finish-dnf', 'quick', 'tables', 'mash', 'back-path', 'pad')]))
    print('| Speichern: beschädigter / alter / teilweiser Stand, Neustart | `settings-save-smoke` | **%s** |' % cell(rows, ['settings-save-smoke']))
    print('| Replay (Riff Rewind): Angebot, Schutz, Wiedergabe, Bibliothek, Folgerennen | `rewind-access-smoke` (9 Fälle) | **%s** |' % cell(rows, ['rewind-' + c for c in ('empty', 'offer', 'pad', 'keys', 'mash-enter', 'mash-esc', 'mouse', 'library', 'followup')]))
    print('| Meisterschaft: Hub-Zustände, Fortsetzen, verweigerte Serien, Finale | `championship-overview-smoke` (7 Gruppen) | **%s** |' % cell(rows, ['champ-overview-' + n for n in ('hubs', 'hubs-refused', 'flow', 'blocked', 'confirm', 'pad', 'mouse')]))
    print('| Demo-Abschluss (Rückblick, Titel verloren, echte gespeicherte Serie) | `demo-finale-smoke` (7 Fälle) | **%s** |' % cell(rows, ['demo-finale-' + c for c in ('recap', 'recap-calm', 'recap-lost', 'skip', 'pad', 'mouse', 'series')]))
    print('| Vorrennansicht, Wetterprognose, Reifenwahl | `pre-race-view-smoke` (4 Gruppen) | **%s** |' % cell(rows, ['pre-race-' + n for n in ('grid', 'steer', 'flow', 'auto-enter-click')]))
    print('| Rennintro, Countdown, Pause | `intro-pause-smoke --devices pad` | **%s** |' % cell(rows, ['intro-pause-pad-I', 'intro-pause-pad-C', 'intro-pause-pad-P']))
    print('| Reduktionsoptionen (Intro-Blitz, Credits-Gleiten, Logo) | `calm-smoke` | **%s** |' % cell(rows, ['calm-smoke']))
    print('| Einstellungen (Tastatur, Persistenz nach Neustart, Reset) | `settings-smoke` | **%s** |' % cell(rows, ['settings-smoke']))
    print('| Echter Zieleinlauf eines Zwölferfeldes bis zu den Ergebnissen | `menu-finish-smoke` | **%s** |' % cell(rows, ['menu-finish-smoke']))


def visual(rows):
    probes = [('Titel (Intro, Titel)', 'title-shots'), ('Hauptmenü', 'menu-shots'), ('Welt-/Streckenwahl', 'select-shots'), ('Schwierigkeit, Driving Assists', 'setup-shots'),
              ('Pause, Dialoge, Controls, Credits, Einstellungen', 'shell-shots'), ('Ergebnisse', 'results-shots'), ('Renn-HUD (live, Szenarien)', 'hud'),
              ('Co-op-Lobby', 'coop-shots'), ('Designsystem-Blatt', 'ui-kit-shots'), ('Meisterschaft, Podium, Zeremonie (`show-review`)', 'show-review'),
              ('Rennintro / Countdown (Bilder)', 'intro-pause-shots')]
    print('| Bildschirm | 1280×800 | 1280×720 | 1920×1080 (Desktop) |')
    print('|---|---|---|---|')
    for label, probe in probes:
        names = lambda s: ['hud-live-%s' % s, 'hud-preview-%s' % s] if probe == 'hud' else ['%s-%s' % (probe, s)]
        print('| %s | %s |' % (label, ' | '.join('**%s**' % cell(rows, names(s)) for s in SIZES)))
    print('| Boxen-Assistent (`pit-shots`, Standardziehung der korrigierten Probe: Regen, Seed 731) | **%s** | – | – |' % cell(rows, ['pit-shots-1280x800']))
    print('| Boxen-Assistent (`pit-shots`, Regen und Seed per `RIFF_PIT_SHOTS_CONFIG` festgelegt, Lauf vor der Korrektur) | **%s** | – | – |' % cell(rows, ['pit-shots-rain']))
    print('| Layoutaudit: 22 Fälle (Menüs, Dialoge, Ergebnisse, 11 HUD-Fälle; 42 Zustände), `layout-shots --strict` | %s |' % ' | '.join('**%s**' % cell(rows, ['layout-%s-%s' % (s, g) for g in ('g1', 'g2', 'g3')]) for s in SIZES))


def screens(rows):
    """The screen matrix of the final report: screen x packages x function / controller x layout (three sizes) x pictures (three sizes)."""
    lay = lambda g: ['layout-%s-%s' % (s, g) for s in SIZES]
    pic = lambda probe: ['%s-%s' % (probe, s) for s in SIZES]
    hudpic = ['hud-%s-%s' % (k, s) for k in ('live', 'preview') for s in SIZES]
    R = ['rewind-' + c for c in ('empty', 'offer', 'pad', 'keys', 'mash-enter', 'mash-esc', 'mouse', 'library', 'followup')]
    D = ['demo-finale-' + c for c in ('recap', 'recap-calm', 'recap-lost', 'skip', 'pad', 'mouse', 'series')]
    C = ['champ-overview-' + n for n in ('hubs', 'hubs-refused', 'flow', 'blocked', 'confirm', 'pad', 'mouse')]
    RS = ['results-' + n for n in ('finish', 'finish-dnf', 'quick', 'tables', 'mash', 'back-path', 'pad')]
    PR = ['pre-race-' + n for n in ('grid', 'steer', 'flow', 'auto-enter-click', 'pad')]
    IP = ['intro-pause-pad-I', 'intro-pause-pad-C', 'intro-pause-pad-P']
    table = [
        ('Intro (Eröffnung)', '17', ['menu-gamepad-smoke', 'calm-smoke'], None, pic('title-shots')),
        ('Titel', '02, 17', ['menu-gamepad-smoke'], None, pic('title-shots')),
        ('Hauptmenü, QUIT-Frage', '04', ['menu-gamepad-smoke'], lay('g1'), pic('menu-shots')),
        ('Fahrerwahl, Kart-Vorschau (12 Fahrer)', '05', ['driver-select-browse', 'driver-select-pad', 'driver-select-mouse', 'driver-select-leak', 'driver-select-finale'] + ['driver-commit-' + d for d in DRIVERS], None, None),
        ('Streckenwahl (5 Strecken)', '06', ['track-select-walk', 'track-select-levels-mouse', 'track-select-pad'], lay('g1'), pic('select-shots')),
        ('Schwierigkeit (5 Stufen)', '06', ['track-select-commit-' + t for t, _ in TIERS], lay('g1'), pic('setup-shots')),
        ('Driving Assists', '03', ['assists-smoke'], lay('g1'), pic('setup-shots')),
        ('Vorrennansicht, Wetter, Reifenwahl', '07', PR, lay('g3'), hudpic),
        ('Meisterschaft (Hub, Fortsetzen, Tabelle, Karriere, Zeremonie)', '08', C + ['championship-ui-pad', 'championship-ui-kbd', 'championship-smoke'], None, pic('show-review')),
        ('Renn-HUD (Kern)', '09', [], lay('g3'), hudpic),
        ('Taktisches HUD (Boxen, Reifen, Warnungen)', '10', ['pit-gamepad-probe', 'pit-probe', 'pit-shots-rain'], lay('g3'), hudpic),
        ('Rennintro, Countdown, Pause', '11', IP + ['intro-pause-kbd-I', 'intro-pause-kbd-C', 'intro-pause-kbd-P', 'intro-lifecycle-smoke'], lay('g2'), pic('intro-pause-shots')),
        ('Ergebnisse, Zwischenwertung', '12', RS + ['show-input-pad'], lay('g2'), pic('results-shots')),
        ('Foto-Finish, Siegerehrung', '13', ['finish-call-smoke'], None, pic('show-review')),
        ('Riff Rewind (Angebot, Wiedergabe, Bibliothek)', '14', R, None, None),
        ('Demo-Finale (Rückblick, Trophäe, gespeicherte Serie)', '15', D, None, None),
        ('Einstellungen, Speichern', '16', ['settings-smoke', 'settings-gamepad-smoke', 'settings-save-smoke'], lay('g1'), pic('shell-shots')),
        ('Credits, Lizenzleser', '17', ['menu-gamepad-smoke'], lay('g1'), pic('shell-shots')),
        ('Dialoge (Bestätigungen, Tausch, Reset)', '16, 17', ['menu-gamepad-smoke', 'settings-gamepad-smoke'], lay('g2'), pic('shell-shots')),
        ('Hilfeseite (Controls)', '01, 03', [], lay('g1'), pic('shell-shots')),
        ('Co-op (Lobby, Auswahl, HUD)', '–', ['coop-smoke'], None, pic('coop-shots')),
        ('Menü-Reise Tastatur und Zeiger (Menüs, Fokus, QUIT)', '04', ['menu-smoke', 'menu-entry-smoke'], None, None),
        ('Echter Zwölfer-Zieleinlauf bis zu den Ergebnissen', '12', ['menu-finish-smoke'], None, None),
    ]
    print('| Bildschirm | Pakete | Funktion / Controller | Layoutaudit (3 Größen) | Bilder (3 Größen) | Gesamt |')
    print('|---|---|---|---|---|---|')
    for label, pkgs, fn, lay_steps, pics in table:
        cells = [cell(rows, fn) if fn else '–', cell(rows, lay_steps) if lay_steps else '–', cell(rows, pics) if pics else '–']
        used = [c for c in cells if c != '–']
        if not used:
            total = 'NOT TESTED'
        elif all(c.startswith('PASS') for c in used):
            total = 'PASS'
        elif any(c.startswith('FAIL') for c in used):
            total = 'FAIL'
        elif any(c.startswith('PASS') or c.startswith('PARTIAL') for c in used):
            total = 'PARTIAL'
        else:
            total = 'NOT RUN'
        print('| %s | %s | %s | %s | %s | **%s** |' % (label, pkgs, cells[0], cells[1], cells[2], total))


if __name__ == '__main__':
    rows = load(sys.argv[1])
    which = sys.argv[2] if len(sys.argv) > 2 else 'all'
    for name, fn in (('controller', controller), ('regression', regression), ('visual', visual), ('screens', screens)):
        if which in (name, 'all'):
            if which == 'all':
                print('\n### %s\n' % name)
            fn(rows)
