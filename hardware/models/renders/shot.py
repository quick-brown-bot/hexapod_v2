# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["mitsuba==3.10.0", "numpy", "scipy"]
# ///
"""Cinematic still of hexapod_v2 (Mitsuba 3, NVIDIA GPU). Usage: uv run shot.py [name] [width] [spp], then grade.py. See README.md."""
import sys, json, os, numpy as np, math
import mitsuba as mi
mi.set_variant('cuda_ad_rgb')
from scipy.ndimage import gaussian_filter, map_coordinates
from mitsuba import ScalarTransform4f as T
B=os.path.dirname(os.path.abspath(__file__))+"/cache/"; os.makedirs(B+"ply",exist_ok=True)
OUT=B+(sys.argv[1] if len(sys.argv)>1 else "shot"); W=int(sys.argv[2]) if len(sys.argv)>2 else 1280; SPP=int(sys.argv[3]) if len(sys.argv)>3 else 64
H=int(round(W/2.39)); rng=np.random.default_rng(7)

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

# ---------- camera (mm, robot frame) ----------
CAM=np.array([1040.,-310.,-8.]); TGT=np.array([20.,30.,-50.]); FOV=47.0
SUN_AZ=math.radians(152); SUN_EL=math.radians(9)
SUN=np.array([math.cos(SUN_EL)*math.cos(SUN_AZ),math.cos(SUN_EL)*math.sin(SUN_AZ),math.sin(SUN_EL)])

# ---------- terrain ----------
G0=-131.0
WATER=G0-4.0
def ground(x,y,fine=True):
    r=np.hypot(x-40,y)
    h=G0+16*fbm(x/420+3.1,y/420+8.7,3)
    h=h-19*np.exp(-(((x-520)/230)**2+((y+120)/150)**2))          # puddle basin in front
    h=h-13*np.exp(-(((x-60)/260)**2+((y+430)/110)**2))
    h=h-10*np.exp(-(((x+250)/200)**2+((y-420)/160)**2))
    far=np.clip((r-900)/6000,0,1)
    h=h+far*420*fbm(x/2600,y/2600,5)
    m=np.clip((r-9000)/30000,0,1)**1.3
    h=h+m*13000*np.clip(fbm(x/15000+5.2,y/15000+1.4,6,0.5,True)+0.25,0,None)
    if fine:
        h=h+3.2*fbm(x/38,y/38,4,0.55)+0.9*fbm(x/6,y/6,3,0.6)*np.clip(1.5-r/1500,0,1)
    return h
def mesh(name,v,f,bsdf,n=None,uv=None):
    cols=[v]+([n] if n is not None else [])+([uv] if uv is not None else []); names=['x','y','z']+(['nx','ny','nz'] if n is not None else [])+(['u','v'] if uv is not None else [])
    A=np.concatenate(cols,1).astype('<f4'); fr=np.empty(len(f),dtype=np.dtype([('c','u1'),('i','<i4',3)])); fr['c']=3; fr['i']=f; fn=B+'ply/'+name+'.ply'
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
BODY_LIFT=-12.0; PITCH=math.radians(2.2)      # nose slightly up
RB=ry_up(PITCH); tB=np.array([0,0,BODY_LIFT])
# (coxa yaw deg, foot reach mm, lift above ground): swing tripod = FR, ML, RR
GAIT={'L0_FL':(-10,150,0),'L1_ML':(12,152,30),'L2_RL':(8,150,0),'L3_FR':(17,176,46),'L4_MR':(9,150,0),'L5_RR':(-9,150,24)}
KNEE=('Horn_tibia','Tibia_v3','ShinPlate','Boot_v2','Bearing_tibia'); FEMP=('Femur_v3','Servo_femur','Servo_tibia','Screw_femur','Screw_tibia')
XF={}
for L,(mx,my,yaw) in MOUNT.items():
    dq,reach,lift=GAIT[L]; R0=rz(math.radians(yaw)); O=np.array([mx,my,16.]); Rc=rz(math.radians(dq))
    d=np.array([reach,0,0]); fw=RB@(R0@Rc@d+O)+tB
    fz=ground(fw[0],fw[1])-1.5+lift
    pb=RB.T@(np.array([fw[0],fw[1],fz])-tB); pl=(R0@Rc).T@(pb-O); x,z=pl[0]-COXA,pl[2]; D=math.hypot(x,z)
    A=math.atan2(z,x)+math.acos(np.clip((FEM**2+D**2-TIB**2)/(2*FEM*D),-1,1))          # femur up-angle
    kx,kz=FEM*math.cos(A),FEM*math.sin(A); tb=math.atan2(z-kz,x-kx)+math.pi/2          # tibia rotation from straight down
    print(L,'femur %.1f tibia %.1f'%(math.degrees(A),math.degrees(tb)))
    XF[L]=(R0,O,Rc,ry_up(A),ry_up(tb),np.array([COXA+kx,0,kz]))
