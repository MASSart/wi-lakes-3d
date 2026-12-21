import cv2,numpy as np,json,sys
from masks import masks
PAL=[(80,168,240),(120,192,240),(136,200,240),(144,200,240),(160,208,240),(168,208,240),(176,216,240),(184,216,240)]
def regions(i):
    im,w,gb,l,la=masks(i)
    lines=cv2.dilate(l.astype(np.uint8),np.ones((2,2),np.uint8))>0
    fill=(w&~lines).astype(np.uint8)
    n,lab,st,_=cv2.connectedComponentsWithStats(fill,connectivity=4)
    # colour band per region (median rgb -> nearest palette)
    rgb=im[...,::-1]
    band={}
    for r in range(1,n):
        if st[r,4]<15: continue
        m=lab==r; c=np.median(rgb[m],0)
        band[r]=int(np.argmin([np.abs(c-np.array(p)).sum() for p in PAL]))
    # adjacency across a thin line
    adj={r:set() for r in band}
    big=[r for r in band]
    for r in big:
        m=(lab==r).astype(np.uint8)
        dm=cv2.dilate(m,np.ones((9,9),np.uint8))>0
        for o in np.unique(lab[dm]):
            if o!=r and o in band: adj[r].add(int(o))
    # shore: touches land (not gb, not image border)
    land=(~(w|gb|l)); land=cv2.dilate(land.astype(np.uint8),np.ones((9,9),np.uint8))>0
    landb=land.copy(); 
    shore={r for r in band if (land&(lab==r)).sum()>20}
    return im,lab,st,band,adj,shore
if __name__=='__main__':
    for i in range(1,6):
        im,lab,st,band,adj,shore=regions(i)
        print(i,'regions',len(band),'shore',len(shore),'bands',np.bincount(list(band.values()),minlength=8))
