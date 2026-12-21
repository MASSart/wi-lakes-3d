import sys,json,cv2,math,numpy as np; sys.path[:0]=['/home/claude/wi-lakes-3d/tools']
import build as B
from skimage.graph import route_through_array
R='/home/claude/wi-lakes-3d/'; m=json.load(open(R+'rice.json')); g=m['grid']; im=cv2.imread(R+'rice.png',0); w=im<255; H,W=w.shape; mpp=g['px']*math.cos(math.radians(45.556))
hy=json.load(open('/home/claude/work/hydro/1516400.json')); cfg=json.load(open('/home/claude/work/cfg/rice.json'))
B.finish_grid(cfg,np.where(w,im/5.,np.nan).astype(float),w,np.zeros_like(w),hy,g['x0'],g['y0'],g['px'],'/home/claude/work/out')
base=cv2.imread('/home/claude/work/out/rice_c.png',0)>0
oldc=cv2.imread(R+'rice_c.png',0)>0; k=max(1,int(70/mpp))
cor=np.zeros((H,W),np.uint8)
for l in m['channel']['lines']: cv2.polylines(cor,[np.array(l,np.int32)],False,1,k+2)
print('old minus corridor not in base',(oldc&(cor==0)&~base).sum(),'base',base.sum(),'base missing from old',(base&~oldc).sum())
z=np.load('/tmp/world.npz'); L=cv2.resize(np.where(z['lakeS'],z['LW'],0).astype(np.uint8),(W,H),interpolation=0); FL=cv2.resize(z['FL'].astype(np.uint8),(W,H),interpolation=0)>0
D=np.where(w,im/5.,0)
cost=np.where(w,1.0,1e5); ds=cv2.distanceTransform(w.astype(np.uint8),cv2.DIST_L2,5); cost=np.where(w,1+2.5*np.exp(-ds/7),1e5); cost[(L==3)&w]=.35; cost[(L==4)&w]=.08; cost[FL&w]=.3
# narrow printed 10 ft threads west of the big island are the channel itself
yy,xx=np.where(L==4); e=(int(xx.max()),int(np.median(yy[xx==xx.max()]))); 
print('east end',e)
near=[(x,y) for x,y in zip(xx,yy) if x>W-14]; print(sorted(set(near))[:20])
top=[p for p in near if p[1]<290] or near; end=(694,266); start=(19,12)
path,_=route_through_array(cost,(start[1],start[0]),(int(end[1]),int(end[0])),fully_connected=True,geometric=True); P=np.array(path)[:,::-1].astype(np.int32)
ch=np.zeros((H,W),np.uint8); cv2.polylines(ch,[P],False,1,k); ch=(ch>0)&w
A=cv2.approxPolyDP(P.reshape(-1,1,2),1.0,False).reshape(-1,2).tolist()
br=np.zeros((H,W),np.uint8); cv2.circle(br,(502,238),int(75/mpp),1,-1)
keep=oldc&(cor==0)
c=(base|keep|ch|(br>0))&w; print('caution cells old/new',oldc.sum(),c.sum())
m['channel']['lines']=[A]; json.dump(m,open(R+'rice.json','w'),indent=1); cv2.imwrite(R+'rice_c.png',(c*255).astype(np.uint8))
v=np.full(im.shape+(3,),40,np.uint8)
for lo,hi,col in[(0.01,5,(150,200,245)),(5,10,(235,190,110)),(10,15,(200,100,20)),(15,40,(110,40,0))]: v[(D>=lo)&(D<hi)]=col
v[c]=(.5*v[c]+np.array([0,70,127])).astype(np.uint8); v=cv2.resize(v,None,fx=2,fy=2,interpolation=0); cv2.polylines(v,[np.array(A,np.int32)*2],False,(200,0,255),2); cv2.imwrite('/tmp/ch.png',v)
