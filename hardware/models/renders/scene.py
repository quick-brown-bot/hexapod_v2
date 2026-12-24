"""Shared parts of the hexapod_v2 renders: noise, materials, robot meshes and IK, terrain, stones, sky, haze. Used by shot.py and film.py."""
import json, os, math, numpy as np
import mitsuba as mi
mi.set_variant('cuda_ad_rgb')
from scipy.ndimage import gaussian_filter
from mitsuba import ScalarTransform4f as T
B=os.path.dirname(os.path.abspath(__file__))+"/cache/"; os.makedirs(B+"ply",exist_ok=True)
rng=np.random.default_rng(7)

# ---------- noise ----------
LAT=np.random.default_rng(3).random((512,512)).astype('f4')
def vn(x,y):
    xi=np.floor(x).astype(int); yi=np.floor(y).astype(int); fx=x-xi; fy=y-yi
    fx=fx*fx*fx*(fx*(fx*6-15)+10); fy=fy*fy*fy*(fy*(fy*6-15)+10)
    g=lambda a,b: LAT[a%512,b%512]
    return (g(xi,yi)*(1-fx)+g(xi+1,yi)*fx)*(1-fy)+(g(xi,yi+1)*(1-fx)+g(xi+1,yi+1)*fx)*fy*1.0-0.5
def fbm(x,y,o=5,g=0.5,ridge=False):
    s=0;a=1
    for i in range(o):
        n=vn(x+17.3*i,y-9.1*i); n=(0.5-2*np.abs(n)) if ridge else n
        s=s+a*n; a*=g; x,y=(0.8*x-0.6*y)*2.03,(0.6*x+0.8*y)*2.03
    return s

PRE=''          # file prefix, so that parallel renders do not share files
def set_prefix(p):
    global PRE; PRE=p
def mesh(name,v,f,bsdf,n=None,uv=None):
    cols=[v]+([n] if n is not None else [])+([uv] if uv is not None else []); names=['x','y','z']+(['nx','ny','nz'] if n is not None else [])+(['u','v'] if uv is not None else [])
    A=np.concatenate(cols,1).astype('<f4'); fr=np.empty(len(f),dtype=np.dtype([('c','u1'),('i','<i4',3)])); fr['c']=3; fr['i']=f; fn=B+'ply/'+PRE+name+'.ply'
    with open(fn,'wb') as o:
        o.write(('ply\nformat binary_little_endian 1.0\nelement vertex %d\n'%len(A)+''.join('property float %s\n'%q for q in names)+'element face %d\nproperty list uchar int vertex_indices\nend_header\n'%len(f)).encode()); o.write(A.tobytes()); o.write(fr.tobytes())
    return {'type':'ply','filename':fn,'bsdf':bsdf}
def gridnormals(P):
    a=np.gradient(P,axis=0); b=np.gradient(P,axis=1); n=np.cross(a,b); n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-12
    return n*np.sign(n[...,2:3]+1e-9)

# ---------- textures ----------
def tile_noise(n,sig,seed):
    a=np.random.default_rng(seed).standard_normal((n,n)); a=gaussian_filter(a,sig,mode='wrap'); return (a-a.mean())/a.std()
def tex(a,raw=True,scale=1.0):
    a=np.clip(a,0,1).astype('f4'); a=a[...,None] if a.ndim==2 else a
    return {'type':'bitmap','bitmap':mi.Bitmap(a),'raw':raw,'to_uv':T().scale([scale,scale,1])}
grime=0.5*tile_noise(1024,40,1)+0.35*tile_noise(1024,10,2)+0.25*tile_noise(1024,2,4)
micro=tile_noise(1024,1.1,5)
scr=np.zeros((1024,1024))
for _ in range(260):
    x,y=rng.random(2)*1024; a=rng.normal(0.5,0.5); L=rng.integers(15,130); t=np.arange(L)
    scr[(y+t*math.sin(a)).astype(int)%1024,(x+t*math.cos(a)).astype(int)%1024]=rng.random()
