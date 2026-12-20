"""Line up a scanned DNR lake map with the DNR 24K shoreline.
Returns affine M (2x3) mapping EPSG:3857 (X,Y) -> scan pixel (col,row)."""
import numpy as np, cv2, json, math, sys
from scipy.signal import fftconvolve
from scipy.optimize import minimize

def rings(fs):
    for f in fs:
        for r in f['geometry'].get('rings',[]): yield np.array(r,float)

def densify(r, step):
    out=[]
    for a,b in zip(r[:-1],r[1:]):
        n=max(1,int(np.hypot(*(b-a))/step)); t=np.linspace(0,1,n,endpoint=False)[:,None]
        out.append(a+(b-a)*t)
    return np.vstack(out) if out else r

def softmap(gray):
    dark=(gray<150).astype(np.uint8)
    dt=cv2.distanceTransform(1-dark,cv2.DIST_L2,3)
    return dark, dt

def M_from(s,th,tx,ty,c):
    ca,sa=math.cos(th),math.sin(th)
    A=np.array([[s*ca, s*sa],[s*sa*-1*-1*0+ -s*sa*0 + s*sa, -s*ca]])  # placeholder, replaced below
    A=np.array([[ s*ca,  s*sa],
                [ s*sa, -s*ca]])
    # world (X,Y) -> centred -> rotate (theta) with Y flipped
    t=np.array([tx,ty])-A@c
    return np.hstack([A,t[:,None]])

def _samp(img,x,y):
    from scipy.ndimage import map_coordinates
    return map_coordinates(img,[y,x],order=1,mode='nearest')

def apply(M,P): return P@M[:,:2].T+M[:,2]

def search(gray, target_pts, other_pts, w_other=0.5, sizes=None, rot=(-8,8,2), base=0, nscale=46, minin=0.2):
    """Coarse global search: scale x rotation via FFT correlation over translations."""
    h,w=gray.shape; k=700/max(h,w); g=cv2.resize(gray,(int(w*k),int(h*k)),interpolation=cv2.INTER_AREA)
    dark,dt=softmap(g); F=np.exp(-dt/2.0).astype(np.float32)
    H,W=F.shape; inside=np.ones_like(F)
    c=target_pts.mean(0); ext=np.ptp(target_pts,0).max()
    best=(-1,None)
    for frac in np.geomspace(0.15,3.0,nscale):
        s=frac*max(H,W)/ext
        for thd in range(rot[0],rot[1]+1,rot[2]):
            th=math.radians(thd+base)
            M=M_from(s,th,W/2,H/2,c)
            T=np.zeros((2*H,2*W),np.float32)
            for P,wt in ((target_pts,1.0),(other_pts,w_other)):
                if len(P)==0: continue
                q=apply(M,P)+[W/2,H/2]
                q=np.round(q).astype(int); ok=(q[:,0]>=0)&(q[:,0]<2*W)&(q[:,1]>=0)&(q[:,1]<2*H)
                np.add.at(T,(q[ok,1],q[ok,0]),wt)
            Tf=T[::-1,::-1]
            S=fftconvolve(F,Tf,'full'); N=fftconvolve(inside,Tf,'full')
            tot=T.sum(); sc=S/np.maximum(N,minin*tot)
            sc[N<minin*tot]=0
            i=np.unravel_index(np.argmax(sc),sc.shape)
            if sc[i]>best[0]:
                # convert peak to translation of template centre
                dy=i[0]-(2*H-1); dx=i[1]-(2*W-1)
                # template pixel (u,v) lands on image (u+dx, v+dy) ... centre W,H in template coords + W/2,H/2 shift
                M2=M.copy(); M2[:,2]+= [W/2+dx, H/2+dy]
                best=(sc[i],(s,thd,M2))
    sc,(s,thd,M)=best
    M=M.copy(); M[:,:2]/=k; M[:,2]/=k
    return sc,M

def refine(gray, M, target_pts, other_pts, w_other=0.5, trunc=25):
    dark,dt=softmap(gray); h,w=dt.shape
    P=np.vstack([target_pts,other_pts]); wt=np.r_[np.ones(len(target_pts)),np.full(len(other_pts),w_other)]
    c=target_pts.mean(0)
    def mk(p):
        # p: log-scale, rotation, shear/aniso (a,b), translation (tx,ty) about the lake centre
        s=math.exp(p[0]); th=p[1]
        R=np.array([[math.cos(th),-math.sin(th)],[math.sin(th),math.cos(th)]])
        Aff=s*R@np.array([[1+p[2],p[3]],[p[3],1-p[2]]])
        Mp=M.copy(); Mp[:,:2]=M[:,:2]@Aff; Mp[:,2]=M[:,2]+p[4:6]+(M[:,:2]-Mp[:,:2])@c
        return Mp
    def cost(p,tr,reg):
        Mp=mk(p); q=apply(Mp,P); x,y=q[:,0],q[:,1]; ok=(x>=0)&(x<w-1)&(y>=0)&(y<h-1)
        if ok.sum()<50: return 1e9
        d=np.minimum(_samp(dt,x[ok],y[ok]),tr)
        return (wt[ok]*d).sum()/wt[ok].sum() + tr*(1-ok.mean()) + reg*(p[2]**2+p[3]**2)*100 + tr*20*p[0]**2
    p=np.zeros(6)
    for tr,free in ((60,[0,1,4,5]),(25,[0,1,4,5]),(25,[0,1,2,3,4,5]),(10,[0,1,2,3,4,5]),(5,[0,1,2,3,4,5])):
        def f(z): q=p.copy(); q[free]=z; return cost(q,tr,1.0)
        r=minimize(f,p[free],method='Powell',options=dict(xtol=1e-5,ftol=1e-7,maxfev=4000)); p[free]=r.x
    Mp=mk(p)
    q=apply(Mp,target_pts); x,y=q[:,0],q[:,1]; ok=(x>=0)&(x<w-1)&(y>=0)&(y<h-1)
    if ok.sum()<10: return Mp, dict(median_px=99.0,within3=0.0,coverage=float(ok.mean()))
    d=_samp(dt,x[ok],y[ok])
    return Mp, dict(median_px=float(np.median(d)), within3=float((d<3).mean()), coverage=float(ok.mean()))
