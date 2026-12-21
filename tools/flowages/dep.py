import sys,json,math,cv2,numpy as np
from mk import grid,R,SS
# mean feet past each printed line that DNR's depth-volume curve calls for, by band
X=dict(nokomis={1:2.9,2:2.4,3:2.53,4:3.2},bridge={1:2.8,2:2.36,3:3.0},spirit={1:2.9,2:2.5,3:2.97,4:3.0},willow={1:2.9,2:2.5,3:2.87,4:3.2,5:3.0,6:2.5})
MAX=dict(nokomis=33,bridge=15,spirit=25,willow=30)
HOLE=dict(nokomis=(33,))
def go(l,write=True):
    m,px,x0,y1,W,H=grid(l); z=np.load(f'w_{l}.npz'); L=z['L'].astype(int); k=z['k']; lake=z['lake']; 
    if l=='spirit':
        lake=lake.copy(); g3=np.repeat((old:=cv2.imread('/home/claude/rt/oldrepo/spirit.png',0))[:,102]<255,3); lake[g3,304:311]=True
        a=L[:,290:326].copy(); L[:,298:318]=np.array(cv2.medianBlur(L[:,280:336].astype(np.uint8),21))[:,18:38]; L[:130,:200]=np.minimum(L[:130,:200],2)
    if l=='willow': L[:,1176:1200]=np.array(cv2.medianBlur(L[:,1150:1226].astype(np.uint8),31))[:,26:50]
    MP=px/SS*math.cos(math.radians(45.5))*3.281; AC=(MP/208.71)**2
    old=cv2.imread(f'/home/claude/rt/oldrepo/{l}.png',0); w=old<255
    dom=(k|lake) if l=='willow' else lake
    if l!='willow': L=np.where(lake,L,0)
    dt=lambda q: cv2.distanceTransform((~q).astype(np.uint8),cv2.DIST_L2,5)*MP if q.any() else np.full(q.shape,1e5,np.float32)
    dl=z['SL']*MP if l=='willow' else dt(~lake)
    D=np.zeros(L.shape,np.float32); L=np.where(dom,np.maximum(L,1),0)
    if l=='bridge': L[L==4]=3.5*0+4
    for t in range(1,8):
        q=(L==t)&dom
        if not q.any(): continue
        a,b=5*(t-1),5*t; ds=np.minimum(dt((L<t)&dom),dl); dd=dt(L>t); r=ds/(ds+dd+1e-3)
        n,c,st,_=cv2.connectedComponentsWithStats(q.astype(np.uint8),connectivity=8)
        deep=np.zeros(n,bool); deep[np.unique(c[(dd<4*MP)&q])]=True; shal=np.zeros(n,bool); shal[np.unique(c[(ds<4*MP)&q])]=True
        basin=q&~deep[c]; hump=q&deep[c]&~shal[c]; mid=q&~basin&~hump
        tgt=X[l].get(t,2.5); v=np.zeros(L.shape,np.float32)
        lo,hi=.08,2.5; bs=1-np.exp(-ds/ (70 if t>1 else 120))
        big=st[c,4]*AC
        f=lambda p:(b-a)*np.where(mid,r**p,np.where(hump,1-.3*np.sqrt(np.clip(dd/60,0,1)),bs*np.clip(.9-(p-.3)*.35,.3,.97)))
        s=q&lake if (q&lake).any() else q
        for _ in range(14):
            p=(lo+hi)/2; mm=f(p)[s].mean()
            if mm>tgt: lo=p
            else: hi=p
        D[q]=(a+f(p))[q]; print(f'  band {t}: {q[lake].sum()*AC:5.0f} ac, exponent {p:.2f}, mean past line {f(p)[s].mean():.2f} (want {tgt}), basin {100*basin[lake].sum()/q[lake].sum():.0f}% hump {100*hump[lake].sum()/max(1,q[lake].sum()):.0f}%')
    if l=='bridge': D=np.where(L==4,np.minimum(D,15),D)
    lk=lake.astype(np.float32); A=cv2.resize(cv2.GaussianBlur(D*lk,(0,0),1.2),(W,H),interpolation=cv2.INTER_AREA); B=cv2.resize(cv2.GaussianBlur(lk,(0,0),1.2),(W,H),interpolation=cv2.INTER_AREA)
    G=np.where(w&(B>.02),A/np.maximum(B,1e-3),np.nan); miss=w&~np.isfinite(G)
    if miss.any():
        ok=np.isfinite(G); _,ix=cv2.distanceTransformWithLabels((~ok).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); lut=np.zeros(ix.max()+1); lut[ix[ok]]=G[ok]; G[miss]=np.minimum(lut[ix][miss],3 if l!='willow' else 99); print('  cells off the trace',miss.sum())
    if l=='nokomis':
        # printed 33 ft hole beside the railroad bridge
        from spec import b3,B3
        q=np.load('out_nokomis3.npz'); u,v=b3((1540,1362))[0]; gx,gy=B3[0]+u/.7063,B3[1]+v/.7063
        wx=float(q['x0'])+gx*float(q['px']); wy=float(q['y1'])-gy*float(q['px']); hx=(wx-x0)/px; hy=(y1-wy)/px; jx,iy=np.meshgrid(np.arange(W),np.arange(H)); rr=np.hypot(jx+.5-hx,iy+.5-hy)*px*.7*3.281; G=np.where(w,np.maximum(G,33-rr*.13),np.nan); print('  hole at grid',hx,hy)
    img=old.copy(); img[w]=np.clip(np.round(np.clip(G[w],.3,MAX[l])*5),1,254); d=img[w]/5; o=old[w]/5; ac=(px*math.cos(math.radians(45.5))/63.615)**2
    print(l,'mean was %.2f now %.2f, <3 ft %.0f%% -> %.0f%%, over 20: %.1f%%, max %.1f'%(o.mean(),d.mean(),100*(o<3).mean(),100*(d<3).mean(),100*(d>20).mean(),d.max()),'layers',[round(np.clip(d-a,0,5).sum()*ac) for a in range(0,30,5)],'acres',round(w.sum()*ac))
    np.save(f'G_{l}.npy',img)
    pal=np.array([(190,225,255),(255,225,160),(245,170,80),(205,95,30),(130,30,20),(150,0,150),(60,60,60)],float); t=np.where(w,img/25.,0); i0=np.clip(t.astype(int),0,5); fr=np.clip(t-i0,0,1)[...,None]; im=np.where(w[...,None],pal[i0]*(1-fr)+pal[i0+1]*fr,245).astype(np.uint8); f=1800/max(im.shape[:2]); cv2.imwrite(f'/tmp/d_{l}.png',cv2.resize(im,None,fx=f,fy=f,interpolation=cv2.INTER_LINEAR))
if __name__=='__main__':
    for l in sys.argv[1:]: print(l); go(l)
