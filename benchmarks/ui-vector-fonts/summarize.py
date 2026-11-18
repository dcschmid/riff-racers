#!/usr/bin/env python3
"""Markdown tables from the JSON files vector_font_ab.py wrote (UI/UX sprint 2, package 18). Prints to stdout, never measures anything itself.

  summarize.py [--out DIR]       DIR defaults to docs/engineering/ui-ux-sprint-2/artifacts/vector-fonts
"""
import argparse, json, statistics
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / 'docs/engineering/ui-ux-sprint-2/artifacts/vector-fonts'
FAMILIES = ('sdf', 'vec', 'vecfx')


def load(out, name):
    p = out / name
    return json.loads(p.read_text()) if p.exists() else None


def mean(values):
    values = [v for v in values if v is not None]
    return statistics.fmean(values) if values else None


def fmt(v, digits=3, pct=False):
    if v is None:
        return 'n/a'
    return ('%.1f %%' % (v * 100)) if pct else ('%.*f' % (digits, v))


def fidelity(out):
    d = load(out, 'fidelity.json')
    if not d:
        return '(no fidelity.json)\n'
    lines = []
    sizes = sorted({k.split('/')[0] for k in d['runs']}, key=lambda s: int(s.split('x')[0]) * 10000 + int(s.split('x')[1]))
    lines.append('### Fidelity against FreeType area coverage (mean over 6 glyphs; err = sum|measured-truth| / ink area, lower is better)\n')
    lines.append('| window | role | size (canvas units) | px | err SDF | err vector | gain | IoU SDF | IoU vector | H edge 10-90 SDF / vector / ref (px) | H height px SDF / vector / ref |')
    lines.append('|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|')
    summary = {}
    for size in sizes:
        for scene, role in (('fid_label', 'label'), ('fid_display', 'display')):
            rows = {f: ((d['runs'].get('%s/%s/%s' % (size, scene, f)) or {}).get('analysis') or {}).get('rows') or [] for f in FAMILIES}
            if not all(rows.values()):
                continue
            for px_size in sorted({r['size'] for r in rows['sdf']}):
                pick = lambda f, key, **w: mean([r.get(key) for r in rows[f] if r['size'] == px_size and all(r.get(a) == b for a, b in w.items())])
                es, ev = pick('sdf', 'err_rel'), pick('vec', 'err_rel')
                px = pick('sdf', 'px')
                lines.append('| %s | %s | %d | %.1f | %s | %s | %s | %s | %s | %s / %s / %s | %s / %s / %s |' % (
                    size, role, px_size, px, fmt(es, pct=True), fmt(ev, pct=True), fmt((es - ev) / es if es and ev is not None else None, pct=True),
                    fmt(pick('sdf', 'iou50')), fmt(pick('vec', 'iou50')),
                    fmt(pick('sdf', 'edge_m', glyph='H'), 2), fmt(pick('vec', 'edge_m', glyph='H'), 2), fmt(pick('sdf', 'edge_t', glyph='H'), 2),
                    fmt(pick('sdf', 'h', glyph='H'), 1), fmt(pick('vec', 'h', glyph='H'), 1), fmt(pick('sdf', 'h_truth', glyph='H'), 1)))
                summary.setdefault((size, role), []).append((es, ev))
    lines.append('')
    lines.append('Aggregate (mean of the size rows):\n')
    lines.append('| window | role | err SDF | err vector | relative gain |')
    lines.append('|---|---|---:|---:|---:|')
    for (size, role), pairs in summary.items():
        es, ev = mean([p[0] for p in pairs]), mean([p[1] for p in pairs])
        lines.append('| %s | %s | %s | %s | %s |' % (size, role, fmt(es, pct=True), fmt(ev, pct=True), fmt((es - ev) / es if es else None, pct=True)))
    invalid = [k for k, r in d['runs'].items() if not (r.get('analysis') or {}).get('valid')]
    lines.append('\nRuns with a failed calibration or no analysis: %s\n' % (invalid or 'none'))
    errors = {k: r.get('errors') for k, r in d['runs'].items() if r.get('errors')}
    lines.append('Engine error/warning lines in the fidelity runs: %s\n' % (errors or 'none'))
    return '\n'.join(lines)


