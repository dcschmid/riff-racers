#!/usr/bin/env python3
"""UI/UX sprint 2, package 18: isolated A/B of the shipped distance-field fonts against Defold 1.14.1 runtime vector fonts.

The game's game.project and every game file stay untouched. For each font family a small Defold project is generated beneath
build/vector-font-ab/<family>/ from this directory's probe/ template plus COPIES of the shipped fonts (game/ui/fonts), built with the
pinned bob.jar and run with the game's own debug engine (Vulkan, like the game; OpenGL as a second adapter).

  sdf     the shipped fonts exactly (hud_label.font Lato-Bold 22, hud_display.font Lato-BlackItalic 56, distance field)
  vec     the same TTFs and character sets as static Vector fonts without effect data (outline/shadow alpha 0)
  vecfx   like vec with the game's outline settings (what the sprint-2 pilot font carries: outline alpha .85 / .9)

Objective yardstick: a FreeType area-coverage rendering of the same glyph at the same pixel size (Pillow, 8x supersampling), aligned by
centroid. No pixel diff against a moving 3D background is used anywhere: every picture is white/grey on a flat colour.

  vector_font_ab.py selftest
  vector_font_ab.py build
  vector_font_ab.py fidelity [--sizes 1280x800 1280x720 1920x1080]
  vector_font_ab.py hud | strings | wrap
  vector_font_ab.py cost [--reps 3]
  vector_font_ab.py memory [--reps 3]
  vector_font_ab.py coverage
  vector_font_ab.py opengl
All results go to --out (default docs/engineering/ui-ux-sprint-2/artifacts/vector-fonts) as JSON, pictures to --shots.
"""
import argparse, json, math, os, re, shutil, struct, subprocess, sys, time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
GAME_FONTS = REPO / 'game/ui/fonts'
BOB = REPO / '.cache/defold/bob.jar'
WORK = REPO / 'build/vector-font-ab'
OUT = REPO / 'docs/engineering/ui-ux-sprint-2/artifacts/vector-fonts'
SHOTS = REPO / 'docs/engineering/ui-ux-sprint-2/screenshots/package-18'
FAMILIES = ('sdf', 'vec', 'vecfx')
TTF = {'label': 'Lato-Bold.ttf', 'display': 'Lato-BlackItalic.ttf'}
BASE = {'label': 22, 'display': 56}
CANVAS = (1280, 720)

# ----------------------------------------------------------------------------------------------------------------- test content
GLYPHS = ['H', 'R', 'g', '8', '4', 'e']          # straight stems and corners (H, 4, R), curves (g, 8, e), a descender (g)
LABEL_SIZES = [18, 22, 24, 30]                   # canvas units the game uses for label text (tokens.type: min 18, body 22, button 24)
DISPLAY_SIZES = [36, 44, 56, 80, 112]            # display font: titles 44/56, the HUD place numeral is 56 x 2.0 = 112
NUMERALS = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12']
ORDINAL = {'1': 'ST', '2': 'ND', '3': 'RD'}
DRIVERS = ['Mika Blaze', 'Kira Pulse', 'Tex Rivers', 'Nia Solara', 'Rhythm Kaur', 'Zoe Volt', 'Jax Monroe', 'Luca Moretti',
           'Leo Cruz', 'Sage Chen', 'Valen Koa', 'Imani Reed']      # game/content/racers.json, in file order
TRACKS = ['Iron Chorus', 'Razorline Riot', 'Cathedral Circuit', 'Thunderforge', 'Frostfire Run']      # game/content/tracks.json
PARAGRAPH = ('The Metal Gauntlet opens with a long flat-out run into Hairpin Alpha, where late braking and a clean line decide the whole lap. '
             'Mind the kerbs, stay off the grass and keep the tyres alive until the pit window opens.')
DEPTH_DX, DEPTH_DY, SHADOW_DX, SHADOW_DY = 1.5, -1.9, 1.6, -2.2          # game/ui/hud/ui.lua
ACCENT = (.49, .85, 1.0, 1.0)
HUD_BG = (.42, .44, .48)                                                  # a mid grey so the dark outline and drop copy are visible
MARKERS = [(20, 20), (1260, 20), (20, 700), (1260, 700)]                  # canvas coordinates (y up) of the calibration squares


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