scr=gaussian_filter(scr,0.6,mode='wrap')
def paint(col,rough,var=0.10,dust=0.25,spec=0.5,bump=0.1,metal=0.0):
    c=np.array(col)[None,None]; d=np.clip(grime*0.5+0.1,0,1)[...,None]*dust
    base=c*(1+var*grime[...,None]*0.5)*(1-d)+np.array([.30,.215,.15])*d; base=base+0.12*scr[...,None]
    return {'type':'twosided','b':{'type':'bumpmap','arbitrary':tex(0.5+0.12*micro-0.3*scr),'scale':bump,
      'bsdf':{'type':'principled','base_color':tex(base),'roughness':tex(rough+0.10*grime+0.1*d[...,0]),'specular':spec,'metallic':metal}}}
MAT={'plate':paint((.12,.12,.125),.42),'mount':paint((.05,.052,.056),.45),
 'print':paint((.045,.047,.052),.40,dust=.22),'shin':paint((.62,.57,.47),.42,dust=.3),'boot':paint((.018,.018,.018),.62,dust=.45),
 'steel':paint((.62,.62,.63),.25,metal=1.,dust=.05),'servo':paint((.02,.035,.075),.32,dust=.1),'horn':paint((.6,.6,.58),.4),
 'pale':paint((.66,.60,.49),.38,dust=.30),'dark':paint((.04,.042,.047),.36,dust=.2),'gloss':{'type':'twosided','b':{'type':'principled','base_color':{'type':'rgb','value':[.006,.006,.007]},'roughness':.08,'specular':.6}}}
MAT={k:mi.load_dict(v) for k,v in MAT.items()}

# ---------- robot ----------
def load(n):
    d=np.fromfile(B+"mesh/%s.stl"%n,dtype=np.dtype([('n','<3f4'),('v','<9f4'),('a','<u2')]),offset=84); return d['v'].reshape(-1,3,3).astype('f8')
def corner_normals(t,deg=16):
    fn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); ar=np.linalg.norm(fn,axis=1,keepdims=True); u=fn/(ar+1e-12)
    _,idx=np.unique(np.round(t.reshape(-1,3),3),axis=0,return_inverse=True); idx=idx.ravel(); fi=np.repeat(np.arange(len(t)),3)
    o=np.argsort(idx,kind='stable'); st=np.flatnonzero(np.r_[True,np.diff(idx[o])!=0]); en=np.r_[st[1:],len(o)]
    N=np.zeros((len(fi),3)); c=math.cos(math.radians(deg))
    for a,b in zip(st,en):
        k=o[a:b]; U=u[fi[k]]; w=(U@U.T>c); N[k]=w@(fn[fi[k]])
    ln=np.linalg.norm(N,axis=1,keepdims=True); return np.where(ln>1e-9,N/(ln+1e-12),u[fi]),u
def boxuv(t,u,s=90.):
    ax=np.abs(u).argmax(1); p=t/s; r=np.empty(t.shape[:2]+(2,))
    for a,(i,j) in enumerate(((1,2),(0,2),(0,1))):
        m=ax==a; r[m]=p[m][:,:,[i,j]]
    return r
def rz(a): c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def ry_up(a): c,s=math.cos(a),math.sin(a); return np.array([[c,0,-s],[0,1,0],[s,0,c]])     # +a lifts +x
COXA=60.4; FEM=80.19; TIB=131.7
cx,cy=108.74,63.74
MOUNT={'L0_FL':(cx,cy,45),'L1_ML':(0,67,90),'L2_RL':(-cx,cy,135),'L3_FR':(cx,-cy,-45),'L4_MR':(0,-67,-90),'L5_RR':(-cx,-cy,-135)}

KNEE=('Horn_tibia','Tibia_v3','ShinPlate','Boot_v2','Bearing_tibia'); FEMP=('Femur_v3','Servo_femur','Servo_tibia','Screw_femur','Screw_tibia')
COV={'Cover_RearScale':'pale','Cover_FrontScale':'pale','Cover_Visor':'gloss'}
def parts():
    """(name, material, triangles, uv, link) of every part; link = 'body' or (leg, 'coxa'|'femur'|'tibia')."""
    for e in json.load(open(B+'manifest.json')):
        n=e['name']; t=load(n); k=COV.get(n,'dark') if e['kind']=='cover' else e['kind']
        uv=boxuv(t,np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))+rng.random(2); link='body'
        for L in MOUNT:
            if n.endswith(L):
                q=n[:-len(L)-1]
                if q not in('Servo_coxa','Screw_coxa'): link=(L,'tibia' if q in KNEE else 'femur' if q in FEMP else 'coxa')
        yield n,k,t,uv,link
