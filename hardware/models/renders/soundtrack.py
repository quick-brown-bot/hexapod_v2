# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy"]
# ///
"""Synthesised sound for the film: wind, servos, footsteps, a slow chord. Timed from filmplan.py. Writes cache/film/sound.wav."""
import os, math, numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile
import filmplan as fp
SR=48000; q=np.random.default_rng(4); LEAD,TAIL=1.0,4.2          # black before and title after, as in film.sh
DUR=LEAD+sum(int(fp.SHOTS[n]['dur']*fp.FPS)/fp.FPS for n in fp.ORDER)+TAIL; N=int(DUR*SR); T=np.arange(N)/SR; mix=np.zeros((N,2))
def bp(x,a,b,o=2): return sosfilt(butter(o,[a,b],'band',fs=SR,output='sos'),x,axis=0)
def slow(rate,lo,hi): k=int(DUR*rate)+3; return lo+(hi-lo)*np.interp(T*rate,np.arange(k),q.random(k))
def add(t,s,pan=0.,g=1.):
    i=int(t*SR); s=s[max(-i,0):]; i=max(i,0); s=s[:max(N-i,0)]; mix[i:i+len(s),0]+=s*g*math.sqrt((1-pan)/2); mix[i:i+len(s),1]+=s*g*math.sqrt((1+pan)/2)
st={}; t=LEAD
for n in fp.ORDER: st[n]=t; t+=int(fp.SHOTS[n]['dur']*fp.FPS)/fp.FPS
END=t
# wind, rising into the storm of the last shot
storm=1+1.5*np.clip((T-st['s6'])/5,0,1)*np.clip((END+2.8-T)/3,0,1)
for c in(0,1):
    w=q.standard_normal(N); mix[:,c]+=(bp(w,60,300)*slow(.5,.10,.24)+bp(w,300,900)*slow(.7,.02,.09)+bp(w,1500,5000)*slow(.9,.004,.018))*storm*np.clip(T/1.5,0,1)
DIST={'s1':.35,'s2':1.,'s3':.8,'s4':.75,'s5':.8,'s6':.4}
def env(n,a,r): x=np.arange(n)/SR; return np.clip(x/a,0,1)*np.clip((n/SR-x)/r,0,1)
def whir(d,f0,f1):
    n=int(d*SR); u=np.arange(n)/n; f=f0+(f1-f0)*np.sin(math.pi*u)**.7; ph=2*math.pi*np.cumsum(f)/SR; x=np.tanh(1.6*np.sin(ph)+.7*np.sin(2.01*ph)+.4*np.sin(3*ph)); return bp(x+.25*q.standard_normal(n),500,5200)*env(n,.03,.06)
def step(wet):
    n=int(.35*SR); x=np.arange(n)/SR; s=.9*np.sin(2*math.pi*(75*x+6*(1-np.exp(-x*30))))*np.exp(-x*26)+.8*bp(q.standard_normal(n),900,6000)*np.exp(-x*42)
    if wet: s=s*.6+1.1*bp(q.standard_normal(n),500,3500)*np.exp(-x*13)*(.5+.5*np.sin(2*math.pi*(9*x+18*x*x)))
    return s
wet=lambda x,y: any(((x-a)/(rx*.75))**2+((y-b)/(ry*.75))**2<1 for a,b,rx,ry,_ in fp.PUDDLES)
for n in fp.ORDER:
    d=fp.SHOTS[n]['dur']; g=DIST[n]; ev=[e for e in fp.footfalls(n) if 0<=e[0]<d-.02]
    for tl,x,y in ev: add(st[n]+tl,step(wet(x,y)),-y/420,.16*g)
    for tl in sorted({round(e[0],1) for e in ev}):
        L=(1-fp.BETA)*fp.T_CYCLE; s=whir(L+.08,q.uniform(560,640),q.uniform(820,980)); a=max(L-tl,0); add(st[n]+tl-L+a,s[int(a*SR):],q.uniform(-.3,.3),.030*g)
