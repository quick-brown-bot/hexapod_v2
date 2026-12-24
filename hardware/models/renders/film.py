# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["mitsuba==3.10.0", "numpy", "scipy", "pillow"]
# ///
"""Short film "Kielek" (The Sprout): renders one shot. Usage: uv run film.py SHOT [width] [spp] [first] [last] [step].
Frames go to cache/film/SHOT/. film.sh renders all shots and adds the sound (soundtrack.py). See README.md."""
import sys
import drjit as dr
from concurrent.futures import ThreadPoolExecutor
from scene import *
from grade import grade, save
import filmplan as fp

ARG=[a for a in sys.argv if a!='--keep']; NAME=ARG[1]; arg=lambda i,d: int(ARG[i]) if len(ARG)>i else d
SH=fp.SHOTS[NAME]; NF=int(SH['dur']*fp.FPS); W=arg(2,1920); SPP=arg(3,96); FR=range(arg(4,0),min(arg(5,NF),NF),arg(6,1)); H=int(round(W/2.39/2))*2
SUB=5; OUTD=B+'film/%s/'%NAME; os.makedirs(OUTD,exist_ok=True); set_prefix(NAME+'_')
if '--keep' in sys.argv and all(os.path.exists(OUTD+'%04d.png'%i) for i in FR): print(NAME,'already rendered'); sys.exit()
SUN=sun_dir(130,SH.get('sun_el',8.)); CEN=SH['centre']; G0=fp.G0; WATER=fp.WATER; PLANT=np.array([142.,0.])

# ---------- world ----------
def ground(x,y,fine=True):
    x=np.asarray(x,'f8'); y=np.asarray(y,'f8'); d=np.hypot(np.maximum(np.maximum(x-900,-3600-x),0),y)          # distance to the walked line
    h=G0+13*fbm(x/420+3.1,y/420+8.7,3)+np.clip((d-500)/2500,0,1)*(75*fbm(x/1700+2.2,y/1700+5.1,3)+25)
    for bx,by,rx,ry,dep in fp.PUDDLES: h=h-dep*np.exp(-((x-bx)/rx)**2-((y-by)/ry)**2)
    h=h+np.clip((d-3500)/9000,0,1)*380*fbm(x/3600,y/3600,4)
    h=h+np.clip((d-14000)/30000,0,1)**1.3*12000*np.clip(fbm(x/15000+5.2,y/15000+1.4,6,0.5,True)+0.25,0,None)
    if fine:
        dry=np.clip((h-WATER)/10,0,1); w=np.clip(fbm(x/500+9,y/500+4,2)*2+.6,0,1)*dry
        h=h+1.9*w*(1-np.abs(np.sin((x*.83+y*.56+42*fbm(x/260,y/260,3))*np.pi/52)))*np.clip(1.6-d/2600,0,1)          # wind ripples
        h=h+2.4*fbm(x/38,y/38,4,0.55)+0.8*fbm(x/6,y/6,3,0.6)*np.clip(1.5-d/1500,0,1)
    return h
def boxes(name,L,mat):
    """L: list of (centre, half size, rotation matrix)."""
    c=np.array([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)],float); q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    V,F,N,U=[],[],[],[]
    for ce,hs,R in L:
        for f in q:
            p=c[list(f)]*hs; n=np.cross(p[1]-p[0],p[2]-p[0]); n/=np.linalg.norm(n)+1e-9; k=len(V)*4; V.append(p@R.T+ce); N.append(np.tile(n@R.T,(4,1)))
            i,j=[a for a in range(3) if a!=np.abs(n).argmax()]; U.append(p[:,[i,j]]/420+np.array(ce)[:2]/777); F+=[(k,k+1,k+2),(k,k+2,k+3)]
    return mesh(name,np.concatenate(V),np.array(F),mat,np.concatenate(N),np.concatenate(U))
