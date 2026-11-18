"""Pixel measurements on layout-shots screenshots (UI sprint 2, package 03): contrast (exact text colour from the engine, background from the picture) and glyph rows. Pure Pillow/numpy, no engine and no X display, so
the probe (layout_probe.py) and the report (layout_report.py --recontrast) share one implementation."""
import subprocess

RATIO={'label':1446/2000,'display':1457/2000}     # cap height / em of the two fonts (game/ui/common/layout.lua)
LARGE_UNITS=24                                      # canvas units from which text counts as "large" for the 3:1 target (18 pt at the 1280 px reference)


def luminance(rgb):
    import numpy as np
    c=rgb/255.0
    c=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
    return .2126*c[...,0]+.7152*c[...,1]+.0722*c[...,2]


def regions(image,rect,height):
    """(inner pixels of the ink rectangle, pixels of a 3 px ring around it) as float RGB arrays, or None when the rectangle is off the picture."""
    import numpy as np
    x0,y0,x1,y1=rect
    left,right,top,bottom=int(x0),int(x1)+1,int(height-y1),int(height-y0)+1
    h,w=image.shape[:2]
    left,right,top,bottom=max(0,left),min(w,right),max(0,top),min(h,bottom)
    if right-left<2 or bottom-top<2:return None
    ring=3
    l2,r2,t2,b2=max(0,left-ring),min(w,right+ring),max(0,top-ring),min(h,bottom+ring)
    outer=image[t2:b2,l2:r2].astype(float)
    mask=np.ones(outer.shape[:2],bool);mask[top-t2:bottom-t2,left-l2:right-l2]=False
    if not mask.any():return None
    return image[top:bottom,left:right].astype(float),outer[mask]


def ratio(a,b):
    hi,lo=max(a,b),min(a,b)
    return (hi+.05)/(lo+.05)


def ink_presence(inner,ring):
    """Contrast between the background (median of the ring) and the pixel of the rectangle that differs most from it (98th percentile): about 1 when the
    rectangle holds no ink, whatever colour the text has. Window pixels, y up, as the engine prints them."""
    import numpy as np
    inner_l=luminance(inner)
    background=float(np.median(luminance(ring)))
    difference=np.abs(inner_l-background)
    foreground=float(inner_l.flat[int(np.argsort(difference.ravel())[int(difference.size*.98)])])
    return ratio(foreground,background)


def exact_contrast(color,alpha,ring):
    """WCAG contrast of the text colour the ENGINE reports (blended with the background by its effective alpha) against the background of the screenshot:
    (median background, worst background). The worst case is the 90th percentile of the ring luminance for lighter text and the 10th for darker text. The
    foreground is exact, only the background comes from the picture, so a glyph that is thin or anti-aliased no longer lowers the value."""
    import numpy as np
    bg=np.median(ring,axis=0)
    fg=alpha*np.array(color)*255+(1-alpha)*bg
    l_bg,l_fg=float(luminance(bg)),float(luminance(fg))
    ring_l=luminance(ring)
    worst_bg=float(np.percentile(ring_l,90 if l_fg>l_bg else 10))
    return ratio(l_fg,l_bg),ratio(l_fg,worst_bg)


UNLOCATED=1.15     # a rectangle whose best pixel differs from its surroundings by less than this holds no ink: the engine rectangle is not where the glyph was drawn
FADED=.5           # below this effective alpha a node is still fading in or out: its contrast is not judged