def links(RB,tB,feet):
    """Rigid transform (R,t) of every link for a body pose and world foot positions (boot tips)."""
    out={'body':(RB,tB)}; H=np.array([COXA,0,0])
    for L,(mx,my,yaw) in MOUNT.items():
        R0=rz(math.radians(yaw)); O=np.array([mx,my,16.]); p=R0.T@(RB.T@(feet[L]-tB)-O); q=math.atan2(p[1],p[0]); Rc=rz(q)
        x,z=math.hypot(p[0],p[1])-COXA,p[2]; D=min(math.hypot(x,z),FEM+TIB-.5)
        A=math.atan2(z,x)+math.acos(np.clip((FEM**2+D**2-TIB**2)/(2*FEM*D),-1,1)); K=np.array([COXA+FEM*math.cos(A),0,FEM*math.sin(A)])
        tb=math.atan2(z-K[2],x+COXA-K[0])+math.pi/2; M=RB@R0@Rc; o=RB@O+tB
        for nm,R,a,b in (('coxa',np.eye(3),np.zeros(3),np.zeros(3)),('femur',ry_up(A),H,H),('tibia',ry_up(tb),K,H+[FEM,0,0])):
            RR=M@R@R0.T; out[(L,nm)]=(RR,o+M@(a-R@b)-RR@O)
    return out
nE=np.array([.993,0,-.12]); uE=np.array([0,1.,0]); wE=np.cross(nE,uE)          # eye ring frame
def ring(c,r0,r1,h,n=96):
    a=np.linspace(0,2*np.pi,n,endpoint=False); prof=[(r0,0),(r0,h),(r0+.5,h+.4),(r1-.5,h+.4),(r1,h),(r1,0)]
    P=np.concatenate([c+r*(np.cos(a)[:,None]*uE+np.sin(a)[:,None]*wE)+z*nE for r,z in prof]); f=[]
    for j in range(len(prof)-1):
        for i in range(n):
            k=(i+1)%n; f+=[(j*n+i,(j+1)*n+k,j*n+k),(j*n+i,(j+1)*n+i,(j+1)*n+k)]
    return P,np.array(f)

# ---------- terrain and stones ----------
def terrain(ground,centre,fine=900,nr=900,nfar=600,na=2600):
    """Polar ground mesh, dense around centre: vertices, faces, normals, uv."""
    r=np.unique(np.concatenate([np.linspace(1,fine,nr),np.geomspace(fine+2,75000,nfar)])); NR=len(r)
    a=np.linspace(0,2*np.pi,na+1); RR,AA=np.meshgrid(r,a,indexing='ij'); X=centre[0]+RR*np.cos(AA); Y=centre[1]+RR*np.sin(AA); Z=ground(X,Y)
    P=np.stack([X,Y,Z],-1); N=gridnormals(P); N[:,0]=N[:,-1]=(N[:,0]+N[:,-1])/2
    I=np.arange(NR*(na+1)).reshape(NR,na+1); f=np.concatenate([np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:]],-1).reshape(-1,3),np.stack([I[:-1,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,3)])
    return P.reshape(-1,3),f,N.reshape(-1,3),np.stack([X/700,Y/700],-1).reshape(-1,2)
g1,g2,g3=tile_noise(2048,60,11),tile_noise(2048,9,12),tile_noise(2048,1.2,13)
wet=np.clip(.5+.35*g1+.12*g2,0,1)
soil=np.array([.17,.115,.078])[None,None]*(1+.16*g2+.14*g3+.1*g1)[...,None]
sb={'type':'twosided','b':{'type':'bumpmap','arbitrary':tex(.5+.12*g3+.05*g2),'scale':.9,'bsdf':{'type':'principled','base_color':tex(soil*(1-.45*wet[...,None])),'roughness':tex(.82-.42*wet+.05*g3),'specular':.45}}}
SOIL=mi.load_dict(sb)
def ico(s):
    p=(1+5**.5)/2; v=[(-1,p,0),(1,p,0),(-1,-p,0),(1,-p,0),(0,-1,p),(0,1,p),(0,-1,-p),(0,1,-p),(p,0,-1),(p,0,1),(-p,0,-1),(-p,0,1)]
    f=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    v=[np.array(x)/np.linalg.norm(x) for x in v]
    for _ in range(s):
        c={}; g=[]
        def mid(a,b):
            k=(min(a,b),max(a,b))
            if k not in c: m=v[a]+v[b]; v.append(m/np.linalg.norm(m)); c[k]=len(v)-1
            return c[k]
        for a,b,d in f: x,y,z=mid(a,b),mid(b,d),mid(d,a); g+=[(a,x,z),(b,y,x),(d,z,y),(x,y,z)]
        f=g
    return np.array(v),np.array(f)
