"""Retrace: every sheet is first drawn north-up on a world grid (1 px = 1 scan px), then split into areas between depth lines."""
import sys,json,math,os,cv2,numpy as np
sys.path.insert(0,'/home/claude/wi-lakes-3d/tools')
import build as B, hydro, plss
from levels import raster_poly,pair_ends,link_gaps
from scipy.spatial import cKDTree
W='/home/claude/work'; O='/home/claude/rt/'
WB=dict(bridge=1516800,willow=1528300,nokomis=1516500,spirit=1506800)
T6='36N6E:';F6='35N6E:';S6='34N6E:';S5='34N5E:';S4='34N4E:'
def wg(k,L): return [[x/k,y/k,s] for x,y,s,_ in L]
cw=json.load(open(f'{W}/cfg/willow.json'))['gcp']
GCP={'bridge':{0:[[1765,876,T6+'36|36N7E:31|'+F6+'1|35N7E:6'],[693,777,T6+'35,36|'+F6+'1,2'],[1658,2034,F6+'1,12|35N7E:6,7'],[572,1925,F6+'1,2,11,12']]},'willow':{int(p):[[x/k,y/k,s] for x,y,s,k in v] for p,v in cw.items()},
'nokomis':{0:[[395,383,T6+'20,21,28,29'],[1942,444,T6+'21,22,27,28'],[380,1965,T6+'28,29,32,33']],1:[[1121,410,T6+'22,23,26,27'],[2707,448,T6+'23,24,25,26'],[2627,1973,T6+'25,26,35,36']],
 2:[[1755,1855,T6+'33,34|'+F6+'3,4']],3:[[2597,1772,T6+'35,36|'+F6+'1,2'],[1065,1757,T6+'34,35|'+F6+'2,3']],4:[[1484,1792,F6+'3,4,9,10'],[3047,1826,F6+'2,3,10,11']]},
'spirit':{0:[[2358,1765,S6+'9,10,15,16'],[794,145,S6+'4,5,8,9']],1:[[1940,276,S6+'5,6,7,8'],[1879,1857,S6+'7,8,17,18']],
 2:[[1266,197,S5+'1,2,11,12'],[1258,1783,S5+'11,12,13,14'],[2875,258,S5+'1,12|'+S6+'6,7'],[2875,1831,S5+'12,13|'+S6+'7,18']],
 3:[[1069,504,S5+'3,4,9,10'],[1060,2110,S5+'9,10,15,16'],[2657,2154,S5+'10,11,14,15']],
 4:[[1080,379,S5+'5,6,7,8'],[2658,361,S5+'4,5,8,9'],[1054,1966,S5+'7,8,17,18'],[2654,1957,S5+'8,9,16,17']],
 5:[[1087,41,S4+'1,2,11,12'],[1082,1660,S4+'11,12,13,14'],[2675,1621,S4+'12,13|'+S5+'7,18']]}}
NP=dict(bridge=1,willow=4,nokomis=5,spirit=4)
def hy(l):
    f=f'{W}/hydro/{WB[l]}.json'
    if not os.path.exists(f):
        L=hydro.lake(WB[l]); b=hydro.bbox(L); nl,st=hydro.around(b,.25); json.dump(dict(lake=L,lakes=nl,streams=st,bbox=b),open(f,'w'))
    return json.load(open(f))
def shorepts(h,step=6):
    P=[]
    for f in h['lake']:
        for r in f['geometry']['rings']:
            r=np.array(r)
            for a,b in zip(r[:-1],r[1:]):
                n=max(1,int(np.hypot(*(b-a))/step)); P.append(a+(b-a)*np.arange(n)[:,None]/n)
    return np.vstack(P)
def simfit(Wp,S,scale=None): # world->scan similarity, y flipped
    zw=(Wp[:,0]-1j*Wp[:,1]); zs=S[:,0]+1j*S[:,1]
    if len(Wp)==1: r=scale; t=zs[0]-r*zw[0]
    else: a=zw-zw.mean(); r=(np.conj(a)*(zs-zs.mean())).sum()/(abs(a)**2).sum(); t=zs.mean()-r*zw.mean()
    return np.array([[r.real,r.imag,t.real],[r.imag,-r.real,t.imag]]),r
def thick(g):
    d=(g<128).astype(np.uint8); return cv2.erode(d,np.ones((3,3),np.uint8))
