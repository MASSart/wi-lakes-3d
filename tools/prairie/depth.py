import cv2,numpy as np,json
from collections import deque
from regions import regions
def idx(i,fix={}):
    im,lab,st,band,adj,shore=regions(i)
    d={}
    q=deque()
    for r,b in band.items():
        if b==0: d[r]=0; q.append(r)
    for r,v in fix.items():
        if r in band: d[r]=v; q.append(r)
    while q:
        r=q.popleft()
        for o in adj[r]:
            if o in d: continue
            step=-1 if band[o]<band[r] else 1
            d[o]=max(0,d[r]+step); q.append(o)
    return im,lab,st,band,d
if __name__=='__main__':
    for i in range(1,6):
        im,lab,st,band,d=idx(i)
        v=im.astype(np.uint8).copy()
        for r,val in d.items():
            if st[r,4]<400: continue
            m=(lab==r).astype(np.uint8); dt=cv2.distanceTransform(m,cv2.DIST_L2,3); y,x=np.unravel_index(dt.argmax(),dt.shape)
            cv2.putText(v,str(val),(int(x)-8,int(y)+8),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,0,255),2)
        cv2.imwrite(f'idx{i}.png',v)
        print(i,'unreached',[r for r in band if r not in d and st[r,4]>200])
