"""Deterministic offline processing. Never writes a source file."""
import io, subprocess, zipfile
from pathlib import Path
import numpy as np
from scipy import signal
import soundfile as sf
RATE=44100

def decode(path, member=None):
    data=zipfile.ZipFile(path).read(member) if member else Path(path).read_bytes()
    p=subprocess.run(['ffmpeg','-v','error','-i','pipe:0','-f','f32le','-ac','1','-ar',str(RATE),'pipe:1'],input=data,stdout=subprocess.PIPE,check=True)
    return np.frombuffer(p.stdout,dtype='<f4').astype(np.float64)

def fit(x,n):
    if len(x)<n: return np.tile(x,int(np.ceil(n/len(x))))[:n]
    return x[:n]

def filter_audio(x,low=80,high=6000):
    return signal.sosfilt(signal.butter(2,[low,high],btype='bandpass',fs=RATE,output='sos'),x)

def seam(x,seconds):
    """Overlap tail into head; seam occurs inside a raised-cosine crossfade."""
    n=min(int(seconds*RATE),len(x)//4)
    if n<2:return x
    ramp=(1-np.cos(np.linspace(0,np.pi,n)))/2
    return np.concatenate((x[-n:]*(1-ramp)+x[:n]*ramp,x[n:-n]))

def tone(notes,duration):
    n=int(duration*RATE);out=np.zeros(n)
    step=duration/len(notes)
    for i,hz in enumerate(notes):
        length=min(int(step*1.7*RATE),n-int(i*step*RATE));t=np.arange(length)/RATE
        envelope=(1-np.exp(-t*180))*np.exp(-t*15)
        wave=(np.sin(t*hz*2*np.pi)+.22*np.sin(t*hz*4*np.pi))*envelope
        start=int(i*step*RATE);out[start:start+length]+=wave
    return out

def render(recipe,root):
    n=int(recipe['duration']*RATE);out=np.zeros(n)
    for layer in recipe.get('layers',[]):
        x=decode(root/layer['source'],layer.get('member'))
        a=int(layer.get('start',0)*RATE);x=x[a:a+int(layer.get('duration',recipe['duration'])*RATE)]
        if len(x)==0:raise ValueError('empty source segment')
        x=signal.resample_poly(x,100,int(100*layer.get('pitch',1)))
        x=filter_audio(x,layer.get('low',80),layer.get('high',6000))
        rms=np.sqrt(np.mean(x*x));x=x*(.12/max(rms,.001))*layer.get('gain',1)
        out+=fit(x,n) if recipe.get('loop') or layer.get('repeat') else np.pad(x[:n],(0,max(0,n-len(x))))
    if recipe.get('notes'):out+=tone(recipe['notes'],recipe['duration'])*recipe.get('tone_gain',.22)
    if recipe.get('noise'):
        noise=np.random.default_rng(recipe.get('seed',1)).normal(0,1,n)
        noise=filter_audio(noise,recipe.get('noise_low',600),recipe.get('noise_high',7000))
        t=np.arange(n)/RATE
        envelope=np.ones(n) if recipe.get('loop') else np.sin(np.minimum(1,t/recipe['duration'])*np.pi)**1.5
        out+=noise*envelope*recipe['noise']
    out=np.tanh(out*1.1)/1.1
    if recipe.get('loop'):out=seam(out,recipe.get('crossfade',.08))
    else:
        a=min(int(.006*RATE),len(out)//4);b=min(int(.07*RATE),len(out)//4)
        out[:a]*=np.linspace(0,1,a);out[-b:]*=np.linspace(1,0,b)
    # Deliberately different peak ceilings: no maximum-loudness normalization.
    peak=np.max(np.abs(out));ceiling=10**(recipe.get('peak_db',-12)/20)
    if peak>ceiling:out*=ceiling/peak
    target=root/recipe['output'];target.parent.mkdir(parents=True,exist_ok=True)
    if target.suffix=='.ogg':
        buffer=io.BytesIO();sf.write(buffer,out,RATE,format='WAV',subtype='PCM_16')
        subprocess.run(['ffmpeg','-v','error','-y','-i','pipe:0','-c:a','libvorbis','-q:a','4','-fflags','+bitexact','-flags:a','+bitexact',str(target)],input=buffer.getvalue(),check=True)
    else:sf.write(target,out,RATE,subtype='PCM_16')
    return dict(duration=len(out)/RATE,peak_db=20*np.log10(max(1e-12,np.max(abs(out)))),rms_db=20*np.log10(max(1e-12,np.sqrt(np.mean(out*out)))))
