"""Line up an old map by matching the filled lake shape (bold printed shoreline) to the GPS lake outline."""
import sys,json,math,numpy as np,cv2
sys.path.insert(0,'/home/claude/work/pipe'); import build as B, run
from georef import rings,densify,apply
from levels import raster_poly
def scan_mask(g, seed_xy, bold=5):
    ink=(g<128).astype(np.uint8)
    b=cv2.morphologyEx(ink,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(bold,bold)))   # bold lines only
    b=cv2.morphologyEx(b,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)))        # join breaks
    ff=(1-b).copy(); h,w=ff.shape; m=np.zeros((h+2,w+2),np.uint8)
    cv2.floodFill(ff,m,seed_xy,2); return (ff==2).astype(np.uint8)
ROTS=list(range(-30,31,5))
def run_fit(lid, seed, bold, kprev):
    cfg=run.prep(lid); w=cfg['wbic']; hy=json.load(open(f'/home/claude/work/hydro/{w}.json'))
    g0=B.scan(w,0); fs=min(1.0,2500/max(g0.shape)); g=cv2.resize(g0,None,fx=fs,fy=fs,interpolation=cv2.INTER_AREA)
    sx,sy=int(seed[0]/kprev*fs),int(seed[1]/kprev*fs)
    S=scan_mask(g,(sx,sy),max(3,int(bold*fs*4)))
    print(lid,'filled fraction',round(S.mean(),3))
    # GPS mask in its own grid
    x0,y0,x1,y1=hy['bbox']; pad=0.15*max(x1-x0,y1-y0); x0-=pad;y0-=pad;x1+=pad;y1+=pad
    px=max(x1-x0,y1-y0)/800; Wg=int((x1-x0)/px); Hg=int((y1-y0)/px)
    G=raster_poly(hy['lake'],x0,y1,px,Wg,Hg).astype(np.uint8)
    # initial similarity from moments (scan px <- grid px)
    def mom(m):
        M=cv2.moments(m,True); c=np.array([M['m10'],M['m01']])/M['m00']
        cov=np.array([[M['mu20'],M['mu11']],[M['mu11'],M['mu02']]])/M['m00']; return c,cov,M['m00']
    cs,Cs,As=mom(S); cg,Cg,Ag=mom(G); s=math.sqrt(As/Ag)
    best=None
    for rot in ROTS:
        th=math.radians(rot); R=np.array([[math.cos(th),-math.sin(th)],[math.sin(th),math.cos(th)]])*s
        Wm=np.c_[R,cs-R@cg].astype(np.float32)    # grid->scan
        try:
            cc,Wm2=cv2.findTransformECC(cv2.GaussianBlur(G.astype(np.float32),(0,0),3),
                                         cv2.GaussianBlur(cv2.warpAffine(S.astype(np.float32),cv2.invertAffineTransform(Wm),(Wg,Hg)),(0,0),3),
                                         np.eye(2,3,dtype=np.float32),cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,300,1e-6),None,5)
        except cv2.error: continue
        # compose: grid -> (ECC warp) -> grid' -> Wm -> scan
        E=np.vstack([Wm2,[0,0,1]]); Wf=(np.vstack([Wm,[0,0,1]])@np.linalg.inv(E))[:2] if False else None
        # ECC maps template(G) coords to input coords: input(x)=Wm2@[x,1]; input = S warped by inv(Wm) => scan = Wm@input
        Wf=np.vstack([Wm,[0,0,1]])@np.vstack([Wm2,[0,0,1]])
        if best is None or cc>best[0]: best=(cc,Wf[:2],rot)
    cc,Wf,rot=best
    # world (X,Y) -> grid (j,i) -> scan(fs) -> scan full
    Gw=np.array([[1/px,0,-x0/px],[0,-1/px,y1/px],[0,0,1]])
    Mfull=(np.diag([1/fs,1/fs,1])@np.vstack([Wf,[0,0,1]])@Gw)[:2]
    np.save(f'/home/claude/work/hydro/{w}_p0_M.npy',Mfull)
    # check: overlap IoU
    Ws=cv2.warpAffine(S.astype(np.uint8),cv2.invertAffineTransform(Wf.astype(np.float32)),(Wg,Hg))
    iou=((Ws>0)&(G>0)).sum()/((Ws>0)|(G>0)).sum()
    json.dump(dict(iou=float(iou),ecc=float(cc),rot=rot),open(f'/home/claude/work/hydro/{w}_p0_M.npy.q.json','w'))
    v=cv2.cvtColor(g0,cv2.COLOR_GRAY2BGR)
    T=np.vstack([densify(r,px) for r in rings(hy['lake'])])
    for a,b in apply(Mfull,T).astype(int):
        if 0<=a<v.shape[1] and 0<=b<v.shape[0]: cv2.circle(v,(a,b),3,(0,0,255),-1)
    k=1000/max(v.shape[:2]); cv2.imwrite(f'/home/claude/work/img/{lid}_mfit.jpg',cv2.resize(v,None,fx=k,fy=k,interpolation=cv2.INTER_AREA))
    print(lid,'IoU',round(iou,3),'ecc',round(cc,3),'rot',rot)
if __name__=='__main__':
    if len(sys.argv)>5: ROTS[:]=list(range(0,360,int(sys.argv[5])))
    lid=sys.argv[1]; x,y=map(float,sys.argv[2].split(',')); run_fit(lid,(x,y),float(sys.argv[3]) if len(sys.argv)>3 else 1.0,float(sys.argv[4]) if len(sys.argv)>4 else 0.17958)
