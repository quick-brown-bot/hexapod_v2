# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["numpy", "scipy", "pillow"]
# ///
"""Haze, bloom, tone mapping and grain for a shot.py render. Usage: uv run grade.py [name] [exposure]"""
import os,sys,numpy as np
from scipy.ndimage import gaussian_filter,zoom
from PIL import Image
P=os.path.dirname(os.path.abspath(__file__))+'/cache/'+(sys.argv[1] if len(sys.argv)>1 else 'shot')
d=np.load(P+'.npz'); c=d['rgb'].astype('f8'); z=d['depth']; EXP=float(sys.argv[2]) if len(sys.argv)>2 else 1.15
H,W=z.shape; s=W/2560
f=np.where(z>0,1-np.exp(-np.maximum(z-1100,0)/22000.),0.)          # aerial haze, sky itself untouched
f=np.maximum(f,np.where(z>0,0.03*(1-np.exp(-np.maximum(z-1150,0)/700.)),0))[...,None]
c=c*(1-f)+d['haze']*.8*f
c=np.maximum(c,0)*EXP
b=np.minimum(np.maximum(c-.9,0),25); bl=sum(w*np.stack([gaussian_filter(b[...,i],r*s) for i in range(3)],-1) for r,w in((5,.10),(18,.07),(60,.035),(170,.018)))
c=c+bl
yy,xx=np.mgrid[0:H,0:W]; q=((xx/W-.5)**2*1.0+((yy/H-.5)*H/W)**2*1.6); c*=(1-1.05*q)[...,None]
def aces(x): return np.clip(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0,1)
c=aces(c*.8); c=np.where(c<=.0031308,12.92*c,1.055*np.power(np.maximum(c,1e-9),1/2.4)-.055)
l=c.mean(-1,keepdims=True); c=c+(1-l)**3*np.array([-.012,.002,.018])+l**2*np.array([.012,.002,-.016])
c=l+(c-l)*1.06
c+=gaussian_filter(np.random.default_rng(1).standard_normal((H,W)),.6*max(s,.5))[...,None]*.006
Image.fromarray((np.clip(c,0,1)*255+.5).astype('u1')).save(P+'.png'); print(P+'.png')
