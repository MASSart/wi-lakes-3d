import numpy as np,cv2,json,sys
z=np.load('/tmp/world.npz');LW=z['LW'];FL=z['FL'];lake=z['lakeS'];SS=3
m=json.load(open('/home/claude/wi-lakes-3d/rice.json'));px=m['grid']['px']
import math
MP=px/SS*math.cos(math.radians(45.55)); AC=MP*MP/4046.86
dt=lambda mask: cv2.distanceTransform((~mask).astype(np.uint8),cv2.DIST_L2,5)*MP if mask.any() else np.full(mask.shape,1e4,np.float32)
# thin sheet seams / uncovered water: nearest band
unk=lake&(LW<0)
k=(LW>=0); _,ix=cv2.distanceTransformWithLabels((~k).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
lut=np.zeros(ix.max()+1,np.int16); lut[ix[k]]=LW[k]; L=np.where(k,LW,lut[ix]).astype(int); L[lake&(L==0)]=1; L[~lake]=0
land=~lake; dl=dt(land)
def solve(p1,p2,p3,e=3.0):
    D=np.zeros(L.shape,np.float32)
    for t,(a,b,p) in {1:(0,5,p1),2:(5,10,p2),3:(10,15,p3)}.items():
        q=L==t; ds=dt((L<t)); dd=dt(L>t); r=ds/(ds+dd+1e-6); v=a+(b-a)*r**p
        n,c=cv2.connectedComponents(q.astype(np.uint8),connectivity=8)
        if t>1:
            near=dt(L<t)<2.5*MP
        else: near=dl<3*MP
        has=np.unique(c[near&q]); hump=q&~np.isin(c,has); v=np.where(hump,b-1.5*np.sqrt(np.clip(dd/20,0,1)),v)
        D[q]=v[q]
    q=L==4; D[q]=(15+np.minimum(e,dt(L<4)/6))[q]
    D[FL&(L==2)]=np.minimum(D[FL&(L==2)],4.9)
    return D
if __name__=='__main__':
    print('band acres',[round((L==t).sum()*AC) for t in range(1,5)],'lake',lake.sum()*AC,'unk',unk.sum()*AC)
    for p in [(1,1,1),(.8,.6,.6),(.7,.45,.5),(.7,.3,.4)]:
        D=solve(*p); d=D[lake]; print(p,'mean %.2f <3 %.0f%% vol by layer'%(d.mean(),100*(d<3).mean()),[round(np.clip(d-a,0,5).sum()*AC) for a in(0,5,10,15)])
