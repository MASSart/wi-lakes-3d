"""Highlight chosen line pieces; prints the crop origin so points read off the image -> page-grid coords."""
import sys,json,numpy as np,cv2
sys.path.insert(0,'/home/claude/work/pipe'); import run2
lid=sys.argv[1]; p=int(sys.argv[2]); ids=[int(x) for x in sys.argv[3].split(',')]
cfg,hy,PG=run2.page_grids(lid); L=dict(PG)[p]; comp=L['comp']
pal=[(255,0,0),(0,160,0),(0,0,255),(255,0,255),(0,200,200),(120,60,0),(0,120,255),(160,0,90),(90,90,0),(0,0,0)]
v=np.full(comp.shape+(3,),255,np.uint8); v[L['wi']>60]=(200,200,200)
for i,c in enumerate(ids):
    m=cv2.dilate((comp==c).astype(np.uint8),np.ones((3,3),np.uint8))>0; v[m]=pal[i%len(pal)]
ys,xs=np.where(np.isin(comp,ids)); oy,ox=max(0,ys.min()-30),max(0,xs.min()-30)
c=v[oy:ys.max()+30, ox:xs.max()+30]; k=1000/max(c.shape[:2])
c=cv2.resize(c,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)
for x in range(0,c.shape[1],100): cv2.putText(c,str(x),(x,12),0,0.4,(150,0,150),1); cv2.line(c,(x,0),(x,c.shape[0]),(240,200,255),1)
for y in range(0,c.shape[0],100): cv2.putText(c,str(y),(0,y),0,0.4,(150,0,150),1); cv2.line(c,(0,y),(c.shape[1],y),(240,200,255),1)
cv2.imwrite('/home/claude/work/img/z.png',c)
json.dump(dict(ox=int(ox),oy=int(oy),k=k),open('/home/claude/work/img/z.json','w'))
print('colors in order:',['red','green','blue','magenta','cyan','brown','orange','purple','olive','black'][:len(ids)])
