import numpy as np,cv2,collections,json
from skimage.morphology import skeletonize
Lm=np.load('Lm.npy'); line=np.load('line.npy'); cnt=cv2.imread('cnt.png',0)>0
mos=cv2.imread('mosaic.png').astype(np.int16); B,G,R=mos[...,0],mos[...,1],mos[...,2]
mapwater=(((B-R)>35)&(B>150)).astype(np.uint8)
mapwater=cv2.morphologyEx(mapwater,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
lake=(Lm>0)&cnt
ys,xs=np.where(lake); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
lake=lake[y0:y1,x0:x1]; line=line[y0:y1,x0:x1]; mw=mapwater[y0:y1,x0:x1]
shore=cv2.dilate((1-mw),np.ones((9,9),np.uint8))>0
ln=(line>0)&~shore
sk=skeletonize(ln).astype(np.uint8)
nb=cv2.filter2D(sk,-1,np.ones((3,3),np.float32),borderType=cv2.BORDER_CONSTANT)-sk
junc=cv2.dilate(((sk==1)&(nb>=3)).astype(np.uint8),np.ones((3,3),np.uint8))
ln=(sk&(1-junc)).astype(np.uint8)
n,comp,st,_=cv2.connectedComponentsWithStats(cv2.dilate(ln,np.ones((2,2),np.uint8)),connectivity=8)
diag=np.hypot(st[:,2],st[:,3]); keep=diag>=110; keep[0]=False
comp[~keep[comp]]=0
print('pieces',int(keep.sum()))
water=lake&(mw>0)
dt=cv2.distanceTransform(water.astype(np.uint8),cv2.DIST_L2,5)
gy,gx=np.gradient(cv2.GaussianBlur(dt,(0,0),4))
cs,_=cv2.findContours(water.astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
votes=collections.defaultdict(collections.Counter); H,W=comp.shape
for c in cs:
    if len(c)<40: continue
    for (x,y) in c[::4,0]:
        px,py=float(x),float(y); seq=[]; last=0
        for _ in range(3000):
            i,j=int(py),int(px)
            g=np.array([gx[i,j],gy[i,j]]); nn=np.hypot(*g)
            if nn<1e-3: break
            px+=g[0]/nn; py+=g[1]/nn; i,j=int(py),int(px)
            if not(0<=i<H and 0<=j<W) or not water[i,j]: break
            cc=int(comp[i,j])
            if cc and cc!=last and cc not in seq: seq.append(cc)
            if cc: last=cc
        for rk,cc in enumerate(seq[:40]): votes[cc][rk+1]+=1
val={}
for cc,v in votes.items():
    ranks=sorted(v.elements())
    if len(ranks)>=2: val[cc]=ranks[min(len(ranks)-1,int(len(ranks)*0.8))]
lut=np.zeros(comp.max()+1,np.float32); 
for k,v in val.items(): lut[k]=v
V=np.where(comp>0,lut[comp],0)
np.savez_compressed('ranked.npz',V=V,box=np.array([y0,y1,x0,x1]),water=water)
print('assigned',len(val),collections.Counter(val.values()).most_common(35))