k3,k5=st['s3']+fp.t_stop('s3'),st['s5']+fp.t_stop('s5')
add(k3+.25,whir(.7,480,700),0,.045); add(k5+.5,whir(1.8,330,520),0,.045)
def chirp(fs,g):          # the robot's "voice" when it sees the plant
    for i,(f,dt) in enumerate(fs):
        n=int(.16*SR); x=np.arange(n)/SR; add(g[0]+dt,np.sin(2*math.pi*(f*x+f*.5*x*x))*env(n,.012,.11)+.3*np.sin(4*math.pi*f*x)*env(n,.01,.13),.1,g[1])
chirp([(620,0),(930,.17)],(k3+1.25,.05)); chirp([(780,0),(620,.2),(520,.42)],(k5+3.0,.035))
# music: low drone, opening to a warm chord once the sprout is found
def pad(f,a,b,g,pan):
    n=int((b-a)*SR); x=np.arange(n)/SR; s=sum(np.sin(2*math.pi*f*h*(1+d)*x+q.uniform(0,6))/h**1.7 for h in(1,2,3,4,5) for d in(-.0018,.0021)); add(a,s*np.clip(x/2.6,0,1)**1.5*np.clip((b-a-x)/3.,0,1)**1.2*(1+.12*np.sin(2*math.pi*.17*x)),pan,g)
for f,g in((55,.055),(82.41,.03)): pad(f,0,st['s4']+2.5,g,0)
for f,p in((110,-.3),(164.81,.3),(130.81,0)): pad(f,LEAD+2,st['s4']+2.5,.012,p)
for f,g,p in((43.65,.055,0),(87.31,.035,0),(130.81,.022,-.4),(174.61,.016,.3),(220,.014,-.1),(329.63,.008,.5)): pad(f,st['s4'],st['s6']+1.5,g,p)
for f,g,p in((65.41,.055,0),(98,.035,0),(164.81,.022,-.4),(196,.018,.4),(246.94,.011,-.2),(293.66,.009,.2),(392,.007,.5)): pad(f,st['s6']-1.2,DUR,g,p)
def note(t,f,g,pan):
    n=int(3.5*SR); x=np.arange(n)/SR; add(t,(np.sin(2*math.pi*f*x)*np.exp(-x*1.5)+.35*np.sin(2*math.pi*2*f*x)*np.exp(-x*2.6)+.1*np.sin(2*math.pi*3.01*f*x)*np.exp(-x*5))*env(n,.006,.3),pan,g)
for i,(dt,f) in enumerate(((.6,523.25),(1.5,659.26),(2.4,880),(3.9,783.99))): note(st['s4']+dt,f,.035,(-.4,.3,-.1,.4)[i])
for i,(dt,f) in enumerate(((1.6,659.26),(2.5,783.99),(3.7,987.77),(5.2,783.99),(6.6,659.26),(8.4,523.25))): note(st['s6']+dt,f,.035,(-.3,.3,0,-.4,.4,0)[i])
# simple reverb: exponentially decaying noise, by FFT
n=int(2.4*SR); ir=np.stack([bp(q.standard_normal(n),200,5000)*np.exp(-np.arange(n)/SR*2.6) for _ in(0,1)],-1); ir/=np.sqrt((ir**2).sum(0)); M=2**math.ceil(math.log2(N+n))
wetm=np.fft.irfft(np.fft.rfft(mix,M,axis=0)*np.fft.rfft(ir,M,axis=0),axis=0)[:N]; mix=mix+.32*wetm; mix*=np.clip((DUR-T)/2.2,0,1)[:,None]
mix=np.tanh(mix/np.percentile(np.abs(mix),99.9)*.8)*.85; os.makedirs('cache/film',exist_ok=True); wavfile.write(os.path.join(os.path.dirname(os.path.abspath(__file__)),'cache/film/sound.wav'),SR,(mix*32767).astype('i2'))
print('%.2f s, shots at'%DUR,{k:round(v,2) for k,v in st.items()},'stops',round(k3,2),round(k5,2),'peak %.2f rms %.3f'%(abs(mix).max(),mix.std()))
