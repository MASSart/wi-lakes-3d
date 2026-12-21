import sys,cv2,numpy as np,json
sys.path.insert(0,'/home/claude'); sys.path.insert(0,'/home/claude/wi-lakes-3d/tools')
from seg import ink; from levels import pair_ends,link_gaps
K={0:.42271,1:.41642,2:.41916}
CROP={0:(380,160,860,1160),1:(135,370,840,1120),2:(130,310,795,1100)}  # in thumbnail px
def load(p):
    g=ink(p); k=K[p]; a,b,c,d=[int(round(v/k)) for v in CROP[p]]; return g[b:d,a:c],(a,b)
def seg(p,cuts=[]):
    g,o=load(p); dark=(g<128).astype(np.uint8)
    d2=pair_ends(dark,R=45,minlen=60); d2=link_gaps(d2,R=9)
    for x0,y0,x1,y1 in cuts: cv2.line(d2,(x0,y0),(x1,y1),1,2)
    n,lab,st,cen=cv2.connectedComponentsWithStats((d2==0).astype(np.uint8),connectivity=4)
    return g,dark,d2,n,lab,st
if __name__=='__main__':
    for p in range(3):
        g,dark,d2,n,lab,st=seg(p); print(p,g.shape,n)
        th=cv2.erode(dark,np.ones((3,3),np.uint8)); print('thick',th.sum(),dark.sum())
        big=[i for i in range(1,n) if st[i,4]>=250]; print(len(big),sorted([(int(st[i,4]),i) for i in big])[-8:])
        rng=np.random.default_rng(3); col=rng.integers(110,255,(n,3)).astype(np.uint8); col[[i for i in range(n) if st[i,4]<250]]=235
        v=col[lab]; v[d2>0]=(150,150,150); v[dark>0]=(0,0,0)
        np.save(f'/tmp/lab{p}.npy',lab)
        z=2; v=cv2.resize(v,None,fx=z,fy=z,interpolation=0)
        for i in big:
            m=(lab[st[i,1]:st[i,1]+st[i,3],st[i,0]:st[i,0]+st[i,2]]==i).astype(np.uint8); m=cv2.copyMakeBorder(m,1,1,1,1,cv2.BORDER_CONSTANT); dt=cv2.distanceTransform(m,cv2.DIST_L2,3); y,x=np.unravel_index(dt.argmax(),dt.shape)
            q=(int((x-1+st[i,0])*z)-14,int((y-1+st[i,1])*z)+6); cv2.putText(v,str(i),q,0,.55,(255,255,255),4); cv2.putText(v,str(i),q,0,.55,(0,0,200),1,cv2.LINE_AA)
        cv2.imwrite(f'/tmp/seg{p}.png',v); print(v.shape)
