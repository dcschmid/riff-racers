#!/usr/bin/env python3
"""Original seamless Iron Chorus festival-night cubemap; every feature uses ray direction.

Depth is built in painted layers behind the real midground meshes:
  zenith/upper sky   deep navy-violet gradient, sparse faint stars
  smoke banks        soft noise bands lit warm from below near the festival glows
  stage beams        a few narrow fans rising from three warm glow azimuths
  far ridge          very low hazy blue-violet silhouette
  far industry       refinery blocks, chimneys, tanks, cranes; sparse amber windows
The three glow azimuths are mirrored in game/render/lowpoly.fp haze (keep in sync).
"""
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
GLOWS=(-2.4,-.35,1.7)          # radians, atan2(x, z); shader haze uses the same
HORIZON_COOL=np.array([.112,.122,.225]); HORIZON_WARM=np.array([.37,.175,.14])
MID=np.array([.060,.056,.150]); ZENITH=np.array([.018,.022,.062])

def wrap(a): return np.arctan2(np.sin(a),np.cos(a))

def value_noise(x,y,period,seed):
    """Smooth value noise, periodic in x with integer period cells."""
    rng=np.random.default_rng(seed); grid=rng.random((64,period))
    xi=np.floor(x).astype(int); yi=np.floor(y).astype(int); fx=x-xi; fy=y-yi
    fx=fx*fx*(3-2*fx); fy=fy*fy*(3-2*fy)
    def g(a,b): return grid[b%64,a%period]
    top=g(xi,yi)*(1-fx)+g(xi+1,yi)*fx; bottom=g(xi,yi+1)*(1-fx)+g(xi+1,yi+1)*fx
    return top*(1-fy)+bottom*fy

def skyline(seed=7):
    """Deterministic far-industry structures: (centre az, half width, height, kind)."""
    rng=np.random.default_rng(seed); items=[]
    az=-np.pi
    while az<np.pi:
        w=rng.uniform(.018,.07); kind=rng.choice(['block','block','block','tank','chimney','crane','tower'],
            p=[.22,.22,.18,.12,.12,.07,.07])
        h={'block':rng.uniform(.018,.05),'tank':rng.uniform(.02,.035),'chimney':rng.uniform(.06,.10),
           'crane':rng.uniform(.07,.095),'tower':rng.uniform(.06,.085)}[kind]
        if kind in ('chimney','tower','crane'): w=rng.uniform(.004,.008)
        if rng.random()<.78: items.append((az+w,w,h*rng.uniform(.6,1.0),kind,rng.random()))
        az+=w*2+rng.uniform(-.004,.03)+(rng.uniform(.04,.12) if rng.random()<.12 else 0)
    return items