def rock(s,seed,cuts=14,rough=.05):
    v,f=ico(s); q=np.random.default_rng(seed); r=np.ones(len(v))
    for _ in range(cuts):
        n=q.standard_normal(3); n/=np.linalg.norm(n); d=q.uniform(.55,.92); c=v@n; r=np.minimum(r,np.where(c>1e-3,d/np.maximum(c,1e-3),9))
    p=v*r[:,None]; o=seed*7.7
    p=p*(1+rough*(fbm(v[:,0]*2.5+o,v[:,1]*2.5+v[:,2]*1.7,5,.55)+fbm(v[:,2]*2.5+o,v[:,0]*1.9-v[:,1],5,.55)))[:,None]
    return p*q.uniform([.8,.7,.5],[1.2,1.,.85]),f
def vnorm(v,f):
    n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); N=np.zeros_like(v)
    for k in range(3): np.add.at(N,f[:,k],n)
    return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-12)
def scatter(cnt,sub,rmin,rmax,smin,smax,pw,sink,ground,centre,reject):
    """Stones around centre, as (vertices, faces, normals, uv). reject(x,y,size) keeps areas clear."""
    base=[rock(sub,100*sub+i,rough=.05 if sub<5 else .09) for i in range(8 if sub<5 else 6)]; base=[(v,f,vnorm(v,f)) for v,f in base]
    VV,FF,NN,UU=[],[],[],[]; off=0; c=0
    while c<cnt:
        rr=math.sqrt(rng.uniform(rmin**2,rmax**2)) if rmax<3000 else math.exp(rng.uniform(math.log(rmin),math.log(rmax))); th=rng.uniform(0,2*np.pi); x,y=centre[0]+rr*math.cos(th),centre[1]+rr*math.sin(th)
        s=smin*(smax/smin)**(rng.random()**pw)
        if reject(x,y,s): continue
        v,f,n=base[rng.integers(len(base))]; q=rng.standard_normal(4); q/=np.linalg.norm(q); w,i,j,k=q
        if sub>=5: w,i,j,k=math.cos(th*3),0,0,math.sin(th*3)
        R=np.array([[1-2*(j*j+k*k),2*(i*j-k*w),2*(i*k+j*w)],[2*(i*j+k*w),1-2*(i*i+k*k),2*(j*k-i*w)],[2*(i*k-j*w),2*(j*k+i*w),1-2*(i*i+j*j)]])
        VV.append(v@R.T*s+[x,y,float(ground(np.float64(x),np.float64(y)))+s*(.6-sink-.25)]); NN.append(n@R.T); FF.append(f+off); UU.append(v[:,:2]*max(s/300,.12)+rng.random(2)+v[:,2:]*.1*max(s/300,.1)); off+=len(v); c+=1
    return np.concatenate(VV),np.concatenate(FF),np.concatenate(NN),np.concatenate(UU)
rk=np.array([.20,.155,.125])[None,None]*(1+.18*g2+.15*g3+.12*g1)[...,None]
RK=mi.load_dict({'type':'twosided','b':{'type':'bumpmap','arbitrary':tex(.5+.12*g3+.1*g2),'scale':1.2,'bsdf':{'type':'principled','base_color':tex(rk),'roughness':tex(.62-.25*wet),'specular':.5}}})

# ---------- sky and haze ----------
def sun_dir(az,el): az,el=math.radians(az),math.radians(el); return np.array([math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el)])
def skycol(D,SUN,sun=False):
    el=np.clip(D[...,2],0,1); c=np.clip(D@SUN,-1,1)[...,None]; e=el[...,None]
    zen=np.array([.055,.115,.20]); hor=np.array([.42,.33,.29]); k=np.exp(-e*5.5)
    s=zen*(1-k)+hor*k
    s=s+np.array([1.5,.62,.20])*np.exp((c-1)*7)*np.exp(-e*2.6)*.9+np.array([3.,1.55,.65])*np.exp((c-1)*70)*.9
    if sun: s=s+np.array([1.,.56,.27])*np.exp(-np.clip(np.arccos(c)/math.radians(1.7),0,9)**4)*1500
    return s
