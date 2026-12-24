"""Storyboard of the film: gait, body poses, cameras, eyes and haze over time. No rendering here; soundtrack.py uses it too."""
import math, numpy as np
FPS=24; G0=-131.0; WATER=G0-8.0; STEP=120.; T_CYCLE=1.1          # mm per gait cycle, seconds per cycle
BETA=.6; LIFT=36.; REACH=150.; H_WALK=120.
MOUNT={'L0_FL':(108.74,63.74,45),'L1_ML':(0,67,90),'L2_RL':(-108.74,63.74,135),'L3_FR':(108.74,-63.74,-45),'L4_MR':(0,-67,-90),'L5_RR':(-108.74,-63.74,-135)}
OFF={'L0_FL':0.,'L4_MR':0.,'L2_RL':0.,'L3_FR':.5,'L1_ML':.5,'L5_RR':.5}
NEUTRAL={L:np.array([x+REACH*math.cos(math.radians(a)),y+REACH*math.sin(math.radians(a))]) for L,(x,y,a) in MOUNT.items()}
PUDDLES=[(-930,-190,330,130,26),(-2500,-420,520,260,30),(560,-330,300,170,24),(-300,520,420,190,26),(-1700,700,600,260,30)]          # x, y, radii, depth
TOWERS=[(62,12500,3000,4,3),(76,9500,3900,4,4),(84,15500,5600,5,4),(93,11500,2300,6,3),(101,18000,6400,5,5),(110,10500,3300,4,4),(120,17000,5200,6,4),(131,12500,2500,5,3),(139,10000,3700,4,3),(147,16000,5600,5,5),(156,11000,2900,5,4),(166,14500,4300,4,4),(176,10500,3200,5,3),(187,15000,4700,5,4),(199,12000,2700,4,4)]          # azimuth, distance, height, bays
SLABS=[(-2300,640,150,90,11,.4,.35),(-1250,760,190,70,12,2.1,.6),(-420,900,120,100,10,1.2,.3),(-3150,520,130,60,10,2.8,.5),(-900,1500,260,120,14,.9,.8),(300,1250,200,90,12,2.4,.45)]
POLES=[(-3300,1250,.07,.2),(-1900,1420,-.16,.1),(-500,1600,.05,.25),(900,1800,.32,.2)]
def ease(x,a=0.,b=1.): x=min(max((x-a)/(b-a),0),1); return x*x*(3-2*x)
def lerp(a,b,s): return np.asarray(a,float)*(1-s)+np.asarray(b,float)*s
# x: body start (mm); the walk ends at x=0 with the head above the sprout at (142,0)
SHOTS={
 's1':dict(dur=6.5,x0=-2950,stop=None,centre=(-2500,-100),fine=1500,wcentre=(-2500,-420),clear=(-1900,-2700)),
 's2':dict(dur=4.0,x0=-1330,stop=None,centre=(-1050,-250),wcentre=(-1000,-250),clear=(-900,-700),fill=((-800,-1300,700),(-1000,0,-60),.75)),
 's3':dict(dur=5.5,x0=-960,stop=-600,centre=(-300,-120),fine=1200,wcentre=(-500,-250),clear=(200,-300),fill=((300,-1250,700),(-650,0,-20),.9)),
 's4':dict(dur=5.0,x0=-790,stop=None,centre=(60,-40),wcentre=(300,-250),clear=(400,-100),fill=((500,-1000,600),(0,0,-60),.8),start=.5),
 's5':dict(dur=5.5,x0=-120,stop=0,centre=(200,-80),wcentre=(300,-300),clear=(500,-350),fill=((900,-1000,650),(80,0,-40),.85)),
 's6':dict(dur=7.5,x0=0,stop=0,centre=(300,-200),fine=1300,wcentre=(500,-420),clear=(1300,-1000),fill=((1300,-900,800),(40,0,-40),.45),sun_el=5.5,gust=1.7)}
ORDER=['s1','s2','s3','s4','s5','s6']
def phase(n,t):
    """Gait phase (cycles); integer + 0.05 has all six feet down, x = STEP*(phase-0.05)."""
    s=SHOTS[n]; p0=s['x0']/STEP; v=1/T_CYCLE
    if s['stop'] is None:
        a=s.get('start',0); p=p0+(v*max(t-a/2,0) if t>a else v*t*t/(2*a) if a else 0)
    else:
        p1=s['stop']/STEP; D=p1-p0; r=1.2          # slow down over the last r seconds
        if D<=0: p=p1
        else:
            tc=(D-v*r/2)/v; tc=max(tc,0)
            p=p0+v*t if t<tc else p0+v*tc+v*((t-tc)-(t-tc)**2/(2*r)) if t<tc+r else p0+v*tc+v*r/2
            if D<v*r/2: p=p0+D*ease(t,0,1.4)
    return p+.05
def t_stop(n):
    p=phase(n,99.); t=0
    while phase(n,t)<p-1e-3: t+=.02
    return t
def bodyx(p): return STEP*(p-.05)
def foothold(L,k): p=k+OFF[L]+BETA/2; q=NEUTRAL[L]; return np.array([bodyx(p)+q[0],q[1]])
def foot(L,p):
    k=math.floor(p-OFF[L]); u=p-OFF[L]-k; a=foothold(L,k)
    if u<BETA: return a,0.
    s=(u-BETA)/(1-BETA); b=foothold(L,k+1); return lerp(a,b,ease(s)),math.sin(math.pi*s)**.85*LIFT