def ruins():
    q=np.random.default_rng(12); L=[]
    for az,dist,ht,nx,ny in fp.TOWERS:
        a=math.radians(az); c=np.array([-900+dist*math.cos(a),dist*math.sin(a)]); s,cw=230.,300.; R=rz(q.uniform(0,3))@ry_up(math.radians(q.uniform(-5,5)))@rz(q.uniform(0,3))
        o=np.array([c[0],c[1],float(ground(c[0],c[1]))-150]); nf=int(ht/s); top=nf*np.clip(.35+q.random((nx+1,ny+1))*.75+np.linspace(-.25,.3,nx+1)[:,None],.15,1)
        for i in range(nx+1):
            for j in range(ny+1):
                p=np.array([(i-nx/2)*cw,(j-ny/2)*cw]); hh=top[i,j]*s*q.uniform(1,1.08)
                if i in(0,nx) or j in(0,ny): L.append((o+R@[p[0],p[1],hh/2],[17,17,hh/2],R))
                for k in range(1,int(top[i,j])+1):
                    if i<nx and j<ny and q.random()<.93: L.append((o+R@[p[0]+cw/2,p[1]+cw/2,k*s],[cw/2,cw/2,9],R))
                    for ed,on in (((1,0),i<nx and j in(0,ny)),((0,1),j<ny and i in(0,nx))):
                        if on and q.random()<.72: L.append((o+R@[p[0]+ed[0]*cw/2,p[1]+ed[1]*cw/2,(k-1)*s+50],[cw/2 if ed[0] else 6,cw/2 if ed[1] else 6,45],R))
    for x,y,l,w,t,rx,ry in fp.SLABS:          # broken slabs near the path
        R=rz(rx)@ry_up(ry); L.append(([x,y,float(ground(x,y))+l*.35*abs(math.sin(ry))],[l,w,t],R))
    for x,y,ti,yaw in fp.POLES:
        R=rz(yaw)@ry_up(ti); o=np.array([x,y,float(ground(x,y))-40]); L.append((o+R@[0,0,520],[13,13,520],R)); L.append((o+R@[0,0,960],[8,170,9],R)); L.append((o+R@[0,0,840],[7,120,8],R))
        for yy in(-150,-75,75,150): L.append((o+R@[0,yy,982],[5,5,14],R))
    return L
def reject(x,y,s,clear=9):
    if s<=clear: return math.hypot(x-PLANT[0],y-PLANT[1])<14+2*s
    if s>100: return (y<700 and x>-9000) or math.hypot(x+900,y)<2600
    return (-3700<x<1000 and abs(y)<330+s) or (x>-1700 and -1500<y<200) or math.hypot(x-SH['clear'][0],y-SH['clear'][1])<500 or (y<-500)

scene={'type':'scene','integrator':{'type':'path','max_depth':8}}
P,f,N,uv=terrain(ground,CEN,SH.get('fine',1100),1000,650,2600); scene['ground']=mesh('ground',P,f,SOIL,N,uv)
for n,a in (('grit',(9000,1,10,1000,.7,2.6,1.4,.1)),('pebbles',(2600,3,20,1300,2.2,13,2.6,.15)),('stones',(170,4,420,2900,14,75,2.2,.35)),('boulders',(50,5,2600,26000,140,1300,1.6,.35))):
    v,f,N,uv=scatter(*a,ground,(CEN if n!='boulders' else (-900,0)),reject); scene[n]=mesh(n,v,f,RK,N,uv)
conc=np.array([.21,.185,.165])[None,None]*(1+.22*g2+.12*g3+.25*g1)[...,None]
scene['ruins']=boxes('ruins',ruins(),mi.load_dict({'type':'twosided','b':{'type':'principled','base_color':tex(conc),'roughness':.8,'specular':.4}}))
scene['sky']=envmap(SUN)
WB=mi.load_dict({'type':'principled','base_color':{'type':'rgb','value':[.028,.02,.014]},'roughness':.02,'specular':.55})
scene['water']={'type':'rectangle','to_world':T().translate([0,0,WATER-.6]).scale([9000,9000,1]),'bsdf':WB}