def add_contrast(png,items,u,height):
    """Adds `contrast` (median background), `contrast_worst` and `target` (4.5 normal text, 3 large text) to every text item and returns (items that miss
    their target, items without ink at their rectangle). The second list is NOT a finding: those items could not be located on the screenshot, their contrast
    is not measured. Items that are still fading (effective alpha < 0.5) are marked `faded` and not judged."""
    from PIL import Image
    import numpy as np
    image=np.asarray(Image.open(png).convert('RGB'))
    low,unlocated=[],[]
    for item in items:
        item['contrast']=None
        for key in ('unlocated','faded','contrast_worst'):item.pop(key,None)
        if item['font']=='box' or item.get('kind','text')!='text':continue      # button and surface rectangles are not text
        parts=regions(image,item['rect'],height)
        if parts is None:continue
        inner,ring=parts
        if ink_presence(inner,ring)<UNLOCATED:
            item['unlocated']=True;unlocated.append(item);continue
        units=item['cap']/(RATIO[item['font']]*u)
        item['size_units']=round(units,1);item['target']=3.0 if units>=LARGE_UNITS-.1 else 4.5
        alpha=item.get('alpha',1)
        if alpha<FADED:
            item['faded']=True;continue
        if item.get('color'):
            median,worst=exact_contrast(item['color'],alpha,ring);item['contrast_worst']=round(worst,2)
        else:       # saved before the engine reported colours: the old estimate from the picture alone
            median=ink_presence(inner,ring)
        item['contrast']=round(median,2)
        if median<item['target']:low.append(item)
    return low,unlocated


def cap_in_pixels(png,rect,height):
    """Height in pixels of the bright glyph rows inside rect (window pixels, y up) of a screenshot: threshold at half way between the dark
    surface and the near-white text, trim, read the bounding box. A run of capital H has no descender and no overshoot."""
    x0,y0,x1,y1=rect
    crop=[int(x0)-4,int(height-y1)-4,int(x1-x0)+8,int(y1-y0)+8]
    out=subprocess.run(['magick',str(png),'-crop','%dx%d+%d+%d'%(crop[2],crop[3],crop[0],crop[1]),'+repage','-colorspace','Gray','-threshold','52%','-trim',
        '-format','%h','info:'],capture_output=True,text=True,check=True).stdout
    return int(out)


def summarize_contrast(png,items,findings,summary,ctx,height,stale):
    """Contrast fields of one case: min_contrast, low_contrast (a finding), unlocated (not a finding). A stale screenshot measures nothing."""
    findings[:]=[f for f in findings if not f.startswith(('LAYOUT_CONTRAST','LAYOUT_STALE','LAYOUT_UNLOCATED','LAYOUT_NOTE'))]
    if stale:   # the picture is another state than the audited one: geometry stays valid, every pixel measurement would be wrong
        summary.update(low_contrast='NM',min_contrast='NM',min_contrast_worst='NM',unlocated='NM',faded='NM')
        findings.append('LAYOUT_STALE %s the screenshot never changed: contrast NOT MEASURED'%ctx);return
    low,unlocated=add_contrast(png,items,float(summary['u']),height)
    contrasts=[i['contrast'] for i in items if i.get('contrast')]
    worst=[i['contrast_worst'] for i in items if i.get('contrast_worst')]
    summary.update(low_contrast=str(len(low)),unlocated=str(len(unlocated)),min_contrast='%.2f'%min(contrasts) if contrasts else '0',
        min_contrast_worst='%.2f'%min(worst) if worst else '0',faded=str(sum(1 for i in items if i.get('faded'))))
    findings.extend('LAYOUT_UNLOCATED %s no ink at the audited rectangle (not measured): %r'%(ctx,i['text']) for i in unlocated)
    if unlocated and not ctx.startswith('HUD:'):
        # Safeguard: a shell screen with text rectangles that hold no ink was captured in another state than it was audited in (or is displaced as a whole); its other
        # rectangles would be measured on the wrong pixels, so the case reports no contrast at all (a HUD frame can lose single transient items). It never fired in the
        # final runs; the Settings offset that once triggered it was the audit measuring mid-slide (docs 11, E-05).
        summary.update(low_contrast='NM',min_contrast='NM',min_contrast_worst='NM')
        findings.append('LAYOUT_NOTE %s %d text rectangles hold no ink: the whole screen is displaced against the engine rectangles, contrast NOT MEASURED'%(ctx,len(unlocated)))
        return
    findings.extend('LAYOUT_CONTRAST %s %.2f<%.1f %r'%(ctx,i['contrast'],i['target'],i['text']) for i in low)
