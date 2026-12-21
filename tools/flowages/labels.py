"""Find and read the printed depth numbers by matching the draftsman's own digits, at angles up to +-30 degrees."""
from seg import *
def bw(l,p): return (north(l,p)['g']<150).astype(np.uint8)
def digits():
    f=O+'digits.npz'
    if os.path.exists(f):
        z=np.load(f); D={k:z[k] for k in z.files}; two=D['a25'][1:19,0:12].copy(); two[:2,:2]=0; th=D['a3'][:17,1:14].copy(); th[10:,:1]=0; th[14:,:3]=0; D['2']=two; D['3']=th; return D
    a=bw('nokomis',4); n,c,st,_=cv2.connectedComponentsWithStats(a,connectivity=8)
    g=lambda i:(c[st[i,1]:st[i,1]+st[i,3],st[i,0]:st[i,0]+st[i,2]]==i).astype(np.uint8)
    D={'1':g(187),'5':g(188),'0':g(174)}
    w=bw('willow',2); cr=lambda x0,y0,x1,y1:w[1700+y0//2:1700+y1//2,1000+x0//2:1000+x1//2]
    D['a20']=cr(556,570,612,616); D['a25']=cr(678,332,730,372); D['a3']=cr(1268,412,1300,448); np.savez(f,**D); return D
def templates(D):
    def comp(gs,gap):
        h=max(x.shape[0] for x in gs); w=sum(x.shape[1] for x in gs)+gap*(len(gs)-1); o=np.zeros((h,w),np.uint8); x=0
        for q in gs: o[(h-q.shape[0])//2:(h-q.shape[0])//2+q.shape[0],x:x+q.shape[1]]=q; x+=q.shape[1]+gap
        return o
    return {15:comp([D['1'],D['5']],5),10:comp([D['1'],D['0']],4),20:comp([D['2'],D['0']],4),25:comp([D['2'],D['5']],4),30:comp([D['3'],D['0']],4),5:D['5'],3:D['3']}
def find(dark,T,thr=.60):
    I=cv2.GaussianBlur(dark.astype(np.float32),(0,0),.9); C=[]
    for v,t in T.items():
        for sc in (.93,1.05):
            for ang in range(-32,33,8):
                h,w=t.shape; P=6; b=cv2.copyMakeBorder(t,P,P,P,P,cv2.BORDER_CONSTANT).astype(np.float32); H,Wd=b.shape; r=math.hypot(H,Wd)*sc; n=int(r)+2
                M=cv2.getRotationMatrix2D((Wd/2,H/2),ang,sc); M[:,2]+=n/2-np.array([Wd/2,H/2]); q=cv2.warpAffine(b,M,(n,n)); q=cv2.GaussianBlur(q,(0,0),.9)
                # only judge the glyph and a thin rim round it, so lines passing nearby don't count against it
                msk=cv2.warpAffine(cv2.dilate(cv2.copyMakeBorder(t,P,P,P,P,cv2.BORDER_CONSTANT),np.ones((7,7),np.uint8)).astype(np.float32),M,(n,n))
                box=cv2.warpAffine(cv2.morphologyEx(cv2.copyMakeBorder(t,P,P,P,P,cv2.BORDER_CONSTANT),cv2.MORPH_CLOSE,np.ones((15,15),np.uint8)).astype(np.float32),M,(n,n)); msk=np.maximum(msk,box)
                R=cv2.matchTemplate(I,q,cv2.TM_CCOEFF_NORMED,mask=(msk>.5).astype(np.float32)); R=np.nan_to_num(R,posinf=0,neginf=0)
                pk=(R>thr)&(R==cv2.dilate(R,np.ones((9,9),np.uint8)))
                for y,x in np.argwhere(pk): C.append((float(R[y,x]),v,x+n/2,y+n/2,ang))
    # two digits beat a lone 5 or 3 inside them
    C.sort(key=lambda c:-(c[0]+(.10 if c[1]>=10 else 0))); K=[]
    for s,v,x,y,a in C:
        if all(math.hypot(x-k[2],y-k[3])>17 for k in K): K.append((s,v,x,y,a))
    return K
def draw(l,p,K,fn,box,z=1.3):
    d=bw(l,p); v=cv2.cvtColor((1-d)*255,cv2.COLOR_GRAY2BGR); x0,y0,x1,y1=box; v=cv2.resize(v[y0:y1,x0:x1],None,fx=z,fy=z,interpolation=cv2.INTER_AREA); C={3:(0,170,230),5:(0,110,255),10:(0,150,0),15:(230,60,0),20:(200,0,200),25:(0,0,210),30:(120,120,0)}
    for s,val,x,y,a in K:
        q=(int((x-x0)*z),int((y-y0)*z)); cv2.circle(v,q,15,C[val],2); cv2.putText(v,str(val),(q[0]+13,q[1]-9),0,.5,C[val],2)
    cv2.imwrite(fn,v)
if __name__=='__main__':
    import time,pickle; T=templates(digits())
    for a in sys.argv[1:]:
        l,p=a[:-1],int(a[-1]); t=time.time(); d=bw(l,p); K=find(d,T); from collections import Counter; print(l,p,len(K),Counter(k[1] for k in K),'%.0fs'%(time.time()-t)); pickle.dump(K,open(f'{O}{l}{p}_lab.pkl','wb'))
