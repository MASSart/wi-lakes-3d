import cv2,numpy as np,json
from masks import masks
lake=np.load('lake1m.npy').astype(np.float32);H,W=lake.shape;L2=lake*2-1
D=[]
for i in range(1,6):
    im,w,gb,l,la=masks(i)
    wat=(w|gb|l).astype(np.uint8); wat=cv2.morphologyEx(wat,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    st=8; ys,xs=np.mgrid[0:wat.shape[0]:st,0:wat.shape[1]:st]; v=wat[ys,xs].ravel().astype(np.float32)*2-1
    dist=cv2.distanceTransform(wat,cv2.DIST_L2,3); dl=cv2.distanceTransform(1-wat,cv2.DIST_L2,3)
    wt=np.exp(-np.minimum(dist,dl)[ys,xs].ravel()/60).astype(np.float32)+0.2
    D.append((np.c_[xs.ravel(),ys.ravel()].astype(np.float32),v,wt,wat.shape[0]))
def sc1(d,s,tx,ty):
    P,v,wt,h=d;q=np.round(P*s+[tx,ty]).astype(int); ok=(q[:,0]>=0)&(q[:,0]<W)&(q[:,1]>=0)&(q[:,1]<H)
    t=np.full(len(P),-1.0,np.float32); t[ok]=L2[q[ok,1],q[ok,0]]; return -(wt*v*t).sum()/wt.sum()
best=(9,)
for s in np.arange(0.39,0.48,0.005):
    for ty0 in range(40,200,4):
        y=ty0;tot=0;txs=[]
        for d in D:
            r,tx=min((sc1(d,s,tx,y),tx) for tx in range(-40,140,4)); tot+=r;txs.append(tx); y+=d[3]*s
        if tot<best[0]: best=(tot,s,ty0,txs)
tot,s,ty0,txs=best;print(best)
pl={};y=ty0
for i,(d,tx) in enumerate(zip(D,txs)): pl[str(i+1)]=[float(s),float(tx),float(y)]; y+=d[3]*s
json.dump(pl,open('pl4.json','w'));print(pl)