# water around the robot: a fine sheet that carries the ripples of footsteps
WN=640; WS=1500.; wx=np.linspace(-WS/2,WS/2,WN); WX,WY=np.meshgrid(wx+SH['wcentre'][0],wx+SH['wcentre'][1],indexing='ij'); I=np.arange(WN*WN).reshape(WN,WN)
WF=np.concatenate([np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:]],-1).reshape(-1,3),np.stack([I[:-1,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,3)])
def water_at(t):
    h=np.zeros((WN,WN),'f4')
    for tl,x,y in EVENTS:
        a=t-tl
        if 0<a<4.5:
            r=np.hypot(WX-x,WY-y); d=r-210*a; h+=(1.5*math.exp(-a*.95)*np.exp(-(d/42)**2)*np.cos(d*2*np.pi/27)/(1+r/170)).astype('f4')
    h+=.05*np.sin(WX/23+WY/41+t*2.1)+.05*np.sin(WY/19-WX/57+t*1.7)
    e=np.clip((WS/2-np.maximum(abs(WX-SH['wcentre'][0]),abs(WY-SH['wcentre'][1])))/150,0,1); h=h*e; gx,gy=np.gradient(h,wx[1]-wx[0]); n=np.stack([-gx,-gy,np.ones_like(gx)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True)
    return np.stack([WX,WY,WATER+h],-1).reshape(-1,3),n.reshape(-1,3)

# ---------- robot, merged per material ----------
GR={}
for n,k,t,uv,link in parts():
    N,_=corner_normals(t); GR.setdefault(k,{}).setdefault(link,[]).append((t.reshape(-1,3),N,uv.reshape(-1,2)))
v,fi=ico(4); C=[np.array([145.0,y,78.]) for y in(-22.,22.)]; tri=v[fi]
GR['gloss'].setdefault('body',[]).extend([((c-8.2*nE)+9*tri.reshape(-1,3),tri.reshape(-1,3),np.zeros((len(fi)*3,2))) for c in C])
E=[]
for c in C:
    P,f=ring(c,7.0,9.5,1.2); t=P[f]; m=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); m/=np.linalg.norm(m,axis=1,keepdims=True)+1e-12; E.append((t.reshape(-1,3),np.repeat(m,3,0),np.zeros((len(f)*3,2))))
GR['eye']={'body':E}
ROB={}
for k,g in GR.items():
    sl,VV,NN,UU,o=[],[],[],[],0
    for link,l in g.items():
        c=sum(len(x[0]) for x in l); sl.append((link,o,o+c)); o+=c
        for a,b_,c_ in l: VV.append(a); NN.append(b_); UU.append(c_)
    ROB[k]=(np.concatenate(VV).astype('f4'),np.concatenate(NN).astype('f4'),sl); d=mesh('rob_'+k,ROB[k][0],np.arange(o).reshape(-1,3),MAT.get(k),ROB[k][1],np.concatenate(UU))
    if k=='eye': d['bsdf']={'type':'twosided','b':{'type':'diffuse','reflectance':{'type':'rgb','value':[.5,.3,.05]}}}; d['emitter']={'type':'area','radiance':{'type':'rgb','value':[13.,5.,.7]}}
    scene['rob_'+k]=d

