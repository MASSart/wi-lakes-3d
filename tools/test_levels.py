import sys,json,numpy as np,cv2,pymupdf
sys.path.insert(0,'pipe'); from levels import *
w=int(sys.argv[1]); page=int(sys.argv[2])
d=pymupdf.open(f'pdf/{w}.pdf'); p=d[page]; pix=pymupdf.Pixmap(d,p.get_images()[0][0])
if pix.n>1: pix=pymupdf.Pixmap(pymupdf.csGRAY,pix)
g=np.frombuffer(pix.samples,np.uint8).reshape(pix.h,pix.w).copy()
M=np.load(f'hydro/{w}_p{page}_M.npy'); hy=json.load(open(f'hydro/{w}.json'))
spx=1/math.sqrt(abs(np.linalg.det(M[:,:2])))  # metres per scan px
px=spx*0.6; x0,y0,x1,y1=hy['bbox']; x0-=50;y1+=50; W=int((x1+50-x0)/px); H=int((y1-(y0-50))/px)
lake=raster_poly(hy['lake'],x0,y1,px,W,H); wp,cov=warp(g,M,x0,y1,px,W,H)
lab,n,dark=regions(wp,lake,cov,thr=215,close=1,erode=0,minarea=400,link=int(sys.argv[3]) if len(sys.argv)>3 else 14)
adj=adjacency(lab,gap=8); sh,fr=shore_regions(lab,lake); lv=bfs_levels(adj,sh)
print('m/px',round(px,2),'grid',W,H,'regions',len(set(np.unique(lab))-{0}),'levels',sorted(set(lv.values())), 'unreached',len(set(np.unique(lab))-{0}-set(lv)))
cols=np.array([[230,230,230],[255,200,120],[120,220,120],[90,160,255],[200,90,220],[40,40,200],[0,0,0]]+[[0,0,0]]*20,np.uint8)
L=np.full(lab.shape,-1,int)
for r,l in lv.items(): L[lab==r]=l
v=cv2.cvtColor(wp,cv2.COLOR_GRAY2BGR); m=L>=0
v[m]=(0.45*v[m]+0.55*cols[np.clip(L[m],0,20)]).astype(np.uint8)
v[(lab>0)&(L<0)]=(0,0,255)
k=1000/max(v.shape[:2]); cv2.imwrite(f'img/{w}_p{page}_lv.jpg',cv2.resize(v,None,fx=k,fy=k,interpolation=cv2.INTER_AREA))
np.savez_compressed(f'hydro/{w}_p{page}_lv.npz',lab=lab,x0=x0,y1=y1,px=px,lv=np.array(list(lv.items())))