def envmap(SUN,SH=1024,SW=2048):
    v,u=np.meshgrid((np.arange(SH)+.5)/SH,(np.arange(SW)+.5)/SW,indexing='ij'); th=v*np.pi; an=2*np.pi*u
    D=np.stack([np.sin(th)*np.sin(an),np.sin(th)*np.cos(an),np.cos(th)],-1); E=skycol(D,SUN,True)
    px,py=D[...,0]/(D[...,2]+.12),D[...,1]/(D[...,2]+.12); up=D[...,2]>0; cl=np.zeros_like(px)
    cl[up]=np.clip(fbm(px[up]*.7+4,py[up]*1.5+2,6,.55)*1.6+.15,0,1); cl*=np.clip(D[...,2]*9,0,1)
    c=np.clip(D@SUN,0,1)[...,None]; lit=np.array([.17,.15,.17])+np.array([1.9,.75,.32])*c**5
    E=np.where(up[...,None]&(np.arccos(np.clip(D@SUN,-1,1))>math.radians(4))[...,None],E*(1-.65*cl[...,None])+lit*.65*cl[...,None],E)
    E[~up]=np.array([.05,.037,.028])
    return {'type':'envmap','bitmap':mi.Bitmap(E.astype('f4')),'to_world':T().rotate([1,0,0],90)}
def view_rays(CAM,TGT,FOV,W,H):
    z=(TGT-CAM)/np.linalg.norm(TGT-CAM); xr=np.cross(z,[0,0,1]); xr/=np.linalg.norm(xr); yu=np.cross(xr,z); t=math.tan(math.radians(FOV/2))
    gx,gy=np.meshgrid((np.arange(W)+.5)/W*2-1,1-(np.arange(H)+.5)/H*2); V=z+gx[...,None]*t*xr+gy[...,None]*t*H/W*yu
    return V/np.linalg.norm(V,axis=-1,keepdims=True),(xr,yu,z,t)
def haze_col(D,SUN): return skycol(np.concatenate([D[...,:2],np.maximum(D[...,2:],.03)],-1),SUN)
def reflected_haze(S,CAM,V,t,SUN,water,lens,fd,dens=1.):
    """Haze seen in the water: the path tracer renders without haze, so distant reflections need it added."""
    H,W=V.shape[:2]; F3=mi.Float; V1=V.reshape(-1,3); vec=lambda c,a: c(*[F3(np.nan_to_num(a[:,i]).astype('f4')) for i in range(3)])
    si=S.ray_intersect(mi.Ray3f(mi.Point3f(*[F3(float(q)) for q in CAM]),vec(mi.Vector3f,V1))); tt=np.array(si.t)
    ph=np.stack([np.array(si.p.x),np.array(si.p.y),np.array(si.p.z)],-1); n=np.stack([np.array(si.sh_frame.n.x),np.array(si.sh_frame.n.y),np.array(si.sh_frame.n.z)],-1)
    wat=water(ph,np.array(si.n.z))&np.isfinite(tt); n=np.where(wat[:,None],n,[0,0,1.]); n*=np.sign(n[:,2:]+1e-9)
    R=V1-2*(V1*n).sum(-1,keepdims=True)*n; R[:,2]=np.abs(R[:,2])
    t2=np.array(S.ray_intersect(mi.Ray3f(vec(mi.Point3f,ph+[0,0,.8]),vec(mi.Vector3f,R))).t); ok=wat&np.isfinite(t2)
    f2=np.where(ok,1-np.exp(-np.maximum(np.where(ok,t2,0)-1100,0)*dens/22000.),0); Fr=.04+.96*(1-np.abs((V1*n).sum(-1)))**5
    refl=(haze_col(R,SUN)*.8*(f2*Fr)[:,None]).reshape(H,W,3)
    far=(wat&~(np.isfinite(t2)&(t2<2500))).reshape(H,W); sg=max(lens/fd/t*W/4,.3); ws=gaussian_filter(far.astype('f4'),sg)
    bl=np.stack([gaussian_filter((refl[...,i]*far).astype('f4'),sg)/np.maximum(ws,1e-6) for i in range(3)],-1); refl=np.where(far[...,None],bl,refl)
    return np.stack([gaussian_filter(refl[...,i],W/2560) for i in range(3)],-1)
