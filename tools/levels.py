"""Turn a lined-up scan into contour 'levels' inside the lake (0 = shore band, 1 = past first contour, ...)."""
import numpy as np, cv2, json, math
from collections import deque
def raster_poly(fs, x0, y0, px, W, H):
    """Esri rings: clockwise = water outline, counter-clockwise = island hole."""
    m=np.zeros((H,W),np.uint8)
    for f in fs:
        outer,holes=[],[]
        for r in f['geometry']['rings']:
            r=np.array(r); a=np.sum(r[:-1,0]*r[1:,1]-r[1:,0]*r[:-1,1])
            q=np.round(np.c_[(r[:,0]-x0)/px,(y0-r[:,1])/px]*8).astype(np.int32)
            (outer if a<0 else holes).append(q)
        if outer: cv2.fillPoly(m,outer,1,shift=3)
        if holes: cv2.fillPoly(m,holes,0,shift=3)
    return m
def warp(gray, M, x0, y0, px, W, H, tp=None):
    # grid pixel (i,j) -> world X=x0+(j+.5)px, Y=y0-(i+.5)px -> scan
    jj,ii=np.meshgrid(np.arange(W),np.arange(H))
    X=x0+(jj+.5)*px; Y=y0-(ii+.5)*px
    u=(M[0,0]*X+M[0,1]*Y+M[0,2]).astype(np.float32); v=(M[1,0]*X+M[1,1]*Y+M[1,2]).astype(np.float32)
    if tp is not None:
        import tps as T; du,dv=T.field(tp,X,Y); u+=du; v+=dv
    inside=(u>=0)&(u<gray.shape[1]-1)&(v>=0)&(v<gray.shape[0]-1)
    return cv2.remap(gray,u,v,cv2.INTER_LINEAR,borderValue=255), inside
def regions(warped, lake, covered, thr=165, close=2, erode=4, minarea=250, link=0, pair=0):
    dark=((warped<thr)&(lake>0)).astype(np.uint8)
    if close: dark=cv2.morphologyEx(dark,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*close+1,2*close+1)))
    if pair: dark=pair_ends(dark,R=pair)
    if link: dark=link_gaps(dark,R=link)
    inner=cv2.erode(lake,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*erode+1,2*erode+1)))
    free=((inner>0)&(dark==0)&covered).astype(np.uint8)
    n,lab,st,_=cv2.connectedComponentsWithStats(free,connectivity=4)
    small=st[:,cv2.CC_STAT_AREA]<minarea; small[0]=True
    lab[small[lab]]=0
    return lab, n, dark
