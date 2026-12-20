import sys,json,numpy as np,cv2,pymupdf
sys.path.insert(0,'pipe'); from georef import *
w=int(sys.argv[1]); page=int(sys.argv[2]) if len(sys.argv)>2 else 0
d=pymupdf.open(f'pdf/{w}.pdf'); p=d[page]; xref=p.get_images()[0][0]
pix=pymupdf.Pixmap(d,xref); 
if pix.n>1: pix=pymupdf.Pixmap(pymupdf.csGRAY,pix)
g=np.frombuffer(pix.samples,np.uint8).reshape(pix.h,pix.w).copy()
hy=json.load(open(f'hydro/{w}.json'))
tl=list(rings(hy['lake'])); ext=max(np.ptp(np.vstack(tl),0)); step=ext/800
T=np.vstack([densify(r,step) for r in tl])
others=[f for f in hy['lakes'] if f['attributes']['WATERBODY_WBIC']!=w]
O=np.vstack([densify(r,step) for r in rings(others)]) if others else np.zeros((0,2))
import time;t=time.time()
sc,M=search(g,T,O); print('search',round(sc,3),round(time.time()-t,1),'s')
M2,q=refine(g,M,T,O); print(q)
np.save(f'hydro/{w}_p{page}_M.npy',M2)
v=cv2.cvtColor(g,cv2.COLOR_GRAY2BGR)
for P,col in ((O,(255,0,0)),(T,(0,0,255))):
    for x,y in apply(M2,P).astype(int):
        if 0<=x<v.shape[1] and 0<=y<v.shape[0]: cv2.circle(v,(x,y),2,col,-1)
k=900/max(v.shape[:2]); cv2.imwrite(f'img/{w}_p{page}_fit.jpg',cv2.resize(v,None,fx=k,fy=k,interpolation=cv2.INTER_AREA))
