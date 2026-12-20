import sys,json,numpy as np,cv2,os
sys.path.insert(0,'pipe'); import build as B
from levels import shore_regions
lid=sys.argv[1]; p=int(sys.argv[2]); cfg=json.load(open(f'cfg/{lid}.json')); w=cfg['wbic']; hy=json.load(open(f'hydro/{w}.json'))
M=np.load(f'hydro/{w}_p{p}_M.npy'); P=B.page_levels(w,p,M,hy,cfg)
lab=P['lab']; sh,fr=shore_regions(lab,P['lake'],near=cfg.get('near',8),frac=cfg.get('frac',0.3))
areas=np.bincount(lab.ravel()); big=[r for r in range(1,len(areas)) if areas[r]>20000]
rng=np.random.default_rng(1); col=rng.integers(60,230,(lab.max()+1,3)).astype(np.uint8); col[0]=255
v=col[lab].copy()
for r in big:
    ys,xs=np.where(lab==r); i=len(ys)//2
    cv2.putText(v,str(r),(int(xs[i]),int(ys[i])),cv2.FONT_HERSHEY_SIMPLEX,2.5,(0,0,0),6)
    print(r,'area',areas[r],'shorefrac',round(fr.get(r,0),2),'lvl',P['lv'].get(r),'nbrs',sorted(s for s in P['adj'][r] if areas[s]>3000))
k=1000/max(v.shape[:2]); cv2.imwrite('img/diag.png',cv2.resize(v,None,fx=k,fy=k,interpolation=cv2.INTER_NEAREST))
