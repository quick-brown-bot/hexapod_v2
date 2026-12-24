# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["numpy", "scipy", "pillow"]
# ///
"""Haze, bloom, tone mapping and grain for a shot.py render. Usage: uv run grade.py [name] [exposure]"""
import os,sys,numpy as np
from scipy.ndimage import gaussian_filter,zoom
from PIL import Image
def aces(x): return np.clip(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0,1)
def blur(b,r):          # large radii on a reduced copy: same look, much faster
    k=max(1,int(r//6)); H,W=b.shape[:2]
    if k==1: return np.stack([gaussian_filter(b[...,i],r) for i in range(3)],-1)
    h,w=H//k*k,W//k*k; s=np.pad(b,((0,(k-H%k)%k),(0,(k-W%k)%k),(0,0)),mode='edge'); s=s.reshape(s.shape[0]//k,k,s.shape[1]//k,k,3).mean((1,3))
    s=np.stack([gaussian_filter(s[...,i],r/k) for i in range(3)],-1); return zoom(s,(k,k,1),order=1,grid_mode=True,mode='nearest')[:H,:W]
def grade(c,z,V,haze,EXP=1.15,seed=1):
    """Linear render to display values. z: distance in mm (0 = sky or already hazed)."""
    c=c.astype('f4'); H,W=z.shape; s=W/2560
    f=np.where(z>0,1-np.exp(-np.maximum(z-1100,0)/22000.),0.)          # aerial haze, sky itself untouched
    f=np.maximum(f,np.where(z>0,.03*(1-np.exp(-np.maximum(z-1150,0)/700.)),0))[...,None].astype('f4')
    c=np.maximum(c*(1-f)+haze.astype('f4')*.8*f,0)*EXP
    b=np.minimum(np.maximum(c-.9,0),25); c=c+sum(w*blur(b,r*s) for r,w in((5,.10),(18,.07),(60,.035),(170,.018)))
    yy,xx=np.mgrid[0:H,0:W].astype('f4'); q=((xx/W-.5)**2*1.0+((yy/H-.5)*H/W)**2*1.6); c=c*(1-1.05*q)[...,None]
    c=aces(c*.8); c=np.where(c<=.0031308,12.92*c,1.055*np.power(np.maximum(c,1e-9),1/2.4)-.055)
    l=c.mean(-1,keepdims=True); c=c+(1-l)**3*np.array([-.012,.002,.018],'f4')+l**2*np.array([.012,.002,-.016],'f4')
    c=l+(c-l)*1.06
    return c+gaussian_filter(np.random.default_rng(seed).standard_normal((H,W)),.6*max(s,.5))[...,None]*.006
def save(c,fn):          # rename at the end: an interrupted run leaves no broken frame
    Image.fromarray((np.clip(c,0,1)*255+.5).astype('u1')).save(fn+'.tmp',format='PNG',compress_level=3); os.replace(fn+'.tmp',fn)
if __name__=='__main__':
    P=os.path.dirname(os.path.abspath(__file__))+'/cache/'+(sys.argv[1] if len(sys.argv)>1 else 'shot')
    d=np.load(P+'.npz'); save(grade(d['rgb'],d['depth'],d['V'],d['haze'],float(sys.argv[2]) if len(sys.argv)>2 else 1.15),P+'.png'); print(P+'.png')
