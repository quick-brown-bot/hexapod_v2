# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["mitsuba==3.10.0", "numpy", "scipy"]
# ///
"""Cinematic still of hexapod_v2 (Mitsuba 3, NVIDIA GPU). Usage: uv run shot.py [name] [width] [spp], then grade.py. See README.md."""
import sys
from scene import *
OUT=B+(sys.argv[1] if len(sys.argv)>1 else "shot"); W=int(sys.argv[2]) if len(sys.argv)>2 else 1280; SPP=int(sys.argv[3]) if len(sys.argv)>3 else 64
H=int(round(W/2.39)); set_prefix('shot_')

# ---------- camera (mm, robot frame) ----------
CAM=np.array([1040.,-310.,-8.]); TGT=np.array([20.,30.,-50.]); FOV=47.0
SUN=sun_dir(152,9)          # azimuth, elevation (deg)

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
BODY_LIFT=-12.0; PITCH=math.radians(2.2)      # nose slightly up
RB=ry_up(PITCH); tB=np.array([0,0,BODY_LIFT])
# (coxa yaw deg, foot reach mm, lift above ground): swing tripod = FR, ML, RR
GAIT={'L0_FL':(-10,150,0),'L1_ML':(12,152,30),'L2_RL':(8,150,0),'L3_FR':(17,176,46),'L4_MR':(9,150,0),'L5_RR':(-9,150,24)}
feet={}
for L,(mx,my,yaw) in MOUNT.items():
    dq,reach,lift=GAIT[L]; a=math.radians(yaw+dq); fw=RB@np.array([mx+reach*math.cos(a),my+reach*math.sin(a),16.])+tB; fw[2]=ground(fw[0],fw[1])-1.5+lift; feet[L]=fw
LK=links(RB,tB,feet)
scene={'type':'scene','integrator':{'type':'aov','aovs':'alb:albedo,nn:sh_normal,dd:depth','img':{'type':'path','max_depth':10}}}
for n,k,t0,uv,link in parts():
    R,o=LK[link]; t=t0@R.T+o; N,_=corner_normals(t)
    scene[n]=mesh(n,t.reshape(-1,3),np.arange(len(t)*3).reshape(-1,3),MAT[k],N,uv.reshape(-1,2))
for i,y in enumerate((-22.,22.)):
    c=np.array([145.0,y,78.]); P,f=ring(c,7.0,9.5,1.2); P=P@RB.T+tB
    fn=mesh('eye%d'%i,P,f,None)['filename']
    scene['eye%d'%i]={'type':'ply','filename':fn,'bsdf':{'type':'twosided','b':{'type':'diffuse','reflectance':{'type':'rgb','value':[.5,.3,.05]}}},'emitter':{'type':'area','radiance':{'type':'rgb','value':[13.,5.0,.7]}}}
    cc=(RB@(c-2.2*nE))+tB
    scene['lens%d'%i]={'type':'sphere','center':list(cc-RB@nE*6.0),'radius':9.0,'bsdf':{'type':'principled','base_color':{'type':'rgb','value':[.01,.012,.02]},'roughness':.03,'specular':.9}}

CEN=(150,-60); P,f,N,uv=terrain(ground,CEN); scene['ground']=mesh('ground',P,f,SOIL,N,uv)
wn=tile_noise(1024,14,21)
scene['water']={'type':'rectangle','to_world':T().translate([0,0,WATER]).scale([2600,2600,1]),
  'bsdf':{'type':'bumpmap','arbitrary':tex(.5+.12*wn,scale=14),'scale':.003,'bsdf':{'type':'principled','base_color':{'type':'rgb','value':[.028,.02,.014]},'roughness':.02,'specular':.55}}}


def reject(x,y,s,clear=9):
    if math.hypot(x-CAM[0],y-CAM[1])<60+3*s or (s>clear and np.hypot(x-20,y)<330+s): return True
    dcam=np.array([x,y])-CAM[:2]; ax=(TGT-CAM)[:2]/np.linalg.norm((TGT-CAM)[:2]); al=dcam@ax
    return s>8 and 0<al<800 and abs(dcam@np.array([-ax[1],ax[0]]))<al*.36+s          # keep the view to the robot open
for n,a in (('grit',(9000,1,10,800,.7,2.6,1.4,.1)),('pebbles',(2600,3,20,1100,2.2,13,2.6,.15)),('stones',(150,4,420,2600,14,75,2.2,.35)),('boulders',(60,5,2600,26000,140,1500,1.5,.35))):
    v,f,N,uv=scatter(*a,ground,CEN,reject); scene[n]=mesh(n,v,f,RK,N,uv)
scene['sky']=envmap(SUN)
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
V,(_,_,_,t)=view_rays(CAM,TGT,FOV,W,H)
rgb=rgb+reflected_haze(S,CAM,V,t,SUN,lambda p,nz:(np.abs(p[:,2]-WATER)<.02)&(np.abs(nz)>.9999),4.5,fd)
np.savez(OUT+'.npz',rgb=rgb,depth=im[...,9],V=V,haze=haze_col(V,SUN),sun=SUN)
