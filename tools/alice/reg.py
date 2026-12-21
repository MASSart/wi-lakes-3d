import sys,json,numpy as np,cv2,math
sys.path.insert(0,'/home/claude/work/pipe'); from levels import raster_poly
hy=json.load(open('/home/claude/work/hydro/1555900.json')); x0,y0,x1,y1=hy['bbox']; pad=1500
X0,Y1=x0-pad,y1+pad; RES=3.0
W=int((x1-x0+2*pad)/RES); H=int((y1-y0+2*pad)/RES)
G=raster_poly(hy['lake'],X0,Y1,RES,W,H).astype(np.float32)
# add other lakes too (screens show neighbours)
Go=raster_poly(hy['lakes'],X0,Y1,RES,W,H).astype(np.float32); G=np.maximum(G,Go)
Gs=G*2-1
F=list(np.load('F.npy'))
def score(f,s):
    m=cv2.imread(f'w_{f}.png',0).astype(np.float32)/255
    valid=np.ones_like(m); valid[:440,:180]=0; valid[:440,-180:]=0; valid[-140:,:]=0
    k=s/RES; t=cv2.resize(m*2-1,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); v=cv2.resize(valid,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)
    t=t*(v>0.5)
    r=cv2.matchTemplate(Gs,t.astype(np.float32),cv2.TM_CCORR)/max(1,(v>0.5).sum())
    _,mx,_,loc=cv2.minMaxLoc(r); return mx,loc,t.shape
if __name__=='__main__':
    for f in [F[7],F[8],F[5]]:
        best=max(((score(f,s)[0],s) for s in np.arange(0.6,3.01,0.1)))
        print(f,best)