def pose(name,p):
    for L,(R0,O,Rc,Rf,Rt,K) in XF.items():
        if name.endswith(L):
            q=name[:-len(L)-1]
            if q in('Servo_coxa','Screw_coxa'): break
            l=(p-O)@R0; H=np.array([COXA,0,0])
            if q in KNEE: l=(l-H-np.array([FEM,0,0]))@Rt.T+K
            elif q in FEMP: l=(l-H)@Rf.T+H
            p=(l@Rc.T)@R0.T+O; break
    return p@RB.T+tB
scene={'type':'scene','integrator':{'type':'aov','aovs':'alb:albedo,nn:sh_normal,dd:depth','img':{'type':'path','max_depth':10}}}
COV={'Cover_RearScale':'pale','Cover_FrontScale':'pale','Cover_Visor':'gloss'}
for e in json.load(open(B+'manifest.json')):
    n=e['name']; t0=load(n); k=COV.get(n,'dark') if e['kind']=='cover' else e['kind']
    u=np.cross(t0[:,1]-t0[:,0],t0[:,2]-t0[:,0]); uv=boxuv(t0,u)+rng.random(2)
    t=pose(n,t0.reshape(-1,3)).reshape(-1,3,3); N,_=corner_normals(t)
    scene[n]=mesh(n,t.reshape(-1,3),np.arange(len(t)*3).reshape(-1,3),MAT[k],N,uv.reshape(-1,2))
# eyes: emissive rings + glossy lens
nE=np.array([.993,0,-.12]); uE=np.array([0,1.,0]); wE=np.cross(nE,uE)
def ring(c,r0,r1,h,n=96):
    a=np.linspace(0,2*np.pi,n,endpoint=False); prof=[(r0,0),(r0,h),(r0+.5,h+.4),(r1-.5,h+.4),(r1,h),(r1,0)]
    P=np.concatenate([c+r*(np.cos(a)[:,None]*uE+np.sin(a)[:,None]*wE)+z*nE for r,z in prof]); f=[]
    for j in range(len(prof)-1):
        for i in range(n):
            k=(i+1)%n; f+=[(j*n+i,(j+1)*n+k,j*n+k),(j*n+i,(j+1)*n+i,(j+1)*n+k)]
    return P,np.array(f)
for i,y in enumerate((-22.,22.)):
    c=np.array([145.0,y,78.]); P,f=ring(c,7.0,9.5,1.2); P=P@RB.T+tB
    fn=mesh('eye%d'%i,P,f,None)['filename']
    scene['eye%d'%i]={'type':'ply','filename':fn,'bsdf':{'type':'twosided','b':{'type':'diffuse','reflectance':{'type':'rgb','value':[.5,.3,.05]}}},'emitter':{'type':'area','radiance':{'type':'rgb','value':[13.,5.0,.7]}}}
    cc=(RB@(c-2.2*nE))+tB
    scene['lens%d'%i]={'type':'sphere','center':list(cc-RB@nE*6.0),'radius':9.0,'bsdf':{'type':'principled','base_color':{'type':'rgb','value':[.01,.012,.02]},'roughness':.03,'specular':.9}}