def layout(out):
    lines = []
    d = load(out, 'layout.json')
    if d:
        lines.append('### Rendered layout from the pictures (white text on one flat colour; canvas units; strings scene = 29 strings, wrap scene = 4 paragraphs)\n')
        lines.append('| window | variant | strings compared | max width diff | max left-edge diff | max height diff | line counts equal | wrap ink width / lines (SDF -> variant) |')
        lines.append('|---|---|---:|---:|---:|---:|---|---|')
        for size, per in d['windows'].items():
            for fam in ('vec', 'vecfx'):
                worst, n, eq = {'w': 0.0, 'h': 0.0, 'left': 0.0}, 0, True
                for rows in per.values():
                    for r in rows:
                        if r['sdf'] and r[fam]:
                            n += 1
                            for k in worst:
                                worst[k] = max(worst[k], abs(r['sdf'][k] - r[fam][k]))
                            eq &= r['sdf']['lines'] == r[fam]['lines']
                wraps = '; '.join('%s/%s -> %s/%s' % (r['sdf']['w'], r['sdf']['lines'], r[fam]['w'], r[fam]['lines']) for r in per.get('wrap', []) if r['sdf'] and r[fam])
                lines.append('| %s | %s | %d | %.2f | %.2f | %.2f | %s | %s |' % (size, fam, n, worst['w'], worst['left'], worst['h'], 'yes' if eq else 'NO', wraps))
        lines.append('')
    d = load(out, 'strings.json')
    if d:
        lines.append('### Font-resource metrics (resource.get_text_metrics, the call behind view.text_width), 1280x800, canvas units\n')
        lines.append('| text | scale | width SDF | width vec (no effects) | ratio | width vecfx (outline) | ratio |')
        lines.append('|---|---:|---:|---:|---:|---:|---:|')
        meta = {}
        for fam in FAMILIES:
            for lay in ((d['runs'].get('1280x800/' + fam) or {}).get('probe') or {}).get('LAYOUT_NODE', []):
                meta.setdefault(lay['node']['id'], {})[fam] = lay['node']
        for i in sorted(meta):
            m = meta[i]
            if all(f in m and m[f].get('rw') for f in FAMILIES) and i in (1, 8, 18, 21, 22, 23, 24):
                lines.append('| %s | %.3f | %.2f | %.2f | %.3f | %.2f | %.3f |' % (m['sdf']['text'][:38], m['sdf']['scale'], m['sdf']['rw'], m['vec']['rw'], m['vec']['rw'] / m['sdf']['rw'], m['vecfx']['rw'], m['vecfx']['rw'] / m['sdf']['rw']))
        lines.append('')
    return '\n'.join(lines)


def hud(out):
    d = load(out, 'hud.json')
    if not d:
        return '(no hud.json)\n'
    lines = ['### HUD place numeral composition (flat grey background; both pictures identical except for the font)\n', '| window | diff | ink px | mean abs diff on ink | share of ink px differing > 16/255 | max |', '|---|---|---:|---:|---:|---:|']
    for k, v in d['runs'].items():
        if k.endswith('/stray_pixels'):
            continue
        if '/diff_' in k:
            size, name = k.split('/')
            lines.append('| %s | %s | %d | %s | %s | %s |' % (size, name, v['ink_px'], fmt(v['mean_abs_diff_on_ink'], 4), fmt(v['frac_ink_px_differing_over_16_255'], pct=True), v['max_abs_diff']))
    lines.append('\nStray pixels more than 4 px away from any glyph, outline, extrusion or drop copy (a correct renderer leaves none):\n')
    lines.append('| window | SDF | vector, no effects | vector + outline |')
    lines.append('|---|---|---|---|')
    for k, v in d['runs'].items():
        if k.endswith('/stray_pixels'):
            lines.append('| %s | %s | %s | %s |' % (k.split('/')[0], *('%d px, max %.1f/255' % (v[f]['stray_pixels'], v[f]['max_deviation_of_255']) for f in FAMILIES)))
    errors = {k: r.get('errors') for k, r in d['runs'].items() if isinstance(r, dict) and r.get('errors')}
    lines.append('\nEngine error/warning lines in the HUD runs: %s\n' % (errors or 'none'))
    return '\n'.join(lines)


