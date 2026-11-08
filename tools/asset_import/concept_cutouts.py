#!/usr/bin/env python3
"""Transparent cut-outs of the approved hero concept art for the five drivers that have no own 3D model yet.

Input: ~/Downloads/Drivers/<slug>/character/hero.png (the owner's approved hero views, plain light-grey backdrop).
Output: assets/processed/presentation/concept/<id>.png (full body, 384x512) and <id>_head.png (square head crop, 192x192).
The cut-out removes only backdrop pixels that are connected to the image border and close to the local backdrop colour,
so light costume parts (gloves, boots, helmets) surrounded by costume stay intact. Nothing is redrawn or recoloured.
Usage: python3 tools/asset_import/concept_cutouts.py [--source DIR]   (writes the registry block into manifest.json)
"""
import hashlib,json,sys
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter

ROOT=Path(__file__).resolve().parents[2]
DRIVERS={'luca_moretti':'luca-moretti','leo_cruz':'leo-cruz','sage_chen':'sage-chen','valen_koa':'valen-koa','imani_reed':'imani-reed'}
TOLERANCE=26.0
# Backdrop slivers that survive both automatic passes (source pixels x0,y0,x1,y1): only light, low-saturation pixels inside are cleared.
EXTRA_CLEAR={'leo_cruz':[(340,560,440,820)]}

def backdrop(rgb):
    """Per-pixel backdrop estimate: a plane fitted to the border ring (the backdrop is a soft grey gradient)."""
    h,w,_=rgb.shape;ring=np.zeros((h,w),bool);ring[:14,:]=ring[-14:,:]=ring[:,:14]=ring[:,-14:]=True
    ys,xs=np.nonzero(ring);A=np.stack([xs/w,ys/h,np.ones_like(xs)],1).astype(float)
    out=np.zeros(rgb.shape,float)
    gx,gy=np.meshgrid(np.arange(w)/w,np.arange(h)/h);B=np.stack([gx,gy,np.ones_like(gx)],2)
    for c in range(3):
        coef,*_=np.linalg.lstsq(A,rgb[ys,xs,c].astype(float),rcond=None);out[...,c]=B@coef
    return out

def cutout(image,extra=()):
    rgb=np.asarray(image.convert('RGB'));h,w,_=rgb.shape
    bg=backdrop(rgb);dist=np.sqrt(((rgb.astype(float)-bg)**2).sum(2))
    near=dist<TOLERANCE
    # Contact shadows between the feet are darker, low-saturation backdrop: allowed in a second, wider pass (never brighter than the backdrop,
    # so white gloves/boots stay).
    sat=(rgb.max(2).astype(float)-rgb.min(2))/np.maximum(rgb.max(2),1)
    shade=(dist<70)&(sat<.16)&(rgb.mean(2)<=bg.mean(2)+6)
    seen=np.zeros((h,w),bool);queue=deque()
    for x in range(w):
        for y in (0,h-1):
            if near[y,x] and not seen[y,x]:seen[y,x]=True;queue.append((y,x))
    for y in range(h):
        for x in (0,w-1):
            if near[y,x] and not seen[y,x]:seen[y,x]=True;queue.append((y,x))
    while queue:
        y,x=queue.popleft()
        for ny,nx in ((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
            if 0<=ny<h and 0<=nx<w and near[ny,nx] and not seen[ny,nx]:seen[ny,nx]=True;queue.append((ny,nx))
    queue=deque(zip(*np.nonzero(seen)))
    while queue:
        y,x=queue.popleft()
        for ny,nx in ((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
            if 0<=ny<h and 0<=nx<w and (near[ny,nx] or shade[ny,nx]) and not seen[ny,nx]:seen[ny,nx]=True;queue.append((ny,nx))
    # Pockets of backdrop enclosed by the figure (between the legs) never touch the border: remove sizeable ones.
    pocket=(near|shade)&~seen;checked=np.zeros((h,w),bool)
    for y0,x0 in zip(*np.nonzero(pocket)):
        if checked[y0,x0]:continue
        comp=[(y0,x0)];checked[y0,x0]=True;i=0
        while i<len(comp):
            y,x=comp[i];i+=1
            for ny,nx in ((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
                if 0<=ny<h and 0<=nx<w and pocket[ny,nx] and not checked[ny,nx]:checked[ny,nx]=True;comp.append((ny,nx))
        if len(comp)>2500:
            for y,x in comp:seen[y,x]=True
    for x0,y0,x1,y1 in extra:
        box=np.zeros((h,w),bool);box[y0:y1,x0:x1]=True
        seen|=box&(sat<.30)&(rgb.mean(2)>165)&(dist<70)
    alpha=Image.fromarray(np.where(seen,0,255).astype(np.uint8))
    # One pixel of erosion removes the grey fringe, then a soft edge hides the stair-step.
    alpha=alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.9))
    out=image.convert('RGBA');out.putalpha(alpha);return out

def head(image):
    a=np.asarray(image)[...,3]>128;ys,xs=np.nonzero(a)
    top,bottom=ys.min(),ys.max();height=bottom-top
    band=a[top:top+int(height*.16)];cx=int(np.nonzero(band)[1].mean())
    size=int(height*.30);left=max(0,min(image.width-size,cx-size//2));top=max(0,top-int(height*.01))
    return image.crop((left,top,left+size,top+size)).resize((192,192),Image.LANCZOS)

def main():
    source=Path(sys.argv[sys.argv.index('--source')+1]) if '--source' in sys.argv else Path.home()/'Downloads/Drivers'
    out=ROOT/'assets/processed/presentation/concept';out.mkdir(parents=True,exist_ok=True)
    registry={'sources':{},'outputs':{}}
    for driver,slug in DRIVERS.items():
        path=source/slug/'character/hero.png'
        registry['sources'][str(Path('~/Downloads/Drivers')/slug/'character/hero.png')]=hashlib.sha256(path.read_bytes()).hexdigest()
        full=cutout(Image.open(path),EXTRA_CLEAR.get(driver,()));full.resize((384,512),Image.LANCZOS).save(out/(driver+'.png'),optimize=True)
        head(full).save(out/(driver+'_head.png'),optimize=True)
    for f in sorted(out.glob('*.png')):registry['outputs'][str(f.relative_to(ROOT))]=hashlib.sha256(f.read_bytes()).hexdigest()
    manifest=ROOT/'assets/processed/presentation/manifest.json';data=json.loads(manifest.read_text())
    data['concept_art']={'purpose':'Clean standee/portrait art for drivers whose own 3D model is not integrated yet; backdrop removed, nothing redrawn',
        'license':'CC0-1.0 (project-authored reference art)',**registry}
    manifest.write_text(json.dumps(data,indent=2)+'\n');print('concept cut-outs:',len(registry['outputs']))

if __name__=='__main__':main()
