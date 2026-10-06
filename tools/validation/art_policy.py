"""Production guidance, never geometry rejection criteria. Authority: docs/art-style.md."""
STYLE = 'Premium Stylized Low-Poly Anime Racing'
# Rendered triangles per individual LOD0 asset; kart excludes separately instanced wheels.
PREFERRED = {
    'drivers': (15000, 30000), 'karts': (20000, 40000), 'wheels': (2000, 6000),
    'tiny-prop': (100, 2000), 'medium-prop': (1000, 10000),
    'hero-prop': (5000, 40000), 'architecture': (3000, 50000),
    'vegetation': (500, 15000), 'landmark': (10000, 100000),
    'set-piece': (20000, 200000),
}
REDUCTION_DEFAULT = None  # LOD generation must be explicitly requested on duplicates.


def guidance(category, triangles, lod=0):
    """No preferred range is a hard limit, including unusually large assets."""
    if triangles <= 0:
        raise ValueError('Rendered mesh is empty')
    preferred = PREFERRED.get(category) if lod == 0 else None
    warnings = []
    if preferred and triangles > preferred[1] * 2:
        warnings.append('Unexpected geometry growth: review evaluated modifiers and profile the scene')
    return dict(category=category, lod=lod, triangles=triangles,
                preferred_range=preferred, warnings=warnings)


def check_modifier(kind, lod=0, reduction_requested=False):
    """A reducer may only operate on a deliberate, separate reduced LOD."""
    if kind in ('DECIMATE', 'REMESH', 'WELD') and not (lod > 0 and reduction_requested):
        raise ValueError(kind + ' is forbidden on automatic LOD0 export; use a separate reviewed LOD')
    if kind == 'NODES':
        raise ValueError('Geometry Nodes must be explicitly baked and visually reviewed before export')
