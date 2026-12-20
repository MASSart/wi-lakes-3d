import sys,json,numpy as np,cv2
sys.path.insert(0,'/home/claude/work/pipe'); import build as B, tps, run
from georef import rings,densify,apply
lid=sys.argv[1]; cfg=run.prep(lid); w=cfg['wbic']; hy=json.load(open(f'/home/claude/work/hydro/{w}.json'))
for p in cfg.get('pages',B.pages(w)):
    g=B.scan(w,p); M=np.load(f'/home/claude/work/hydro/{w}_p{p}_M.npy')
    tl=list(rings(hy['lake'])); ext=max(np.ptp(np.vstack(tl),0)); T=np.vstack([densify(r,ext/800) for r in tl])
    bold=int(cfg.get('bold',0)); R=float(cfg.get('bendR',40)); tp=tps.fit(g,M,T,R=R,bold=bold); json.dump(tp,open(f'/home/claude/work/hydro/{w}_p{p}_tps.json','w'))
    P=np.array(tp['P']); D=np.array(tp['D'])
    # quality: distance of bent shoreline to ink
    dark=(g<128).astype(np.uint8); dt=cv2.distanceTransform(1-dark,cv2.DIST_L2,3)
    import scipy.interpolate as si
    rbf=si.RBFInterpolator(P,D,kernel='thin_plate_spline'); q=apply(M,T)+rbf(T)
    x=np.clip(q[:,0],0,g.shape[1]-1); y=np.clip(q[:,1],0,g.shape[0]-1)
    from scipy.ndimage import map_coordinates
    d=map_coordinates(dt,[y,x],order=1); print(lid,p,'median',round(float(np.median(d)),2),'within3',round(float((d<3).mean()),3))
    v=cv2.cvtColor(g,cv2.COLOR_GRAY2BGR)
    for a,b in q.astype(int):
        if 0<=a<v.shape[1] and 0<=b<v.shape[0]: cv2.circle(v,(a,b),2,(0,0,255),-1)
    k=1000/max(v.shape[:2]); cv2.imwrite(f'/home/claude/work/img/{lid}_p{p}_bend.jpg',cv2.resize(v,None,fx=k,fy=k,interpolation=cv2.INTER_AREA))
