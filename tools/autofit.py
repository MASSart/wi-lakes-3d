"""Automatic line-up for single-sheet maps: find the region on the scan whose shape best matches the GPS
lake outline (any rotation, stretch allowed), then refine with ECC. Writes hydro/<wbic>_p0_M.npy."""
import sys,json,math,numpy as np,cv2
sys.path.insert(0,'/home/claude/work/pipe'); import build as B, run
from georef import rings,densify,apply
from levels import raster_poly
def fill_regions(g,bold):
    ink=(g<128).astype(np.uint8)
    b=cv2.morphologyEx(ink,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(bold,bold))) if bold>1 else ink
    b=cv2.morphologyEx(b,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
    n,lab,st,_=cv2.connectedComponentsWithStats(1-b,connectivity=4); return n,lab,st
def mom(m):
    M=cv2.moments(m,True); c=np.array([M['m10'],M['m01']])/M['m00']; return c,M['m00'],M
def fit(lid):
    cfg=run.prep(lid); w=cfg['wbic']; hy=json.load(open(f'/home/claude/work/hydro/{w}.json'))
    g0=B.scan(w,0); fs=1100/max(g0.shape); g=cv2.resize(g0,None,fx=fs,fy=fs,interpolation=cv2.INTER_AREA)
    x0,y0,x1,y1=hy['bbox']; pad=0.15*max(x1-x0,y1-y0); x0-=pad;y0-=pad;x1+=pad;y1+=pad
    px=max(x1-x0,y1-y0)/500; Wg=int((x1-x0)/px); Hg=int((y1-y0)/px)
    G=raster_poly(hy['lake'],x0,y1,px,Wg,Hg).astype(np.uint8)
    cg,Ag,_=mom(G); best=(0,None)
    Gb=cv2.GaussianBlur(G.astype(np.float32),(0,0),2)
    for bold in (1,2,3):
        n,lab,st=fill_regions(g,bold); H,W=g.shape
        for c in range(1,n):
            a=st[c,cv2.CC_STAT_AREA]
            if a<0.01*H*W or a>0.6*H*W: continue
            x,y,ww,hh=st[c,:4]
            if x==0 or y==0 or x+ww>=W or y+hh>=H: continue
            S=(lab==c).astype(np.uint8)
            S=cv2.morphologyEx(S,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
            cs,As,_=mom(S); s=math.sqrt(As/Ag)
            for rot in range(0,360,15):
                th=math.radians(rot); R=np.array([[math.cos(th),-math.sin(th)],[math.sin(th),math.cos(th)]])*s
                Wm=np.c_[R,cs-R@cg].astype(np.float32)
                Sw=cv2.warpAffine(S.astype(np.float32),cv2.invertAffineTransform(Wm),(Wg,Hg))
                iou=((Sw>.5)&(G>0)).sum()/max(1,((Sw>.5)|(G>0)).sum())
                if iou>best[0]: best=(iou,(S,Wm,rot,bold))
    iou0,(S,Wm,rot,bold)=best
    try:
        Sw=cv2.GaussianBlur(cv2.warpAffine(S.astype(np.float32),cv2.invertAffineTransform(Wm),(Wg,Hg)),(0,0),2)
        cc,E=cv2.findTransformECC(Gb,Sw,np.eye(2,3,dtype=np.float32),cv2.MOTION_AFFINE,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,300,1e-6),None,5)
        Wf=np.vstack([Wm,[0,0,1]])@np.vstack([E,[0,0,1]])
    except cv2.error: Wf=np.vstack([Wm,[0,0,1]])
    Ws=cv2.warpAffine(S,cv2.invertAffineTransform(Wf[:2].astype(np.float32)),(Wg,Hg))
    iou=((Ws>0)&(G>0)).sum()/((Ws>0)|(G>0)).sum()
    Gw=np.array([[1/px,0,-x0/px],[0,-1/px,y1/px],[0,0,1]])
    Mfull=(np.diag([1/fs,1/fs,1])@Wf@Gw)[:2]
    np.save(f'/home/claude/work/hydro/{w}_p0_M.npy',Mfull); json.dump(dict(iou=float(iou),rot=rot,bold=bold),open(f'/home/claude/work/hydro/{w}_p0_M.npy.q.json','w'))
    v=cv2.cvtColor(g0,cv2.COLOR_GRAY2BGR); T=np.vstack([densify(r,px) for r in rings(hy['lake'])])
    for a,b in apply(Mfull,T).astype(int):
        if 0<=a<v.shape[1] and 0<=b<v.shape[0]: cv2.circle(v,(a,b),max(2,int(3/fs/3)),(0,0,255),-1)
    k=900/max(v.shape[:2]); cv2.imwrite(f'/home/claude/work/img/{lid}_afit.jpg',cv2.resize(v,None,fx=k,fy=k,interpolation=cv2.INTER_AREA))
    print(lid,'IoU first',round(iou0,3),'final',round(iou,3),'rot',rot,'bold',bold); return iou
if __name__=='__main__':
    for l in sys.argv[1:]:
        try: fit(l)
        except Exception as e: print(l,'FAILED',e)