def generate(size=1024):
    out=ROOT/'assets/processed/metal/skybox';out.mkdir(parents=True,exist_ok=True)
    uv=(np.arange(size)+.5)/size*2-1;u,v=np.meshgrid(uv,uv);one=np.ones_like(u)
    faces={'right':(one,-v,-u),'left':(-one,-v,u),'top':(u,one,v),
           'bottom':(u,-one,-v),'front':(u,-v,one),'back':(-u,-v,-one)}
    structures=skyline()
    for name,xyz in faces.items():
        d=np.stack(xyz,-1);d/=np.linalg.norm(d,axis=-1,keepdims=True)
        y=d[:,:,1];az=np.arctan2(d[:,:,0],d[:,:,2]);h=np.clip(y,0,1)
        warm=np.zeros_like(y)
        for c in GLOWS: warm=np.maximum(warm,np.exp(-wrap(az-c)**2/.30))
        # Base: cool smoky horizon, violet mid-sky, deep navy zenith.
        horizon=HORIZON_COOL+(HORIZON_WARM-HORIZON_COOL)*(warm*.62)[...,None]
        low=np.clip(h/.22,0,1)[...,None]; high=np.clip((h-.22)/.6,0,1)[...,None]
        rgb=horizon*(1-low)+MID*low
        rgb=rgb*(1-high**.7)+ZENITH*(high**.7)
        # Warm glow column rising above each festival site.
        rgb+=(warm**2*np.exp(-h/.10))[...,None]*np.array([.10,.035,.015])
        # Smoke banks: two noise layers, under-lit warm near glows, cool elsewhere.
        for level,thick,scale,seed,alpha in ((.07,.06,24,3,.75),(.19,.07,16,5,.5)):
            n=value_noise((az+np.pi)/(2*np.pi)*scale,h*scale*2.2,scale,seed)
            n2=value_noise((az+np.pi)/(2*np.pi)*scale*2.6,h*scale*5,int(scale*2.6),seed+11)
            density=np.clip((n*.7+n2*.3-.42)*2.4,0,1)*np.exp(-((h-level)/thick)**2)
            smoke=HORIZON_COOL*1.25+(np.array([.45,.21,.14])-HORIZON_COOL*1.25)*(warm**1.5)[...,None]
            underside=np.clip(1-(h-level+thick)/(2*thick),0,1)[...,None]
            smoke=smoke*(.75+.45*underside*warm[...,None])
            rgb=rgb*(1-(density*alpha)[...,None])+smoke*(density*alpha)[...,None]
        # Sparse stage beams fanning upward from each glow; restrained, not a light show.
        beam_colors=[np.array([.15,.125,.10]),np.array([.13,.08,.04]),np.array([.08,.055,.16])]
        for gi,c in enumerate(GLOWS):
            for k,tilt in enumerate((-.55,-.18,.22,.6)):
                axis=c+(k-1.5)*.05
                delta=wrap(az-axis-tilt*h)
                width=.004+.02*h
                beam=np.exp(-(delta/width)**2)*np.clip((h-.05)/.06,0,1)*np.exp(-h/.33)
                rgb+=beam[...,None]*beam_colors[(gi+k)%3]
        # Faint stars only high up; deterministic hash, no flicker.
        cell=np.floor((az+np.pi)*220)+np.floor(h*220)*1543
        star=(np.modf(np.sin(cell*12.9898)*43758.5453)[0]%1>.9965)&(h>.38)
        rgb[star]+=np.array([.12,.12,.16])*np.clip((h[star]-.38)*3,0,1)[...,None]
        # FAR ridge: very low, hazy, close to horizon value.
        ridge=.012+.010*value_noise((az+np.pi)/(2*np.pi)*9,np.zeros_like(az),9,21)+.006*np.sin(az*13)
        ridge_mask=(y<ridge)&(y>-.05)
        rgb[ridge_mask]=rgb[ridge_mask]*.55+np.array([.085,.085,.17])*.45
        # FAR industry: dark blue-violet silhouettes with warm-lit edges near glows.
        sil=np.zeros_like(y,dtype=bool); lights=np.zeros_like(y,dtype=bool); red=np.zeros_like(y,dtype=bool)
        for c,w,top,kind,rnd in structures:
            dx=wrap(az-c)
            if kind=='block':
                step=np.where(dx>0,top*(.75 if rnd>.5 else 1.0),top)
                m=(np.abs(dx)<w)&(y<step)
                win=m&(np.modf((dx+w)*900)[0]<.32)&(np.modf(y*700)[0]<.22)&(y<step-.004)
                hashv=np.modf(np.sin(np.floor((dx+w)*900)*7.1+np.floor(y*700)*3.7+rnd*91)*4375.85)[0]%1
                lights|=win&(hashv>.972)
            elif kind=='tank':
                r=np.sqrt(np.clip(1-(dx/w)**2,0,1)); m=(np.abs(dx)<w)&(y<top*.75+top*.25*r)
            elif kind=='chimney':
                m=(np.abs(dx)<w*(1+.6*np.clip((top-y)/top,0,1)))&(y<top)
                red|=(np.abs(dx)<w*1.4)&(np.abs(y-top-.003)<.0025)&(rnd>.4)
            elif kind=='crane':
                m=((np.abs(dx)<w*.6)&(y<top))|((dx>-w*4)&(dx<w*9)&(np.abs(y-top+.006)<.0022))
            else:
                taper=w*(1+2.5*np.clip((top-y)/top,0,1)); m=(np.abs(dx)<taper)&(y<top)
                red|=(np.abs(dx)<w*1.5)&(np.abs(y-top-.002)<.0025)
            sil|=m&(y>-.05)
        base=np.array([.040,.044,.085])
        edge=np.array([.16,.075,.05])*warm[...,None]**2
        rgb[sil]=(base+edge*np.clip(1-(y/.06),0,1)[...,None]*.35)[sil]
        rgb[lights&sil]=np.array([.80,.50,.22])
        rgb[red&~sil]=np.array([.85,.18,.10])
        # Below the skyline: dark ground fading into horizon haze.
        below=y<-.004
        ground=np.array([.035,.038,.065])+horizon*.35*np.exp(y/.035)[...,None]
        rgb[below&~sil]=ground[below&~sil]
        Image.fromarray(np.uint8(np.clip(rgb,0,1)**(1/1.0)*255)).save(out/(name+'.png'))
    (ROOT/'game/render/iron-night.cubemap').write_text(''.join(
        n+': "/assets/processed/metal/skybox/'+n+'.png"\n' for n in faces))
if __name__=='__main__':generate()