def adjacency(lab, gap=7):
    # two regions are neighbours if they come within `gap` px across a line
    n=lab.max()+1; adj=[set() for _ in range(n)]
    for dy,dx in [(0,gap),(gap,0),(gap,gap),(gap,-gap),(0,gap//2),(gap//2,0)]:
        a=lab[max(0,-dy):lab.shape[0]-max(0,dy), max(0,-dx):lab.shape[1]-max(0,dx)]
        b=lab[max(0,dy):, max(0,dx):][:a.shape[0],:a.shape[1]]
        m=(a>0)&(b>0)&(a!=b)
        for x,y in set(zip(a[m].tolist(),b[m].tolist())): adj[x].add(y); adj[y].add(x)
    return adj
def shore_regions(lab, lake, near=4, frac=0.12):
    """Regions that run along the shoreline for a good part of their edge."""
    out=cv2.dilate((lake==0).astype(np.uint8),np.ones((2*near+1,)*2,np.uint8))
    n=lab.max()+1
    k=np.ones((5,5),np.uint8)
    res=set(); fr={}
    import scipy.ndimage as nd
    objs=nd.find_objects(lab)
    for r,sl in enumerate(objs,1):
        if sl is None: continue
        sl=tuple(slice(max(0,a.start-4),a.stop+4) for a in sl)
        m=(lab[sl]==r).astype(np.uint8)
        cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        mf=np.zeros_like(m); cv2.drawContours(mf,cs,-1,1,-1)   # ignore holes left by printed letters
        b=cv2.dilate(mf,k)-mf
        tot=b.sum(); t=(b&out[sl]).sum(); fr[r]=t/max(tot,1)
        if fr[r]>=frac: res.add(r)
    return res, fr
def bfs_levels(adj, shore):
    lvl={r:0 for r in shore}; dq=deque(shore)
    while dq:
        r=dq.popleft()
        for s in adj[r]:
            if s not in lvl: lvl[s]=lvl[r]+1; dq.append(s)
    return lvl

def link_gaps(dark, R=14, cone=50):
    """Close breaks in depth lines (e.g. where a printed label sits in the line)
    by joining each line end to the nearest ink ahead of it."""
    from skimage.morphology import skeletonize
    sk=skeletonize(dark>0).astype(np.uint8)
    nb=cv2.filter2D(sk,-1,np.ones((3,3),np.float32),borderType=cv2.BORDER_CONSTANT)-sk
    ends=np.argwhere((sk==1)&(nb==1))
    n,comp=cv2.connectedComponents(dark.astype(np.uint8),connectivity=8)
    out=dark.copy(); H,W=dark.shape
    ys,xs=np.mgrid[-R:R+1,-R:R+1]; rr=np.hypot(xs,ys)
    for y,x in ends:
        # walk back along skeleton to get direction
        py,px=y,x; seen={(y,x)}
        for _ in range(8):
            nxt=None
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    q=(py+dy,px+dx)
                    if q in seen or not(0<=q[0]<H and 0<=q[1]<W): continue
                    if sk[q]: nxt=q
            if nxt is None: break
            seen.add(nxt); py,px=nxt
        d=np.array([y-py,x-px],float); L=np.hypot(*d)
        if L<3: continue
        d/=L
        y0,y1=max(0,y-R),min(H,y+R+1); x0,x1=max(0,x-R),min(W,x+R+1)
        win=dark[y0:y1,x0:x1]>0; cw=comp[y0:y1,x0:x1]
        oy,ox=np.mgrid[y0-y:y1-y,x0-x:x1-x]; dist=np.hypot(oy,ox)
        cos=(oy*d[0]+ox*d[1])/np.maximum(dist,1e-6)
        ok=win&(dist<=R)&(dist>1.5)&(cos>np.cos(np.radians(cone)))&(cw!=comp[y,x])
        if not ok.any(): continue
        score=np.where(ok,dist,1e9); i=np.unravel_index(np.argmin(score),score.shape)
        cv2.line(out,(x,y),(x0+i[1],y0+i[0]),1,1)
    return out

def _ends(dark):
    from skimage.morphology import skeletonize
    sk=skeletonize(dark>0).astype(np.uint8); H,W=sk.shape
    nb=cv2.filter2D(sk,-1,np.ones((3,3),np.float32),borderType=cv2.BORDER_CONSTANT)-sk
    out=[]
    for y,x in np.argwhere((sk==1)&(nb==1)):
        py,px=y,x; seen={(y,x)}
        for _ in range(10):
            nxt=None
            for dy in (-1,0,1):
                for dx in (-1,0,1):
                    q=(py+dy,px+dx)
                    if q in seen or not(0<=q[0]<H and 0<=q[1]<W): continue
                    if sk[q]: nxt=q
            if nxt is None: break
            seen.add(nxt); py,px=nxt
        d=np.array([y-py,x-px],float); L=np.hypot(*d)
        if L>=4: out.append((y,x,d/L,L))
    return out

def pair_ends(dark, R=45, ang=55, minlen=40):
    """Join pairs of line ends that face each other across a gap (where a depth label was printed)."""
    n,comp,st,_=cv2.connectedComponentsWithStats(dark.astype(np.uint8),connectivity=8)
    diag=np.hypot(st[:,cv2.CC_STAT_WIDTH],st[:,cv2.CC_STAT_HEIGHT])
    ends=[e for e in _ends(dark) if diag[comp[e[0],e[1]]]>minlen]   # only ends of real lines, not letters
    out=dark.copy(); used=set(); cands=[]
    P=np.array([(e[0],e[1]) for e in ends]) if ends else np.zeros((0,2))
    ca=np.cos(np.radians(ang))
    for a,(y,x,d,_) in enumerate(ends):
        if not len(P): break
        dist=np.hypot(P[:,0]-y,P[:,1]-x)
        for b in np.where((dist>2)&(dist<R))[0]:
            if b<=a: continue
            v=(P[b]-[y,x])/dist[b]; db=ends[b][2]
            if v@d>ca and (-v)@db>ca: cands.append((dist[b]*(2-v@d-(-v)@db),a,b))
    for s,a,b in sorted(cands):
        if a in used or b in used: continue
        used|={a,b}; cv2.line(out,(int(ends[a][1]),int(ends[a][0])),(int(ends[b][1]),int(ends[b][0])),1,1)
    return out
