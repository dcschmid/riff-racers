#!/usr/bin/env python3
"""Reproducible audio inventory (Sprint 4, S4-02). Read-only: writes only into --out.

Every audio file of the repository (tracked, plus ignored/untracked files below assets/audio) gets one CSV row:
what the file is (format, loudness, peak), where it is used (voice components, registry ids, music cues, code),
where it comes from (licence, source, generator) and what protects it. The registry, the manifests and the
code are READ; nothing is generated from them that the build would consume.

    python3 tools/audio_pipeline/inventory.py                       # writes docs/engineering/audio-sprint-4/
    python3 tools/audio_pipeline/inventory.py --out /tmp/x --jobs 2

The numbers are measured here (ffprobe + ffmpeg ebur128/astats, decoded from the file); manifests are only
compared against them. A second run on an unchanged tree writes byte-identical files.
"""
import argparse, collections, concurrent.futures, csv, hashlib, json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import buses  # noqa: E402  (S4-33: bus -> mixer group)

ROOT = Path(__file__).resolve().parents[2]            # --root overrides it (the test builds a small repository)
AUDIO_EXT = {'.ogg', '.wav', '.mp3', '.flac', '.opus', '.m4a', '.aif', '.aiff'}
ARCHIVE_EXT = {'.zip'}                       # packed source archives below assets/audio/source (listed, not decoded)
DYNAMIC_MIN_PREFIX = 5                       # "drift_charge_" counts as a dynamic id prefix, "a_" does not
COLUMNS = ['path', 'tracked', 'role', 'size_bytes', 'sha256', 'container', 'codec', 'sample_rate_hz', 'channels',
           'duration_s', 'bitrate_kbps', 'integrated_lufs', 'loudness_range_lu', 'true_peak_dbtp', 'sample_peak_dbfs',
           'decode_ok', 'decode_notes', 'loop', 'used_as', 'registry_ids', 'categories', 'banks', 'music_cues',
           'direct_components', 'creator_pack', 'source_ref', 'license', 'generator', 'review_status', 'protection',
           'finding_ids']
USAGE_COLUMNS = ['sound_id', 'category', 'bank', 'loop', 'priority', 'max_voices', 'asset', 'variants', 'ogg_exists',
                 'wav_exists', 'components', 'static_refs', 'dynamic_prefix_refs', 'test_refs', 'status']


MUSIC_COLUMNS = ['cue', 'bank', 'asset', 'master', 'loop', 'duration_s', 'region_s', 'sha256', 'assigned_to', 'review_status', 'notes']


def git(*args):
    return subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, text=True, check=True).stdout


def m_tracked(files, rel):
    return files.get(rel) == 'tracked'


def zsplit(text):
    return [p for p in text.split('\0') if p]


def read_json(rel):
    p = ROOT / rel
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def stem(path):
    return str(Path(path).with_suffix(''))


# --------------------------------------------------------------------------------------------------- file discovery
def discover():
    tracked = zsplit(git('ls-files', '-z'))
    files, missing = {}, []
    for p in tracked:
        ext = Path(p).suffix.lower()
        if ext in AUDIO_EXT or (ext in ARCHIVE_EXT and p.startswith('assets/audio/source/')):
            if (ROOT / p).is_file():
                files[p] = 'tracked'
            else:
                missing.append(p)
    for flag, label in ((('--others', '--ignored', '--exclude-standard'), 'ignored'), (('--others', '--exclude-standard'), 'untracked')):
        for p in zsplit(git('ls-files', '-z', *flag, '--', 'assets/audio')):
            ext = Path(p).suffix.lower()
            if (ext in AUDIO_EXT or ext in ARCHIVE_EXT) and (ROOT / p).is_file():
                files.setdefault(p, label)
    return tracked, files, missing


