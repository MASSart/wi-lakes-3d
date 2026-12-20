import sys,json,numpy as np,cv2
sys.path.insert(0,'pipe'); import build as B
lid=sys.argv[1]; p=int(sys.argv[2]); nt=int(sys.argv[3]) if len(sys.argv)>3 else 2
cfg=json.load(open(f'cfg/{lid}.json')); w=cfg['wbic']; hy=json.load(open(f'hydro/{w}.json'))
M=np.load(f'hydro/{w}_p{p}_M.npy'); P=B.page_levels(w,p,M,hy,cfg)
lab=P['lab']; L=P['L']; areas=np.bincount(lab.ravel())
rng=np.random.default_rng(3); col=rng.integers(120,255,(lab.max()+1,3)).astype(np.uint8)
v=cv2.cvtColor(P['wp'],cv2.COLOR_GRAY2BGR); m=lab>0
v[m]=(0.45*v[m]+0.55*col[lab[m]]).astype(np.uint8)
ys,xs=np.where(P['lake']>0); y0,y1,x0,x1=ys.min(),ys.max(),xs.min(),xs.max()
import scipy.ndimage as nd
for r in range(1,len(areas)):
    if areas[r]<cfg.get('labelmin',3000): continue
    mm=(lab==r).astype(np.uint8); d=cv2.distanceTransform(mm,cv2.DIST_L2,3); i,j=np.unravel_index(d.argmax(),d.shape)
    s=f"{r}:{L[i,j]}"; cv2.putText(v,s,(j-30,i+8),0,1.1,(255,255,255),5); cv2.putText(v,s,(j-30,i+8),0,1.1,(0,0,160),2)
H=y1-y0; Wd=x1-x0
for a in range(nt):
    for b in range(nt):
        ty0=y0+a*H//nt-60; tx0=x0+b*Wd//nt-60; c=v[max(0,ty0):y0+(a+1)*H//nt+60, max(0,tx0):x0+(b+1)*Wd//nt+60]
        k=1250/max(c.shape[:2]); cv2.imwrite(f'img/{lid}_p{p}_t{a}{b}.jpg',cv2.resize(c,None,fx=k,fy=k,interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,85])
print('ok')