def footfalls(n):
    out=[]; dur=SHOTS[n]['dur']; ts=np.arange(-3,dur,.01); ph=np.array([phase(n,t) if t>=0 else phase(n,0)+(t/T_CYCLE if SHOTS[n]['x0']!=SHOTS[n]['stop'] and not SHOTS[n].get('start') else 0) for t in ts])
    for L in OFF:
        k=np.floor(ph-OFF[L]).astype(int)
        for i in np.flatnonzero(np.diff(k)>0): x,y=foothold(L,k[i+1]); out.append((float(ts[i+1]),float(x),float(y)))
    return sorted(out)
def pose(n,t):
    """height above ground, pitch (+ nose up), roll, yaw offset, in mm / deg."""
    H,pi,ro,ya=H_WALK,1.0,0.,0.
    if n=='s3': k=t_stop(n); a=ease(t,k+.25,k+.95); H-=10*a; pi-=8*a; ya+=5*ease(t,k+1.2,k+1.8)
    if n=='s5': k=t_stop(n); a=ease(t,k+.5,k+2.3); H-=26*a; pi-=6.5*a; ya+=1.5*math.sin(max(t-k,0)*1.1)*a
    if n=='s6': H-=26-1.6*math.sin(t*1.5); pi-=6.5-.5*math.sin(t*1.5+.5)
    return H,pi,ro,ya
def robot(n,t,ground):
    p=phase(n,t); x=bodyx(p); H,pi,ro,ya=pose(n,t); mv=1. if abs(phase(n,t+.05)-p)>.004 else 0.
    gx=[float(ground(x+a,b,False)) for a in(-180,0,180) for b in(-150,0,150)]; g=np.reshape(gx,(3,3)); slope=math.degrees(math.atan2(g[2].mean()-g[0].mean(),360))
    w=2*math.pi*p; amp=min(abs(phase(n,t+.1)-phase(n,t-.1 if t>.1 else 0))/.18,1)
    pi=math.radians(pi+.6*slope+.7*math.sin(2*w)*amp); ro=math.radians(ro+1.1*math.sin(w)*amp); ya=math.radians(ya+.8*math.sin(w+.6)*amp)
    c,s=math.cos,math.sin; Rz=np.array([[c(ya),-s(ya),0],[s(ya),c(ya),0],[0,0,1]]); Ry=np.array([[c(pi),0,-s(pi)],[0,1,0],[s(pi),0,c(pi)]]); Rx=np.array([[1,0,0],[0,c(ro),-s(ro)],[0,s(ro),c(ro)]])
    feet={}
    for L in OFF:
        q,up=foot(L,p); feet[L]=np.array([q[0],q[1],float(ground(q[0],q[1]))-1.5+up])
    return Rz@Ry@Rx,np.array([x,1.5*math.sin(w)*amp,g.mean()+H+2.2*math.sin(2*w+1)*amp]),feet
def eyes(n,t):
    bl=lambda c,w=.09: 1-.97*math.exp(-((t-c)/w)**4)
    if n=='s3': k=t_stop(n); return bl(k+.35)*bl(k+.62)*(1+.35*ease(t,k+.7,k+1.1))
    if n=='s5': k=t_stop(n); return bl(k+.35,.11)*bl(k+2.75,.13)*(1-.35*ease(t,k+1.2,k+2.6))
    if n=='s6': return (.65+.10*math.sin(t*1.5))*bl(3.3,.13)*1.3
    return 1.
def haze(n,t): return {'s1':1.15,'s2':1.,'s3':1.05,'s4':1.1,'s5':1.25}.get(n) or 1.4+1.7*ease(t,0,7.5)
def camera(n,t):
    """position, target, horizontal fov, focus distance, lens radius."""
    x=bodyx(phase(n,t)); d=SHOTS[n]['dur']; u=t/d; g=G0
    sh=lambda a,s: a*np.array([math.sin(t*1.7+s)+.5*math.sin(t*3.9+2*s),math.sin(t*1.3+3*s)+.5*math.sin(t*4.3+s),math.sin(t*2.1+5*s)+.4*math.sin(t*5.0+s)])
    if n=='s1': C=lerp([-1890,-2750,g+250],[-1930,-2560,g+235],u); F=C+np.array([math.cos(math.radians(102.5)),math.sin(math.radians(102.5)),.012])*1000; return C+sh(1.5,1),F+sh(1.5,2),39.,2780.-190*u,4.
    if n=='s2': C=np.array([x+170,-760,g+58]); F=np.array([x+45,-130,g+50]); return C+sh(1.6,3),F+sh(2.2,4),40.,575.,4.
    if n=='s3':
        X=-960+(-600+960)*ease(t,-1.5,4.6); s=ease(t,2.2,5.5); C=lerp([X+800,-265,g+118],[X+610,-215,g+122],s); F=np.array([X+45,14,g+140]); return C+sh(1.6,5),F+sh(1.6,6),39.,float(np.linalg.norm(C-[x+145,0,g+190])),4.5
    if n=='s4':
        C=lerp([455,-150,g+48],[430,-140,g+44],u); F=np.array([10,30,g+98]); fp_=np.linalg.norm(C-[142,0,g+35]); fr=np.linalg.norm(C-[x+145,0,g+190]); s=ease(t,2.5,3.5); return C+sh(.5,7),F+sh(.7,8),44.,float(1/((1-s)/fp_+s/fr)),3.4
    if n=='s5': C=lerp([830,-440,g+88],[735,-395,g+78],ease(u)); F=lerp([85,6,g+132],[100,4,g+106],ease(t,1.2,4)); return C+sh(.8,9),F+sh(.9,10),41.,float(np.linalg.norm(C-[146,-10,g+90])),3.2
    s=ease(u)*.6+u*.4; C=lerp([800,-600,g+95],[1650,-1290,g+260],s); F=lerp([30,10,g+118],[-60,70,g+215],s); return C+sh(1.4,11),F+sh(1.4,12),39.,float(np.linalg.norm(C-[100,0,g+110])),4.
