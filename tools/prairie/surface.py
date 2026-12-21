import cv2,numpy as np,json,math,sys
sys.path.insert(0,'/home/claude/wi-lakes-3d/tools')
import build as B
from depth import idx
from masks import masks
from scipy.sparse import lil_matrix,csr_matrix,diags
from scipy.sparse.linalg import spsolve
hy=json.load(open('../hydro/1013000.json')); bx0,by0,bx1,by1=hy['bbox']
pl=json.load(open('pl6.json'))
def c2w(cx,cy): return cx+bx0-60, by1+60-cy
x0,y0,x1,y1=bx0-40,by0-40,bx1+40,by1+40
px=max(max(x1-x0,y1-y0)/700,3.0); px=round(px,3)
W=int(math.ceil((x1-x0)/px)); H=int(math.ceil((y1-y0)/px))
lake=B.raster_poly(hy['lake'],x0,y1,px,W,H)>0
acc=np.zeros((H,W));wt=np.zeros((H,W));cov=np.zeros((H,W),bool)
for k,(s,tx,ty) in pl.items():
    i=int(k); im,lab,st,band,d=idx(i)
    R=np.full(lab.shape,np.nan,np.float32)
    for r,v in d.items(): R[lab==r]=v
    _,w,gb,l,la=masks(i)
    Rm=np.nan_to_num(R,nan=-99); Rn=np.nan_to_num(R,nan=99)
    mx=cv2.dilate(Rm,np.ones((7,7),np.uint8)); mn=cv2.erode(Rn,np.ones((7,7),np.uint8))
    linev=np.where(l&(mx-mn==1),mx,np.nan)
    # interior samples: region pixels far (>4px) from lines -> idx+0.5
    farm=(cv2.distanceTransform((~l).astype(np.uint8),cv2.DIST_L2,3)>4)&np.isfinite(R)
    S=np.where(np.isfinite(linev),linev,np.where(farm,R+0.5,np.nan))
    ys,xs=np.nonzero(np.isfinite(S)); v=S[ys,xs]
    X,Y=c2w(xs*s+tx,ys*s+ty); j=((X-x0)/px).astype(int); ii=((y1-Y)/px).astype(int)
    ok=(j>=0)&(j<W)&(ii>=0)&(ii<H)
    np.add.at(acc,(ii[ok],j[ok]),v[ok]); np.add.at(wt,(ii[ok],j[ok]),1)
    # coverage: chart water footprint
    wy,wx=np.nonzero(w|l); X,Y=c2w(wx*s+tx,wy*s+ty); j=((X-x0)/px).astype(int); ii=((y1-Y)/px).astype(int)
    ok=(j>=0)&(j<W)&(ii>=0)&(ii<H); cov[ii[ok],j[ok]]=True
cov=cv2.morphologyEx(cov.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0
data=np.where(wt>0,acc/np.maximum(wt,1),np.nan); data[~lake]=np.nan
# membrane solve over lake cells; shore (non-lake neighbours) = 0
idxm=-np.ones((H,W),int); cells=np.argwhere(lake); idxm[lake]=np.arange(len(cells)); N=len(cells)
A=lil_matrix((N,N)); b=np.zeros(N); lam=4.0
for n,(i,j) in enumerate(cells):
    A[n,n]+=0
    for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
        a,c=i+di,j+dj; A[n,n]+=1
        if 0<=a<H and 0<=c<W and lake[a,c]: A[n,idxm[a,c]]-=1
        # else neighbour is shore at depth 0 -> contributes 0 to b
    if np.isfinite(data[i,j]):
        wgt=lam*min(wt[i,j],4)/4; A[n,n]+=wgt; b[n]+=wgt*data[i,j]
D=np.full((H,W),np.nan); D[lake]=spsolve(csr_matrix(A),b)
np.save('D0.npy',D); np.save('cov.npy',cov&lake); json.dump(dict(x0=x0,y1=y1,px=px,W=W,H=H),open('grid.json','w'))
print('grid',W,H,px,'max',np.nanmax(D),'covered frac',(cov&lake).sum()/lake.sum())
