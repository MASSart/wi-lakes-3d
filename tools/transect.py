"""transect.py lid page tilekey x0,y0 x1,y1 [...more points] -> components crossed in order"""
import sys,json,numpy as np
sys.path.insert(0,'/home/claude/work/pipe'); import run2
lid,p,key=sys.argv[1],int(sys.argv[2]),sys.argv[3]
tm=json.load(open(f'/home/claude/work/cfg/{lid}.tiles.json')); ty0,tx0,k=tm[key]
cfg,hy,PG=run2.page_grids(lid); comp=dict(PG)[p]['comp']
pts=[tuple(map(float,a.split(','))) for a in sys.argv[4:]]
seq=[]
for (ax,ay),(bx,by) in zip(pts,pts[1:]):
    n=int(np.hypot(bx-ax,by-ay)/k*2)+2
    for t in np.linspace(0,1,n):
        gx=int(tx0+(ax+(bx-ax)*t)/k); gy=int(ty0+(ay+(by-ay)*t)/k)
        c=int(comp[gy,gx])
        if c and (not seq or seq[-1][0]!=c): seq.append((c,int(ax+(bx-ax)*t),int(ay+(by-ay)*t)))
print(seq)
