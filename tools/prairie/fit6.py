import numpy as np,json
exec(open('fit5.py').read().split('p=[list(x)')[0])
ROADY=58.0  # GPS road centre near lake, canvas y (m)
def obj2(p):
    t=sum(sc1(D[i],*p[i]) for i in range(5))
    # road in p1 at image row ~21
    t+=0.01*abs(p[0][2]+21*p[0][0]-ROADY)
    for i in range(1,4):
        bot=p[i][2]+D[i][3]*p[i][0]; t+=0.004*abs(p[i+1][2]-bot)+0.01*seam(i,i+1,p)
    # p1->p2: allow gap but no overlap
    g=p[1][2]-(p[0][2]+D[0][3]*p[0][0]); t+=0.02*max(0,-g)
    t+=0.5*np.std([x[0] for x in p[1:]])
    return t
p=[list(x) for x in json.load(open('pl5.json')).values()]
p[0][2]=ROADY-21*p[0][0]
v=obj2(p)
for stp in (16,8,4,2,1):
    for it in range(8):
        imp=False
        for i in range(5):
            for k,dd in ((0,0.01*stp/4),(1,stp),(2,stp)):
                for sg in (-1,1):
                    q=[x[:] for x in p]; q[i][k]+=sg*dd
                    if not .25<q[i][0]<.5: continue
                    vv=obj2(q)
                    if vv<v-1e-5: v,p,imp=vv,q,True
        if not imp: break
    print(stp,round(v,4),[[round(a,3) for a in x] for x in p],flush=True)
json.dump({str(i+1):p[i] for i in range(5)},open('pl6.json','w'))
for i in range(4): print('seam',i+1,round(seam(i,i+1,p),1),'gap',round(p[i+1][2]-(p[i][2]+D[i][3]*p[i][0]),1))
print('road y',p[0][2]+21*p[0][0])
