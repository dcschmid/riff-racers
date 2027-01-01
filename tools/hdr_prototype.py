#!/usr/bin/env python3
"""HDR environment prototype (Sprint 6.5, package 6.5.10): puts it into a COPY of the game, the project itself stays as it is.
Results, rules and the reason why it is not part of the game: docs/engineering/defold-1.14.2/hdr-lighting.md

  D=~/dev/riff-hdr; mkdir -p $D && git ls-files -z | xargs -0 cp -r --reflink=auto --parents -t $D
  python3 tools/hdr_prototype.py $D && (cd $D && ./tools/defold build)

Switches of the copy (debug engine, --config=...): racing.hdr_env=off (as shipped) | ldr | f16 | f32 | cycle (all in turn, prints the frame time of each) |
auto (by quality tier); racing.hdr_env_strength=1, racing.hdr_env_lod=3; racing.hdr_env_nofloat=1 as if the driver had no float textures.
--no-shader leaves the shader as it is (to measure what the switched-off prototype costs). Needs numpy and Pillow (.cache/ui-qa/bin/python)."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) < 2 or sys.argv[1].startswith('-'): sys.exit(__doc__)
G = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(G/'tools/render_audit'))
if G == ROOT or (G/'.git').exists(): sys.exit('only for a copy without .git, never for the project itself')
if (G/'game/render/hdr_proto').exists(): sys.exit('the prototype is already in this copy')
import types
skyboxes = types.ModuleType('skyboxes'); text = (G/'tools/render_audit/skyboxes.py').read_text(); skyboxes.__file__ = str(G/'tools/render_audit/skyboxes.py')
exec(compile(text[:text.index('\nSKIES = ')], 'skyboxes.py', 'exec'), skyboxes.__dict__)          # only the painters: the table at the end of the file names a function that does not exist
W = 512; P = G/'game/render/hdr_proto'; P.mkdir()
def write_hdr(path, rgb):
    """Radiance .hdr (RGBE, uncompressed scan lines)."""
    top = rgb.max(2); m, e = np.frexp(top); k = np.where(top > 1e-32, m*256/np.maximum(top, 1e-32), 0)
    out = np.zeros(rgb.shape[:2]+(4,), 'u1'); out[..., :3] = np.clip(np.floor(rgb*k[..., None]+.5), 0, 255); out[..., 3] = np.where(top > 1e-32, e+128, 0)
    path.write_bytes(b'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n' % rgb.shape[:2]+out.tobytes())
def sub(f, *pairs):
    p = G/f; s = p.read_text()
    for a, b in pairs: assert s.count(a) == 1, (f, a[:70], s.count(a)); s = s.replace(a, b)
    p.write_text(s)
# ---- the picture: the project's own Razorline sky as a panorama, its light sources at their real strength. Same colour space as the game: display values, 1 = white of the screen
def panorama(w):
    s = 2; az = (np.arange(w*s)+.5)/(w*s)*2*np.pi-np.pi; el = np.pi/2-(np.arange(w*s//2)+.5)/(w*s//2)*np.pi; A, E = np.meshgrid(az, el)
    d = np.stack([np.cos(E)*np.sin(A), np.sin(E), np.cos(E)*np.cos(A)], -1); c = np.clip(skyboxes.razorline_dusk(d), 0, None)
    moon = np.array([np.cos(np.arcsin(skyboxes.MOON[1]))*np.sin(skyboxes.MOON[0]), skyboxes.MOON[1], np.cos(np.arcsin(skyboxes.MOON[1]))*np.cos(skyboxes.MOON[0])]); c[np.arccos(np.clip(d@moon, -1, 1)) < .080] *= 7
    for k in range(16):                                                            # floodlight heads of the arena: 16 banks of lamps, 14 to 22 degrees up
        a = -np.pi+(k+.5)*np.pi/8; bank = (np.abs((A-a+np.pi) % (2*np.pi)-np.pi) < .075) & (np.abs(E-np.radians(14+8*(k % 2))) < .022); c[bank] = np.array([1.0, .86, .66])*18
    low = E < -.02; c[low] = c[low]*.55+np.array([.05, .03, .06])
    return c.reshape(w//2, s, w, s, 3).mean((1, 3))
pic = np.minimum(panorama(W), 64)                                               # a value above 65504 would be NaN in RGBA16F
write_hdr(P/'env_f16.hdr', pic); write_hdr(P/'env_f32.hdr', pic); Image.fromarray((np.clip(pic, 0, 1)*255+.5).astype('u1')).save(P/'env_ldr.png')
print('panorama %dx%d, brightest %.1f, above white %.2f %%, mean %.3f, mean after clipping %.3f' % (W, W//2, pic.max(), (pic.max(2) > 1).mean()*100, pic.mean(), np.clip(pic, 0, 1).mean()))
# ---- texture profiles: Defold's own two rules plus the prototype's
base = 'os: OS_ID_GENERIC formats { format: TEXTURE_FORMAT_%s compressor: "Uncompressed" compressor_preset: "UNCOMPRESSED" }'
(G/'game/render/hdr_proto/proto.texture_profiles').write_text(''.join('path_settings { path: "%s" profile: "%s" }\n' % x for x in (('/game/render/hdr_proto/env_f16.hdr', 'F16'), ('**/*.hdr', 'F32'), ('/game/render/hdr_proto/env_ldr.png', 'LDR'), ('**', 'Default')))
    +'profiles { name: "Default" platforms { os: OS_ID_GENERIC formats { format: TEXTURE_FORMAT_RGBA compression_level: BEST } mipmaps: false } }\n'
    +''.join('profiles { name: "%s" platforms { %s mipmaps: true premultiply_alpha: false } }\n' % (n, base % f) for n, f in (('F16', 'RGBA16F'), ('F32', 'RGBA32F'), ('LDR', 'RGBA'))))
sub('game.project', ('[physics]\ntype = 3D', '[graphics]\ntexture_profiles = /game/render/hdr_proto/proto.texture_profiles\n\n[physics]\ntype = 3D'))
# ---- the textures are loaded only when they are wanted: one factory each, load_dynamically
(P/'env.script').write_text('''go.property("env",resource.texture())
function init(self)
    local proto=require "game.render.hdr_proto.env"
    local info=resource.get_texture_info(self.env)
    proto.loaded(self.env,info)
end
''')
for v, f in (('ldr', 'env_ldr.png'), ('f16', 'env_f16.hdr'), ('f32', 'env_f32.hdr')):
    (P/(v+'.script')).write_text((P/'env.script').read_text().replace('resource.texture()', 'resource.texture("/game/render/hdr_proto/%s")' % f).replace('proto.loaded(', 'proto.loaded("%s",' % v))
    (P/(v+'.go')).write_text('components { id: "env" component: "/game/render/hdr_proto/%s.script" }\n' % v)
    (P/(v+'.factory')).write_text('prototype: "/game/render/hdr_proto/%s.go"\nload_dynamically: true\n' % v)
(P/'env.script').unlink()
(P/'env.lua').write_text('''-- Prototype: one environment texture for the reflections of metal and paint, bound once for the whole world pass.
local M={have={},failed={}}
local config=require("game.core.build_info").dev_config
local want=config("racing.hdr_env","off")
local floats=graphics.TEXTURE_FORMAT_RGBA16F~=nil and config("racing.hdr_env_nofloat","0")~="1"
local CYCLE={"off","ldr","f16","f32"}
M.needs=want=="cycle" and {"ldr","f16","f32"} or want=="auto" and {} or want~="off" and {want} or {}
if not floats then for i,v in ipairs(M.needs) do if v~="ldr" then M.needs[i]="ldr" end end;if want=="f16" or want=="f32" then want="ldr" end;print("HDR_ENV no float textures, using the 8-bit picture") end
local params=vmath.vector4(0,tonumber(config("racing.hdr_env_lod","3")) or 3,tonumber(config("racing.hdr_env_strength","1")) or 1,1)
function M.request(variant) M.asked=variant end                      -- asks the loader for a variant (auto)
function M.loaded(variant,texture,info)
    print(string.format("HDR_ENV loaded %s %dx%d mips=%d format=%s",variant,info.width,info.height,info.mipmaps or 0,tostring(info.format)))
    if info.width<2 then M.failed[variant]=true;print("HDR_ENV "..variant.." is not supported here, blank texture");if variant~="ldr" then M.asked="ldr" end;return end
    M.have[variant]=info.handle             -- the number: with the name of the resource render.enable_texture ends the engine (1.14.2)
end
local function pick(quality)
    if want=="auto" then
        local wish=(quality.reflections or 0)<1 and "off" or (quality.hdr and floats and not M.failed.f16) and "f16" or "ldr"
        if wish~="off" and not M.have[wish] then M.asked=wish end
        return wish
    end
    if want~="cycle" then return M.failed[want] and "ldr" or want end
    if not (M.have.ldr and M.have.f16 and M.have.f32) then return "off" end
    local now=socket.gettime()
    if not M.since then M.since,M.slot,M.frames,M.from=now,1,0,now end
    if now-M.since>=1.5 then
        print(string.format("HDR_CYCLE %s %d %.4f",CYCLE[M.slot],M.frames,(now-M.from)/math.max(1,M.frames)*1000));M.slot=M.slot%#CYCLE+1;M.since,M.frames,M.from=now,0,nil
    elseif now-M.since>.25 then if M.from then M.frames=M.frames+1 else M.from=now end end
    return CYCLE[M.slot]
end
local counted={0,nil}
function M.bind(constants)
    if config("racing.hdr_env_count","0")=="1" then local now=socket.gettime();if not counted[2] then counted[2]=now elseif now-counted[2]>=1.5 then print(string.format("HDR_COUNT %.4f",(now-counted[2])/counted[1]*1000));counted[1],counted[2]=0,now end;counted[1]=counted[1]+1 end
    local mode=pick(require("game.render.quality").current())
    local texture=M.have[mode]
    if mode~=M.mode then M.mode=mode;print("HDR_ENV mode "..mode..(texture and "" or " (no texture)")) end
    params.x=texture and 1 or 0;constants.env_params=params
    return texture
end
return M
''')
(P/'loader.script').write_text('''local proto=require "game.render.hdr_proto.env"
local function load(self,v) if self[v] then return end;self[v]=true;factory.load("#"..v,function(_,_,ok) if ok then factory.create("#"..v) end end) end
function init(self) for _,v in ipairs(proto.needs) do load(self,v) end end
function update(self) if proto.asked then load(self,proto.asked);proto.asked=nil end end
''')
p = G/'game/app/app.collection'; p.write_text(p.read_text()+'embedded_instances { id: "hdr_proto" data: "components { id: \\"loader\\" component: \\"/game/render/hdr_proto/loader.script\\" }\\n'+''.join('components { id: \\"%s\\" component: \\"/game/render/hdr_proto/%s.factory\\" }\\n' % (v, v) for v in ('ldr', 'f16', 'f32'))+'" }\n')
sub('game/render/world_pass.lua', ('    render.draw(self.model,pass.draw_options)\n', '    local env=require("game.render.hdr_proto.env").bind(constants)\n    if env then render.enable_texture("env_map",env) end\n    render.draw(self.model,pass.draw_options)\n    if env then render.disable_texture("env_map") end\n'))
if '--no-shader' not in sys.argv:
    for m in ('lowpoly', 'crowd'):
        p = G/f'game/render/{m}.material'; p.write_text(p.read_text().rstrip()+'\nfragment_constants { name: "env_params" type: CONSTANT_TYPE_USER value { x: 0 y: 3 z: 1 w: 1 } }\nsamplers { name: "env_map" wrap_u: WRAP_MODE_REPEAT wrap_v: WRAP_MODE_CLAMP_TO_EDGE filter_min: FILTER_MODE_MIN_LINEAR_MIPMAP_LINEAR filter_mag: FILTER_MODE_MAG_LINEAR }\n')
    s = (G/'game/render/lowpoly.fp').read_text(); a = s.index('        float fr_gloss = pow('); b = s.index('        // Hair: a soft directional band', a); old = s[a:b]
    new = old.replace('        color += gloss_env *', '        if (env_params.x < .5) {\n        color += gloss_env *').replace('steel * key_mask * .6, 0.0, 1.0);\n', '''steel * key_mask * .6, 0.0, 1.0);
        } else if (gloss + satin > .5) {
            // Prototype: the painted environment above is replaced by a picture of the surroundings (panorama, display colours, light sources above 1). Metal
            // reflects it sharper and stronger than paint; the mip levels are the blur. Light sources brighter than white feed the bloom mask.
            vec2 at = vec2(atan(r.x, r.z) * .15915494 + .5, asin(clamp(r.y, -1.0, 1.0)) * .31830989 + .5);
            vec3 around = textureLod(env_map, at, env_params.y + satin).rgb;
            float share = (gloss * (.05 + .42 * fr_gloss) + satin * (.03 + .22 * fr_gloss)) * env_params.z * (1.0 - occlusion);
            color += around * share;
            spec_bloom = clamp(max(around.r, max(around.g, around.b)) * share - .35, 0.0, 1.0);
        }
''')
    assert new.count('env_params') == 3, new.count('env_params'); s = s[:a]+new+s[b:]
    x = 'uniform sampler2D marks_map;\n'; assert s.count(x) == 1; s = s.replace(x, x+'uniform sampler2D env_map;\n'); x = '    mediump vec4 heat; //'; assert s.count(x) == 1; s = s.replace(x, '    mediump vec4 env_params; // prototype: x on, y mip level of metal (paint one more), z strength\n'+x); (G/'game/render/lowpoly.fp').write_text(s)
print('prototype in', G.name)