def cost(out):
    files = sorted(out.glob('cost_c*_*.json'))
    if not files:
        return '(no cost files)\n'
    lines = ['### Frame cost (cost scene: 160 label nodes + 40 display nodes; "changing" = label nodes whose text is set every frame, a quarter as many display nodes; vsync off; 1500 frames after 240 warm-up; alternating order per repetition)\n',
             '| window | changing | font | runs | mean frame ms | stdev between runs | min..max of run means | p95 ms | p99 ms | CPU ms/frame |', '|---|---:|---|---:|---:|---:|---|---:|---:|---:|']
    for f in files:
        d = json.loads(f.read_text())
        for size in sorted({r['size'] for r in d['runs']}):
            base = None
            for fam in FAMILIES:
                runs = [r for r in d['runs'] if r['size'] == size and r['family'] == fam and r['cost']]
                if not runs:
                    continue
                means = [r['cost']['dt_ms']['mean'] for r in runs]
                m = statistics.fmean(means)
                base = m if fam == 'sdf' else base
                lines.append('| %s | %d | %s | %d | %.3f%s | %.3f | %.2f..%.2f | %.3f | %.3f | %.3f |' % (
                    size, runs[0]['changing'], fam, len(runs), m, ('  (%+.1f %%)' % ((m / base - 1) * 100)) if base and fam != 'sdf' else '', statistics.stdev(means) if len(means) > 1 else 0.0,
                    min(means), max(means), statistics.fmean(r['cost']['dt_ms']['p95'] for r in runs), statistics.fmean(r['cost']['dt_ms']['p99'] for r in runs),
                    statistics.fmean(r['cost']['cpu_ms']['mean'] for r in runs)))
    lines.append('\nPaired difference per repetition (vecfx - sdf, same repetition = neighbouring runs), two-sided 95 % interval with the Student t quantile for n-1 degrees of freedom; an interval that contains 0 means no difference can be shown:\n')
    lines.append('| window | changing | pairs | mean difference ms | 95 % interval ms | verdict |')
    lines.append('|---|---:|---:|---:|---|---|')
    t975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201}
    for f in files:
        d = json.loads(f.read_text())
        by = {}
        for r in d['runs']:
            if r['cost']:
                by.setdefault((r['size'], r['rep']), {})[r['family']] = r['cost']['dt_ms']['mean']
        for size in sorted({k[0] for k in by}):
            diffs = [v['vecfx'] - v['sdf'] for k, v in by.items() if k[0] == size and 'sdf' in v and 'vecfx' in v]
            if len(diffs) < 2:
                continue
            m, sd = statistics.fmean(diffs), statistics.stdev(diffs)
            half = t975[len(diffs) - 1] * sd / len(diffs) ** 0.5
            lines.append('| %s | %d | %d | %+.3f | %+.3f .. %+.3f | %s |' % (size, next(r['changing'] for r in d['runs']), len(diffs), m, m - half, m + half,
                         'no difference shown' if m - half <= 0 <= m + half else ('vector faster' if m < 0 else 'vector slower')))
    return '\n'.join(lines) + '\n'


def memory(out):
    d = load(out, 'memory.json')
    if not d:
        return '(no memory.json)\n'
    lines = ['### Build size and process memory (idle scene, same window, 4.5 s after start)\n', '| font | glyph banks (bytes) | game.arcd (bytes) | RSS kB (runs) | PSS kB (mean) | DRM VRAM KiB (mean) | DRM GTT KiB (mean) |', '|---|---:|---:|---|---:|---:|---:|']
    for fam in FAMILIES:
        sizes = d['compiled_bytes'].get(fam) or {}
        banks = sum(v for k, v in sizes.items() if k.endswith('.glyph_bankc'))
        runs = [r['memory'] for r in d['runs'] if r['family'] == fam and r.get('memory')]
        lines.append('| %s | %d | %s | %s | %s | %s | %s |' % (
            fam, banks, sizes.get('game.arcd'), ', '.join(str(r['rss_kb']) for r in runs), fmt(mean([r['pss_kb'] for r in runs]), 0),
            fmt(mean([r.get('drm_vram_kib') for r in runs]), 0), fmt(mean([r.get('drm_gtt_kib') for r in runs]), 0)))
    return '\n'.join(lines) + '\n'


def opengl(out):
    d = load(out, 'opengl.json')
    if not d:
        return '(no opengl.json)\n'
    lines = ['### OpenGL adapter (the game keeps OpenGL as its rescue path)\n', '| run | exit | error lines | note |', '|---|---:|---:|---|']
    for k, r in d['runs'].items():
        if k.endswith('/stray_pixels'):
            lines.append('| %s | | | stray pixels (SDF / vec / vecfx): %s |' % (k, ' / '.join('%d (max %.1f)' % (r[f]['stray_pixels'], r[f]['max_deviation_of_255']) for f in FAMILIES)))
        elif 'diff' in k:
            lines.append('| %s | | | %s |' % (k, json.dumps(r)))
        else:
            lines.append('| %s | %s | %d | %s |' % (k, r['exit'], len(r.get('errors', [])), '; '.join(r.get('errors', [])[:2])[:160]))
    return '\n'.join(lines) + '\n'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, default=OUT)
    a = p.parse_args()
    parts = [fidelity(a.out), hud(a.out), layout(a.out), cost(a.out), memory(a.out), opengl(a.out)]
    text = '\n'.join(parts)
    (a.out / 'summary.md').write_text(text)
    print(text)


if __name__ == '__main__':
    main()
