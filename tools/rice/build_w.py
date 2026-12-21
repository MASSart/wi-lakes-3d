import sys,json,math,cv2,numpy as np
sys.path[:0]=['/home/claude','/home/claude/wi-lakes-3d/tools']
from cls import run,f; from seg2 import K,CROP
import build as B; from levels import raster_poly
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter,map_coordinates
W='/home/claude/work'; w=1516400
P=[float(x) for x in sys.argv[1:4]] if len(sys.argv)>3 else [1.0,1.0,.8]  # shape exponents
hy=json.load(open(f'{W}/hydro/{w}.json')); m=json.load(open('/home/claude/wi-lakes-3d/rice.json')); G=m['grid']
px=G['px'];x0=G['x0'];y1=G['y0'];Wd=G['w'];H=G['h']
old=cv2.imread('/home/claude/wi-lakes-3d/rice.png',0); lake=old<255
SS=3; lakeS=raster_poly(hy['lake'],x0,y1,px/SS,Wd*SS,H*SS)>0
dt=lambda mask: cv2.distanceTransform((~mask).astype(np.uint8),cv2.DIST_L2,5) if mask.any() else np.full(mask.shape,1e4,np.float32)
def sheet_depth(p):
    g,dark,ins,wat,cl=run(p,False)
    # drop letter-size holes in each band
    lvl=np.where(cl==5,2,cl).astype(np.int32)   # 1..4
    for t in (2,3,4):
        a=(lvl>=t).astype(np.uint8); hole=((a==0)&wat).astype(np.uint8)
        n,l,st,_=cv2.connectedComponentsWithStats(hole,connectivity=4); nearland=cv2.dilate(((~wat)&ins).astype(np.uint8),np.ones((3,3),np.uint8))>0
        keep=np.zeros(n,bool); keep[np.unique(l[nearland])]=True
        fill=(~keep)&(st[:,4]<(260 if t==2 else 400)); fill[0]=False
        lvl[fill[l]&wat]=np.maximum(lvl[fill[l]&wat],t)
        # line ink next to the deeper side belongs to it
        a=cv2.dilate((lvl>=t).astype(np.uint8),np.ones((3,3),np.uint8))>0; lvl[a&wat&(lvl==t-1)&(dark>0)]=t
    land=(~wat)&ins; D=np.zeros(g.shape,np.float32)
    for t,(a,b) in {1:(0,5),2:(5,10),3:(10,15),4:(15,20)}.items():
        q=lvl==t; q&=wat
        if not q.any(): continue
        ds=dt((lvl<t)&wat|(land if t<=1 or True else land)); dd=dt(lvl>t)
        r=ds/(ds+dd+1e-6)
        if t==1:
            v=a+(b-a)*r**P[0]
            n,c=cv2.connectedComponents(q.astype(np.uint8),connectivity=8); dl=dt(land)
            touch=np.unique(c[(dl<3)&q])
            shoal=q&~np.isin(c,touch); k=np.clip(dd/12,0,1); v=np.where(shoal,5-1.5*np.sqrt(k),v)
        elif t==4: v=15+np.minimum(3,ds/10)
        else: v=a+(b-a)*r**P[t-1]
        # humps: a pocket with only deeper water around it
        if t in(2,3):
            n,c=cv2.connectedComponents(q.astype(np.uint8),connectivity=8)
            near=cv2.dilate((((lvl<t)&wat)|land|(~ins)).astype(np.uint8),np.ones((7,7),np.uint8))>0
            has=np.unique(c[near&q]); hump=q&~np.isin(c,has); v=np.where(hump,b-1.5*np.sqrt(np.clip(dd/15,0,1)),v)
        D[q]=v[q]
    D[cl==5]=4.8
    return g,ins,wat,lvl,D
def tosheet(p,X,Y,M):  # world -> crop px of rotated sheet
    k=K[p]; a,b=[int(round(v/k)) for v in CROP[p][:2]]
    u=M[0,0]*X+M[0,1]*Y+M[0,2]; v=M[1,0]*X+M[1,1]*Y+M[1,2]
    Wsc=B.scan(w,p).shape[1]
    return v-a,(Wsc-1-u)-b