# ---------- ground mesh (polar around the scene) ----------
NA=2600
r=np.unique(np.concatenate([np.linspace(1,900,900),np.geomspace(902,75000,600)])); NR=len(r)
a=np.linspace(0,2*np.pi,NA+1); RR,AA=np.meshgrid(r,a,indexing='ij'); X=150+RR*np.cos(AA); Y=-60+RR*np.sin(AA); Z=ground(X,Y)
P=np.stack([X,Y,Z],-1); N=gridnormals(P); N[:,0]=N[:,-1]=(N[:,0]+N[:,-1])/2
I=np.arange(NR*(NA+1)).reshape(NR,NA+1); f=np.concatenate([np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:]],-1).reshape(-1,3),np.stack([I[:-1,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,3)])
g1,g2,g3=tile_noise(2048,60,11),tile_noise(2048,9,12),tile_noise(2048,1.2,13)
wet=np.clip(.5+.35*g1+.12*g2,0,1)
soil=np.array([.17,.115,.078])[None,None]*(1+.16*g2+.14*g3+.1*g1)[...,None]
sb={'type':'twosided','b':{'type':'bumpmap','arbitrary':tex(.5+.12*g3+.05*g2),'scale':.9,'bsdf':{'type':'principled','base_color':tex(soil*(1-.45*wet[...,None])),'roughness':tex(.82-.42*wet+.05*g3),'specular':.45}}}
SOIL=mi.load_dict(sb)
scene['ground']=mesh('ground',P.reshape(-1,3),f,SOIL,N.reshape(-1,3),np.stack([X/700,Y/700],-1).reshape(-1,2))
wn=tile_noise(1024,14,21)
scene['water']={'type':'rectangle','to_world':T().translate([0,0,WATER]).scale([2600,2600,1]),
  'bsdf':{'type':'bumpmap','arbitrary':tex(.5+.12*wn,scale=14),'scale':.003,'bsdf':{'type':'principled','base_color':{'type':'rgb','value':[.028,.02,.014]},'roughness':.02,'specular':.55}}}

# ---------- stones ----------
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
def scatter(name,cnt,sub,rmin,rmax,smin,smax,pw,clear,mat,sink=.35):
    base=[rock(sub,100*sub+i,rough=.05 if sub<5 else .09) for i in range(8 if sub<5 else 6)]; base=[(v,f,vnorm(v,f)) for v,f in base]
    VV,FF,NN,UU=[],[],[],[]; off=0; c=0
    while c<cnt:
        rr=math.sqrt(rng.uniform(rmin**2,rmax**2)) if rmax<3000 else math.exp(rng.uniform(math.log(rmin),math.log(rmax))); th=rng.uniform(0,2*np.pi); x,y=150+rr*math.cos(th),-60+rr*math.sin(th)
        s=smin*(smax/smin)**(rng.random()**pw)
        if math.hypot(x-CAM[0],y-CAM[1])<60+3*s: continue
        if s>clear and (np.hypot(x-20,y)<330+s): continue
        dcam=np.array([x,y])-CAM[:2]; ax=(TGT-CAM)[:2]/np.linalg.norm((TGT-CAM)[:2]); al=dcam@ax
        if s>8 and 0<al<800 and abs(dcam@np.array([-ax[1],ax[0]]))<al*.36+s: continue      # keep the view to the robot open
        v,f,n=base[rng.integers(len(base))]; q=rng.standard_normal(4); q/=np.linalg.norm(q); w,i,j,k=q
        if sub>=5: w,i,j,k=math.cos(th*3),0,0,math.sin(th*3)
        R=np.array([[1-2*(j*j+k*k),2*(i*j-k*w),2*(i*k+j*w)],[2*(i*j+k*w),1-2*(i*i+k*k),2*(j*k-i*w)],[2*(i*k-j*w),2*(j*k+i*w),1-2*(i*i+j*j)]])
        VV.append(v@R.T*s+[x,y,float(ground(np.float64(x),np.float64(y)))+s*(.6-sink-.25)]); NN.append(n@R.T); FF.append(f+off); UU.append(v[:,:2]*max(s/300,.12)+rng.random(2)+v[:,2:]*.1*max(s/300,.1)); off+=len(v); c+=1
    scene[name]=mesh(name,np.concatenate(VV),np.concatenate(FF),mat,np.concatenate(NN),np.concatenate(UU))
