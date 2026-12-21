import numpy as np,json,cv2
D=np.load('D0.npy');g=json.load(open('grid.json'));pl=json.load(open('pl6.json'))
hy=json.load(open('../hydro/1013000.json')); bx0,by0,bx1,by1=hy['bbox']
PINS={1:[(419,80,2),(339,109,3),(636,254,3),(530,323,5)],
 2:[(463,23,9),(136,398,1),(154,578,4),(696,588,10),(827,156,1),(816,207,4)],
 3:[(205,268,5),(218,325,7),(195,492,6),(152,573,2),(152,668,3),(288,555,10),(618,250,11),(830,495,11),(815,538,12),(812,120,9),(785,178,8),(855,240,8),(900,112,2),(1008,373,3),(955,402,7),(990,603,6),(957,635,5)],
 4:[(148,347,8),(1034,210,6),(1195,268,4),(1261,321,1)],
 5:[(101,121,4),(1205,49,3),(1205,79,4),(1205,105,5),(1235,169,2),(882,320,5),(914,307,3),(1023,354,3)]}
P=[]
for k,lst in PINS.items():
    s,tx,ty=pl[str(k)]
    for x,y,v in lst:
        X=x*s+tx+bx0-60; Y=by1+60-(y*s+ty)
        j=(X-g['x0'])/g['px']; i=(g['y1']-Y)/g['px']
        ii,jj=int(i),int(j); win=D[max(0,ii-2):ii+3,max(0,jj-2):jj+3]
        m=np.nanmean(win) if np.isfinite(win).any() else np.nan
        P.append((i,j,v,m)); print(k,(x,y),'printed',v,'model',round(m,1),'diff',round(v-m,1))
json.dump(P,open('pins.json','w'))
r=np.array([p[2]-p[3] for p in P if np.isfinite(p[3])]);print('mean abs',abs(r).mean().round(2),'max',abs(r).max().round(1))
