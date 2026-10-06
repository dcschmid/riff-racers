"""Build Mika's reviewable, editable full-body source and seated export pose."""
import bpy
from mika_body import torso,limbs
from mika_head import build_head
from mika_hair import build_hair
from mika_rig import make_rig,poses
from mika_style import HEAD_DROP,pony_y,asset_part

def build_driver():
    torso();limbs();build_head();build_hair()
    # Shorten the exposed neck while preserving the tail's clearance over the seat.
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH':continue
        bone=obj.get('deform_bone')
        obj['asset_part']=asset_part(obj)
        for vertex in obj.data.vertices:
            if bone=='head':vertex.co.z-=HEAD_DROP
            elif bone=='pony':vertex.co.z=pony_y(vertex.co.z)
    from mika_clothing import refine_forms,preview_material
    refine_forms(bpy.context.scene)
    from mika_hands import scale_hands
    scale_hands(bpy.context.scene)
    for obj in bpy.context.scene.objects:
        if obj.type=='MESH':obj['asset_part']=asset_part(obj)
    poses(make_rig());preview_material(bpy.context.scene)
    scene=bpy.context.scene
    scene['origin_mode']='seat/hip pivot'
    scene['character']='Mika Blaze; Player 1; adult anime racing streetwear'
    scene['standing_height_m']=1.66
    scene['head_ratio']=6.60
    scene['reference']='assets/blender/references/mika-blaze.png; user-provided design guidance, no raster embedded'
    scene['paint_contract']='Opaque Surface; COLOR_0 alpha encodes surface response, never transparency'
    scene['style']='Mika Blaze Golden Sample Round 2; curved anatomy and clothing, baked seated runtime'
    scene['quality_status']='pending visual approval'
    scene.display.shading.color_type='VERTEX'