# ---------- the sprout ----------
def sprout(t,gust=1.):
    """Bent stem with leaves, about 62 mm tall. Returns vertices, faces, normals."""
    sw=gust*(3.2*math.sin(t*2.3)+1.6*math.sin(t*5.1+1)); base=np.array([PLANT[0],PLANT[1],float(ground(*PLANT))-1.5]); V,F=[],[]; o=0
    cur=lambda u: base+np.array([5*math.sin(u*2.6)+sw*u*u*.6,-4*u*u+sw*u*u,58*u-4*u*u])
    def tube(path,rad,m=10):
        nonlocal o
        n=len(path)
        for i,p in enumerate(path):
            d=path[min(i+1,n-1)]-path[max(i-1,0)]; d/=np.linalg.norm(d); a=np.cross(d,[0,1,.1]); a/=np.linalg.norm(a); b_=np.cross(d,a)
            for j in range(m): q=2*np.pi*j/m; V.append(p+rad(i/(n-1))*(math.cos(q)*a+math.sin(q)*b_))
        for i in range(n-1):
            for j in range(m): a0,b0=o+i*m+j,o+i*m+(j+1)%m; F.extend([(a0,b0,b0+m),(a0,b0+m,a0+m)])
        o+=n*m
    tube([cur(u) for u in np.linspace(0,1,22)],lambda u:1.5-.8*u)
    for u0,az,ln,wd,up in ((.42,2.3,19,7.5,.55),(.55,-1.0,22,8.5,.5),(.78,3.6,20,8,.8),(.9,.35,21,8,.75),(1.,1.9,15,5.5,1.5),(1.,-1.6,13,5,1.6)):
        r0=cur(u0); az=az+sw*.02; h=np.array([math.cos(az),math.sin(az),0]); s_=np.array([-h[1],h[0],0]); nu,nv=16,9
        for i in range(nu):
            u=i/(nu-1); el=up+.35-1.35*u*(1.2-up*.5); p=r0+ln*(h*math.sin(u*1.35)/1.0+np.array([0,0,1.])*(up*u-.75*u*u)) ; w=wd*math.sin(np.pi*min(u*.97+.03,1))**.75*(1-.35*u)
            for j in range(nv): v_=2*j/(nv-1)-1; V.append(p+s_*w*v_+np.array([0,0,1.])*(abs(v_)**1.4*w*.38+.25*math.sin(u*22)*abs(v_)))
        for i in range(nu-1):
            for j in range(nv-1): a0=o+i*nv+j; F.extend([(a0,a0+nv,a0+nv+1),(a0,a0+nv+1,a0+1)])
        o+=nu*nv
    V=np.array(V); F=np.array(F); return V,F,vnorm(V,F)
pv,pf,pn=sprout(0); leaf=np.array([.17,.31,.075])[None,None]*(1+.12*g2+.1*g1)[...,None]
scene['sprout']=mesh('sprout',pv,pf,{'type':'principledthin','base_color':tex(leaf),'roughness':.42,'diff_trans':.95,'spec_trans':0.,'eta':1.45},pn,pv[:,:2]/90)
if SH.get('fill'):
    q=SH['fill']; scene['fill']={'type':'rectangle','to_world':T().look_at(origin=list(q[0]),target=list(q[1]),up=[0,0,1]).scale([420,300,1]),'emitter':{'type':'area','radiance':{'type':'rgb','value':list(np.array([4.4,5.2,6.2])*q[2])}}}

