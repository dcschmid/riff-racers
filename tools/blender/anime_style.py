"""Shared authored normals, palette and emission for the anime-arcade presentation.

COLOR_0 alpha is opaque surface data (0=emissive, .5=metal, .75=satin, 1=matte).
Semantic names select emission; saturated body/clothing colors stay lit.
"""
import bpy, bmesh, math
from metal_kit_geometry import point

VERSION = 2
# Explicit semantic surface groups, including the combined circuit's generated parts.
EMISSIVE = ('hot-vent', 'hot-end', 'tower-strike', 'amber-lens', 'amber-pick',
 'solo-string', 'solo-six-strings', 'solo-waveform', 'solo-neon', 'solo-light',
 'solo-center', 'pipe-warning', 'finish-amber', 'iron-chorus-crown',
 'stage-chorus-strike', 'stage-canopy-amber', 'stage-light-wall', 'waveform-cell', 'ambient-spark',
 'light-baton', 'distant-rig-light', 'service-amber-slot', 'boost-lip',
 'boost-platform', 'ramp-edge', 'exhaust-rim', 'wing-riff',
 'stage-footlight', 'par-lens', 'hall-window-lit', 'hall-clerestory', 'aviation-light',
 # Expanded circuit modules: pistons, screens, tunnel, gantry, spotlights, portals, doors.
 'piston-warning', 'screen-cell', 'tunnel-light', 'amp-glow', 'door-hazard', 'spot-lens',
 'portal-light', 'furnace-glow', 'stage-glow',
 # Metal World 1 tracks: signal lamps, neon accents, fire/frost glows, belt and press lights.
 'razor-neon', 'beacon-lens', 'gate-lamp', 'brake-led', 'ember-glow', 'fire-glow', 'frost-glow', 'rune-glow',
 'belt-light', 'press-lamp', 'window-glow', 'chain-glow')
# Preserve large dark housings while separating blue-grey steel from their backdrop.
PALETTE = [((.08,.09,.13),(.10,.13,.20)), ((.155,.18,.215),(.20,.25,.34)),
 ((.33,.38,.45),(.40,.48,.60)), ((.54,.59,.66),(.62,.70,.79)),
 ((.025,.03,.045),(.035,.045,.075)), ((.24,.28,.34),(.30,.37,.47)),
 ((.105,.11,.135),(.105,.125,.18)), ((.135,.15,.185),(.16,.185,.235))]

def color_surface(obj, color, emission=False, response=1.0):
    attr=obj.data.color_attributes.get('Color') or obj.data.color_attributes.new(
        name='Color',type='FLOAT_COLOR',domain='CORNER')
    for v in attr.data: v.color=(*color[:3],0.0 if emission else response)
    obj['surface_emissive']=emission
    obj['surface_response']=response
    return obj

def smooth(obj, angle=math.radians(45), weighted=False):
    """Round shallow edges, split authored hard corners, retain broad planar faces."""
    bm=bmesh.new(); bm.from_mesh(obj.data)
    for f in bm.faces: f.smooth=True
    for e in bm.edges:
        e.smooth=len(e.link_faces)==2 and e.calc_face_angle(0)<angle
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    if weighted:
        bpy.context.view_layer.objects.active=obj
        mod=obj.modifiers.new('Broad surface normals','WEIGHTED_NORMAL')
        mod.keep_sharp=True; mod.weight=50
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj

def polish_surface(obj):
    """Idempotent treatment for existing authored modular geometry."""
    if obj.get('anime_style')==VERSION: return
    attr=obj.data.color_attributes.get('Color') or obj.data.color_attributes.active_color
    if attr:
        emit=bool(obj.get('surface_emissive',False)) or any(n in obj.name.lower() for n in EMISSIVE)
        # Existing Wall of Sound uses its own descriptive names and material slots.
        material_emission={i for i,m in enumerate(obj.data.materials) if m and
                           any(n in m.name.lower() for n in ('orange','amber','emissive'))}
        for p in obj.data.polygons:
            for idx in p.loop_indices:
                v=attr.data[idx if attr.domain=='CORNER' else obj.data.loops[idx].vertex_index]
                rgb=tuple(v.color[:3])
                for old,new in PALETTE:
                    if max(abs(a-b) for a,b in zip(rgb,old))<.002:
                        rgb=new;break
                # Existing 0/1 assets remain compatible; only original named parts
                # receive authored surface responses. No extra runtime material.
                response=obj.get('surface_response',1.0)
                name=obj.name.lower()
                if response==1.0:
                    if any(n in name for n in ('hair','fringe','braid','eye','skin','neck','head')):response=.75
                    if any(n in name for n in ('body','fender','nose-stripe','speed-stripe')):response=.75
                    if any(max(abs(a-b) for a,b in zip(rgb,c))<.003 for c in ((.40,.48,.60),(.62,.70,.79))):response=.5
                v.color=(*rgb,0 if emit or p.material_index in material_emission or v.color[3]<.1 else response)
    smooth(obj,angle=math.pi if obj.get('smooth_volume') else math.radians(45),
           weighted=not obj.get('smooth_volume',False))
    obj['anime_style']=VERSION

def ellipsoid(name, center, radius, color, scale=(1,1,1), segments=16, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=rings,radius=radius)
    obj=bpy.context.object;obj.name='VIS_'+name
    for v in obj.data.vertices:
        v.co=point(tuple(center[i]+v.co[i]*scale[i] for i in range(3)))
    for c in list(obj.users_collection): c.objects.unlink(obj)
    bpy.context.scene.collection.children[0].objects.link(obj)
    for uv in list(obj.data.uv_layers):obj.data.uv_layers.remove(uv)
    obj.data.materials.append(bpy.data.materials['Surface']);color_surface(obj,color)
    obj['smooth_volume']=True
    smooth(obj,angle=math.pi)
    return obj