jj,ii=np.meshgrid(np.arange(Wd),np.arange(H)); X=x0+(jj+.5)*px; Y=y1-(ii+.5)*px
gm=cv2.morphologyEx(lakeS.astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))>0
yy,xx=np.where(gm&lakeS); GX=x0+(xx+.5)*px/SS; GY=y1-(yy+.5)*px/SS
# outward direction from the GPS shoreline
sd=cv2.GaussianBlur(lakeS.astype(np.float32),(0,0),4); gy_,gx_=np.gradient(sd); gn=np.c_[gx_[yy,xx],gy_[yy,xx]]; gn/=np.linalg.norm(gn,axis=1,keepdims=True)+1e-9
OUT=[];stats=dict(area=0,vol=0,u3=0)
for p in range(3):
    g,ins,wat,lvl,D=sheet_depth(p); M=np.load(f'{W}/hydro/{w}_p{p}_M.npy')
    edge=(cv2.dilate(wat.astype(np.uint8),np.ones((3,3),np.uint8))>0)&~wat&cv2.erode(ins.astype(np.uint8),np.ones((9,9),np.uint8)).astype(bool)
    n,c,st,_=cv2.connectedComponentsWithStats((~wat&ins).astype(np.uint8)); edge&=st[c,4]>150
    ey,ex=np.where(edge); s2=cv2.GaussianBlur(wat.astype(np.float32),(0,0),4); hy_,hx_=np.gradient(s2); en=np.c_[hx_[ey,ex],hy_[ey,ex]]; en/=np.linalg.norm(en,axis=1,keepdims=True)+1e-9
    T=cKDTree(np.c_[ex,ey]); u,v=tosheet(p,GX,GY,M); H2,W2=g.shape
    ok=(u>5)&(v>5)&(u<W2-5)&(v<H2-5); ok[ok]&=ins[v[ok].astype(int),u[ok].astype(int)]
    A=np.c_[u,v][ok]; An=gn[ok]; disp=np.zeros_like(A)
    U,V=tosheet(p,X,Y,M); Du=np.zeros_like(U);Dv=np.zeros_like(V); st_=6
    cx=np.arange(0,W2+st_,st_);cy=np.arange(0,H2+st_,st_); F=np.zeros((len(cy),len(cx),2))
    samp=lambda F,q:np.c_[map_coordinates(F[...,0],[q[:,1]/st_,q[:,0]/st_],order=1,mode='nearest'),map_coordinates(F[...,1],[q[:,1]/st_,q[:,0]/st_],order=1,mode='nearest')]
    for sg,mx in ((260,75),(260,70),(160,60),(160,50),(100,45),(100,40),(60,32),(60,28),(35,22),(35,18),(22,14),(22,12)):
        cur=A+samp(F,A); d,idx=T.query(cur,k=12); nb=np.c_[ex,ey]
        cos=(en[idx]*An[:,None,:]).sum(2); cost=d+np.where(cos>.5,0,1e4); j=cost.argmin(1); best=cost[np.arange(len(A)),j]; good=best<mx
        r=nb[idx[np.arange(len(A)),j]]-cur
        num=np.zeros(F.shape);den=np.zeros(F.shape[:2]); q=A[good]; iy=np.clip((q[:,1]/st_).round().astype(int),0,len(cy)-1);ix=np.clip((q[:,0]/st_).round().astype(int),0,len(cx)-1)
        np.add.at(num,(iy,ix),r[good]);np.add.at(den,(iy,ix),1)
        s=sg/st_; dn=gaussian_filter(den,s,truncate=5); f2=np.stack([gaussian_filter(num[...,z],s,truncate=5) for z in(0,1)],-1)/(dn+1e-7)[...,None]
        F+=f2*np.clip(dn/(dn.max()*1e-3+1e-9),0,1)[...,None]
    d,_=T.query(A+samp(F,A)); d0,_=T.query(A); print(p,'shore gap median/90%% before %.0f/%.0f after %.0f/%.0f px'%(np.median(d0),np.percentile(d0,90),np.median(d),np.percentile(d,90)))
    q=np.c_[U.ravel(),V.ravel()]; q2=q+samp(F,q); u=q2[:,0].reshape(U.shape).astype(np.float32);v=q2[:,1].reshape(U.shape).astype(np.float32)
    jS,iS=np.meshgrid(np.arange(Wd*SS),np.arange(H*SS)); XS=x0+(jS+.5)*px/SS; YS=y1-(iS+.5)*px/SS
    US,VS=tosheet(p,XS,YS,M); q=np.c_[US.ravel(),VS.ravel()]; q2=q+samp(F,q); u=q2[:,0].reshape(US.shape).astype(np.float32); v=q2[:,1].reshape(US.shape).astype(np.float32)
    L2=np.where(ins,np.where(wat,lvl,0),-1).astype(np.int16)
    lw=cv2.remap(L2,u,v,cv2.INTER_NEAREST,borderValue=-1)
    fl=cv2.remap((D==4.8).astype(np.uint8),u,v,cv2.INTER_NEAREST)
    ed=cv2.remap(cv2.distanceTransform(ins.astype(np.uint8),cv2.DIST_L2,5),u,v,cv2.INTER_LINEAR)
    # distance inside the sheet so overlaps use the better one
    OUT.append((lw,fl,ed))
    np.save(f'/tmp/F{p}.npy',F)
    spx=1/math.sqrt(abs(np.linalg.det(M[:,:2])))*math.cos(math.radians(45.55)); ac=spx*spx/4046.86
    # own sheet's stats
    stats['area']+=wat.sum()*ac; stats['vol']+=D[wat].sum()*ac; stats['u3']+=(D[wat]<3).sum()*ac
    print('  sheet acres %.0f mean %.2f'%(wat.sum()*ac,D[wat].mean()),'by band',[round(((lvl==t)&wat).sum()*ac) for t in(1,2,3,4)])
print('all sheets',{k:round(v) for k,v in stats.items()},'mean',round(stats['vol']/stats['area'],2),'<3ft %.0f%%'%(100*stats['u3']/stats['area']))

LW=np.full(lakeS.shape,-1,np.int16); BE=np.full(lakeS.shape,-1.,np.float32); FL=np.zeros(lakeS.shape,bool)
for lw,fl,ed in OUT:
    t=(lw>=0)&(ed>BE); LW[t]=lw[t]; BE[t]=ed[t]; FL[t]=fl[t]>0
np.savez_compressed('/tmp/world.npz',LW=LW,FL=FL,lakeS=lakeS)
unkS=lakeS&(LW<0)