rk=np.array([.20,.155,.125])[None,None]*(1+.18*g2+.15*g3+.12*g1)[...,None]
RK=mi.load_dict({'type':'twosided','b':{'type':'bumpmap','arbitrary':tex(.5+.12*g3+.1*g2),'scale':1.2,'bsdf':{'type':'principled','base_color':tex(rk),'roughness':tex(.62-.25*wet),'specular':.5}}})
scatter('grit',9000,1,10,800,.7,2.6,1.4,99,RK,.1)
scatter('pebbles',2600,3,20,1100,2.2,13,2.6,9,RK,.15)
scatter('stones',150,4,420,2600,14,75,2.2,9,RK)
scatter('boulders',60,5,2600,26000,140,1500,1.5,9,RK)

# ---------- sky ----------
SH,SW=1024,2048
v,u=np.meshgrid((np.arange(SH)+.5)/SH,(np.arange(SW)+.5)/SW,indexing='ij'); th=v*np.pi; an=2*np.pi*u
D=np.stack([np.sin(th)*np.sin(an),np.sin(th)*np.cos(an),np.cos(th)],-1)
def skycol(D,sun=False):
    el=np.clip(D[...,2],0,1); c=np.clip(D@SUN,-1,1)[...,None]; e=el[...,None]
    zen=np.array([.055,.115,.20]); hor=np.array([.42,.33,.29]); k=np.exp(-e*5.5)
    s=zen*(1-k)+hor*k
    s=s+np.array([1.5,.62,.20])*np.exp((c-1)*7)*np.exp(-e*2.6)*.9+np.array([3.,1.55,.65])*np.exp((c-1)*70)*.9
    if sun: s=s+np.array([1.,.56,.27])*np.exp(-np.clip(np.arccos(c)/math.radians(1.7),0,9)**4)*1500
    return s
E=skycol(D,True)
px,py=D[...,0]/(D[...,2]+.12),D[...,1]/(D[...,2]+.12); up=D[...,2]>0; cl=np.zeros_like(px)
cl[up]=np.clip(fbm(px[up]*.7+4,py[up]*1.5+2,6,.55)*1.6+.15,0,1); cl*=np.clip(D[...,2]*9,0,1)
c=np.clip(D@SUN,0,1)[...,None]; lit=np.array([.17,.15,.17])+np.array([1.9,.75,.32])*c**5
E=np.where(up[...,None]&(np.arccos(np.clip(D@SUN,-1,1))>math.radians(4))[...,None],E*(1-.65*cl[...,None])+lit*.65*cl[...,None],E)
E[~up]=np.array([.05,.037,.028])
scene['sky']={'type':'envmap','bitmap':mi.Bitmap(E.astype('f4')),'to_world':T().rotate([1,0,0],90)}
# big soft cool fill from camera left, small warm kicker
scene['fill']={'type':'rectangle','to_world':T().look_at(origin=[800,-1150,700],target=[60,0,0],up=[0,0,1]).scale([420,300,1]),'emitter':{'type':'area','radiance':{'type':'rgb','value':[4.4,5.2,6.2]}}}
fd=float(np.linalg.norm(np.array([146,-22,82])-CAM))
scene['cam']={'type':'thinlens','fov':FOV,'fov_axis':'x','aperture_radius':4.5,'focus_distance':fd,'near_clip':5,'far_clip':3e5,
 'to_world':T().look_at(origin=list(CAM),target=list(TGT),up=[0,.012,1]),'film':{'type':'hdrfilm','width':W,'height':H,'rfilter':{'type':'gaussian'},'pixel_format':'rgb'},'sampler':{'type':'independent'}}
