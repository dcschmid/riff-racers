#!/usr/bin/env python3
"""Markdown tables from two layout-shots evidence sets (UI sprint 2, package 03).

    python3 tools/validation/layout_report.py [BEFORE_LABEL] [AFTER_LABEL] [--sizes 1280x800,1280x720,1920x1080] [--out FILE] [--recontrast]

Reads build/evidence/layout/<label>/<size>/*.json written by ./tools/defold layout-shots and prints, per window size, one row per case with the audit
counts (before -> after when they differ), the text items whose rendered capital height changed and the contrast of the toggle words. Margin findings are
split into content and the help-bar band (the bottom 60 canvas units, where the help bar sits by design). Nothing is computed that the engine did not
measure: contrast `NM` means the screenshot was stale and the value was not measured."""
import json,re,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
EVIDENCE=ROOT/'build/evidence/layout'
BAND=60      # canvas units above the bottom edge: the help bar band


def load(label,size):
    out={}
    for path in sorted((EVIDENCE/label/size).glob('*.json')):
        out[path.stem]=json.loads(path.read_text())
    return out


def margin_split(data):
    u=float(data['summary']['u']);content=footer=0
    for line in data['findings']:
        if line.startswith('LAYOUT_MARGIN'):
            rect=[float(v) for v in re.search(r'rect=([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)',line).groups()]
            if rect[3]<BAND*u:footer+=1
            else:content+=1
    return content,footer


def pair(a,b,fmt=str):
    return fmt(a) if a==b else '%s → %s'%(fmt(a),fmt(b))


def table(before,after,size):
    rows=['| Fall | Texte | kleinste Versalhöhe | abgeschnitten | Randabstand (hart) | Überlappung | zu klein | Text über Fläche hinaus | Rand Inhalt / Hilfeleiste | Kontrast min / verfehlt / nicht lokalisiert | veraltet |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for case in sorted(set(before)|set(after)):
        b,a=before.get(case),after.get(case)
        if not b or not a:
            only=b or a
            rows.append('| %s | %s | %s | %s | %s | %s | %s | %s | – | – | – |'%(case+(' (nur %s)'%('vorher' if b else 'nachher')),*[only['summary'].get(k,'–') for k in ('items','min_cap','clipped','edge','overlaps','small','spill')]))
            continue
        s,t=b['summary'],a['summary']
        mb,ma=margin_split(b),margin_split(a)
        rows.append('| %s | %s | %s px | %s | %s | %s | %s | %s | %s | %s | %s |'%(case,pair(s['items'],t['items']),pair('%.2f'%float(s['min_cap']),'%.2f'%float(t['min_cap'])),
            pair(s['clipped'],t['clipped']),pair(s['edge'],t['edge']),pair(s['overlaps'],t['overlaps']),pair(s['small'],t['small']),pair(s.get('spill','–'),t.get('spill','–')),
            pair('%d / %d'%mb,'%d / %d'%ma),pair('%s / %s / %s'%(s['min_contrast'],s['low_contrast'],s.get('unlocated','–')),'%s / %s / %s'%(t['min_contrast'],t['low_contrast'],t.get('unlocated','–'))),pair(s['stale'],t['stale'])))
    return rows


def changed_caps(before,after):
    """Texts present before and after (same string, same font, same number of copies) whose capital heights changed: the value tier of the HUD.
    The copies of one string are compared in order of size, so two buttons that both say BACK never produce a change by themselves."""
    lines=[]
    for case in sorted(set(before)&set(after)):
        old,new={}, {}
        for store,data in ((old,before[case]),(new,after[case])):
            for item in data['items']:
                if item['font']!='box':store.setdefault((item['text'],item['font']),[]).append(item['cap'])
        for key in sorted(set(old)&set(new)):
            a,b=sorted(old[key]),sorted(new[key])
            if len(a)!=len(b):continue
            for x,y in zip(a,b):
                if abs(x-y)>.05:lines.append('%s: %r %.2f → %.2f px'%(case,key[0],x,y))
    return lines


def toggle_words(before,after):
    lines=[]
    for case in sorted(set(before)&set(after)):
        old=[i for i in before[case]['items'] if i['text'] in ('ON','OFF') and i.get('contrast') is not None]
        new=[i for i in after[case]['items'] if i['text'] in ('ON','OFF') and i.get('contrast') is not None]
        for x,y in zip(old,new):
            lines.append('%s: %s %.2f:1 → %.2f:1 (Ziel %.1f)'%(case,x['text'],x['contrast'],y['contrast'],y['target']))
    return lines


def recontrast(labels,sizes):
    """Recomputes the contrast fields of saved cases from their screenshots (same code as the probe, tools/validation/layout_pixels.py)."""
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import layout_pixels
    count=0
    for label in labels:
        for size in sizes:
            for path in sorted((EVIDENCE/label/size).glob('*.json')):
                png=path.with_suffix('.png')
                if not png.exists():continue
                data=json.loads(path.read_text())
                if data['summary'].get('stale')=='1':continue
                layout_pixels.summarize_contrast(png,data['items'],data['findings'],data['summary'],data['case'],int(size.split('x')[1]),False)
                path.write_text(json.dumps(data,indent=1));count+=1
    print('recontrast: %d cases rewritten'%count)


def main():
    args=[a for a in sys.argv[1:] if not a.startswith('--')]
    before_label,after_label=(args+['before','after'])[:2]
    sizes=sys.argv[sys.argv.index('--sizes')+1].split(',') if '--sizes' in sys.argv else ['1280x800','1280x720','1920x1080']
    if '--recontrast' in sys.argv:
        recontrast([before_label,after_label],sizes);return
    out=[]
    for size in sizes:
        before,after=load(before_label,size),load(after_label,size)
        out+=['','### %s'%size,'']+table(before,after,size)
        caps=changed_caps(before,after)
        if caps:out+=['','Geänderte Versalhöhen (%s): %d Texte'%(size,len(caps))]+['- '+c for c in caps[:12]]
        words=toggle_words(before,after)
        if words:out+=['','Schalterwörter (%s):'%size]+['- '+w for w in words]
    text='\n'.join(out)+'\n'
    if '--out' in sys.argv:Path(sys.argv[sys.argv.index('--out')+1]).write_text(text)
    print(text)


if __name__=='__main__':main()
