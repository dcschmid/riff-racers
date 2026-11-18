#!/usr/bin/env python3
"""Pixel checks and before/after tables for the driver-select probe (UI sprint 2, package 05).

    driver_select_check.py legibility <evidence dir> <tag> <WxH>        text-vs-background contrast of the detail column in the 12 driver shots
    driver_select_check.py compare <dir before> <tag before> <dir after> <tag after> <WxH>
                                                                          one table: every CHECK of both runs side by side + the legibility numbers

A text line is judged by the worst local contrast the shot shows: the text colour against the 98th-percentile luminance of the band's pixels that are
not text (anti-aliased text edges excluded by a colour-distance mask). That is what a bright stage element (the gold halo, a spot) behind the text does.
The probe's own CHECK lines (<tag>__<size>__<case>.json) carry everything else.
"""
import json,sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
IDS=[v for v in json.load(open(ROOT/"game/content/racers.json"))["drivers"]]
# canvas bands (x0,x1,y0,y1; origin bottom left) of the detail lines in game/ui/championship/driver_select.lua, and the colour each is drawn in
BANDS={"genre":((700,1040,556,580),(163,178,212)),"kart":((700,960,526,550),(245,247,255)),"style":((960,1220,526,550),(38,224,255))}
def lum(rgb):
    c=np.asarray(rgb,float)/255;c=np.where(c<=.03928,c/12.92,((c+.055)/1.055)**2.4);return .2126*c[...,0]+.7152*c[...,1]+.0722*c[...,2]
def band_pixels(image,size,box):
    w,h=(int(v) for v in size.split("x"));scale=min(w/1280,h/720)
    x0,x1,y0,y1=box
    px=lambda x,y:(int(round(w/2+(x-640)*scale)),int(round(h/2+(360-y)*scale)))
    (left,bottom),(right,top)=px(x0,y0),px(x1,y1)
    return np.asarray(image.convert("RGB").crop((left,top,right,bottom)))
def contrast(pixels,text):
    """Text colour vs. the 98th-percentile luminance of the band's background: pixels within 2 px of anything text-coloured (the anti-aliased edge of the
    letters, which is a blend of text and background) are left out, so only what is really behind the text counts."""
    arr=pixels.astype(float)
    near=(np.abs(arr-np.asarray(text,float)).max(axis=2)<=90)
    wide=near.copy()
    for dy in (-2,-1,0,1,2):
        for dx in (-2,-1,0,1,2):
            wide|=np.roll(np.roll(near,dy,axis=0),dx,axis=1)
    background=arr[~wide]
    if len(background)<50:return None
    bg=np.percentile(lum(background),98);fg=lum(np.asarray(text))
    return round(float((max(fg,bg)+.05)/(min(fg,bg)+.05)),2)
def legibility(directory,tag,size):
    out={}
    for n,driver in enumerate(IDS,1):
        file=Path(directory)/("%s__%s__browse__d%02d_%s.png"%(tag,size,n,driver))
        if not file.exists():continue
        image=Image.open(file)
        out[driver]={name:contrast(band_pixels(image,size,box),color) for name,(box,color) in BANDS.items()}
    return out
def summary(table):
    return {name:min((v[name] for v in table.values() if v[name] is not None),default=None) for name in BANDS}
def main():
    if sys.argv[1]=="legibility":
        table=legibility(sys.argv[2],sys.argv[3],sys.argv[4]);print(json.dumps({"worst":summary(table),"per_driver":table},indent=1))
    elif sys.argv[1]=="compare":
        before_dir,before_tag,after_dir,after_tag,size=sys.argv[2:7]
        a=json.loads((Path(before_dir)/("%s__%s__browse.json"%(before_tag,size))).read_text())
        b=json.loads((Path(after_dir)/("%s__%s__browse.json"%(after_tag,size))).read_text())
        rows={c["id"]:c for c in a["checks"]};rows2={c["id"]:c for c in b["checks"]}
        print("%-5s %-8s %-8s %s"%("check","before","after","description"))
        for key in sorted(set(rows)|set(rows2)):
            print("%-5s %-8s %-8s %s"%(key,rows.get(key,{}).get("status","-"),rows2.get(key,{}).get("status","-"),(rows2.get(key) or rows.get(key))["description"][:110]))
        la,lb=legibility(before_dir,before_tag,size),legibility(after_dir,after_tag,size)
        print("worst contrast of the detail lines (WCAG ratio, text vs. brightest non-text pixels behind it): before %s  after %s"%(summary(la),summary(lb)))
main()
