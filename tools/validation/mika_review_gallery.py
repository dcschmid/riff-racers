#!/usr/bin/env python3
"""Build three-up comparison sheets and a review page for Mika Blaze refinement evidence.

Reads build/evidence/mika-refinement-v2/{before,v1,after}/*.png (Blender studio views, identical camera and
lighting) and {garage-before,garage-v1,garage}/*.png (actual Defold Garage views), writes comparison/*.png and
review.html. Pure evidence packaging: no asset or engine code is touched.
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
EVIDENCE=ROOT/'build/evidence/mika-refinement-v2'
LABELS=['Round 2 base','Pass 1','Pass 2 (this pass)']
STUDIO=[('face','Face close-up'),('face-three-quarter','Face three-quarter'),('face-profile','Face profile'),
        ('front','Front, seated'),('standing','Standing / three-quarter'),('side','Side, seated'),
        ('rear','Rear, seated'),('three-quarter','Seated three-quarter'),('gameplay-distance','Gameplay distance'),
        ('hands','Hands'),('upper-body','Upper body (standing)'),('lower-body','Legs (standing)'),('boots','Boots')]
GARAGE=[('face','Garage face'),('assembly','Garage assembly'),('body','Garage body'),('rear','Garage rear'),('side','Garage side')]
PANEL_WIDTH=640


def font(size):
    for name in ('DejaVuSans-Bold.ttf','DejaVuSans.ttf'):
        try:return ImageFont.truetype(name,size)
        except OSError:continue
    return ImageFont.load_default()


def sheet(paths,out):
    images=[Image.open(p).convert('RGB') for p in paths]
    images=[im.resize((PANEL_WIDTH,round(im.height*PANEL_WIDTH/im.width)),Image.LANCZOS) for im in images]
    height=max(im.height for im in images);bar=34
    canvas=Image.new('RGB',(PANEL_WIDTH*len(images)+8*(len(images)-1),height+bar),(23,19,33));draw=ImageDraw.Draw(canvas)
    for i,(im,label) in enumerate(zip(images,LABELS)):
        x=i*(PANEL_WIDTH+8);canvas.paste(im,(x,bar));draw.text((x+10,7),label,fill=(255,224,238),font=font(18))
    out.parent.mkdir(parents=True,exist_ok=True);canvas.save(out)


def main():
    comparison=EVIDENCE/'comparison';rows=[]
    for kind,views,dirs in (('studio',STUDIO,('before','v1','after')),('garage',GARAGE,('garage-before','garage-v1','garage'))):
        for key,title in views:
            paths=[EVIDENCE/d/(key+'.png') for d in dirs]
            if not all(p.exists() for p in paths):
                print('skip',kind,key,[p.exists() for p in paths]);continue
            name=f'{kind}-{key}.png';sheet(paths,comparison/name);rows.append((title,name))
    items=''.join(f'<figure><img src="comparison/{n}" alt="{t}" loading="lazy"><figcaption>{t}</figcaption></figure>' for t,n in rows)
    (EVIDENCE/'review.html').write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Mika Blaze refinement pass 2</title>
<style>body{{margin:0;background:#171321;color:#f6edf9;font:16px system-ui,sans-serif}}main{{max-width:1500px;margin:auto;padding:24px}}h1{{font-size:28px;margin:0 0 12px}}p{{line-height:1.5;color:#d2c6de}}figure{{margin:24px 0}}img{{width:100%;display:block;border-radius:6px;background:#262030}}figcaption{{padding:8px 0;color:#e5cce6}}a{{color:#ffb2d1}}</style>
<main><h1>Mika Blaze — refinement pass 2</h1>
<p>Candidate awaiting explicit visual approval. Same 51-bone skeleton and both authoring actions; no other driver or kart changed. Studio rows use one camera and one light for all three versions; Garage rows are actual Defold captures. <a href="measurements.json">Exact measurements</a>.</p>
{items}</main></html>
''');print('MIKA_REVIEW_GALLERY',len(rows),'sheets')


if __name__=='__main__':main()