EVENTS=[(tl,x,y) for tl,x,y in fp.footfalls(NAME) if ground(x,y)<WATER+1]
wv,wn_=water_at(0); scene['wsheet']=mesh('wsheet',wv,WF,WB,wn_)
S=mi.load_dict(scene); par=mi.traverse(S); den=mi.OptixDenoiser([W,H],albedo=True,normals=True)
MIST=np.zeros((512,512)); a=np.arange(512)*2*np.pi/512
for o,sg in ((1.,40),(.6,16),(.35,7),(.2,3)): MIST+=o*tile_noise(512,sg,int(sg)+50)
MIST=mi.load_dict({'type':'bitmap','bitmap':mi.Bitmap((.5+.17*MIST).clip(0,1).astype('f4')[...,None]),'raw':True})
from mitsuba.python.ad.integrators.common import ADIntegrator
class Hazy(ADIntegrator):
    """Path tracer plus aerial haze per camera sample, so it stays right through depth of field, motion blur and water reflections."""
    def __init__(self,p):
        super().__init__(p); self.path=mi.load_dict({'type':'path','max_depth':8}); self.dens=mi.Float(1); self.t=mi.Float(0)
        self.wat=[mi.ShapePtr(x) for x in S.shapes() if x.id() in('water','wsheet')]; assert len(self.wat)==2
    def haze(self,d):          # same as haze_col() in scene.py
        z=dr.maximum(d.z,.03); c=dr.clip(d.x*float(SUN[0])+d.y*float(SUN[1])+z*float(SUN[2]),-1,1); k=dr.exp(-z*5.5); C=lambda *v: mi.Color3f(*v)
        return .8*(C(.055,.115,.20)*(1-k)+C(.42,.33,.29)*k+C(1.5,.62,.20)*(dr.exp((c-1)*7)*dr.exp(-z*2.6)*.9)+C(3.,1.55,.65)*(dr.exp((c-1)*70)*.9))
    def amount(self,t,p):
        q=dr.zeros(mi.SurfaceInteraction3f,dr.width(t)); q.uv=mi.Point2f(p.x/9000-self.t*.033,p.y/9000+p.z/4000); m=(MIST.eval_1(q)-.5)*2.4*dr.exp(-dr.maximum(p.z-G0,0)/900)
        f=1-dr.exp(-dr.maximum(t-1100,0)*self.dens/22000*(1+1.1*dr.clip(m,-.8,2))); return dr.maximum(f,.03*self.dens*(1-dr.exp(-dr.maximum(t-1150,0)/700)))
    def sample(self,mode,scene,sampler,ray,active,**_):
        si=scene.ray_intersect(ray,active); hit=si.is_valid(); L=self.path.sample(scene,sampler,ray,None,active)[0]; L=dr.minimum(mi.Color3f(L),24)
        wat=hit&((si.shape==self.wat[0])|(si.shape==self.wat[1])); n=mi.Vector3f(si.sh_frame.n); cs=dr.abs(dr.dot(ray.d,n)); R=ray.d-2*dr.dot(ray.d,n)*n; R.z=dr.abs(R.z)
        s2=scene.ray_intersect(mi.Ray3f(si.p+mi.Vector3f(0,0,.8),R),wat); h2=wat&s2.is_valid()
        L+=dr.select(h2,self.haze(R)*(self.amount(dr.select(h2,s2.t,0),s2.p)*(.04+.96*(1-cs)**5)),0)
        f=dr.select(hit,self.amount(dr.select(hit,si.t,0),si.p),dr.clip(self.dens-1,0,3)*.18); L=L*(1-f)+self.haze(ray.d)*f
        ft=si.bsdf().eval_features(si,hit); al=dr.select(hit,mi.Color3f(ft.diffuse_albedo)+mi.Color3f(ft.specular_reflectance),mi.Color3f(.8))*(1-f)+.8*f; nn=dr.select(hit,n,mi.Vector3f(0))
        return L,mi.Bool(True),[al.x,al.y,al.z,nn.x,nn.y,nn.z,dr.select(hit,si.t,0)],None
    def aov_names(self,*_): return ['al.R','al.G','al.B','n.X','n.Y','n.Z','d.T']
INT=Hazy(mi.Properties()); den0=mi.OptixDenoiser([W,H])
def put(name,v,n): par[name+'.positions']=mi.TensorXf(np.ascontiguousarray(v,'f4')); par[name+'.normals']=mi.TensorXf(np.ascontiguousarray(n,'f4'))
def set_robot(t):
    LK=links(*fp.robot(NAME,t,ground))
    for k,(v,n,sl) in ROB.items():
        a,b=np.empty_like(v),np.empty_like(n)
        for link,i,j in sl: R,o=LK[link]; R4=R.astype('f4'); a[i:j]=v[i:j]@R4.T+o.astype('f4'); b[i:j]=n[i:j]@R4.T
        put('rob_'+k,a,b)
