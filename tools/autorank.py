"""Guess each depth line's value by counting lines crossed walking in from the shore (votes from many walks)."""
import sys,json,numpy as np,cv2,collections
sys.path.insert(0,'/home/claude/work/pipe'); import run2
lid=sys.argv[1]; vals=[float(v) for v in sys.argv[2].split(',')]   # depths of 1st,2nd,... line from shore
step=int(sys.argv[3]) if len(sys.argv)>3 else 6
page=int(sys.argv[4]) if len(sys.argv)>4 else 0
cfg,hy,PG=run2.page_grids(lid); L=dict(PG)[page]; comp=L['comp']; lake=(L['lake']>0)&L['cov']
dt=cv2.distanceTransform(lake.astype(np.uint8),cv2.DIST_L2,5)
gy,gx=np.gradient(cv2.GaussianBlur(dt,(0,0),3))
cs,_=cv2.findContours(lake.astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
votes=collections.defaultdict(collections.Counter)
H,W=comp.shape
for c in cs:
    for (x,y) in c[::step,0]:
        px,py=float(x),float(y); seq=[]; last=0
        for _ in range(4000):
            i,j=int(py),int(px)
            if not(0<=i<H and 0<=j<W) : break
            g=np.array([gx[i,j],gy[i,j]]); n=np.hypot(*g)
            if n<1e-3: break
            px+=g[0]/n; py+=g[1]/n
            i,j=int(py),int(px)
            if not(0<=i<H and 0<=j<W) or not lake[i,j]: break
            cc=int(comp[i,j])
            if cc and cc!=last and cc not in seq: seq.append(cc)
            if cc: last=cc
        for r,cc in enumerate(seq[:len(vals)]): votes[cc][r]+=1
out={}
for cc,v in votes.items():
    r,nv=v.most_common(1)[0]
    if nv>=2: out[str(cc)]=vals[r]
c=json.load(open(f'/home/claude/work/cfg/{lid}.json')); c.setdefault('lines',{})[str(page)]=out; json.dump(c,open(f'/home/claude/work/cfg/{lid}.json','w'),indent=1)
print(len(out),'pieces assigned',collections.Counter(out.values()))
