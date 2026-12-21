import sys,json,numpy as np,cv2
sys.path.insert(0,'pipe'); import run2
cfg,hy,PG=run2.page_grids('mercer'); L=dict(PG)[0]; comp=L['comp']; px=L['px']
ty0,tx0,k=json.load(open('cfg/mercer.tiles.json'))['000']
lake=(L['lake']>0).astype(np.uint8); dt=cv2.distanceTransform(lake,cv2.DIST_L2,5)*px
def l00(gx,gy): return (gx-tx0)*k,(gy-ty0)*k
boxes15=[(225,90,410,305),(355,400,420,560),(330,690,520,800)]  # NW loop, west 15' line, south-arm interior
pins=[]
for c in (2,146,148):
    yy,xx=np.nonzero(comp==c)
    sel=np.arange(0,len(xx),700)
    for i in sel:
        gx,gy=int(xx[i]),int(yy[i]); X,Y=l00(gx,gy); d=dt[gy,gx]
        if any(a<=X<=b and c_<=Y<=e for a,c_,b,e in boxes15) and d>30: v=15.0
        else: v=float(min(12,3*max(1,round(d/9))))
        pins.append([gx,gy,v])
c=json.load(open('cfg/mercer.json'))
c['lines']={'0':{'36':18.0,'183':21.0,'234':21.0,'138':15.0,'139':15.0}}
c['gpins']={'0':pins}
def g(X,Y): return [tx0+X/k, ty0+Y/k]
c['gspots']={'0':[[*g(716,503),6.0],[*g(735,563),23.0],[*g(700,560),21.0]]}
# page-grid spots need L-grid px coords (gx,gy) – run2 converts with L['x0'],L['px']
c['gspots']={'0':[[int(a),int(b),v] for a,b,v in c['gspots']['0']]}
json.dump(c,open('cfg/mercer.json','w'),indent=1)
from collections import Counter; print(len(pins),Counter(p[2] for p in pins))
