"""Line-based depths: every printed depth line gets its value (read off the map), shore = 0,
and the bottom between lines is filled with a smooth (Laplace) surface."""
import numpy as np, cv2, json, math, sys, os
import scipy.sparse as sp
sys.path.insert(0,os.path.dirname(__file__))
import build as B
from levels import raster_poly, warp

def page_lines(w,page,M,hy,cfg):
    g=B.scan(w,page); spx=1/math.sqrt(abs(np.linalg.det(M[:,:2]))); px=spx*0.6
    x0,y0,x1,y1=hy['bbox']; x0-=60;y0-=60;x1+=60;y1+=60
    W=int((x1-x0)/px)+1; H=int((y1-y0)/px)+1
    lake=raster_poly(hy['lake'],x0,y1,px,W,H)
    tpf=f'/home/claude/work/hydro/{w}_p{page}_tps.json'; tp=json.load(open(tpf)) if os.path.exists(tpf) else None
    ink=((g<128)*255).astype(np.uint8); wi,cov=warp(ink,M,x0,y1,px,W,H,tp)
    dark=(wi>cfg.get('inkthr',60))&(lake>0)&cov
    sb=cfg.get('shoreband',5)
    shore=cv2.dilate((lake==0).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*sb+1,)*2))>0
    lines=(dark&~shore).astype(np.uint8)
    if cfg.get('split'):
        # pull apart lines that touch: thin them and cut at every junction
        from skimage.morphology import skeletonize
        sk=skeletonize(lines>0).astype(np.uint8)
        nb=cv2.filter2D(sk,-1,np.ones((3,3),np.float32),borderType=cv2.BORDER_CONSTANT)-sk
        junc=((sk==1)&(nb>=3)).astype(np.uint8)
        junc=cv2.dilate(junc,np.ones((5,5),np.uint8))
        lines=(cv2.dilate(sk,np.ones((2,2),np.uint8))&(1-junc)).astype(np.uint8)
    n,comp,st,_=cv2.connectedComponentsWithStats(lines,connectivity=8)
    diag=np.hypot(st[:,2],st[:,3]); keep=diag>=cfg.get('minlen',45); keep[0]=False
    comp[~keep[comp]]=0
    # drop ruler-straight lines (section lines, sheet edges, roads) - depth lines are never that straight
    import scipy.ndimage as nd
    for c,sl in enumerate(nd.find_objects(comp),0+1):
        if sl is None or not keep[c]: continue
        yy,xx=np.nonzero(comp[sl]==c)
        if len(yy)<80: continue
        P=np.c_[xx,yy].astype(float); P-=P.mean(0); ev=np.linalg.eigvalsh(np.cov(P.T))
        if ev[1]>0 and np.sqrt(ev[0]/ev[1])<0.02 and np.sqrt(ev[1])*3.4>150:
            m=comp[sl]; m[m==c]=0; keep[c]=False
    return dict(comp=comp,keep=np.where(keep)[0],lake=lake,cov=cov,wi=wi,x0=x0,y1=y1,px=px,W=W,H=H,M=M,g=g)

def tiles(lid,page,L,nt=2,width=1250):
    comp=L['comp']; rng=np.random.default_rng(7)
    col=rng.integers(0,200,(comp.max()+1,3)).astype(np.uint8)
    v=np.full(comp.shape+(3,),255,np.uint8)
    v[(L['wi']>60)]=(170,170,170)
    v[(L['lake']>0)&(L['wi']<=60)]=(255,245,230)
    m=comp>0; v[m]=col[comp[m]]
    ys,xs=np.where(L['lake']>0); y0,y1,x0,x1=ys.min(),ys.max(),xs.min(),xs.max()
    labs=[]
    for c in L['keep']:
        yy,xx=np.where(comp==c); i=len(yy)//2; labs.append((c,yy[i],xx[i]))
    Hh=y1-y0; Ww=x1-x0; out=[]
    for a in range(nt):
        for b in range(nt):
            ty0=max(0,y0+a*Hh//nt-40); tx0=max(0,x0+b*Ww//nt-40); ty1=y0+(a+1)*Hh//nt+40; tx1=x0+(b+1)*Ww//nt+40
            c=v[ty0:ty1,tx0:tx1].copy(); k=width/max(c.shape[:2]); c=cv2.resize(c,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)
            for cid,yy,xx in labs:
                if ty0<=yy<ty1 and tx0<=xx<tx1:
                    p=(int((xx-tx0)*k)+4,int((yy-ty0)*k)-4); cc=tuple(int(z) for z in col[cid])
                    cv2.putText(c,str(cid),p,0,0.55,(255,255,255),4); cv2.putText(c,str(cid),p,0,0.55,cc,2)
            fn=f'/home/claude/work/img/{lid}_p{page}_L{a}{b}.png'; cv2.imwrite(fn,c); out.append(fn)
    return out

def constraints(L,assign,pins):
    """assign: {comp_id: value}; pins: [(gx,gy,value)] in page-grid px, used to split merged lines
    (each pixel of a pinned component takes the value of its nearest pin)."""
    comp=L['comp']; V=np.full(comp.shape,np.nan,np.float32)
    for c,v in assign.items():
        V[comp==int(c)]=v
    if pins:
        byc={}
        tol=max(4,int(round(cfg_tol/L['px']))) if (cfg_tol:=4.0) else 4
        for gx,gy,v in pins:
            r=comp[max(0,gy-tol):gy+tol+1,max(0,gx-tol):gx+tol+1]; r=r[r>0]
            if len(r)==0: print('  pin off-line',gx,gy,v); continue
            byc.setdefault(int(np.bincount(r).argmax()),[]).append((gx,gy,v))
        for c,ps in byc.items():
            yy,xx=np.where(comp==c); P=np.array(ps,float)
            d=(xx[:,None]-P[None,:,0])**2+(yy[:,None]-P[None,:,1])**2
            V[yy,xx]=P[np.argmin(d,1),2]
    return V

def laplace(D0, water, fixed):
    """Solve for a smooth surface: fixed pixels keep their value, land = 0, the rest averages its neighbours."""
    H,W=D0.shape; idx=-np.ones((H,W),np.int64); unk=water&~fixed; n=unk.sum(); idx[unk]=np.arange(n)
    rows=[];cols=[];vals=[]; b=np.zeros(n)
    ii,jj=np.where(unk); me=idx[ii,jj]
    diag=np.zeros(n)
    for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
        y=ii+dy; x=jj+dx; ok=(y>=0)&(y<H)&(x>=0)&(x<W)
        y=np.clip(y,0,H-1); x=np.clip(x,0,W-1)
        nb_unk=ok&unk[y,x]; nb_fix=ok&~unk[y,x]
        diag+=ok
        rows.append(me[nb_unk]); cols.append(idx[y[nb_unk],x[nb_unk]]); vals.append(-np.ones(nb_unk.sum()))
        b[nb_fix]+=np.where(water[y[nb_fix],x[nb_fix]],D0[y[nb_fix],x[nb_fix]],0.0)
    A=sp.csr_matrix((np.concatenate([diag]+vals),(np.concatenate([me]+rows),np.concatenate([me]+cols))),shape=(n,n))
    import pyamg
    ml=pyamg.ruge_stuben_solver(A); x=ml.solve(b,tol=1e-8,maxiter=200)
    D=D0.copy(); D[unk]=x; return D