# ----------------------------------------------------------------------------------------------------------------- pure metrics
def luminance(v):
    """Relative luminance of an sRGB channel value 0..1 (WCAG)."""
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def contrast_ratio(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def _rising(p):
    """10 %..90 % rise widths of the rising edges of a 1D coverage profile (linear interpolation, pixels)."""
    out, n, i = [], len(p), 0
    while i < n - 1:
        if p[i] < 0.1:
            j = i
            while j < n and p[j] < 0.9:
                if p[j] < 0.1:
                    i = j                       # the edge starts at the LAST sample below 10 % before the first one above 90 %
                j += 1
            if j < n:
                lo, hi = _cross(p, i, j, 0.1), _cross(p, i, j, 0.9)
                if lo is not None and hi is not None and hi >= lo:
                    out.append(hi - lo)
            i = j + 1
        else:
            i += 1
    return out


def edge_widths(profile):
    """Widths of every edge (rising ones and, on the reversed profile, falling ones) of a 1D coverage profile 0..1."""
    return _rising(list(profile)) + _rising(list(profile)[::-1])


def _cross(p, start, stop, level):
    for k in range(start, min(stop, len(p) - 1)):
        a, b = p[k], p[k + 1]
        if a < level <= b and b > a:
            return k + (level - a) / (b - a)
    return None


def ink_bbox(cov, level=0.5):
    ys, xs = np.nonzero(cov >= level)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def centroid(cov):
    total = float(cov.sum())
    if total <= 0:
        return None
    ys, xs = np.mgrid[0:cov.shape[0], 0:cov.shape[1]]
    return float((cov * xs).sum() / total), float((cov * ys).sum() / total)


def truth_coverage(ttf, glyph, px, shape, shift=(0.0, 0.0)):
    """Exact-ish FreeType area coverage of `glyph` at em size `px` in a (h, w) tile, ink centred then moved by `shift` pixels."""
    sup = 8
    h, w = shape
    font = ImageFont.truetype(str(ttf), size=px * sup)
    big = Image.new('L', (w * sup, h * sup), 0)
    draw = ImageDraw.Draw(big)
    draw.text((w * sup / 2 + round(shift[0] * sup), h * sup / 2 + round(shift[1] * sup)), glyph, font=font, fill=255, anchor='mm')
    arr = np.asarray(big, dtype=np.float32) / 255.0
    return arr.reshape(h, sup, w, sup).mean(axis=(1, 3))


def aligned_truth(ttf, glyph, px, measured, refine=2):
    """Truth tile aligned to the measured tile: ink centroid first, then the best of a +-refine/8 px grid (the same search for every
    variant, so neither is favoured). Returns the tile with the smallest absolute error."""
    t = truth_coverage(ttf, glyph, px, measured.shape)
    cm, ct = centroid(measured), centroid(t)
    if cm is None or ct is None:
        return t
    shift = (cm[0] - ct[0], cm[1] - ct[1])
    best, best_err = None, None
    for dy in range(-refine, refine + 1):
        for dx in range(-refine, refine + 1):
            cand = truth_coverage(ttf, glyph, px, measured.shape, (shift[0] + dx / 8, shift[1] + dy / 8))
            err = float(np.abs(measured - cand).sum())
            if best_err is None or err < best_err:
                best, best_err = cand, err
    return best


def glyph_stats(measured, truth, is_h=False):
    """Fidelity of a measured coverage tile against the aligned truth."""
    ink = float(truth.sum())
    err = float(np.abs(measured - truth).sum())
    mm, tm = measured >= 0.5, truth >= 0.5
    union = int((mm | tm).sum())
    out = dict(err_rel=round(err / ink, 4) if ink else None, iou50=round(int((mm & tm).sum()) / union, 4) if union else None,
               peak=round(float(measured.max()), 3))
    bm, bt = ink_bbox(measured), ink_bbox(truth)
    if bm and bt:
        out.update(h=bm[3] - bm[1], w=bm[2] - bm[0], h_truth=bt[3] - bt[1], w_truth=bt[2] - bt[0])
    if is_h and bm and bt:
        for name, tile in (('m', measured), ('t', truth)):
            b = ink_bbox(tile)
            row = int(b[1] + 0.22 * (b[3] - b[1]))                # above the crossbar: two separate stems
            profile = tile[max(0, row - 1):row + 2, :].mean(axis=0).tolist()
            widths = edge_widths(profile)
            out['edge_' + name] = round(float(np.mean(widths)), 3) if widths else None
        out['stem_peak'] = out.get('peak')
    return out


# ----------------------------------------------------------------------------------------------------------------- fonts / gui
def read_font_def(role):
    return (GAME_FONTS / ('hud_label.font' if role == 'label' else 'hud_display.font')).read_text()


def font_text(role, family):
    """The .font of a family. sdf = the shipped file with its TTF path moved into the probe project."""
    src = read_font_def(role)
    if family == 'sdf':
        return src.replace('/game/ui/fonts/', '/fonts/')
    chars = re.search(r'characters: "(.*)"\n?$', src, re.S).group(1)
    field = lambda key: re.search(key + r': ([0-9.]+)', src).group(1)
    outline_alpha, outline_width = (field('outline_alpha'), field('outline_width')) if family == 'vecfx' else ('0.0', '0.0')
    return ('font: "/fonts/%s"\nmaterial: "/builtins/fonts/font-vector.material"\nsize: %d\nantialias: 1\nalpha: 1.0\n'
            'outline_alpha: %s\noutline_width: %s\nshadow_alpha: 0.0\noutput_format: TYPE_BITMAP\nvector_font_mode: VECTOR_FONT_MODE_VECTOR\n'
            'characters: "%s"\n' % (TTF[role], BASE[role], outline_alpha, outline_width, chars))


class Gui:
    """Collects .gui nodes in definition order (parents first). Canvas coordinates: 1280 x 720, y up, like game/ui/common/view.lua."""

    def __init__(self, family):
        self.family, self.nodes, self.cells, self.strings = family, [], [], []
        self.n_string = 0

    @staticmethod
    def _v(name, x, y, z=0.0, w=1.0):
        return '  %s { x: %.4f y: %.4f z: %.4f w: %.4f }\n' % (name, x, y, z, w)

    def box(self, id_, parent, cx, cy, w, h, color, enabled=True):
        s = 'nodes {\n' + self._v('position', cx - 640 if parent else cx, cy - 360 if parent else cy) + self._v('rotation', 0, 0, 0, 1)
        s += self._v('scale', 1, 1, 1, 1) + self._v('size', w, h, 0, 1) + self._v('color', color[0], color[1], color[2], color[3] if len(color) > 3 else 1.0)
        s += '  type: TYPE_BOX\n  blend_mode: BLEND_MODE_ALPHA\n  id: "%s"\n' % id_
        if parent:
            s += '  parent: "%s"\n' % parent
        s += '  pivot: PIVOT_CENTER\n  adjust_mode: ADJUST_MODE_FIT\n  inherit_alpha: true\n' + ('' if enabled else '  enabled: false\n') + '}\n'
        self.nodes.append(s)

    def group(self, id_, parent, cx=640, cy=360):
        s = 'nodes {\n' + self._v('position', 0 if parent else cx, 0 if parent else cy) + self._v('rotation', 0, 0, 0, 1)
        s += self._v('scale', 1, 1, 1, 1) + self._v('size', 0, 0, 0, 1) + self._v('color', 1, 1, 1, 1)
        s += '  type: TYPE_BOX\n  blend_mode: BLEND_MODE_ALPHA\n  id: "%s"\n' % id_
        if parent:
            s += '  parent: "%s"\n' % parent
        s += '  pivot: PIVOT_CENTER\n  adjust_mode: ADJUST_MODE_FIT\n  inherit_alpha: true\n}\n'
        self.nodes.append(s)

    def text(self, id_, parent, cx, cy, text, role, size_units, color=(1, 1, 1, 1), pivot='PIVOT_CENTER', outline=(0, 0, 0, 0),
             line_break=False, width=0.0):
        """size_units = rendered height in canvas units; SDF: node scale = size/baked size; vector: Font Size = baked size, same scale
        (exactly what ui.text does with the template node of hud.gui)."""
        scale = size_units / BASE[role]
        text = text.replace('\\', '\\\\').replace('"', '\\"')
        s = 'nodes {\n' + self._v('position', cx - 640, cy - 360) + self._v('rotation', 0, 0, 0, 1)
        s += self._v('scale', scale, scale, 1, 1) + self._v('size', width, 40.0 if not line_break else 600.0, 0, 1)
        s += self._v('color', *color) + '  type: TYPE_TEXT\n  blend_mode: BLEND_MODE_ALPHA\n  text: "%s"\n  font: "%s"\n  id: "%s"\n' % (text, role, id_)
        s += '  parent: "%s"\n  pivot: %s\n' % (parent, pivot) + self._v('outline', *outline) + self._v('shadow', 0, 0, 0, 0)
        s += '  adjust_mode: ADJUST_MODE_FIT\n  line_break: %s\n  inherit_alpha: true\n' % ('true' if line_break else 'false')
        if self.family != 'sdf':
            s += '  font_size: %d.0\n' % BASE[role]
        s += '}\n'
        self.nodes.append(s)

    def render(self):
        head = ('script: "/probe.gui_script"\nfonts { name: "label" font: "/fonts/label.font" }\nfonts { name: "display" font: "/fonts/display.font" }\n'
                'material: "/builtins/materials/gui.material"\nadjust_reference: ADJUST_REFERENCE_PARENT\nmax_nodes: 2048\n')
        return head + ''.join(self.nodes)


def build_gui(family):
    g = Gui(family)
    g.group('root', None)
    # a root FIT node exactly like view.new(): size 0, canvas coordinates below it
    for name in ('fid_label', 'fid_display', 'hud', 'strings', 'wrap', 'cost', 'idle'):
        g.group('g_' + name, 'root')
        bg = HUD_BG if name == 'hud' else (.047, .07, .133) if name in ('strings', 'wrap', 'cost', 'idle') else (0, 0, 0)
        g.box('bg_' + name, 'g_' + name, 640, 360, 4000, 3000, (*bg, 1.0))
        for k, (mx, my) in enumerate(MARKERS):
            g.box('mk_%s_%d' % (name, k), 'g_' + name, mx, my, 12, 12, (1, 1, 1, 1))
    # --- fidelity grids: one glyph per node, white on black, no outline, no shadow (the face alone)
    for role, sizes, scene in (('label', LABEL_SIZES, 'fid_label'), ('display', DISPLAY_SIZES, 'fid_display')):
        pitch = {18: 90, 22: 90, 24: 90, 30: 100, 36: 70, 44: 80, 56: 90, 80: 120, 112: 170}
        y = 700.0 if role == 'display' else 640.0
        for size in sizes:
            h = pitch[size]
            for k, ch in enumerate(GLYPHS):
                cx, cy = 140 + 200 * k, y - h / 2
                g.text('f_%s_%d_%d' % (role, size, k), 'g_' + scene, cx, cy, ch, role, size)
                g.cells.append(dict(scene=scene, role=role, size=size, glyph=ch, cx=cx, cy=cy, w=190, h=h - 4))
            y -= h
    # --- HUD composition of the sprint-2 pilot: place numeral + ordinal with extrusion (3 layers), drop copy and outline, over a flat grey
    ttf = GAME_FONTS / TTF['display']
    base_px = 56 * 2.0
    big = ImageFont.truetype(str(ttf), size=base_px)
    small_scale = 0.62
    outline = (.02, .025, .06, 1.0)
    for i, numeral in enumerate(NUMERALS):
        x0 = 40 + 200 * (i % 6)
        y0 = 520.0 if i < 6 else 300.0
        suffix = ORDINAL.get(numeral, 'TH')
        adv = big.getlength(numeral)
        for kind, text, role, scale_units, cx, cy in (('n', numeral, 'display', base_px, x0, y0),
                                                       ('s', suffix, 'display', 56 * small_scale, x0 + adv + 12, y0 - 26)):
            k = max(1.0, scale_units / BASE[role])
            steps = 3
            g.text('h_%s%d_shade' % (kind, i), 'g_hud', cx + (SHADOW_DX + steps * DEPTH_DX) * k, cy + (SHADOW_DY + steps * DEPTH_DY) * k, text, role,
                   scale_units, (.01, .012, .03, .75), 'PIVOT_W', outline)
            for layer in (3, 2, 1):
                g.text('h_%s%d_ext%d' % (kind, i, layer), 'g_hud', cx + layer * DEPTH_DX * k, cy + layer * DEPTH_DY * k, text, role, scale_units,
                       ACCENT, 'PIVOT_W', outline)
            g.text('h_%s%d' % (kind, i), 'g_hud', cx, cy, text, role, scale_units, (.95, .96, 1.0, 1.0), 'PIVOT_W', outline)
    for j, (text, size) in enumerate((('LAP 3/5', 22), ('GAP +0.482', 24), ('BEST 1:23.456', 22), ('Luca Moretti', 24), ('Valen Koa  +1.906', 22))):
        g.text('h_lab%d' % j, 'g_hud', 40 + 240 * j, 120, text, 'label', size, (.95, .96, 1.0, 1.0), 'PIVOT_W', (.02, .025, .06, .65))
    # --- strings
    def s(text, role, size, cx, cy, color=(1, 1, 1, 1), **kw):
        g.n_string += 1
        g.text('s_%d' % g.n_string, 'g_strings' if not kw.get('wrap') else 'g_wrap', cx, cy, text, role, size, color, 'PIVOT_W', (.02, .025, .06, .65),
               line_break=kw.get('wrap', False), width=kw.get('width', 0.0))
        g.strings.append(dict(id=g.n_string, text=text, role=role, size=size, scene='wrap' if kw.get('wrap') else 'strings', width=kw.get('width'), cx=cx, cy=cy))
    for i, name in enumerate(DRIVERS):
        s(name, 'label', 24, 40, 690 - 32 * i)
    for i, name in enumerate(TRACKS):
        s(name, 'label', 24, 330, 690 - 32 * i)
    s('LAP 3/5   P4/12   GAP +0.482   BEST 1:23.456', 'label', 22, 330, 500)
    s('\u25cf \u25cb \u00d7 \u2014 \u2022 \u2013 \u201c \u201d \u00a7 \u00a9 \u2122', 'label', 22, 330, 468)
    s('\u0141ukasz \u017b\u00f3\u0142\u0107 \u00d1and\u00fa \u00c5sa M\u00fcller Stra\u00dfe', 'label', 22, 330, 436)
    s('Maximilian Featherstonehaugh-Cholmondeley III', 'label', 24, 330, 404)
    s('CATHEDRAL CIRCUIT', 'display', 56, 40, 270)
    s('P4  1:23.456', 'display', 80, 40, 190)
    s('Luca Moretti', 'display', 44, 40, 110)
    s('1234567890', 'display', 36, 800, 270)
    for i, (width, role, size) in enumerate(((260, 'label', 22), (380, 'label', 22), (520, 'label', 22))):
        s(PARAGRAPH, role, size, 40 + [0, 300, 700][i], 690, wrap=True, width=width)
    s('CHAMPIONSHIP STANDINGS AFTER RACE THREE', 'display', 44, 40, 330, wrap=True, width=700)
    # --- cost: the HUD worst case, label nodes that change every frame plus display nodes
    for i in range(160):
        g.text('c_label_%d' % (i + 1), 'g_cost', 30 + 310 * (i % 4), 700 - 17 * (i // 4), 'LAP 3/5  P4/12  GAP +0.482  BEST 1:23.456', 'label', 22,
               (.95, .96, 1.0, 1.0), 'PIVOT_W', (.02, .025, .06, .65))
    for i in range(40):
        g.text('c_big_%d' % (i + 1), 'g_cost', 30 + 250 * (i % 5), 690 - 80 * (i // 5), '1:23.456', 'display', 56, (.95, .96, 1.0, 1.0), 'PIVOT_W',
               (.02, .025, .06, .9))
    g.text('i_1', 'g_idle', 640, 360, 'idle', 'label', 22)
    return g


def collection_text():
    return ('name: "probe"\nscale_along_z: 0\nembedded_instances {\n  id: "go"\n  data: "components {\\n  id: \\"gui\\"\\n  component: \\"/probe.gui\\"\\n}\\n"\n}\n')


def project_text():
    return ('[project]\ntitle = Riff Racers vector font A/B probe\nversion = 1.0\n\n[native_extension]\napp_manifest = /desktop.appmanifest\n\n[bootstrap]\nmain_collection = /probe.collectionc\n\n[display]\n'
            'width = 1280\nheight = 720\nhigh_dpi = 0\nfullscreen = 0\nvsync = 1\n\n[sound]\nmax_component_count = 4\n')


def stage(family):
    """Generate build/vector-font-ab/<family>/ from the shipped fonts and this directory's template. Returns (dir, gui)."""
    d = WORK / family
    shutil.rmtree(d, ignore_errors=True)
    (d / 'fonts').mkdir(parents=True)
    for role in ('label', 'display'):
        shutil.copy2(GAME_FONTS / TTF[role], d / 'fonts' / TTF[role])
        (d / 'fonts' / (role + '.font')).write_text(font_text(role, family), encoding='utf8')
    shutil.copy2(HERE / 'probe/probe.gui_script', d / 'probe.gui_script')
    gui = build_gui(family)
    (d / 'probe.gui').write_text(gui.render(), encoding='utf8')
    (d / 'probe.collection').write_text(collection_text(), encoding='utf8')
    (d / 'game.project').write_text(project_text(), encoding='utf8')
    shutil.copy2(REPO / 'game/render/desktop.appmanifest', d / 'desktop.appmanifest')      # same Vulkan + OpenGL adapters as the game (bob compiles SPIR-V only then)
    (d / 'input').mkdir()
    (d / 'input/game.input_binding').write_text('key_trigger {\n  input: KEY_ESC\n  action: "quit"\n}\n', encoding='utf8')      # bob insists on a binding file
    return d, gui


def build(family):
    d, gui = stage(family)
    result = sh(['java', '-jar', str(BOB), '--root', str(d), '--platform', 'x86_64-linux', '--variant', 'debug', '--output', 'build', '--archive',
                 'resolve', 'build'], cwd=d)
    if result.returncode:
        raise RuntimeError('bob failed for %s:\n%s' % (family, (result.stdout + result.stderr)[-3000:]))
    sizes = {}
    for p in sorted((d / 'build').rglob('*')):
        if p.is_file() and (p.suffix in ('.fontc', '.glyph_bankc', '.texturec', '.guic', '.arcd', '.arci', '.dmanifest') or p.name == 'game.projectc'):
            sizes[str(p.relative_to(d / 'build'))] = p.stat().st_size
    return d, gui, sizes


# ----------------------------------------------------------------------------------------------------------------- engine / display
def engine_path():
    sys.path.insert(0, str(REPO / 'tools'))
    import defold_build
    return Path(defold_build.engine('debug'))


def display_ok():
    """False while the laptop screen is off or locked: KWin then throttles nested Xwayland windows to 1 fps and timed runs are invalid."""
    try:
        if Path('/sys/class/drm/card1-eDP-1/dpms').read_text().strip() != 'On':
            return False
    except OSError:
        pass
    out = sh(['ps', '-eo', 'args']).stdout
    return not any(line.startswith('/usr/libexec/kscreenlocker_greet') for line in out.splitlines())


def wait_display(settle=6, timeout=1800):
    start, good = time.time(), 0
    while time.time() - start < timeout:
        good = good + 1 if display_ok() else 0
        if good >= settle:
            return
        time.sleep(1)
    raise RuntimeError('display stayed locked/off for %d s: runs would be invalid (NOT TESTED)' % timeout)


class NestedX:
    def __init__(self, width, height):
        n = 140
        while Path('/tmp/.X11-unix/X%d' % n).exists():
            n += 1
        self.display, self.width, self.height = ':%d' % n, width, height
        self.proc = subprocess.Popen(['Xwayland', self.display, '-geometry', '%dx%d' % (width, height), '-noreset', '-ac'], stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(100):
            if Path('/tmp/.X11-unix/X%d' % n).exists():
                break
            time.sleep(.1)
        time.sleep(.5)

    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()


def engine_env(display, extra=None):
    env = {**os.environ, 'DISPLAY': display, 'ALSOFT_DRIVERS': 'null', 'DM_SERVICE_PORT': 'dynamic'}
    env.pop('WAYLAND_DISPLAY', None)
    env.update(extra or {})
    return env


def proc_memory(pid):
    sys.path.insert(0, str(REPO / 'benchmarks/defold-1.14.1'))
    import importlib.util
    spec = importlib.util.spec_from_file_location('rb', REPO / 'benchmarks/defold-1.14.1/run-benchmark.py')
    rb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rb)
    smaps = rb.smaps_rollup(pid)
    drm = rb.drm_fdinfo(pid) or {}
    return dict(rss_kb=rb.status_kb(pid, 'VmRSS'), pss_kb=smaps.get('Pss'), drm_vram_kib=drm.get('vram_kib'), drm_gtt_kib=drm.get('gtt_kib'))


def run(family, scene, x, adapter='vulkan', vsync=1, hold=8, shot=None, memory=False, configs=(), env=None, wait_shot=2.5):
    """One engine run. Returns dict(log, probe lines, shot, memory, exit). x = NestedX of the wanted window size."""
    wait_display()
    d = WORK / family
    log = d / ('run_%s_%dx%d_%s.log' % (scene, x.width, x.height, adapter))
    cmd = [str(engine_path()), '--graphics-adapter=' + adapter, '--config=display.width=%d' % x.width, '--config=display.height=%d' % x.height,
           '--config=display.vsync=%d' % vsync, '--config=probe.canvas_scale=%s' % min(x.width / CANVAS[0], x.height / CANVAS[1]), '--config=probe.scene=' + scene, '--config=probe.family=' + family, '--config=probe.hold=%s' % hold,
           *['--config=' + c for c in configs], str(d / 'build/game.projectc')]
    result = dict(log=str(log.relative_to(REPO)))
    with log.open('w') as stream:
        proc = subprocess.Popen(cmd, stdout=stream, stderr=subprocess.STDOUT, env=engine_env(x.display, env), cwd=d, start_new_session=True)
        start = time.time()
        ready = False
        while time.time() - start < 45 and proc.poll() is None:
            if 'PROBE_READY' in log.read_text(errors='replace'):
                ready = True
                break
            time.sleep(.2)
        result['ready'] = ready
        if ready and shot:
            time.sleep(wait_shot)
            sh(['import', '-window', 'root', '-crop', '%dx%d+0+0' % (x.width, x.height), '+repage', str(shot)], env=engine_env(x.display))
            result['shot'] = str(shot)
        if ready and memory:
            time.sleep(max(0.0, 4.5 - (wait_shot if shot else 0)))
            result['memory'] = proc_memory(proc.pid)
        try:
            proc.wait(timeout=180)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, 15)
            proc.wait(timeout=10)
            result['timeout'] = True
    result['exit'] = proc.returncode
    text = log.read_text(errors='replace')
    result['errors'] = [l for l in text.splitlines() if re.search(r'ERROR|WARNING:GUI|WARNING:RESOURCE', l)][:12]
    result['probe'] = {}
    for line in text.splitlines():
        m = re.match(r'.*?PROBE_([A-Z_0-9]+) (\{.*\})\s*$', line)
        if m:
            result['probe'].setdefault(m.group(1), []).append(json.loads(m.group(2)))
    result['display_ok_after'] = display_ok()
    return result


# ----------------------------------------------------------------------------------------------------------------- analysis
def load_gray(path):
    return np.asarray(Image.open(path).convert('L'), dtype=np.float32) / 255.0


def calibrate(img, w, h):
    """Fit screen = origin + k * canvas from the four white squares. Returns (k, ox, oy, max_error_px) or None."""
    k0 = min(w / CANVAS[0], h / CANVAS[1])
    pts = []
    for mx, my in MARKERS:
        sx, sy = k0 * mx, h - k0 * my                         # the FIT canvas hangs at the bottom left of the window (1280x800: 80 px spare at the top)
        r = int(k0 * 16)
        x0, y0 = int(sx) - r, int(sy) - r
        tile = img[max(0, y0):y0 + 2 * r, max(0, x0):x0 + 2 * r]
        c = centroid(np.where(tile > 0.5, 1.0, 0.0))
        if c is None:
            return None
        pts.append((max(0, x0) + c[0] + .5, max(0, y0) + c[1] + .5, mx, my))
    a = np.array([[p[2] - 640, 1, 0] for p in pts] + [[-(p[3] - 360), 0, 1] for p in pts], dtype=np.float64)
    b = np.array([p[0] for p in pts] + [p[1] for p in pts], dtype=np.float64)
    (k, ox, oy), *_ = np.linalg.lstsq(a, b, rcond=None)
    err = float(np.abs(a @ np.array([k, ox, oy]) - b).max())
    return float(k), float(ox), float(oy), err


def crop_cell(img, cal, cell):
    k, ox, oy, _ = cal
    sx, sy = ox + k * (cell['cx'] - 640), oy - k * (cell['cy'] - 360)
    hw, hh = int(k * cell['w'] / 2), int(k * cell['h'] / 2)
    x0, y0 = int(round(sx)) - hw, int(round(sy)) - hh
    return img[y0:y0 + 2 * hh, x0:x0 + 2 * hw], k


def analyse_fidelity(shot, gui, w, h, scene):
    img = load_gray(shot)
    cal = calibrate(img, w, h)
    if cal is None:
        return dict(valid=False, reason='calibration markers not found')
    rows = []
    for cell in gui.cells:
        if cell['scene'] != scene:
            continue
        tile, k = crop_cell(img, cal, cell)
        px = cell['size'] * k
        truth = aligned_truth(GAME_FONTS / TTF[cell['role']], cell['glyph'], px, tile)
        st = glyph_stats(tile, truth, is_h=cell['glyph'] == 'H')
        rows.append(dict(role=cell['role'], size=cell['size'], glyph=cell['glyph'], px=round(px, 2), **st))
    return dict(valid=cal[3] < 1.5, scale=round(cal[0], 4), calibration_error_px=round(cal[3], 3), rows=rows)


def mean_of(rows, key, **where):
    vals = [r[key] for r in rows if r.get(key) is not None and all(r.get(a) == b for a, b in where.items())]
    return round(float(np.mean(vals)), 4) if vals else None


# ----------------------------------------------------------------------------------------------------------------- coverage
def cmap(path):
    """Set of code points a TrueType file maps (format 4 and 12 subtables), by plain struct parsing."""
    data = Path(path).read_bytes()
    count = struct.unpack('>H', data[4:6])[0]
    tables = {}
    for i in range(count):
        tag, _c, off, ln = struct.unpack('>4sIII', data[12 + 16 * i:28 + 16 * i])
        tables[tag.decode()] = (off, ln)
    base = tables['cmap'][0]
    _ver, n = struct.unpack('>HH', data[base:base + 4])
    points = set()
    for i in range(n):
        _pid, _eid, off = struct.unpack('>HHI', data[base + 4 + 8 * i:base + 12 + 8 * i])
        st = base + off
        fmt = struct.unpack('>H', data[st:st + 2])[0]
        if fmt == 4:
            segx2 = struct.unpack('>H', data[st + 6:st + 8])[0]
            seg = segx2 // 2
            ends = struct.unpack('>%dH' % seg, data[st + 14:st + 14 + segx2])
            starts = struct.unpack('>%dH' % seg, data[st + 16 + segx2:st + 16 + 2 * segx2])
            deltas = struct.unpack('>%dh' % seg, data[st + 16 + 2 * segx2:st + 16 + 3 * segx2])
            offs = struct.unpack('>%dH' % seg, data[st + 16 + 3 * segx2:st + 16 + 4 * segx2])
            for s, e, dl, ro, idx in zip(starts, ends, deltas, offs, range(seg)):
                for cp in range(s, e + 1):
                    if cp == 0xFFFF:
                        continue
                    if ro == 0:
                        gid = (cp + dl) & 0xFFFF
                    else:
                        pos = st + 16 + 3 * segx2 + 2 * idx + ro + 2 * (cp - s)
                        gid = struct.unpack('>H', data[pos:pos + 2])[0]
                        gid = (gid + dl) & 0xFFFF if gid else 0
                    if gid:
                        points.add(cp)
        elif fmt == 12:
            groups = struct.unpack('>I', data[st + 12:st + 16])[0]
            for g in range(groups):
                s, e, gid = struct.unpack('>III', data[st + 16 + 12 * g:st + 28 + 12 * g])
                points.update(range(s, e + 1))
    return points


def font_characters(role):
    src = read_font_def(role)
    chars = re.search(r'characters: "(.*)"\n?$', src, re.S).group(1)
    return set(chars.replace('\\"', '"').replace('\\\\', '\\'))


def coverage_report():
    """Which characters the shipped UI strings use, which the baked sets contain, which the TTFs can draw."""
    used = {}
    for p in list((REPO / 'game').rglob('*.lua')) + list((REPO / 'game').rglob('*.json')) + list((REPO / 'game').rglob('*.gui')):
        for ch in p.read_text(errors='replace'):
            if ord(ch) > 0x7e:
                used.setdefault(ch, set()).add(str(p.relative_to(REPO)))
    out = dict(non_ascii_in_game_sources={'U+%04X %s' % (ord(c), c): sorted(f)[:3] + (['... %d files' % len(f)] if len(f) > 3 else []) for c, f in sorted(used.items())})
    sets = {}
    for role in ('label', 'display'):
        cm = cmap(GAME_FONTS / TTF[role])
        baked = font_characters(role)
        sets[role] = dict(
            baked_characters=len(baked), ttf_glyphs=len(cm),
            ascii_32_126_in_ttf=all(c in cm for c in range(32, 127)),
            used_not_baked=[c for c in used if c not in baked], used_not_in_ttf=[c for c in used if ord(c) not in cm],
            specials_in_ttf={c: ord(c) in cm for c in '\u25cf\u25cb\u00d7\u0141\u2014\u2022\u2013\u201c\u201d\u00a7\u00a9\u2122'},
            latin_stress_in_ttf={c: ord(c) in cm for c in '\u0141\u017b\u00f3\u0142\u0107\u00d1\u00fa\u00c5\u00fc\u00df'},
            latin_stress_baked={c: c in baked for c in '\u0141\u017b\u00f3\u0142\u0107\u00d1\u00fa\u00c5\u00fc\u00df'})
    out['roles'] = sets
    # the sprint-2 pilot font was removed in package 18; its character set comes from git when the file is gone
    pilot_file = GAME_FONTS / 'hud_display_vector.font'
    text = pilot_file.read_text() if pilot_file.exists() else sh(['git', 'show', '0cebd23:game/ui/fonts/hud_display_vector.font'], cwd=REPO).stdout
    pilot = re.search(r'characters: "(.*)"', text).group(1)
    out['pilot_font_characters'] = pilot
    out['pilot_covers_place_strings'] = all(c in pilot for c in ''.join(NUMERALS) + 'STNDRH ')
    names = DRIVERS + TRACKS
    out['driver_and_track_names_ascii_only'] = all(all(ord(c) < 0x7f for c in n) for n in names)
    out['longest_name'] = max(names, key=len)
    return out


# ----------------------------------------------------------------------------------------------------------------- self test
def selftest():
    ok = True

    def check(name, cond, detail=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name + (' ' + str(detail) if detail else ''))
        ok = ok and bool(cond)

    ramp = [0, 0, 0.25, 0.75, 1, 1, 1, 0.75, 0.25, 0, 0]
    widths = edge_widths(ramp)
    check('edge_widths: both edges of a 0 .25 .75 1 ramp measure 2.2 px', len(widths) == 2 and all(abs(w - 2.2) < 0.05 for w in widths), widths)
    check('edge_widths: a hard step is narrower than 1 px', all(w <= 0.81 for w in edge_widths([0, 0, 0, 1, 1, 1, 0, 0])), edge_widths([0, 0, 0, 1, 1, 1, 0, 0]))
    check('contrast_ratio white on black is 21:1', abs(contrast_ratio(1.0, 0.0) - 21.0) < 1e-6)
    ttf = GAME_FONTS / TTF['label']
    t = truth_coverage(ttf, 'H', 40.0, (80, 80))
    bb = ink_bbox(t)
    check('truth_coverage: cap height of Lato Bold at 40 px is 0.7165 em = 28.7 px', bb and abs((bb[3] - bb[1]) - 28.66) <= 1.2, bb)
    shifted = truth_coverage(ttf, 'H', 40.0, (80, 80), (3.25, -2.0))
    aligned = aligned_truth(ttf, 'H', 40.0, shifted)
    st = glyph_stats(shifted, aligned, is_h=True)
    check('aligned_truth recovers a sub-pixel shifted rendering (error < 1 %)', st['err_rel'] is not None and st['err_rel'] < 0.01, st)
    blurred = np.asarray(Image.fromarray((shifted * 255).astype('uint8')).filter(__import__('PIL.ImageFilter', fromlist=['x']).GaussianBlur(1.2)), dtype=np.float32) / 255
    st2 = glyph_stats(blurred, aligned, is_h=True)
    check('a blurred copy has a larger error and wider edges', st2['err_rel'] > st['err_rel'] * 3 and st2['edge_m'] > st['edge_m'], (st['edge_m'], st2['edge_m'], st2['err_rel']))
    cm = cmap(GAME_FONTS / TTF['label'])
    check('cmap parser: ASCII and the bullet are mapped, the private use area is not', all(c in cm for c in range(32, 127)) and 0x2022 in cm and 0xE000 not in cm)
    check('cmap parser: Latin-1 letters and Latin Extended-A are mapped, CJK is not', all(c in cm for c in (0xE9, 0xFC, 0xDF, 0xF1, 0x141)) and 0x4E2D not in cm)
    g = build_gui('vec')
    check('gui has fidelity cells for both roles', {c['scene'] for c in g.cells} == {'fid_label', 'fid_display'}, len(g.cells))
    check('every font family writes a .font', all(font_text(r, f) for r in ('label', 'display') for f in FAMILIES))
    check('vec fonts carry no effect data, vecfx the game outline', 'outline_alpha: 0.0' in font_text('label', 'vec') and 'outline_alpha: 0.85' in font_text('label', 'vecfx'))
    check('vec fonts keep the baked character set of the SDF font', font_characters('label') == set(re.search(r'characters: "(.*)"\n', font_text('label', 'vec')).group(1).replace('\\"', '"').replace('\\\\', '\\')))
    print('SELFTEST', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


# ----------------------------------------------------------------------------------------------------------------- commands
def save(out, name, data):
    out.mkdir(parents=True, exist_ok=True)
    (out / name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n')


def need_build(families=FAMILIES):
    sizes, guis = {}, {}
    for f in families:
        _d, guis[f], sizes[f] = build(f)
    return guis, sizes


def cmd_fidelity(a):
    if a.reanalyse:       # no engine: analyse the pictures that are already in --shots (reproducible from the committed images)
        guis, sizes = {f: build_gui(f) for f in FAMILIES}, None
    else:
        guis, sizes = need_build()
    result = dict(compiled_bytes=sizes, runs={})
    SHOTS.mkdir(parents=True, exist_ok=True)
    for size in a.sizes:
        w, h = (int(v) for v in size.split('x'))
        x = None if a.reanalyse else NestedX(w, h)
        try:
            for scene in ('fid_label', 'fid_display'):
                for family in FAMILIES:
                    shot = SHOTS / ('fid__%s__%s__%s.png' % (size, scene, family))
                    r = dict(shot=str(shot), exit=0, errors=[])
                    if not a.reanalyse:
                        for attempt in range(2):
                            r = run(family, scene, x, shot=shot)
                            if r['display_ok_after']:
                                break
                    r['analysis'] = analyse_fidelity(shot, guis[family], w, h, scene) if r.get('shot') else None
                    result['runs']['%s/%s/%s' % (size, scene, family)] = r
                    print(size, scene, family, 'exit', r['exit'], 'valid', (r['analysis'] or {}).get('valid'), 'errors', len(r['errors']), flush=True)
        finally:
            if x:
                x.close()
    save(a.out, 'fidelity.json', result)


def diff_stats(a_path, b_path, bg):
    a, b = load_gray(a_path), load_gray(b_path)
    ink = (np.abs(a - bg) > 0.04) | (np.abs(b - bg) > 0.04)
    d = np.abs(a - b)
    return dict(ink_px=int(ink.sum()), mean_abs_diff_on_ink=round(float(d[ink].mean()), 4), frac_ink_px_differing_over_16_255=round(float((d[ink] > 16 / 255).mean()), 4),
                max_abs_diff=round(float(d.max()), 3))


def _dilate(mask, r):
    m = mask.copy()
    for _ in range(r):
        n = m.copy()
        n[1:, :] |= m[:-1, :]
        n[:-1, :] |= m[1:, :]
        n[:, 1:] |= m[:, :-1]
        n[:, :-1] |= m[:, 1:]
        m = n
    return m


def halo_stats(paths, bg_rgb=HUD_BG, radius=4):
    """Stray pixels: pixels that differ from the flat background by >= 1.5/255 although they lie more than `radius` px away from any glyph,
    outline, extrusion or drop-copy pixel (>= 20/255) of ANY variant. A correct renderer leaves none. paths = {family: png}."""
    bg = np.array(bg_rgb) * 255
    dev = {f: np.abs(np.asarray(Image.open(p).convert('RGB'), dtype=np.float32) - bg).max(axis=2) for f, p in paths.items()}
    near = _dilate(np.any([v >= 20 for v in dev.values()], axis=0), radius)
    out = {}
    for f, v in dev.items():
        far = (~near) & (v >= 1.5)
        out[f] = dict(stray_pixels=int(far.sum()), max_deviation_of_255=round(float(v[far].max()), 1) if far.any() else 0.0)
    return out


def side_by_side(paths, out, crop=None, zoom=1):
    imgs = [Image.open(p).convert('RGB') for p in paths]
    if crop:
        imgs = [i.crop(crop) for i in imgs]
    if zoom != 1:
        imgs = [i.resize((i.width * zoom, i.height * zoom), Image.NEAREST) for i in imgs]
    wd = sum(i.width for i in imgs) + 8 * (len(imgs) - 1)
    canvas = Image.new('RGB', (wd, imgs[0].height), (255, 0, 255))
    x0 = 0
    for i in imgs:
        canvas.paste(i, (x0, 0))
        x0 += i.width + 8
    canvas.save(out)


def cmd_scene(a, scene):
    guis, sizes = need_build()
    result = dict(runs={})
    SHOTS.mkdir(parents=True, exist_ok=True)
    for size in a.sizes:
        w, h = (int(v) for v in size.split('x'))
        x = NestedX(w, h)
        try:
            shots = {}
            for family in FAMILIES:
                shots[family] = SHOTS / ('%s__%s__%s.png' % (scene, size, family))
                for attempt in range(2):
                    r = run(family, scene, x, shot=shots[family])
                    if r['display_ok_after']:
                        break
                result['runs']['%s/%s' % (size, family)] = r
                print(scene, size, family, 'exit', r['exit'], 'errors', len(r['errors']), flush=True)
            bg = HUD_BG[0] * .299 + HUD_BG[1] * .587 + HUD_BG[2] * .114 if scene == 'hud' else 0.0
            if scene in ('strings', 'wrap'):
                bg = (.047 * .299 + .07 * .587 + .133 * .114)
            result['runs'][size + '/diff_sdf_vec'] = diff_stats(shots['sdf'], shots['vec'], bg)
            result['runs'][size + '/diff_sdf_vecfx'] = diff_stats(shots['sdf'], shots['vecfx'], bg)
            result['runs'][size + '/diff_vec_vecfx'] = diff_stats(shots['vec'], shots['vecfx'], bg)
            if scene == 'hud':
                result['runs'][size + '/stray_pixels'] = halo_stats(shots)
            side_by_side([shots['sdf'], shots['vecfx']], SHOTS / ('%s__%s__sdf-left_vecfx-right.png' % (scene, size)))
        finally:
            x.close()
    save(a.out, scene + '.json', result)


def cmd_cost(a):
    guis, sizes = need_build()
    result = dict(runs=[])
    for size in a.sizes:
        w, h = (int(v) for v in size.split('x'))
        x = NestedX(w, h)
        try:
            for rep in range(a.reps):
                fams = tuple(a.families or FAMILIES)
                for family in (fams if rep % 2 == 0 else fams[::-1]):
                    for attempt in range(3):
                        r = run(family, 'cost', x, vsync=0, hold=120, configs=['probe.frames=%d' % a.frames, 'probe.warm=240', 'probe.changing=%d' % a.changing])
                        if r['display_ok_after'] and r['probe'].get('COST'):
                            break
                    cost = (r['probe'].get('COST') or [None])[0]
                    result['runs'].append(dict(size=size, rep=rep, family=family, changing=a.changing, cost=cost, errors=r['errors'], exit=r['exit']))
                    print('cost', size, rep, family, cost and round(cost['dt_ms']['mean'], 3), cost and round(cost['cpu_ms']['mean'], 3), flush=True)
        finally:
            x.close()
    save(a.out, 'cost_c%d_%s_%s.json' % (a.changing, '-'.join(a.families or FAMILIES), '-'.join(a.sizes)), result)


def cmd_memory(a):
    guis, sizes = need_build()
    result = dict(compiled_bytes=sizes, runs=[])
    x = NestedX(1280, 800)
    try:
        for rep in range(a.reps):
            for family in (FAMILIES if rep % 2 == 0 else FAMILIES[::-1]):
                r = run(family, 'idle', x, hold=8, memory=True, wait_shot=0)
                result['runs'].append(dict(family=family, rep=rep, memory=r.get('memory'), errors=r['errors'], exit=r['exit']))
                print('memory', rep, family, r.get('memory'), flush=True)
    finally:
        x.close()
    save(a.out, 'memory.json', result)


def ink_rows(region, level=0.4):
    """(bbox (x0, y0, x1, y1) or None, list of text line extents (y0, y1) found by row projection)."""
    mask = region >= level
    rows = np.nonzero(mask.any(axis=1))[0]
    if len(rows) == 0:
        return None, []
    lines, start, prev = [], rows[0], rows[0]
    for r in rows[1:]:
        if r - prev > 3:                      # a gap of more than 3 empty pixel rows separates two lines (outline/descender safe at these sizes)
            lines.append((int(start), int(prev) + 1))
            start = r
        prev = r
    lines.append((int(start), int(prev) + 1))
    cols = np.nonzero(mask.any(axis=0))[0]
    return (int(cols.min()), int(rows.min()), int(cols.max()) + 1, int(rows.max()) + 1), lines


def cmd_layout(a):
    """Rendered layout of the strings and wrap scenes from the existing pictures (no engine): ink width/height, line count and the start of
    every line, SDF against vector, in canvas units. The pictures are white text on one flat colour, so a threshold on the grey value is exact."""
    gui = build_gui('sdf')
    result = dict(windows={})
    for size in a.sizes:
        w, h = (int(v) for v in size.split('x'))
        per = {}
        for scene in ('strings', 'wrap'):
            imgs = {f: load_gray(SHOTS / ('%s__%s__%s.png' % (scene, size, f))) for f in FAMILIES}
            cal = calibrate(imgs['sdf'], w, h)
            k, ox, oy, _ = cal
            items = [s for s in gui.strings if s['scene'] == scene]
            for s in items:
                if scene == 'strings':
                    near = [o['cx'] for o in items if o is not s and abs(o['cy'] - s['cy']) < 40 and o['cx'] > s['cx'] + 20]
                    x0c, x1c = s['cx'] - 6, (min(near) - 10 if near else 1250)
                    y0c, y1c = s['cy'] + s['size'] * 0.85, s['cy'] - s['size'] * 0.85
                else:
                    x0c, x1c = s['cx'] - 4, s['cx'] + s['width'] + 4
                    y0c, y1c = (s['cy'] + 200, s['cy'] - 200) if s['size'] == 22 else (s['cy'] + 120, s['cy'] - 120)
                px0, px1 = int(round(ox + k * (x0c - 640))), int(round(ox + k * (x1c - 640)))
                py0, py1 = int(round(oy - k * (y0c - 360))), int(round(oy - k * (y1c - 360)))
                row = dict(text=s['text'][:40], role=s['role'], size=s['size'], width=s.get('width'))
                for f in FAMILIES:
                    region = imgs[f][max(0, py0):py1, max(0, px0):px1]
                    bbox, lines = ink_rows(region)
                    row[f] = dict(w=round((bbox[2] - bbox[0]) / k, 2), h=round((bbox[3] - bbox[1]) / k, 2), left=round(bbox[0] / k, 2), lines=len(lines),
                                  line_widths=None) if bbox else None
                per.setdefault(scene, []).append(row)
        result['windows'][size] = per
    save(a.out, 'layout.json', result)
    for size, per in result['windows'].items():
        worst = {'w': 0.0, 'h': 0.0, 'left': 0.0}
        lines_equal = True
        for scene, rows in per.items():
            for r in rows:
                if not (r['sdf'] and r['vecfx']):
                    continue
                for key in worst:
                    worst[key] = max(worst[key], abs(r['sdf'][key] - r['vecfx'][key]))
                lines_equal &= r['sdf']['lines'] == r['vecfx']['lines']
        print(size, 'largest |sdf-vecfx| difference (canvas units): width %.2f height %.2f left %.2f; line counts equal: %s' % (worst['w'], worst['h'], worst['left'], lines_equal))


def cmd_drawcalls(a):
    """Engine profiler overlay (@system:toggle_profile) in the HUD composition, SDF against vector: the DrawCalls line is read by eye from the
    pictures (no repository tool reads it, see 10-performance.md A5). The overlay itself is a constant in both variants."""
    need_build()
    result = dict(runs={})
    SHOTS.mkdir(parents=True, exist_ok=True)
    x = NestedX(1280, 800)
    try:
        for scene in ('hud', 'strings', 'cost'):
            for family in FAMILIES:
                shot = SHOTS / ('drawcalls__%s__%s.png' % (scene, family))
                r = run(family, scene, x, shot=shot, hold=10, wait_shot=4, configs=['probe.profile=1'])
                result['runs']['%s/%s' % (scene, family)] = dict(shot=str(shot), exit=r['exit'], errors=r['errors'])
                print('drawcalls', scene, family, 'exit', r['exit'], flush=True)
    finally:
        x.close()
    save(a.out, 'drawcalls_pictures.json', result)


def cmd_opengl(a):
    guis, sizes = need_build()
    result = dict(runs={})
    SHOTS.mkdir(parents=True, exist_ok=True)
    x = NestedX(1280, 800)
    try:
        for label, env in (('opengl_radeonsi', {}), ('opengl_llvmpipe_software', {'LIBGL_ALWAYS_SOFTWARE': '1', 'GALLIUM_DRIVER': 'llvmpipe'})):
            for family in FAMILIES:
                shot = SHOTS / ('hud_%s__%s.png' % (label, family))
                r = run(family, 'hud', x, adapter='opengl', shot=shot, env=env, hold=14, wait_shot=6)
                result['runs']['%s/%s' % (label, family)] = r
                print(label, family, 'exit', r['exit'], 'errors', len(r['errors']), flush=True)
            result['runs'][label + '/stray_pixels'] = halo_stats({f: SHOTS / ('hud_%s__%s.png' % (label, f)) for f in FAMILIES})
            if (SHOTS / ('hud_%s__sdf.png' % label)).exists() and (SHOTS / ('hud_%s__vecfx.png' % label)).exists():
                result['runs'][label + '/diff_sdf_vecfx'] = diff_stats(SHOTS / ('hud_%s__sdf.png' % label), SHOTS / ('hud_%s__vecfx.png' % label), HUD_BG[0] * .299 + HUD_BG[1] * .587 + HUD_BG[2] * .114)
    finally:
        x.close()
    save(a.out, 'opengl.json', result)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['selftest', 'build', 'fidelity', 'hud', 'strings', 'wrap', 'cost', 'memory', 'coverage', 'opengl', 'drawcalls', 'layout'])
    p.add_argument('--sizes', nargs='+', default=['1280x800', '1280x720', '1920x1080'])
    p.add_argument('--reps', type=int, default=3)
    p.add_argument('--frames', type=int, default=1500)
    p.add_argument('--families', nargs='+', choices=FAMILIES, help='cost: restrict to these font families')
    p.add_argument('--changing', type=int, default=60, help='cost: label nodes whose text changes every frame (0 = static)')
    p.add_argument('--reanalyse', action='store_true', help='fidelity: analyse the existing pictures, start no engine')
    p.add_argument('--shots', type=Path, default=SHOTS)
    p.add_argument('--out', type=Path, default=OUT)
    a = p.parse_args()
    globals()['SHOTS'] = a.shots
    if a.command == 'selftest':
        return selftest()
    if a.command == 'build':
        for f in FAMILIES:
            _d, _g, sizes = build(f)
            print(f, json.dumps(sizes))
        return 0
    if a.command == 'coverage':
        report = coverage_report()
        save(a.out, 'coverage.json', report)
        print(json.dumps(report, indent=1, ensure_ascii=False))
        return 0
    if a.command == 'fidelity':
        cmd_fidelity(a)
    elif a.command in ('hud', 'strings', 'wrap'):
        cmd_scene(a, a.command)
    elif a.command == 'cost':
        cmd_cost(a)
    elif a.command == 'memory':
        cmd_memory(a)
    elif a.command == 'opengl':
        cmd_opengl(a)
    elif a.command == 'drawcalls':
        cmd_drawcalls(a)
    elif a.command == 'layout':
        cmd_layout(a)
    return 0


if __name__ == '__main__':
    sys.exit(main())