q=np.random.default_rng(5); DUST=q.random((2600,3)); DS=q.random(2600)
def render(i):
    t0=i/fp.FPS; acc=None; dens=fp.haze(NAME,t0); INT.dens=dr.opaque(mi.Float,dens); INT.t=dr.opaque(mi.Float,t0)
    put('wsheet',*water_at(t0)); pv,_,pn=sprout(t0,SH.get('gust',1.)); put('sprout',pv,pn)
    par['rob_eye.emitter.radiance.value']=mi.Color3f(*[float(x)*fp.eyes(NAME,t0) for x in(13.,5.,.7)])
    for s in range(SUB):
        t=t0+(s+.5)/SUB*.5/fp.FPS; set_robot(t); par.update(); CAM,TGT,FOV,FD,AP=fp.camera(NAME,t)
        cam=mi.load_dict({'type':'thinlens','fov':FOV,'fov_axis':'x','aperture_radius':AP,'focus_distance':FD,'near_clip':5,'far_clip':3e5,'to_world':T().look_at(origin=list(CAM),target=list(TGT),up=[0,0,1]),
          'film':{'type':'hdrfilm','width':W,'height':H,'rfilter':{'type':'gaussian'},'pixel_format':'rgb'},'sampler':{'type':'independent'}})
        im=np.nan_to_num(np.array(mi.render(S,integrator=INT,sensor=cam,spp=max(1,SPP//SUB),seed=i*SUB+s))); acc=im if acc is None else acc+im
    im=(acc/SUB).astype('f4'); al=den0(mi.TensorXf(im[...,3:6].clip(0,1))); nn=den0(mi.TensorXf(im[...,6:9]*.5+.5))*2-1          # clean guides first: they are noisy where the lens blurs
    rgb=np.array(den(mi.TensorXf(im[...,:3]),albedo=al,normals=nn))
    CAM,TGT,FOV,FD,AP=fp.camera(NAME,t0+.25/fp.FPS); V,bas=view_rays(CAM,TGT,FOV,W,H)
    del al,nn; dr.flush_malloc_cache()          # several shots share one GPU
    return i,t0,rgb,im[...,9],V,CAM,bas,FD,AP,dens
def finish(a):
    i,t,rgb,z,V,CAM,bas,FD,AP,dens=a; hz=haze_col(V,SUN).astype('f4'); c=rgb
    # dust in the wind
    xr,yu,fw,tn=bas; box=np.array([2600,2600,700.]); w=np.array([330*dens,-70,0]); p=(DUST*box+w*t+np.stack([0*DS,25*np.sin(t*1.3+DS*40),18*np.sin(t*1.9+DS*70)],-1)-CAM)%box-box/2; p[:,2]=(DUST[:,2]*box[2]+G0+18*np.sin(t*1.9+DS*70))-CAM[2]
    d=p@fw; ok=(d>70)&(DS<.38*dens); lay=np.zeros(z.shape,'f4'); s=W/1920
    for d_,x,y,v_ in zip(d[ok],p[ok]@xr/d[ok]/tn,p[ok]@yu/d[ok]/tn,(p[ok]-w*.5/fp.FPS)):
        if abs(x)>1.05 or abs(y)>1.1*H/W: continue
        px,py=(x+1)/2*W,H/2-y*W/2; d2=v_@fw; ux=((v_@xr/d2/tn+1)/2*W-px) if d2>50 else 0; blur=max(AP*abs(1/FD-1/d_)/tn*W*.5,.55*s,.55/d_/tn*W/2); r=int(blur*1.3+abs(ux)/2+2); r=min(r,70)
        xi,yi=int(px),int(py)
        if xi-r<0 or yi-r<0 or xi+r>=W or yi+r>=H or (0<z[yi,xi]<d_): continue
        g=np.mgrid[-r:r+1,-r:r+1]; ax=max(abs(ux)/2+blur,blur); q_=(g[1]/ax)**2+(g[0]/blur)**2; k=1/(1+np.exp((q_-1)*5)); lay[yi-r:yi+r+1,xi-r:xi+r+1]+=(k*min(.42,.9*s*s/(ax*blur)+.02)).astype('f4')
    c=c+hz*lay[...,None]*.75
    save(grade(c,np.zeros_like(z),V,hz,1.15*SH.get('exp',1.),seed=i),OUTD+'%04d.png'%i)
import time; T0=time.time()
with ThreadPoolExecutor(5) as ex:
    fut=[]
    for i in FR:
        if os.path.exists(OUTD+'%04d.png'%i) and '--keep' in sys.argv: continue
        fut.append(ex.submit(finish,render(i)))
        while sum(not x.done() for x in fut)>8: time.sleep(.02)
    for x in fut: x.result()
print(NAME,len(fut),'frames, %.2f s each'%((time.time()-T0)/max(1,len(fut))))