def georef(l):
    h=hy(l); P=shorepts(h); out={}; scales=[]
    for p in range(NP[l]):
        G=GCP[l][p]; Wp=[];S=[]
        for x,y,s in G:
            q,e=plss.corner(s); Wp.append(q); S.append([x,y])
            if e>60: print('corner err',l,p,s,e)
        Wp=np.array(Wp,float);S=np.array(S,float)
        if len(G)>1: M,r=simfit(Wp,S); scales.append(r); print(l,p,'px %.3f rot %.1f res'%(1/abs(r),math.degrees(np.angle(r))),np.round(np.hypot(*(np.c_[Wp,np.ones(len(Wp))]@M.T-S).T)))
        else: out[p]=(Wp,S); continue
        out[p]=M
    for p,v in out.items():
        if isinstance(v,tuple): out[p]=simfit(*v,scale=np.mean(scales))[0]
    # refine: affine ICP on the thick shoreline
    for p,M in out.items():
        g=B.scan(WB[l],p); th=thick(g); n,c,st,_=cv2.connectedComponentsWithStats(cv2.dilate(th,np.ones((3,3),np.uint8))); th=th&(np.hypot(st[c,2],st[c,3])>60)
        ey,ex=np.where(th>0); T=cKDTree(np.c_[ex,ey]); H,Wd=g.shape; A=np.c_[P,np.ones(len(P))]; cen=P.mean(0); An=np.c_[(P-cen)/1000,np.ones(len(P))]
        d0=None
        for it,(mx,aff) in enumerate([(110,0)]*4+[(70,0)]*6+[(45,1)]*6+[(28,1)]*8):
            q=A@M.T; ok=(q[:,0]>0)&(q[:,1]>0)&(q[:,0]<Wd)&(q[:,1]<H); d,i=T.query(q[ok])
            if d0 is None: d0=np.median(d)
            gd=d<mx; src=np.where(ok)[0][gd]; dst=np.c_[ex,ey][i[gd]].astype(float); w=1/(1+(d[gd]/10)**2)
            if aff: s=np.sqrt(w)[:,None]; X,*_=np.linalg.lstsq(An[src]*s,dst*s,rcond=None); X=X.T; M=np.c_[X[:,:2]/1000,X[:,2]-X[:,:2]@cen/1000]
            else: # shift only
                t=((dst-q[ok][gd])*w[:,None]).sum(0)/w.sum(); M=M.copy(); M[:,2]+=t
        q=A@M.T; ok=(q[:,0]>0)&(q[:,1]>0)&(q[:,0]<Wd)&(q[:,1]<H); d,_=T.query(q[ok]); print(l,p,'shore gap median %.0f -> %.0f, 80%% %.0f'%(d0,np.median(d),np.percentile(d,80)),'px %.3f'%(1/math.sqrt(abs(np.linalg.det(M[:,:2])))))
        out[p]=M; np.save(f'{O}{l}_{p}_M.npy',M)
def north(l,p): # scan drawn north-up
    M=np.load(f'{O}{l}_{p}_M.npy'); g=B.scan(WB[l],p); H,Wd=g.shape; Mi=np.linalg.inv(np.vstack([M,[0,0,1]])); px=1/math.sqrt(abs(np.linalg.det(M[:,:2])))
    h=hy(l); bx=h['bbox']; c=np.array([[0,0,1],[Wd,0,1],[0,H,1],[Wd,H,1]])@Mi.T
    x0=max(c[:,0].min(),bx[0]-90); x1=min(c[:,0].max(),bx[2]+90); y1=min(c[:,1].max(),bx[3]+90); y0=max(c[:,1].min(),bx[1]-90); w=int((x1-x0)/px); hh=int((y1-y0)/px)
    # grid px -> world -> scan
    A=M@np.array([[px,0,x0+.5*px],[0,-px,y1-.5*px],[0,0,1]])
    ng=cv2.warpAffine(g,A,(w,hh),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderValue=255); ins=cv2.warpAffine(np.full_like(g,255),A,(w,hh),flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP)>0
    lk=raster_poly(h['lake'],x0,y1,px,w,hh)>0; ot=raster_poly([f for f in h['lakes'] if f['attributes']['WATERBODY_WBIC']!=WB[l]],x0,y1,px,w,hh)>0
    return dict(g=ng,ins=ins,lake=lk,other=ot,x0=x0,y1=y1,px=px)
if __name__=='__main__':
    for l in sys.argv[1:]:
        georef(l)
        for p in range(NP[l]):
            N=north(l,p); v=cv2.cvtColor(N['g'],cv2.COLOR_GRAY2BGR); e=cv2.morphologyEx(N['lake'].astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))>0; v[e]=(0,0,255); v[~N['ins']]=200
            k=1400/max(v.shape[:2]); print(l,p,v.shape); cv2.imwrite(f'/tmp/n_{l}{p}.png',cv2.resize(v,None,fx=k,fy=k,interpolation=cv2.INTER_AREA))
