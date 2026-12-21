import sys,json,cv2,numpy as np; sys.path.insert(0,'/home/claude')
from solve import *
for p in [(.9,.36,.32),(.9,.33,.28)]:
    D=solve(*p); d=D[lake]; print(p,'mean %.2f <3 %.0f%%'%(d.mean(),100*(d<3).mean()),[round(np.clip(d-a,0,5).sum()*AC) for a in(0,5,10,15)])
D=solve(.9,.33,.28)
R='/home/claude/wi-lakes-3d/'; old=cv2.imread(R+'rice.png',0); w=old<255; H,W=old.shape
l=lake.astype(np.float32); A=cv2.resize(cv2.GaussianBlur(D*l,(0,0),1.6),(W,H),interpolation=cv2.INTER_AREA); B_=cv2.resize(cv2.GaussianBlur(l,(0,0),1.6),(W,H),interpolation=cv2.INTER_AREA)
G=np.where(w,A/np.maximum(B_,1e-3),np.nan)
# the printed 26 ft hole is at the Hwy Y bridge: deepest cells beside it
yy,xx=np.where((cv2.resize(L.astype(np.uint8),(W,H),interpolation=0)==4)&w); near=[(x,y) for x,y in zip(xx,yy) if 495<x<525]
print('bridge E cells',near[:12],G.shape)
np.save('/tmp/G.npy',G)
ix,iy=np.meshgrid(np.arange(W),np.arange(H))
if near:
    bx=np.mean([a for a,b in near if a<518] or [a for a,b in near]);by=np.mean([b for a,b in near if a<518] or [b for a,b in near]); r=np.hypot(ix-bx,iy-by)*6.17
    G=np.where(w,np.maximum(G,26-r*.35),np.nan); print('hole',bx,by)
img=old.copy(); img[w]=np.clip(np.round(np.clip(G[w],.3,26)*5),1,254); cv2.imwrite(R+'rice.png',img)
d=img[w]/5; m=json.load(open(R+'rice.json')); print(m['modelMaxFt'],m.get('unsurveyedAcres')); m['modelMaxFt']=float(d.max()); json.dump(m,open(R+'rice.json','w'),indent=1)
print('final mean %.2f <3 %.0f%% max %.1f'%(d.mean(),100*(d<3).mean(),d.max()),'at -5.45: <=0 %.0f%% (was %.0f%%)'%(100*(d<=5.45).mean(),100*(old[w]/5<=5.45).mean()))
def paint(D):
    v=np.full(D.shape+(3,),40,np.uint8)
    for lo,hi,c in[(0,3,(180,230,255)),(3,4.95,(120,190,240)),(4.95,7.5,(235,200,120)),(7.5,10,(225,160,60)),(10,15,(200,100,20)),(15,40,(110,40,0))]: v[(D>=lo)&(D<hi)]=c
    return v
cv2.imwrite('/tmp/cmp.png',cv2.resize(paint(np.where(w,img/5,np.nan)),None,fx=2.1,fy=2.1,interpolation=0))