# --------------------------------------------------------------------------------------------------- measurement
def measure(rel):
    path = ROOT / rel
    out = {'size_bytes': path.stat().st_size, 'sha256': sha256(path)}
    if path.suffix.lower() in ARCHIVE_EXT:
        out.update(container='zip', codec='archive', decode_ok='n/a', decode_notes='packed source archive, not decoded')
        return out
    probe = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                            'stream=codec_name,sample_rate,channels,bit_rate,duration:format=format_name,duration,bit_rate',
                            '-of', 'json', str(path)], capture_output=True, text=True)
    try:
        info = json.loads(probe.stdout)
        stream = (info.get('streams') or [{}])[0]
        fmt = info.get('format', {})
    except ValueError:
        stream, fmt = {}, {}
    duration = stream.get('duration') or fmt.get('duration')
    bitrate = stream.get('bit_rate') or fmt.get('bit_rate')
    out.update(container=fmt.get('format_name', ''), codec=stream.get('codec_name', ''),
               sample_rate_hz=int(stream['sample_rate']) if stream.get('sample_rate') else '',
               channels=stream.get('channels', ''), duration_s=round(float(duration), 3) if duration else '',
               bitrate_kbps=round(int(bitrate) / 1000) if bitrate else '')
    ff = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-i', str(path), '-af',
                         'ebur128=peak=true:framelog=quiet,astats=metadata=0', '-f', 'null', '-'],
                        capture_output=True, text=True)
    text = ff.stderr
    m = re.search(r'Integrated loudness:\s*\n\s*I:\s*(-?[\d.]+|-inf) LUFS', text)
    lufs = float(m.group(1)) if m and m.group(1) != '-inf' else None
    short = out['duration_s'] != '' and out['duration_s'] < 0.4        # ebur128 needs one 400 ms block
    out['integrated_lufs'] = '' if lufs is None or short or lufs <= -69.9 else round(lufs, 1)
    m = re.search(r'Loudness range:\s*\n\s*LRA:\s*([\d.]+) LU', text)
    out['loudness_range_lu'] = '' if not m or short else round(float(m.group(1)), 1)
    m = re.search(r'True peak:\s*\n\s*Peak:\s*(-?[\d.]+|-inf) dBFS', text)
    out['true_peak_dbtp'] = round(float(m.group(1)), 2) if m and m.group(1) != '-inf' else ''
    tail = text.split('Overall', 1)[-1]
    m = re.search(r'Peak level dB:\s*(-?[\d.]+|-inf)', tail)
    out['sample_peak_dbfs'] = round(float(m.group(1)), 2) if m and m.group(1) != '-inf' else ''
    notes = [line.strip() for line in text.splitlines()
             if re.search(r'(?i)error|invalid|corrupt|missing|failed|discard|truncat|estimat', line) and not line.startswith('[Parsed_')]
    out['decode_ok'] = 'yes' if ff.returncode == 0 and not any(re.search(r'(?i)error|invalid data|corrupt|failed', n) for n in notes) else 'NO'
    out['decode_notes'] = ' | '.join(sorted(set(notes)))[:160]
    return out


# --------------------------------------------------------------------------------------------------- references
def parse_sound(rel):
    values = {}
    for line in (ROOT / rel).read_text(encoding='utf-8').splitlines():
        m = re.match(r'\s*(\w+):\s*(.+?)\s*$', line)
        if m:
            values[m.group(1)] = m.group(2).strip('"')
    return values


def load_references(tracked):
    ref = {'sounds': {}, 'bank_components': collections.defaultdict(dict), 'attached': collections.defaultdict(set)}
    sound_files = [p for p in tracked if p.endswith('.sound')]
    for p in sound_files:
        ref['sounds'][p] = parse_sound(p)
    banks_path = ROOT / 'game/content/audio/banks.lua'
    banks_lua = banks_path.read_text(encoding='utf-8') if banks_path.exists() else ''
    for bank, body in re.findall(r'\["([^"]+)"\]=\{([^{}]*)\}', banks_lua):
        for comp, sound_path in re.findall(r'\["([^"]+)"\]="([^"]+)"', body):
            ref['bank_components'][bank][comp] = sound_path
    text_files = [p for p in tracked if p.endswith(('.collection', '.go', '.collectionfactory', '.factory'))]
    for p in text_files:
        for s in re.findall(r'/((?:game|assets)/[A-Za-z0-9_./\-]+?\.sound)', (ROOT / p).read_text(encoding='utf-8', errors='replace')):
            ref['attached'][s].add(p)
    return ref


def audio_of_sound(sound):
    value = sound.get('sound', '')
    return value.lstrip('/')


def code_references(tracked, ids):
    """Static references of registry ids: quoted literals and dynamic prefixes ("drift_charge_"..tier)."""
    skip = {'game/content/audio/sounds.json', 'game/content/audio/sounds.lua', 'game/content/audio/banks.lua',
            'game/content/audio/music.json', 'game/content/audio/music.lua'}
    literal = re.compile(r'["\']([A-Za-z][A-Za-z0-9_]*)["\']')
    prefix = re.compile(r'["\']([a-z][a-z0-9_]*_)["\']\s*\.\.')
    code, tests, prefixes = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)
    ids = set(ids)
    for p in tracked:
        in_game = p.startswith('game/') and p.endswith(('.lua', '.script', '.gui_script', '.json')) and p not in skip
        in_tests = p.startswith('tests/') and p.endswith(('.lua', '.py'))
        if not (in_game or in_tests):
            continue
        text = (ROOT / p).read_text(encoding='utf-8', errors='replace')
        bucket = code if in_game else tests
        for word in set(literal.findall(text)):
            if word in ids:
                bucket[word].add(p)
        if in_game:
            for pre in set(prefix.findall(text)):
                if len(pre) >= DYNAMIC_MIN_PREFIX:
                    for sid in ids:
                        if sid.startswith(pre):
                            prefixes[sid].add(f'{p}:"{pre}"')
    return code, tests, prefixes


