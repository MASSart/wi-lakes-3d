import cv2,numpy as np,json
from masks import masks
lake=np.load('lake1m.npy').astype(np.float32);H,W=lake.shape;L2=lake*2-1
D=[];LN=[]
for i in range(1,6):
    im,w,gb,l,la=masks(i)
    wat=(w|gb|l).astype(np.uint8); wat=cv2.morphologyEx(wat,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    st=8; ys,xs=np.mgrid[0:wat.shape[0]:st,0:wat.shape[1]:st]; v=wat[ys,xs].ravel().astype(np.float32)*2-1
    dist=cv2.distanceTransform(wat,cv2.DIST_L2,3); dl=cv2.distanceTransform(1-wat,cv2.DIST_L2,3)
    wt=np.exp(-np.minimum(dist,dl)[ys,xs].ravel()/60).astype(np.float32)+0.2
    D.append((np.c_[xs.ravel(),ys.ravel()].astype(np.float32),v,wt,wat.shape[0]))
    def runs(r):
        xs=np.nonzero(r)[0];o=[];p=-9
        for x in xs:
            if x-p>2:o.append(x)
            p=x
        return np.array(o,float)
    h=l.shape[0]; LN.append((runs(l[2]|l[4]|l[6]),runs(l[h-3]|l[h-5]|l[h-7])))
def sc1(d,s,tx,ty):
    P,v,wt,h=d;q=np.round(P*s+[tx,ty]).astype(int); ok=(q[:,0]>=0)&(q[:,0]<W)&(q[:,1]>=0)&(q[:,1]<H)
    t=np.full(len(P),-1.0,np.float32); t[ok]=L2[q[ok,1],q[ok,0]]; return -(wt*v*t).sum()/wt.sum()
def seam(a,b,p):
    s,tx,ty=p[a];s2,tx2,ty2=p[b]
    A=LN[a][1]*s+tx;B=LN[b][0]*s2+tx2
    if len(A)==0 or len(B)==0: return 0
    da=np.minimum(np.abs(A[:,None]-B[None]).min(1),15).mean(); db=np.minimum(np.abs(B[:,None]-A[None]).min(0),15).mean()
    return (da+db)/2
def obj(p):
    t=sum(sc1(D[i],*p[i]) for i in range(5))
    for i in range(4):
        bot=p[i][2]+D[i][3]*p[i][0]; g=p[i+1][2]-bot
        t+=0.004*abs(g)+0.01*seam(i,i+1,p)
    return t
p=[list(x) for x in json.load(open('pl4.json')).values()]
v=obj(p);print('start',v)
for stp in (8,4,2,1):
    for it in range(6):
        imp=False
        for i in range(5):
            for k,dd in ((0,0.01*stp/4),(1,stp),(2,stp)):
                for sg in (-1,1):
                    q=[x[:] for x in p]; q[i][k]+=sg*dd
                    if q[i][0]<0.25 or q[i][0]>0.5: continue
                    vv=obj(q)
                    if vv<v-1e-5: v,p,imp=vv,q,True
        if not imp: break
    print(stp,round(v,4),[[round(a,3) for a in x] for x in p],flush=True)
json.dump({str(i+1):p[i] for i in range(5)},open('pl5.json','w'))
for i in range(4): print('seam',i+1,round(seam(i,i+1,p),1),'gap',round(p[i+1][2]-(p[i][2]+D[i][3]*p[i][0]),1))
