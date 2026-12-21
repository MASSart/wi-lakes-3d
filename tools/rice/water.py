import sys,cv2,numpy as np
sys.path.insert(0,'/home/claude')
from seg2 import load
SEED={0:(900,1300),1:(1400,700),2:(1000,1200)}
def border(p,shape):
    H,W=shape; f=H/1900
    m=np.zeros(shape,np.uint8)
    # sheet edges, in overview px
    E={0:[[(903,0),(903,1900)],[(0,352),(903,335)]],1:[[(11,0),(4,1900)],[(1778,0),(1760,1900)]],2:[[(29,0),(4,1900)],[(1587,700),(1592,1900)]]}[p]
    for a,b in E: cv2.line(m,(int(a[0]*f),int(a[1]*f)),(int(b[0]*f),int(b[1]*f)),1,3)
    return m
def water(p,extra=[]):
    g,o=load(p); dark=(g<128).astype(np.uint8)
    th=cv2.erode(dark,np.ones((3,3),np.uint8)); th=cv2.dilate(th,np.ones((3,3),np.uint8))
    bar=cv2.morphologyEx(th,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(bar,connectivity=8)
    bar=(st[lab,4]>60)*(lab>0); bar=bar.astype(np.uint8)
    bar|=border(p,g.shape)
    for x0,y0,x1,y1 in extra: cv2.line(bar,(x0,y0),(x1,y1),1,3)
    n,lab=cv2.connectedComponents((bar==0).astype(np.uint8),connectivity=4)
    return g,dark,bar,lab
if __name__=='__main__':
    for p in range(3):
        g,dark,bar,lab=water(p); x,y=SEED[p]; w=lab==lab[y,x]; print(p,w.mean())
        v=cv2.cvtColor(g,cv2.COLOR_GRAY2BGR); v[w&(g>128)]=(255,220,170); v[bar>0]=(0,0,200)
        k=1500/max(v.shape); cv2.imwrite(f'/tmp/wt{p}.png',cv2.resize(v,None,fx=k,fy=k,interpolation=cv2.INTER_AREA))