def parse_provenance():
    """assets/audio/licenses/AUDIO_ASSETS.md: one section per source, with the runtime outputs derived from it."""
    path = ROOT / 'assets/audio/licenses/AUDIO_ASSETS.md'
    text = path.read_text(encoding='utf-8') if path.exists() else ''
    by_stem = collections.defaultdict(list)
    for section in re.split(r'\n## ', text)[1:]:
        title = section.splitlines()[0].strip()
        fields = dict(re.findall(r'^(Creator|Source|License|Obtained file):\s*(.+)$', section, re.M))
        for out_path in re.findall(r'^- (\S+?)(?: \(processed WAV preserved: \S+\))?$', section, re.M):
            by_stem[stem(out_path)].append({'title': title, **fields})
    return by_stem


# --------------------------------------------------------------------------------------------------- main
def main():
    global ROOT
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('--root', default=str(ROOT), help='repository root (default: this repository)')
    ap.add_argument('--out', help='output directory (default: <root>/docs/engineering/audio-sprint-4)')
    ap.add_argument('--jobs', type=int, default=4)
    args = ap.parse_args()
    ROOT = Path(args.root).resolve()
    out_dir = Path(args.out) if args.out else ROOT / 'docs/engineering/audio-sprint-4'
    out_dir.mkdir(parents=True, exist_ok=True)
    findings = []
    missing_sources = collections.defaultdict(list)

    def finding(kind, severity, subject, evidence):
        fid = f'F-{len(findings) + 1:03d}'
        findings.append({'id': fid, 'kind': kind, 'severity': severity, 'subject': subject, 'evidence': evidence})
        return fid

    tracked, files, missing_tracked = discover()
    for p in missing_tracked:
        finding('tracked_file_missing', 'fail', p, 'tracked in Git but not on disk (deleted in the working tree?)')
    local_only = sorted(p for p, state in files.items() if state != 'tracked')
    if local_only:
        finding('local_only_file', 'info', f'{len(local_only)} files', 'present on disk but not in Git (' + ', '.join(sorted({files[p] for p in local_only})) + '): ' + ', '.join(local_only))
    ref = load_references(tracked)
    sounds_json = read_json('game/content/audio/sounds.json') or {}
    music_json = read_json('game/content/audio/music.json') or {}
    manifest = read_json('assets/audio/processed/manifest.json') or {}
    vorbis = read_json('assets/audio/processed/vorbis-manifest.json') or {}
    music_manifest = read_json('assets/audio/processed/music/manifest.json') or {}
    licenses = read_json('assets/licenses/registry.json') or {}
    prepared = read_json('docs/audio-production/prepared.json') or {}
    takes = read_json('docs/audio-production/takes.json') or {}
    gaf_env = read_json('docs/audio-production/environment.json') or {}
    recipes = {stem(r['output']): r for r in (read_json('assets/audio/recipes.json') or [])}
    provenance = parse_provenance()
    packs_by_id = {e.get('id'): e for e in licenses.get('packs', [])}
    local_output = {}
    for e in licenses.get('local_assets', []):
        for token in re.split(r',\s*', e.get('output', '')):
            if token.strip():
                local_output[stem(token.strip())] = e

    # ---- measure every file (decoded from the file itself)
    paths = sorted(files)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        measured = dict(zip(paths, pool.map(measure, paths)))

    # ---- voice components: .sound -> audio file, banks, collections
    bank_sounds = {sp for comps in ref['bank_components'].values() for sp in comps.values()}
    comp_of_audio = collections.defaultdict(list)             # audio path -> [(sound file, props)]
    for sp, props in ref['sounds'].items():
        a = audio_of_sound(props)
        if a:
            comp_of_audio[a].append((sp, props))
    bank_of_sound = {}
    for bank, comps in ref['bank_components'].items():
        for comp, sp in comps.items():
            bank_of_sound[sp] = bank
    for sp in sorted(ref['sounds']):
        a = audio_of_sound(ref['sounds'][sp])
        if a and not (ROOT / a).is_file():
            finding('broken_link', 'fail', sp, f'.sound points to {a}, which does not exist')
        in_collection, in_table = sp in ref['attached'], sp in bank_of_sound
        if not in_collection and not in_table:
            finding('unattached_component', 'warn', sp, 'no collection, game object or bank table references this .sound file')
        elif in_collection != in_table and sp.startswith('game/content/audio/banks/'):
            finding('bank_table_mismatch', 'warn', sp, f'bank component is {"in a collection but not in banks.lua" if in_collection else "in banks.lua but in no collection"}')
    for bank, comps in sorted(ref['bank_components'].items()):
        for comp, sp in sorted(comps.items()):
            if sp not in ref['sounds']:
                finding('broken_link', 'fail', f'banks.lua:{bank}/{comp}', f'bank table points to {sp}, which is not a tracked .sound file')

    # ---- registry (sounds.json) and music cues
    registry_of_audio = collections.defaultdict(set)         # normalised stem -> sound ids
    for sid, d in sounds_json.items():
        for asset in [d['asset'], *d.get('variants', [])]:
            registry_of_audio[stem(asset.lstrip('/'))].add(sid)
    cues_of_audio = collections.defaultdict(set)
    for cid, cue in music_json.get('cues', {}).items():
        cues_of_audio[stem(cue['asset'].lstrip('/'))].add(cid)
        if not (ROOT / cue['asset'].lstrip('/')).is_file():
            finding('broken_link', 'fail', f'music.json:cues/{cid}', f'cue asset {cue["asset"]} does not exist')
    for sid, d in sorted(sounds_json.items()):
        for asset in [d['asset'], *d.get('variants', [])]:
            wav = asset.lstrip('/')
            ogg = str(Path(wav).with_suffix('.ogg'))
            if not (ROOT / ogg).is_file():
                finding('broken_link', 'fail', f'sounds.json:{sid}', f'runtime Ogg {ogg} does not exist')
        comps = ref['bank_components'].get(d['bank'], {})
        for comp in [c for c in comps if c.startswith(f'a_{sid}_')]:
            props = ref['sounds'].get(comps[comp], {})
            if props and (props.get('looping') == '1') != bool(d['loop']):
                finding('loop_mismatch', 'fail', f'{sid}/{comp}', f'registry loop={d["loop"]} but .sound looping={props.get("looping")}')
            # S4-33: the mixer group follows the registry's bus (buses.py); a registry without buses (a test's) keeps its category as the group
            expected_group = buses.BUSES[d['bus']][0] if d.get('bus') in buses.BUSES else d['category']
            if props and props.get('group') != expected_group:
                finding('group_mismatch', 'fail', f'{sid}/{comp}', f'registry group={expected_group} (bus {d.get("bus")}, category {d["category"]}) but .sound group={props.get("group")}')
    for cid, cue in music_json.get('cues', {}).items():
        for sp in ref['bank_components'].get(cue['bank'], {}).values():
            props = ref['sounds'].get(sp, {})
            if cid in sp and props and (props.get('looping') == '1') != bool(cue['loop']):
                finding('loop_mismatch', 'fail', cid, f'music cue loop={cue["loop"]} but .sound looping={props.get("looping")}')

    code, tests, prefixes = code_references(tracked, sounds_json)

    # ---- manifests and registries against the measured files
    for wav, m in manifest.items():
        p = ROOT / wav
        if not p.is_file():
            finding('broken_link', 'fail', f'processed/manifest.json:{wav}', 'manifest entry without file')
            continue
        got = measured.get(wav)
        if got and got['sha256'] != m.get('sha256'):
            finding('hash_drift', 'fail', wav, f'sha256 differs from assets/audio/processed/manifest.json (file {got["sha256"][:12]}, manifest {m.get("sha256", "")[:12]})')
        if got and got['duration_s'] != '' and abs(got['duration_s'] - m.get('duration', 0)) > 0.02:
            finding('duration_drift', 'warn', wav, f'measured {got["duration_s"]} s, manifest {m.get("duration")} s')
        # PCM masters only: for Ogg-only entries the manifest value is the target level, and a lossy decode is expected to move it by up to ~0.6 dB
        if wav.endswith('.wav') and got and got['sample_peak_dbfs'] != '' and 'peak_db' in m and abs(got['sample_peak_dbfs'] - m['peak_db']) > 0.15:
            finding('peak_drift', 'warn', wav, f'measured sample peak {got["sample_peak_dbfs"]} dBFS, manifest {round(m["peak_db"], 2)} dBFS')
    for wav, v in vorbis.items():
        ogg, got_ogg, got_wav = v['output'], measured.get(v['output']), measured.get(wav)
        if not got_ogg:
            finding('broken_link', 'fail', f'vorbis-manifest.json:{wav}', f'manifest output {ogg} missing')
            continue
        if got_ogg['sha256'] != v.get('sha256'):
            finding('hash_drift', 'fail', ogg, 'sha256 differs from assets/audio/processed/vorbis-manifest.json')
        if got_wav and got_wav['sha256'] != v.get('source_sha256'):
            finding('hash_drift', 'fail', wav, 'WAV sha256 differs from the source_sha256 the Ogg was built from (Ogg is stale)')
    for ogg, m in music_manifest.items():
        got = measured.get(ogg)
        if not got:
            finding('broken_link', 'fail', f'music/manifest.json:{ogg}', 'manifest entry without file')
            continue
        if got['sha256'] != m.get('sha256'):
            finding('hash_drift', 'fail', ogg, 'sha256 differs from assets/audio/processed/music/manifest.json')
        src = measured.get(m.get('source', ''))
        if src is None:
            missing_sources[m.get('source', '')].append(f'music/manifest.json:{ogg}')
        elif src['sha256'] != m.get('source_sha256'):
            finding('hash_drift', 'fail', m['source'], 'source master sha256 differs from music/manifest.json source_sha256')
    for entry in [*licenses.get('packs', []), *licenses.get('local_assets', [])]:
        src = entry.get('source', '')
        if not src.startswith('assets/audio/'):
            continue
        got = measured.get(src)
        if got is None:
            missing_sources[src].append(f'licenses/registry.json:{entry.get("id")}')
        elif entry.get('sha256') and got['sha256'] != entry['sha256']:
            finding('hash_drift', 'fail', src, f'sha256 differs from assets/licenses/registry.json entry {entry.get("id")}')
    registry_licence = {e.get('source'): e for e in [*licenses.get('packs', []), *licenses.get('local_assets', [])]}
    for mid, master in music_json.get('masters', {}).items():
        src = master.get('source', '')
        if src and src not in measured and not (ROOT / src).is_file():
            missing_sources[src].append(f'music.json:masters/{mid}({master.get("review_status")})')
    for src, who in sorted(missing_sources.items()):
        ignored = subprocess.run(['git', '-C', str(ROOT), 'check-ignore', '-q', src]).returncode == 0
        finding('source_missing', 'warn', src, 'registered but not on disk' + (' (path is git-ignored: no copy in the repository)' if ignored else '') + '; named by ' + ', '.join(who))

    # ---- one row per file
    ogg_runtime = {a for a in comp_of_audio}
    rows, rows_by_path = [], {}
    sha_groups = collections.defaultdict(list)
    for rel in paths:
        sha_groups[measured[rel]['sha256']].append(rel)
    for rel in paths:
        m = measured[rel]
        stem_key = stem(rel)
        regs = sorted(registry_of_audio.get(stem_key, ()))
        cues = sorted(cues_of_audio.get(stem_key, ()))
        comps = comp_of_audio.get(rel, [])
        direct = sorted(sp for sp, _ in comps if sp not in bank_sounds)
        banks = sorted({d['bank'] for d in (sounds_json[r] for r in regs)} | {music_json['cues'][c]['bank'] for c in cues})
        cats = sorted({sounds_json[r]['category'] for r in regs} | ({'music'} if cues else set()))
        loop = ''
        if regs:
            loop = 'yes' if any(sounds_json[r]['loop'] for r in regs) else 'no'
        elif cues:
            loop = 'yes' if any(music_json['cues'][c]['loop'] for c in cues) else 'no'
        elif comps:
            loop = 'yes' if any(p.get('looping') == '1' for _, p in comps) else 'no'
        suffix = Path(rel).suffix.lower()
        # role
        if rel.startswith('docs/'):
            role = 'doc_evidence'
        elif rel.startswith('assets/audio/source/gaf/'):
            role = 'source_generated'
        elif rel.startswith('assets/audio/source/'):
            role = 'source_external'
        elif comps:
            role = 'runtime_music' if any(p.get('group') == 'music' for _, p in comps) else 'runtime'
        elif suffix == '.wav' and str(Path(rel).with_suffix('.ogg')) in ogg_runtime:
            role = 'master_preserved'
        else:
            role = 'unreferenced'
        if role == 'unreferenced':
            log = [line for line in git('log', '--format=%h %ad', '--date=short', '--', rel).splitlines() if line] if m_tracked(files, rel) else []
            history = f'; tracked since {log[-1]}, {len(log)} commit(s) touch it' if log else ''
            finding('orphan', 'warn', rel, 'no .sound component, registry entry or music cue uses this file and it is not the preserved WAV of a used Ogg' + history)
        # used_as
        used = []
        for r in regs:
            d = sounds_json[r]
            used.append(f'registry:{r}({d["category"]}/{d["bank"]})')
        for c in cues:
            used.append(f'cue:{c}')
        for sp in direct:
            used.append(f'component:{sp}({ref["sounds"][sp].get("group", "")})')
        if role == 'master_preserved':
            used.append('preserved WAV of the runtime Ogg')
        # provenance
        sections = provenance.get(stem_key, [])
        creator = '; '.join(sorted({s['title'] for s in sections}))
        source_ref = '; '.join(sorted({s.get('Obtained file', '') for s in sections if s.get('Obtained file')}))
        lic = '; '.join(sorted({s.get('License', '') for s in sections if s.get('License')}))
        generator = ''
        gaf_key = None
        mman = music_manifest.get(rel)
        if mman:
            gaf_key = Path(mman['source']).name.replace('_phrase-v2.wav', '')
            creator, source_ref, lic = 'GAF ACE-Step (generated)', mman['source'], 'LicenseRef-Project-Generated'
        elif rel.startswith('assets/audio/source/gaf/'):
            gaf_key = Path(rel).name.replace('_phrase-v2.wav', '')
            creator, source_ref, lic = 'GAF ACE-Step/SA3 (generated)', rel, 'LicenseRef-Project-Generated'
        elif rel.startswith('assets/audio/processed/gaf/') and any(str(l.get('source', '')).startswith('assets/audio/source/gaf/') for l in recipes.get(stem_key, {}).get('layers', [])) or (rel.startswith('assets/audio/processed/gaf/') and stem_key not in recipes):    # ALPHA-08: the five ambience beds are rebuilt from CC0 recordings and synthesized noise; only files cut from a GAF master are attributed to the generator
            gaf_key = Path(rel).stem
            creator, source_ref, lic = 'GAF SA3 (generated)', f'assets/audio/source/gaf/{gaf_key}_phrase-v2.wav', 'LicenseRef-Project-Generated'
        elif rel in registry_licence:
            e = registry_licence[rel]
            creator, source_ref, lic = e.get('creator', '') or e.get('id', ''), e.get('url', '') or rel, e.get('license', '')
        elif re.match(r'assets/audio/processed/music/metal/([^/]+)/', rel) and packs_by_id.get('project-music-metal-' + re.match(r'assets/audio/processed/music/metal/([^/]+)/', rel).group(1)):
            e = packs_by_id['project-music-metal-' + re.match(r'assets/audio/processed/music/metal/([^/]+)/', rel).group(1)]
            creator, source_ref, lic = 'project original music (legacy master, ' + e['id'] + ')', e.get('source', ''), e.get('license', '')
        elif stem_key in local_output:
            e = local_output[stem_key]
            creator, source_ref, lic = e.get('creator', ''), e.get('source', ''), e.get('license', '')
        elif not sections and stem_key in recipes and not any('source' in l for l in recipes[stem_key].get('layers', [])):
            creator, source_ref, lic = 'project DSP recipe (tools/audio_pipeline)', 'assets/audio/recipes.json', 'CC0-1.0 (AUDIO_ASSETS.md header)'
        if gaf_key and gaf_key in prepared:
            p = prepared[gaf_key]
            backend = 'sa3.cpp' if gaf_key.startswith('ambient') else 'acestep.cpp'
            commit = (gaf_env.get('generators', {}).get(backend, {}).get('commit') or '')[:10]
            take = takes.get(p.get('selected_take', ''), {})
            generator = f'{backend}@{commit}; take={p.get("selected_take")}; seed={p.get("seed")}; request_sha256={take.get("request_sha256", "")[:12]}'
        if not lic and role not in ('doc_evidence',):
            finding('missing_provenance', 'warn', rel, 'no licence or source mapping found in AUDIO_ASSETS.md, assets/licenses/registry.json, music manifest or recipes')
        # review status
        review = ''
        if mman or rel.startswith('assets/audio/source/gaf/'):
            review = 'provisional (human listening pending; ' + (prepared.get(gaf_key, {}).get('status', 'provisional') if gaf_key else 'provisional') + ')'
        elif rel.startswith('assets/audio/processed/gaf/'):
            review = 'provisional (human listening pending)'
        elif role in ('runtime', 'runtime_music', 'master_preserved'):
            converted = rel in vorbis or any(v['output'] == rel for v in vorbis.values())
            review = ('converted to Ogg; human comparison pending (docs/AUDIO_SOUNDTRACK_INTEGRATION.md: 72 converted existing sounds)'
                      if converted else 'no review record found')
        # protection
        protection = []
        legacy_music = re.match(r'assets/audio/processed/music/metal/[^/]+/', rel) is not None
        if (rel in manifest and not rel.startswith('assets/audio/processed/gaf/')) or legacy_music:
            protection.append('preserved_processed_audio (docs/audio-production/preserved-processed-audio.json: 82 + 7 original outputs' + ('; legacy music matched by path' if legacy_music else '') + ')')
        if rel.startswith('assets/audio/source/') and not rel.startswith('assets/audio/source/gaf/'):
            protection.append('immutable_source (AUDIO_ASSETS.md)')
        if rel.startswith(('assets/audio/source/gaf/', 'assets/audio/processed/gaf/')) or mman:
            protection.append('ace_step_selected_take (raw archive ../game-audio-forge/output/riff-racers-v2)')
        # duplicates
        twins = [x for x in sha_groups[m['sha256']] if x != rel]
        row = {'path': rel, 'tracked': files[rel], 'role': role, 'loop': loop, 'used_as': ' | '.join(used),
               'registry_ids': ' '.join(regs), 'categories': ' '.join(cats), 'banks': ' '.join(banks),
               'music_cues': ' '.join(cues), 'direct_components': ' '.join(direct), 'creator_pack': creator,
               'source_ref': source_ref, 'license': lic, 'generator': generator, 'review_status': review,
               'protection': '; '.join(protection), '_twins': twins, **m}
        rows.append(row)
        rows_by_path[rel] = row
    seen = set()
    for rel, row in sorted(rows_by_path.items()):
        group = tuple(sorted([rel, *row['_twins']]))
        if row['_twins'] and group not in seen:
            seen.add(group)
            finding('duplicate_content', 'info', ' = '.join(group), 'identical sha256 (' + row['sha256'][:12] + ')')
    for row in rows:
        if row['role'] in ('runtime', 'runtime_music') and row['path'].endswith('.wav'):
            finding('wav_at_runtime', 'info', row['path'], 'a voice component references a WAV directly')
        tp = row.get('true_peak_dbtp', '')
        if row['role'] in ('runtime', 'runtime_music') and tp != '' and tp > -1.0:
            finding('hot_peak', 'warn', row['path'], f'true peak {tp} dBTP is above -1 dBTP')
        if row.get('decode_ok') == 'NO':
            finding('decode_error', 'fail', row['path'], row['decode_notes'] or 'ffmpeg exit code not 0')
    shared_assets = collections.defaultdict(list)
    for sid, d in sounds_json.items():
        shared_assets[d['asset']].append(sid)
    for asset, ids in sorted(shared_assets.items()):
        if len(ids) > 1:
            finding('shared_asset', 'info', asset, 'used by registry ids ' + ', '.join(sorted(ids)))
    # attach finding ids per file
    by_subject = collections.defaultdict(list)
    for f in findings:
        for token in re.split(r' = |:', f['subject']):
            by_subject[token.strip()].append(f['id'])
    for row in rows:
        row['finding_ids'] = ' '.join(sorted(set(by_subject.get(row['path'], []))))

    # ---- registry usage (one row per sound id)
    usage_rows = []
    for sid, d in sorted(sounds_json.items()):
        wav = d['asset'].lstrip('/')
        ogg = str(Path(wav).with_suffix('.ogg'))
        refs_code, refs_test, refs_dyn = sorted(code.get(sid, ())), sorted(tests.get(sid, ())), sorted(prefixes.get(sid, ()))
        comps = sorted(c for c in ref['bank_components'].get(d['bank'], {}) if c.startswith(f'a_{sid}_'))
        # a surface/ambience layer id may also be referenced through content data: that is in refs_code already
        if refs_code:
            status = 'referenced'
        elif refs_dyn:
            status = 'referenced_by_dynamic_prefix'
        elif refs_test:
            status = 'test_only'
        else:
            status = 'no_static_reference'
        if status == 'no_static_reference':
            finding('unreferenced_sound_id', 'warn', sid, 'no quoted literal and no dynamic id prefix in game/ names this registry id (static search, a runtime-built id would not be seen)')
        if status == 'test_only':
            finding('unreferenced_sound_id', 'info', sid, 'only tests/ name this registry id')
        usage_rows.append({'sound_id': sid, 'category': d['category'], 'bank': d['bank'], 'loop': 'yes' if d['loop'] else 'no',
                           'priority': d['priority'], 'max_voices': d['max_voices'], 'asset': d['asset'],
                           'variants': len(d.get('variants', [])), 'ogg_exists': 'yes' if (ROOT / ogg).is_file() else 'NO',
                           'wav_exists': 'yes' if (ROOT / wav).is_file() else 'no', 'components': len(comps),
                           'static_refs': len(refs_code), 'dynamic_prefix_refs': len(refs_dyn), 'test_refs': len(refs_test),
                           'status': status})

    # ---- music assignments (the protection list of the working cue -> file -> scene routing)
    world_cues = collections.defaultdict(list)
    for world, w in music_json.get('worlds', {}).items():
        for key, cue in w.items():
            world_cues[cue].append(f'world:{world}.{key}')
    for track, t in music_json.get('tracks', {}).items():
        for key in ('continuous', 'main', 'final_lap', 'preview'):
            if t.get(key):
                world_cues[t[key]].append(f'track:{track}.{key}')
    music_rows = []
    for cid, cue in sorted(music_json.get('cues', {}).items()):
        rel = cue['asset'].lstrip('/')
        got = measured.get(rel, {})
        master = music_json.get('masters', {}).get(cue.get('master'), {})
        music_rows.append({'cue': cid, 'bank': cue['bank'], 'asset': rel, 'master': cue.get('master', ''), 'loop': 'yes' if cue['loop'] else 'no',
                           'duration_s': got.get('duration_s', ''), 'region_s': '-'.join(str(x) for x in cue.get('region', [])),
                           'sha256': got.get('sha256', ''), 'assigned_to': ' '.join(sorted(world_cues.get(cid, []))) or 'NOT ASSIGNED',
                           'review_status': master.get('review_status', ''), 'notes': cue.get('notes', '')})
        if not world_cues.get(cid):
            finding('unassigned_cue', 'info', f'music.json:cues/{cid}', 'no world slot and no track slot names this music cue')

    findings.sort(key=lambda f: ({'fail': 0, 'warn': 1, 'info': 2}[f['severity']], f['kind'], f['subject']))
    renumber = {}
    for n, f in enumerate(findings, 1):
        renumber[f['id']] = f'F-{n:03d}'
        f['id'] = renumber[f['id']]
    for row in rows:
        row['finding_ids'] = ' '.join(sorted({renumber[i] for i in row['finding_ids'].split()}))

    # ---- write
    with open(out_dir / 'audio-inventory.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction='ignore', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    with open(out_dir / 'audio-music-assignments.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=MUSIC_COLUMNS, lineterminator='\n')
        w.writeheader()
        w.writerows(music_rows)
    with open(out_dir / 'audio-registry-usage.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=USAGE_COLUMNS, lineterminator='\n')
        w.writeheader()
        w.writerows(usage_rows)
    summary = {
        'files': len(rows),
        'checked': {'sound_components': len(ref['sounds']), 'bank_table_entries': sum(len(c) for c in ref['bank_components'].values()),
                    'registry_ids': len(sounds_json), 'registry_asset_paths': sum(1 + len(d.get('variants', [])) for d in sounds_json.values()),
                    'music_cues': len(music_json.get('cues', {})), 'wav_manifest_entries': len(manifest), 'vorbis_manifest_entries': len(vorbis),
                    'music_manifest_entries': len(music_manifest),
                    'licence_registry_audio_sources': sum(1 for e in [*licenses.get('packs', []), *licenses.get('local_assets', [])] if e.get('source', '').startswith('assets/audio/')),
                    'files_decoded': sum(1 for r in rows if r.get('decode_ok') in ('yes', 'NO'))},
        'by_role': dict(sorted(collections.Counter(r['role'] for r in rows).items())),
        'by_tracked': dict(sorted(collections.Counter(r['tracked'] for r in rows).items())),
        'by_codec': dict(sorted(collections.Counter(f'{r["codec"]}' for r in rows).items())),
        'by_sample_rate': dict(sorted(collections.Counter(str(r['sample_rate_hz']) for r in rows if r['role'] in ('runtime', 'runtime_music')).items())),
        'by_channels': dict(sorted(collections.Counter(str(r['channels']) for r in rows if r['role'] in ('runtime', 'runtime_music')).items())),
        'registry_ids': len(usage_rows), 'registry_status': dict(sorted(collections.Counter(u['status'] for u in usage_rows).items())),
        'findings_by_severity': dict(sorted(collections.Counter(f['severity'] for f in findings).items())),
        'findings_by_kind': dict(sorted(collections.Counter(f['kind'] for f in findings).items())),
    }
    (out_dir / 'inventory-findings.json').write_text(json.dumps({'summary': summary, 'findings': findings}, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
