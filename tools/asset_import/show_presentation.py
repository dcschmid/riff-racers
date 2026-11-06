"""Native show resources referencing the existing, unchanged character meshes."""
import json

DRIVERS=('mika-blaze','kira-pulse','tex-rivers','nia-solara','rhythm-kaur','zoe-volt','jax-monroe')

def artifacts():
    out={};components='components { id: "script" component: "/game/ui/presentation/scene.script" }\n'
    for slug in DRIVERS:
        stem='game/ui/presentation/'+slug
        mesh='/assets/processed/drivers/'+slug+'.glb'
        out[stem+'.model']=f'mesh: "{mesh}"\nskeleton: "{mesh}"\nmaterials {{ name: "Surface" material: "/game/render/mika_skinned.material" }}\nanimations: "/{stem}.animationset"\ndefault_animation: "stand_idle"\n'
        clips=[f'/assets/processed/drivers/{slug}-animations/stand_idle.glb']
        clips += [f'/assets/processed/presentation/{slug}/{clip}.glb' for clip in ('trophy_raise','trophy_hold')]
        out[stem+'.animationset']=''.join(f'animations {{ animation: "{p}" }}\n' for p in clips)
        out[stem+'.go']=f'components {{ id: "model" component: "/{stem}.model" }}\n'
        out[stem+'.factory']=f'prototype: "/{stem}.go"\n'
        components+=f'components {{ id: "{slug.replace("-","_")}" component: "/{stem}.factory" }}\n'
    for name,slug in [('stage','championship-stage'),('trophy','championship-trophy')]:
        stem='game/ui/presentation/'+name
        out[stem+'.model']=f'mesh: "/assets/processed/presentation/{slug}.glb"\nmaterials {{ name: "Surface" material: "/game/render/lowpoly.material" }}\n'
        out[stem+'.go']=f'components {{ id: "model" component: "/{stem}.model" }}\n'
        out[stem+'.factory']=f'prototype: "/{stem}.go"\n'
        components+=f'components {{ id: "{name}" component: "/{stem}.factory" }}\n'
    out['game/ui/presentation/show.collection']='name: "presentation"\ninstances { id: "post" prototype: "/game/render/post.go" }\ninstances { id: "camera" prototype: "/game/main/camera.go" }\nembedded_instances { id: "controller" data: '+json.dumps(components)+' }\n'
    out['game/app/presentation.collectionproxy']='collection: "/game/ui/presentation/show.collection"\nexclude: false\n'
    return out