print('building'); S=mi.load_dict(scene)
acc=None; n=max(1,SPP//32)
for i in range(n):
    im=np.array(mi.render(S,spp=32,seed=i)); im=np.nan_to_num(im); im[...,:3]=np.minimum(im[...,:3],60); acc=im if acc is None else acc+im
im=acc/n; print(im.shape)
den=mi.OptixDenoiser([W,H],albedo=True,normals=True)
nn=im[...,6:9]
rgb=np.array(den(mi.TensorXf(im[...,:3].astype('f4')),albedo=mi.TensorXf(np.clip(im[...,3:6],0,1).astype('f4')),normals=mi.TensorXf(nn.astype('f4'))))
# ray directions for haze colour
z=(TGT-CAM)/np.linalg.norm(TGT-CAM); xr=np.cross(z,[0,0,1]); xr/=np.linalg.norm(xr); yu=np.cross(xr,z); t=math.tan(math.radians(FOV/2))
gx,gy=np.meshgrid((np.arange(W)+.5)/W*2-1,1-(np.arange(H)+.5)/H*2); V=z+gx[...,None]*t*xr+gy[...,None]*t*H/W*yu; V/=np.linalg.norm(V,axis=-1,keepdims=True)
# haze seen in the puddle reflection
F3=mi.Float; ray=mi.Ray3f(mi.Point3f(*[F3(float(q)) for q in CAM]),mi.Vector3f(*[F3(V[...,i].ravel().astype('f4')) for i in range(3)]))
si=S.ray_intersect(ray); ph=np.array(si.p); ph=ph if ph.shape[0]==3 else ph.T; tt=np.array(si.t); V1=V.reshape(-1,3)
wat=(np.abs(ph[2]-WATER)<.02)&(np.abs(np.array(si.n.z if hasattr(si.n,'z') else si.n[2]))>.9999)&np.isfinite(tt)
R=V1.copy(); R[:,2]=np.abs(R[:,2]); o=ph+np.array([[0],[0],[.5]])
s2=S.ray_intersect(mi.Ray3f(mi.Point3f(*[F3(np.nan_to_num(o[i]).astype('f4')) for i in range(3)]),mi.Vector3f(*[F3(R[:,i].astype('f4')) for i in range(3)])))
t2=np.array(s2.t); ok=wat&np.isfinite(t2); f2=np.where(ok,1-np.exp(-np.maximum(np.where(ok,t2,0)-1100,0)/22000.),0)
cosi=np.abs(V1[:,2]); Fr=.04+.96*(1-cosi)**5
refl=(skycol(np.stack([R[:,0],R[:,1],np.maximum(R[:,2],.03)],-1))*.8*(f2*Fr)[:,None]).reshape(H,W,3)
far=(wat&~(np.isfinite(t2)&(t2<2500))).reshape(H,W); sg=4.5/fd/t*W/2/2; ws=gaussian_filter(far.astype('f8'),sg)
bl=np.stack([gaussian_filter(refl[...,i]*far,sg)/np.maximum(ws,1e-6) for i in range(3)],-1); refl=np.where(far[...,None],bl,refl); refl=np.stack([gaussian_filter(refl[...,i],W/2560) for i in range(3)],-1); print('water px',wat.mean(),'refl max',refl.max()); rgb=rgb+refl
np.savez(OUT+'.npz',rgb=rgb,depth=im[...,9],V=V,haze=skycol(np.concatenate([V[...,:2],np.maximum(V[...,2:],.03)],-1)),sun=SUN)
